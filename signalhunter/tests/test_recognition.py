import sys,os,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('SIGNALHUNTER_DATA',tempfile.mkdtemp())
import server
from recognition import classify,RATE

def capture(kind):
    t=np.arange(RATE)/RATE; rng=np.random.default_rng(17); carrier=np.exp(-2j*np.pi*250000*t)
    if kind=='fm': sig=35*carrier*np.exp(1j*30*np.sin(2*np.pi*1000*t)+1j*12*np.sin(2*np.pi*2300*t))
    elif kind=='burst': sig=35*carrier*(np.sin(2*np.pi*8*t)>0)
    elif kind=='carrier': sig=35*carrier
    else: sig=0*carrier
    sig=sig+1.2*(rng.normal(size=len(t))+1j*rng.normal(size=len(t)))
    return np.clip(np.column_stack((sig.real,sig.imag))+127.5,0,255).astype('uint8').tobytes()
class RecognitionTest(unittest.TestCase):
    def test_waveforms(self):
        for kind,expected,hz in [('fm','Likely broadcast audio',96200000),('carrier','Likely carrier',145000000),('burst','Burst signal / possible data',433920000),('noise','Weak / not confirmed',433920000)]:
            with self.subTest(kind=kind):
                r=classify(capture(kind),hz,hz+250000,25000)
                self.assertEqual(r['label'],expected,r)
                self.assertEqual(len(r['envelope']),100)
    def test_busy(self):
        old=server.state['mode'];server.state['mode']='radar'
        try:
            with self.assertRaises(ValueError): server.manual_recognition(96200000,25000,29.7)
        finally: server.state['mode']=old
    def test_release_on_error(self):
        server.state['mode']='idle'
        with patch.object(server,'capture_recognition',side_effect=RuntimeError('test')):
            with self.assertRaises(RuntimeError): server.manual_recognition(96200000,25000,29.7)
        self.assertEqual(server.state['mode'],'idle')
if __name__=='__main__':unittest.main()
