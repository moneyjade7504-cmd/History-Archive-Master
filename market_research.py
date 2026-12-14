#!/usr/bin/env python3
"""V9 market discovery and archive handoff. Competitors are never media assets."""
import argparse,csv,datetime as dt,html,json,os,re,sys
from pathlib import Path
from types import SimpleNamespace as NS
import engine as e
import archive_net as net
import master

ROOT=Path(__file__).resolve().parent
API='https://www.googleapis.com/youtube/v3/'

def profiles(): return e.read(ROOT/'market/profiles.json')
def topic(profile,tid):
    p=profiles()[profile]; return next(t for t in p['topics'] if t['id']==tid)

def yt(endpoint,params):
    key=os.environ.get('YOUTUBE_API_KEY','').strip()
    if not key: raise ValueError('YOUTUBE_API_KEY required; archive-only pack does not need it')
    return net.fetch(API+endpoint,dict(params,key=key))

def scan_topic(p,t,days,limit,order):
    cutoff=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=days)).isoformat(timespec='seconds').replace('+00:00','Z')
    data=yt('search',{'part':'snippet','type':'video','q':t['queries'][0],'regionCode':p['region'],'relevanceLanguage':p['language'],'publishedAfter':cutoff,'order':order,'maxResults':limit})
    ids=list(dict.fromkeys(i.get('id',{}).get('videoId') for i in data.get('items',[]) if i.get('id',{}).get('videoId')))
    if not ids:return []
    details=yt('videos',{'part':'snippet,statistics,contentDetails','id':','.join(ids)})
    rows=[]
    for v in details.get('items',[]):
        if v.get('id') not in ids:continue
        s=v.get('snippet',{}); stats=v.get('statistics',{}); vid=v['id']
        rows.append(dict(video_id=vid,title=s.get('title',''),channel=s.get('channelTitle',''),published_at=s.get('publishedAt',''),views=stats.get('viewCount'),likes=stats.get('likeCount'),comments=stats.get('commentCount'),duration=v.get('contentDetails',{}).get('duration',''),url='https://www.youtube.com/watch?v='+vid,region=p['region'],language=p['language'],topic_id=t['id'],query=t['queries'][0],retrieved_at=e.now(),use='RESEARCH_ONLY'))
    return rows

def csv_write(path,rows,fields):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
        for row in rows:
            # Protect spreadsheet users from formula injection in untrusted titles.
            w.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in row.items()})

def scan(args):
    if not os.getenv('YOUTUBE_API_KEY','').strip():raise ValueError('Set YOUTUBE_API_KEY before market scan')
    ps=profiles(); chosen=list(dict.fromkeys(args.profiles.split(','))); out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    if any(k not in ps for k in chosen):raise ValueError('Unknown profile')
    rows=[];errors=[]
    for k in chosen:
        for t in ps[k]['topics']:
            if args.topic and t['id']!=args.topic:continue
            try:
                for r in scan_topic(ps[k],t,args.days,args.limit,args.order):rows.append(dict(r,profile=k))
            except Exception as ex:errors.append(dict(profile=k,topic=t['id'],error=net.safe_error(ex)))
    fields='profile region language topic_id query video_id title channel published_at views likes comments duration url retrieved_at use'.split()
    csv_write(out/'competitor_videos.csv',rows,fields);e.write(out/'competitor_videos.json',rows);e.write(out/'errors.json',errors)
    e.write(out/'scan_info.json',dict(retrieved_at=e.now(),days=args.days,limit=args.limit,order=args.order,profiles=chosen,topic=args.topic,meaning='Search sample, not country-level audience or search volume. Views are global public totals. Missing counts are null. Refresh/delete API data within applicable policy retention limits.'))
    h=html.escape; table=[]
    for r in rows:
        table.append('<tr>'+''.join('<td>'+h(str(r.get(k) if r.get(k) is not None else '—'))+'</td>' for k in ('profile','topic_id','channel','published_at','views'))+'<td><a rel="noopener noreferrer" href="'+h(r['url'],quote=True)+'">'+h(r['title'])+'</a></td></tr>')
    (out/'market_review.html').write_text('<!doctype html><meta charset="utf-8"><title>Market research</title><style>body{font:16px system-ui;margin:32px}table{border-collapse:collapse}td,th{padding:10px;border-bottom:1px solid #ccc;text-align:left}</style><h1>Historical market research — YouTube Data API</h1><p>Source: YouTube. Research only. Global public totals, not market-specific demand. Do not download competitor videos. Errors: '+str(len(errors))+'</p><table><tr><th>Profile</th><th>Topic</th><th>Channel</th><th>Published</th><th>Views</th><th>Video</th></tr>'+''.join(table)+'</table>',encoding='utf-8')
    print(f'{len(rows)} video records; {len(errors)} errors; {out}');return 2 if errors else 0

def pack(args):
    t=topic(args.profile,args.topic); p=Path(args.out)
    if (p/'scenes.json').exists():raise ValueError('Choose a new output directory; existing projects are not overwritten')
    p.mkdir(parents=True,exist_ok=True); srt=p/'research_input.srt'
    srt.write_text('1\n00:00:00,000 --> 00:00:05,000\n'+t['title']+'\n',encoding='utf-8')
    master.init(NS(project=str(p),srt=str(srt),topic=t['title'],place=t['place'],year=t['years']))
    _,scenes,assets=e.require_project(p)
    # Topic brief only; not real narration. Replace with actual SRT for production.
    for s in scenes:s['queries']=t['queries']
    e.write(p/'scenes.json',scenes)
    for seed in e.read(ROOT/'market/curated_sources.json'):
        if seed['profile']==args.profile and seed['topic_id']==args.topic:
            a=net.base(seed['id'],seed['provider'],seed['title'],seed['source_url']);a.update(seed);a.update(approved=False,rights_status='REVIEW');assets.append(a)
    e.write(p/'assets.json',assets)
    providers=args.providers.split(',');
    if any(n not in net.PROVIDERS for n in providers):raise ValueError('Unknown archive provider')
    status=0
    if not args.offline:status=net.search(NS(project=str(p),providers=args.providers,limit=args.limit))
    _,scenes,assets=e.require_project(p)
    # Always include catalog seeds in the reviewer shortlist without marking them approved.
    rankfile=p/'candidates.json'; ranks=e.read(rankfile) if rankfile.exists() else {}
    for sc in scenes:
        rr=ranks.setdefault(sc['id'],[]); existing={x['asset_id'] for x in rr}
        for a in assets:
            if a['id'].startswith('CUR_') and a['id'] not in existing:rr.insert(0,{'asset_id':a['id'],'score':round(e.score(sc,a),2)})
    e.write(rankfile,ranks)
    e.write(p/'topic_brief.json',dict(profile=args.profile,topic=t,mode='offline plan' if args.offline else 'live archive catalog search',not_production_srt=True,review_required=True,film_candidates=sum(a.get('kind')=='video' for a in assets),image_candidates=sum(a.get('kind')=='image' for a in assets),catalog_leads=sum(a.get('kind')=='lead' for a in assets)))
    master.report(NS(project=str(p)))
    print('Catalog candidates only. Use master.py approve/download after review.');return status

def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('profiles');p.set_defaults(fn=lambda a:print(json.dumps(profiles(),ensure_ascii=False,indent=2)))
    p=sub.add_parser('scan');p.add_argument('--profiles',default='es_history,mx_nostalgia,es_nostalgia,us_latino');p.add_argument('--topic');p.add_argument('--days',type=int,choices=range(1,366),default=90);p.add_argument('--limit',type=int,choices=range(1,51),default=15);p.add_argument('--order',choices=['relevance','date','viewCount'],default='relevance');p.add_argument('--out',required=True);p.set_defaults(fn=scan)
    p=sub.add_parser('pack');p.add_argument('--profile',choices=profiles(),required=True);p.add_argument('--topic',required=True);p.add_argument('--out',required=True);p.add_argument('--providers',default='commons,ia,loc,commons_images,loc_documents');p.add_argument('--limit',type=int,choices=range(1,11),default=3);p.add_argument('--offline',action='store_true');p.set_defaults(fn=pack)
    a=ap.parse_args()
    try:return a.fn(a) or 0
    except Exception as ex:print('ERROR:',net.safe_error(ex),file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
