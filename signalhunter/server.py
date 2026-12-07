#!/usr/bin/env python3
"""SignalHunter SDR V0.4 — local-only SDR discovery server."""
import os, json, sqlite3, threading, time, subprocess, signal, csv, math, statistics, secrets, base64, hmac, shutil, re, tempfile
from pathlib import Path
from radar import Radar
from marine import Marine
from aircraft import AircraftDatabase
from receiver import launch
from autonomous import Scheduler, usb_inventory, adaptive_threshold
from live import Live
import updater
from recognition import classify, RATE, signal_type, select_gain, repeatability
from mystery import read_samples
from antenna_test import test_summary, dipole_length
from spectrum_patterns import scan_patterns
from uk_reference import reference_matches, calling_matches, library
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timezone, timedelta
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('SIGNALHUNTER_DATA',str(Path.home()/'signalhunter'/'data')))
DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'signals.db'; CONFIG=DATA/'config.json'
if not CONFIG.exists():
    CONFIG.write_text(json.dumps({'username':'admin','password':secrets.token_urlsafe(12)})); CONFIG.chmod(0o600)
AUTH=json.loads(CONFIG.read_text()); LOCK=threading.RLock(); STOP=threading.Event()
POWER=threading.Event(); INSTANCE=secrets.token_hex(12)
RECOVERY={'enabled':False,'pending':None,'generation':0,'message':'Automatic USB recovery disabled'}
def operation_pending(): return POWER.is_set() or updater.pending()
state={'mode':'idle','session':None,'message':'Receiver ready','sweep':0,'started':None,'params':{},'error':None}; latest={'points':[],'time':None}; proc=None; audio_proc=None; audio_stop=threading.Event()

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
class ClosingConnection(sqlite3.Connection):
    def __exit__(self,*args):
        try: return super().__exit__(*args)
        finally: self.close()
def connect():
    c=sqlite3.connect(DB,timeout=10,factory=ClosingConnection); c.row_factory=sqlite3.Row; return c
with connect() as c:
    c.executescript('''PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, started TEXT, ended TEXT, status TEXT, params TEXT, sweeps INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS signals(id INTEGER PRIMARY KEY, hz INTEGER UNIQUE, first_seen TEXT, last_seen TEXT, hits INTEGER DEFAULT 1, peak REAL, snr REAL, bandwidth INTEGER, label TEXT DEFAULT '', favorite INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS observations(id INTEGER PRIMARY KEY, session_id INTEGER, signal_id INTEGER, seen TEXT, hz INTEGER, peak REAL, snr REAL, bandwidth INTEGER);
    CREATE INDEX IF NOT EXISTS obs_session ON observations(session_id);
    CREATE INDEX IF NOT EXISTS obs_hz ON observations(hz,seen);
    CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY, session_id INTEGER, hz INTEGER, seen TEXT, detected INTEGER, snr REAL);
    CREATE INDEX IF NOT EXISTS checks_session ON checks(session_id);
    CREATE INDEX IF NOT EXISTS checks_hz ON checks(hz);
    CREATE TABLE IF NOT EXISTS recognitions(hz INTEGER PRIMARY KEY, seen TEXT NOT NULL, result TEXT NOT NULL);''')
    c.executescript('''CREATE TABLE IF NOT EXISTS analysis_queue(hz INTEGER PRIMARY KEY,attempts INTEGER NOT NULL DEFAULT 0,next_try REAL NOT NULL DEFAULT 0,outcome TEXT NOT NULL DEFAULT 'pending');
    CREATE TABLE IF NOT EXISTS signal_preferences(hz INTEGER PRIMARY KEY,gain REAL NOT NULL,mode TEXT NOT NULL DEFAULT '');
    CREATE INDEX IF NOT EXISTS queue_due ON analysis_queue(next_try);
    CREATE TABLE IF NOT EXISTS station_rds(hz INTEGER PRIMARY KEY,ps TEXT NOT NULL,pi TEXT NOT NULL,seen TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS signal_changes(id INTEGER PRIMARY KEY,hz INTEGER NOT NULL,seen TEXT NOT NULL,previous TEXT NOT NULL,current TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS signal_changes_hz ON signal_changes(hz,seen);
    CREATE INDEX IF NOT EXISTS obs_seen ON observations(seen);
    CREATE TABLE IF NOT EXISTS analysis_events(id INTEGER PRIMARY KEY,hz INTEGER NOT NULL,seen TEXT NOT NULL,outcome TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS analysis_events_seen ON analysis_events(seen);
    CREATE TABLE IF NOT EXISTS receiver_events(id INTEGER PRIMARY KEY,seen TEXT NOT NULL,kind TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS band_samples(id INTEGER PRIMARY KEY,session_id INTEGER NOT NULL,seen TEXT NOT NULL,lo REAL NOT NULL,hi REAL NOT NULL,gain REAL NOT NULL,floor REAL NOT NULL);
    CREATE INDEX IF NOT EXISTS band_samples_session ON band_samples(session_id);
    CREATE TABLE IF NOT EXISTS learned_bands(profile TEXT NOT NULL,lo INTEGER NOT NULL,hi INTEGER NOT NULL,gain REAL NOT NULL,threshold REAL NOT NULL,seen TEXT NOT NULL,PRIMARY KEY(profile,lo,hi));
    CREATE TABLE IF NOT EXISTS custom_ranges(id INTEGER PRIMARY KEY,lo INTEGER NOT NULL,hi INTEGER NOT NULL,name TEXT NOT NULL,source TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS system_samples(seen TEXT PRIMARY KEY,temp REAL,memory REAL,free_gb REAL,load REAL,usb INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS interference_tests(hz INTEGER PRIMARY KEY,seen TEXT NOT NULL,result TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS analysis_history(id INTEGER PRIMARY KEY,hz INTEGER NOT NULL,seen TEXT NOT NULL,result TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS analysis_history_hz ON analysis_history(hz,id);
    CREATE TABLE IF NOT EXISTS mysteries(hz INTEGER PRIMARY KEY,seen TEXT NOT NULL,result TEXT NOT NULL,score INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS notebook(hz INTEGER PRIMARY KEY,seen TEXT NOT NULL,notes TEXT NOT NULL,source TEXT NOT NULL,confidence TEXT NOT NULL,star INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS authorised_profiles(hz INTEGER PRIMARY KEY,mode TEXT NOT NULL,purpose TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS sweep_patterns(id INTEGER PRIMARY KEY,session_id INTEGER,seen TEXT NOT NULL,result TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS sweep_patterns_seen ON sweep_patterns(seen);
    CREATE TABLE IF NOT EXISTS antenna_tests(id INTEGER PRIMARY KEY,seen TEXT NOT NULL,hz INTEGER NOT NULL,bandwidth INTEGER NOT NULL,setup TEXT NOT NULL,lna INTEGER NOT NULL,result TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS radar_tests(id INTEGER PRIMARY KEY,seen TEXT NOT NULL,setup TEXT NOT NULL,gain TEXT NOT NULL,seconds INTEGER NOT NULL,result TEXT NOT NULL);''')
    if 'ignored' not in {r[1] for r in c.execute('PRAGMA table_info(signals)')}:
        c.execute('ALTER TABLE signals ADD COLUMN ignored INTEGER NOT NULL DEFAULT 0')

radar=Radar(DATA,DB,LOCK,state)
live=Live(LOCK,state,DATA)
marine=Marine(DATA,DB,LOCK,state,lambda:radar.location)
aircraft_db=AircraftDatabase(DATA,DB)
radar.database=aircraft_db

# Split at FM band edges to preserve the existing FM channel grid.
def band_plan(start,end):
    cuts=[start]+[x for x in (88,108) if start<x<end]+[end]
    out=[]
    for a,b in zip(cuts,cuts[1:]):
        n=math.ceil((b-a)/40)
        out.extend((a+(b-a)*i/n,a+(b-a)*(i+1)/n) for i in range(n))
    return out

CB_UK=[27601250+10000*i for i in range(40)]
CB_CEPT=[k*1000 for k in (26965,26975,26985,27005,27015,27025,27035,27055,27065,27075,27085,27105,27115,27125,27135,27155,27165,27175,27185,27205,27215,27225,27255,27235,27245,27265,27275,27285,27295,27305,27315,27325,27335,27345,27355,27365,27375,27385,27395,27405)]

def cb_channel(hz):
    for name,channels in (('UK',CB_UK),('CEPT',CB_CEPT)):
        for i,f in enumerate(channels):
            if abs(hz-f)<=4000: return name,i+1,f
    return None

# Curated service hints, not a comprehensive allocation or licensee database.
UK_SOURCE='https://www.ofcom.org.uk/spectrum/frequencies/uk-fat'
UK_HINTS=[
 (88,108,'FM broadcasting','WFM',180000,'broadcast'),
 (144,146,'Amateur radio','FM / SSB / data',12000,'hobby'),
 (430,440,'Amateur / shared spectrum','FM / SSB / data',12000,'shared'),
 (28,29.7,'Amateur radio','SSB / FM / data',12000,'hobby'),
 (50,52,'Amateur radio','SSB / FM / data',12000,'hobby'),
 (70,70.5,'Amateur radio','SSB / FM / data',12000,'hobby'),
 (174,230,'VHF Band III / DAB broadcasting','Digital / OFDM',None,'shared'),
 (433.05,434.79,'Shared short-range devices / amateur','Digital / bursts / other',None,'shared'),
 (446,446.2,'PMR446 / shared use','Analogue or digital',None,'shared'),
 (863,870,'Short-range devices / shared use','Digital / bursts / other',None,'shared'),
 (108,117.975,'Aeronautical navigation allocation','Navigation signals',None,'allocation'),
 (117.975,137,'Aeronautical mobile allocation','Various',None,'allocation'),
 (1089.5,1090.5,'1090 MHz aircraft surveillance','Pulse data',None,'data'),
 (470,694,'UHF broadcasting / shared use','Digital / other',None,'shared'),
]
def allocation(hz):
    cb=cb_channel(hz)
    if cb:
        return dict(service=f'CB {cb[0]} channel {cb[1]} candidate',expected='FM' if cb[0]=='UK' else 'FM / AM / SSB',bandwidth=9000,kind='hobby',source=UK_SOURCE)
    matches=[r for r in UK_HINTS if r[0]*1e6<=hz<r[1]*1e6]
    if matches:
        a,b,service,expected,bw,kind=min(matches,key=lambda r:r[1]-r[0])
        return dict(service=service,expected=expected,bandwidth=bw,kind=kind,source=UK_SOURCE)
    refs=reference_matches(hz)
    if refs:
        r=refs[0];return dict(service=r['service'],expected='Various / unverified',bandwidth=None,kind='allocation',source=r['source'])
    return dict(service='Unclassified allocation',expected='Unknown',bandwidth=None,kind='unknown',source=UK_SOURCE)

GROUPS=['FM broadcast','CB radio','Amateur radio','Business / shared allocations','Aviation & navigation','Digital broadcasting','Wireless / IoT shared','PMR446','Other digital candidates','Unidentified','Mobile broadband','Satellite & space','Weather & science','Shared radio services']
def database_group(hz,rec=None):
    h=allocation(hz); service=h['service']
    if h['expected']=='WFM': return GROUPS[0]
    if cb_channel(hz): return GROUPS[1]
    if 'short-range' in service.lower(): return GROUPS[6]
    if 'PMR446' in service: return GROUPS[7]
    if 'Amateur' in service: return GROUPS[2]
    if 'Aeronautical' in service or 'aircraft surveillance' in service: return GROUPS[4]
    if 'broadcasting' in service: return GROUPS[5]
    if any(a*1e6<=hz<b*1e6 for a,b in [(138,173.1),(450,470)]): return GROUPS[3]
    refs=reference_matches(hz)
    if refs:return refs[0]['group']
    if signal_type(rec)=='data': return GROUPS[8]
    return GROUPS[9]

def lifecycle(rec,queue,confirmations):
    if rec and (rec.get('overloaded') or rec.get('clip_percent',0)>=.5): return 'Overload suspected'
    if queue=='pending': return 'Queued'
    if queue in ('weak','retry') or signal_type(rec)=='weak': return 'Retry / weak'
    if not rec: return 'Awaiting analysis'
    if confirmations>0: return 'Rechecked'
    return 'Analysed candidate'

def signal_catalog(group='all',offset=0,include_ignored=False):
    records=rows("""SELECT s.*,r.result AS waveform,r.seen AS analysed_at,q.outcome AS queue_outcome,
      (SELECT count(*) FROM checks k WHERE k.hz=s.hz AND k.detected=1) AS confirmations,
      st.ps AS station_name,st.pi AS station_pi
      FROM signals s LEFT JOIN recognitions r ON r.hz=s.hz LEFT JOIN analysis_queue q ON q.hz=s.hz
      LEFT JOIN station_rds st ON st.hz=s.hz ORDER BY s.favorite DESC,s.last_seen DESC""")
    ranges=rows('SELECT * FROM custom_ranges ORDER BY hi-lo,id')
    counts={'all':0,'favourites':0,**{g:0 for g in GROUPS},**{'Custom: '+r['name']:0 for r in ranges},'suspect':0,'ignored':0}
    selected=[]
    for r in records:
        raw=r.pop('waveform');seen=r.pop('analysed_at')
        try: rec=dict(json.loads(raw),seen=seen) if raw else None
        except (ValueError,TypeError): rec=None
        g=database_group(r['hz'],rec);life=lifecycle(rec,r['queue_outcome'],r['confirmations'])
        custom=list(dict.fromkeys('Custom: '+x['name'] for x in ranges if x['lo']<=r['hz']<=x['hi']))
        suspect=life=='Overload suspected'
        if r['ignored']: counts['ignored']+=1
        else:
            counts['all']+=1;counts[g]+=1
            for name in custom: counts[name]+=1
            counts['favourites']+=int(bool(r['favorite']));counts['suspect']+=int(suspect)
        matches=(group=='all' or group==g or group in custom or group=='favourites' and r['favorite'] or group=='suspect' and suspect or group=='ignored' and r['ignored'])
        if matches and (not r['ignored'] or include_ignored or group=='ignored'):
            r.update(group=g,custom_groups=custom,lifecycle=life,category=category(r['hz'],r['bandwidth'] or 0),allocation=allocation(r['hz']),recognition=rec,type=signal_type(rec))
            selected.append(r)
    return {'groups':counts,'items':selected[offset:offset+500],'total':len(selected),'offset':offset}

def import_ranges(items):
    if not isinstance(items,list) or not 1<=len(items)<=80: raise ValueError('Provide 1–80 range objects per import')
    clean=[]
    for x in items:
        if not isinstance(x,dict): raise ValueError('Each range must be an object')
        lo=float(x['start_mhz']);hi=float(x['end_mhz']);name=str(x['name']).strip();source=str(x.get('source','User supplied')).strip()
        if not math.isfinite(lo) or not math.isfinite(hi) or not 24<=lo<=hi<=1750 or not 1<=len(name)<=60 or len(source)>120: raise ValueError('Invalid custom range')
        clean.append((round(lo*1e6),round(hi*1e6),name,source))
    with connect() as c:
        if c.execute('SELECT count(*) FROM custom_ranges').fetchone()[0]+len(clean)>500: raise ValueError('Maximum 500 custom ranges')
        c.executemany('INSERT INTO custom_ranges(lo,hi,name,source) VALUES(?,?,?,?)',clean)
    return len(clean)

def band_profile(params):
    return json.dumps([params.get('antenna',''),bool(params.get('lna')),float(params['gain']),float(params['threshold']),int(params['bin']),bool(params.get('auto_threshold'))],separators=(',',':'))

def learned_band(params,a,b):
    result=rows('SELECT gain,threshold FROM learned_bands WHERE profile=? AND lo=? AND hi=?',(band_profile(params),round(a*1e6),round(b*1e6)))
    return result[0] if result else None

def remember_band(params,a,b,gain,threshold):
    with connect() as c:c.execute('INSERT INTO learned_bands VALUES(?,?,?,?,?,?) ON CONFLICT(profile,lo,hi) DO UPDATE SET gain=excluded.gain,threshold=excluded.threshold,seen=excluded.seen',(band_profile(params),round(a*1e6),round(b*1e6),gain,threshold,now()))

def activity_profile(hz):
    cutoff=(datetime.now(timezone.utc)-timedelta(days=7)).isoformat(timespec='seconds')
    grid=[[0]*24 for _ in range(7)]
    for r in rows("""SELECT cast(strftime('%w',seen) AS integer) AS d,cast(strftime('%H',seen) AS integer) AS h,count(*) AS n FROM observations WHERE hz=? AND seen>=? GROUP BY d,h""",(hz,cutoff)):
        if r['d'] is not None and r['h'] is not None: grid[(r['d']+6)%7][r['h']]=r['n']
    return {'grid':grid,'total':sum(map(sum,grid)),'timezone':'UTC','days':7}

def intel_report(hours=24):
    if hours not in (24,168): raise ValueError('Choose 24 hours or 7 days')
    end=datetime.now(timezone.utc); begin=end-timedelta(hours=hours); cutoff=begin.isoformat(timespec='seconds')
    with connect() as c:
        new=c.execute("SELECT count(*) FROM signals WHERE first_seen>=?",(cutoff,)).fetchone()[0]
        recent=c.execute("SELECT count(*) AS hits,count(DISTINCT hz) AS active FROM observations WHERE seen>=?",(cutoff,)).fetchone()
        checks=c.execute("SELECT count(*) AS total,coalesce(sum(detected),0) AS positive FROM checks WHERE seen>=?",(cutoff,)).fetchone()
        events={r[0]:r[1] for r in c.execute("SELECT outcome,count(*) FROM analysis_events WHERE seen>=? GROUP BY outcome",(cutoff,))}
        latest_analysed=c.execute("SELECT count(*) FROM recognitions WHERE seen>=?",(cutoff,)).fetchone()[0]
        failures=c.execute("SELECT count(*) FROM receiver_events WHERE seen>=?",(cutoff,)).fetchone()[0]
        sessions=c.execute("SELECT started,ended,status FROM sessions WHERE started IS NOT NULL AND (ended IS NULL OR ended>=?)",(cutoff,)).fetchall()
        grouped=c.execute("SELECT o.hz,count(*) AS hits,max(o.snr) AS snr,max(o.bandwidth) AS bandwidth,r.result AS recognition FROM observations o LEFT JOIN recognitions r ON r.hz=o.hz WHERE o.seen>=? GROUP BY o.hz",(cutoff,)).fetchall()
        bands=c.execute("SELECT cast(hz/100000000 AS integer)*100 AS low,count(*) AS hits,count(DISTINCT hz) AS signals FROM observations WHERE seen>=? GROUP BY low ORDER BY low",(cutoff,)).fetchall()
    seconds=0
    for r in sessions:
        try:
            a=datetime.fromisoformat(r['started']);b=datetime.fromisoformat(r['ended']) if r['ended'] else end
            if a.tzinfo is None or b.tzinfo is None: continue
            seconds+=max(0,(min(end,b)-max(begin,a)).total_seconds())
        except (TypeError,ValueError): pass
    categories={}
    for r in grouped:
        try: rec=json.loads(r['recognition']) if r['recognition'] else None
        except (ValueError,TypeError): rec=None
        g=database_group(r['hz'],rec);v=categories.setdefault(g,{'group':g,'signals':0,'hits':0});v['signals']+=1;v['hits']+=r['hits']
    strongest=sorted((dict(r) for r in grouped if r['snr'] is not None),key=lambda r:-r['snr'])[:20]
    for r in strongest: r.pop('recognition',None)
    return {'hours':hours,'from':cutoff,'to':end.isoformat(timespec='seconds'),'session_seconds':round(seconds),'new':new,'active':recent['active'],'observations':recent['hits'],'checks':checks['total'],'positive':checks['positive'],'latest_analysed':latest_analysed,'analysis_events':events,'receiver_errors':failures,'categories':sorted(categories.values(),key=lambda r:-r['hits']),'bands':[dict(r) for r in bands],'strongest':strongest,'queue':queue_counts()}

def receiver_event(kind):
    with connect() as c: c.execute('INSERT INTO receiver_events(seen,kind) VALUES(?,?)',(now(),kind))

def backup_db():
    # SQLite online backup API produces a consistent snapshot including WAL data.
    if shutil.disk_usage(DATA).free<=max(100*1024*1024,DB.stat().st_size*3): raise RuntimeError('Insufficient free disk space for a safe snapshot')
    folder=DATA/'database-backups';folder.mkdir(mode=0o700,exist_ok=True)
    name=datetime.now(timezone.utc).strftime('signals-%Y%m%d-%H%M%S-%f.db')
    target=folder/name;tmp=folder/(name+'.tmp')
    try:
        fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        with connect() as src:
            dst=sqlite3.connect(tmp)
            try:
                src.backup(dst,pages=256,sleep=.05)
                if dst.execute('PRAGMA quick_check').fetchone()[0]!='ok': raise RuntimeError('Snapshot integrity check failed')
            finally: dst.close()
        tmp.replace(target)
        # Retain seven daily/manual snapshots, never touch the live database.
        for p in sorted(folder.glob('signals-*.db'),reverse=True)[7:]: p.unlink()
        return name
    finally:
        if tmp.exists(): tmp.unlink()

BACKUP_LOCK=threading.Lock()
def create_backup():
    with BACKUP_LOCK: return backup_db()

def backup_list():
    folder=DATA/'database-backups'
    result=[]
    for p in sorted(folder.glob('signals-*.db'),reverse=True)[:7]:
        try: result.append({'name':p.name,'bytes':p.stat().st_size})
        except FileNotFoundError: pass
    return result

def daily_backup_worker():
    while True:
        try:
            prefix=datetime.now(timezone.utc).strftime('signals-%Y%m%d-')
            if not any(r['name'].startswith(prefix) for r in backup_list()) and shutil.disk_usage(DATA).free>max(100*1024*1024,DB.stat().st_size*3):
                create_backup()
        except (OSError,sqlite3.Error,RuntimeError): pass
        time.sleep(3600)

def offset_probe(hz,bw,gain):
    if not 24000000<=hz<=1750000000 or gain not in GAIN_STEPS or not 0<=bw<=2000000: raise ValueError('Invalid probe settings')
    with LOCK:
        if scheduler.enabled or operation_pending() or state['mode']!='idle': raise ValueError('Disable autonomous operation and stop receiver before offset comparison')
        STOP.clear();state.update(mode='analysing',message='Comparing RF captures at different tuner offsets',error=None)
    try:
        offsets=[o for o in (-250000,250000,-320000,320000) if 24000000<=hz+o<=1750000000][:2]
        captures=[]
        for offset in offsets:
            r=capture_recognition(hz,bw,gain,persist=False,offset=offset)
            if r is None: raise ValueError('Capture stopped')
            captures.append({'offset':offset,'snr':r['relative_snr'],'clip':r['clip_percent'],'label':r['label']})
        result=probe_result(captures)
        with connect() as c:c.execute('INSERT INTO interference_tests VALUES(?,?,?) ON CONFLICT(hz) DO UPDATE SET seen=excluded.seen,result=excluded.result',(hz,now(),json.dumps(result)))
        return result
    finally:
        with LOCK:state.update(mode='idle',message='Receiver ready')

def probe_result(captures):
    if len(captures)<2 or any(x['clip']>=.5 for x in captures): conclusion='Inconclusive / overload'
    elif min(x['snr'] for x in captures)>=8 and abs(captures[0]['snr']-captures[1]['snr'])<=6: conclusion='RF candidate persists across tuner offsets'
    else: conclusion='Inconsistent capture — transient or tuner artefact possible'
    return {'captures':captures,'conclusion':conclusion,'note':'Sequential measurements cannot distinguish intermittent activity from an artefact with certainty.'}

def interference_hints(hz,rec):
    hints=[]
    if rec and (rec.get('overloaded') or rec.get('clip_percent',0)>=.5):
        hints.append('ADC overload observed; classification unreliable.')
    trials=(rec or {}).get('gain_trials',[])
    if len(trials)>=2 and max(t.get('clip_percent',0) for t in trials)>=.5:
        hints.append('At least one gain trial clipped. Compare lower gain or remove the amplifier.')
    return hints

def analysis_bandwidth(hz,estimated):
    return allocation(hz)['bandwidth'] or max(5000,min(190000,int(estimated or 25000)))

def category(hz,bw):
    hint=allocation(hz)
    if hint['kind']!='unknown': return hint['service']
    cb=cb_channel(hz)
    if cb: return f'CB {cb[0]} channel {cb[1]} candidate'
    if 88e6<=hz<=108e6: return 'FM broadcast band'
    if bw>=100000: return 'Wideband candidate'
    if bw<=25000: return 'Narrowband candidate'
    return 'RF activity — unclassified'


def builtin_audio_modes(hz):
    if 88e6 <= hz <= 108e6: return ['wbfm']
    cb=cb_channel(hz)
    if cb: return ['fm'] if cb[0]=='UK' else ['fm','am','usb','lsb']
    # UK amateur hobby bands; band membership is not proof of permission.
    if any(lo*1e6 <= hz <= hi*1e6 for lo,hi in [(28,29.7),(50,52),(70,70.5),(144,146),(430,440)]):
        return ['fm','am','usb','lsb']
    return []

def audio_modes(hz):
    allowed=builtin_audio_modes(hz)
    extra=rows('SELECT mode FROM authorised_profiles WHERE hz=?',(round(hz),))
    return list(dict.fromkeys(allowed+[r['mode'] for r in extra]))

def save_authorised_profile(body):
    hz=int(body['hz']);mode=str(body['mode']);purpose=str(body.get('purpose','')).strip()
    if not 24000000<=hz<=1750000000 or mode not in ('wbfm','fm','am','usb','lsb') or not 8<=len(purpose)<=150 or body.get('authorised') is not True:raise ValueError('Specify an exact frequency, mode and actual public/authorised reception purpose')
    with connect() as c:c.execute('INSERT INTO authorised_profiles VALUES(?,?,?) ON CONFLICT(hz) DO UPDATE SET mode=excluded.mode,purpose=excluded.purpose',(hz,mode,purpose))

def mystery_capture(hz,bw,gain,seconds):
    global proc
    if not 24000000<=hz<=1750000000 or gain not in GAIN_STEPS or seconds not in (10,30,60) or not 0<=bw<=2000000:raise ValueError('Invalid investigation parameters')
    center=hz+250000 if hz<=1749750000 else hz-250000
    with open(DATA/'receiver.log','a') as log:
        with LOCK:
            if STOP.is_set():return None
            p=launch(['rtl_sdr','-f',str(center),'-s',str(RATE),'-g',str(gain),'-'],DATA,stdout=subprocess.PIPE,stderr=log,bufsize=0);proc=p
        try:
            result=read_samples(p,hz,center,analysis_bandwidth(hz,bw),seconds,STOP)
            if result is None:return None
            result['gain']=gain
            with connect() as c:c.execute('INSERT INTO mysteries VALUES(?,?,?,?) ON CONFLICT(hz) DO UPDATE SET seen=excluded.seen,result=excluded.result,score=excluded.score',(hz,now(),json.dumps(result),result['score']))
            return result
        finally:
            if p.poll() is None:p.terminate()
            try:p.wait(timeout=2)
            except subprocess.TimeoutExpired:p.kill();p.wait()
            p.stdout.close()
            with LOCK:proc=None

def manual_mystery(hz,bw,gain,seconds):
    with LOCK:
        if scheduler.enabled or operation_pending() or state['mode']!='idle':raise ValueError('Stop receiver and disable schedule first')
        STOP.clear();state.update(mode='analysing',message='Investigating coarse RF energy',error=None)
    try:return mystery_capture(hz,bw,gain,seconds)
    finally:
        with LOCK:state.update(mode='idle',message='Receiver ready')

def mystery_for(hz):
    r=rows('SELECT seen,result FROM mysteries WHERE hz=?',(hz,))
    return dict(json.loads(r[0]['result']),seen=r[0]['seen']) if r else None

def similar_patterns(hz,result):
    if not result or not result.get('period_s'):return []
    period=result['period_s'];matches=[]
    for row in rows("SELECT hz,result FROM mysteries WHERE hz!=? AND score>=80 ORDER BY seen DESC LIMIT 1000",(hz,)):
        r=json.loads(row['result']);p=r.get('period_s')
        if not p:continue
        error=abs(period-p)/max(period,p);duty=abs(result['active_fraction']-r['active_fraction'])
        if error<=.15 and duty<=.2:
            matches.append({'hz':row['hz'],'period_s':p,'active_fraction':r['active_fraction'],'difference':round(error+duty,3)})
    return sorted(matches,key=lambda x:x['difference'])[:5]

def mystery_list():
    records=rows("SELECT m.hz,m.seen,m.result,m.score,n.notes,n.source,n.star FROM mysteries m LEFT JOIN notebook n ON n.hz=m.hz LEFT JOIN signals s ON s.hz=m.hz WHERE coalesce(s.ignored,0)=0 ORDER BY coalesce(n.star,0) DESC,m.score DESC,m.seen DESC LIMIT 100")
    return [dict(r,result=json.loads(r['result'])) for r in records]

def save_notebook(body):
    hz=int(body['hz']);notes=str(body.get('notes',''));source=str(body.get('source',''));confidence=str(body.get('confidence','Unknown'))
    if not 24000000<=hz<=1750000000 or len(notes)>2000 or len(source)>120 or confidence not in ('Unknown','Possible','Likely','Confirmed by user'):raise ValueError('Invalid notebook entry')
    with connect() as c:c.execute('INSERT INTO notebook VALUES(?,?,?,?,?,?) ON CONFLICT(hz) DO UPDATE SET seen=excluded.seen,notes=excluded.notes,source=excluded.source,confidence=excluded.confidence,star=excluded.star',(hz,now(),notes,source,confidence,int(body.get('star') is True)))

def resume_last_scan():
    with LOCK:
        if scheduler.enabled or operation_pending() or state['mode']!='idle':raise ValueError('Disable schedule and stop receiver first')
        s=rows("SELECT params FROM sessions ORDER BY id DESC LIMIT 1")
        if not s:raise ValueError('No previous scan configuration')
        start_scan(json.loads(s[0]['params']))

def signal_details(hz):
    saved=rows('SELECT * FROM signals WHERE hz=?',(hz,))
    record=saved[0] if saved else None
    obs=rows('SELECT seen,peak,snr,bandwidth FROM observations WHERE hz=? ORDER BY seen DESC,id DESC LIMIT 150',(hz,))
    checks=rows('SELECT count(*) AS total,coalesce(sum(detected),0) AS positive FROM checks WHERE hz=?',(hz,))[0]
    modes=audio_modes(hz)
    label=category(hz,record['bandwidth']) if record else 'Unclassified RF activity'
    hint=allocation(hz)
    if hint['kind']!='unknown': label=hint['service']
    prefs=rows('SELECT gain,mode FROM signal_preferences WHERE hz=?',(hz,))
    queue=rows('SELECT attempts,next_try,outcome FROM analysis_queue WHERE hz=?',(hz,))
    return {'hz':hz,'record':record,'observations':obs,'checks':checks,'category':label,'audio_modes':modes,'recognition':recognition_for(hz),'allocation':hint,'preferences':prefs[0] if prefs else None,'analysis_queue':queue[0] if queue else None,'group':database_group(hz,recognition_for(hz)),'activity':activity_profile(hz),'changes':rows('SELECT seen,previous,current FROM signal_changes WHERE hz=? ORDER BY id DESC LIMIT 10',(hz,)),'rds':next(iter(rows('SELECT ps,pi,seen FROM station_rds WHERE hz=?',(hz,))),None),'rds_available':bool(shutil.which('redsea')),'interference_hints':interference_hints(hz,recognition_for(hz)),'offset_test':next(iter(rows('SELECT seen,result FROM interference_tests WHERE hz=?',(hz,))),None),'custom_ranges':rows('SELECT name,source FROM custom_ranges WHERE lo<=? AND hi>=? ORDER BY hi-lo',(hz,hz)),'reference_matches':reference_matches(hz),'calling_matches':calling_matches(hz),'mystery':mystery_for(hz),'similar_patterns':similar_patterns(hz,mystery_for(hz)),'notebook':next(iter(rows('SELECT * FROM notebook WHERE hz=?',(hz,))),None),'authorised_profile':next(iter(rows('SELECT * FROM authorised_profiles WHERE hz=?',(hz,))),None),'analysis_history':[dict(json.loads(x['result']),seen=x['seen']) for x in rows('SELECT seen,result FROM analysis_history WHERE hz=? ORDER BY id DESC LIMIT 20',(hz,))]}

def recognition_for(hz):
    saved=rows('SELECT seen,result FROM recognitions WHERE hz=?',(hz,))
    return dict(json.loads(saved[0]['result']),seen=saved[0]['seen']) if saved else None

def capture_recognition(hz,bw,gain,persist=True,offset=None):
    global proc
    center=hz+offset if offset is not None else hz+250000 if hz<=1749750000 else hz-250000
    with tempfile.TemporaryFile() as iq, open(DATA/'receiver.log','a') as log:
        with LOCK:
            if STOP.is_set(): return None
            p=launch(['rtl_sdr','-f',str(center),'-s',str(RATE),'-g',str(gain),'-n',str(RATE),'-'],DATA,stdout=iq,stderr=log); proc=p
        try:
            rc=p.wait(timeout=12)
            if STOP.is_set(): return None
            if rc: raise RuntimeError('I/Q capture failed; check receiver.log')
            iq.seek(0); raw=iq.read(RATE*2)
            result=classify(raw,hz,center,analysis_bandwidth(hz,bw))
            if persist: save_recognition(hz,result)
            return result
        finally:
            if p.poll() is None: p.kill();p.wait()
            with LOCK: proc=None

def save_recognition(hz,result):
    with connect() as c:
        old=c.execute('SELECT result FROM recognitions WHERE hz=?',(hz,)).fetchone()
        if old:
            try: previous=json.loads(old[0]).get('label','')
            except (ValueError,TypeError): previous=''
            current=result.get('label','')
            if previous and current and previous!=current:
                c.execute('INSERT INTO signal_changes(hz,seen,previous,current) VALUES(?,?,?,?)',(hz,now(),previous,current))
        c.execute('INSERT INTO recognitions(hz,seen,result) VALUES(?,?,?) ON CONFLICT(hz) DO UPDATE SET seen=excluded.seen,result=excluded.result',(hz,now(),json.dumps(result)))
        outcome='overload' if result.get('overloaded') or result.get('clip_percent',0)>=.5 else 'weak' if result.get('label')=='Weak / not confirmed' else 'retry' if (result.get('repeatability') or {}).get('state')=='Variable / inconsistent captures' else 'analysed'
        c.execute('INSERT INTO analysis_events(hz,seen,outcome) VALUES(?,?,?)',(hz,now(),outcome))
        evidence=result.get('evidence') or {}
        compact={k:result.get(k) for k in ('label','relative_snr','clip_percent','selected_gain','modulation_candidate','repeatability')}
        compact.update(occupied_hz=evidence.get('occupied_hz'),quality=evidence.get('quality'))
        c.execute('INSERT INTO analysis_history(hz,seen,result) VALUES(?,?,?)',(hz,now(),json.dumps(compact)))
        c.execute('DELETE FROM analysis_history WHERE hz=? AND id NOT IN (SELECT id FROM analysis_history WHERE hz=? ORDER BY id DESC LIMIT 30)',(hz,hz))

def repeat_analysis(hz,bw,result,gain,extra=2,deadline=None):
    if result.get('overloaded') or result.get('clip_percent',0)>=.5:
        return result
    captures=[result]
    for i in range(extra):
        if STOP.is_set() or (deadline is not None and time.monotonic()+14>=deadline):break
        with LOCK:state.update(message=f'Rechecking {hz/1e6:.3f} MHz · capture {i+2}')
        # Same gain, alternate tuner offset; compare RF metrics only.
        offset=-250000 if i%2==0 else 250000
        if not 24000000<=hz+offset<=1750000000:offset=320000 if hz<25000000 else -320000
        r=capture_recognition(hz,bw,gain,persist=False,offset=offset)
        if r is None:break
        captures.append(r)
    r=dict(result,repeatability=repeatability(captures))
    if r['repeatability']['total']>=2 and r['repeatability']['state']!='Repeatable waveform class':
        r['confidence']='Low'
    return r

def manual_recognition(hz,bw,gain,lna=False,deep=False):
    with LOCK:
        if scheduler.enabled or operation_pending() or state['mode']!='idle': raise ValueError('Receiver busy or autonomous operation enabled')
        STOP.clear(); state.update(mode='analysing',message=f'Analysing {hz/1e6:.3f} MHz',error=None)
    try:
        trials=[]
        # rtl_sdr -g 0 means automatic, not zero manual gain. Use 0.9 dB.
        gains=(0.9,3.7,7.7,14.4,20.7,29.7) if lna else (0.9,7.7,14.4,29.7,38.6,49.6)
        for g in gains:
            with LOCK: state.update(message=f'Analysing {hz/1e6:.3f} MHz: gain {g:.1f} dB ({len(trials)+1}/{len(gains)})')
            result=capture_recognition(hz,bw,g,persist=False)
            if result is None or STOP.is_set(): raise ValueError('Analysis stopped')
            trials.append((g,result))
        result=select_gain(trials)
        if deep: result=repeat_analysis(hz,bw,result,result['selected_gain'])
        if STOP.is_set(): raise ValueError('Analysis stopped')
        save_recognition(hz,result)
        return recognition_for(hz)
    finally:
        with LOCK: state.update(mode='idle',message='Receiver ready')

GAIN_STEPS=(0.9,3.7,7.7,14.4,20.7,29.7,38.6,49.6)
def bounded_gain(value,lna=False):
    cap=29.7 if lna else 49.6
    return min((g for g in GAIN_STEPS if g<=cap),key=lambda g:abs(g-value))

def auto_gain_trials(hz,bw,gain,lna,deadline=None):
    start=bounded_gain(gain,lna)
    lower=[g for g in GAIN_STEPS if g<start]
    higher=[g for g in GAIN_STEPS if start<g<=(29.7 if lna else 49.6)]
    trials=[]
    for g in (start, lower[max(0,len(lower)-2)] if lower else 0.9, higher[0] if higher else start,0.9):
        if any(x[0]==g for x in trials): continue
        if STOP.is_set() or (deadline is not None and time.monotonic()+13>=deadline): break
        if trials and trials[-1][1]['clip_percent']>=0.5 and g>trials[-1][0]: continue
        r=capture_recognition(hz,bw,g,persist=False)
        if r is None: break
        trials.append((g,r))
        if len(trials)>=3 and any(r['clip_percent']<.5 for _,r in trials): break
    return select_gain(trials) if trials and not STOP.is_set() else None

def due_candidates(a,b,limit=2):
    return rows("""SELECT s.hz,s.bandwidth,s.snr,coalesce(q.attempts,0) AS attempts FROM signals s
    LEFT JOIN analysis_queue q ON q.hz=s.hz LEFT JOIN recognitions r ON r.hz=s.hz
    WHERE s.ignored=0 AND s.hz BETWEEN ? AND ? AND coalesce(q.next_try,0)<=?
    AND (q.hz IS NOT NULL OR r.hz IS NULL OR datetime(r.seen)<datetime('now','-1 day'))
    ORDER BY coalesce(q.next_try,0),s.favorite DESC,s.first_seen ASC,s.snr DESC LIMIT ?""",(round(a*1e6),round(b*1e6),time.time(),limit))

def queue_result(hz,outcome,attempts):
    delay=86400 if outcome=='analysed' else min(3600,120*2**min(attempts,5))
    with connect() as c: c.execute('INSERT INTO analysis_queue VALUES(?,?,?,?) ON CONFLICT(hz) DO UPDATE SET attempts=excluded.attempts,next_try=excluded.next_try,outcome=excluded.outcome',(hz,attempts+1,time.time()+delay,outcome))

def queue_counts():
    return rows("""SELECT count(*) AS eligible,
    coalesce(sum(CASE WHEN coalesce(q.next_try,0)<=? THEN 1 ELSE 0 END),0) AS due
    FROM signals s LEFT JOIN analysis_queue q ON s.hz=q.hz LEFT JOIN recognitions r ON s.hz=r.hz
    WHERE s.ignored=0 AND (q.hz IS NOT NULL OR r.hz IS NULL OR datetime(r.seen)<datetime('now','-1 day'))""",(time.time(),))[0]

def parse_rds(lines):
    counts={}
    for line in lines:
        try: obj=json.loads(line)
        except (ValueError,TypeError): continue
        if not isinstance(obj,dict): continue
        ps=obj.get('ps');pi=obj.get('pi')
        if not isinstance(ps,str) or not isinstance(pi,str): continue
        ps=''.join(c for c in ps.strip() if c.isprintable())[:8]
        if ps and re.fullmatch(r'0x[0-9a-fA-F]{4}',pi):
            key=(ps,pi.upper().replace('0X','0x'));counts[key]=counts.get(key,0)+1
    if not counts: return None
    pair,n=max(counts.items(),key=lambda x:x[1])
    return {'ps':pair[0],'pi':pair[1]} if n>=2 else None

def capture_rds(hz,gain,seconds=10):
    global proc
    if not 88e6<=hz<108e6 or not shutil.which('redsea'): return None
    a=b=None
    with tempfile.TemporaryFile() as output, open(DATA/'receiver.log','a') as log:
        try:
            with LOCK:
                if STOP.is_set(): return None
                a=launch(['rtl_fm','-M','fm','-s','171k','-f',str(hz),'-g',str(gain),'-'],DATA,stdout=subprocess.PIPE,stderr=log)
                proc=a
            b=subprocess.Popen(['redsea','-i','mpx','-r','171k'],stdin=a.stdout,stdout=output,stderr=log);a.stdout.close()
            until=time.monotonic()+seconds
            while time.monotonic()<until and a.poll() is None and b.poll() is None:
                if STOP.wait(.2): return None
            safe_stop(a)
            try: a.wait(timeout=2)
            except subprocess.TimeoutExpired: a.kill();a.wait()
            try: b.wait(timeout=2)
            except subprocess.TimeoutExpired: b.terminate();b.wait(timeout=2)
            if STOP.is_set(): return None
            output.seek(0);r=parse_rds(output.read(262144).decode('utf-8','replace').splitlines())
            if r:
                with connect() as c: c.execute('INSERT INTO station_rds VALUES(?,?,?,?) ON CONFLICT(hz) DO UPDATE SET ps=excluded.ps,pi=excluded.pi,seen=excluded.seen',(hz,r['ps'],r['pi'],now()))
            return r
        finally:
            for p in (b,a):
                if p and p.poll() is None: p.kill();p.wait()
            with LOCK: proc=None

def manual_rds(hz,gain):
    if not 88e6<=hz<108e6 or gain not in GAIN_STEPS: raise ValueError('Choose an FM broadcast frequency and supported gain')
    if not shutil.which('redsea'): raise ValueError('Optional redsea decoder not installed')
    with LOCK:
        if scheduler.enabled or operation_pending() or state['mode']!='idle': raise ValueError('Receiver busy or autonomous operation enabled')
        STOP.clear();state.update(mode='analysing',message='Decoding public FM station RDS',error=None)
    try: return capture_rds(hz,gain)
    finally:
        with LOCK: state.update(mode='idle',message='Receiver ready')

def diagnostics():
    sizes={}
    for name in ('signals.db','signals.db-wal','receiver.log','receiver.log.1','radar.log'):
        try: sizes[name]=(DATA/name).stat().st_size
        except OSError: sizes[name]=0
    return {'files':sizes,'redsea':bool(shutil.which('redsea')),'rtl_sdr':bool(shutil.which('rtl_sdr')),'rtl_power':bool(shutil.which('rtl_power')),'last_error':state.get('error')}

def maintain():
    with LOCK:
        if state['mode']!='idle' or operation_pending(): raise ValueError('Stop receiver before maintenance')
        with connect() as c: c.execute('PRAGMA optimize');c.execute('PRAGMA wal_checkpoint(PASSIVE)')
        rotate_log()
    return diagnostics()

def rotate_log():
    p=DATA/'receiver.log'
    if p.is_file() and p.stat().st_size>10*1024*1024:
        p.replace(DATA/'receiver.log.1')

def retry_analysis(hz):
    with connect() as c:
        if not c.execute('SELECT 1 FROM signals WHERE hz=? AND ignored=0',(hz,)).fetchone(): raise ValueError('Choose a saved, non-ignored signal')
        c.execute("INSERT INTO analysis_queue VALUES(?,0,0,'pending') ON CONFLICT(hz) DO UPDATE SET next_try=0,outcome='pending'",(hz,))

def save_preferences(hz,gain,mode):
    if not 24000000<=hz<=1750000000 or not math.isfinite(gain) or gain not in GAIN_STEPS or (mode and mode not in audio_modes(hz)): raise ValueError('Invalid saved receiver settings')
    with connect() as c: c.execute('INSERT INTO signal_preferences VALUES(?,?,?) ON CONFLICT(hz) DO UPDATE SET gain=excluded.gain,mode=excluded.mode',(hz,gain,mode))

def safe_stop(p):
    if p and p.poll() is None:
        try: p.send_signal(signal.SIGINT)
        except ProcessLookupError: pass

def parse_row(row):
    if len(row)<8: return None
    try:
        lo,hi,step=float(row[2]),float(row[3]),float(row[4]); vals=[float(x) for x in row[6:]]
        if not all(math.isfinite(x) for x in vals) or step<=0: return None
        return (row[0].strip()+' '+row[1].strip(),lo,hi,step,vals)
    except (ValueError,IndexError): return None

def analyze(rows,threshold,fm,smart=False,cb=False):
    points=[]; found=[]
    for _,lo,hi,step,vals in rows:
        # Discard unreliable outer bins and the DC bin; use a local percentile
        # baseline so broad tuner passband curvature isn't treated as a signal.
        n=len(vals); margin=1; center=n//2
        for i in range(margin,n-margin):
            f=lo+i*step
            if f<lo or f>=hi: continue
            points.append([round(f),round(vals[i],2)])
        active=[]
        for i in range(margin,n-margin):
            if abs(i-center)<=1: continue
            window=sorted(vals[max(margin,i-18):min(n-margin,i+19)])
            if len(window)<5: continue
            base=window[int(.25*(len(window)-1))]
            delta=vals[i]-base
            if delta>=threshold: active.append((i,delta))
        groups=[]
        for item in active:
            if not groups or item[0]-groups[-1][-1][0]>2: groups.append([item])
            else: groups[-1].append(item)
        for g in groups:
            if len(g)<2 and not ((smart or cb) and g[0][1]>=threshold+3): continue
            i,d=max(g,key=lambda q:vals[q[0]])
            freq=lo+i*step; grid=100000 if fm else max(5000,round(step/1000)*1000)
            channel=cb_channel(freq) if cb else None
            if cb and channel is None: continue
            found.append((channel[2] if channel else int(round(freq/grid)*grid),vals[i],max(x[1] for x in g),int((g[-1][0]-g[0][0]+1)*step)))
    # Merge same frequency across overlapping FFT hops.
    unique={}
    for f,p,s,b in found:
        if f not in unique or s>unique[f][2]: unique[f]=(f,p,s,b)
    return sorted(points),list(unique.values())

def commit_sweep(rows,sid,params):
    global latest
    if not rows: return []
    fm=params['start']>=88 and params['end']<=108
    cb=params.get('cb',False)
    points,found=analyze(rows,params['threshold'],fm,params.get('smart',False),cb)
    stamp=now()
    patterns=scan_patterns(points,found,rows)
    with connect() as c:
        if patterns['combs'] or patterns['clusters']:
            c.execute('INSERT INTO sweep_patterns(session_id,seen,result) VALUES(?,?,?)',(sid,stamp,json.dumps(patterns)))
            c.execute('DELETE FROM sweep_patterns WHERE id NOT IN (SELECT id FROM sweep_patterns ORDER BY id DESC LIMIT 500)')
        accepted=[]; new=[]; seen=set()
        for hz,p,s,b in sorted(found,key=lambda x:-x[2]):
            tolerance=0 if fm or cb else min(15000,max(2500,params['bin']*500))
            match=c.execute('SELECT hz,ignored FROM signals WHERE hz BETWEEN ? AND ? ORDER BY abs(hz-?) LIMIT 1',(hz-tolerance,hz+tolerance,hz)).fetchone()
            if match and match['ignored']: continue
            if params.get('strategy')=='monitor' and not match: continue
            if match: hz=match['hz']
            if hz in seen: continue
            seen.add(hz); accepted.append((hz,p,s,b))
            if not match: new.append((hz,p,s,b))
            c.execute('''INSERT INTO signals(hz,first_seen,last_seen,peak,snr,bandwidth) VALUES(?,?,?,?,?,?)
            ON CONFLICT(hz) DO UPDATE SET last_seen=excluded.last_seen,hits=hits+1,peak=max(peak,excluded.peak),snr=max(snr,excluded.snr),bandwidth=excluded.bandwidth''',(hz,stamp,stamp,p,s,b))
            ident=c.execute('SELECT id FROM signals WHERE hz=?',(hz,)).fetchone()[0]
            c.execute('INSERT INTO observations(session_id,signal_id,seen,hz,peak,snr,bandwidth) VALUES(?,?,?,?,?,?,?)',(sid,ident,stamp,hz,p,s,b))
        c.execute('UPDATE sessions SET sweeps=sweeps+1 WHERE id=?',(sid,))
        if points:
            floor=statistics.median(p[1] for p in points)
            c.execute('INSERT INTO band_samples(session_id,seen,lo,hi,gain,floor) VALUES(?,?,?,?,?,?)',(sid,stamp,params['start'],params['end'],params['gain'],floor))
    found=accepted
    with LOCK:
        latest={'points':points,'time':stamp,'patterns':patterns,'candidates':len(found),'peaks':[{'hz':f,'peak':p,'snr':s,'bandwidth':b} for f,p,s,b in sorted(found,key=lambda x:-x[2])],'session':sid,'sweep':state['sweep']+1}
        state['sweep']+=1
    return new

def scan_worker(sid,params):
    global proc
    status='complete'; error=None; rows=[]; key=None; log=None; p=None
    try:
        cmd=['rtl_power','-f',f"{round(params['start']*1e6)}:{round(params['end']*1e6)}:{params['bin']*1000}",'-g',str(params['gain']),'-i',str(params['interval'])+'s','-c','20%']
        if params['duration']: cmd+=['-e',str(params['duration']*60)+'s']
        cmd+=['-']
        log=open(DATA/'receiver.log','a'); p=launch(cmd,DATA,stdout=subprocess.PIPE,stderr=log,text=True,bufsize=1)
        with LOCK:
            proc=p
            if STOP.is_set(): safe_stop(p)
        for row in csv.reader(p.stdout):
            item=parse_row(row)
            if not item: continue
            if key is not None and item[0]!=key:
                commit_sweep(rows,sid,params); rows=[]
            rows.append(item); key=item[0]
            if STOP.is_set(): safe_stop(p)
        # On normal expiry last sweep is complete; on manual interruption don't commit partial data.
        rc=p.wait()
        if rows and not STOP.is_set() and rc==0: commit_sweep(rows,sid,params)
        if STOP.is_set(): status='stopped'
        elif rc!=0: status='error'; error=f'rtl_power exited with code {rc}; see receiver.log'
        elif state['sweep']==0: status='error'; error='No complete sweep received; check receiver.log'
    except Exception as e: status='error'; error=str(e)
    finally:
        if p:
            if p.poll() is None:p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
            if p.stdout:p.stdout.close()
        if log: log.close()
        with connect() as c: c.execute('UPDATE sessions SET ended=?,status=? WHERE id=?',(now(),status,sid))
        with LOCK:
            proc=None; state.update(mode='idle',message='Scan '+status,error=error)

def capture_band(params,deadline):
    """Run one bounded rtl_power capture; never hold the dongle after return."""
    global proc
    seconds=params['interval']
    if STOP.is_set() or (deadline and time.monotonic()+seconds+1>=deadline): return []
    cmd=['rtl_power','-f',f"{round(params['start']*1e6)}:{round(params['end']*1e6)}:{params['bin']*1000}",'-g',str(params['gain']),'-i',str(seconds)+'s','-e',str(seconds)+'s','-c','20%','-']
    with tempfile.TemporaryFile(mode='w+t') as output, open(DATA/'receiver.log','a') as log:
        with LOCK:
            if STOP.is_set(): return []
            p=launch(cmd,DATA,stdout=output,stderr=log,text=True); proc=p
        try:
            limit=time.monotonic()+max(20,seconds*3+10)
            while p.poll() is None:
                if STOP.wait(.1) or (deadline and time.monotonic()>=deadline): return []
                if time.monotonic()>=limit: raise RuntimeError('Receiver sweep timed out; see receiver.log')
            if STOP.is_set(): return []
            if p.returncode!=0: raise RuntimeError(f'rtl_power exited with code {p.returncode}; see receiver.log')
            output.seek(0); groups={}
            for raw in csv.reader(output):
                r=parse_row(raw)
                if r: groups.setdefault(r[0],[]).append(r)
            if not groups: raise RuntimeError('No sweep data received; see receiver.log')
            return list(groups.values())[0]
        finally:
            safe_stop(p)
            try: p.wait(timeout=2)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
            with LOCK: proc=None

def priority_plan(plan):
    # Broad band priorities from recent observations, not individual transmitter schedules.
    # Every band still receives one sweep each cycle.
    cutoff=(datetime.now(timezone.utc)-timedelta(days=7)).isoformat(timespec='seconds')
    hour=datetime.now(timezone.utc).strftime('%H')
    activity=rows("SELECT hz,count(*) AS n FROM observations WHERE seen>=? AND strftime('%H',seen)=? GROUP BY hz",(cutoff,hour))
    scores=[0]*len(plan)
    for r in activity:
        for i,(a,b) in enumerate(plan):
            if a*1e6<=r['hz']<b*1e6:
                scores[i]+=min(20,r['n']);break
    return sorted(enumerate(plan),key=lambda x:-scores[x[0]])

def smart_worker(sid,params):
    status='complete'; error=None
    deadline=time.monotonic()+params['duration']*60 if params['duration'] else None
    plan=band_plan(params['start'],params['end']); cycle=0; checked={}; band_gains={}; strategy=params.get('strategy','automatic')
    def expired(): return STOP.is_set() or (deadline is not None and time.monotonic()+params['interval']+1>=deadline)
    try:
        while not expired():
            cycle+=1
            for i,(a,b) in (priority_plan(plan) if params.get('priorities') else enumerate(plan)):
                if expired(): break
                learned=learned_band(params,a,b) if params.get('learn') and params.get('adaptive') else None
                initial=bounded_gain(min(params['gain'],learned['gain']) if learned else params['gain'],params.get('lna',False)) if params.get('adaptive') else params['gain']
                band=dict(params,start=a,end=b,gain=band_gains.get(i,initial),threshold=learned['threshold'] if learned and params.get('auto_threshold') else params['threshold'])
                with LOCK: state.update(message=f'Discovery · band {i+1}/{len(plan)}',band=[a,b],cycle=cycle,phase='sweep',active_gain=band['gain'])
                sweep=[]
                for attempt in range(3 if params.get('recover') else 1):
                    if expired(): break
                    try:
                        sweep=capture_band(band,deadline);break
                    except (RuntimeError,OSError,subprocess.TimeoutExpired):
                        receiver_event('sweep_error')
                        if not params.get('recover') or attempt==2: raise
                        with LOCK: state.update(message='Receiver retry · '+str(attempt+1)+'/2')
                        if STOP.wait(3): break
                if not sweep: break
                if params.get('auto_threshold'): band['threshold']=adaptive_threshold(sweep,params['threshold'])
                new=commit_sweep(sweep,sid,band)
                # Limit analysis overhead and revisit previously detected signals in later cycles.
                with LOCK: peaks=list(latest.get('peaks',[]))
                candidates=[p for p in peaks if time.monotonic()-checked.get(p['hz'],-1e9)>120]
                fresh={p[0] for p in new}; candidates.sort(key=lambda p:(p['hz'] not in fresh,checked.get(p['hz'],-1e9),-p['snr']))
                if strategy=='monitor':
                    known=rows('SELECT hz,bandwidth,snr FROM signals WHERE ignored=0 AND hz>=? AND hz<? ORDER BY favorite DESC,last_seen DESC LIMIT 100',(round(a*1e6),round(b*1e6)))
                    candidates=[p for p in known if time.monotonic()-checked.get(p['hz'],-1e9)>120]
                    candidates.sort(key=lambda p:checked.get(p['hz'],-1e9))
                for candidate in candidates[:1 if params.get('auto_analyse') else 2]:
                    if expired(): break
                    hz=candidate['hz']; f=hz/1e6; checked[hz]=time.monotonic()
                    lo=max(24,min(1749,f-.4)); hi=lo+1
                    # Offset centre so the target is not on the DC bin.
                    with LOCK: state.update(message=f'Checking {f:.3f} MHz',phase='verify',band=[lo,hi])
                    detail=capture_band(dict(band,start=lo,end=hi,bin=5,interval=min(5,params['interval'])),deadline)
                    if not detail: break
                    _,peaks2=analyze(detail,band['threshold'],False,True)
                    tol=max(10000,min(100000,candidate['bandwidth']//2+params['bin']*1000))
                    matches=[p for p in peaks2 if abs(p[0]-hz)<=tol]
                    with connect() as c: c.execute('INSERT INTO checks(session_id,hz,seen,detected,snr) VALUES(?,?,?,?,?)',(sid,hz,now(),int(bool(matches)),max((p[2] for p in matches),default=None)))
                # Persistent queue is independent of whether a candidate appeared in this sweep.
                repeated=False
                if params.get('auto_analyse') and strategy!='discovery':
                    for candidate in due_candidates(a,b,4 if strategy=='investigation' else 2):
                        if expired() or (deadline is not None and time.monotonic()+13>=deadline): break
                        hz=candidate['hz']; attempts=candidate['attempts']
                        with LOCK: state.update(message=f'Queued analysis · {hz/1e6:.5f} MHz',phase='recognition')
                        try:
                            if params.get('adaptive'):
                                r=auto_gain_trials(hz,candidate['bandwidth'],band['gain'],params.get('lna',False),deadline)
                            else:
                                r=capture_recognition(hz,candidate['bandwidth'],band['gain'],persist=False)
                            if r is None or STOP.is_set(): break
                            if params.get('deep_analysis') and not repeated and not r.get('overloaded') and r.get('clip_percent',0)<.5 and r.get('relative_snr',0)>=8 and r.get('confidence')=='Low':
                                repeated=True
                                r=repeat_analysis(hz,candidate['bandwidth'],r,r.get('selected_gain',band['gain']),extra=1,deadline=deadline)
                            if STOP.is_set(): break
                            # Clipping is a receiver diagnostic, not a reason to delete a signal.
                            if r.get('overloaded') or r.get('clip_percent',0)>=.5:
                                r.update(label='Unknown / possible overload',confidence='Low',mode='—',reason='ADC clipping makes classification unreliable.')
                                outcome='overload'
                            elif r.get('label')=='Weak / not confirmed': outcome='weak'
                            elif (r.get('repeatability') or {}).get('state')=='Variable / inconsistent captures': outcome='retry'
                            else: outcome='analysed'
                            save_recognition(hz,r); queue_result(hz,outcome,attempts)
                            if params.get('rds') and outcome=='analysed' and r.get('label')=='Likely broadcast audio' and shutil.which('redsea') and not rows("SELECT 1 FROM station_rds WHERE hz=? AND datetime(seen)>datetime('now','-7 days')",(hz,)) and (deadline is None or time.monotonic()+16<deadline):
                                try: capture_rds(hz,r.get('selected_gain',band['gain']))
                                except (OSError,RuntimeError,subprocess.TimeoutExpired): pass
                            if params.get('adaptive') and (outcome=='overload' or any(x['gain']==band['gain'] and x['clip_percent']>=.5 for x in r.get('gain_trials',[]))):
                                lower=[g for g in GAIN_STEPS if g<band['gain']]
                                if lower: band_gains[i]=min(r.get('selected_gain',lower[-1]),lower[-1])
                        except (RuntimeError,ValueError,OSError,subprocess.TimeoutExpired) as e:
                            queue_result(hz,'retry',attempts)
                            with open(DATA/'receiver.log','a') as log: log.write(f'Queued analysis skipped: {e}\n')
                if params.get('mystery_hunt') and not expired() and (deadline is None or time.monotonic()+20<deadline):
                    candidates=rows("""SELECT s.hz,s.bandwidth,r.result FROM signals s JOIN recognitions r ON r.hz=s.hz LEFT JOIN mysteries m ON m.hz=s.hz LEFT JOIN notebook n ON n.hz=s.hz
                    WHERE s.ignored=0 AND s.hz BETWEEN ? AND ? AND datetime(s.last_seen)>datetime('now','-30 minutes')
                    AND (m.hz IS NULL OR datetime(m.seen)<datetime('now','-1 day'))
                    ORDER BY coalesce(n.star,0) DESC,m.seen,s.snr DESC LIMIT 12""",(round(a*1e6),round(b*1e6)))
                    for candidate in candidates:
                        rec=json.loads(candidate['result'])
                        if rec.get('clip_percent',0)>=.5 or rec.get('overloaded') or rec.get('relative_snr',0)<8 or rec.get('label') in ('Likely broadcast audio','Weak / not confirmed','Likely carrier'):continue
                        with LOCK:state.update(message=f'Mystery investigation · {candidate["hz"]/1e6:.3f} MHz',phase='mystery')
                        try:mystery_capture(candidate['hz'],candidate['bandwidth'],bounded_gain(rec.get('selected_gain',band['gain']),params.get('lna',False)),10)
                        except (RuntimeError,OSError,ValueError,subprocess.TimeoutExpired):receiver_event('mystery_capture_error')
                        break
                if params.get('learn') and params.get('adaptive'): remember_band(params,a,b,band_gains.get(i,band['gain']),band['threshold'])
            if cycle%10==0:
                rotate_log()
                with connect() as c: c.execute('PRAGMA optimize')
            # No tight loop when an incomplete band is returned near expiry.
            if expired(): break
        if STOP.is_set(): status='stopped'
        elif state['sweep']==0: status='error'; error='No complete sweep received; increase session duration or check receiver.log'
    except Exception as e: status='error'; error=str(e)
    finally:
        with connect() as c: c.execute('UPDATE sessions SET ended=?,status=? WHERE id=?',(now(),status,sid))
        with LOCK: state.update(mode='idle',message='Scan '+status,error=error,phase=None,band=None)

def start_scan(body,scheduled=False):
    global latest
    params={k:float(body.get(k,d)) for k,d in [('start',88),('end',108),('gain',29.7),('threshold',6),('interval',5),('duration',60),('bin',25)]}
    if not all(math.isfinite(v) for v in params.values()): raise ValueError('Invalid scan settings')
    for k in ('interval','duration','bin'): params[k]=int(params[k])
    params['smart']=str(body.get('smart','false')).lower() in ('true','1','on','smart')
    params['auto_analyse']=str(body.get('auto_analyse','false')).lower() in ('true','1','on')
    params['adaptive']=str(body.get('adaptive','false')).lower() in ('true','1','on')
    params['lna']=str(body.get('lna','false')).lower() in ('true','1','on')
    params['strategy']=str(body.get('strategy','automatic'))
    if params['strategy'] not in ('automatic','discovery','investigation','monitor'): raise ValueError('Invalid smart strategy')
    if not params['smart']: params['strategy']='automatic'
    for key in ('recover','resume','rds','priorities','learn','auto_threshold','deep_analysis','mystery_hunt'): params[key]=str(body.get(key,'false')).lower() in ('true','1','on')
    params['antenna']=str(body.get('antenna','')).strip()[:80]
    params['cb']=26.95<=params['start']<params['end']<=28.01 and params['bin']<=2 and not params['smart']
    if not (24<=params['start']<params['end']<=1750 and .1<=params['end']-params['start']<=(1726 if params['smart'] else 100) and 0<=params['gain']<=49.6 and 3<=params['threshold']<=30 and 2<=params['interval']<=60 and 0<=params['duration']<=1440 and 1<=params['bin']<=100): raise ValueError('Check settings: 24–1750 MHz, span 0.1–100 MHz (or full range in smart mode), duration 0–1440 min, gain 0–49.6 dB, threshold 3–30 dB')
    with LOCK:
        if (scheduler.enabled and not scheduled) or operation_pending() or state['mode']!='idle': raise ValueError('Receiver busy or autonomous operation enabled')
        clear_recovery();STOP.clear(); latest={'points':[],'time':None}; rotate_log()
        with connect() as c: sid=c.execute('INSERT INTO sessions(started,status,params) VALUES(?,?,?)',(now(),'running',json.dumps(params))).lastrowid
        state.update(mode='scanning',session=sid,message='Scanning',sweep=0,started=time.time(),params=params,error=None,phase=None,band=None,cycle=0)
        threading.Thread(target=smart_worker if params['smart'] else scan_worker,args=(sid,params),daemon=True).start()

def stop_scan():
    with LOCK:
        clear_recovery()
        if state['mode']=='scanning':
            with connect() as c:
                p=dict(state['params'],resume=False);c.execute('UPDATE sessions SET params=? WHERE id=?',(json.dumps(p),state['session']))
            STOP.set(); safe_stop(proc); state['message']='Stopping after current sweep…'

def health():
    try: temp=round(int(Path('/sys/class/thermal/thermal_zone0/temp').read_text())/1000,1)
    except Exception: temp=None
    mem={}
    for line in Path('/proc/meminfo').read_text().splitlines():
        parts=line.split(); mem[parts[0].rstrip(':')]=int(parts[1])
    d=shutil.disk_usage(DATA)
    return {'temp':temp,'memory':round(100*(1-mem['MemAvailable']/mem['MemTotal']),1),'disk':round(100*d.used/d.total,1),'free_gb':round(d.free/1e9,1),'load':round(os.getloadavg()[0],2)}

def usb_present():
    return any(x['kind']=='RTL-SDR candidate' for x in usb_inventory())

def clear_recovery():
    RECOVERY['generation']+=1
    RECOVERY.update(pending=None,message='Automatic USB recovery ready' if RECOVERY['enabled'] else 'Automatic USB recovery disabled')

def recovery_config(enabled):
    with LOCK:
        updater.write(DATA/'usb-recovery.json',{'enabled':enabled})
        RECOVERY['enabled']=enabled;clear_recovery()
    return recovery_status()

def recovery_status():
    with LOCK:return {'enabled':RECOVERY['enabled'],'waiting':RECOVERY['pending'] is not None,'message':RECOVERY['message'],'usb_present':usb_present()}

def receiver_context():
    if state['mode']=='scanning' and state['params'].get('duration')==0:
        return {'mode':'scanning','params':dict(state['params']),'session':state['session']}
    if state['mode']=='marine':return {'mode':'marine','gain':state.get('marine_gain','auto'),'ppm':state.get('marine_ppm',0)}
    if state['mode']=='radar':return {'mode':'radar','gain':state.get('radar_gain','auto'),'started':state.get('started')}
    return None

def stop_current():
    mode=state['mode']
    if mode in ('scanning','analysing'):STOP.set();safe_stop(proc)
    elif mode=='radar':radar.request_stop()
    elif mode=='marine':marine.request_stop()
    elif mode=='live-detail':live.stop.set()
    elif mode=='listening':audio_stop.set();safe_stop(audio_proc)

def restart_context(ctx):
    if not ctx:return
    if ctx['mode']=='scanning':start_scan(ctx['params'])
    elif ctx['mode']=='radar':radar.start({'gain':ctx['gain']})
    elif ctx['mode']=='marine':marine.start({'gain':ctx['gain'],'ppm':ctx.get('ppm',0)})

def usb_recovery_worker():
    last=None;last_present=None;generation=-1
    while True:
        try:
            present=usb_present()
            with LOCK:
                if generation!=RECOVERY['generation']:
                    last=None;generation=RECOVERY['generation']
                ctx=receiver_context()
                if not RECOVERY['enabled'] or scheduler.enabled or operation_pending():
                    last=None;RECOVERY['pending']=None
                else:
                    if last_present is True and not present and (ctx or (last and state.get('error'))):
                        RECOVERY['pending']={'ctx':ctx or last,'expires':time.monotonic()+300}
                        RECOVERY['message']='USB receiver disconnected; waiting for reconnection'
                        receiver_event('usb_disconnect')
                        stop_current()
                    pending=RECOVERY['pending']
                    if pending:
                        if time.monotonic()>pending['expires']:
                            RECOVERY.update(pending=None,message='Recovery expired; reconnect manually')
                        elif present and state['mode']=='idle':
                            RECOVERY['pending']=None
                            try:restart_context(pending['ctx']);RECOVERY['message']='Receiver reopened after USB reconnect'
                            except (ValueError,OSError,RuntimeError) as e:RECOVERY['message']='Recovery failed: '+str(e)
                    last=ctx if ctx else (last if state.get('error') else None)
                last_present=present
        except (OSError,ValueError,sqlite3.Error) as e:RECOVERY['message']=str(e)
        time.sleep(2)

def wait_idle(seconds=25):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        with LOCK:
            if state['mode']=='idle':return True
        time.sleep(.2)
    return False

def power_available(action):
    try:return subprocess.run(['/usr/bin/systemctl','is-active','--quiet','signalhunter-power-'+action+'.path'],timeout=3).returncode==0
    except (OSError,subprocess.TimeoutExpired):return False

def power_status():
    return {'restart':power_available('restart'),'reboot':power_available('reboot'),'busy':POWER.is_set(),'instance':INSTANCE,'recovery':recovery_status()}

def power_worker(action,resume,ctx):
    try:
        if not wait_idle():raise RuntimeError('Receiver did not stop cleanly; action cancelled')
        if action=='reconnect':
            if not usb_present():raise RuntimeError('RTL-SDR not found on USB; check extension cable')
            # Bounded raw sample read to /dev/null, no audio/content retained.
            with open(DATA/'receiver.log','a') as log:
                p=launch(['rtl_sdr','-f','100000000','-g','0.9','-s',str(RATE),'-n','32768','/dev/null'],DATA,stdout=log,stderr=log)
                try:
                    if p.wait(timeout=8):raise RuntimeError('SDR sample test failed')
                finally:
                    if p.poll() is None:p.kill();p.wait()
            with LOCK:
                POWER.clear()
                if resume:restart_context(ctx)
                RECOVERY['message']='SDR reopened and sample read succeeded'
            return
        # Finish existing receiver writes; SQLite WAL remains crash-safe.
        with connect() as c:c.execute('PRAGMA wal_checkpoint(PASSIVE)')
        if resume and ctx and ctx['mode']=='scanning' and not scheduler.enabled:updater.write(DATA/'power-resume.json',ctx['params'])
        else:(DATA/'power-resume.json').unlink(missing_ok=True)
        marker=DATA/('power-'+action+'.request')
        marker.touch(mode=0o600,exist_ok=False)
        # If systemd refuses the action, unblock the application rather than hanging.
        time.sleep(45)
        marker.unlink(missing_ok=True);(DATA/'power-resume.json').unlink(missing_ok=True)
        RECOVERY['message']='System action did not complete; check systemd journal'
    except (OSError,ValueError,RuntimeError,sqlite3.Error,subprocess.SubprocessError) as e:
        RECOVERY['message']='Recovery action failed: '+str(e)
    finally:POWER.clear()

def request_power(body):
    action=body.get('action');resume=body.get('resume') is True
    if action not in ('restart','reboot','reconnect') or body.get('confirmed') is not True:raise ValueError('Confirm a supported system action')
    if action!='reconnect' and not power_available(action):raise ValueError('Run the one-time power permission setup on the Pi')
    with LOCK:
        if operation_pending():raise ValueError('System operation already running')
        ctx=receiver_context()
        if action=='reconnect' and scheduler.enabled:raise ValueError('Disable autonomous schedule before reconnecting')
        POWER.set();clear_recovery()
        try:
            if not resume and scheduler.enabled:scheduler.disable()
            stop_current()
            RECOVERY['message']='Stopping receiver safely for '+action
            threading.Thread(target=power_worker,args=(action,resume,ctx),daemon=True).start()
        except Exception:
            POWER.clear();raise
    return {'accepted':True,'instance':INSTANCE}

def run_antenna_test(body):
    hz=int(body['hz']);bw=int(body.get('bandwidth',25000));setup=str(body.get('setup','')).strip();lna=body.get('lna') is True
    if not 24000000<=hz<=1750000000 or not 1000<=bw<=190000 or not 1<=len(setup)<=100:raise ValueError('Choose frequency, bandwidth and setup name')
    with LOCK:
        if operation_pending() or scheduler.enabled or state['mode']!='idle':raise ValueError('Stop receiver and disable autonomous schedule')
        STOP.clear();state.update(mode='analysing',message='Antenna gain test',error=None)
    try:
        trials=[];gains=(.9,7.7,14.4,29.7) if lna else (.9,14.4,29.7,49.6)
        for round_no in range(2):
            for g in gains:
                with LOCK:state['message']=f'Antenna test · {g} dB · pass {round_no+1}/2'
                r=capture_recognition(hz,bw,g,persist=False)
                if r is None or STOP.is_set():raise ValueError('Test cancelled')
                trials.append((g,r))
        result=test_summary(trials)
        with connect() as c:c.execute('INSERT INTO antenna_tests(seen,hz,bandwidth,setup,lna,result) VALUES(?,?,?,?,?,?)',(now(),hz,bw,setup,int(lna),json.dumps(result)))
        return result
    finally:
        with LOCK:state.update(mode='idle',message='Receiver ready')

def antenna_test_list():
    return [dict(r,result=json.loads(r['result'])) for r in rows('SELECT * FROM antenna_tests ORDER BY id DESC LIMIT 100')]

def record_radar_test(body):
    setup=str(body.get('setup','')).strip()
    with LOCK:
        if state['mode']!='radar' or not 1<=len(setup)<=100:raise ValueError('Start radar and enter a setup name')
        elapsed=int(time.time()-state['started'])
        if elapsed<60:raise ValueError('Collect at least one minute of reception first')
        d=radar.status();gain=state.get('radar_gain','auto')
        result={'unique':d['unique'],'messages':d['messages'],'range':d['range'],'rate':round(d['messages']/elapsed,2),'reception':d.get('reception')}
    with connect() as c:c.execute('INSERT INTO radar_tests(seen,setup,gain,seconds,result) VALUES(?,?,?,?,?)',(now(),setup,gain,elapsed,json.dumps(result)))
    return result

def health_history():
    return rows('SELECT * FROM system_samples ORDER BY seen DESC LIMIT 288')

def health_worker():
    previous=None
    while True:
        try:
            h=health(); devices=usb_inventory();present=sum(1 for d in devices if d['kind']=='RTL-SDR candidate')
            with connect() as c:
                c.execute('INSERT OR REPLACE INTO system_samples VALUES(?,?,?,?,?,?)',(now(),h['temp'],h['memory'],h['free_gb'],h['load'],present))
                c.execute("DELETE FROM system_samples WHERE seen<?",((datetime.now(timezone.utc)-timedelta(days=7)).isoformat(timespec='seconds'),))
            if previous is not None and previous>present: receiver_event('usb_disconnect_detected')
            previous=present
        except (OSError,sqlite3.Error,ValueError): pass
        time.sleep(300)

def scheduler_start_scan(p):
    start_scan(dict(p,smart=True,duration=0,resume=False,recover=True),scheduled=True)

def scheduler_stop(mode):
    if mode=='scanning': stop_scan()
    elif mode=='radar': radar.request_stop()

scheduler=Scheduler(DATA/'autonomous.json',LOCK,state,operation_pending,scheduler_start_scan,radar.start,scheduler_stop)

def get_status():
    with LOCK: result=dict(state)
    with connect() as c:
        result['total']=c.execute('SELECT count(*) FROM signals').fetchone()[0]
        result['hits']=c.execute('SELECT count(*) FROM observations').fetchone()[0]
        result['session_hits']=c.execute('SELECT count(DISTINCT signal_id) FROM observations WHERE session_id=?',(result['session'],)).fetchone()[0]
    result['analysis_queue']=queue_counts(); result['health']=health(); result['version']='0.7.0'; result['instance']=INSTANCE; return result

def rows(q,args=()):
    with connect() as c: return [dict(x) for x in c.execute(q,args).fetchall()]

def compare_sessions(a,b):
    if a==b: raise ValueError('Choose two different sessions')
    sessions=[]; measurements=[]
    for sid in (a,b):
        r=rows('SELECT * FROM sessions WHERE id=?',(sid,))
        if not r or r[0]['status'] not in ('complete','stopped'): raise ValueError('Choose finished scan sessions')
        sessions.append(r[0]); measurements.append({x['hz']:x for x in rows('SELECT hz,avg(snr) AS snr,count(*) AS hits FROM observations WHERE session_id=? GROUP BY hz',(sid,))})
    pa,pb=(json.loads(s['params']) for s in sessions)
    keys=('start','end','gain','threshold','bin','interval','smart','adaptive','lna')
    mismatches=[k for k in keys if pa.get(k,False if k in ('smart','adaptive','lna') else None)!=pb.get(k,False if k in ('smart','adaptive','lna') else None)]
    aa,bb=measurements; common=sorted(aa.keys() & bb.keys())
    details=[{'hz':hz,'a':round(aa[hz]['snr'],2),'b':round(bb[hz]['snr'],2),'delta':round(bb[hz]['snr']-aa[hz]['snr'],2)} for hz in common]
    return {'sessions':sessions,'mismatches':mismatches,'counts':[len(aa),len(bb)],'common':len(common),'only_a':len(aa.keys()-bb.keys()),'only_b':len(bb.keys()-aa.keys()),'median_delta':round(statistics.median(x['delta'] for x in details),2) if details else None,'details':details[:1000],'band_levels':[{ 'session':sid,'samples':rows('SELECT lo,hi,gain,avg(floor) AS level,count(*) AS samples FROM band_samples WHERE session_id=? GROUP BY lo,hi,gain ORDER BY lo,gain',(sid,))} for sid in (a,b)]}

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0'
    def log_message(self,*args): pass
    def authorized(self):
        expected='Basic '+base64.b64encode((AUTH['username']+':'+AUTH['password']).encode()).decode()
        if hmac.compare_digest(self.headers.get('Authorization',''),expected): return True
        self.send_response(401); self.send_header('WWW-Authenticate','Basic realm="SignalHunter LAN"'); self.send_header('Content-Length','0'); self.end_headers(); return False
    def reply(self,obj,code=200):
        body=json.dumps(obj).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if not self.authorized(): return
        u=urlparse(self.path); p=u.path; q=parse_qs(u.query)
        if p=='/api/update/status': return self.reply(updater.status())
        if p=='/api/update/check':
            try: return self.reply(updater.release('0.7.0'))
            except Exception as e: return self.reply({'error':'GitHub release check failed: '+str(e)},503)
        if p=='/api/marine':return self.reply(marine.status())
        if p=='/api/marine/history':return self.reply(marine.history())
        if p=='/api/aircraft':
            try:return self.reply(aircraft_db.listing(q.get('q',[''])[0],int(q.get('offset',['0'])[0])))
            except ValueError as e:return self.reply({'error':str(e)},400)
        if p=='/api/aircraft/photo':
            name=q.get('name',[''])[0]
            if not re.fullmatch(r'[0-9a-f]{64}\.jpg',name):return self.reply({'error':'Invalid photo'},400)
            path=aircraft_db.photos/name
            try:data=path.read_bytes()
            except FileNotFoundError:return self.reply({'error':'Cached photo unavailable; refresh lookup'},404)
            self.send_response(200);self.send_header('Content-Type','image/jpeg');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','private, max-age=86400');self.end_headers();self.wfile.write(data);return
        if p=='/api/radar': return self.reply(radar.status())
        if p=='/api/power': return self.reply(power_status())
        if p=='/api/antenna-tests': return self.reply(antenna_test_list())
        if p=='/api/radar-tests': return self.reply([dict(r,result=json.loads(r['result'])) for r in rows('SELECT * FROM radar_tests ORDER BY id DESC LIMIT 100')])
        if p=='/api/radar/lookup':
            try: return self.reply(radar.lookup(q.get('hex',[''])[0].lower()))
            except ValueError as e: return self.reply({'error':str(e)},400)
        if p=='/api/radar/history': return self.reply(radar.history())
        if p=='/api/radar/trail':
            try: return self.reply(radar.saved_trail(q.get('hex',[''])[0]))
            except ValueError as e: return self.reply({'error':str(e)},400)
        if p=='/api/radar/daily': return self.reply(radar.daily())
        if p=='/api/mysteries': return self.reply(mystery_list())
        if p=='/api/frequency-reference':
            ref=library()
            ref['ranges']+=[{'start_mhz':a,'end_mhz':b,'service':service,'source':UK_SOURCE} for a,b,service,expected,bw,kind in UK_HINTS]
            ref['calling']+=[{'mhz':hz/1e6,'service':f'CB {name} channel {i+1}','source':UK_SOURCE} for name,channels in (('UK',CB_UK),('CEPT',CB_CEPT)) for i,hz in enumerate(channels)]
            ref['ranges'].sort(key=lambda r:r['start_mhz'])
            ref['calling'].sort(key=lambda r:r['mhz'])
            return self.reply(ref)
        if p=='/api/sweep-patterns': return self.reply([dict(r,result=json.loads(r['result'])) for r in rows('SELECT * FROM sweep_patterns ORDER BY id DESC LIMIT 100')])
        if p=='/api/radar/coverage': return self.reply(radar.coverage())
        if p=='/api/autonomous': return self.reply(scheduler.status())
        if p=='/api/system/history': return self.reply({'samples':health_history(),'devices':usb_inventory(),'uptime':float(Path('/proc/uptime').read_text().split()[0]),'learned':rows('SELECT count(*) AS n FROM learned_bands')[0]['n']})
        if p=='/api/custom-ranges': return self.reply(rows('SELECT * FROM custom_ranges ORDER BY lo,hi,id'))
        if p=='/api/intelligence':
            try: return self.reply(intel_report(int(q.get('hours',['24'])[0])))
            except ValueError as e: return self.reply({'error':str(e)},400)
        if p=='/api/backups': return self.reply(backup_list())
        if p=='/api/backup/download':
            name=q.get('name',[''])[0]
            if not re.fullmatch(r'signals-\d{8}-\d{6}-\d{6}\.db',name): return self.reply({'error':'Invalid backup name'},400)
            try:
                with (DATA/'database-backups'/name).open('rb') as f:
                    self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Disposition','attachment; filename="'+name+'"');self.send_header('Content-Length',str(os.fstat(f.fileno()).st_size));self.send_header('Cache-Control','no-store');self.end_headers();shutil.copyfileobj(f,self.wfile)
            except FileNotFoundError: return self.reply({'error':'Backup not found'},404)
            return
        if p=='/api/status': return self.reply(get_status())
        if p=='/api/spectrum':
            with LOCK: frame=dict(latest)
            frame['peaks']=[dict(p,type=signal_type(recognition_for(p['hz']))) for p in frame.get('peaks',[])]
            return self.reply(frame)
        if p=='/api/catalog':
            try: return self.reply(signal_catalog(q.get('group',['all'])[0],max(0,int(q.get('offset',['0'])[0])),q.get('ignored',['0'])[0]=='1'))
            except ValueError: return self.reply({'error':'Invalid catalogue page'},400)
        if p=='/api/diagnostics': return self.reply(diagnostics())
        if p=='/api/signals':
            result=rows('SELECT signals.*, (SELECT count(*) FROM checks WHERE checks.hz=signals.hz AND detected=1) AS confirmations FROM signals ORDER BY favorite DESC,last_seen DESC LIMIT 1000')
            for item in result:
                item['category']=category(item['hz'],item['bandwidth'])
                item['allocation']=allocation(item['hz'])
                item['recognition']=recognition_for(item['hz'])
                item['type']=signal_type(item['recognition'])
            return self.reply(result)
        if p=='/api/signal/details':
            try:
                hz=int(q.get('hz',['0'])[0])
                if not 24_000_000<=hz<=1_750_000_000: raise ValueError()
            except ValueError: return self.reply({'error':'Invalid frequency'},400)
            return self.reply(signal_details(hz))
        if p=='/api/report':
            try: sid=int(q.get('session',['0'])[0])
            except ValueError: return self.reply({'error':'Invalid session'},400)
            sessions=rows('SELECT * FROM sessions WHERE id=?',(sid,))
            if not sessions: return self.reply({'error':'Session not found'},404)
            report=rows('''SELECT o.hz,count(*) AS hits,max(o.snr) AS snr,max(o.peak) AS peak,max(o.bandwidth) AS bandwidth,min(o.seen) AS first_seen,max(o.seen) AS last_seen, (SELECT count(*) FROM checks k WHERE k.session_id=o.session_id AND k.hz=o.hz AND k.detected=1) AS confirmations FROM observations o WHERE o.session_id=? GROUP BY o.hz ORDER BY snr DESC''',(sid,))
            counts=rows('SELECT count(*) AS checks,coalesce(sum(detected),0) AS positive FROM checks WHERE session_id=?',(sid,))[0]
            return self.reply({'session':sessions[0],'signals':report,**counts})
        if p=='/api/compare':
            try: return self.reply(compare_sessions(int(q.get('a',['0'])[0]),int(q.get('b',['0'])[0])))
            except (ValueError,KeyError,TypeError) as e: return self.reply({'error':str(e)},400)
        if p=='/api/history': return self.reply(rows('SELECT s.*, (SELECT count(DISTINCT signal_id) FROM observations WHERE session_id=s.id) AS discoveries FROM sessions s ORDER BY id DESC LIMIT 100'))
        if p=='/api/observations':
            try: sid=int(q.get('session',['0'])[0]); return self.reply(rows('SELECT hz,seen,peak,snr,bandwidth FROM observations WHERE session_id=? ORDER BY seen DESC LIMIT 2000',(sid,)))
            except ValueError: return self.reply({'error':'Invalid session'},400)
        if p=='/api/live':
            try: return self.reply(live.poll(q.get('token',[''])[0],int(q.get('after',['0'])[0]),int(q.get('visual',['0'])[0])))
            except ValueError as e: return self.reply({'error':str(e)},400)
        if p=='/api/audio': return self.audio(q)
        if p in ('/leaflet.js','/leaflet.css','/images/layers.png','/images/layers-2x.png','/images/marker-icon.png','/images/marker-icon-2x.png','/images/marker-shadow.png'):
            path=Path('/usr/share/javascript/leaflet')/p.lstrip('/')
            if not path.is_file(): return self.reply({'error':'Map library missing'},404)
            data=path.read_bytes(); self.send_response(200); self.send_header('Content-Type', 'image/png' if p.endswith('.png') else 'text/css' if p.endswith('.css') else 'application/javascript'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data); return
        if p in ('/radar.js','/marine.js','/aircraft.js'):
            data=(ROOT/'web'/p.lstrip('/')).read_bytes(); self.send_response(200); self.send_header('Content-Type','application/javascript'); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-cache'); self.end_headers(); self.wfile.write(data); return
        if p in ('/','/app.js','/style.css'):
            name={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}[p]; data=(ROOT/'web'/name).read_bytes()
            self.send_response(200); self.send_header('Content-Type',{'/':'text/html; charset=utf-8','/app.js':'application/javascript','/style.css':'text/css'}[p]); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-cache'); self.end_headers(); self.wfile.write(data); return
        self.reply({'error':'Not found'},404)
    def do_POST(self):
        if not self.authorized(): return
        # Only same-origin UI posts, no cross-site control through simple forms.
        if self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.reply({'error':'JSON required'},415)
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<=length<=8192: raise ValueError('Invalid request length')
            body=json.loads(self.rfile.read(length) or b'{}'); p=urlparse(self.path).path
            if p=='/api/update/install':
                with LOCK:
                    if operation_pending():raise ValueError('System action or update already running')
                    if scheduler.enabled: raise ValueError('Disable autonomous operation before updating')
                    if state['mode']!='idle': raise ValueError('Stop scanning, listening or radar first')
                    if not Path('/etc/systemd/system/signalhunter-update.path').is_file(): raise ValueError('Update service is not installed; run setup-updater.sh')
                    updater.queue(str(body['version']),'0.7.0')
                return self.reply({'ok':True},202)
            if p=='/api/power/action':
                if self.headers.get('Sec-Fetch-Site')=='cross-site':return self.reply({'error':'Cross-site request refused'},403)
                return self.reply(request_power(body),202)
            if operation_pending(): return self.reply({'error':'System action or software update in progress'},409)
            if p=='/api/receiver/stop':
                with LOCK:
                    if scheduler.enabled:scheduler.disable()
                    clear_recovery()
                    if state['mode']=='scanning':stop_scan()
                    else:stop_current()
                return self.reply({'ok':True})
            if p=='/api/usb-recovery':return self.reply(recovery_config(body.get('enabled') is True))
            if p=='/api/antenna-test':
                try:return self.reply(run_antenna_test(body))
                except (OSError,RuntimeError,subprocess.TimeoutExpired) as e:return self.reply({'error':str(e)},503)
            if p=='/api/antenna-test/stop':
                with LOCK:
                    if state['mode']=='analysing' and state['message'].startswith('Antenna'):STOP.set();safe_stop(proc)
                return self.reply({'ok':True})
            if p=='/api/radar-test':return self.reply(record_radar_test(body))
            if p=='/api/autonomous/config': return self.reply(scheduler.configure(body))
            if p=='/api/autonomous/stop': return self.reply(scheduler.disable())
            if p in ('/api/scan/stop','/api/radar/stop','/api/marine/stop') and scheduler.enabled: scheduler.disable()
            if p in ('/api/marine/start','/api/radar/start','/api/scan/start','/api/live/start','/api/signal/analyse','/api/signal/rds','/api/signal/probe') and scheduler.enabled: raise ValueError('Disable autonomous operation first')
            if p=='/api/scan/resume': resume_last_scan();return self.reply({'ok':True})
            if p=='/api/notebook': save_notebook(body);return self.reply({'ok':True})
            if p=='/api/receiver/profile':
                with LOCK:
                    if state['mode']!='idle':raise ValueError('Stop receiver before changing profile')
                    save_authorised_profile(body)
                return self.reply({'ok':True})
            if p=='/api/receiver/profile/delete':
                with LOCK:
                    if state['mode']!='idle':raise ValueError('Stop receiver before changing profile')
                    with connect() as c:c.execute('DELETE FROM authorised_profiles WHERE hz=?',(int(body['hz']),))
                return self.reply({'ok':True})
            if p=='/api/mystery/investigate':
                try:return self.reply({'result':manual_mystery(int(body['hz']),int(body.get('bandwidth',25000)),float(body['gain']),int(body['seconds']))})
                except (OSError,RuntimeError,subprocess.TimeoutExpired) as e:return self.reply({'error':str(e)},503)
            if p=='/api/mystery/stop':
                with LOCK:
                    if state['mode']=='analysing' and state['message']=='Investigating coarse RF energy':STOP.set();safe_stop(proc)
                return self.reply({'ok':True})
            if p=='/api/custom-ranges/import': return self.reply({'imported':import_ranges(body['ranges'])})
            if p=='/api/custom-ranges/delete':
                with connect() as c: c.execute('DELETE FROM custom_ranges WHERE id=?',(int(body['id']),))
                return self.reply({'ok':True})
            if p=='/api/signal/probe':
                try: return self.reply(offset_probe(int(body['hz']),int(body.get('bandwidth',25000)),float(body['gain'])))
                except (OSError,RuntimeError,subprocess.TimeoutExpired) as e: return self.reply({'error':str(e)},503)
            if p=='/api/aircraft/refresh':
                aircraft_db.refresh(str(body['hex']).lower());return self.reply({'ok':True},202)
            if p=='/api/marine/start':
                with LOCK:
                    if scheduler.enabled or operation_pending():raise ValueError('Disable autonomous operation or finish system action first')
                    clear_recovery();marine.start(body)
                return self.reply({'ok':True})
            if p=='/api/marine/stop':
                with LOCK:clear_recovery();marine.request_stop()
                return self.reply({'ok':True})
            if p=='/api/radar/start':
                with LOCK:
                    if scheduler.enabled or operation_pending(): raise ValueError('Disable autonomous operation or finish update first')
                    clear_recovery();radar.start(body)
            elif p=='/api/radar/stop':
                with LOCK:clear_recovery();radar.request_stop()
            elif p=='/api/radar/location': radar.save_location(body)
            elif p=='/api/radar/postcode': return self.reply({'location':radar.lookup_postcode(body)})
            elif p=='/api/scan/start': start_scan(body)
            elif p=='/api/scan/stop': stop_scan()
            elif p=='/api/audio/stop':
                with LOCK:
                    if state['mode']=='listening': audio_stop.set(); safe_stop(audio_proc)
            elif p=='/api/live/start':
                hz=int(body['hz']); gain=float(body.get('gain',29.7))
                if not 24_000_000<=hz<=1_750_000_000 or not 0<=gain<=49.6: raise ValueError('Invalid live settings')
                with LOCK:
                    if scheduler.enabled or operation_pending(): raise ValueError('Disable autonomous operation or finish update first')
                    return self.reply({'token':live.start(hz,gain)})
            elif p=='/api/live/audio':
                with LOCK:
                    token=str(body['token']); live.check(token); mode=str(body.get('mode',''))
                    if mode and (mode not in audio_modes(live.hz) or (not (mode=='wbfm' and 88e6<=live.hz<=108e6) and body.get('permitted') is not True)): raise ValueError('Audio unavailable or permission not confirmed')
                    return self.reply({'seq':live.set_mode(token,mode,body.get('bandwidth'))})
            elif p=='/api/live/squelch':
                live.set_squelch(str(body['token']),float(body['threshold']))
            elif p=='/api/maintenance': return self.reply(maintain())
            elif p=='/api/backup/create':
                try: return self.reply({'name':create_backup()})
                except (OSError,sqlite3.Error,RuntimeError) as e: return self.reply({'error':str(e)},503)
            elif p=='/api/signal/rds':
                try: return self.reply({'rds':manual_rds(int(body['hz']),float(body['gain']))})
                except (OSError,RuntimeError,subprocess.TimeoutExpired) as e: return self.reply({'error':str(e)},503)
            elif p=='/api/live/stop': live.request_stop(str(body['token']))
            elif p=='/api/signal/analyse':
                hz=int(body['hz']); bw=int(body.get('bandwidth',25000)); gain=float(body.get('gain',29.7))
                if not 24_000_000<=hz<=1_750_000_000 or not 0<=gain<=49.6 or not 0<=bw<=2_000_000: raise ValueError('Invalid analysis settings')
                try: return self.reply({'recognition':manual_recognition(hz,bw,gain,body.get('lna') is True,body.get('deep') is True)})
                except (RuntimeError,OSError,subprocess.TimeoutExpired) as e: return self.reply({'error':str(e)},503)
            elif p=='/api/signal/retry':
                retry_analysis(int(body['hz']))
            elif p=='/api/signal/preferences':
                save_preferences(int(body['hz']),float(body['gain']),str(body.get('mode','')))
            elif p=='/api/signal/ignore':
                with connect() as c: c.execute('UPDATE signals SET ignored=? WHERE id=?',(int(bool(body['ignored'])),int(body['id'])))
            elif p=='/api/signal/update':
                ident=int(body['id']); label=str(body.get('label',''))[:100]; favorite=int(bool(body.get('favorite')))
                with connect() as c: c.execute('UPDATE signals SET label=?,favorite=? WHERE id=?',(label,favorite,ident))
            else: return self.reply({'error':'Not found'},404)
            return self.reply({'ok':True})
        except (ValueError,KeyError,TypeError) as e: return self.reply({'error':str(e)},400)
    def audio(self,q):
        global audio_proc
        try: f=float(q.get('f',['0'])[0]); gain=float(q.get('gain',['29.7'])[0])
        except ValueError: return self.reply({'error':'Invalid frequency'},400)
        mode=q.get('mode',['wbfm'])[0]
        if not math.isfinite(f) or not 0<=gain<=49.6 or mode not in audio_modes(f*1e6): return self.reply({'error':'Audio mode unavailable for this frequency'},400)
        if not (mode=='wbfm' and 88<=f<=108) and q.get('permitted',['0'])[0]!='1': return self.reply({'error':'Confirm permitted reception first'},400)
        sample_rate={'wbfm':'200k','fm':'24k','am':'24k','usb':'12k','lsb':'12k'}[mode]
        out_rate={'wbfm':'48k','fm':'24k','am':'24k','usb':'12k','lsb':'12k'}[mode]
        with LOCK:
            if scheduler.enabled or operation_pending() or state['mode']!='idle': return self.reply({'error':'Receiver busy, autonomous operation enabled, or update in progress'},409)
            audio_stop.clear(); state.update(mode='listening',message=f'Listening to {f:.3f} MHz',error=None)
        a=b=None
        try:
            a=launch(['rtl_fm','-f',str(round(f*1e6)),'-M',mode,'-g',str(gain),'-s',sample_rate,'-r',out_rate,'-'],DATA,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            with LOCK:
                audio_proc=a
                if audio_stop.is_set(): safe_stop(a)
            b=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-f','s16le','-ar',str(int(float(out_rate[:-1])*1000)),'-ac','1','-i','pipe:0','-ar','48000','-f','mp3','-b:a','96k','pipe:1'],stdin=a.stdout,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL); a.stdout.close()
            self.send_response(200); self.send_header('Content-Type','audio/mpeg'); self.send_header('Cache-Control','no-store'); self.end_headers()
            while not audio_stop.is_set():
                chunk=b.stdout.read(4096)
                if not chunk: break
                self.wfile.write(chunk); self.wfile.flush()
        except (BrokenPipeError,ConnectionResetError): pass
        except Exception as e:
            with LOCK: state['error']=str(e)
        finally:
            for p in (b,a):
                if p:
                    p.terminate() if p.poll() is None else None
                    try:p.wait(timeout=2)
                    except subprocess.TimeoutExpired:p.kill();p.wait()
            with LOCK: audio_proc=None; state.update(mode='idle',message='Receiver ready')

if __name__=='__main__':
    with connect() as c:
        previous=c.execute("SELECT params FROM sessions WHERE status='running' ORDER BY id DESC LIMIT 1").fetchone()
        c.execute("UPDATE sessions SET status='interrupted',ended=? WHERE status='running'",(now(),))
    try:
        RECOVERY['enabled']=updater.read(DATA/'usb-recovery.json',{}).get('enabled') is True;clear_recovery()
        resume=updater.read(DATA/'power-resume.json');(DATA/'power-resume.json').unlink(missing_ok=True)
        if resume and not scheduler.enabled and not operation_pending():start_scan(resume);previous=None
    except (OSError,ValueError,TypeError):pass
    if previous:
        try:
            p=json.loads(previous['params'])
            if not scheduler.enabled and p.get('resume') and p.get('smart') and p.get('duration')==0 and not operation_pending(): start_scan(p)
        except (ValueError,OSError,TypeError): pass
    threading.Thread(target=aircraft_db.run,daemon=True).start()
    threading.Thread(target=daily_backup_worker,daemon=True).start()
    threading.Thread(target=scheduler.run,daemon=True).start()
    threading.Thread(target=health_worker,daemon=True).start()
    threading.Thread(target=usb_recovery_worker,daemon=True).start()
    ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8080'))),Handler).serve_forever()
