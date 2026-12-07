import base64, json, os, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import atexit
_test_data=tempfile.TemporaryDirectory(prefix="signalhunter-suite-")
atexit.register(_test_data.cleanup)
os.environ["SIGNALHUNTER_DATA"]=_test_data.name
import server
from marine import Marine
from radar import Radar
from aircraft import AircraftDatabase
from test_marine import payload, sentence

class APITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.data=Path(self.tmp.name);self.db=self.data/'signals.db'
        self.old=dict(server.state);self.addCleanup(lambda:(server.state.clear(),server.state.update(self.old)))
        server.state.update(mode='idle',error=None)
        self.r=Radar(self.data,self.db,server.LOCK,server.state);self.m=Marine(self.data,self.db,server.LOCK,server.state,lambda:self.r.location);self.a=AircraftDatabase(self.data,self.db);self.r.database=self.a
        for k,v in [('radar',self.r),('marine',self.m),('aircraft_db',self.a)]:
            p=patch.object(server,k,v);p.start();self.addCleanup(p.stop)
        p=patch.object(server,'operation_pending',return_value=False);p.start();self.addCleanup(p.stop)
        self.http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);self.thread=threading.Thread(target=self.http.serve_forever,daemon=True);self.thread.start();self.addCleanup(self.close)
        self.base='http://127.0.0.1:'+str(self.http.server_port)
    def close(self):
        self.m.request_stop();self.r.request_stop()
        for _ in range(100):
            if server.state['mode']=='idle':break
            time.sleep(.02)
        self.http.shutdown();self.http.server_close();self.thread.join(2)
    def request(self,path,body=None,auth=True):
        h={'Content-Type':'application/json'}
        if auth:h['Authorization']='Basic '+base64.b64encode((server.AUTH['username']+':'+server.AUTH['password']).encode()).decode()
        req=Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers=h)
        try:
            with urlopen(req,timeout=3) as r:return r.status,r.read()
        except HTTPError as e:
            with e:return e.code,e.read()
    def test_auth_assets_and_database(self):
        self.assertEqual(self.request('/api/marine',auth=False)[0],401)
        for path in ('/marine.js','/aircraft.js','/radar.js','/','/api/marine','/api/marine/history','/api/aircraft'):
            self.assertEqual(self.request(path)[0],200,path)
        self.assertEqual(self.request('/api/aircraft/photo?name=../config.json')[0],400)
        self.assertEqual(self.request('/api/aircraft/refresh',{'hex':'abc123'})[0],400)
        self.a.observe([{'hex':'abc123','flight':'TEST1'}]);self.assertEqual(json.loads(self.request('/api/aircraft?q=TEST1')[1])['total'],1)
        self.assertEqual(self.request('/api/aircraft/refresh',{'hex':'abc123'})[0],202)
    def test_marine_scan_radar_switch_and_location(self):
        # Real child process + real local UDP path, with no hardware needed.
        p,f=payload(fields=[(61,28,-600000),(89,27,30000000)]);wire=sentence(p,f)
        fake=self.data/'fake-ais';fake.write_text('#!/usr/bin/env python3\nimport socket,sys,time\ns=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)\nport=int(sys.argv[sys.argv.index("-P")+1])\nwhile True:\n s.sendto('+repr(wire.encode())+',("127.0.0.1",port));time.sleep(.05)\n');fake.chmod(0o755);self.m.binary=str(fake)
        self.assertEqual(self.request('/api/marine/start',{})[0],200)
        self.assertEqual(self.request('/api/scan/start',{})[0],400)
        self.assertEqual(self.request('/api/radar/location',{'lat':50,'lon':0})[0],400)
        for _ in range(40):
            status=json.loads(self.request('/api/marine')[1])
            if status['messages']:break
            time.sleep(.05)
        self.assertIn('161.975M',self.m.process.args);self.assertIn('162.025M',self.m.process.args)
        self.assertGreater(status['messages'],0);self.assertTrue(status['decoder_alive']);self.assertEqual(len(status['vessels']),1)
        self.assertEqual(self.request('/api/receiver/stop',{})[0],200)
        for _ in range(100):
            if server.state['mode']=='idle':break
            time.sleep(.02)
        self.assertIsNone(self.m.process);self.assertEqual(len(json.loads(self.request('/api/marine/history')[1])),1)
        self.assertEqual(self.request('/api/radar/location',{'lat':50,'lon':0})[0],200)
    def test_schedule_and_power_guards(self):
        with patch.object(server.scheduler,'enabled',True):self.assertEqual(self.request('/api/marine/start',{})[0],400)
        with patch.object(server,'operation_pending',return_value=True):self.assertEqual(self.request('/api/marine/start',{})[0],409)
        server.state['mode']='marine';server.state['marine_gain']='7.7'
        self.assertEqual(server.receiver_context()['mode'],'marine')
        with patch.object(self.m,'start') as start:server.restart_context({'mode':'marine','gain':'7.7'});start.assert_called_once_with({'gain':'7.7','ppm':0})
        server.state['mode']='idle'
