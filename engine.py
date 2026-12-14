#!/usr/bin/env python3
"""History Archive Master 2.0: explicit approval, provenance, local rendering."""
import argparse,csv,datetime,hashlib,html,json,math,os,re,shutil,subprocess,sys,time,unicodedata
from pathlib import Path
from urllib.parse import urlencode,urlparse,quote
from urllib.request import Request,urlopen

UA=os.environ.get('ARCHIVE_USER_AGENT','HistoryArchiveMaster/2.0 (local documentary research; contact via ARCHIVE_USER_AGENT)')
MAX_BYTES=500*1024*1024

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,x): Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def clean(x): return ' '.join(html.unescape(re.sub(r'<[^>]*>',' ',str(x or ''))).split())
def norm(x): return ''.join(c for c in unicodedata.normalize('NFKD',str(x).lower()) if not unicodedata.combining(c))
def words(x): return set(re.findall(r'\b\w{3,}\b',norm(x)))-set('que una los las del por para con como sus este esta entre desde sobre pero más the and from were with years'.split())
def fetch(url,params):
    req=Request(url+'?'+urlencode(params),headers={'User-Agent':UA,'Accept':'application/json'})
    with urlopen(req,timeout=20) as r: return json.load(r)
def seconds(s):
    h,m,z=s.replace(',','.').split(':'); return int(h)*3600+int(m)*60+float(z)
def srt_parse(path):
    raw=Path(path).read_text(encoding='utf-8-sig').replace('\r',''); out=[]
    for block in re.split(r'\n\s*\n',raw.strip()):
        lines=block.splitlines(); idx=next((i for i,l in enumerate(lines) if '-->' in l),None)
        if idx is None: raise ValueError('Invalid SRT block: '+block[:80])
        a,b=lines[idx].split('-->'); start,end=seconds(a.strip()),seconds(b.strip().split()[0]); text=clean(' '.join(lines[idx+1:]))
        if start<0 or end<=start or not text or (out and start<out[-1]['end']-.001): raise ValueError('Invalid or overlapping SRT cue')
        out.append(dict(start=start,end=end,text=text))
    if not out: raise ValueError('Empty SRT')
    return out

def plan_scenes(cues,topic,place,year):
    # Group adjacent cues by time, never invent word-level timestamps. Split long cues into visual holds.
    groups=[]
    for c in cues:
        if groups and c['start']-groups[-1]['end']<=.35 and c['end']-groups[-1]['start']<=6 and c['start']>=10:
            groups[-1]['end']=c['end']; groups[-1]['text']+=' '+c['text']
        else: groups.append(c.copy())
    result=[]
    for g in groups:
        a=g['start']; end=g['end']
        while a<end-1e-6:
            limit=2.5 if a<10 else 6; b=min(end,a+limit,10 if a<10 else end)
            text=g['text']; keywords=' '.join(sorted(words(text),key=lambda w:(-len(w),w))[:5])
            result.append(dict(id=f'SC{len(result)+1:04}',start=round(a,3),end=round(b,3),narration=text,place=place,year=year,queries=list(dict.fromkeys([f'{place} {year} {keywords}'.strip(),f'{topic} {place} {year}'.strip()])),asset_id='',clip_in=None,clip_out=None,visual_review=False,match_note=''))
            a=b
    return result

def gate(license_name,license_url='',restrictions=''):
    n=norm(license_name); u=license_url.lower(); r=norm(restrictions)
    if re.search(r'\b(?:nc|nd)\b|non.?commercial|no.?derivatives|all rights reserved',n+' '+u): return 'BLOCKED'
    if r.strip() and r.strip() not in ('none','no','false'): return 'REVIEW'
    if 'by-sa' in n or '/by-sa/' in u or 'sharealike' in n: return 'REVIEW'
    if ('creativecommons.org/publicdomain/zero/' in u and ('cc0' in n or 'zero' in n)) or ('creativecommons.org/publicdomain/mark/' in u and ('public domain' in n or 'pdm' in n)) or ('/licenses/by/' in u and re.search(r'\bcc by\b|attribution',n)): return 'ELIGIBLE_REVIEW'
    return 'REVIEW'

def commons(query,limit):
    data=fetch('https://commons.wikimedia.org/w/api.php',dict(action='query',format='json',generator='search',gsrnamespace=6,gsrsearch=query,gsrlimit=limit,prop='imageinfo',iiprop='url|mime|size|extmetadata|mediatype',iiurlwidth=1600))
    if 'error' in data: raise RuntimeError(str(data['error']))
    for p in data.get('query',{}).get('pages',{}).values():
        if not p.get('imageinfo'): continue
        i=p['imageinfo'][0]; m=i.get('extmetadata',{}); val=lambda k:clean(m.get(k,{}).get('value',''))
        mime=i.get('mime',''); kind='video' if mime.startswith('video/') else 'image' if mime in ('image/jpeg','image/png','image/webp','image/tiff') else 'document'
        yield dict(id='WC'+str(p['pageid']),provider='Wikimedia Commons',title=p['title'],source_url=i.get('descriptionurl',''),media_url=i.get('url',''),kind=kind,creator=val('Artist'),archive=val('Credit'),date=val('DateTimeOriginal'),description=val('ImageDescription'),license=val('LicenseShortName'),license_url=val('LicenseUrl'),restrictions=val('Restrictions'),rights_evidence=i.get('descriptionurl',''),rights_status=gate(val('LicenseShortName'),val('LicenseUrl'),val('Restrictions')),width=i.get('width'),height=i.get('height'),retrieved_at=now(),approved=False,review_note='',provenance='UNVERIFIED')

def loc(query,limit):
    data=fetch('https://www.loc.gov/search/',dict(fo='json',q=query,c=limit))
    for p in data.get('results',[]):
        url=p.get('id') or p.get('url') or ''; ident=hashlib.sha256(url.encode()).hexdigest()[:12]
        if not url: continue
        yield dict(id='LOC'+ident,provider='Library of Congress',title=clean(p.get('title')),source_url=url,media_url='',kind='lead',creator=clean(p.get('contributor')),archive='Library of Congress',date=clean(p.get('date')),description=clean(p.get('description')),license='',license_url='',restrictions='',rights_evidence=url,rights_status='REVIEW',retrieved_at=now(),approved=False,review_note='Open item rights and original media; search result only',provenance='UNVERIFIED')

def score(scene,asset):
    q=words(' '.join(scene['queries'])); a=words(' '.join(str(asset.get(k,'')) for k in ('title','description','date'))); lexical=round(65*len(q&a)/max(1,len(q)))
    y=re.findall(r'\b(?:1[0-9]{3}|20[0-9]{2})\b',str(scene.get('year',''))); dates=re.findall(r'\b(?:1[0-9]{3}|20[0-9]{2})\b',str(asset.get('date',''))); temporal=25 if set(y)&set(dates) else 0
    return lexical+temporal+(10 if asset['kind'] in ('image','video') else 0)
def require_project(path):
    p=Path(path); return p,read(p/'scenes.json'),read(p/'assets.json')
def init(args):
    p=Path(args.project); p.mkdir(parents=True,exist_ok=True)
    if (p/'scenes.json').exists(): raise ValueError('Project exists; choose a new directory')
    write(p/'scenes.json',plan_scenes(srt_parse(args.srt),args.topic,args.place,args.year)); write(p/'assets.json',[]); shutil.copyfile(args.srt,p/'input.srt'); print('Project created:',p)
def search(args):
    p,scenes,assets=require_project(args.project); byid={a['id']:a for a in assets}; cache={}; errors=[]; rankings={}
    providers={'commons':commons,'loc':loc}; names=args.providers.split(',')
    for s in scenes:
        ids=set()
        for q in s['queries']:
            for n in names:
                key=(n,q)
                if key not in cache:
                    try: cache[key]=list(providers[n](q,args.limit))
                    except Exception as e: errors.append(dict(provider=n,query=q,error=str(e))); cache[key]=[]
                    time.sleep(.25)
                for a in cache[key]:
                    byid.setdefault(a['id'],a); ids.add(a['id'])
        rankings[s['id']]=sorted([dict(asset_id=i,score=score(s,byid[i])) for i in ids],key=lambda r:-r['score'])[:10]
    write(p/'assets.json',list(byid.values())); write(p/'candidates.json',rankings); write(p/'search_errors.json',errors); print(f'{len(byid)} records; {len(errors)} search errors. Review candidates before approval.'); return 2 if errors else 0

def validate(s,a):
    if a.get('rights_status')!='APPROVED' or a.get('approved') is not True or not all(a.get(k) for k in ('source_url','rights_evidence','license','review_note','creator','provenance')): raise ValueError(f'{s["id"]}: rights approval/evidence incomplete')
    if a['provenance'] not in ('ARCHIVE_ORIGINAL','PERIOD_ARTIFACT','LATER_ARTWORK','MODERN_SITE','DRAMATIZATION','AI_RECONSTRUCTION','TEST_ONLY'): raise ValueError('Unknown provenance')
    if not s.get('visual_review') or not s.get('match_note'): raise ValueError(f'{s["id"]}: visual/date match unreviewed')
    if a['kind'] not in ('image','video'): raise ValueError('Unsupported media type')
    if gate(a['license'],a.get('license_url',''),a.get('restrictions',''))=='BLOCKED': raise ValueError('Restricted license')
    if a['kind']=='video' and (s.get('clip_in') is None or s.get('clip_out') is None or s['clip_in']<0 or s['clip_out']-s['clip_in']+0.04<s['end']-s['start']): raise ValueError('Reviewed clip in/out required; must cover scene')

def selected(scenes,assets):
    idx={a['id']:a for a in assets}
    for s in scenes:
        a=idx.get(s['asset_id']);
        if not a: raise ValueError(s['id']+': no selected asset')
        validate(s,a); yield s,a

def run(cmd): subprocess.run([str(x) for x in cmd],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def probe(path): return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def download(args):
    p,scenes,assets=require_project(args.project); pairs=list(selected(scenes,assets)); d=p/'originals'; d.mkdir(exist_ok=True)
    for a in {a['id']:a for _,a in pairs}.values():
        if a.get('local_path') and (p/a['local_path']).is_file(): continue
        url=a.get('media_url',''); u=urlparse(url)
        if u.scheme!='https' or not u.hostname: raise ValueError('HTTPS direct media link required')
        ext=Path(u.path).suffix.lower(); dest=d/(re.sub(r'[^\w-]','_',a['id'])+ext); temp=dest.with_suffix(dest.suffix+'.part')
        try:
            with urlopen(Request(url,headers={'User-Agent':UA}),timeout=60) as r,open(temp,'wb') as f:
                if urlparse(r.geturl()).scheme!='https': raise ValueError('Non HTTPS redirect')
                total=0
                for chunk in iter(lambda:r.read(1024*1024),b''):
                    total+=len(chunk)
                    if total>MAX_BYTES: raise ValueError('File too large')
                    f.write(chunk)
            pr=probe(temp); streams=pr.get('streams',[])
            if not any(x['codec_type']=='video' for x in streams): raise ValueError('No visual stream')
            temp.replace(dest); a['local_path']=str(dest.relative_to(p)); a['sha256']=digest(dest); a['probe']=pr; write(p/'assets.json',assets)
        finally: temp.unlink(missing_ok=True)
    print('Approved media acquired; originals retained')

def export(p,scenes,assets):
    for name,rows in [('scene_media_map.csv',scenes),('asset_manifest.csv',assets)]:
        keys=sorted(set().union(*(r.keys() for r in rows))) if rows else ['id']
        with open(p/name,'w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)
    ids={s['asset_id'] for s in scenes}; lines=['# Fuentes y créditos','', 'Material seleccionado; la autorización requiere revisión humana.']
    for a in assets:
        if a['id'] in ids: lines += ['',f'- {a["title"]} — {a.get("creator","")} / {a.get("archive","")}. {a.get("license","")}. {a.get("source_url","")} {a.get("license_url","")}']
    (p/'credits_es.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (p/'rights_review.md').write_text('# Rights review\n'+'\n'.join(f'- {a["id"]}: {a["rights_status"]} — {a.get("review_note", "")}' for a in assets),encoding='utf-8')

def render(args):
    from PIL import Image,ImageDraw,ImageFont
    p,scenes,assets=require_project(args.project); pairs=list(selected(scenes,assets)); work=p/'render_work'; work.mkdir(exist_ok=True); parts=[]; prev=0
    fps=25; w,h=(1920,1080) if getattr(args,'resolution','720p')=='1080p' else (1280,720)
    fontpath=Path(args.font) if args.font else Path('C:/Windows/Fonts/arial.ttf') if os.name=='nt' else Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    try: font=ImageFont.truetype(str(fontpath),round(24*w/1280)); big=ImageFont.truetype(str(fontpath),round(34*w/1280))
    except OSError: font=ImageFont.load_default(); big=font
    def segment(src,overlay,dur,out,kind,start=0):
        frames=max(1,round(dur*fps)); cmd=['ffmpeg','-y','-v','error','-filter_complex_threads','1']
        if kind=='image': cmd+=['-i',src]
        else: cmd+=['-ss',str(start),'-i',src]
        cmd+=['-loop','1','-i',overlay]
        base=f'scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x181818,setsar=1'
        # Subtle zoom for stills, within a padded frame; footage remains native speed.
        if kind=='image': base+=f',zoompan=z=1+0.04*on/{frames}:x=iw/2-iw/zoom/2:y=ih/2-ih/zoom/2:d={frames}:s={w}x{h}:fps={fps}'
        else: base+=f',fps={fps}'
        cmd+=['-filter_complex',f'[0:v]{base}[v];[v][1:v]overlay=0:0:shortest=1[vout]','-map','[vout]','-frames:v',str(frames),'-an','-c:v','libx264','-threads','2','-preset','fast','-crf','20','-pix_fmt','yuv420p',out]; run(cmd)
    def overlay(path,label,credit):
        im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im); d.rectangle((0,h-round(96*w/1280),w,h),fill=(0,0,0,205)); d.text((28,h-round(88*w/1280)),label[:82],font=big,fill='white'); d.text((28,h-round(43*w/1280)),credit[:100],font=font,fill=(230,230,230,255)); im.save(path)
    for s,a in pairs:
        if a['provenance']=='TEST_ONLY' and not args.test: raise ValueError('Synthetic fixtures cannot be rendered as documentary')
        path=p/a.get('local_path','');
        if not path.is_file(): raise ValueError('Missing local asset '+a['id'])
        if a.get('sha256') and digest(path)!=a['sha256']: raise ValueError('Original hash mismatch')
        dur=s['end']-s['start']; gap=round(s['start']*fps)-round(prev*fps)
        if gap<0: raise ValueError('Overlapping scenes')
        if gap:
            gap_img=work/'gap.png'; Image.new('RGB',(w,h),(20,20,20)).save(gap_img); ov=work/'gap_overlay.png'; overlay(ov,'',''); dest=work/f'gap_{s["id"]}.mp4'; segment(gap_img,ov,gap/fps,dest,'image'); parts.append(dest)
        if a['kind']=='video':
            actual=float(probe(path)['format'].get('duration',0));
            if s['clip_out']>actual+.05: raise ValueError('Clip out exceeds original')
        labels={'ARCHIVE_ORIGINAL':'Archivo histórico','PERIOD_ARTIFACT':'Documento de época','LATER_ARTWORK':'Representación posterior','MODERN_SITE':'Vista actual','DRAMATIZATION':'Dramatización','AI_RECONSTRUCTION':'Recreación con IA','TEST_ONLY':'PRUEBA TÉCNICA — NO ES ARCHIVO'}
        ov=work/(s['id']+'.png'); overlay(ov,labels[a['provenance']]+' | '+str(a.get('date','')),f'{a["id"]} · {a["creator"]} · {a["license"]}'); dest=work/(s['id']+'.mp4'); segment(path,ov,(round(s['end']*fps)-round(s['start']*fps))/fps,dest,a['kind'],s.get('clip_in') or 0); parts.append(dest); prev=s['end']
    concat=work/'concat.txt'; concat.write_text('\n'.join("file '"+x.name+"'" for x in parts)+'\n'); silent=work/'silent.mp4'; run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',concat,'-c','copy',silent]); final=p/('TECHNICAL_TEST.mp4' if args.test else 'documentary.mp4')
    if args.audio: run(['ffmpeg','-y','-v','error','-i',silent,'-i',args.audio,'-map','0:v:0','-map','1:a:0','-af','apad','-c:v','copy','-c:a','aac','-t',str(round(prev*fps)/fps),final])
    else: shutil.copyfile(silent,final)
    export(p,scenes,assets); print('Rendered:',final)

def main():
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('init'); a.add_argument('project'); a.add_argument('--srt',required=True); a.add_argument('--topic',required=True); a.add_argument('--place',default=''); a.add_argument('--year',default=''); a.set_defaults(fn=init)
    a=sub.add_parser('search'); a.add_argument('project'); a.add_argument('--providers',default='commons,loc'); a.add_argument('--limit',type=int,default=5,choices=range(1,21)); a.set_defaults(fn=search)
    a=sub.add_parser('download'); a.add_argument('project'); a.set_defaults(fn=download)
    a=sub.add_parser('render'); a.add_argument('project'); a.add_argument('--audio'); a.add_argument('--font'); a.add_argument('--test',action='store_true'); a.set_defaults(fn=render)
    a=sub.add_parser('export'); a.add_argument('project'); a.set_defaults(fn=lambda a:export(*require_project(a.project)))
    a=ap.parse_args()
    try: return a.fn(a) or 0
    except subprocess.CalledProcessError as e: print(e.stderr.decode(errors='replace')[-2000:],file=sys.stderr); return 1
    except Exception as e: print('ERROR:',e,file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
