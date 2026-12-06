import unittest
from unittest.mock import patch
import server
from recognition import select_gain

def trial(snr,clip=0):
    return dict(relative_snr=snr,clip_percent=clip,label='Likely carrier',confidence='Moderate',mode='—',reason='test')

class GainTests(unittest.TestCase):
    def test_best_usable(self):
        r=select_gain([(14.4,trial(9)),(29.7,trial(15)),(49.6,trial(25,3))])
        self.assertEqual(r['selected_gain'],29.7)
        self.assertEqual(len(r['gain_trials']),3)
    def test_all_clipped(self):
        r=select_gain([(29.7,trial(20,1)),(49.6,trial(30,4))])
        self.assertEqual(r['label'],'Unknown / possible overload')
        self.assertEqual(r['confidence'],'Low')
        self.assertEqual(r['selected_gain'],29.7)
    def test_manual_saves_only_winner(self):
        server.state['mode']='idle'
        with patch.object(server,'capture_recognition',side_effect=[trial(7),trial(10),trial(8),trial(12),trial(18),trial(25,5)]) as capture:
            r=server.manual_recognition(96200000,25000,29.7)
        self.assertEqual(r['selected_gain'],38.6)
        self.assertEqual([c.args[2] for c in capture.call_args_list],[0.9,7.7,14.4,29.7,38.6,49.6])
        self.assertTrue(all(c.kwargs=={'persist':False} for c in capture.call_args_list))
        self.assertEqual(server.state['mode'],'idle')
    def test_failure_preserves_result(self):
        server.state['mode']='idle'
        server.save_recognition(96300000,trial(10))
        with patch.object(server,'capture_recognition',side_effect=[trial(20),RuntimeError('test')]):
            with self.assertRaises(RuntimeError):server.manual_recognition(96300000,25000,29.7)
        self.assertEqual(server.recognition_for(96300000)['relative_snr'],10)
        self.assertEqual(server.state['mode'],'idle')
