"""Create synthetic fixtures and exercise the actual FFmpeg pipeline; no archive footage."""
import sys, subprocess, math, wave, struct
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import master as m
import engine as e
from types import SimpleNamespace as NS
p=Path(sys.argv[1] if len(sys.argv)>1 else 'artifacts/technical_demo').resolve(); p.mkdir(parents=True,exist_ok=True)
if (p/'scenes.json').exists(): raise SystemExit('Use a fresh demo directory')
srt=p/'technical.srt'; srt.write_text('1\n00:00:00,000 --> 00:00:02,500\nPrueba técnica: imagen sintética.\n\n2\n00:00:02,500 --> 00:00:05,000\nPrueba técnica: vídeo sintético.\n',encoding='utf-8')
m.init(NS(project=p,srt=srt,topic='TEST',place='TEST',year=''))
fixture=p/'fixture.png'; im=Image.new('RGB',(1280,720),(34,57,84)); d=ImageDraw.Draw(im); d.rectangle((130,150,1150,550),outline='white',width=5); d.text((170,180),'SYNTHETIC TEST IMAGE - NOT HISTORICAL',fill='white'); im.save(fixture)
clip=p/'fixture.mp4'; e.run(['ffmpeg','-y','-v','error','-f','lavfi','-i','testsrc2=size=640x360:rate=25:duration=4','-c:v','libx264','-pix_fmt','yuv420p',clip])
for id,path in [('TEST_IMAGE',fixture),('TEST_VIDEO',clip)]:
    m.import_media(NS(project=p,id=id,file=path,title='Synthetic fixture',source='local:synthetic',creator='Test generator',date='TEST',description='Synthetic technical fixture only',provenance='TEST_ONLY'))
    m.approve(NS(project=p,id=id,license='Original synthetic fixture',license_url='local:synthetic',evidence='local:synthetic',creator='Test generator',note='Not archival media',provenance='TEST_ONLY'))
assert m.analyze(NS(project=p,ids=None,window=8,max_clips=20,model=None))==0
m.suggest(NS(project=p,test=True)); m.select(NS(project=p,scene='SC0001',id='TEST_IMAGE',start=0,end=0,note='Synthetic image reviewed')); m.select(NS(project=p,scene='SC0002',id='TEST_VIDEO',start=0,end=2.5,note='Synthetic video reviewed'))
m.restore(NS(project=p,id='TEST_VIDEO',width=720)); m.library(NS(action='index',project=p,db=p/'library.sqlite3')); m.report(NS(project=p))
audio=p/'test.wav'
with wave.open(str(audio),'w') as w:
    w.setparams((1,2,16000,0,'NONE','not compressed')); w.writeframes(b''.join(struct.pack('<h',int(300*math.sin(2*math.pi*220*i/16000))) for i in range(80000)))
try: m.render(NS(project=p,audio=audio,font=None,test=False,resolution='720p'))
except ValueError: pass
else: raise AssertionError('Final render must reject unverified claims')
m.render(NS(project=p,audio=audio,font=None,test=True,resolution='720p')); info=e.probe(p/'TECHNICAL_TEST.mp4'); assert abs(float(info['format']['duration'])-5)<.12; assert {s['codec_type'] for s in info['streams']}=={'audio','video'}; print('INTEGRATION PASS: generated 5s labelled synthetic video, analysis, restore, catalog, report and rights gate')
