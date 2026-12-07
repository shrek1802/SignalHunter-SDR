import unittest, math
from spectrum_patterns import scan_patterns
from uk_reference import reference_matches, calling_matches
class SpectrumPatternTests(unittest.TestCase):
    def test_comb(self):
        base=264000000;step=25000;spacing=4075000
        pts=[]
        for i in range(1600):
            f=base+i*step
            x=(f-base-1500000)%spacing
            d=min(x,spacing-x)
            pts.append([f,-40+14*math.exp(-(d/90000)**2)])
        rows=[('t',base+i*spacing,base+(i+1)*spacing,step,[]) for i in range(10)]
        r=scan_patterns(pts,[],rows)
        self.assertTrue(r['combs'])
        self.assertAlmostEqual(r['combs'][0]['spacing_hz']/1e6,4.075,places=2)
        self.assertTrue(r['combs'][0]['sweep_pitch_match'])
        self.assertGreaterEqual(r['combs'][0]['count'],8)
    def test_flat(self):
        self.assertFalse(scan_patterns([(i*25000,-40) for i in range(100)],[],[])['combs'])
    def test_cluster(self):
        p=[(i*25000,-40) for i in range(100)]
        r=scan_patterns(p,[(100000,0,0,0),(200000,0,0,0),(300000,0,0,0)],[])
        self.assertEqual(r['clusters'][0]['count'],3)
    def test_references(self):
        self.assertEqual(reference_matches(950000000)[0]['group'],'Mobile broadband')
        self.assertEqual(reference_matches(1401000000)[0]['group'],'Weather & science')
        self.assertTrue(calling_matches(145500000))
