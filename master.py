#!/usr/bin/env python3
"""History Archive Master: review-first documentary production CLI."""
import argparse, base64, csv, html, json, math, os, re, shutil, sqlite3, subprocess, sys
from pathlib import Path
from contextlib import closing
from types import SimpleNamespace as NS
import requests
from PIL import Image, ImageDraw, ImageFont
import engine as e
import archive_net as net

VERSION='9.0.0'
PROVENANCE=('ARCHIVE_ORIGINAL','PERIOD_ARTIFACT','LATER_ARTWORK','MODERN_SITE','DRAMATIZATION','AI_RECONSTRUCTION','TEST_ONLY')

def project(path): return e.require_project(path)
def asset(assets,id):
    a=next((a for a in assets if a['id']==id),None)
    if a is None: raise ValueError('Unknown asset: '+id)
    return a

def safe_id(id):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',id): raise ValueError('Invalid ID')
    return id

def local(p,a):
    f=(p/a.get('local_path','')).resolve()
    if not f.is_relative_to(p.resolve()) or not f.is_file(): raise ValueError('Missing/unsafe local file: '+a['id'])
    if not a.get('sha256') or e.digest(f)!=a['sha256']: raise ValueError('Missing or mismatched SHA-256: '+a['id'])
    return f

def save(p,scenes,assets):
    e.write(p/'assets.json',assets); e.write(p/'scenes.json',scenes); e.export(p,scenes,assets)

def init(args):
    e.init(args); p,ss,aa=project(args.project)
    # Use scene-specific explicit years where present, otherwise topic range.
    for s in ss:
        ys=re.findall(r'\b(?:1[0-9]{3}|20[0-9]{2})\b',s['narration'])
        if ys:
            s['year']='-'.join(dict.fromkeys(ys)); s['queries'].insert(0,f"{s['place']} {s['year']} {s['narration']}")
    save(p,ss,aa)
    e.write(p/'claims.json',[dict(id=s['id'],claim=s['narration'],status='UNREVIEWED',sources=[],note='') for s in ss])

def search(args):
    # V3 film adapters plus Commons images and LOC general documents.
    return net.search(args)

def approve(args):
    p,ss,aa=project(args.project); a=asset(aa,args.id)
    if a.get('rights_status')=='BLOCKED' or net.hard_block(a): raise ValueError('Blocked asset; cannot override in CLI')
    a.update(license=args.license,license_url=args.license_url,rights_evidence=args.evidence,creator=args.creator,review_note=args.note,rights_status='APPROVED',approved=True,reviewed_at=e.now(),provenance=args.provenance)
    if not all(str(a.get(k,'')).strip() for k in ['license','rights_evidence','creator','review_note','source_url']): raise ValueError('Complete rights fields required')
    if net.hard_block(a): raise ValueError('Restricted rights')
    save(p,ss,aa)

def import_media(args):
    p,ss,aa=project(args.project); id=safe_id(args.id); src=Path(args.file).resolve()
    if any(a['id']==id for a in aa): raise ValueError('ID exists')
    if not src.is_file(): raise ValueError('Missing source file')
    kind=net.media_kind(str(src)); pr=e.probe(src)
    if kind not in ('image','video') or not any(x['codec_type']=='video' for x in pr.get('streams',[])): raise ValueError('Unsupported visual media')
    d=p/'originals'; d.mkdir(exist_ok=True); dest=d/(id+src.suffix.lower()); shutil.copy2(src,dest)
    a=net.base(id,'Local import',args.title,args.source,kind=kind,creator=args.creator,date=args.date,description=args.description,provenance=args.provenance,local_path=str(dest.relative_to(p)),sha256=e.digest(dest),probe=pr)
    aa.append(a); save(p,ss,aa)

def visual_model(frame,model):
    # Local-only vision adapter; never infers historic authenticity or rights.
    s=requests.Session(); s.trust_env=False
    with s.post('http://127.0.0.1:11434/api/generate',json={'model':model,'stream':False,'format':'json','prompt':'Describe visible objects, actions, setting and shot type in Spanish. Return JSON with description and tags (array of short strings). Do not infer date, nationality, identity, rights or authenticity.','images':[base64.b64encode(frame.read_bytes()).decode()]},timeout=(5,180)) as r:
        r.raise_for_status(); out=json.loads(r.json()['response'])
    return {'description':str(out.get('description',''))[:1200],'tags':[str(x)[:100] for x in out.get('tags',[])[:30]] if isinstance(out.get('tags'),list) else []}

def shot_cuts(path,duration,threshold=.35):
    cmd=['ffmpeg','-hide_banner','-nostats','-i',str(path),'-an','-vf',f"scale=320:-2,select='gt(scene,{threshold})',showinfo",'-f','null','-']
    result=subprocess.run(cmd,capture_output=True,text=True,errors='replace',check=True)
    pts=[float(x) for x in re.findall(r'pts_time:([0-9.]+)',result.stderr)]
    return [0.0]+sorted(set(round(t,3) for t in pts if .1<t<duration-.1))+[duration]

def analyze(args):
    p,ss,aa=project(args.project); ids=args.ids.split(',') if args.ids else [a['id'] for a in aa if a.get('local_path')]; d=p/'analysis'; d.mkdir(exist_ok=True)
    if not ids: raise ValueError('No acquired media')
    index=[]; errors=[]
    for id in ids:
        try:
            a=asset(aa,id); f=local(p,a); pr=e.probe(f); stream=next(x for x in pr['streams'] if x['codec_type']=='video'); duration=float(pr['format'].get('duration') or 0) if a['kind']=='video' else 0
            if a['kind']=='video' and (duration<=0 or not math.isfinite(duration)): raise ValueError('Invalid duration')
            cuts=shot_cuts(f,duration) if duration else [0,0]; clips=[]
            for start,end in zip(cuts,cuts[1:]):
                # Short windows for practical selection; sampling never certifies full clips.
                while True:
                    stop=min(end,start+args.window); clips.append((start,stop))
                    if stop>=end: break
                    start=stop
            clips=clips[:args.max_clips]; tiles=[]
            for i,(start,end) in enumerate(clips):
                mid=(start+end)/2; dest=d/f'{safe_id(id)}_{i:04}.jpg'
                e.run(['ffmpeg','-y','-v','error','-ss',str(mid),'-i',f,'-frames:v','1','-vf','scale=480:-2','-q:v','3',dest]); row={'asset_id':id,'clip_in':round(start,3),'clip_out':round(end,3),'sample_time':round(mid,3),'frame':str(dest.relative_to(p)),'description':'','tags':[],'visual_review':False}
                if args.model:
                    try: row.update(visual_model(dest,args.model)); row['model']=args.model
                    except Exception as ex: errors.append({'id':id,'frame':dest.name,'error':str(ex)})
                index.append(row); tiles.append((dest,row))
            # Page-size contact sheets, not screenshots of every frame.
            for j in range(0,len(tiles),24):
                subset=tiles[j:j+24]; sheet=Image.new('RGB',(960,math.ceil(len(subset)/3)*206),(24,24,24)); draw=ImageDraw.Draw(sheet)
                for k,(path,row) in enumerate(subset):
                    with Image.open(path) as im:
                        im.thumbnail((310,174)); x=(k%3)*320; y=(k//3)*206; sheet.paste(im,(x+(310-im.width)//2,y)); draw.text((x+5,y+177),f'{row["clip_in"]:.2f} - {row["clip_out"]:.2f}s',fill='white')
                sheet.save(d/f'{id}_contact_{j//24+1:02}.jpg')
            a['analysis_sha256']=a['sha256']; a['analysis_quality']={'width':stream.get('width'),'height':stream.get('height'),'duration':duration,'sampled_clips':len(clips),'truncated':len(clips)==args.max_clips}
        except Exception as ex: errors.append({'id':id,'error':str(ex)})
    e.write(d/'clips.json',index); e.write(d/'errors.json',errors); save(p,ss,aa); print(f'{len(index)} clips, {len(errors)} analysis errors'); return 2 if errors else 0

def suggest(args):
    p,ss,aa=project(args.project); idx={a['id']:a for a in aa}; clips=e.read(p/'analysis/clips.json'); used={s['asset_id'] for s in ss if s.get('asset_id')}; output={}
    for s in ss:
        candidates=[]; dur=s['end']-s['start']; q=e.words(s['narration'])
        for c in clips:
            a=idx.get(c['asset_id']);
            if not a or a.get('analysis_sha256')!=a.get('sha256') or a.get('rights_status')!='APPROVED' or not a.get('approved') or net.hard_block(a): continue
            if a['provenance']=='TEST_ONLY' and not args.test: continue
            if a['kind']=='video' and c['clip_out']-c['clip_in']+.001<dur: continue
            visual=e.words(c.get('description','')+' '+' '.join(c.get('tags',[]))); overlap=round(30*len(q&visual)/max(1,len(q)))
            candidates.append({**c,'score':e.score(s,a)+overlap-(10 if a['id'] in used else 0),'suggested_out':round(c['clip_in']+dur,3) if a['kind']=='video' else None,'visual_review':False})
        output[s['id']]=sorted(candidates,key=lambda x:(-x['score'],x['asset_id'],x['clip_in']))[:5]
    e.write(p/'clip_suggestions.json',output); print('Suggestions saved; no automatic approval')

def select(args):
    p,ss,aa=project(args.project); a=asset(aa,args.id); local(p,a); s=next((s for s in ss if s['id']==args.scene),None)
    if s is None: raise ValueError('Unknown scene')
    if not args.note.strip() or not all(math.isfinite(x) for x in (args.start,args.end)): raise ValueError('Valid review and clip bounds required')
    if net.hard_block(a): raise ValueError('Blocked asset')
    updated=dict(s,asset_id=a['id'],visual_review=True,match_note=args.note,clip_in=args.start if a['kind']=='video' else None,clip_out=args.end if a['kind']=='video' else None)
    e.validate(updated,a)
    if a['kind']=='video' and args.end>float(e.probe(local(p,a))['format']['duration'])+.01: raise ValueError('Clip exceeds source')
    s.update(updated); save(p,ss,aa)

def restore(args):
    p,ss,aa=project(args.project); a=asset(aa,args.id); src=local(p,a)
    if a.get('rights_status')!='APPROVED' or not a.get('approved') or net.hard_block(a): raise ValueError('Rights approval required')
    if a['kind']!='video': raise ValueError('Restoration supports video only')
    d=p/'derivatives'; d.mkdir(exist_ok=True); out=d/(safe_id(a['id'])+'_restored.mp4')
    # Conservative optional denoise; no synthetic frames, colorization or invented details.
    vf=f'hqdn3d=1.5:1.5:3:3,scale=w={args.width}:h=-2:flags=lanczos,setsar=1'
    e.run(['ffmpeg','-y','-v','error','-i',src,'-vf',vf,'-an','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p',out]); a['restored_path']=str(out.relative_to(p)); a['restored_sha256']=e.digest(out); a['restoration_note']='Denoise and Lanczos rescale; no AI reconstruction; audio removed'; save(p,ss,aa); print(out)

def library(args):
    db=Path(args.db); db.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(db)) as con, con:
        con.execute('CREATE TABLE IF NOT EXISTS media (sha256 TEXT PRIMARY KEY, title TEXT, source TEXT, path TEXT, metadata TEXT, updated TEXT)')
        if args.action=='index':
            if not args.project: raise ValueError('--project required for indexing')
            p,ss,aa=project(args.project); count=0
            for a in aa:
                if not a.get('local_path'): continue
                f=local(p,a); con.execute('INSERT OR REPLACE INTO media VALUES(?,?,?,?,?,?)',(a['sha256'],a['title'],a.get('source_url',''),str(f),json.dumps(a,ensure_ascii=False),e.now())); count+=1
            print(f'{count} records indexed (deduplicated by SHA-256)')
        else:
            for r in con.execute('SELECT title,source,path,sha256 FROM media WHERE title LIKE ? OR metadata LIKE ? ORDER BY updated DESC LIMIT 100',('%'+args.query+'%','%'+args.query+'%')): print(json.dumps(dict(zip(('title','source','path','sha256'),r)),ensure_ascii=False))

def claim(args):
    p,ss,aa=project(args.project); f=p/'claims.json'; rows=e.read(f); row=next((r for r in rows if r['id']==args.scene),None)
    if row is None: raise ValueError('Unknown claim')
    if args.status=='VERIFIED' and (not args.source or not args.note.strip() or not all(x.startswith('https://') for x in args.source)): raise ValueError('Source and note required')
    row.update(status=args.status,sources=args.source or [],note=args.note,reviewed_at=e.now()); e.write(f,rows)
    export_claims(p,rows)

def export_claims(p,rows):
    lines=['# Fuentes de las afirmaciones','', 'Estado registrado por el revisor humano; no equivale a una verificación independiente.']
    for r in rows:
        lines += ['',f'## {r["id"]} — {r["status"]}',r.get('claim',''),r.get('note',''),*['- '+x for x in r.get('sources',[])]]
    (p/'claims_es.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def report(args):
    p,ss,aa=project(args.project); save(p,ss,aa); idx={a['id']:a for a in aa}; ranks=e.read(p/'candidates.json') if (p/'candidates.json').exists() else {}; claims=e.read(p/'claims.json') if (p/'claims.json').exists() else []
    export_claims(p,claims)
    h=html.escape; rows=[]
    for s in ss:
        links=[]
        for c in ranks.get(s['id'],[])[:5]:
            a=idx.get(c['asset_id'],{}); url=a.get('source_url',''); link=f'<a href="{h(url,quote=True)}" target="_blank" rel="noopener noreferrer">{h(str(a.get("title","")))}</a>' if url.startswith('https://') else h(str(a.get('title',''))); links.append(f'{h(c["asset_id"])} · {c["score"]} · {h(a.get("rights_status",""))} · {link}')
        rows.append(f'<tr><td>{h(s["id"])}<br>{s["start"]:.2f}–{s["end"]:.2f}s</td><td>{h(s["narration"])}</td><td>{h(s.get("asset_id") or "PENDING")}</td><td>{"<br>".join(links)}</td></tr>')
    out=p/'review.html'; out.write_text('<!doctype html><meta charset="utf-8"><title>History Archive Review</title><style>body{font:16px system-ui;margin:32px;background:#faf8f3;color:#272727}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccc;padding:12px;text-align:left;vertical-align:top}a{color:#12578c}</style><h1>Historical archive review</h1><p>Metadata suggestions only. No automatic rights or fact approval.</p><p>'+str(len(ss))+' scenes · '+str(len(aa))+' assets · '+str(sum(c['status']=='VERIFIED' for c in claims))+' verified claim blocks</p><table><tr><th>Scene</th><th>Narration</th><th>Selected</th><th>Candidates</th></tr>'+''.join(rows)+'</table>',encoding='utf-8'); print(out)

def render(args):
    p,ss,aa=project(args.project)
    for s,a in e.selected(ss,aa):
        local(p,a)
        if net.hard_block(a): raise ValueError('Restricted asset')
    if not args.test:
        f=p/'claims.json'; rows=e.read(f) if f.exists() else []; verified={r['id'] for r in rows if r['status']=='VERIFIED' and r.get('sources') and r.get('note')}
        if any(s['id'] not in verified for s in ss): raise ValueError('Every narration block needs evidence review before final render')
    result=e.render(args)
    if (p/'claims.json').exists(): export_claims(p,e.read(p/'claims.json'))
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--version',action='version',version=VERSION); sub=ap.add_subparsers(dest='cmd',required=True)
    def cmd(name,fn,project_arg=True):
        x=sub.add_parser(name); x.set_defaults(fn=fn)
        if project_arg:x.add_argument('project')
        return x
    cmd('doctor',net.doctor,False)
    x=cmd('init',init); x.add_argument('--srt',required=True); x.add_argument('--topic',required=True); x.add_argument('--place',default=''); x.add_argument('--year',default='')
    x=cmd('search',search); x.add_argument('--providers',default='commons,ia,loc,commons_images,loc_documents'); x.add_argument('--limit',type=int,choices=range(1,21),default=3)
    x=cmd('approve',approve); x.add_argument('id');
    for k in ['license','license-url','evidence','creator','note']:x.add_argument('--'+k,required=True)
    x.add_argument('--provenance',choices=PROVENANCE,required=True)
    x=cmd('download',net.download); x.add_argument('--ids',required=True)
    x=cmd('import',import_media); x.add_argument('id'); x.add_argument('file'); x.add_argument('--title',required=True); x.add_argument('--source',required=True); x.add_argument('--creator',required=True); x.add_argument('--date',default=''); x.add_argument('--description',default=''); x.add_argument('--provenance',choices=PROVENANCE,required=True)
    x=cmd('analyze',analyze); x.add_argument('--ids'); x.add_argument('--window',type=float,choices=[3,4,5,6,8,10,15,20],default=8); x.add_argument('--max-clips',type=int,choices=range(1,501),default=100); x.add_argument('--model')
    x=cmd('suggest',suggest); x.add_argument('--test',action='store_true')
    x=cmd('select',select); x.add_argument('scene'); x.add_argument('id'); x.add_argument('--start',type=float,default=0); x.add_argument('--end',type=float,default=0); x.add_argument('--note',required=True)
    x=cmd('restore',restore); x.add_argument('id'); x.add_argument('--width',type=int,choices=[720,1280,1920,3840],default=1920)
    x=cmd('library',library,False); x.add_argument('action',choices=['index','search']); x.add_argument('--project'); x.add_argument('--db',default='library/media.sqlite3'); x.add_argument('--query',default='')
    x=cmd('claim',claim); x.add_argument('scene'); x.add_argument('--status',choices=['VERIFIED','DISPUTED','UNREVIEWED'],required=True); x.add_argument('--source',action='append'); x.add_argument('--note',default='')
    cmd('report',report); x=cmd('render',render); x.add_argument('--audio'); x.add_argument('--font'); x.add_argument('--resolution',choices=['720p','1080p'],default='1080p'); x.add_argument('--test',action='store_true')
    args=ap.parse_args()
    try: return args.fn(args) or 0
    except subprocess.CalledProcessError as ex: print('FFmpeg error:',str(ex.stderr)[-1200:],file=sys.stderr); return 1
    except Exception as ex: print('ERROR:',net.safe_error(ex),file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
