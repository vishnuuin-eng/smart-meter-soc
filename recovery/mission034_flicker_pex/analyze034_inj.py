"""Sampled output noise from injected-noise tran decks.
Sample v(out) at phi2 end (k*1220.703ns+1140ns), skip first 40 cycles (startup settling).
Report sampled std (wideband aliased total), Welch PSD floor 20-200kHz,
low-band PSD 8.2-50kHz, and implied in-band 10-500Hz if PSD flat at floor.
OTA-ref: divide by noise gain 2. Output-referred also given."""
import pathlib,re,math,json
import numpy as np
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission034_flicker_pex"; FS=819200.0
def read_raw(p):
    txt=p.read_text(errors='ignore')
    nv=int(re.search(r'No\. Variables: (\d+)',txt).group(1))
    varsec=txt.split('\nVariables:')[1].split('Values:')[0]
    vars=[l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
    nums=np.array([float(x) for x in re.findall(r'[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+',txt.split('Values:')[1])])
    return vars,nums[:len(nums)//nv*nv].reshape(-1,nv)
def welch(x,seg=32):
    win=np.hanning(seg); U=(win**2).sum(); acc=None; cnt=0
    for st in range(0,len(x)-seg+1,seg//2):
        X=np.fft.rfft((x[st:st+seg]-x[st:st+seg].mean())*win)
        P=np.abs(X)**2/(FS*U); P[1:-1]*=2
        acc=P if acc is None else acc+P; cnt+=1
    return np.fft.rfftfreq(seg,1/FS),acc/cnt
res={}
for mode in ["chop","unchop"]:
    for seed in [1,2,3]:
        name=f"inj_{mode}_s{seed}"
        vars,r=read_raw(OUT/f"raw/{name}.raw")
        t=r[:,vars.index('time')]; v=r[:,vars.index('v(out)')]
        ks=np.arange(20,100); ts=ks*1220.7031e-9+1140e-9
        samp=np.interp(ts,t,v)
        # also aperture avg over phi2 (610..1144ns of cycle)
        ap=np.array([v[(t>=k*1220.7031e-9+610e-9)&(t<=k*1220.7031e-9+1144e-9)].mean() for k in ks])
        # linear detrend: const-input SC integrator accumulates OTA offset (deterministic drift)
        xd=samp-np.polyval(np.polyfit(np.arange(len(samp)),samp,1),np.arange(len(samp)))
        fr,P=welch(xd)
        def band(flo,fhi):
            m=(fr>=flo)&(fr<=fhi); return float(math.sqrt(np.mean(P[m]))*1e9)  # nV/rtHz out-ref
        res[name]=dict(n=len(samp),mean_V=float(samp.mean()),
            drift_uV_per_cycle=float(np.polyfit(np.arange(len(samp)),samp,1)[0]*1e6),
            samp_std_detrended_uV_out=float(xd.std(ddof=1)*1e6),
            diff_std_uV_out=float(np.diff(samp).std(ddof=1)*1e6),
            white_std_from_diff_uV_OTAref=float(np.diff(samp).std(ddof=1)*1e6/2/math.sqrt(2)),
            samp_std_uV_out=float(samp.std(ddof=1)*1e6),
            samp_std_uV_OTAref=float(samp.std(ddof=1)*1e6/2),
            aperture_diff_white_uV_OTAref=float(np.diff(ap).std(ddof=1)*1e6/2/math.sqrt(2)),
            psd_25_100k_nV_out=band(25000,100000),psd_100_300k_nV_out=band(100000,300000),
            psd_25_100k_nV_OTAref=band(25000,100000)/2,psd_100_300k_nV_OTAref=band(100000,300000)/2,
            implied_10_500_uV_OTAref_from_100_300k=band(100000,300000)/2*math.sqrt(490)/1000,
            implied_10_500_uV_OTAref_from_25_100k=band(25000,100000)/2*math.sqrt(490)/1000,
            samples_uV=[float(x*1e6) for x in samp])
        print(name,{k:round(v,3) for k,v in res[name].items() if isinstance(v,float)})
agg={}
for mode in ["chop","unchop"]:
    agg[mode]={}
    for k in res[f"inj_{mode}_s1"]:
        if isinstance(res[f"inj_{mode}_s1"][k],float):
            v=np.array([res[f"inj_{mode}_s{s}"][k] for s in [1,2,3]])
            agg[mode][k]=dict(mean=float(v.mean()),sd=float(v.std(ddof=1)))
    print(mode,{k:round(v['mean'],3) for k,v in agg[mode].items()})
json.dump(dict(per_deck=res,agg=agg),open(OUT/"results_injnoise.json","w"),indent=1)
