"""Local ADS-B decoder manager. No external aircraft feeds."""
import json, math, os, re, sqlite3, subprocess, tempfile, threading, time
from pathlib import Path
from receiver import launch
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from datetime import datetime, timezone

def stamp(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def number(v): return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def distance(a,b,c,d):
    a,b,c,d=map(math.radians,(a,b,c,d)); h=math.sin((c-a)/2)**2+math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return 3958.76*2*math.asin(math.sqrt(min(1,max(0,h))))

def reception_stats(raw):
    """Normalize readsb stats without inventing absent RF measurements."""
    if not isinstance(raw,dict): return None
    def section(key):
        x=raw.get(key)
        return x if isinstance(x,dict) else {}
    def local(x):
        y=x.get('local')
        return y if isinstance(y,dict) else {}
    def count(x,key):
        v=x.get(key)
        return int(v) if number(v) and v>=0 else None
    def level(x,key):
        v=x.get(key)
        return round(v,1) if number(v) and v<=0 else None
    def accepted(x):
        a=x.get('accepted')
        return sum(int(v) for v in a) if isinstance(a,list) and a and all(number(v) and v>=0 for v in a) else None
    total=local(section('total'))
    recent=section('last1min')
    window='Recent 1 minute'
    if not local(recent):
        recent=section('latest'); window='Current decoder interval'
    r=local(recent)
    if not total and not r: return None
    n=accepted(r); strong=count(r,'strong_signals')
    gain=raw.get('gain_db',r.get('gain_db',total.get('gain_db')))
    return {'window':window,'window_end':recent.get('end') if number(recent.get('end')) else None,
            'signal':level(r,'signal') if n!=0 else None,'peak':level(r,'peak_signal') if n!=0 else None,
            'noise':level(r,'noise'),'gain':round(gain,1) if number(gain) and gain>=0 else None,
            'samples':count(total,'samples_processed'),'blocks':count(total,'blocks_processed'),
            'dropped_samples':count(total,'samples_dropped'),'dropped_blocks':count(total,'blocks_dropped'),
            'lost_samples':count(total,'samples_lost'),'preambles':count(r,'modes'),'preambles_total':count(total,'modes'),
            'accepted':n,'accepted_total':accepted(total),'strong':strong,
            'strong_percent':round(100*strong/n,1) if n and strong is not None and strong<=n else None,
            'bad_tuner':raw.get('bad_tuner') is True}

def obj(v): return v if isinstance(v,dict) else {}
def short(v): return v.strip()[:160] if isinstance(v,str) else ''
def safe_https(v,hosts):
    if not isinstance(v,str) or len(v)>2048: return ''
    try:
        u=urlparse(v); host=u.hostname or ''
        return v if u.scheme=='https' and not u.username and not u.password and u.port in (None,443) and any(host==h or host.endswith('.'+h) for h in hosts) else ''
    except ValueError: return ''

def external_json(url):
    try:
        req=Request(url,headers={'Accept':'application/json','User-Agent':'SignalHunter-SDR/0.7.0 (https://github.com/shrek1802/SignalHunter-SDR)'})
        with urlopen(req,timeout=4) as r: return obj(json.loads(r.read(262144)))
    except (OSError,ValueError,TypeError): return {}

def aircraft_metadata(hexcode,callsign,fetch=None):
    if not re.fullmatch(r'[0-9a-f]{6}',hexcode): return {}
    fetch=fetch or external_json
    raw=obj(obj(fetch('https://api.adsbdb.com/v0/aircraft/'+hexcode)).get('response'))
    a=obj(raw.get('aircraft'))
    if short(a.get('mode_s')).lower()!=hexcode: a={}
    result={'aircraft':{k:short(a.get(k)) for k in ('registration','type','icao_type','manufacturer','registered_owner','registered_owner_country_name')} if a else None,'route':None,'photo':None}
    if re.fullmatch(r'[A-Z0-9]{2,8}',callsign):
        raw=obj(obj(fetch('https://api.adsbdb.com/v0/callsign/'+callsign)).get('response'))
        r=obj(raw.get('flightroute'))
        if callsign in {short(r.get(k)).upper() for k in ('callsign','callsign_icao','callsign_iata')}:
            def airport(v):
                v=obj(v);return {k:short(v.get(k)) for k in ('iata_code','icao_code','name','municipality','country_name')}
            origin,dest=airport(r.get('origin')),airport(r.get('destination'))
            if (origin['iata_code'] or origin['icao_code']) and (dest['iata_code'] or dest['icao_code']):
                result['route']={'origin':origin,'destination':dest,'airline':short(obj(r.get('airline')).get('name')),'flight_number':short(r.get('callsign_iata'))}
    photos=obj(fetch('https://api.planespotters.net/pub/photos/hex/'+hexcode)).get('photos')
    if isinstance(photos,list):
        for p in photos[:10]:
            p=obj(p);thumb=safe_https(obj(p.get('thumbnail_large') or p.get('thumbnail')).get('src'),('plnspttrs.net','planespotters.net'))
            link=safe_https(p.get('link'),('planespotters.net',));credit=short(p.get('photographer'))
            if thumb and link and credit:
                result['photo']={'url':thumb,'link':link,'credit':credit,'provider':'Planespotters.net','match':'exact','license':'Copyright photographer · linked thumbnail only','license_url':'','cache_allowed':False};break
    if result['photo'] is None and result['aircraft'] and re.fullmatch(r'[A-Z0-9-]{3,16}',result['aircraft']['registration']):
        photos=obj(fetch('https://api.planespotters.net/pub/photos/reg/'+result['aircraft']['registration'])).get('photos')
        for p in photos[:10] if isinstance(photos,list) else []:
            p=obj(p);thumb=safe_https(obj(p.get('thumbnail_large') or p.get('thumbnail')).get('src'),('plnspttrs.net','planespotters.net'))
            link=safe_https(p.get('link'),('planespotters.net',));credit=short(p.get('photographer'))
            if thumb and link and credit:
                result['photo']={'url':thumb,'link':link,'credit':credit,'provider':'Planespotters.net','match':'exact','license':'Copyright photographer · linked thumbnail only','license_url':'','cache_allowed':False};break
    return result

class Radar:
    def __init__(self,data,db,lock,state):
        self.database=None; self.data=data; self.db=db; self.lock=lock; self.state=state
        self.binary=Path(os.environ.get('SIGNALHUNTER_READSB',str(data.parent/'bin'/'readsb')))
        self.config=data/'radar-location.json'; self.location=None
        try: self.location=json.loads(self.config.read_text())
        except (OSError,ValueError): pass
        self.lookup_lock=threading.Lock(); self.stop=threading.Event(); self.process=None; self.reception=None; self.reception_at=None; self.frame={'aircraft':[],'messages':0,'rate':0,'range':None,'unique':0,'updated':None}; self.trails={}; self.last_store=0; self.last_messages=None; self.saved=set(); self.track_session=str(time.time_ns()); self.unique=set(); self.max_range=None
        with sqlite3.connect(db,timeout=10) as c:
            c.execute('CREATE TABLE IF NOT EXISTS aircraft_history(hex TEXT PRIMARY KEY, flight TEXT, first_seen TEXT, last_seen TEXT, altitude TEXT, speed REAL, distance REAL)')
            c.executescript('''CREATE TABLE IF NOT EXISTS aircraft_points(hex TEXT NOT NULL,session TEXT NOT NULL,seen INTEGER NOT NULL,lat REAL NOT NULL,lon REAL NOT NULL,altitude REAL,speed REAL,distance REAL,PRIMARY KEY(hex,session,seen));CREATE INDEX IF NOT EXISTS aircraft_points_seen ON aircraft_points(seen);''')
    def lookup_postcode(self,body):
        code=re.sub(r'\s+', '', str(body.get('postcode','')).upper())
        if not re.fullmatch(r'[A-Z]{1,2}[0-9][0-9A-Z]?[0-9][A-Z]{2}|GIR0AA',code):
            raise ValueError('Enter a full UK postcode, e.g. SW1A 1AA')
        with self.lock:
            if self.state['mode'] in ('radar','marine'): raise ValueError('Stop aircraft radar and marine radar before changing location')
        try:
            req=Request('https://api.postcodes.io/postcodes/'+code,headers={'Accept':'application/json','User-Agent':'SignalHunterSDR/0.4.1'})
            with urlopen(req,timeout=8) as response: result=json.loads(response.read(65536))['result']
        except HTTPError as e:
            raise ValueError('Postcode not found' if e.code==404 else 'Postcode service unavailable; enter coordinates manually') from e
        except (URLError,OSError,ValueError,KeyError,TypeError) as e:
            raise ValueError('Postcode lookup unavailable; enter coordinates manually') from e
        if not isinstance(result,dict) or not number(result.get('latitude')) or not number(result.get('longitude')):
            raise ValueError('No coordinates found for this postcode')
        return self.save_location({'lat':result['latitude'],'lon':result['longitude']},postcode=code[:-3]+' '+code[-3:])
    def save_location(self,body,postcode=None):
        if body.get('lat') in (None,'') and body.get('lon') in (None,''): loc=None
        else:
            lat,lon=float(body['lat']),float(body['lon'])
            if not (-90<=lat<=90 and -180<=lon<=180): raise ValueError('Invalid receiver coordinates')
            loc={'lat':lat,'lon':lon}
            if postcode: loc['postcode']=postcode
        with self.lock:
            if self.state['mode'] in ('radar','marine'): raise ValueError('Stop aircraft radar and marine radar before changing location')
            self.config.write_text(json.dumps(loc)); self.location=loc
            return loc
    def start(self,body):
        gain=str(body.get('gain','auto'))
        if gain!='auto' and not 0<=float(gain)<=49.6: raise ValueError('Invalid gain')
        if not self.binary.is_file() or not os.access(self.binary,os.X_OK): raise ValueError('readsb is missing; run bash prepare-radar.sh')
        with self.lock:
            if self.state['mode']!='idle': raise ValueError('Receiver busy. Stop scanning or listening first.')
            self.stop.clear(); self.reception=None; self.reception_at=None; self.trails={}; self.unique=set(); self.last_messages=None; self.max_range=None; self.last_store=0; self.saved=set(); self.track_session=str(time.time_ns())
            self.frame={'aircraft':[],'messages':0,'rate':0,'range':None,'unique':0,'updated':None}
            self.state.update(mode='radar',message='Starting ADS-B receiver',error=None,started=time.time(),radar_gain=gain)
            threading.Thread(target=self.worker,args=(gain,self.location),daemon=True).start()
    def request_stop(self):
        with self.lock:
            if self.state['mode']=='radar': self.stop.set(); self.state['message']='Stopping aircraft radar…'
    def ingest(self,raw,loc):
        t=time.time(); aircraft=[]; messages=int(raw.get('messages',0)); rate=0
        if self.last_messages:
            old,at=self.last_messages; rate=round(max(0,messages-old)/max(.1,t-at),1)
        self.last_messages=(messages,t)
        for a in raw.get('aircraft',[])[:2000]:
            ident=str(a.get('hex','')).lower()
            if not re.fullmatch(r'~?[0-9a-f]{6}',ident) or not number(a.get('seen')) or a['seen']>60: continue
            item={k:a.get(k) for k in ('hex','flight','alt_baro','gs','track','baro_rate','rssi','seen','seen_pos','lat','lon','r','t','alt_geom','geom_rate','squawk','category','messages')}; item['hex']=ident; item['flight']=str(a.get('flight','') or '').strip()[:12]
            item['distance']=None
            if number(item['lat']) and number(item['lon']) and abs(item['lat'])<=90 and abs(item['lon'])<=180 and number(item['seen_pos']) and item['seen_pos']<=60:
                if loc:
                    item['distance']=round(distance(loc['lat'],loc['lon'],item['lat'],item['lon']),1); self.max_range=max(self.max_range or 0,item['distance'])
                trail=self.trails.setdefault(ident,[]); pt=[item['lat'],item['lon'],item['alt_baro'],round(t,1),item['gs']]
                if not trail or trail[-1][:3]!=pt[:3]: trail.append(pt); del trail[:-600]
                item['trail']=list(trail)
            else: item.update(lat=None,lon=None,trail=[])
            aircraft.append(item); self.unique.add(ident)
        active={a['hex'] for a in aircraft}; self.trails={k:v for k,v in self.trails.items() if k in active}
        if t-self.last_store>=15 or any(a['hex'] not in self.saved for a in aircraft):
            with sqlite3.connect(self.db,timeout=10) as c:
                for a in aircraft:
                    s=stamp(); c.execute('''INSERT INTO aircraft_history VALUES(?,?,?,?,?,?,?) ON CONFLICT(hex) DO UPDATE SET flight=CASE WHEN excluded.flight='' THEN flight ELSE excluded.flight END,last_seen=excluded.last_seen,altitude=excluded.altitude,speed=excluded.speed,distance=CASE WHEN excluded.distance IS NULL THEN distance WHEN distance IS NULL THEN excluded.distance ELSE max(distance,excluded.distance) END''',(a['hex'],a['flight'],s,s,str(a['alt_baro'] or ''),a['gs'],a['distance']))
                    if number(a.get('lat')) and number(a.get('lon')) and number(a.get('seen_pos')) and a['seen_pos']<=15:
                        c.execute('INSERT OR IGNORE INTO aircraft_points VALUES(?,?,?,?,?,?,?,?)',(a['hex'],self.track_session,int(t-a['seen_pos']),a['lat'],a['lon'],a['alt_baro'] if number(a['alt_baro']) else None,a['gs'] if number(a['gs']) else None,a['distance']))
            self.last_store=t; self.saved.update(a['hex'] for a in aircraft)
        if self.database:self.database.observe(aircraft)
        with self.lock: self.frame={'aircraft':aircraft,'messages':messages,'rate':rate,'range':self.max_range,'unique':len(self.unique),'updated':stamp()}
    def worker(self,gain,loc):
        error=None; p=None
        try:
            with tempfile.TemporaryDirectory(prefix='signalhunter-radar-') as tmp, (self.data/'radar.log').open('w') as log:
                args=[str(self.binary),'--device-type','rtlsdr','--device','0','--gain',gain,'--quiet','--write-json',tmp,'--write-json-every','1']
                if loc: args+=['--lat',str(loc['lat']),'--lon',str(loc['lon'])]
                p=launch(args,self.data,stdout=log,stderr=subprocess.STDOUT); self.process=p; begin=time.monotonic(); last=None; stats_last=None
                while not self.stop.wait(1):
                    if p.poll() is not None: raise RuntimeError(f'Decoder exited ({p.returncode}); check radar.log')
                    try:
                        file=Path(tmp)/'aircraft.json'; raw=json.loads(file.read_text()); m=file.stat().st_mtime_ns
                        if m!=last:
                            self.ingest(raw,loc); last=m; begin=time.monotonic()
                            with self.lock: self.state['message']='Receiving ADS-B · 1090 MHz'
                    except (OSError,json.JSONDecodeError): pass
                    try:
                        sf=Path(tmp)/'stats.json'; sm=sf.stat().st_mtime_ns
                        if sm!=stats_last:
                            metrics=reception_stats(json.loads(sf.read_text()))
                            if metrics is not None:
                                with self.lock:
                                    self.reception=metrics; self.reception_at=sf.stat().st_mtime
                            stats_last=sm
                    except (OSError,ValueError,TypeError): pass
                    if time.monotonic()-begin>30: raise RuntimeError('No decoder output for 30 seconds; check radar.log')
        except Exception as e: error=str(e)
        finally:
            if p and p.poll() is None:
                p.terminate()
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:p.kill();p.wait()
            with self.lock:
                self.process=None; self.frame={**self.frame,'aircraft':[],'rate':0}; self.state.update(mode='idle',message='Aircraft radar stopped',error=error)
    def status(self):
        with self.lock:
            running=self.state['mode']=='radar'
            age=max(0,round(time.time()-self.reception_at,1)) if self.reception_at is not None else None
            fresh=running and age is not None and age<=35
            recent=[a['rssi'] for a in self.frame['aircraft'] if number(a.get('rssi')) and a['rssi']<=0 and a['seen']<=5] if running else []
            return {**self.frame,'running':running,'error':self.state.get('error') if self.state['mode'] in ('radar','idle') else None,'location':self.location,'available':self.binary.is_file(),
                    'reception':self.reception if fresh else None,'reception_age':age if running else None,
                    'live_rssi':round(max(recent),1) if recent else None}
    def lookup(self,hexcode):
        if not re.fullmatch(r'[0-9a-f]{6}',hexcode): raise ValueError('Invalid aircraft address')
        with self.lock:
            a=next((a for a in self.frame['aircraft'] if a['hex']==hexcode),None)
            if a is None: raise ValueError('Aircraft is no longer in local reception')
            callsign=a['flight'].upper()
        if self.database:return self.database.lookup(hexcode,callsign)
        if not self.lookup_lock.acquire(blocking=False): raise ValueError('Another aircraft lookup is running; try again')
        try: return aircraft_metadata(hexcode,callsign)
        finally: self.lookup_lock.release()
    def saved_trail(self,hexcode):
        if not re.fullmatch(r'~?[0-9a-f]{6}',hexcode): raise ValueError('Invalid aircraft address')
        with sqlite3.connect(self.db,timeout=10) as c:
            session=c.execute('SELECT session FROM aircraft_points WHERE hex=? ORDER BY seen DESC LIMIT 1',(hexcode,)).fetchone()
            if not session:return {'hex':hexcode,'points':[]}
            pts=c.execute('SELECT lat,lon,altitude,seen,speed FROM aircraft_points WHERE hex=? AND session=? ORDER BY seen DESC LIMIT 2000',(hexcode,session[0])).fetchall()
            # Split after long reception gaps; do not draw an invented connection.
            return {'hex':hexcode,'points':list(reversed(pts))}
    def coverage(self):
        # Aggregate locally received positions into coarse 0.25 degree cells.
        with sqlite3.connect(self.db,timeout=10) as c:
            c.row_factory=sqlite3.Row
            return [dict(r) for r in c.execute("""SELECT (cast(lat*4 AS integer)-(lat*4<cast(lat*4 AS integer)))/4.0 AS lat,(cast(lon*4 AS integer)-(lon*4<cast(lon*4 AS integer)))/4.0 AS lon,count(*) AS points,count(DISTINCT hex) AS aircraft FROM aircraft_points WHERE seen>=? GROUP BY 1,2 ORDER BY points DESC LIMIT 2500""",(int(time.time())-7*86400,))]
    def daily(self):
        with sqlite3.connect(self.db,timeout=10) as c:
            c.row_factory=sqlite3.Row
            return [dict(r) for r in c.execute("SELECT date(seen,'unixepoch') AS day,count(DISTINCT hex) AS aircraft,count(*) AS points,max(distance) AS range FROM aircraft_points WHERE seen>=? GROUP BY day ORDER BY day DESC",(int(time.time())-7*86400,))]
    def history(self):
        with sqlite3.connect(self.db,timeout=10) as c:
            c.row_factory=sqlite3.Row; return [dict(r) for r in c.execute('SELECT * FROM aircraft_history ORDER BY last_seen DESC LIMIT 500')]
