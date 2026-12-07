import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json, os, sqlite3, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch
from marine import AIS, Marine

# Build independently encoded, checksum-valid wire sentences.
def payload(kind=1,mmsi=123456789,length=168,fields=()):
    b=['0']*length
    def setbits(a,n,v):b[a:a+n]=format(v % (1<<n),f'0{n}b')
    setbits(0,6,kind);setbits(8,30,mmsi)
    for a,n,v in fields:setbits(a,n,v)
    fill=(-len(b))%6;b+=['0']*fill
    return ''.join(chr((v if v<40 else v+8)+48) for v in [int(''.join(b[i:i+6]),2) for i in range(0,len(b),6)]),fill

def sentence(p,fill=0,channel='A',total=1,index=1,seq=''):
    b=f'AIVDM,{total},{index},{seq},{channel},{p},{fill}';crc=0
    for c in b:crc^=ord(c)
    return '!'+b+'*'+format(crc,'02X')

def textfields(offset,text):
    from marine import TEXT
    return [(offset+i*6,6,TEXT.index(c)) for i,c in enumerate(text)]

class MarineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.data=Path(self.tmp.name);self.state={'mode':'idle'};self.lock=threading.RLock();self.r=Marine(self.data,self.data/'signals.db',self.lock,self.state,lambda:{'lat':50,'lon':-1})
    def test_positions_and_sentinels(self):
        p,f=payload(fields=[(61,28,-600000),(89,27,30000000),(50,10,123),(116,12,900),(128,9,91)])
        self.r.ingest(sentence(p,f));self.state['mode']='marine';v=self.r.status()['vessels'][0]
        self.assertEqual(v['mmsi'],'123456789');self.assertEqual(v['speed'],12.3);self.assertEqual(v['heading'],91);self.assertAlmostEqual(v['distance'],0)
        p,f=payload(fields=[(61,28,181*600000),(89,27,91*600000),(50,10,1023),(116,12,3600),(128,9,511)])
        self.r.ingest(sentence(p,f,'B'));v=self.r.status()['vessels'][0]
        for k in ('lat','lon','speed','heading','course'):self.assertIsNone(v[k])
        self.assertEqual(self.r.status()['channels'],{'A':1,'B':1,'unknown':0})
    def test_static_multipart_and_restart(self):
        p,f=payload(kind=5,length=424,fields=textfields(112,'TEST VESSEL')+textfields(302,'LONDON')+[(232,8,70)])
        self.r.ingest(sentence(p[:40],0,total=2,index=1,seq='1'));self.assertEqual(self.r.messages,0)
        self.r.ingest(sentence(p[40:],f,total=2,index=2,seq='1'))
        v=self.r.history()[0];self.assertEqual(v['name'],'TEST VESSEL');self.assertEqual(v['destination'],'LONDON');self.assertEqual(v['type'],70)
        restarted=Marine(self.data,self.r.db,self.lock,self.state,lambda:None);self.assertEqual(restarted.history()[0]['name'],'TEST VESSEL')
    def test_invalid_and_out_of_order(self):
        p,f=payload();line=sentence(p,f);self.r.ingest(line[:-2]+'00');self.r.ingest('bad')
        self.r.ingest(sentence(p,f,total=2,index=2,seq='3'))
        self.assertEqual(self.r.invalid,3);self.assertEqual(self.r.history(),[])
    def test_classes_b_static_and_longrange(self):
        for kind,fields,size in [(18,[(57,28,600000),(85,27,30000000)],168),(19,[(57,28,600000),(85,27,30000000)]+textfields(143,'CLASS B'),312),(24,[(38,2,0)]+textfields(40,'SMALL BOAT'),160),(24,[(38,2,1),(40,8,36)],168),(27,[(44,18,-600),(62,17,30000),(79,6,5),(85,9,123)],96)]:
            p,f=payload(kind=kind,length=size,fields=fields);r=AIS().sentence(sentence(p,f));self.assertEqual(r['message_type'],kind)
        self.assertEqual(r['lon'],-1);self.assertEqual(r['speed'],5)
    def test_stale_positions(self):
        p,f=payload(fields=[(89,27,30000000)]);self.r.ingest(sentence(p,f));self.state['mode']='marine'
        self.r.vessels['123456789']['position_at']=time.time()-181
        self.assertIsNone(self.r.status()['vessels'][0]['lat']);self.assertEqual(len(self.r.history()),1)
    def test_busy_and_cleanup(self):
        binary=self.data/'fake';binary.write_text('#!/usr/bin/env python3\nimport time\ntime.sleep(60)\n');binary.chmod(0o755);self.r.binary=str(binary)
        self.state['mode']='radar'
        with self.assertRaises(ValueError):self.r.start({})
        self.state['mode']='idle';self.r.start({})
        with self.assertRaises(ValueError):self.r.start({})
        self.r.request_stop()
        for _ in range(60):
            if self.state['mode']=='idle':break
            time.sleep(.05)
        self.assertEqual(self.state['mode'],'idle');self.assertIsNone(self.r.process)
