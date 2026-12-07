"""Coarse RF energy investigations, without message demodulation or IQ storage."""
import math, os, select, time
import numpy as np
from recognition import RATE
STEP=.1
N=2048
WINDOW=RATE//10

def energy_sample(raw,hz,center,bw):
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,2).astype(np.float32)
    clip=float(np.mean((a<=1)|(a>=254))*100)
    z=(a[:,0]-127.5)+1j*(a[:,1]-127.5)
    z=z[:len(z)//N*N].reshape(-1,N)
    p=np.mean(abs(np.fft.fft(z*np.hanning(N),axis=1))**2,axis=0)
    f=np.fft.fftfreq(N,1/RATE)+center-hz
    half=max(2500,min(95000,bw/2))
    inside=abs(f)<=half; guard=(abs(f)>half+15000)&(abs(f)<half+75000)
    floor=max(float(np.median(p[guard])),1e-12)
    energy=10*np.log10(max(float(p[inside].mean())/floor,1e-9))
    q=np.maximum(p[inside]-3*floor,0)
    centroid=float(np.dot(q,f[inside])/q.sum()) if q.sum()>0 and energy>=8 else None
    return round(float(energy),2),round(clip,3),round(centroid) if centroid is not None else None

def summarize(samples):
    if len(samples)<30:raise ValueError('Insufficient energy samples')
    e=np.array([s[0] for s in samples]);clip=max(s[1] for s in samples);n=len(e)
    lo,hi=np.percentile(e,[10,90]);spread=float(hi-lo)
    active=e>=max(6,lo+spread*.45)
    count=int(np.count_nonzero(active & ~np.r_[False,active[:-1]]))
    duty=float(np.mean(active))
    corr=0.;period=None
    if spread>=4 and hi>=8 and .03<duty<.97 and clip<.5:
        x=e-e.mean()
        ac=[]
        for lag in range(4,min(201,n//3+1)):
            a,b=x[:-lag],x[lag:];den=np.linalg.norm(a)*np.linalg.norm(b)
            ac.append((lag,float(np.dot(a,b)/den) if den else 0.))
        peaks=[v for i,v in enumerate(ac) if i>0 and i<len(ac)-1 and v[1]>=ac[i-1][1] and v[1]>=ac[i+1][1] and v[1]>=.65]
        if peaks:
            best=max(v[1] for v in peaks)
            lag,corr=next(v for v in peaks if v[1]>=best-.08)
            if count>=3:period=round(lag*STEP,2)
    centers=[s[2] for s in samples if s[2] is not None and s[1]<.5]
    excursion=float(np.percentile(centers,90)-np.percentile(centers,10)) if len(centers)>=10 else None
    if clip>=.5:kind='Overload / inconclusive';score=0
    elif hi<8:kind='Weak / unconfirmed';score=0
    elif period:kind='Repeating energy pattern';score=80+round(20*corr)
    elif spread>=6 and count>=2:kind='Intermittent energy';score=50
    elif excursion is not None and excursion>=5000:kind='Energy centre varies';score=40
    else:kind='Relatively steady energy';score=10
    # Retain only 10 Hz power statistics, not I/Q, audio or decoded messages.
    return {'kind':kind,'score':score,'period_s':period,'correlation':round(corr,2) if period else None,'seconds':round(n*STEP,1),'step_s':STEP,'energy_db':e.tolist(),'energy_range_db':round(spread,1),'active_fraction':round(duty,2),'segments':count,'max_clip':clip,'centroid_span_hz':round(excursion) if excursion is not None else None}

def read_samples(p,hz,center,bw,seconds,stop):
    samples=[];raw=bytearray();deadline=time.monotonic()+seconds+8;last=time.monotonic()
    while len(samples)<seconds*10 and not stop.is_set():
        if time.monotonic()>deadline or time.monotonic()-last>5:raise RuntimeError('SDR energy capture timed out')
        if not select.select([p.stdout],[],[],.2)[0]:continue
        part=os.read(p.stdout.fileno(),WINDOW*2-len(raw))
        if not part:raise RuntimeError('SDR energy stream ended')
        raw.extend(part);last=time.monotonic()
        if len(raw)==WINDOW*2:
            samples.append(energy_sample(raw,hz,center,bw));raw.clear()
    if stop.is_set():return None
    return summarize(samples)
