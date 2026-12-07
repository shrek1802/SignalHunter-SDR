import unittest
from antenna_test import test_summary,dipole_length
class AntennaTests(unittest.TestCase):
    def test_lengths(self):
        self.assertEqual(dipole_length(1090)['pair'],'short')
        self.assertAlmostEqual(dipole_length(1090)['cm'],6.88,places=2)
        self.assertEqual(dipole_length(145.5)['pair'],'long')
        self.assertEqual(dipole_length(433.92)['pair'],'outside exact kit range')
    def test_gain(self):
        def r(s,c=0):return {'relative_snr':s,'clip_percent':c,'label':'Likely carrier'}
        v=test_summary([(7.7,r(12)),(7.7,r(14)),(29.7,r(30)),(29.7,r(32,1))])
        self.assertEqual(v['recommended_gain'],7.7)
        self.assertEqual(v['best_snr'],13)
    def test_weak(self):
        r={'relative_snr':3,'clip_percent':0,'label':'Weak / not confirmed'}
        self.assertIsNone(test_summary([(7.7,r),(7.7,r)])['recommended_gain'])
