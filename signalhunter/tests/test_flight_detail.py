import unittest,tempfile,threading
from pathlib import Path
from radar import Radar,aircraft_metadata
class FlightDetailTests(unittest.TestCase):
    def test_metadata(self):
        def fake(url):
            if '/aircraft/' in url:return {'response':{'aircraft':{'mode_s':'ABC123','registration':'G-TEST','type':'Test aircraft'}}}
            if '/callsign/' in url:return {'response':{'flightroute':{'callsign_icao':'TEST1','origin':{'iata_code':'MAN'},'destination':{'iata_code':'DOH'},'airline':{'name':'Test airline'}}}}
            return {'photos':[{'thumbnail':{'src':'https://evil.example/a.jpg'},'link':'https://www.planespotters.net/photo/1','photographer':'X'},{'thumbnail':{'src':'https://t.plnspttrs.net/a.jpg'},'link':'https://www.planespotters.net/photo/2','photographer':'Credit'}]}
        r=aircraft_metadata('abc123','TEST1',fake)
        self.assertEqual(r['aircraft']['registration'],'G-TEST')
        self.assertEqual(r['route']['destination']['iata_code'],'DOH')
        self.assertEqual(r['photo']['credit'],'Credit')
        self.assertEqual(aircraft_metadata('../x','TEST1',fake),{})
    def test_missing_metadata(self):
        r=aircraft_metadata('abc123','',lambda u:{})
        self.assertIsNone(r['photo']);self.assertIsNone(r['route']);self.assertIsNone(r['aircraft'])
    def test_history_without_position_survives_restart(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);state={'mode':'idle'}
            r=Radar(p,p/'signals.db',threading.RLock(),state)
            r.ingest({'messages':2,'aircraft':[{'hex':'abc123','seen':0.1,'flight':'TEST1'}]},None)
            self.assertEqual(r.history()[0]['hex'],'abc123')
            r2=Radar(p,p/'signals.db',threading.RLock(),state)
            self.assertEqual(len(r2.history()),1)
            self.assertEqual(r2.history()[0]['flight'],'TEST1')
