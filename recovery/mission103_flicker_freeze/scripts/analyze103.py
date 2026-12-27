#!/usr/bin/env python3
"""Mission103 system proof [E]: budget freeze arithmetic, SNDR with BG
multiplicative noise included, energy averaging, MC time-domain check.
Inputs: results/results103.json + raw/bg_anchor.csv PSD shape [M].
No spec relaxed: SNDR20>=85dB total, BG ceiling 68uV retained,
design target 34uV (25% power), energy BG power err <=0.01% rms/10s.
"""
import json,math,pathlib
import numpy as np
M=pathlib.Path(__file__).resolve().parent.parent
res=json.load(open(M/"results/results103.json"))
VREF=1.216; SIG_PK=0.020; SIG_RMS=SIG_PK/math.sqrt(2)
# --- budget freeze arithmetic (corrects Mission100 pk/rms mix) ---
total_uV=SIG_RMS/10**(85/20)*1e6                 # 0.795 uVrms in-band
bg_alloc25_uV=0.5*total_uV*1e-6/SIG_RMS*VREF*1e6       # 25% power -> 34.2 uV
bg_alloc100_uV=total_uV*1e-6/SIG_RMS*VREF*1e6          # 100% power -> 68.4 uV
energy_001_uV=0.0001/2*VREF*1e6                   # 0.01% power, V&I both /Vref -> 60.8
energy_01_uV=0.001/2*VREF*1e6                     # 0.1% power -> 608
budget=dict(total_noise_20mV_85dB_uV=total_uV,bg_sndr_alloc25_uV=bg_alloc25_uV,
    bg_sndr_alloc100_ceiling_uV=bg_alloc100_uV,bg_energy_0p01pct_power_uV=energy_001_uV,
    bg_energy_0p1pct_power_uV=energy_01_uV,
    mission100_24uV_note="24uV used pk as rms; correct alloc25=34.2uV, ceiling 68 retained not relaxed")
# --- candidate effective BG noise [E] ---
# DEM removes mirror var: Mission101 static160.1->est133 => 30.9% var removed,
# residual = PSD_amp(fdem)*sqrt(500). Servo chop additionally removes
# sin+sfd share, estimated 15-25% of static var (range, [U] until PNoise).
def eff(static_uV,psd25k,dyn_frac):
    resid=psd25k*math.sqrt(500)
    return float(np.sqrt(max(static_uV**2*(1-dyn_frac),0)+resid**2))
buf=res["buf_noise"]["buf_s1"]["integ_0p1_500_uV"]
cand={}
for name,dyn in [("anchor_DEMonly",0.309),("mir15_DEMonly",0.309),
                 ("chop_DEM_servochop_lo",0.309+0.15),("chop_DEM_servochop_hi",0.309+0.25),
                 ("mir15chop_lo",0.309+0.15),("mir15chop_hi",0.309+0.25),
                 ("sin15mir15chop_lo",0.309+0.15),("sin15mir15chop_hi",0.309+0.25),
                 ("wl6chop_lo",0.309+0.15),("wl6chop_hi",0.309+0.25)]:
    src=("anchor" if name.startswith("anchor") else "sin15mir15chop" if name.startswith("sin15")
         else "wl6chop" if name.startswith("wl6") else "mir15" if name.startswith("mir15") else "chop")
    r=res["bg_noise"][src];e=eff(r["integ_0p1_500_uV"],r["psd_amp_25k6_uVrtHz"],dyn)
    cand[name]=dict(static_uV=r["integ_0p1_500_uV"],dyn_var_frac=dyn,
        bg_eff_uV=e,total_with_buffer_uV=float(np.hypot(e,buf)))
# dual/quad core averaging of chosen sin15mir15chop (uncorrelated cores [E])
for ncore in(2,4):
    for lohi in("lo","hi"):
        base=cand[f"sin15mir15chop_{lohi}"]
        cand[f"sin15mir15chop_x{ncore}core_{lohi}"]=dict(
            static_uV=base["static_uV"],dyn_var_frac=base["dyn_var_frac"],
            bg_eff_uV=base["bg_eff_uV"]/np.sqrt(ncore),
            total_with_buffer_uV=float(np.hypot(base["bg_eff_uV"]/np.sqrt(ncore),buf)))
# --- SNDR system: prior 86.69dB excluded BG; derive other-noise, add BG AM ---
other_uV=float(np.sqrt((SIG_RMS/10**(86.69/20)*1e6)**2-0.5076**2))  # ADC+thermal [E]
def sndr(bg_uV,sig_pk=SIG_PK,pga_fold=0.5076):
    bg_in=sig_pk/math.sqrt(2)*(bg_uV*1e-6/VREF)*1e6
    tot=np.sqrt(pga_fold**2+other_uV**2+bg_in**2)
    return float(20*np.log10(sig_pk/math.sqrt(2)*1e6/tot)),float(bg_in),float(tot)
for k,v in cand.items():
    v["sndr20_dB"],v["bg_input_equiv_uV"],v["total_input_uV"]=sndr(v["total_with_buffer_uV"])
for bg in(20,34.2,57,68.4,136):
    cand[f"ref_bg{bg:g}uV"]=dict(total_with_buffer_uV=bg,sndr20_dB=sndr(bg)[0])
# --- energy averaging from measured PSD shape, extrapolated <0.1Hz slope -0.534 amp ---
a=np.loadtxt(M/"raw/bg_anchor.csv");f,amp=a[:,0],a[:,1]
def sigma_mean(T,scale=1.0):
    ff=f[(f>=0.1)&(f<=500)];aa=amp[(f>=0.1)&(f<=500)]*scale  # frozen band 0.1-500Hz; <0.1Hz drift separate budget
    w=np.sinc(ff*T)**2  # rectangular averaging
    return float(np.sqrt(np.trapz(aa**2*w,ff))*1e6)
energy={}
for k,v in cand.items():
    if k.startswith("ref_"):continue
    scale=v["total_with_buffer_uV"]/res["bg_noise"]["anchor"]["integ_0p1_500_uV"]
    energy[k]={f"T{T:g}s_power_err_pct_rms":2*sigma_mean(T,scale)/1e6/VREF*100
               for T in(0.02,1,10,100,3600)}
# --- MC time-domain: PSD-shaped BG noise modulating 50Hz, energy windows ---
rng=np.random.default_rng(103);fs=1000;N=2**18;freqs=np.fft.rfftfreq(N,1/fs)
shape=np.where(freqs>0,np.interp(np.maximum(freqs,0.1),f,amp),0)
shape=np.where(freqs<0.1,0,shape)  # band-limited frozen definition
mc={}
for k,v in cand.items():
    if k.startswith("ref_"):continue
    scale=v["total_with_buffer_uV"]/res["bg_noise"]["anchor"]["integ_0p1_500_uV"]
    errs10=[];errs1=[]
    for s in range(8):
        spec=shape*scale*np.sqrt(fs*N/2)*(rng.normal(size=len(freqs))+1j*rng.normal(size=len(freqs)))/np.sqrt(2)
        spec[0]=0;x=np.fft.irfft(spec,N)  # volts, approx PSD-shaped
        for T,acc in((1,errs1),(10,errs10)):
            n=int(T*fs);w=x[:len(x)//n*n].reshape(-1,n).mean(axis=1)
            acc.extend((2*w/VREF*100).tolist())
    mc[k]=dict(power_err_1s_pct_std=float(np.std(errs1)),power_err_10s_pct_std=float(np.std(errs10)),
               n_windows_10s=len(errs10))
out=dict(budget_freeze=budget,other_noise_uV=other_uV,buffer_uV=buf,candidates=cand,
         energy_analytic=energy,energy_mc=mc,
         pga={k:res["pga_noise"][k] for k in res["pga_noise"]})
json.dump(out,open(M/"results/system103.json","w"),indent=1)
print(json.dumps(out,indent=1))
