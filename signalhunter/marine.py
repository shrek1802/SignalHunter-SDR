"""Dual-channel local AIS reception and checksum-validated vessel reports."""
import json, os, re, shutil, socket, sqlite3, subprocess, threading, time
from pathlib import Path
from radar import distance, stamp
from receiver import launch

TEXT='@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_ !"#$%&\'()*+,-./0123456789:;<=>?'

class AIS:
    def __init__(self):self.parts={}
    def sentence(self,line):
        line=line.strip()
        if len(line)>256 or not re.fullmatch(r'!AI(?:VDM|VDO),[^*]+\*[0-9A-Fa-f]{2}',line):raise ValueError('Invalid AIS sentence')
        body,check=line[1:].split('*');crc=0
        for c in body:crc^=ord(c)
        if crc!=int(check,16):raise ValueError('AIS checksum failed')
        f=body.split(',')
        if len(f)!=7:raise ValueError('Invalid AIS fields')
        total,index,fill=int(f[1]),int(f[2]),int(f[6]);channel=f[4]
        if not 1<=index<=total<=9 or not 0<=fill<=5 or channel not in ('A','B','1','2',''):raise ValueError('Invalid AIS fragment')
        if not re.fullmatch(r'[0-9:;<=>?@A-W`a-w]+',f[5]):raise ValueError('Invalid AIS payload')
        t=time.monotonic();self.parts={k:v for k,v in self.parts.items() if t-v[0]<10}
        payload=f[5]
        if total>1:
            key=(f[0],f[3],channel)
            if index==1:
                if len(self.parts)>=128:self.parts.pop(next(iter(self.parts)))
                self.parts[key]=(t,total,[payload]);return None
            old=self.parts.get(key)
            if not old or old[1]!=total or len(old[2])!=index-1:
                self.parts.pop(key,None);raise ValueError('Out of order AIS fragment')
            old[2].append(payload)
            if index<total:return None
            payload=''.join(old[2]);del self.parts[key]
        bits=''.join(format(ord(c)-48-(8 if ord(c)>87 else 0),'06b') for c in payload)
        if fill:bits=bits[:-fill]
        return self.decode(bits,channel)
    def decode(self,b,channel):
        def u(a,n):
            if len(b)<a+n:raise ValueError('Short AIS report')
            return int(b[a:a+n],2)
        def s(a,n):
            v=u(a,n);return v-(1<<n) if v&(1<<(n-1)) else v
        def txt(a,n):return ''.join(TEXT[u(i,6)] for i in range(a,a+n,6)).rstrip('@ ').strip()
        kind=u(0,6);mmsi=u(8,30)
        if not 1<=mmsi<=999999999:raise ValueError('Invalid MMSI')
        r={'mmsi':f'{mmsi:09d}','message_type':kind,'channel':channel}
        def pos(lon,lat,scale,speed,cog,heading=None):
            x,y=s(lon,28 if scale==600000 else 18)/scale,s(lat,27 if scale==600000 else 17)/scale
            r.update(lat=y if abs(y)<=90 else None,lon=x if abs(x)<=180 else None)
            v=u(speed,10 if scale==600000 else 6);r['speed']=None if v==(1023 if scale==600000 else 63) else v/(10 if scale==600000 else 1)
            v=u(cog,12 if scale==600000 else 9);r['course']=None if v>=(3600 if scale==600000 else 360) else v/(10 if scale==600000 else 1)
            if heading is not None:
                v=u(heading,9);r['heading']=v if v<360 else None
        if kind in (1,2,3):
            u(0,168);pos(61,89,600000,50,116,128)
        elif kind in (18,19):
            u(0,168 if kind==18 else 312);pos(57,85,600000,46,112,124)
            if kind==19:r.update(name=txt(143,120),type=u(263,8))
        elif kind==5:
            u(0,424);r.update(name=txt(112,120),type=u(232,8),destination=txt(302,120))
        elif kind==24:
            part=u(38,2)
            if part==0:u(0,160);r['name']=txt(40,120)
            elif part==1:u(0,162);r['type']=u(40,8)
            else:raise ValueError('Invalid AIS static part')
        elif kind==27:
            u(0,96);pos(44,62,600,79,85)
        else:return None
        return r

class Marine:
    def __init__(self,data,db,lock,state,location):
        self.data=Path(data);self.db=db;self.lock=lock;self.state=state;self.location=location
        self.binary=os.environ.get('SIGNALHUNTER_RTL_AIS',str(self.data.parent/'bin'/'rtl_ais'))
        if not Path(self.binary).is_file():self.binary=shutil.which('rtl_ais') or self.binary
        self.stop=threading.Event();self.process=None;self.vessels={};self.reset()
        with sqlite3.connect(db) as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS vessels(mmsi TEXT PRIMARY KEY,first_seen TEXT NOT NULL,last_seen TEXT NOT NULL,report TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS vessel_points(mmsi TEXT NOT NULL,seen INTEGER NOT NULL,lat REAL NOT NULL,lon REAL NOT NULL,speed REAL,heading REAL,PRIMARY KEY(mmsi,seen));
            CREATE INDEX IF NOT EXISTS vessel_points_seen ON vessel_points(seen);''')
    def reset(self):
        self.parser=AIS();self.messages=0;self.invalid=0;self.channels={'A':0,'B':0,'unknown':0};self.last=None;self.began=time.time();self.vessels={}
    def available(self):return Path(self.binary).is_file() and os.access(self.binary,os.X_OK)
    def start(self,body):
        gain=str(body.get('gain','auto'));ppm=int(body.get('ppm',0))
        if not -200<=ppm<=200:raise ValueError('PPM correction must be between -200 and 200')
        if gain!='auto' and not 0<=float(gain)<=49.6:raise ValueError('Invalid gain')
        if not self.available():raise ValueError('AIS decoder missing. Run bash prepare-marine.sh on the Pi.')
        with self.lock:
            if self.state['mode']!='idle':raise ValueError('Receiver busy; stop current operation and wait for idle first')
            self.reset();self.stop.clear();self.state.update(mode='marine',message='Starting dual-channel AIS',error=None,started=time.time(),marine_gain=gain,marine_ppm=ppm)
            try:threading.Thread(target=self.worker,args=(gain,ppm),daemon=True).start()
            except Exception:self.state['mode']='idle';raise
    def request_stop(self):
        with self.lock:
            if self.state['mode']=='marine':self.stop.set();self.state['message']='Stopping marine radar…'
    def ingest(self,line):
        try:r=self.parser.sentence(line)
        except (ValueError,IndexError):
            with self.lock:self.invalid+=1
            return
        if r is None:return
        t=time.time();s=stamp();ident=r['mmsi']
        with self.lock:
            with sqlite3.connect(self.db,timeout=10) as c:
                old=c.execute('SELECT first_seen,report FROM vessels WHERE mmsi=?',(ident,)).fetchone()
                item=json.loads(old[1]) if old else {'mmsi':ident}
                # Empty static strings do not erase previously decoded identity.
                item.update({k:v for k,v in r.items() if v!=''})
                if 'lat' in r:item['position_at']=t if r['lat'] is not None and r['lon'] is not None else None
                item.update(last_seen=s,received_at=t)
                if item.get('position_at') and item.get('lat') is not None and item.get('lon') is not None:
                    if 'lat' in r:c.execute('INSERT OR IGNORE INTO vessel_points VALUES(?,?,?,?,?,?)',(ident,int(t),item['lat'],item['lon'],item.get('speed'),item.get('heading')))
                c.execute('INSERT INTO vessels VALUES(?,?,?,?) ON CONFLICT(mmsi) DO UPDATE SET last_seen=excluded.last_seen,report=excluded.report',(ident,old[0] if old else s,s,json.dumps(item)))
            self.vessels={k:v for k,v in self.vessels.items() if t-v['received_at']<=600};self.vessels[ident]=item;self.messages+=1;self.last=s
            ch={'1':'A','2':'B'}.get(r['channel'],r['channel']);self.channels[ch if ch in ('A','B') else 'unknown']+=1
            self.state['message']='Receiving AIS · 161.975 + 162.025 MHz'
    def worker(self,gain,ppm):
        p=None;error=None
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock, (self.data/'marine.log').open('w') as log:
                sock.bind(('127.0.0.1',0));sock.settimeout(.25)
                args=[self.binary,'-d','0','-p',str(ppm),'-l','161.975M','-r','162.025M','-h','127.0.0.1','-P',str(sock.getsockname()[1])]
                if gain!='auto':args+=['-g',gain]
                p=launch(args,self.data,stdout=log,stderr=subprocess.STDOUT);self.process=p
                while not self.stop.is_set():
                    if p.poll() is not None:raise RuntimeError(f'AIS decoder exited ({p.returncode}); check marine.log')
                    try:
                        raw,_=sock.recvfrom(8192)
                        for line in raw.decode('ascii',errors='replace').splitlines():self.ingest(line)
                    except socket.timeout:pass
        except Exception as e:error=str(e)
        finally:
            if p:
                if p.poll() is None:p.terminate()
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:p.kill();p.wait()
            with self.lock:self.process=None;self.state.update(mode='idle',message='Marine radar stopped',error=error)
    def status(self):
        with self.lock:
            t=time.time();running=self.state['mode']=='marine';loc=self.location();items=[]
            for v in self.vessels.values():
                if not running or t-v['received_at']>600:continue
                v=dict(v);v['seen']=round(t-v['received_at']);v['distance']=None
                if not v.get('position_at') or t-v['position_at']>180:v.update(lat=None,lon=None)
                elif loc:v['distance']=round(distance(loc['lat'],loc['lon'],v['lat'],v['lon']),1)
                items.append(v)
            return {'running':running,'available':self.available(),'vessels':items,'messages':self.messages,'invalid':self.invalid,'channels':dict(self.channels),'last_message':self.last,'elapsed':round(t-self.began) if running else 0,'decoder_alive':bool(self.process and self.process.poll() is None),'location':loc,'error':self.state.get('error') if self.state['mode'] in ('idle','marine') else None,'frequencies':[161.975,162.025]}
    def history(self):
        with sqlite3.connect(self.db,timeout=10) as c:
            return [dict(json.loads(r[2]),first_seen=r[0],last_seen=r[1]) for r in c.execute('SELECT first_seen,last_seen,report FROM vessels ORDER BY last_seen DESC LIMIT 500')]
