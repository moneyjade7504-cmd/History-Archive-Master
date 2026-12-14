import sys, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import archive_net as n
class Test(unittest.TestCase):
    def test_ia(self):
        with patch.object(n,'fetch',side_effect=[{'response':{'docs':[{'identifier':'demo'}]}},{'metadata':{'title':'Test','creator':'Author','licenseurl':'https://creativecommons.org/licenses/by/4.0/'},'files':[{'name':'clip.mp4','source':'original'},{'name':'private.mp4','private':'true'}]}]):
            a=list(n.ia('Mexico',1))[0]; self.assertEqual(a['media_url'],'https://archive.org/download/demo/clip.mp4'); self.assertFalse(a['approved'])
    def test_ia_private(self):
        with patch.object(n,'fetch',side_effect=[{'response':{'docs':[{'identifier':'demo'}]}},{'metadata':{'access-restricted-item':'true'},'files':[{'name':'clip.mp4'}]}]):
            a=list(n.ia('Mexico',1))[0]; self.assertEqual(a['rights_status'],'BLOCKED'); self.assertEqual(a['media_url'],'')
    def test_europeana(self):
        with patch.dict('os.environ',{'EUROPEANA_API_KEY':'test'}),patch.object(n,'fetch',return_value={'items':[{'id':'/1/a','title':['Film'],'edmIsShownBy':['https://example.org/a.mp4'],'rights':['https://creativecommons.org/licenses/by-nc/4.0/']}]}):
            a=list(n.europeana('Mexico',1))[0]; self.assertEqual(a['rights_status'],'BLOCKED'); self.assertFalse(a['approved'])
    def test_download_gate(self):
        with self.assertRaises(ValueError): n.approved_for_download({'rights_status':'REVIEW'})
    def test_ogg(self): self.assertEqual(n.media_kind('https://example.org/a.ogv'),'video')
    def test_secret(self): self.assertNotIn('SECRET',n.safe_error('https://x?wskey=SECRET&foo=bar'))
    def test_download(self):
        class Response:
            status_code=200; headers={'Content-Length':'4','ETag':'"abc"','Content-Type':'video/mp4'}
            def __enter__(self): return self
            def __exit__(self,*x): pass
            def iter_content(self,*x): yield b'test'
        a={'id':'X','rights_status':'APPROVED','approved':True,'source_url':'https://example.org','rights_evidence':'https://example.org','license':'CC0','review_note':'review','creator':'A','kind':'video','media_url':'https://example.org/a.mp4'}
        with tempfile.TemporaryDirectory() as d,patch.object(n,'get',return_value=Response()),patch.object(n.e,'probe',return_value={'streams':[{'codec_type':'video'}],'format':{'duration':'1'}}):
            n.acquire(Path(d),a); self.assertEqual((Path(d)/a['local_path']).read_bytes(),b'test'); self.assertEqual(len(a['sha256']),64)
    def test_fallback_queries(self):
        self.assertEqual(n.fallback_queries({'place':'Mexico','year':'1896-1960'}),['Mexico 1896','Mexico 1960','Mexico'])
        self.assertEqual(n.fallback_queries({'place':'','year':'1896'}),[])
    def test_search_broadens_and_logs(self):
        from types import SimpleNamespace as NS
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            n.e.write(p/'assets.json',[])
            n.e.write(p/'scenes.json',[{'id':'SC1','queries':['too specific'],'place':'Mexico','year':'1896','asset_id':''}])
            a=n.base('X','Mock','Mexico film','https://example.org/item',kind='video',date='1896')
            def mock(q,limit): return [a] if q=='Mexico' else []
            with patch.dict(n.PROVIDERS,{'commons':mock}),patch.object(n.time,'sleep'):
                self.assertEqual(n.search(NS(project=p,providers='commons',limit=3)),0)
            report=n.e.read(p/'search_diagnostics.json')
            self.assertEqual(report['live_records'],1)
            self.assertEqual(report['attempts'][-1]['mode'],'broadened')
            self.assertFalse(n.e.read(p/'assets.json')[0]['approved'])
    def test_search_empty_and_provider_failure(self):
        from types import SimpleNamespace as NS
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            n.e.write(p/'assets.json',[])
            n.e.write(p/'scenes.json',[{'id':'SC1','queries':['specific'],'place':'Mexico','year':'1896','asset_id':''}])
            def fail(q,limit): raise RuntimeError('503 unavailable')
            with patch.dict(n.PROVIDERS,{'commons':lambda q,k:[],'loc':fail}),patch.object(n.time,'sleep'):
                self.assertEqual(n.search(NS(project=p,providers='commons',limit=3)),3)
                self.assertEqual(n.search(NS(project=p,providers='loc',limit=3)),2)
            report=n.e.read(p/'search_diagnostics.json')
            self.assertEqual(report['live_records'],0)
            self.assertEqual(len(report['attempts']),1)
            self.assertEqual(report['attempts'][0]['status'],'ERROR')
if __name__=='__main__': unittest.main(verbosity=2)
