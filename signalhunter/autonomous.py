"""Local single-receiver scheduling and bounded adaptive discovery settings."""
import json, math, os, statistics, time
from pathlib import Path

def usb_inventory(root=Path('/sys/bus/usb/devices')):
    devices=[]
    for p in root.glob('*'):
        try: vendor=(p/'idVendor').read_text().strip().lower(); product=(p/'idProduct').read_text().strip().lower()
        except OSError: continue
        kind='RTL-SDR candidate' if vendor=='0bda' and product in ('2832','2838') else 'HackRF candidate' if vendor=='1d50' and product in ('6089','cc15') else None
        if kind: devices.append({'id':vendor+':'+product,'kind':kind})
    return devices

def adaptive_threshold(sweep,base):
    # Robust estimate of adjacent-bin variation; never lower the user's minimum.
    diff=[]
    for _,_,_,_,vals in sweep:
        stride=max(1,len(vals)//256)
        diff.extend(abs(vals[i]-vals[i-1]) for i in range(1,len(vals),stride))
    if not diff:return base
    noise=statistics.median(diff)
    return round(min(30,base+min(4,max(0,noise-1))),1)

def validate_config(body):
    scan=int(body.get('scan_minutes',300));radar=int(body.get('radar_minutes',60))
    if not 5<=scan<=1440 or not 0<=radar<=720:raise ValueError('Scan 5–1440 minutes; radar 0–720 minutes')
    p=body.get('scan',{})
    if not isinstance(p,dict):raise ValueError('Invalid scan profile')
    out={k:float(p.get(k,d)) for k,d in [('start',24),('end',1750),('gain',7.7),('threshold',6),('interval',5),('bin',25)]}
    if not all(math.isfinite(v) for v in out.values()) or not (24<=out['start']<out['end']<=1750 and out['end']-out['start']>=.1 and 0<=out['gain']<=49.6 and 3<=out['threshold']<=30 and 2<=out['interval']<=60 and 1<=out['bin']<=100):raise ValueError('Invalid scan profile')
    for k in ('lna','adaptive','auto_analyse','priorities','learn','auto_threshold','rds','deep_analysis','mystery_hunt'):
        out[k]=str(p.get(k,'false')).lower() in ('true','1','on')
    out['antenna']=str(p.get('antenna',''))[:80]
    gain=str(body.get('radar_gain','auto'))
    if gain!='auto' and not 0<=float(gain)<=49.6:raise ValueError('Invalid radar gain')
    return {'scan_minutes':scan,'radar_minutes':radar,'scan':out,'radar_gain':gain}

def desired_phase(config,at):
    scan=config['scan_minutes']*60;radar=config['radar_minutes']*60
    pos=max(0,at-config['anchor'])%(scan+radar)
    return ('scanning',scan-pos) if pos<scan else ('radar',scan+radar-pos)

class Scheduler:
    def __init__(self,path,lock,state,pending,start_scan,start_radar,stop):
        self.path=path;self.lock=lock;self.state=state;self.pending=pending;self.start_scan=start_scan;self.start_radar=start_radar;self.stop=stop
        self.config=None;self.enabled=False;self.owner=None;self.error=None;self.retry_at=0
        try:
            raw=json.loads(path.read_text());c=validate_config(raw);c['anchor']=float(raw['anchor'])
            if math.isfinite(c['anchor']):self.config=c;self.enabled=raw.get('enabled') is True
        except (OSError,ValueError,KeyError,TypeError):pass
    def _save(self,config,enabled):
        tmp=self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(config,enabled=enabled)));tmp.chmod(0o600);tmp.replace(self.path)
    def configure(self,body):
        c=validate_config(body);c['anchor']=time.time()
        with self.lock:
            if self.pending() or self.state['mode']!='idle' or self.enabled:raise ValueError('Stop receiver and disable existing schedule before enabling')
            self._save(c,True);self.config=c;self.enabled=True;self.error=None;self.retry_at=0
            return self.status()
    def disable(self):
        with self.lock:
            if self.config:self._save(self.config,False)
            self.enabled=False
            if self.owner and self.state['mode']==self.owner:self.stop(self.owner)
            self.owner=None;return self.status()
    def status(self):
        with self.lock:
            phase,remaining=desired_phase(self.config,time.time()) if self.enabled and self.config else (None,0)
            return {'enabled':self.enabled,'config':self.config,'phase':phase,'remaining':round(remaining),'owner':self.owner,'error':self.error}
    def tick(self,at=None):
        at=time.time() if at is None else at
        with self.lock:
            if not self.enabled or not self.config or self.pending():return
            desired,remaining=desired_phase(self.config,at)
            mode=self.state['mode']
            if self.owner and mode==self.owner and desired!=mode:
                self.stop(mode);return
            if mode!='idle':return
            if self.owner:
                self.owner=None
                if self.state.get('error'):self.error=self.state['error'];self.retry_at=at+60
            if at<self.retry_at or remaining<5:return
            try:
                if desired=='scanning':self.start_scan(self.config['scan'])
                else:self.start_radar({'gain':self.config['radar_gain']})
                self.owner=desired;self.error=None
            except (ValueError,OSError,RuntimeError) as e:
                self.error=str(e);self.retry_at=at+60
    def run(self):
        while True:
            try:self.tick()
            except Exception as e:self.error=str(e);self.retry_at=time.time()+60
            time.sleep(2)
