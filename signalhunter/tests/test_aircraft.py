import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import io, json, sqlite3, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch
from radar import Radar, aircraft_metadata
from aircraft import AircraftDatabase, commons_photo

class AircraftTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.data=Path(self.tmp.name);self.db=self.data/'signals.db'
        self.r=Radar(self.data,self.db,threading.RLock(),{'mode':'idle'});self.a=AircraftDatabase(self.data,self.db,fetch=lambda u:{})
    def observe(self):self.a.observe([{'hex':'abc123','flight':'TEST1'}])
    def test_automatic_queue_persistence_and_backoff(self):
        self.observe();self.assertEqual(self.a.entry('abc123')['status'],'pending');self.assertTrue(self.a.tick())
        row=self.a.entry('abc123');self.assertEqual(row['status'],'retry');self.assertGreater(row['next_try'],time.time()+50);self.assertFalse(self.a.tick())
        self.assertEqual(AircraftDatabase(self.data,self.db).entry('abc123')['attempts'],1)
        self.a.refresh('abc123');self.assertEqual(self.a.entry('abc123')['status'],'refresh')
    def test_ready_and_preserve_on_failure(self):
        self.observe()
        m={'aircraft':{'registration':'G-TEST'},'photo':{'url':'https://t.plnspttrs.net/a.jpg','match':'exact'}}
        with patch('aircraft.aircraft_metadata',return_value=m):self.a.tick()
        self.assertEqual(self.a.entry('abc123')['status'],'ready')
        with self.a.connect() as c:c.execute('UPDATE aircraft_database SET next_try=0');c.commit()
        with patch('aircraft.aircraft_metadata',side_effect=OSError('offline')):self.a.tick()
        self.assertEqual(self.a.entry('abc123')['metadata']['aircraft']['registration'],'G-TEST')
        self.assertEqual(self.a.entry('abc123')['status'],'retry')
    def test_registration_photo_fallback(self):
        def fetch(url):
            if '/aircraft/' in url:return {'response':{'aircraft':{'mode_s':'abc123','registration':'G-TEST'}}}
            if '/photos/reg/' in url:return {'photos':[{'thumbnail_large':{'src':'https://t.plnspttrs.net/g.jpg'},'link':'https://www.planespotters.net/photo/1','photographer':'Person'}]}
            return {}
        p=aircraft_metadata('abc123','',fetch)['photo'];self.assertEqual(p['match'],'exact');self.assertFalse(p['cache_allowed'])
    def commons(self,title='File:G-TEST aircraft.jpg',license_url='https://creativecommons.org/licenses/by-sa/4.0/'):
        return {'query':{'pages':{'1':{'title':title,'imageinfo':[{'thumburl':'https://thumb.wikimedia.org/a.jpg','descriptionurl':'https://commons.wikimedia.org/wiki/File:G-TEST.jpg','extmetadata':{'Artist':{'value':'<a>Jane</a>'},'LicenseShortName':{'value':'CC BY-SA 4.0'},'LicenseUrl':{'value':license_url}}}]}}}}
    def test_commons_exact_type_and_licence(self):
        p=commons_photo('G-TEST','Airbus A320',lambda u:self.commons());self.assertEqual(p['credit'],'Jane');self.assertEqual(p['match'],'exact');self.assertTrue(p['cache_allowed'])
        p=commons_photo('G-OTHER','Airbus A320',lambda u:self.commons('File:Airbus A320 test.jpg'));self.assertEqual(p['match'],'type')
        self.assertIsNone(commons_photo('G-TEST','',lambda u:self.commons('File:G-TESTING.jpg')))
        p=commons_photo('G-TEST','',lambda u:self.commons(license_url='https://evil.example/'));self.assertFalse(p['cache_allowed']);self.assertEqual(p['license_url'],'')
    def test_cache_only_licensed_and_retain_credit(self):
        with patch('aircraft.urlopen') as fetch:self.a.cache_photo({'cache_allowed':False});fetch.assert_not_called()
        p=commons_photo('G-TEST','',lambda u:self.commons());response=io.BytesIO(b'\xff\xd8\xfftest');response.geturl=lambda:p['url']
        with patch('aircraft.urlopen',return_value=response):cached=self.a.cache_photo(p)
        self.assertTrue(cached['cached']);self.assertEqual(cached['credit'],'Jane');self.assertEqual(len(list(self.a.photos.glob('*.jpg'))),1)
        self.assertIn('CC BY-SA',next(self.a.photos.glob('*.json')).read_text())
    def test_migrate_history_and_search(self):
        self.r.ingest({'messages':1,'aircraft':[{'hex':'def123','seen':0,'flight':'OLD1'}]},None)
        a=AircraftDatabase(self.data,self.db);self.assertEqual(a.listing('OLD1')['total'],1)
        with self.assertRaises(ValueError):a.refresh('../bad')
    def test_stale_route_withheld(self):
        self.observe()
        with self.a.connect() as c:c.execute('UPDATE aircraft_database SET metadata=?',(json.dumps({'route':{'test':1},'route_callsign':'OLD1'}),));c.commit()
        self.assertIsNone(self.a.lookup('abc123','NEW1')['route'])
