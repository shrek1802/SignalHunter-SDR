import unittest, tempfile, threading, time
from pathlib import Path
from radar import Radar,reception_stats
class ReceptionTests(unittest.TestCase):
    def test_zero_messages_with_input(self):
        r=reception_stats({'gain_db':7.7,'last1min':{'local':{'modes':42,'accepted':[0,0],'noise':-36.2}},'total':{'local':{'samples_processed':24000000,'samples_dropped':0,'accepted':[0,0],'modes':42}}})
        self.assertEqual(r['samples'],24000000)
        self.assertEqual(r['preambles'],42)
        self.assertEqual(r['accepted'],0)
        self.assertEqual(r['noise'],-36.2)
        self.assertIsNone(r['signal'])
        self.assertIsNone(r['strong_percent'])
    def test_signal_and_legacy_blocks(self):
        r=reception_stats({'latest':{'local':{'accepted':[90,10],'strong_signals':8,'signal':-15.2,'peak_signal':-1.2}},'total':{'local':{'blocks_processed':5,'blocks_dropped':1}}})
        self.assertEqual(r['strong_percent'],8)
        self.assertEqual(r['peak'],-1.2)
        self.assertEqual(r['blocks'],5)
        self.assertIsNone(r['noise'])
    def test_missing_data(self):
        self.assertIsNone(reception_stats({}))
        self.assertIsNone(reception_stats({'total':{'local':None}}))
    def test_stale_and_idle(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); state={'mode':'radar','error':None}; r=Radar(p,p/'signals.db',threading.RLock(),state)
            r.reception={'samples':50};r.reception_at=time.time()
            self.assertEqual(r.status()['reception']['samples'],50)
            r.reception_at=time.time()-60
            self.assertIsNone(r.status()['reception'])
            r.reception_at=time.time()
            state['mode']='idle'
            self.assertIsNone(r.status()['reception'])
