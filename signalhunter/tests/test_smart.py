import os,sys,tempfile,math,json,unittest
from pathlib import Path
from unittest.mock import patch
os.environ['SIGNALHUNTER_DATA']=tempfile.mkdtemp()
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
class SmartTest(unittest.TestCase):
 def test_plan(self):
  plan=server.band_plan(24,1750)
  self.assertEqual(plan[0][0],24);self.assertEqual(plan[-1][-1],1750)
  self.assertIn((88,108),plan)
  self.assertTrue(all(0<b-a<=40.00001 for a,b in plan))
  self.assertTrue(all(a[1]==b[0] for a,b in zip(plan,plan[1:])))
 def test_smart_verify_and_resume(self):
  params=dict(start=88,end=108,threshold=6,gain=29.7,interval=5,duration=0,bin=25,smart=True)
  with server.connect() as c:
   sid=c.execute('INSERT INTO sessions(started,status,params) VALUES(?,?,?)',(server.now(),'running',json.dumps(params))).lastrowid
  server.STOP.clear(); server.state.update(mode='scanning',sweep=0,session=sid)
  calls=[]
  def fake(p,deadline):
   calls.append((p['start'],p['end'],p['bin']))
   if len(calls)>2: server.STOP.set();return []
   step=5000 if p['bin']==5 else 19531.25
   lo=95.5e6 if p['bin']==5 else 95.5e6
   vals=[-40+25*math.exp(-((lo+i*step-96.2e6)/45000)**2) for i in range(int(1e6/step) if p['bin']==5 else 128)]
   # Targeted capture uses actual lower frequency to include candidate.
   if p['bin']==5:
    lo=p['start']*1e6;vals=[-40+25*math.exp(-((lo+i*step-96.2e6)/20000)**2) for i in range(200)]
   return [('test',lo,lo+len(vals)*step,step,vals)]
  with patch.object(server,'capture_band',fake): server.smart_worker(sid,params)
  self.assertEqual([x[2] for x in calls],[25,5,25]);self.assertEqual(server.state['mode'],'idle')
  self.assertEqual(server.rows('SELECT detected FROM checks WHERE session_id=?',(sid,)),[{'detected':1}]);self.assertEqual(server.rows('SELECT status FROM sessions WHERE id=?',(sid,)),[{'status':'stopped'}])
  with server.connect() as c: c.execute('UPDATE signals SET ignored=1 WHERE hz=96200000')
  before=server.get_status()['hits'];server.commit_sweep(fake(params,None) or [('test',95.5e6,98e6,19531.25,[-40+25*math.exp(-((95.5e6+i*19531.25-96.2e6)/45000)**2) for i in range(128)])],sid,params)
  self.assertEqual(server.get_status()['hits'],before)
  server.STOP.clear()
if __name__=='__main__':unittest.main()
