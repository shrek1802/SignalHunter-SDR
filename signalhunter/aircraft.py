"""Persistent aircraft enrichment, credited photos and bounded retry worker."""
import hashlib, html, json, re, sqlite3, threading, time
from pathlib import Path
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from radar import aircraft_metadata, external_json, obj, safe_https, short, stamp


def plain(value):return html.unescape(re.sub('<[^>]*>','',str(value)))[:1000].strip()

def commons_photo(registration, aircraft_type, fetch=external_json):
    # Only call an airframe exact when its registration appears as a whole
    # token in the file title. General search relevance is not identity proof.
    for term,match in [(registration,'exact'),(aircraft_type,'type')]:
        if not term or len(term)<3:continue
        params={'action':'query','format':'json','generator':'search','gsrsearch':'"'+term+'" aircraft filetype:bitmap','gsrnamespace':6,'gsrlimit':5,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':640}
        pages=obj(obj(fetch('https://commons.wikimedia.org/w/api.php?'+urlencode(params))).get('query')).get('pages',{})
        for page in obj(pages).values():
            page=obj(page);title=page.get('title','')
            if not isinstance(title,str) or not re.search(r'(?<![A-Z0-9])'+re.escape(term)+r'(?![A-Z0-9])',title,re.I):continue
            info=page.get('imageinfo')
            if not isinstance(info,list) or not info:continue
            info=obj(info[0]);meta=obj(info.get('extmetadata'))
            def m(k):return plain(obj(meta.get(k)).get('value',''))
            license=m('LicenseShortName');license_url=m('LicenseUrl')
            if license_url.startswith('//'):license_url='https:'+license_url
            # Cache only explicit standard free licences; retain attribution and
            # source with the unmodified downloaded thumbnail.
            free=bool(re.fullmatch(r'https://creativecommons.org/(?:licenses/by(?:-sa)?/[1-4]\.0|publicdomain/(?:zero/1\.0|mark/1\.0))/?',license_url))
            url=safe_https(info.get('thumburl'),('upload.wikimedia.org','thumb.wikimedia.org'));link=safe_https(info.get('descriptionurl'),('commons.wikimedia.org',));credit=m('Artist')
            if url and link and credit and license:
                return {'url':url,'link':link,'credit':credit,'license':license,'license_url':safe_https(license_url,('creativecommons.org',)),'provider':'Wikimedia Commons','match':match,'cache_allowed':free,'attribution':m('Attribution'),'description':m('ImageDescription')}
    return None

class AircraftDatabase:
    def __init__(self,data,db,fetch=None):
        self.data=Path(data);self.db=db;self.fetch=fetch;self.wake=threading.Event();self.stop=threading.Event();self.lookup_lock=threading.Lock()
        self.photos=self.data/'aircraft-photos';self.photos.mkdir(mode=0o700,exist_ok=True)
        with self.connect() as c:
            c.execute('''CREATE TABLE IF NOT EXISTS aircraft_database(hex TEXT PRIMARY KEY,flight TEXT NOT NULL DEFAULT '',first_seen TEXT NOT NULL,last_seen TEXT NOT NULL,metadata TEXT NOT NULL DEFAULT '{}',attempts INTEGER NOT NULL DEFAULT 0,next_try REAL NOT NULL DEFAULT 0,status TEXT NOT NULL DEFAULT 'pending',error TEXT NOT NULL DEFAULT '',updated TEXT)''')
            c.execute('CREATE INDEX IF NOT EXISTS aircraft_lookup_due ON aircraft_database(next_try)')
            # Existing summaries remain usable immediately after upgrade.
            c.execute("INSERT OR IGNORE INTO aircraft_database(hex,flight,first_seen,last_seen) SELECT hex,coalesce(flight,''),first_seen,last_seen FROM aircraft_history WHERE hex NOT LIKE '~%'")
            c.commit()
    def connect(self):
        # Explicitly close connections on every operation.
        from contextlib import closing
        return closing(sqlite3.connect(self.db,timeout=10))
    def observe(self,items):
        with self.connect() as c:
            for a in items:
                ident=a['hex']
                if not re.fullmatch('[0-9a-f]{6}',ident):continue
                c.execute('''INSERT INTO aircraft_database(hex,flight,first_seen,last_seen) VALUES(?,?,?,?) ON CONFLICT(hex) DO UPDATE SET flight=CASE WHEN excluded.flight='' THEN flight ELSE excluded.flight END,last_seen=excluded.last_seen,next_try=CASE WHEN excluded.flight!='' AND flight!=excluded.flight THEN min(next_try,?) ELSE next_try END''',(ident,a.get('flight',''),stamp(),stamp(),time.time()+60))
            c.commit()
        self.wake.set()
    def entry(self,ident):
        if not re.fullmatch('[0-9a-f]{6}',ident):raise ValueError('Invalid aircraft address')
        with self.connect() as c:
            c.row_factory=sqlite3.Row;r=c.execute('SELECT * FROM aircraft_database WHERE hex=?',(ident,)).fetchone()
        if not r:raise ValueError('Aircraft is not in the local database')
        r=dict(r);r['metadata']=json.loads(r['metadata']);return r
    def listing(self,query='',offset=0):
        query=str(query)[:100];offset=max(0,int(offset))
        with self.connect() as c:
            c.row_factory=sqlite3.Row
            where=" WHERE hex LIKE ? OR flight LIKE ? OR metadata LIKE ?";args=('%'+query+'%',)*3
            total=c.execute('SELECT count(*) FROM aircraft_database'+where,args).fetchone()[0]
            records=[dict(r) for r in c.execute('SELECT * FROM aircraft_database'+where+' ORDER BY last_seen DESC,hex LIMIT 100 OFFSET ?',args+(offset,))]
        for r in records:r['metadata']=json.loads(r['metadata'])
        return {'items':records,'total':total,'offset':offset}
    def refresh(self,ident):
        self.entry(ident)
        with self.connect() as c:
            r=c.execute('SELECT next_try,status FROM aircraft_database WHERE hex=?',(ident,)).fetchone()
            # Manual refresh has a small per-aircraft cooldown too.
            if r[1]=='pending' or (r[1]=='refresh' and r[0]>time.time()):return
            c.execute("UPDATE aircraft_database SET next_try=?,status='refresh',error='' WHERE hex=?",(time.time()+2,ident));c.commit()
        self.wake.set()
    def cache_photo(self,photo):
        if not photo or not photo.get('cache_allowed'):return photo
        url=safe_https(photo.get('url'),('upload.wikimedia.org','thumb.wikimedia.org'))
        if not url:return photo
        name=hashlib.sha256(url.encode()).hexdigest()+'.jpg';target=self.photos/name
        if not target.exists():
            # Keep the local cache bounded. Never remove unrelated runtime data.
            files=sorted(self.photos.glob('*.jpg'),key=lambda p:p.stat().st_mtime)
            while len(files)>=500:
                oldest=files.pop(0);oldest.unlink(missing_ok=True);oldest.with_suffix('.json').unlink(missing_ok=True)
            req=Request(url,headers={'User-Agent':'SignalHunter-SDR/0.7.0 (https://github.com/shrek1802/SignalHunter-SDR)'})
            with urlopen(req,timeout=8) as r:
                if not safe_https(r.geturl(),('upload.wikimedia.org','thumb.wikimedia.org')):raise ValueError('Unexpected photo redirect')
                content=r.read(3*1024*1024+1)
            if len(content)>3*1024*1024 or not content.startswith(b'\xff\xd8\xff'):return photo
            tmp=target.with_suffix('.tmp');tmp.write_bytes(content);tmp.chmod(0o600);tmp.replace(target)
            # Sidecar keeps attribution/licence beside the cached image.
            target.with_suffix('.json').write_text(json.dumps(photo))
        return dict(photo,url='/api/aircraft/photo?name='+name,remote_url=url,cached=True)
    def tick(self):
        if not self.lookup_lock.acquire(False):return False
        try:
            with self.connect() as c:
                c.row_factory=sqlite3.Row
                row=c.execute('SELECT * FROM aircraft_database WHERE next_try<=? ORDER BY next_try,last_seen DESC LIMIT 1',(time.time(),)).fetchone()
            if not row:return False
            row=dict(row);old=json.loads(row['metadata']);attempts=row['attempts']+1;error=''
            try:
                result=aircraft_metadata(row['hex'],row['flight'].upper(),self.fetch)
                info=result.get('aircraft') or old.get('aircraft') or {}
                if not result.get('photo'):result['photo']=commons_photo(info.get('registration',''),info.get('type',''),self.fetch or external_json)
                if result.get('photo'):
                    try:result['photo']=self.cache_photo(result['photo'])
                    except (OSError,ValueError) as e:error='Photo cache: '+str(e)
                fresh_complete=bool(result.get('aircraft') and result.get('photo') and result['photo'].get('match')=='exact')
                # Preserve known identity and photographs when a provider fails.
                for key in ('aircraft','photo'):
                    if not result.get(key) and old.get(key):result[key]=old[key]
                result['route_callsign']=row['flight'].upper()
                complete=fresh_complete and not error
                if not complete and not error:error='Identity or photo unavailable; automatic retry scheduled'
            except Exception as e:result=old;complete=False;error=str(e)[:300]
            delay=7*86400 if complete else min(86400,60*2**min(attempts-1,10))
            with self.connect() as c:
                c.execute('UPDATE aircraft_database SET metadata=?,attempts=?,next_try=?,status=?,error=?,updated=? WHERE hex=?',(json.dumps(result),attempts,time.time()+delay,'ready' if complete else 'retry',error,stamp(),row['hex']));c.commit()
            return True
        finally:self.lookup_lock.release()
    def run(self):
        while not self.stop.is_set():
            try:worked=self.tick()
            except (OSError,sqlite3.Error,ValueError):worked=False
            # Serial requests, at most one aircraft every five seconds.
            self.stop.wait(5 if worked else 15)
    def lookup(self,ident,callsign=''):
        row=self.entry(ident);result=dict(row['metadata'])
        if result.get('route_callsign')!=callsign.upper():result['route']=None
        result.update(lookup_status=row['status'],lookup_error=row['error'],updated=row['updated'])
        return result
