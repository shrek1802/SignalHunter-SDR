import unittest,tempfile,threading
from pathlib import Path
from unittest.mock import patch
from autonomous import Scheduler,desired_phase,validate_config,adaptive_threshold,usb_inventory
import server

class AutonomousTests(unittest.TestCase):
    def test_phase(self):
        c=validate_config({'scan_minutes':5,'radar_minutes':2});c['anchor']=1000
        self.assertEqual(desired_phase(c,1000),('scanning',300))
        self.assertEqual(desired_phase(c,1300),('radar',120))
        self.assertEqual(desired_phase(c,1420),('scanning',300))
    def test_single_receiver(self):
        with tempfile.TemporaryDirectory() as d:
            state={'mode':'idle'};calls=[]
            def start(m):
                state['mode']=m;calls.append(m)
            def stop(m):
                self.assertEqual(state['mode'],m);state['mode']='idle';calls.append('stop')
            path=Path(d)/'auto.json'
            a=Scheduler(path,threading.RLock(),state,lambda:False,lambda p:start('scanning'),lambda p:start('radar'),stop)
            a.configure({'scan_minutes':5,'radar_minutes':2})
            at=a.config['anchor'];a.tick(at);a.tick(at+300);a.tick(at+301)
            self.assertEqual(calls,['scanning','stop','radar'])
            a.disable();a.tick(at+400);self.assertFalse(a.enabled)
            b=Scheduler(path,threading.RLock(),state,lambda:False,lambda p:start('scanning'),lambda p:start('radar'),stop)
            self.assertFalse(b.enabled)
    def test_threshold(self):
        self.assertEqual(adaptive_threshold([('t',0,1,1,[0,.1,0,.1])],6),6)
        self.assertEqual(adaptive_threshold([('t',0,1,1,[0,20,0,20])],6),10)
    def test_profile(self):
        p={'antenna':'Test A','lna':True,'gain':7.7,'threshold':6,'bin':25}
        server.remember_band(p,88,108,3.7,8)
        self.assertEqual(server.learned_band(p,88,108)['gain'],3.7)
        self.assertIsNone(server.learned_band(dict(p,antenna='Test B'),88,108))
    def test_offset_result(self):
        self.assertIn('persists',server.probe_result([{'snr':15,'clip':0},{'snr':17,'clip':0}])['conclusion'])
        self.assertIn('overload',server.probe_result([{'snr':15,'clip':1},{'snr':17,'clip':0}])['conclusion'])
    def test_validation(self):
        with self.assertRaises(ValueError):validate_config({'scan_minutes':0})
        with self.assertRaises(ValueError):server.import_ranges([{'start_mhz':20,'end_mhz':50,'name':'bad'}])
