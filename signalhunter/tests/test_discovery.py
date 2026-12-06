import os,sys,tempfile,math,json,unittest
from pathlib import Path
os.environ['SIGNALHUNTER_DATA']=tempfile.mkdtemp()
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
class DiscoveryTest(unittest.TestCase):
 def test_persistence(self):
  params={'start':88,'end':108,'threshold':6,'gain':29.7,'interval':5,'duration':60,'bin':25}
  with server.connect() as c: sid=c.execute('INSERT INTO sessions(started,status,params) VALUES(?,?,?)',(server.now(),'complete',json.dumps(params))).lastrowid
  rows=[]
  for j in range(8):
   lo=88e6+j*2.5e6;step=19531.25
   vals=[-40+math.sin(i*.91)*.7+sum(25*math.exp(-((lo+i*step-k)/60000)**2) for k in [90.5e6,96.2e6,103.8e6]) for i in range(128)]
   rows.append(('test',lo,lo+2.5e6,step,vals))
  server.commit_sweep(rows,sid,params);server.commit_sweep(rows,sid,params)
  self.assertEqual(server.get_status()['total'],3);self.assertEqual(server.get_status()['hits'],6);self.assertEqual(len(server.latest['peaks']),3)
if __name__=='__main__':unittest.main()
