"""Release-only updater. Runs as the SignalHunter user, never as root."""
import urllib.error
import base64, hashlib, io, json, os, re, shutil, sqlite3, stat, sys, time, urllib.request, zipfile
from pathlib import Path
REPO='shrek1802/SignalHunter-SDR'
API='https://api.github.com/repos/'+REPO+'/releases/latest'
VERSION='0.7.0'
BASE=Path.home()/'signalhunter'
DATA=Path(os.environ.get('SIGNALHUNTER_DATA',str(BASE/'data')))
BASE=DATA.parent
APP=BASE/'app'; WORK=BASE/'updater-work'; REQUEST=DATA/'update-request.json'; STATUS=DATA/'update-status.json'
MAX=25*1024*1024

def write(path,obj):
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(obj)); tmp.chmod(0o600); tmp.replace(path)
def read(path,default=None):
    try: return json.loads(path.read_text())
    except FileNotFoundError: return default

def version(v):
    if not re.fullmatch(r'v?\d+\.\d+\.\d+',v): raise ValueError('Unsupported release version')
    return tuple(map(int,v.lstrip('v').split('.')))
def installed():
    m=re.search(r"result\['version'\]='(\d+\.\d+\.\d+)'",(APP/'server.py').read_text())
    if not m: raise ValueError('Cannot identify installed version')
    return m.group(1)
def request_url(url,limit=MAX):
    req=urllib.request.Request(url,headers={'User-Agent':'SignalHunter-SDR-updater','Accept':'application/vnd.github+json' if url==API else '*/*'})
    with urllib.request.urlopen(req,timeout=30) as r:
        data=r.read(limit+1)
    if len(data)>limit: raise ValueError('Release download exceeds size limit')
    return data

def release(current=VERSION):
    try: j=json.loads(request_url(API,1024*1024))
    except urllib.error.HTTPError as e:
        if e.code==404: return {'version':current,'available':False,'notes':'','message':'No public stable release published yet'}
        raise
    tag=j['tag_name']; v=tag.lstrip('v'); newer=version(v)>version(current)
    if j.get('draft') or j.get('prerelease'): raise ValueError('No stable release available')
    name='SignalHunter-SDR-v'+v+'.zip'; prefix='https://github.com/'+REPO+'/releases/download/'+tag+'/'
    assets={a['name']:a for a in j.get('assets',[])}
    package=assets.get(name,{}); checksum=assets.get(name+'.sha256',{})
    ready=package.get('browser_download_url')==prefix+name and checksum.get('browser_download_url')==prefix+name+'.sha256'
    return {'version':v,'available':newer and ready,'notes':str(j.get('body') or '')[:8000],'package':prefix+name,'checksum':prefix+name+'.sha256','published':j.get('published_at'),'message':'Release ready' if ready else 'Release is missing its verified package'}

def status(): return read(STATUS,{'phase':'idle','message':'Ready to check for updates'})
def pending(): return REQUEST.exists() or status().get('phase') in ('queued','downloading','applying','verifying')
def set_status(phase,message,**kw): write(STATUS,{'phase':phase,'message':message,**kw})
def queue(target,current):
    if pending(): raise ValueError('An update is already running')
    if version(target)<=version(current): raise ValueError('Select a newer version')
    # No URL, command, or path is accepted from the browser.
    set_status('queued','Update queued',version=target); write(REQUEST,{'version':target})

def unpack(data,target,folder):
    required={'server.py','radar.py','recognition.py','updater.py','web/index.html','web/app.js','web/radar.js','web/style.css'}; seen=set(); total=0
    if version(target)>=version('0.7.0'):required.update({'receiver.py','marine.py','aircraft.py','web/marine.js','web/aircraft.js'})
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for i in z.infolist():
            if i.is_dir(): continue
            name=i.filename
            if not name.startswith('signalhunter/'): raise ValueError('Unexpected package root')
            rel=name[len('signalhunter/'):]; p=Path(rel)
            if p.is_absolute() or '..' in p.parts or '\\' in rel or stat.S_ISLNK(i.external_attr>>16): raise ValueError('Unsafe archive member')
            if not (rel in required or (len(p.parts)==1 and p.suffix=='.py') or (len(p.parts)>1 and p.parts[0]=='web' and p.suffix in ('.js','.css','.html','.json','.svg','.png','.woff2','.ico','.webp'))): continue
            if rel in seen: raise ValueError('Duplicate archive member')
            seen.add(rel); total+=i.file_size
            if total>MAX: raise ValueError('Expanded package too large')
            dest=folder/rel; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(z.read(i))
    if not required.issubset(seen): raise ValueError('Missing application files')
    if f"result['version']='{target}'" not in (folder/'server.py').read_text(): raise ValueError('Package version mismatch')
    for p in folder.glob('*.py'): compile(p.read_text(),str(p),'exec')

def prepare():
    target=read(REQUEST)['version']; set_status('downloading','Downloading and verifying release',version=target)
    if WORK.exists():
        if (WORK/'backup.json').exists(): raise ValueError('Previous transaction needs recovery')
        shutil.rmtree(WORK)
    WORK.mkdir(mode=0o700)
    r=release(installed())
    if not r['available'] or r['version']!=target: raise ValueError('Requested release is no longer available')
    expected=request_url(r['checksum'],4096).decode().split()[0].lower()
    if not re.fullmatch('[0-9a-f]{64}',expected): raise ValueError('Invalid checksum file')
    data=request_url(r['package']);
    if hashlib.sha256(data).hexdigest()!=expected: raise ValueError('Release checksum mismatch')
    unpack(data,target,WORK/'new')

def apply():
    target=read(REQUEST)['version']; set_status('applying','Backing up and installing',version=target)
    backup=BASE/'backups'/('pre-github-'+time.strftime('%Y%m%d-%H%M%S')+'-'+str(os.getpid())); backup.mkdir(parents=True,mode=0o700)
    shutil.copytree(APP,backup/'app');
    for name in ('config.json','radar-location.json'):
        if (DATA/name).exists(): shutil.copy2(DATA/name,backup/name)
    with sqlite3.connect(DATA/'signals.db') as src, sqlite3.connect(backup/'signals.db') as dst: src.backup(dst)
    write(WORK/'backup.json',{'path':str(backup)})
    for f in (WORK/'new').rglob('*'):
        if f.is_file():
            dest=APP/f.relative_to(WORK/'new'); dest.parent.mkdir(parents=True,exist_ok=True); tmp=dest.with_suffix(dest.suffix+'.update'); shutil.copy2(f,tmp); tmp.replace(dest)
    shutil.rmtree(APP/'__pycache__',ignore_errors=True)
    set_status('verifying','Restarting and checking application',version=target,backup=str(backup))

def verify():
    target=read(REQUEST)['version']; config=read(DATA/'config.json'); auth=base64.b64encode((config['username']+':'+config['password']).encode()).decode()
    for _ in range(20):
        try:
            req=urllib.request.Request('http://127.0.0.1:8080/api/status',headers={'Authorization':'Basic '+auth})
            with urllib.request.urlopen(req,timeout=2) as r: actual=json.load(r)['version']
            if actual==target: break
        except Exception: pass
        time.sleep(1)
    else: raise RuntimeError('Updated application did not pass health check')
    set_status('complete','Update installed. Refresh your browser.',version=target,backup=read(WORK/'backup.json')['path'])
    (WORK/'backup.json').unlink(); REQUEST.unlink(missing_ok=True); shutil.rmtree(WORK,ignore_errors=True)

def cleanup():
    if os.environ.get('SERVICE_RESULT')=='success': return
    prior=status(); record=read(WORK/'backup.json'); msg=prior.get('message','Update failed')
    if record:
        backup=Path(record['path']); shutil.rmtree(APP); shutil.copytree(backup/'app',APP); shutil.rmtree(APP/'__pycache__',ignore_errors=True)
        for name in ('signals.db-wal','signals.db-shm'): (DATA/name).unlink(missing_ok=True)
        for name in ('signals.db','config.json','radar-location.json'):
            if (backup/name).exists(): shutil.copy2(backup/name,DATA/name)
        msg+='; previous application and database restored'
    REQUEST.unlink(missing_ok=True); shutil.rmtree(WORK,ignore_errors=True); set_status('failed',msg)

if __name__=='__main__':
    try: {'prepare':prepare,'apply':apply,'verify':verify,'cleanup':cleanup}[sys.argv[1]]()
    except Exception as e:
        if sys.argv[1]!='cleanup': set_status('failed',str(e))
        print(str(e),file=sys.stderr); sys.exit(1)
