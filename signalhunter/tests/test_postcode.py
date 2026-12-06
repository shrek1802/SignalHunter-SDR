import io, json, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from radar import Radar

class PostcodeTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.data=Path(self.tmp.name)
        self.state={'mode':'idle'}; self.lock=threading.RLock()
        self.r=Radar(self.data,self.data/'signals.db',self.lock,self.state)
    def tearDown(self): self.tmp.cleanup()
    @patch('radar.urlopen')
    def test_save_and_reload(self, request):
        request.return_value=io.BytesIO(json.dumps({'result':{'latitude':51.5,'longitude':-0.12}}).encode())
        result=self.r.lookup_postcode({'postcode':'sw1a 1aa'})
        self.assertEqual(result,{'lat':51.5,'lon':-.12,'postcode':'SW1A 1AA'})
        self.assertTrue(request.call_args.args[0].full_url.endswith('/SW1A1AA'))
        self.assertEqual(Radar(self.data,self.data/'signals.db',self.lock,self.state).location,result)
        self.r.save_location({'lat':None,'lon':None}); self.assertIsNone(self.r.location)
    @patch('radar.urlopen')
    def test_invalid_and_busy(self, request):
        with self.assertRaises(ValueError): self.r.lookup_postcode({'postcode':'not a postcode'})
        self.state['mode']='radar'
        with self.assertRaisesRegex(ValueError,'Stop aircraft radar'): self.r.lookup_postcode({'postcode':'SW1A 1AA'})
        request.assert_not_called()
    @patch('radar.urlopen')
    def test_failure_preserves_location(self, request):
        self.r.save_location({'lat':52,'lon':-1})
        request.side_effect=URLError('offline')
        with self.assertRaisesRegex(ValueError,'unavailable'): self.r.lookup_postcode({'postcode':'SW1A 1AA'})
        self.assertEqual(self.r.location,{'lat':52,'lon':-1})
        request.side_effect=HTTPError('https://api.postcodes.io/postcodes/SW1A1AA',404,'Not Found',{},None)
        with self.assertRaisesRegex(ValueError,'not found'): self.r.lookup_postcode({'postcode':'SW1A 1AA'})
