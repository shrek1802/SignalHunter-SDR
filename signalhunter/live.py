"""Bounded local live spectrum and authorised audio from a single RTL-SDR capture."""
import base64, collections, math, os, secrets, select, subprocess, threading, time
import numpy as np
from recognition import RATE
from receiver import launch
BLOCK=65536
AUDIO_RATE=32000

def spectrum(iq,hz,center):
    n=2048
    z=iq[:len(iq)//n*n].reshape(-1,n)
    p=np.mean(abs(np.fft.fftshift(np.fft.fft(z*np.hanning(n),axis=1),axes=1))**2,axis=0)/(n*n)
    f=center+np.fft.fftshift(np.fft.fftfreq(n,1/RATE))
    use=abs(f-hz)<=200000
    return {'start':float(f[use][0]),'step':float(RATE/n),'values':np.round(10*np.log10(np.maximum(p[use],1e-14)),1).tolist()}

def channel_snr(iq,hz,center,mode,bandwidth=None):
    n=2048; z=iq[:len(iq)//n*n].reshape(-1,n)
    p=np.mean(abs(np.fft.fft(z*np.hanning(n),axis=1))**2,axis=0)
    f=center+np.fft.fftfreq(n,1/RATE)-hz
    half=(bandwidth/2 if bandwidth else 95000 if mode=='wbfm' else 7500)
    sig=p[abs(f)<=half];noise=p[(abs(f)>half+15000)&(abs(f)<half+55000)]
    return round(float(10*np.log10(max(float(np.mean(sig)),1e-12)/max(float(np.median(noise)),1e-12))),1)

DEFAULT_BW={'wbfm':190000,'fm':15000,'am':10000,'usb':3000,'lsb':3000}
LIMITS={'wbfm':(60000,190000),'fm':(5000,30000),'am':(3000,20000),'usb':(1000,5000),'lsb':(1000,5000)}
def validate_bw(mode,value=None):
    if mode not in DEFAULT_BW:raise ValueError('Unsupported mode')
    bw=float(DEFAULT_BW[mode] if value is None else value)
    lo,hi=LIMITS[mode]
    if not math.isfinite(bw) or not lo<=bw<=hi:raise ValueError('Bandwidth outside mode limits')
    return bw

class Demod:
    def __init__(self,mode,bandwidth=None): self.mode=mode; self.bandwidth=validate_bw(mode,bandwidth); self.prev=None; self.dc=0.; self.deem=0.
    def run(self,iq,hz,center,offset):
        # Centre selected channel, then filter before reducing sample rate.
        z=iq*np.exp(-2j*np.pi*(hz-center)*(np.arange(len(iq))+offset)/RATE)
        f=np.fft.fftfreq(len(z),1/RATE); mode=self.mode
        if mode in ('usb','lsb'):
            w=(f>=300)&(f<=self.bandwidth) if mode=='usb' else (f<=-300)&(f>=-self.bandwidth)
        else:
            half=self.bandwidth/2
            w=np.clip((half+1000-abs(f))/2000,0,1)
        y=np.fft.ifft(np.fft.fft(z)*w)[::4]; sr=RATE/4
        if mode in ('wbfm','fm'):
            prev=y[0] if self.prev is None else self.prev
            a=np.angle(y*np.conj(np.r_[prev,y[:-1]]))*sr/(2*np.pi)/(75000 if mode=='wbfm' else 5000)
            self.prev=y[-1]
        elif mode=='am': a=abs(y)*3
        else: a=y.real*4
        # Audio low pass before decimation; zero DC for AM/FM.
        af=np.fft.fftfreq(len(a),1/sr); upper=15000 if mode=='wbfm' else 3500
        a=np.fft.ifft(np.fft.fft(a)*np.clip((upper+500-abs(af))/1000,0,1)).real[::8]
        if mode in ('am','fm','wbfm'):
            mean=float(np.mean(a)); self.dc=.85*self.dc+.15*mean; a=a-self.dc
        if mode=='wbfm':
            # UK 50 microsecond de-emphasis at output rate.
            alpha=1-math.exp(-1/(AUDIO_RATE*50e-6)); out=np.empty_like(a)
            for i,v in enumerate(a): self.deem+=alpha*(v-self.deem); out[i]=self.deem
            a=out
        return (np.clip(a,-1,1)*28000).astype('<i2').tobytes()

class Live:
    def __init__(self,lock,state,data):
        self.lock=lock; self.state=state; self.data=data; self.token=None; self.frame=None; self.frames=collections.deque(maxlen=16); self.audio=collections.deque(maxlen=32); self.seq=0; self.mode=''; self.error=None; self.stop=threading.Event(); self.proc=None; self.last=0; self.squelch=0.; self.squelched=False; self.bandwidth=None
    def start(self,hz,gain):
        with self.lock:
            if self.state['mode']!='idle': raise ValueError('Receiver busy; stop scanning, listening or radar first')
            self.token=secrets.token_urlsafe(18); self.hz=hz; self.gain=gain; self.frame=None; self.frames.clear(); self.audio.clear(); self.seq=0; self.mode=''; self.error=None; self.squelch=0.; self.squelched=False; self.bandwidth=None; self.stop.clear(); self.last=time.monotonic(); self.state.update(mode='live-detail',message=f'Live signal {hz/1e6:.3f} MHz',error=None)
            threading.Thread(target=self.worker,args=(self.token,),daemon=True).start(); return self.token
    def check(self,token):
        if not token or token!=self.token: raise ValueError('Live session expired')
    def poll(self,token,after,visual_after):
        with self.lock:
            self.check(token); self.last=time.monotonic()
            return {'active':self.state['mode']=='live-detail','error':self.error,'frame':self.frame,'frames':[f for f in self.frames if f['seq']>visual_after],'audio':[{'seq':s,'pcm':base64.b64encode(a).decode()} for s,a in self.audio if s>after],'rate':AUDIO_RATE,'gain':self.gain,'mode':self.mode,'audio_seq':self.seq,'squelched':self.squelched,'squelch':self.squelch}
    def set_mode(self,token,mode,bandwidth=None):
        with self.lock:
            self.check(token)
            if self.state['mode']!='live-detail' or self.stop.is_set(): raise ValueError('Live receiver not active')
            self.bandwidth=validate_bw(mode,bandwidth) if mode else None; self.mode=mode; self.audio.clear(); self.last=time.monotonic(); return self.seq
    def set_squelch(self,token,threshold):
        with self.lock:
            self.check(token)
            if not math.isfinite(threshold) or not 0<=threshold<=30: raise ValueError('Invalid squelch threshold')
            self.squelch=threshold
    def request_stop(self,token):
        with self.lock:
            self.check(token); self.stop.set()
    def worker(self,token):
        p=None; demod=None; lastmode=''; offset=0; count=0; visual_seq=0; snr=0.
        center=self.hz+250000 if self.hz<=1749750000 else self.hz-250000
        # Keep visual range inside tuner passband and avoid its DC spike.
        try:
            with open(self.data/'receiver.log','a') as log:
                p=launch(['rtl_sdr','-f',str(center),'-s',str(RATE),'-g',str(self.gain),'-'],self.data,stdout=subprocess.PIPE,stderr=log,bufsize=0); self.proc=p
                raw=bytearray(); deadline=time.monotonic()+8
                while not self.stop.is_set() and time.monotonic()-self.last<12:
                    if not select.select([p.stdout],[],[],.2)[0]:
                        if time.monotonic()>deadline: raise RuntimeError('No SDR samples received')
                        continue
                    part=os.read(p.stdout.fileno(),BLOCK*2-len(raw))
                    if not part: raise RuntimeError('SDR stream ended; check receiver.log')
                    deadline=time.monotonic()+8; raw.extend(part)
                    if len(raw)<BLOCK*2: continue
                    a=np.frombuffer(bytes(raw),dtype=np.uint8).reshape(-1,2).astype(np.float32); raw.clear(); iq=((a[:,0]-127.5)+1j*(a[:,1]-127.5))/128
                    count+=1
                    with self.lock:mode=self.mode; bw=self.bandwidth
                    if count%4==0 or count==1: snr=channel_snr(iq,self.hz,center,mode or ('wbfm' if 88e6<=self.hz<108e6 else 'fm'),bw)
                    if count%4==0:
                        frame=spectrum(iq,self.hz,center); visual_seq+=1; frame['seq']=visual_seq; frame['snr']=snr; frame['clip_percent']=round(float(np.mean((a<=1)|(a>=254))*100),3)
                        with self.lock:self.frame=frame; self.frames.append(frame)
                    if (mode,bw)!=lastmode: demod=Demod(mode,bw) if mode else None; lastmode=(mode,bw); self.squelched=False
                    if demod:
                        pcm=demod.run(iq,self.hz,center,offset)
                        self.squelched=bool(self.squelch and snr<self.squelch)
                        if self.squelched: pcm=bytes(len(pcm))
                        with self.lock:
                            if mode==self.mode and bw==self.bandwidth: self.seq+=1; self.audio.append((self.seq,pcm))
                    offset+=len(iq)
        except Exception as e: self.error=str(e)
        finally:
            if p:
                if p.poll() is None:p.terminate()
                try:p.wait(timeout=2)
                except subprocess.TimeoutExpired:p.kill();p.wait()
                if p.stdout:p.stdout.close()
            with self.lock:
                self.proc=None; self.mode=''; self.audio.clear(); self.state.update(mode='idle',message='Receiver ready',error=self.error)
