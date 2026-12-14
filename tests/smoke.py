import sys, tempfile, subprocess, json, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import engine as e
class Tests(unittest.TestCase):
    def test_gate(self):
        self.assertEqual(e.gate('CC BY-NC 4.0','https://creativecommons.org/licenses/by-nc/4.0/'),'BLOCKED')
        self.assertEqual(e.gate('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/'),'REVIEW')
        self.assertEqual(e.gate('CC0','https://creativecommons.org/publicdomain/zero/1.0/'),'ELIGIBLE_REVIEW')
        self.assertEqual(e.gate('CC BY 4.0','https://creativecommons.org/licenses/by/4.0/','privacy'),'REVIEW')
        self.assertEqual(e.gate('Unknown'),'REVIEW')
    def test_srt(self):
        c=e.srt_parse(Path(__file__).resolve().parents[1]/'examples/mexico.srt'); s=e.plan_scenes(c,'Mexico','Mexico','1896–1960'); self.assertEqual(len(s),5); self.assertEqual(s[-1]['end'],15); self.assertEqual(s[3]['end'],10)
    def test_rights_block(self):
        with self.assertRaises(ValueError): e.validate({'id':'S1'},{'rights_status':'REVIEW'})
    def test_date(self):
        self.assertGreater(e.score({'queries':['Mexico 1960 mercado'],'year':'1960'},{'title':'Mercado Mexico','description':'','date':'1960','kind':'image'}),e.score({'queries':['Mexico 1960 mercado'],'year':'1960'},{'title':'Mercado Mexico','description':'','date':'1980','kind':'image'}))
if __name__=='__main__': unittest.main(verbosity=2)
