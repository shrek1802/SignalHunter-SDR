import os, tempfile, unittest, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('SIGNALHUNTER_DATA',tempfile.mkdtemp())
import server
from recognition import signal_type
class ComparisonTests(unittest.TestCase):
    def test_types(self):
        for label,t in [('Likely broadcast audio','audio'),('Burst signal / possible data','data'),('Likely carrier','carrier'),('Weak / not confirmed','weak'),('Angle modulation / audio or data','unknown')]:
            self.assertEqual(signal_type({'label':label}),t)
        self.assertEqual(signal_type(None),'unanalysed')
    def test_comparison(self):
        p=dict(start=88,end=108,gain=29.7,threshold=6,bin=25,interval=5,smart=False)
        with server.connect() as c:
            a=c.execute('INSERT INTO sessions(status,params) VALUES(?,?)',('complete',json.dumps(p))).lastrowid
            b=c.execute('INSERT INTO sessions(status,params) VALUES(?,?)',('stopped',json.dumps(p))).lastrowid
            c.executemany('INSERT INTO observations(session_id,hz,snr) VALUES(?,?,?)',[(a,96200000,10),(a,96200000,12),(b,96200000,15),(b,103800000,20)])
        try:
            r=server.compare_sessions(a,b)
            self.assertEqual(r['counts'],[1,2]); self.assertEqual(r['common'],1);self.assertEqual(r['median_delta'],4);self.assertEqual(r['mismatches'],[])
            with server.connect() as c:c.execute('UPDATE sessions SET params=? WHERE id=?',(json.dumps(dict(p,gain=40)),b))
            self.assertEqual(server.compare_sessions(a,b)['mismatches'],['gain'])
            with self.assertRaises(ValueError):server.compare_sessions(a,a)
        finally:
            with server.connect() as c:
                c.execute('DELETE FROM observations WHERE session_id IN (?,?)',(a,b));c.execute('DELETE FROM sessions WHERE id IN (?,?)',(a,b))
if __name__=='__main__':unittest.main()
