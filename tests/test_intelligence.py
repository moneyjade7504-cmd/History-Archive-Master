import unittest,tempfile,sys,os
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import intelligence as i
import engine as e
class IntelligenceTests(unittest.TestCase):
 def test_period(self):
  t={'years':'1960-1969'}
  self.assertEqual(i.period(t,{'date':'1965'}),'IN_RANGE_METADATA')
  self.assertEqual(i.period(t,{'date':'1950s'}),'OUTSIDE_RANGE')
  self.assertEqual(i.period(t,{'date':'1959-1961'}),'OVERLAP_REVIEW')
  self.assertEqual(i.period(t,{'date':'unknown'}),'UNKNOWN')
 def test_inventory_no_approval(self):
  t={'years':'1896-1900'};a=i.seeds('mx_nostalgia','mexico1896');r=i.inventory(t,a+a)
  self.assertEqual(r['catalog_records'],3);self.assertEqual(r['approved_media'],0);self.assertEqual(r['direct_candidates'],2)
  self.assertEqual(i.inventory(t,[dict(a[0],rights_status='BLOCKED')])['direct_candidates'],0)
 def test_bibliography(self):
  with patch.object(i.net,'fetch',return_value={'message':{'items':[{'DOI':'10.1/test','title':['History'], 'published':{'date-parts':[[1998]]}}]}}):
   r=i.bibliography('test')[0];self.assertEqual(r['status'],'UNREAD');self.assertEqual(r['publication_year'],1998);self.assertNotIn('claim',r)
 def test_opportunities(self):
  with tempfile.TemporaryDirectory() as d:
   self.assertEqual(i.opportunities(NS(out=d,profiles='mx_nostalgia',market=False,archives=False)),0)
   r=e.read(Path(d)/'opportunities.json');self.assertEqual(len(r),2);self.assertEqual(r[0]['market_review'],'NOT_REVIEWED');self.assertEqual(r[0]['topic_id'],'mexico1896')
 def test_dossier_and_handoff(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'dossier';self.assertEqual(i.dossier(NS(out=p,profile='mx_nostalgia',topic='mexico1896',providers='commons',limit=1,offline=True,no_bibliography=False)),0)
   self.assertEqual(len(e.read(p/'claim_candidates.json')),4);self.assertFalse(e.read(p/'research_brief.json')['production_ready']);self.assertIn('CUR_MX1896',(p/'media_plan.csv').read_text())
   q=Path(d)/'real';s=Path(d)/'voice.srt';s.write_text('1\n00:00:00,000 --> 00:00:02,500\nMéxico en 1896.\n',encoding='utf-8')
   self.assertEqual(i.handoff(NS(dossier=p,srt=s,out=q)),0);self.assertTrue(all(not x['approved'] for x in e.read(q/'assets.json')));self.assertTrue(all(x['status']=='UNREVIEWED' for x in e.read(q/'claims.json')))
 def test_partial_live(self):
  with tempfile.TemporaryDirectory() as d:
   with patch.dict(i.net.PROVIDERS,{'commons':lambda q,n: (_ for _ in ()).throw(RuntimeError('offline'))}):
    self.assertEqual(i.opportunities(NS(out=d,profiles='mx_nostalgia',market=False,archives=True,providers='commons',limit=2)),2)
   self.assertTrue(all(r['scope']=='LIVE_PARTIAL' for r in e.read(Path(d)/'opportunities.json')))
 def test_html_escape(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'review.html';i.html_page(p,'Test',['A'],[[('<script>','javascript:alert(1)')]],'Notice');self.assertNotIn('<script>',p.read_text());self.assertNotIn('href="javascript:',p.read_text())
 def test_no_overwrite(self):
  with tempfile.TemporaryDirectory() as d:
   (Path(d)/'keep').touch()
   with self.assertRaises(ValueError):i.newdir(d)
if __name__=='__main__':unittest.main()
