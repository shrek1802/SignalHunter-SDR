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
    return {'modulation_candidate':candidate,'label':label,'confidence':confidence,'reason':reason,'mode':mode,'relative_snr':round(float(ratio),1),'duty':round(duty*100,1),'deviation_khz':round(dev/1000,2),'channel_khz':round(half*2/1000,1),'envelope':[round(float(x/max(high,1e-9)),3) for chunk in np.array_split(envelope,100) for x in [np.mean(chunk)]], 'sample_seconds':round(len(a)/rate,2),'clip_percent':round(clip_percent,3)}


def select_gain(trials):
    """Prefer unclipped captures, then relative channel SNR; keep ambiguity explicit."""
    usable=[(g,r) for g,r in trials if r['clip_percent']<0.5]
    gain,result=(max(usable,key=lambda x:(x[1]['relative_snr'],-x[0])) if usable else min(trials,key=lambda x:(x[1]['clip_percent'],-x[1]['relative_snr'],x[0])))
    result=dict(result,overloaded=not bool(usable),selected_gain=gain,gain_trials=[{'gain':g,'snr':r['relative_snr'],'clip_percent':r['clip_percent']} for g,r in trials])
    if not usable:
        result.update(label='Unknown / possible overload',confidence='Low',mode='—',reason='All tested captures show ADC clipping; classification is unreliable. Reduce input level or add filtering.')
    return result
