import unittest, numpy as np
from recognition import RATE,classify,repeatability
from test_recognition import capture
class EvidenceTests(unittest.TestCase):
    def test_carrier(self):
        r=classify(capture('carrier'),145000000,145250000,25000)
        e=r['evidence']
        self.assertEqual(e['quality'],'Measurable RF energy')
        self.assertLess(e['occupied_hz'],2000)
        self.assertLess(abs(e['centroid_offset_hz']),500)
        self.assertEqual(len(e['spectrum_db']),128)
    def test_noise(self):
        r=classify(capture('noise'),433920000,434170000,25000)
        self.assertIsNone(r['evidence']['occupied_hz'])
    def test_repeat(self):
        a={'label':'Likely carrier','relative_snr':20,'clip_percent':0}
        b=dict(a,relative_snr=18)
        self.assertEqual(repeatability([a,b])['state'],'Repeatable waveform class')
        self.assertEqual(repeatability([a,dict(b,clip_percent=3)])['state'],'Variable / inconsistent captures')
        self.assertEqual(repeatability([a])['state'],'Insufficient repeat evidence')

    def test_clipped_estimate_withheld(self):
        from recognition import spectral_evidence
        t=np.arange(65536)/RATE
        z=35*np.exp(2j*np.pi*1500*t)
        self.assertIsNone(spectral_evidence(z,20000,RATE,20,2)['occupied_hz'])
    def test_repeat_history(self):
        import server
        from unittest.mock import patch
        a={'label':'Likely carrier','relative_snr':20,'clip_percent':0,'confidence':'Moderate','selected_gain':7.7}
        server.STOP.clear()
        with patch.object(server,'capture_recognition',return_value=dict(a)) as capture:
            r=server.repeat_analysis(145000000,25000,a,7.7,extra=2)
        self.assertEqual(r['repeatability']['usable'],3)
        self.assertEqual([x.kwargs['offset'] for x in capture.call_args_list],[-250000,250000])
        self.assertTrue(all(x.args[2]==7.7 for x in capture.call_args_list))
