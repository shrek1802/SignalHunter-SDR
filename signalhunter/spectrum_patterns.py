"""Conservative sweep geometry diagnostics. Never identifies transmitters or deletes signals."""
import math, statistics, bisect

def scan_patterns(points, candidates, sweep_rows):
    # Work on the plotted spectrum, not only the accepted discovery peaks.
    p=sorted({int(f):float(v) for f,v in points if math.isfinite(v)}.items())
    combs=[]; clusters=[]
    if len(p)<12:return {'combs':combs,'clusters':clusters}
    step=statistics.median(b[0]-a[0] for a,b in zip(p,p[1:]))
    if step<=0:return {'combs':combs,'clusters':clusters}
    local=[]
    radius=max(5,min(24,round(400000/step)))
    for i in range(radius,len(p)-radius):
        f,v=p[i]
        if v<p[i-1][1] or v<=p[i+1][1]:continue
        window=sorted(x[1] for x in p[i-radius:i+radius+1])
        prom=v-window[len(window)//4]
        if prom>=5:local.append((f,v,prom))
    # Nonmaximum suppression avoids counting nearby bins of a single peak.
    chosen=[]
    for f,v,prom in sorted(local,key=lambda x:-x[2])[:400]:
        if all(abs(f-q[0])>=max(3*step,75000) for q in chosen):chosen.append((f,v,prom))
    chosen.sort()
    freqs=[x[0] for x in chosen]
    diffs=[]
    for i in range(len(freqs)):
        for j in range(i+1,min(len(freqs),i+5)):
            d=freqs[j]-freqs[i]
            if max(step*8,100000)<=d<=10000000:diffs.append(d)
    # Quantise spacing proposals; test longest regular runs with bounded work.
    quantum=max(step,10000)
    proposals={}
    for d in diffs:
        k=round(d/quantum);proposals.setdefault(k,[]).append(d)
    best=None
    for ds in sorted(proposals.values(),key=len,reverse=True)[:20]:
        d=statistics.median(ds);tol=max(2*step,d*.035)
        for i,f in enumerate(freqs):
            run=[f]
            while len(run)<30:
                target=f+len(run)*d
                k=bisect.bisect_left(freqs,target)
                opts=[freqs[x] for x in (k-1,k) if 0<=x<len(freqs) and freqs[x]>run[-1]]
                if not opts:break
                nxt=min(opts,key=lambda x:abs(x-target))
                if abs(nxt-target)>tol:break
                run.append(nxt)
            if len(run)>=5 and (best is None or len(run)>len(best)):
                best=run
    if best:
        spacing=statistics.median(b-a for a,b in zip(best,best[1:]))
        residual=max(abs((b-a)-spacing) for a,b in zip(best,best[1:]))
        widths=[float(r[2]-r[1]) for r in sweep_rows if r[2]>r[1]]
        hop=statistics.median(widths) if widths else None
        # Compare spacing with row pitch and relative location within rows.
        starts=sorted(set(float(r[1]) for r in sweep_rows))
        pitches=[b-a for a,b in zip(starts,starts[1:]) if b>a]
        pitch=statistics.median(pitches) if pitches else None
        aligned=bool(pitch and abs(spacing-pitch)<=max(2*step,pitch*.04))
        combs.append({'spacing_hz':round(spacing),'count':len(best),'peaks_hz':best,'max_error_hz':round(residual),'row_pitch_hz':round(pitch) if pitch else None,'sweep_pitch_match':aligned,'kind':'Possible sweep-grid artefact' if aligned else 'Regular spectral comb candidate'})
    # Display clusters only, retaining each original frequency candidate.
    fs=sorted(set(int(x[0]) for x in candidates))
    groups=[]
    for f in fs:
        if not groups or f-groups[-1][-1]>max(250000,4*step):groups.append([f])
        else:groups[-1].append(f)
    for g in groups:
        if len(g)>=3:clusters.append({'start_hz':g[0],'end_hz':g[-1],'count':len(g),'members':g[:100]})
    return {'combs':combs,'clusters':clusters[:20]}
