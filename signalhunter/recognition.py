"""Receive-only waveform metrics. No content decoding or raw IQ retention."""
import numpy as np

RATE = 1024000

def signal_type(result):
    if not result: return 'unanalysed'
    label=result.get('label','')
    if label=='Likely broadcast audio': return 'audio'
    if label=='Burst signal / possible data': return 'data'
    if label=='Likely carrier': return 'carrier'
    if label=='Weak / not confirmed': return 'weak'
    return 'unknown' 

def spectral_evidence(z,half,rate,ratio,clip):
    """Averaged windowed spectrum, relative to guard bins, not calibrated dBm."""
    n=min(8192,2**int(np.floor(np.log2(len(z)))))
    starts=np.linspace(0,len(z)-n, min(32,len(z)//n),dtype=int)
    w=np.hanning(n)
    spectra=np.array([abs(np.fft.fftshift(np.fft.fft(z[i:i+n]*w)))**2 for i in starts])
    f=np.fft.fftshift(np.fft.fftfreq(n,1/rate))
    mean=spectra.mean(axis=0)
    inside=abs(f)<=half
    guard=(abs(f)>half+15000)&(abs(f)<half+75000)
    if not np.any(guard) or not np.any(inside): return {'quality':'Insufficient spectrum span','spectrum_db':[],'occupied_hz':None}
    floor=max(float(np.median(mean[guard])),1e-12)
    ff=f[inside];power=mean[inside]
    # Keep only power clearly exceeding the local floor, not noise-only bins.
    weights=np.maximum(power-1.5*floor,0)
    total=float(weights.sum())
    result={'resolution_hz':round(rate/n,1),'analysis_span_hz':round(2*half),
            'guard_dbfs_per_bin':round(float(10*np.log10(max(floor/(128**2*float(np.sum(w*w))*n),1e-20))),1),
            'spectrum_db':[round(float(10*np.log10(max(float(np.mean(chunk))/floor,1e-9))),1) for chunk in np.array_split(power,min(128,len(power)))],
            'occupied_hz':None,'centroid_offset_hz':None,'centroid_spread_hz':None,
            'edge_limited':False,'quality':'Weak / uncertain'}
    if clip>=.5:
        result['quality']='ADC overload';return result
    if ratio<8 or total<=0 or float(power.max())<floor*6:
        return result
    cum=np.cumsum(weights)/total
    lo=int(np.searchsorted(cum,.005));hi=min(len(ff)-1,int(np.searchsorted(cum,.995)))
    result['occupied_hz']=round(float(ff[hi]-ff[lo]+rate/n),1)
    result['centroid_offset_hz']=round(float(np.dot(weights,ff)/total),1)
    result['edge_limited']=bool(lo<=1 or hi>=len(ff)-2 or weights[abs(ff)>.9*half].sum()/total>.05)
    if result['edge_limited']: result['occupied_hz']=None
    centroids=[]
    for row in spectra:
        p=row[inside];bg=max(float(np.median(row[guard])),1e-12);q=np.maximum(p-3*bg,0)
        if q.sum()>0 and p.max()>bg*10 and p.mean()>bg*4:
            centroids.append(float(np.dot(q,ff)/q.sum()))
    if len(centroids)>=3:
        result['centroid_spread_hz']=round(float(np.percentile(centroids,90)-np.percentile(centroids,10)),1)
    result['quality']='Channel edge limited' if result['edge_limited'] else 'Measurable RF energy'
    return result

def envelope_evidence(envelope,high,low,block,sr):
    # Coarse energy transitions only; no bit timing or message recovery.
    if not high or low>=high*.5:return {'energy_pattern':'Relatively continuous','active_segments':None}
    active=envelope>high*.35
    segments=int(np.count_nonzero(active & ~np.r_[False,active[:-1]]))
    return {'energy_pattern':'Intermittent / varying envelope','active_segments':segments}

def repeatability(captures):
    compact=[{'label':r.get('label','Unknown'),'snr':r.get('relative_snr',0),'clip':r.get('clip_percent',0),'occupied_hz':(r.get('evidence') or {}).get('occupied_hz')} for r in captures]
    usable=[r for r in compact if r['clip']<.5 and r['snr']>=8 and r['label']!='Weak / not confirmed']
    labels={r['label'] for r in usable}
    state='Insufficient repeat evidence'
    if len(compact)>=2:
        if len(usable)==len(compact) and len(labels)==1:state='Repeatable waveform class'
        elif len(usable)==0:state='Not confirmed on repeats'
        else:state='Variable / inconsistent captures'
    return {'state':state,'captures':compact,'usable':len(usable),'total':len(compact),'snr_spread_db':round(max(r['snr'] for r in compact)-min(r['snr'] for r in compact),1) if compact else None}

def classify(raw, hz, center, bandwidth, rate=RATE):
    # Drop the startup transient; use a fixed, bounded capture.
    a=np.frombuffer(raw,dtype=np.uint8)
    a=a[:len(a)//2*2].reshape(-1,2).astype(np.float32)
    if len(a)<rate//4: raise ValueError('Insufficient I/Q samples')
    a=a[rate//20:]
    clip_percent=float(np.mean((a<=1)|(a>=254))*100)
    z=(a[:,0]-127.5)+1j*(a[:,1]-127.5)
    z-=np.mean(z)
    z*=np.exp(-2j*np.pi*(hz-center)*np.arange(len(z))/rate)
    half=float(np.clip((bandwidth or 25000)*0.8,15000,95000))
    if 26.96e6<=hz<=28e6: half=4500
    if 88e6<=hz<=108e6: half=max(half,85000)
    f=np.fft.fftfreq(len(z),1/rate); spec=np.fft.fft(z); p=np.abs(spec)**2
    inside=np.abs(f)<=half; guard=(np.abs(f)>half+15000)&(np.abs(f)<half+75000)
    floor=float(np.median(p[guard]))+1e-12
    ratio=10*np.log10(max(float(np.mean(p[inside]))/floor,1e-12))
    # Smooth channel edges and decimate after filtering, preserving phase.
    w=np.clip((half+5000-np.abs(f))/10000,0,1)
    y=np.fft.ifft(spec*w)[::4]; y=y[1024:-1024]; sr=rate/4
    power=np.abs(y)**2
    block=256; envelope=np.sqrt(power[:len(power)//block*block].reshape(-1,block).mean(axis=1))
    high=float(np.percentile(envelope,90)); low=float(np.percentile(envelope,10))
    duty=float(np.mean(envelope>high*.35)) if high else 0.
    # Phase changes (frequency deviation), robust to deep fades.
    phase=np.angle(y[1:]*np.conj(y[:-1]))*sr/(2*np.pi)
    good=(np.abs(y[1:])>high*.4)&(np.abs(y[:-1])>high*.4)
    dev=float(np.percentile(phase[good],90)-np.percentile(phase[good],10)) if good.sum()>100 else 0.
    # Narrow spectral concentration distinguishes a stable carrier from modulation.
    sigp=p[inside]; peak_fraction=float(np.max(sigp)/max(np.sum(sigp),1e-12))
    label='Unknown / mixed modulation'; confidence='Low'; reason='Waveform does not match a conservative recognition rule.'; mode='—'
    if ratio<8 or high<0.5:
        label='Weak / not confirmed'; reason='Insufficient in-channel power above the adjacent noise estimate.'
    elif duty<.92 and low<high*.25 and duty>.03:
        label='Burst signal / possible data'; confidence='Moderate'; reason='Strong on/off envelope changes; bursts may also be switched voice or interference.'
    elif peak_fraction>.35 and dev<1800 and low>high*.65:
        label='Likely carrier'; confidence='Moderate'; reason='Concentrated spectrum and small frequency deviation; no clear modulation detected.'
    elif 88e6<=hz<=108e6 and dev>9000 and duty>.92 and peak_fraction<.2:
        label='Likely broadcast audio'; confidence='Moderate'; reason='Continuous frequency modulation in the FM broadcast band; speech or music not verified.'; mode='WFM'
    elif dev>1500 and duty>.92 and low>high*.5:
        label='Angle modulation / audio or data'; reason='Frequency or phase varies with relatively steady amplitude; FM voice and digital modulation can look similar.'; mode='FM candidate'
    elif low<high*.65:
        label='Amplitude variation / audio or data'; reason='Amplitude varies; AM, ASK and interference remain possible.'; mode='AM / ASK candidate'
    # Descriptive physical-layer candidates only; no symbol or message decoding.
    candidate='Uncertain'
    if ratio>=8 and clip_percent<.5:
        if label=='Likely broadcast audio': candidate='WFM candidate'
        elif label=='Likely carrier': candidate='Unmodulated carrier candidate'
        elif duty<.92 and low<high*.25 and duty>.03: candidate='OOK / ASK or switched transmission candidate'
        elif dev>1500 and low>high*.5: candidate='FM / FSK / phase modulation candidate'
        elif low<high*.65: candidate='AM / ASK candidate'
    evidence=spectral_evidence(z,half,rate,ratio,clip_percent)
    evidence.update(envelope_evidence(envelope,high,low,block,sr))
    return {'evidence':evidence,'modulation_candidate':candidate,'label':label,'confidence':confidence,'reason':reason,'mode':mode,'relative_snr':round(float(ratio),1),'duty':round(duty*100,1),'deviation_khz':round(dev/1000,2),'channel_khz':round(half*2/1000,1),'envelope':[round(float(x/max(high,1e-9)),3) for chunk in np.array_split(envelope,100) for x in [np.mean(chunk)]], 'sample_seconds':round(len(a)/rate,2),'clip_percent':round(clip_percent,3)}


def select_gain(trials):
    """Prefer unclipped captures, then relative channel SNR; keep ambiguity explicit."""
    usable=[(g,r) for g,r in trials if r['clip_percent']<0.5]
    gain,result=(max(usable,key=lambda x:(x[1]['relative_snr'],-x[0])) if usable else min(trials,key=lambda x:(x[1]['clip_percent'],-x[1]['relative_snr'],x[0])))
    result=dict(result,overloaded=not bool(usable),selected_gain=gain,gain_trials=[{'gain':g,'snr':r['relative_snr'],'clip_percent':r['clip_percent']} for g,r in trials])
    if not usable:
        result.update(label='Unknown / possible overload',confidence='Low',mode='—',modulation_candidate='Uncertain',reason='All tested captures show ADC clipping; classification is unreliable. Reduce input level or add filtering.')
    return result
