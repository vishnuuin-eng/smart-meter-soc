#!/usr/bin/env python3
import json, math, os
import numpy as np
BASE=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission065_papers")
rng=np.random.default_rng(65); out={}

# Danesh CbM: load + known stimulus through unknown gain/phase channel, lock-in estimate
# Current ch: load 100A pk equiv shunt 140uohm ->14mVpk; stimulus 16mA pk ->2.24uVpk (138dB ratio)
# Scaled to AFE input volts. Stimulus freq offset from 50Hz (Danesh: freq/phase adapted, near 50/60)
for f_stim,T in [(50,1),(50,10),(47,10),(53,10),(47,2)]:
    fs=819200; t=np.arange(0,T,1/8192)  # decimated rate model
    gain_true=1.005; phase_true=np.deg2rad(0.2)
    load=14e-3*np.sin(2*np.pi*50*t)
    stim=2.24e-6*np.sin(2*np.pi*f_stim*t)
    y=gain_true*(14e-3*np.sin(2*np.pi*50*t+phase_true)+2.24e-6*np.sin(2*np.pi*f_stim*t+phase_true))
    y+=rng.normal(0,0.8e-6,len(t))  # ~noise budget rms
    # lock-in at f_stim (known stimulus phasor)
    ref=np.exp(-1j*2*np.pi*f_stim*t)
    est=2*np.mean(y*ref)/2.24e-6  # complex gain estimate (sin -> -j factor cancels in ratio approx magnitude)
    out[f"cbm_f{f_stim}_T{T}"]=dict(gain_est_abs=float(abs(est)),gain_true=gain_true,
        gain_err_pct=float((abs(est)-gain_true)/gain_true*100))
# Voltage ch: 230V/1000=230mV load, stimulus 150mVpk at divider bottom? Danesh 150mVpk stimulus, 127dB DR stated
out["danesh_dr_check"]=dict(I_ratio_dB=float(20*np.log10(100/0.016)),V_ratio_dB=float(20*np.log10(230/0.00015)))
# SC V-to-I: I=C*V*f, Danesh 7pF x2, 2MHz, 15uA -> V = I/(2*C*f)? each cap alternate
out["sc_vi"]=dict(V_for_15uA_2x7pF_2MHz=float(15e-6/(2*7e-12*2e6)),
                  I_our_2pF_819k_1V_uA=float(2e-12*819200*1*1e6),
                  C_for_15uA_819k_1p2V_pF=float(15e-6/(819200*1.2)*1e12))
# Ge single-trim: fit existing BG061 TC data (final_op_donly if present else tc_final)
for fn in ["final_op_donly.json","tc_final.json"]:
    p=os.path.expanduser(f"~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission061_bg/results/{fn}")
    if os.path.exists(p):
        data=json.load(open(p)); break
rows={}
for r in data:
    if "v(vref)" in r and "corner" in r:
        rows.setdefault(r["corner"],[]).append((r["temp"],r["v(vref)"]))
trim={}
for c,pts in rows.items():
    pts=sorted(set(pts)); T=np.array([x[0] for x in pts],float); V=np.array([x[1] for x in pts])
    # single PTAT trim at 25C: subtract k*(T+273.15) chosen to hit 1.216 at 25 (approx Ge PTAT trim)
    v25=np.interp(25,T,V); k=(v25-1.216)/298.15
    Vt=V-k*(T+273.15)
    # curvature: quadratic fit residual after linear
    cf=np.polyfit(T,V,2)
    trim[c]=dict(pts=pts,v25=float(v25),after_ptat_trim_max_err_mV=float(np.max(np.abs(Vt-1.216))*1e3),
        after_trim_box_ppmK=float((Vt.max()-Vt.min())/1.216/(T.max()-T.min())*1e6),
        quad_coeff_uV_K2=float(cf[0]*1e6),curvature_span_mV=float((np.polyval(cf,T).max()-np.polyval(cf,[T.min(),T.max()]).max())*1e3) if len(T)>2 else None)
out["ge_single_trim_on_bg061"]=trim
# Ge notch behavioral: synchronous averaging opposite chop phases, ripple square wave
for mismatch in [0,0.01,0.05]:
    # sample ripple +A at phi1, -A*(1+mismatch) at phi2, average
    A=0.5e-3; resid=(A-A*(1+mismatch))/2
    out[f"notch_ideal_mismatch{mismatch}"]=dict(residual_uV=float(resid*1e6),atten_dB=float(20*np.log10(abs(resid)/A)) if resid else None)
# Area/power update estimate for mux+CGA (064 option6 249926) with Wang/Ge/Danesh additions
out["area_update_est"]=dict(option6_064=249926,cms_switches_caps_est=3000,pq_classAB_buffer_est=15000,
    bg_notch_inloop_est=5000,cbm_stimulus_driver_est=40000,total_with_cbm=249926+3000+15000+5000+40000,
    total_without_cbm=249926+3000+15000+5000,keepout=330000)
json.dump(out,open(f"{BASE}/results/analysis065.json","w"),indent=1)
print(json.dumps(out,indent=1))
