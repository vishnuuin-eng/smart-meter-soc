"""Multi-seed time-domain validation of PSD-folding model (ss105 fnoicor=1 true bias).
Synthesized OTA input-referred noise with MEASURED PSD, square-wave demod at
409.6kHz, measured closed-loop H(f)=A/(1+0.5A) (Cl3 AC), sampled 819.2kHz.
Model simulation, not device tran-noise. 8 seeds."""
import pathlib,re,math,json
import numpy as np
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission034_flicker_pex"
def read_raw(p):
    txt=p.read_text(errors='ignore')
    nv=int(re.search(r'No\. Variables: (\d+)',txt).group(1)); cx='Flags: complex' in txt
    varsec=txt.split('\nVariables:')[1].split('Values:')[0]
    vars=[l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
    nums=np.array([float(x) for x in re.findall(r'[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+',txt.split('Values:')[1])])
    per=nv*(2 if cx else 1); return vars,nums[:len(nums)//per*per].reshape(-1,per),cx
_,rn,_=read_raw(BASE/"mission033_pm_flicker/raw/n_ss105_f1_biasmatch_noise.raw")
fx,psd=rn[:,0],rn[:,2]**2
_,ra,_=read_raw(BASE/"mission033_pm_flicker/raw/y_cl3_ss105_ac.raw")
fa=ra[:,0]; A=(ra[:,2]+1j*ra[:,3])/((ra[:,4]+1j*ra[:,5])-(ra[:,2]+1j*ra[:,3]))
# K/Sth fit for f<10Hz extension
def psd_at(f):
    f=np.asarray(f,float)
    s=np.exp(np.interp(np.log(np.maximum(f,10)),np.log(fx),np.log(psd)))
    s100=float(np.exp(np.interp(np.log(100),np.log(fx),np.log(psd))))
    s100k=float(np.exp(np.interp(np.log(1e5),np.log(fx),np.log(psd))))
    K=(s100-s100k)/(1/100-1/1e5); Sth=s100k-K/1e5
    return np.where(f<10, Sth+K/np.maximum(f,1.0), s)
dt=25e-9; N=2**22; T=N*dt; freqs=np.fft.rfftfreq(N,dt)
S=psd_at(freqs); S[0]=0
Ar=np.interp(np.log(np.maximum(freqs,fa[0])),np.log(fa),A.real)
Ai=np.interp(np.log(np.maximum(freqs,fa[0])),np.log(fa),A.imag)
Ac=Ar+1j*Ai; H=Ac/(1+0.5*Ac); H0=abs(H[1])
t=np.arange(N)*dt
FCHOP=1/2.441406e-6; FS=819200.0
m=np.where((t%(1/FCHOP))<0.5/FCHOP,1.0,-1.0)
# sample instants: phi2 end approx k*Ts+1144ns (D extraction offset 1140ns)
ks=np.arange(10,int((T-2e-6)*FS)); ts=ks/FS+1140e-9
def welch_rms(x,fs,seg,flo,fhi):
    win=np.hanning(seg); U=(win**2).sum()
    acc=None; cnt=0
    for st in range(0,len(x)-seg+1,seg//2):
        X=np.fft.rfft((x[st:st+seg]-x[st:st+seg].mean())*win)
        P=(np.abs(X)**2)/(fs*U); P[1:-1]*=2
        acc=P if acc is None else acc+P; cnt+=1
    P=acc/cnt; fr=np.fft.rfftfreq(seg,1/fs)
    sel=(fr>=flo)&(fr<=fhi)
    return math.sqrt(np.trapz(P[sel],fr[sel])), fr, P
results=[]
for seed in range(8):
    rng=np.random.default_rng(3400+seed)
    X=np.sqrt(S*N/(4*dt))*(rng.standard_normal(len(freqs))+1j*rng.standard_normal(len(freqs)))
    X[0]=0
    n=np.fft.irfft(X,N)
    row={"seed":3400+seed,"n_rms_uV":float(n.std()*1e6)}
    for tag,sig in [("chopped",m*n),("unchopped",n)]:
        y=np.fft.irfft(np.fft.rfft(sig)*H,N)
        row[f"{tag}_cont_rms_uV_OTAref"]=float(y.std()/H0*1e6)
        samp=np.interp(ts,t,y)/H0
        # aperture average 534ns ending at ts
        c=np.concatenate([[0],np.cumsum(y)*dt])
        tc=np.arange(N+1)*dt
        ap=(np.interp(ts,tc,c)-np.interp(ts-534e-9,tc,c))/534e-9/H0
        for nm,seq in [("instant",samp),("aperture",ap)]:
            r25,_,_=welch_rms(seq,FS,32768,25,500)
            r50,fr,P=welch_rms(seq,FS,16384,50,500)
            row[f"{tag}_{nm}_25_500_uV"]=r25*1e6
            row[f"{tag}_{nm}_50_500_uV"]=r50*1e6
            row[f"{tag}_{nm}_samp_std_uV"]=float(seq.std()*1e6)
            row[f"{tag}_{nm}_psd100_nV"]=float(math.sqrt(P[np.argmin(abs(fr-100))])*1e9)
    results.append(row)
    print(row["seed"], {k:round(v,3) for k,v in row.items() if k!="seed"})
agg={}
for k in results[0]:
    if k=="seed": continue
    v=np.array([r[k] for r in results]); agg[k]=dict(mean=float(v.mean()),sd=float(v.std(ddof=1)),min=float(v.min()),max=float(v.max()))
    print(f"{k:42s} mean={v.mean():.3f} sd={v.std(ddof=1):.3f} [{v.min():.3f},{v.max():.3f}]")
json.dump(dict(config=dict(dt_ns=25,N=N,T_ms=T*1e3,seeds=8,H0=float(H0),case="ss105 f1 truebias PSD, Cl3 H"),
               per_seed=results,agg=agg),open(OUT/"results_multiseed.json","w"),indent=1)
