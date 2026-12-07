import unittest,numpy as np
from mystery import summarize,energy_sample,WINDOW
from recognition import RATE
from live import validate_bw
class MysteryTests(unittest.TestCase):
    def test_period(self):
        s=[(22 if i%24<8 else 1,0,None) for i in range(300)]
        r=summarize(s)
        self.assertEqual(r['kind'],'Repeating energy pattern')
        self.assertAlmostEqual(r['period_s'],2.4,places=1)
    def test_overload(self):
        r=summarize([(22 if i%24<8 else 1,1,None) for i in range(300)])
        self.assertIsNone(r['period_s']);self.assertEqual(r['score'],0)
    def test_energy(self):
        t=np.arange(WINDOW)/RATE;z=30*np.exp(-2j*np.pi*250000*t)
        raw=np.clip(np.column_stack((z.real,z.imag))+127.5,0,255).astype('uint8').tobytes()
        power,clip,centroid=energy_sample(raw,145000000,145250000,25000)
        self.assertGreater(power,8);self.assertLess(clip,.5);self.assertLess(abs(centroid),1000)
    def test_bw(self):
        self.assertEqual(validate_bw('fm',12000),12000)
        with self.assertRaises(ValueError):validate_bw('usb',190000)

    def test_steady(self):
        r=summarize([(18,0,100) for _ in range(100)])
        self.assertEqual(r['kind'],'Relatively steady energy')
        self.assertIsNone(r['period_s'])
    def test_weak(self):
        r=summarize([(1,0,None) for _ in range(100)])
        self.assertEqual(r['score'],0)
