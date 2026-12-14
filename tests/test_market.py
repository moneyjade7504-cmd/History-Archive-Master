import unittest,tempfile,sys,json,os
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import market_research as m
class MarketTests(unittest.TestCase):
 def test_profiles(self):
  self.assertEqual(len(m.profiles()),9)
  for p in m.profiles().values():
   self.assertTrue(p['topics']);self.assertTrue(all(len(t['queries'])>=3 for t in p['topics']))
 def test_global_curated_records(self):
  from urllib.parse import urlparse
  p=m.profiles(); rows=m.e.read(m.ROOT/'market/curated_sources.json')
  self.assertEqual(len({a['id'] for a in rows}),len(rows))
  for a in rows:
   self.assertIn(a['topic_id'],{t['id'] for t in p[a['profile']]['topics']})
   self.assertEqual(urlparse(a['source_url']).scheme,'https')
   self.assertFalse(a.get('approved',False))
  for profile,tid in [('es_nostalgia','madrid60'),('de_history','berlin1920'),('us_history','sf1906')]:
   with tempfile.TemporaryDirectory() as d:
    self.assertEqual(m.pack(NS(profile=profile,topic=tid,out=d,providers='commons',limit=1,offline=True)),0)
    self.assertTrue(m.e.read(Path(d)/'assets.json'))
    self.assertTrue(all(not x['approved'] for x in m.e.read(Path(d)/'assets.json')))
 def test_scan_sample(self):
  p=m.profiles()['es_history'];t=p['topics'][0]
  with patch.object(m,'yt',side_effect=[{'items':[{'id':{'videoId':'abc'}}]}, {'items':[{'id':'abc','snippet':{'title':'<test>','channelTitle':'C'},'statistics':{'viewCount':'12'}}]}]) as api:
   r=m.scan_topic(p,t,90,5,'relevance')[0]
   self.assertEqual(r['views'],'12');self.assertIsNone(r['likes']);self.assertEqual(r['use'],'RESEARCH_ONLY');self.assertEqual(api.call_args_list[0].args[1]['regionCode'],'ES')
 def test_no_key(self):
  with patch.dict(os.environ,{'YOUTUBE_API_KEY':''}):
   with self.assertRaises(ValueError):m.yt('search',{})
 def test_pack_offline(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'pack';a=NS(profile='mx_nostalgia',topic='mexico1896',out=str(p),providers='commons',limit=1,offline=True)
   self.assertEqual(m.pack(a),0);self.assertTrue(all(not x['approved'] for x in json.loads((p/'assets.json').read_text())));self.assertEqual(len(json.loads((p/'assets.json').read_text())),3);self.assertTrue(json.loads((p/'topic_brief.json').read_text())['not_production_srt'])
   with self.assertRaises(ValueError):m.pack(a)
 def test_csv_injection(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'x.csv';m.csv_write(p,[{'x':'=1+1'}],['x']);self.assertIn("'=1+1",p.read_text(encoding='utf-8-sig'))
if __name__=='__main__':unittest.main()
