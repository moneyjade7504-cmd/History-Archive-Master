"""V3 network connectors and acquisition; no automatic rights approval."""
import os, re, json, time, hashlib, argparse, shutil, sys
from pathlib import Path
from urllib.parse import quote, urlparse
import requests
import engine as e

SESSION = requests.Session()
SESSION.headers.update({'User-Agent':os.getenv('ARCHIVE_USER_AGENT','HistoryArchiveMaster/3.0 (local research; configure ARCHIVE_USER_AGENT)'), 'Accept-Encoding':'identity'})
RETRY={429,500,502,503,504}
EXT={'.mp4','.webm','.ogv','.ogg','.mov','.m4v','.mpg','.mpeg','.avi','.mkv','.jpg','.jpeg','.png','.webp','.tif','.tiff'}

def safe_error(exc):
    # Do not expose API keys in log URLs.
    return re.sub(r'(?i)(wskey|api_key|key)=[^&\s]+',r'\1=[REDACTED]',str(exc))

def get(url,params=None,headers=None,stream=False):
    if urlparse(url).scheme!='https': raise ValueError('HTTPS required')
    for n in range(3):
        try:
            r=SESSION.get(url,params=params,headers=headers,stream=stream,timeout=(8,45),allow_redirects=True)
            if any(urlparse(x.url).scheme!='https' for x in [*r.history,r]): r.close(); raise ValueError('Non-HTTPS redirect')
            if r.status_code in RETRY and n<2:
                delay=r.headers.get('Retry-After',''); r.close(); time.sleep(min(60,int(delay)) if delay.isdigit() else 2**n); continue
            r.raise_for_status(); return r
        except requests.RequestException as exc:
            if isinstance(exc,requests.HTTPError) or n==2: raise RuntimeError(safe_error(exc)) from None
            time.sleep(2**n)

def fetch(url,params=None,headers=None):
    with get(url,params,headers) as r: return r.json()

def base(id,provider,title,url,**kwargs):
    return dict(id=id,provider=provider,title=e.clean(title),source_url=url,media_url='',kind='lead',creator='',archive=provider,date='',description='',license='',license_url='',restrictions='',rights_evidence=url,rights_status='REVIEW',retrieved_at=e.now(),approved=False,review_note='',provenance='UNVERIFIED') | kwargs

def key(s): return hashlib.sha256(s.encode()).hexdigest()[:16]
def flat(v): return e.clean(' '.join(map(str,v)) if isinstance(v,list) else v)
def truth(v): return str(v).lower() in ('true','1','yes')
def media_kind(url):
    ext=Path(urlparse(url).path).suffix.lower()
    return 'video' if ext in {'.mp4','.webm','.ogv','.ogg','.mov','.m4v','.mpg','.mpeg','.avi','.mkv'} else 'image' if ext in EXT else 'lead'

def ia(query,limit):
    # Query search results, then each item's file manifest. No assumption of rights.
    q='mediatype:movies AND ('+re.sub(r'[^\w\s-]',' ',query)+')'
    data=fetch('https://archive.org/advancedsearch.php',{'q':q,'fl[]':['identifier'],'rows':limit,'page':1,'output':'json'})
    if 'error' in data or not isinstance(data.get('response'),dict) or not isinstance(data['response'].get('docs'),list): raise RuntimeError('Internet Archive returned an invalid search response')
    for doc in data['response']['docs']:
        ident=doc.get('identifier','')
        if not ident: continue
        d=fetch('https://archive.org/metadata/'+quote(ident,safe='')); m=d.get('metadata',{}); page='https://archive.org/details/'+quote(ident,safe='')
        restricted=truth(m.get('access-restricted-item')) or truth(m.get('is_dark')) or truth(d.get('is_dark'))
        files=[f for f in d.get('files',[]) if media_kind(f.get('name',''))=='video' and not truth(f.get('private')) and not f.get('name','').lower().endswith('sample.mp4')]
        files.sort(key=lambda f:(f.get('source')!='original',not f.get('name','').lower().endswith('.mp4'),f.get('name','')))
        f=files[0] if files and not restricted else {}; name=f.get('name',''); url='https://archive.org/download/'+quote(ident,safe='')+'/'+quote(name,safe='/') if name else ''
        lic=flat(m.get('licenseurl')); rights=flat(m.get('rights'))
        yield base('IA'+key(ident),'Internet Archive',m.get('title',ident),page,media_url=url,kind='video' if url else 'lead',creator=flat(m.get('creator')),date=flat(m.get('date') or m.get('year')),description=flat(m.get('description')),license=rights or lic,license_url=lic,restrictions='Access restricted' if restricted else '',rights_status='BLOCKED' if restricted or e.gate(rights,lic)=='BLOCKED' else 'REVIEW',provider_file=f,alternatives=[x.get('name') for x in files[:10]],review_note='Review item rights and exact file; uploader metadata is not proof.')
        time.sleep(.25)

def europeana(query,limit):
    token=os.getenv('EUROPEANA_API_KEY')
    if not token: raise ValueError('Set EUROPEANA_API_KEY to enable Europeana')
    data=fetch('https://api.europeana.eu/record/v2/search.json',{'query':query,'rows':limit,'qf':'TYPE:VIDEO','profile':'standard'},{'X-Api-Key':token})
    for item in data.get('items',[]):
        ident=item.get('id',''); page=item.get('guid') or 'https://www.europeana.eu/item'+ident
        urls=item.get('edmIsShownBy') or []; url=next((u for u in urls if urlparse(u).scheme=='https' and media_kind(u)=='video'),'')
        rights=item.get('rights') or []; lic=rights[0] if rights else ''
        yield base('EU'+key(ident),'Europeana',flat(item.get('title')),page,media_url=url,kind='video' if url else 'lead',creator=flat(item.get('dcCreator')),archive=flat(item.get('dataProvider')),date=flat(item.get('year')),description=flat(item.get('dcDescription')),license=lic,license_url=lic,rights_status='BLOCKED' if e.gate(lic,lic)=='BLOCKED' else 'REVIEW',review_note='Confirm rights of the actual provider file; item level may differ.')

def commons(query,limit):
    # Reuse V2 parser; Ogg Theora sometimes reported as application/ogg.
    for a in e.commons(query+' filetype:video',limit):
        if media_kind(a['media_url'])=='video': a['kind']='video'
        yield a

def loc(query,limit):
    data=fetch('https://www.loc.gov/film-and-videos/',{'fo':'json','q':query,'c':limit})
    for item in data.get('results',[]):
        url=item.get('id') or item.get('url') or ''
        if isinstance(url,str) and url.startswith('https://'):
            yield base('LOC'+key(url),'Library of Congress',item.get('title',''),url,creator=flat(item.get('contributor')),date=flat(item.get('date')),description=flat(item.get('description')),review_note='Catalog lead: inspect item resources and rights manually.')

e.fetch=fetch
def commons_images(query,limit):
    yield from (a for a in e.commons(query+' filetype:bitmap',limit) if a['kind']=='image')

def loc_documents(query,limit):
    yield from e.loc(query,limit)

PROVIDERS={'commons':commons,'ia':ia,'loc':loc,'europeana':europeana,'commons_images':commons_images,'loc_documents':loc_documents}

def hard_block(a):
    r=e.norm(a.get('restrictions',''))
    return (a.get('rights_status')=='BLOCKED' or e.gate(a.get('license',''),a.get('license_url',''),r)=='BLOCKED' or any(x in r for x in ('access restricted','access-restricted','private','no reuse','no commercial','copyrighted','all rights reserved')))


def doctor(args):
    checks={'commons':('https://commons.wikimedia.org/w/api.php',{'action':'query','meta':'siteinfo','format':'json'}),'ia':('https://archive.org/metadata/JarabeTapatio',None),'loc':('https://www.loc.gov/film-and-videos/',{'q':'Mexico','fo':'json','c':1})}
    results={}
    for n,(url,params) in checks.items():
        try: d=fetch(url,params); results[n]={'ok':bool(d) and 'error' not in d}
        except Exception as ex: results[n]={'ok':False,'error':safe_error(ex)}
    results['europeana']={'configured':bool(os.getenv('EUROPEANA_API_KEY'))}
    results['ffmpeg']=bool(shutil.which('ffmpeg')); results['ffprobe']=bool(shutil.which('ffprobe'))
    print(json.dumps(results,indent=2)); return 0 if any(results[n]['ok'] for n in checks) else 2

def fallback_queries(scene):
    """Broaden only after no catalog results; dates remain review criteria, not proof."""
    place=e.clean(scene.get('place',''))
    if not place: return []
    place=' '.join(place.split()[:5])
    ys=list(dict.fromkeys(re.findall(r'\b(?:1[0-9]{3}|20[0-9]{2})\b',str(scene.get('year','')))))
    return list(dict.fromkeys([f'{place} {y}' for y in ys[:2]]+[place]))

def search(args):
    p,scenes,assets=e.require_project(args.project); idx={a['id']:a for a in assets}; ranks={}; errors=[]; cache={}; diagnostics=[]
    names=list(dict.fromkeys(args.providers.split(',')))
    if not all(n in PROVIDERS for n in names): raise ValueError('Unknown provider')
    def query(n,q,mode):
        k=(n,q)
        if k not in cache:
            rows=[]; error=None
            try:
                for a in PROVIDERS[n](q,args.limit): rows.append(a)
            except Exception as ex:
                error=safe_error(ex); errors.append({'provider':n,'query':q,'error':error})
            cache[k]=(rows,error)
            diagnostics.append(dict(provider=n,query=q,mode=mode,count=len(rows),status='PARTIAL_ERROR' if rows and error else 'ERROR' if error else 'RESULTS' if rows else 'EMPTY',error=error))
            time.sleep(.35)
        return cache[k]
    live_ids=set()
    for s in scenes:
        found=set()
        for n in names:
            provider_found=set(); successful=False
            for q in dict.fromkeys(s['queries']):
                rows,error=query(n,q,'original')
                successful|=error is None
                for a in rows:
                    idx.setdefault(a['id'],a); provider_found.add(a['id'])
            # Do not increase traffic to a failing provider. Broaden a successful empty query.
            if not provider_found and successful and n in ('commons','ia','commons_images','europeana'):
                for q in fallback_queries(s):
                    rows,error=query(n,q,'broadened')
                    for a in rows:
                        idx.setdefault(a['id'],a); provider_found.add(a['id'])
                    if provider_found or error: break
            found.update(provider_found)
        live_ids.update(found)
        ranks[s['id']]=sorted([{'asset_id':i,'score':e.score(s,idx[i])} for i in found],key=lambda x:(-x['score'],x['asset_id']))[:20]
    e.write(p/'assets.json',list(idx.values())); e.write(p/'candidates.json',ranks); e.write(p/'search_errors.json',errors)
    e.write(p/'search_diagnostics.json',dict(live_records=len(live_ids),stored_records=len(idx),errors=len(errors),status='PARTIAL' if live_ids and errors else 'RESULTS' if live_ids else 'NO_RESULTS',attempts=diagnostics,notice='Catalog metadata only. Broadened results may be outside the requested period. Review rights and relevance before use.'))
    e.export(p,scenes,list(idx.values()))
    print(f'{len(live_ids)} live records; {len(idx)} stored records; {len(errors)} errors; review before download/render.')
    return 2 if errors else 3 if not live_ids else 0

def approved_for_download(a):
    if a.get('rights_status')!='APPROVED' or a.get('approved') is not True or not all(a.get(k) for k in ('source_url','rights_evidence','license','review_note','creator')): raise ValueError('Explicit rights approval and evidence required')
    if hard_block(a): raise ValueError('Restricted asset')
    if a.get('kind') not in ('image','video') or not a.get('media_url'): raise ValueError('No downloadable media')

def acquire(p,a):
    approved_for_download(a); url=a['media_url']; ext=Path(urlparse(url).path).suffix.lower()
    if ext not in EXT: raise ValueError('Unsupported direct media extension')
    d=p/'originals'; d.mkdir(exist_ok=True); dest=d/(re.sub(r'[^\w-]','_',a['id'])+ext); part=dest.with_suffix(ext+'.part'); meta=dest.with_suffix(ext+'.resume.json')
    if dest.exists() and a.get('sha256') and e.digest(dest)==a['sha256']: return
    for attempt in range(3):
        try:
            old=e.read(meta) if meta.exists() else {}; size=part.stat().st_size if part.exists() else 0
            validator=old.get('validator') if old.get('url')==url else None
            if not validator: size=0
            headers={'Range':f'bytes={size}-','If-Range':validator} if size else {}
            with get(url,headers=headers,stream=True) as r:
                append=size>0 and r.status_code==206
                if append and not r.headers.get('Content-Range','').startswith(f'bytes {size}-'): raise ValueError('Unexpected Content-Range')
                if not append: size=0
                if r.status_code==206 and not append: raise ValueError('Unexpected partial response')
                if 'text/html' in r.headers.get('Content-Type','').lower(): raise ValueError('Received HTML, not media')
                val=r.headers.get('ETag') or r.headers.get('Last-Modified')
                if val and val.startswith('W/'): val=None
                e.write(meta,{'url':url,'validator':val}); count=size
                expected=int(r.headers['Content-Length']) if r.headers.get('Content-Length','').isdigit() else None
                if expected is not None and count+expected>e.MAX_BYTES: raise ValueError('Media exceeds limit')
                with part.open('ab' if append else 'wb') as f:
                    for chunk in r.iter_content(1024*1024):
                        if not chunk: continue
                        count+=len(chunk)
                        if count>e.MAX_BYTES: raise ValueError('Media exceeds limit')
                        f.write(chunk)
                if expected is not None and count-size!=expected: raise IOError('Incomplete transfer')
                if append:
                    total=r.headers.get('Content-Range','').split('/')[-1]
                    if total.isdigit() and count!=int(total): raise IOError('Incomplete range transfer')
            pr=e.probe(part)
            if not any(x['codec_type']=='video' for x in pr.get('streams',[])): raise ValueError('No visual stream')
            if a['kind']=='video' and float(pr.get('format',{}).get('duration') or 0)<=0: raise ValueError('Invalid video duration')
            if a.get('catalog_sha1'):
                with part.open('rb') as f:
                    h=hashlib.sha1()
                    for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
                if h.hexdigest().lower()!=a['catalog_sha1'].lower(): raise ValueError('Catalog SHA-1 mismatch')
            part.replace(dest); meta.unlink(missing_ok=True); a.update(local_path=str(dest.relative_to(p)),sha256=e.digest(dest),probe=pr,downloaded_at=e.now()); return
        except (requests.RequestException,IOError,RuntimeError) as ex:
            if attempt==2: raise RuntimeError(safe_error(ex)) from None
            time.sleep(2**attempt)

def download(args):
    p,scenes,assets=e.require_project(args.project); ids=set(args.ids.split(',')) if args.ids else {s['asset_id'] for s in scenes if s.get('asset_id')}; chosen=[a for a in assets if a['id'] in ids]
    if not chosen or len(chosen)!=len(ids): raise ValueError('Missing or unknown asset ID')
    errors=[]
    for a in chosen:
        try: acquire(p,a); e.write(p/'assets.json',assets); print('Acquired',a['id'])
        except Exception as ex: errors.append({'id':a['id'],'error':safe_error(ex)}); print('Failed',a['id'],safe_error(ex))
    e.write(p/'download_errors.json',errors); return 2 if errors else 0

def main():
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest='cmd',required=True)
    sub.add_parser('doctor').set_defaults(fn=doctor)
    a=sub.add_parser('search'); a.add_argument('project'); a.add_argument('--providers',default='commons,ia,loc'); a.add_argument('--limit',type=int,choices=range(1,21),default=5); a.set_defaults(fn=search)
    a=sub.add_parser('download'); a.add_argument('project'); a.add_argument('--ids'); a.set_defaults(fn=download)
    a=ap.parse_args()
    try: return a.fn(a) or 0
    except Exception as ex: print('ERROR:',safe_error(ex),file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
