"""Relative reception comparisons; no calibrated antenna gain claims."""
import math, statistics

def test_summary(trials):
    groups={}
    for gain,r in trials:groups.setdefault(gain,[]).append(r)
    result=[]
    for gain,rs in sorted(groups.items()):
        clip=max(r['clip_percent'] for r in rs)
        snr=statistics.median(r['relative_snr'] for r in rs)
        floors=[r.get('evidence',{}).get('guard_dbfs_per_bin') for r in rs]
        floors=[x for x in floors if isinstance(x,(int,float)) and math.isfinite(x)]
        result.append({'gain':gain,'snr':round(snr,1),'max_clip':clip,'captures':len(rs),'floor':round(statistics.median(floors),1) if floors else None,'usable':clip<.5 and all(r['relative_snr']>=8 and r.get('label')!='Weak / not confirmed' for r in rs)})
    eligible=[x for x in result if x['usable'] and x['captures']>=2]
    best=max(eligible,key=lambda x:(x['snr'],-x['gain'])) if eligible else None
    return {'trials':result,'recommended_gain':best['gain'] if best else None,'best_snr':best['snr'] if best else None}

def dipole_length(mhz):
    if not math.isfinite(mhz) or not 24<=mhz<=1750:raise ValueError('Frequency outside supported range')
    cm=7494.81145/mhz
    return {'cm':round(cm,2),'pair':'short' if 5<=cm<=13 else 'long' if 23<=cm<=100 else 'outside exact kit range'}
