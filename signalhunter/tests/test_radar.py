import unittest, tempfile, threading, time, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from radar import Radar,distance
class RadarTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.data=Path(self.tmp.name); self.state={'mode':'idle','error':None}; self.r=Radar(self.data,self.data/'signals.db',threading.RLock(),self.state)
 def tearDown(self): self.tmp.cleanup()
 def test_data(self):
  r=self.r; r.save_location({'lat':52.9,'lon':-1.1}); a={'hex':'abc123','flight':' TEST1 ','lat':53.0,'lon':-1.1,'alt_baro':32000,'gs':430,'track':90,'seen':0.1,'seen_pos':0.2}; r.ingest({'messages':20,'aircraft':[a,dict(a,hex='def456',seen=90),dict(a,hex='aa1234',seen_pos=90)]},r.location)
  f=r.status(); self.assertEqual(len(f['aircraft']),2); self.assertAlmostEqual(f['range'],6.9,places=1); self.assertIsNone(f['aircraft'][1]['lat']); self.assertEqual(len(r.history()),2); self.assertEqual(r.history()[0]['first_seen'],r.history()[0]['last_seen']); r.ingest({'messages':25,'aircraft':[dict(a,lat=53.1)]},r.location); self.assertEqual(len(r.status()['aircraft'][0]['trail']),2); self.assertGreater(r.status()['rate'],0); self.assertEqual(len(r.history()),2)
 def test_switching(self):
  p=self.data/'fake-readsb'; p.write_text('#!/usr/bin/env python3\nimport sys,time,json,pathlib\np=pathlib.Path(sys.argv[sys.argv.index("--write-json")+1])/"aircraft.json"\nwhile True:\n p.write_text(json.dumps({"messages":12,"aircraft":[]}));time.sleep(.2)\n');p.chmod(0o755);self.r.binary=p
  self.state['mode']='scanning'
  with self.assertRaises(ValueError): self.r.start({})
  self.state['mode']='idle';self.r.start({});self.assertEqual(self.state['mode'],'radar');self.assertRaises(ValueError,self.r.start,{})
  for _ in range(40):
   if self.r.status()['updated']:break
   time.sleep(.1)
  self.assertEqual(self.r.status()['messages'],12); self.r.request_stop()
  for _ in range(40):
   if self.state['mode']=='idle':break
   time.sleep(.1)
  self.assertEqual(self.state['mode'],'idle');self.assertEqual(self.r.status()['aircraft'],[])
if __name__=='__main__':unittest.main()
