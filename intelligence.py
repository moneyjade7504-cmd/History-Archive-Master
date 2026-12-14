#!/usr/bin/env python3
"""V10: archive-first editorial intelligence, not a YouTube demand score."""
import argparse, datetime as dt, html, json, os, re, shutil, sys
from pathlib import Path
from types import SimpleNamespace as NS
from urllib.parse import urlparse, quote
import engine as e
import archive_net as net
import market_research as m
import master
ROOT=Path(__file__).resolve().parent

def https(url):
    return isinstance(url,str) and urlparse(url).scheme=='https' and bool(urlparse(url).hostname)

def years(text):
    text=str(text or '')
    found=[int(x) for x in re.findall(r'\b(?:1[0-9]{3}|20[0-9]{2})\b',text)]
    decades=re.search(r'\b((?:1[0-9]{2}|20[0-9])0)s\b',text)
    if decades: return int(decades[1]),int(decades[1])+9
    return (min(found),max(found)) if found else None

def period(t,a):
    want,actual=years(t.get('years')),years(a.get('date'))
    if not want or not actual:return 'UNKNOWN'
    if actual[0]>=want[0] and actual[1]<=want[1]:return 'IN_RANGE_METADATA'
    if actual[0]>want[1] or actual[1]<want[0]:return 'OUTSIDE_RANGE'
    return 'OVERLAP_REVIEW'

def unique_sources(rows):
    out={}
    for a in rows:
        u=a.get('source_url','')
        if https(u): out.setdefault(u.rstrip('/'),a)
    return list(out.values())

def inventory(t,rows):
    rows=unique_sources(rows)
    exact=[a for a in rows if period(t,a)=='IN_RANGE_METADATA' and not net.hard_block(a)]
    direct=[a for a in exact if a.get('kind') in ('video','image') and https(a.get('media_url'))]
    eligible=[a for a in direct if e.gate(a.get('license',''),a.get('license_url',''),a.get('restrictions',''))=='ELIGIBLE_REVIEW']
    # Counts of archive records, not proof that content/rights are valid. Score saturates quickly.
    score=min(30,10*len(exact))+min(30,15*len(direct))+min(20,10*len(eligible))+min(20,10*len({a.get('provider') for a in exact if a.get('provider')}))
    return dict(catalog_records=len(rows),date_matched=len(exact),direct_candidates=len(direct),license_candidates=len(eligible),approved_media=sum(a.get('approved') is True and a.get('rights_status')=='APPROVED' and not net.hard_block(a) for a in rows),archive_readiness=score,score_basis='Metadata only; not audience demand, permission, or verified relevance.')

def seeds(profile,tid):
    return [dict(a,approved=False,rights_status='REVIEW') for a in e.read(ROOT/'market/curated_sources.json') if a['profile']==profile and a['topic_id']==tid]

def evidence_seeds(profile,tid):
    return [x for x in e.read(ROOT/'market/evidence.json') if x['profile']==profile and x['topic_id']==tid]

def bibliography(query,limit=5):
    params={'query.bibliographic':query,'rows':limit,'select':'DOI,title,author,published,container-title,publisher,type,URL'}
    if os.getenv('CROSSREF_MAILTO'):params['mailto']=os.environ['CROSSREF_MAILTO']
    data=net.fetch('https://api.crossref.org/works',params)
    result=[]
    for item in data.get('message',{}).get('items',[]):
        doi=item.get('DOI','');title=' '.join(item.get('title',[]))
        if not doi or not title:continue
        authors=[' '.join(filter(None,[a.get('given'),a.get('family')])) for a in item.get('author',[])[:8]]
        result.append(dict(id='CR_'+net.key(doi.lower()),title=e.clean(title),source_url='https://doi.org/'+quote(doi,safe='/'),author=', '.join(authors),publication_year=(item.get('published',{}).get('date-parts',[[None]])[0] or [None])[0],publisher=item.get('publisher',''),journal=' '.join(item.get('container-title',[])),source_type='SCHOLARLY_METADATA',status='UNREAD',locator='',note='Bibliographic lead only. Read full text and record exact page before citing a claim.'))
    return result

def html_page(path,title,headers,rows,notice):
    h=lambda v:html.escape(str(v if v is not None else '—'))
    def cell(v):
        if isinstance(v,tuple) and https(v[1]):return '<a href="'+html.escape(v[1],quote=True)+'" rel="noopener noreferrer">'+h(v[0])+'</a>'
        return h(v)
    path.write_text('<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+h(title)+'</title><style>body{font:15px system-ui;max-width:1400px;margin:32px auto;padding:0 18px;color:#20252a;background:#faf9f6}table{width:100%;border-collapse:collapse;background:white}td,th{padding:12px;text-align:left;vertical-align:top;border-bottom:1px solid #ddd}th{background:#213c4e;color:white}a{color:#17577d}.note{border-left:3px solid #bd8239;padding:12px;background:#fff4df}h1{font-size:28px}td{overflow-wrap:anywhere}</style><h1>'+h(title)+'</h1><p class="note">'+h(notice)+'</p><div style="overflow-x:auto"><table><thead><tr>'+''.join('<th>'+h(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+cell(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div></html>',encoding='utf-8')

def newdir(path):
    p=Path(path)
    if p.exists() and any(p.iterdir()):raise ValueError('Use a new/empty output directory')
    p.mkdir(parents=True,exist_ok=True);return p

def opportunities(args):
    p=newdir(args.out); ps=m.profiles(); chosen=list(dict.fromkeys(args.profiles.split(',')))
    if any(k not in ps for k in chosen):raise ValueError('Unknown profile')
    results=[];errors=[]
    for k in chosen:
        for t in ps[k]['topics']:
            rows=seeds(k,t['id']); failures=[]
            if args.archives:
                for provider in args.providers.split(','):
                    try: rows.extend(net.PROVIDERS[provider](t['queries'][1],min(args.limit,5)))
                    except Exception as ex: failures.append({'profile':k,'topic':t['id'],'provider':provider,'error':net.safe_error(ex)})
                e.write(p/(k+'_'+t['id']+'_catalog.json'),unique_sources(rows))
            errors.extend(failures);info=inventory(t,rows)
            results.append(dict(profile=k,topic_id=t['id'],title=t['title'],channel=ps[k]['channel'],**info,scope=('LIVE_PARTIAL' if failures else 'LIVE_SAMPLE') if args.archives else 'CURATED_SAMPLE_ONLY',market_review='NOT_REVIEWED'))
    results.sort(key=lambda r:(-r['archive_readiness'],r['profile'],r['topic_id']))
    e.write(p/'opportunities.json',results);m.csv_write(p/'opportunities.csv',results,list(results[0]) if results else [])
    html_page(p/'opportunities.html','V10 — Ưu tiên nghiên cứu tư liệu',['Thị trường','Chủ đề','Điểm hồ sơ /100','Hồ sơ','Đúng thời kỳ (metadata)','Có link media','Đã duyệt','Phạm vi'],[[r['profile'],r['title'],r['archive_readiness'],r['catalog_records'],r['date_matched'],r['direct_candidates'],r['approved_media'],r['scope']] for r in results],'Xếp thứ tự nghiên cứu từ mẫu hồ sơ hiện có; không phải độ hot, CTR hay nhu cầu thị trường. Điểm thấp có thể do thiếu dữ liệu. Không có phim nào được phê duyệt tự động.')
    if args.market:
        try:
            status=m.scan(NS(profiles=args.profiles,topic=None,days=args.days,limit=args.limit,order='relevance',out=str(p/'market_raw')))
            if status:errors.append('YouTube scan partial; see market_raw/errors.json')
        except Exception as ex:errors.append(net.safe_error(ex))
    e.write(p/'errors.json',errors);print(p/'opportunities.html');return 2 if errors else 0

DEFAULT_BEATS=[('Apertura','¿Qué pregunta histórica puede responderse con las fuentes?','archivo original o documento de época'),('Contexto','¿Dónde y cuándo ocurre? ¿Qué fuentes fijan el contexto?','mapa o documento con fecha'),('Vida cotidiana','¿Qué muestran los objetos, imágenes o testimonios?','imagen o película de archivo'),('Contraste','¿Qué no muestran las fuentes? ¿Hay perspectivas ausentes?','documento o representación etiquetada'),('Cierre','¿Qué podemos concluir sin ir más allá de las pruebas?','fuente original y crédito')]

def build_beats(profile,tid):
    data=e.read(ROOT/'market/editorial.json');return data.get(profile+'/'+tid,dict(angle='Una historia contada a través de fuentes fechadas y sus límites',titles=[],beats=[dict(section=a,question=b,visual=c,evidence_ids=[],asset_ids=[]) for a,b,c in DEFAULT_BEATS]))

def dossier(args):
    p=newdir(args.out);t=m.topic(args.profile,args.topic);ed=build_beats(args.profile,args.topic)
    pack=p/'archive_project'; status=m.pack(NS(profile=args.profile,topic=args.topic,out=str(pack),providers=args.providers,limit=args.limit,offline=args.offline))
    assets=e.read(pack/'assets.json');refs=evidence_seeds(args.profile,args.topic); errors=[]
    if not args.offline and not args.no_bibliography:
        seen={r['source_url'] for r in refs}
        for q in t['queries'][:2]:
            try:
                for r in bibliography(q,args.limit):
                    if r['source_url'] not in seen:refs.append(r);seen.add(r['source_url'])
            except Exception as ex:errors.append(net.safe_error(ex))
    claims=[dict(id=r['id'],claim=r['claim'],status='PENDING_HUMAN_REVIEW',source_url=r['source_url'],locator=r.get('locator',''),note=r.get('note','')) for r in refs if r.get('claim')]
    e.write(p/'evidence.json',refs);e.write(p/'claim_candidates.json',claims);e.write(p/'errors.json',errors)
    inv=inventory(t,assets);e.write(p/'research_brief.json',dict(profile=args.profile,topic=t,editorial=ed,inventory=inv,scope='CURATED_SAMPLE_ONLY' if args.offline else 'LIVE_QUERY_ATTEMPTED',archive_search_errors=e.read(pack/'search_errors.json') if (pack/'search_errors.json').exists() else [],market_demand='NOT_MEASURED',production_ready=False))
    assetmap={a['id']:a for a in assets};refmap={r['id']:r for r in refs};rows=[]
    for i,b in enumerate(ed['beats'],1):
        rows.append(dict(beat=i,section=b['section'],research_question=b['question'],visual=b['visual'],evidence_ids=';'.join(x for x in b['evidence_ids'] if x in refmap),asset_ids=';'.join(x for x in b['asset_ids'] if x in assetmap),status='REVIEW_REQUIRED',timestamp='NOT_ASSIGNED'))
    m.csv_write(p/'media_plan.csv',rows,list(rows[0]));
    lines=['# Propuesta editorial — '+t['title'],'','**Enfoque:** '+ed['angle'],'','Borrador de investigación, no guion final. Las preguntas deben responderse con fuentes revisadas. Los títulos son propuestas editoriales, no resultados de demanda.','']
    lines+=['- '+x for x in ed['titles']]
    for r in rows:lines+=['',f'## {r["beat"]}. {r["section"]}',r['research_question'],'Visual: '+r['visual'],'Evidencia: '+(r['evidence_ids'] or 'Buscar y verificar'),'Archivos candidatos: '+(r['asset_ids'] or 'Buscar y verificar')]
    (p/'outline_es.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    html_page(p/'source_review.html','V10 — Hồ sơ tư liệu',['ID','Nguồn','Ngày hồ sơ','Loại','Niên đại','Quyền','Tệp gốc'],[[a['id'],(a['title'],a['source_url']),a.get('date'),a.get('kind'),period(t,a),a.get('rights_status'),('Link ứng viên',a['media_url']) if https(a.get('media_url')) else 'Chưa có link'] for a in assets],'Metadata chưa xác minh hình ảnh; không đồng nghĩa được phép sử dụng. Mở hồ sơ và kiểm tra quyền trước khi tải.')
    html_page(p/'evidence_review.html','V10 — Bằng chứng và tài liệu nghiên cứu',['ID','Nguồn','Mệnh đề cần duyệt','Vị trí','Trạng thái'],[[r['id'],(r['title'],r['source_url']),r.get('claim','Chỉ là tài liệu tham khảo'),r.get('locator',''),r.get('status','REVIEW')] for r in refs],'Hồ sơ học thuật không tự chứng minh dữ kiện. Đọc đúng đoạn, kiểm tra bối cảnh và đối chiếu nguồn độc lập.')
    print(p/'outline_es.md');return 2 if status or errors else 0

def handoff(args):
    d=Path(args.dossier);brief=e.read(d/'research_brief.json');t=brief['topic'];old=e.read(d/'archive_project/assets.json');p=newdir(args.out)
    master.init(NS(project=str(p),srt=args.srt,topic=t['title'],place=t['place'],year=t['years']))
    _,scenes,_=e.require_project(p)
    assets=[]
    for a in old:
        # Re-review in new context, never carry local paths or prior approvals across projects.
        a={k:v for k,v in a.items() if k not in ('local_path','sha256','reviewed_at','analysis','restored_path')};a.update(approved=False,rights_status='BLOCKED' if net.hard_block(a) else 'REVIEW');assets.append(a)
    e.write(p/'assets.json',assets);e.write(p/'candidates.json',{s['id']:sorted([dict(asset_id=a['id'],score=e.score(s,a)) for a in assets if not net.hard_block(a)],key=lambda x:(-x['score'],x['asset_id']))[:10] for s in scenes});shutil.copyfile(d/'evidence.json',p/'research_evidence.json');master.report(NS(project=str(p)))
    print('Real SRT project created. Claims and rights are unapproved.');return 0

def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('opportunities');p.add_argument('--profiles',default='es_history,mx_nostalgia,es_nostalgia,us_latino');p.add_argument('--out',required=True);p.add_argument('--market',action='store_true');p.add_argument('--archives',action='store_true');p.add_argument('--providers',default='commons,commons_images,loc');p.add_argument('--days',type=int,choices=range(1,366),default=90);p.add_argument('--limit',type=int,choices=range(1,51),default=10);p.set_defaults(fn=opportunities)
    p=sub.add_parser('dossier');p.add_argument('--profile',choices=m.profiles(),required=True);p.add_argument('--topic',required=True);p.add_argument('--out',required=True);p.add_argument('--offline',action='store_true');p.add_argument('--no-bibliography',action='store_true');p.add_argument('--providers',default='commons,ia,loc,commons_images,loc_documents');p.add_argument('--limit',type=int,choices=range(1,11),default=3);p.set_defaults(fn=dossier)
    p=sub.add_parser('handoff');p.add_argument('--dossier',required=True);p.add_argument('--srt',required=True);p.add_argument('--out',required=True);p.set_defaults(fn=handoff)
    a=ap.parse_args()
    try:return a.fn(a) or 0
    except Exception as ex:print('ERROR:',net.safe_error(ex),file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
