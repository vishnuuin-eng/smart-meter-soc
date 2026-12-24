"""Mission034 loop C: sampled/chopped noise PSD folding from MEASURED ngspice PSD+AC.
Labels: PSD and A(f) are ngspice-measured (mission030/033 decks); folding is a
deterministic computation on those measured spectra (not a tran-noise measurement).
Model:
 S_ota(f)   = measured input-referred inoise PSD (follower deck, chop frozen)
 S_ch(f)    = sum over odd n (both signs) 4/(pi^2 n^2) S_ota(|f-n*Fchop|)
              (OTA noise demodulated by branch chop; baseband limit matches mission033)
 H(f)       = A/(1+beta*A), beta=0.5 (Cf=4p, Cs+Cd=4p), A from measured AC raw (Cl=3p)
 S_cont(f)  = S_ch(f)*|H(f)|^2            (output-referred, continuous)
 S_samp(f)  = sum_k S_cont(f+k*Fs) * |Hap(f+k*Fs)|^2, Fs=819.2kHz
              Hap=1 instant sample (main); sinc aperture 534ns = sensitivity
 Referral: OTA-input-referred divide by |H(0)|^2=(1/beta)^2=4 in power (033 convention);
           SC-pin-referred additionally / (signal gain 0.5)^2 -> x4 voltage vs OTA-ref.
Unchopped control: S_ch replaced by S_ota.
"""
import pathlib, re, math, json
import numpy as np
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission034_flicker_pex"
FCHOP=1/2.441406e-6; FS=819200.0; BETA=0.5

def read_raw(p):
    txt=p.read_text(errors='ignore')
    nv=int(re.search(r'No\. Variables: (\d+)',txt).group(1))
    cx='Flags: complex' in txt
    varsec=txt.split('\nVariables:')[1].split('Values:')[0]
    vars=[l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
    nums=np.array([float(x) for x in re.findall(r'[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+',txt.split('Values:')[1])])
    per=nv*(2 if cx else 1)
    rows=nums[:len(nums)//per*per].reshape(-1,per)
    return vars,rows,cx

def load_psd(p):
    v,r,_=read_raw(p); return r[:,0], r[:,2]**2   # freq, inoise PSD V^2/Hz
def load_A(p):
    v,r,_=read_raw(p)
    f=r[:,0]; vo=r[:,2]+1j*r[:,3]; vi=r[:,4]+1j*r[:,5]
    return f, vo/(vi-vo)

def interp_loglog(fx, y, f):
    # y>0; clamp ends
    return np.exp(np.interp(np.log(np.maximum(f,fx[0])), np.log(fx), np.log(np.maximum(y,1e-30))))

CASES={
 # name: (noise raw, ac raw, label)
 "ss105_f1_truebias": (BASE/"mission033_pm_flicker/raw/n_ss105_f1_biasmatch_noise.raw",
                       BASE/"mission033_pm_flicker/raw/y_cl3_ss105_ac.raw",
                       "ss105 fnoicor=1 true SC bias noise; Cl3 AC"),
 "ss105_f0_truebias": (BASE/"mission033_pm_flicker/raw/n_ss105_f0_biasmatch_noise.raw",
                       BASE/"mission033_pm_flicker/raw/y_cl3_ss105_ac.raw",
                       "ss105 fnoicor=0 true SC bias noise; Cl3 AC"),
 "tt27_f1_halfbias":  (BASE/"mission030_sim/raw/acn_core125_tt27_fnoicor1_noise.raw",
                       BASE/"mission033_pm_flicker/raw/y_cl3_tt27_ac.raw",
                       "tt27 fnoicor=1 HALF-bias noise (030 deck); Cl3 true-bias AC"),
 "ff105_f1_halfbias": (BASE/"mission030_sim/raw/acn_core125_ff105_fnoicor1_noise.raw",
                       BASE/"mission033_pm_flicker/raw/z_cl3_ff105_ac.raw",
                       "ff105 fnoicor=1 HALF-bias noise (030 deck); Cl3 true-bias AC"),
}

def analyze(name, npth, apth):
    fx,psd=load_psd(npth); fa,A=load_A(apth)
    # dense log grid for continuous spectra 1Hz..60MHz
    f=np.concatenate([np.linspace(1,1000,2000), np.logspace(3, math.log10(60e6), 20000)])
    f=np.unique(f)
    Sota=interp_loglog(fx,psd,f)
    # chopped PSD on grid: sum odd harmonics both signs; S_ota(|f-nF|) via interp of measured
    Sch=np.zeros_like(f)
    for n in range(1,40,2):
        w=4/(math.pi**2*n*n)
        Sch+=w*interp_loglog(fx,psd,np.abs(f-n*FCHOP))
        Sch+=w*interp_loglog(fx,psd,f+n*FCHOP)
    # H(f): interp A complex in log-f (real/imag separately)
    Ar=np.interp(np.log(f),np.log(fa),A.real); Ai=np.interp(np.log(f),np.log(fa),A.imag)
    Ac=Ar+1j*Ai; H=Ac/(1+BETA*Ac); H2=np.abs(H)**2
    H0=abs(H[0])
    def integ(y,flo,fhi):
        m=(f>=flo)&(f<=fhi); return math.sqrt(np.trapz(y[m],f[m]))
    res={}
    for tag,S in [("unchopped",Sota),("chopped",Sch)]:
        Scont=S*H2
        # continuous (pre-sampling) in-band, OTA-referred: /H0^2
        res[f"{tag}_cont_10_500_uV_OTAref"]=integ(Scont,10,500)/H0*1e6
        # sampled folding: evaluate S_samp on 10..500 grid (log+lin)
        fb=np.unique(np.concatenate([np.linspace(10,500,491)]))
        def Scont_at(freq):
            # interp Scont log-log (positive)
            return interp_loglog(f,Scont,np.maximum(freq,1.0))
        for ap in ["instant","aperture534ns"]:
            Ss=np.zeros_like(fb)
            for k in range(0,80):  # aliases to ~65MHz
                fk=fb+k*FS
                hap=1.0 if ap=="instant" else np.abs(np.sinc(fk*534e-9))**2
                Ss+=Scont_at(fk)*hap
                if k>0:
                    fk2=np.abs(fb-k*FS)
                    hap2=1.0 if ap=="instant" else np.abs(np.sinc(fk2*534e-9))**2
                    Ss+=Scont_at(fk2)*hap2
            rms=math.sqrt(np.trapz(Ss,fb))/H0*1e6
            res[f"{tag}_sampled_{ap}_10_500_uV_OTAref"]=rms
            res[f"{tag}_sampled_{ap}_psd100Hz_nV_OTAref"]=math.sqrt(Ss[np.argmin(abs(fb-100))])/H0*1e9
        # total continuous output noise (wideband, before sampling) OTA-ref
        res[f"{tag}_cont_wideband_10_60M_uV_OTAref"]=integ(Scont,10,60e6)/H0*1e6
        # aliasing penalty factor vs continuous in-band
        res[f"{tag}_alias_penalty_x"]=res[f"{tag}_sampled_instant_10_500_uV_OTAref"]/res[f"{tag}_cont_10_500_uV_OTAref"]
    # fit Sth+K/f from 100Hz & 100kHz measured
    s100=float(interp_loglog(fx,psd,np.array([100.0]))[0]); s100k=float(interp_loglog(fx,psd,np.array([1e5]))[0])
    K=(s100-s100k)/(1/100-1/1e5); Sth=s100k-K/1e5
    res.update(dict(H0=H0,psd_100Hz_nV=math.sqrt(s100)*1e9,psd_fchop_nV=math.sqrt(float(interp_loglog(fx,psd,np.array([FCHOP]))[0]))*1e9,
                    K_V2=K,Sth_nVrtHz=math.sqrt(max(Sth,0))*1e9,flicker_corner_kHz=K/Sth/1e3 if Sth>0 else None,
                    ugb_MHz=None))
    # UGB from A
    for (f1,a1),(f2,a2) in zip(zip(fa,A),list(zip(fa,A))[1:]):
        if abs(a1)>=1>=abs(a2): res["ugb_MHz"]=float(f1*(f2/f1)**(math.log(abs(a1))/(math.log(abs(a1))-math.log(abs(a2))))/1e6); break
    # SC-pin referral = x4 voltage (noise gain 2 / signal gain 0.5); SNDR both conventions
    for k in list(res):
        if k.endswith("_OTAref") and "_uV_" in k:
            res[k.replace("OTAref","SCpinref")]=res[k]*4
    for sig,lab in [(0.201,"201mVpk"),(0.020,"20mVpk")]:
        for tag in ["unchopped","chopped"]:
            v=res[f"{tag}_sampled_instant_10_500_uV_OTAref"]*1e-6
            res[f"SNDR_{lab}_{tag}_sampled_OTAref_dB"]=20*math.log10(sig/math.sqrt(2)/v)
            res[f"SNDR_{lab}_{tag}_sampled_SCpinref_dB"]=res[f"SNDR_{lab}_{tag}_sampled_OTAref_dB"]-20*math.log10(4)
    return res

out={}
for name,(n,a,lab) in CASES.items():
    out[name]={"label":lab,**analyze(name,n,a)}
    r=out[name]
    print(f"{name}: unch cont {r['unchopped_cont_10_500_uV_OTAref']:.3f} samp {r['unchopped_sampled_instant_10_500_uV_OTAref']:.3f} | "
          f"chop cont {r['chopped_cont_10_500_uV_OTAref']:.3f} sampInst {r['chopped_sampled_instant_10_500_uV_OTAref']:.3f} sampAp {r['chopped_sampled_aperture534ns_10_500_uV_OTAref']:.3f} uV OTAref; "
          f"aliasx chop {r['chopped_alias_penalty_x']:.2f} unch {r['unchopped_alias_penalty_x']:.2f}; wideband chop {r['chopped_cont_wideband_10_60M_uV_OTAref']:.1f}uV")
json.dump(out,open(OUT/"results_noise_fold.json","w"),indent=1)
print("wrote results_noise_fold.json  Fchop=%.1fkHz Fs=%.1fkHz"%(FCHOP/1e3,FS/1e3))
