import unittest,time
from unittest.mock import patch
import server
class IntelligentTests(unittest.TestCase):
    def test_allocation(self):
        self.assertEqual(server.allocation(103800000)['expected'],'WFM')
        self.assertEqual(server.allocation(27781250)['service'],'CB UK channel 19 candidate')
        self.assertEqual(server.allocation(433920000)['kind'],'shared')
        self.assertEqual(server.allocation(800000000)['kind'],'allocation')
        self.assertEqual(server.database_group(800000000),'Mobile broadband')
        self.assertEqual(server.analysis_bandwidth(103800000,5000),180000)
        self.assertEqual(server.audio_modes(433920000),['fm','am','usb','lsb'])
        self.assertEqual(server.audio_modes(800000000),[])
    def test_queue(self):
        hz=98765000
        with server.connect() as c:
            c.execute('INSERT OR REPLACE INTO signals(hz,first_seen,last_seen,peak,snr,bandwidth) VALUES(?,?,?,?,?,?)',(hz,server.now(),server.now(),-20,15,50000))
            c.execute('DELETE FROM analysis_queue WHERE hz=?',(hz,))
            c.execute('DELETE FROM recognitions WHERE hz=?',(hz,))
        self.assertIn(hz,[r['hz'] for r in server.due_candidates(98.76,98.77)])
        server.queue_result(hz,'weak',0)
        self.assertNotIn(hz,[r['hz'] for r in server.due_candidates(98.76,98.77)])
        self.assertEqual(server.signal_details(hz)['analysis_queue']['outcome'],'weak')
        server.retry_analysis(hz)
        self.assertIn(hz,[r['hz'] for r in server.due_candidates(98.76,98.77)])
    def test_gain_fallback(self):
        server.STOP.clear()
        def capture(hz,bw,g,persist=False):
            return dict(relative_snr=10+g,clip_percent=5 if g>3.7 else 0,label='Likely carrier',confidence='Moderate')
        with patch.object(server,'capture_recognition',side_effect=capture):
            r=server.auto_gain_trials(103800000,25000,7.7,True)
        self.assertLessEqual(r['selected_gain'],3.7)
        self.assertFalse(r['overloaded'])
    def test_preferences(self):
        server.save_preferences(103800000,7.7,'wbfm')
        self.assertEqual(server.signal_details(103800000)['preferences']['gain'],7.7)
        with self.assertRaises(ValueError):server.save_preferences(800000000,7.7,'fm')
