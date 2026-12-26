#!/usr/bin/env python3
"""Mission089 post-analysis [E]: full-spectrum LPF residual from measured tran
ripple (k1-7 harmonic bound in run089 underestimates chop-edge spikes), plus
gain-recentre arithmetic. Reads raw/ tran files, amends results089.json."""
import json, math, pathlib
import numpy as np
M = pathlib.Path(__file__).parent.parent
def parse_raw(path):
    lines = path.read_text(errors="ignore").splitlines(); vars_=[]; i=0
    while i < len(lines):
        if lines[i].startswith("Variables:"):
            i+=1
            while i < len(lines) and not lines[i].startswith("Values:"):
                p=lines[i].split()
                if len(p)>=2: vars_.append(p[1])
                i+=1
            break
        i+=1
    vals=[]; i+=1; row=[]
    for ln in lines[i:]:
        p=ln.split()
        if not p: continue
        try: nums=[float(x) for x in p]
        except Exception: continue
        row = nums[1:] if len(row)==0 and len(nums)>=2 else row+nums
        if len(row)>=len(vars_): vals.append(row[:len(vars_)]); row=[]
    a=np.array(vals); return {v:a[:,j] for j,v in enumerate(vars_)}

CANDS=["boost09_w075","boost09_w10","boost05_w15"]
CORNERS=["ss105","ssm40","tt27","ffm40"]
out={}
for cand in CANDS:
    per={}
    for corner in CORNERS:
        dd=parse_raw(M/f"raw/pga_{cand}_{corner}_dcp20.raw")
        t,v=dd["time"],dd["v(out)"]
        m=t>=19.53125e-6
        tu=np.linspace(19.53125e-6,24.4140625e-6,8192,endpoint=False)
        vu=np.interp(tu,t,v); mean=vu.mean(); x=vu-mean
        X=np.fft.rfft(x); freqs=np.fft.rfftfreq(len(x),d=tu[1]-tu[0])
        # energy fraction in chop harmonics k<=7 (bins 2,4,..14)
        e_tot=float(np.sum(np.abs(X[1:])**2)); e_k7=float(np.sum(np.abs(X[2:15:2])**2))
        entry=dict(ripple_pp_mV=round(float((vu.max()-vu.min())*1e3),2),
            ripple_rms_mV=round(float(np.sqrt(np.mean(x**2))*1e3),3),
            ripple_p1_p99_mV=round(float((np.percentile(vu,99)-np.percentile(vu,1))*1e3),2),
            harm_k1_7_energy_frac=round(e_k7/e_tot,3),
            raw_dt_median_ns=round(float(np.median(np.diff(t[m]))*1e9),3), lpf={})
        for fc in (1000,2000,5000,10000):
            s=1j*freqs/fc
            for name,H in (("1pole",1/(1+s)),("2pole",1/(1+math.sqrt(2)*s+s**2))):
                y=np.fft.irfft(X*H,len(x))
                entry["lpf"][f"fc{fc//1000}k_{name}"]=dict(
                    resid_pp_mV=round(float((y.max()-y.min())*1e3),4),
                    resid_inref_uVpp=round(float((y.max()-y.min())*1e6/8),1),
                    resid_rms_uV_inref=round(float(np.sqrt(np.mean(y**2))*1e6/8),2))
        per[corner]=entry
    out[cand]=per
    print(cand, json.dumps(per,indent=1))

res=json.load(open(M/"results/results089.json"))
res["ripple_fullspectrum_E"]=dict(per_cand_corner=out,
  note="[E] complex Butterworth H(f) applied to full DFT of measured last-2-period "
       "ripple (dv=+20mV); supersedes k1-7-only bound in ripple_lpf_canceller_E, "
       "which misses chop-edge spike harmonics. Interpolation from variable-step "
       "tran (median dt in data); >~50MHz content indicative only. LPF phase/"
       "settling/SC-ADC kickback interaction NOT_RUN [U].")
# gain recentre arithmetic [E]
rec={}
for cand,g in res["gain_cal_E"].items():
    shift=g["correction_needed_pct"]["tt27"]  # design recentre by tt correction
    resid={c:round(((1+e/100)*(1+shift/100)-1)*100,3) for c,e in g["gain_err_pct"].items()}
    rec[cand]=dict(recentre_shift_pct=shift, residual_err_pct_if_shift_applies_equally=resid,
        max_abs_residual_pct=max(abs(v) for v in resid.values()),
        note="[E] hypothesis only: resistor-ratio recentre assumed to shift all corners "
             "equally; noise/ripple/asym change NOT_RUN, needs re-sim before any gate claim. "
             "Pre-registered uncalibrated gate verdict unchanged (FAIL).")
res["gain_recentre_E"]=rec
print("RECENTRE",json.dumps(rec,indent=1))
json.dump(res,open(M/"results/results089.json","w"),indent=1)
print("amended results089.json")
