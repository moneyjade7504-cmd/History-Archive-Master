import sys, unittest, tempfile, json
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import master as m
import archive_net as n
import engine as e

class MasterTests(unittest.TestCase):
    def test_block(self):
        self.assertTrue(n.hard_block({'rights_status':'APPROVED','restrictions':'Access restricted'}))
        self.assertTrue(n.hard_block({'license':'CC BY-ND 4.0'}))
        self.assertFalse(n.hard_block({'license':'CC0'}))
    def test_local_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); f=p/'test.png'; f.write_bytes(b'fixture'); a={'id':'X','local_path':'test.png','sha256':e.digest(f)}
            self.assertEqual(m.local(p,a),f.resolve()); f.write_bytes(b'other')
            with self.assertRaises(ValueError): m.local(p,a)
    def test_local_escape(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); sub=p/'project'; sub.mkdir(); f=p/'outside.png'; f.write_bytes(b'x')
            with self.assertRaises(ValueError): m.local(sub,{'id':'X','local_path':'../outside.png','sha256':e.digest(f)})
    def test_claim_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); e.write(p/'assets.json',[]); e.write(p/'scenes.json',[{'id':'SC0001'}]); e.write(p/'claims.json',[{'id':'SC0001','status':'UNREVIEWED'}])
            with self.assertRaises(ValueError): m.claim(NS(project=p,scene='SC0001',status='VERIFIED',source=[],note='test'))
    def test_vision(self):
        class R:
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def raise_for_status(self): pass
            def json(self): return {'response':json.dumps({'description':'calle','tags':['persona']})}
        with tempfile.TemporaryDirectory() as d,patch.object(m.requests.Session,'post',return_value=R()) as post:
            p=Path(d)/'f.jpg'; p.write_bytes(b'fixture'); self.assertEqual(m.visual_model(p,'local')['tags'],['persona']); self.assertEqual(post.call_args.args[0],'http://127.0.0.1:11434/api/generate')
    def test_id(self):
        with self.assertRaises(ValueError): m.safe_id('../bad')
    def test_library_dedup(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); f=p/'a.png'; f.write_bytes(b'x'); a={'id':'X','title':'Test','local_path':'a.png','sha256':e.digest(f)}
            e.write(p/'assets.json',[a,dict(a,id='Y')]); e.write(p/'scenes.json',[])
            db=p/'lib.db'; m.library(NS(action='index',project=p,db=db));
            with closing(sqlite3.connect(db)) as c: self.assertEqual(c.execute('SELECT count(*) FROM media').fetchone()[0],1)
    def test_shot_parser(self):
        with patch.object(m.subprocess,'run',return_value=NS(stderr='pts_time:1.25 x pts_time:1.25 x pts_time:4.8')):
            self.assertEqual(m.shot_cuts('dummy',5),[0,1.25,4.8,5])
if __name__=='__main__': unittest.main()
