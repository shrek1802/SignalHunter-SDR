import unittest
import server
from recognition import select_gain

class CBTests(unittest.TestCase):
    def test_channel_plan(self):
        self.assertEqual(len(set(server.CB_UK+server.CB_CEPT)),80)
        self.assertEqual(server.cb_channel(27781250),('UK',19,27781250))
        self.assertEqual(server.cb_channel(27255000),('CEPT',23,27255000))
        self.assertEqual(server.cb_channel(27235000),('CEPT',24,27235000))
        self.assertEqual(server.audio_modes(27781250),['fm'])
        self.assertEqual(server.audio_modes(27185000),['fm','am','usb','lsb'])
        self.assertEqual(server.audio_modes(27555000),[])
    def test_exact_channel_detection(self):
        lo=27750000; step=1000
        vals=[-45.0]*100
        for i in (30,31,32): vals[i]=-20
        _,found=server.analyze([('t',lo,lo+100000,step,vals)],6,False,False,True)
        self.assertTrue(any(x[0]==27781250 for x in found),found)
    def test_lowest_clip_fallback(self):
        r=select_gain([(0.9,dict(clip_percent=3,relative_snr=5)),(49.6,dict(clip_percent=40,relative_snr=25))])
        self.assertEqual(r['selected_gain'],0.9)
        self.assertTrue(r['overloaded'])
