"""Injected-noise tran decks: equivalent OTA input noise source INSIDE chop loop.
ngspice-42 has no tran-noise (trnoise rejected, tested). Instead synthesize
Vnz PWL with PSD = measured inoise PSD (ss105 fnoicor=1 true bias), inserted
in series with input-pair gate g1 (after input chop switches, before pair),
so branch chop demodulates it exactly as OTA-internal noise. Devices are
noiseless in tran, so output sampled noise is attributable to injected source.
Vin=const=vcm (no signal), SC clocks + chop clocks as nom deck, Cl=3p.
Controls: chop frozen DC. Seeds 3 chop + 3 unchop (same noise seeds paired).
Duration 122.07us = 100 SC cycles; tran step 2ns max. Periodic rst disabled.
PWL dt=10ns (Nyq 50MHz), PSD capped by measured interp to 50MHz.
"""
import pathlib,re,math
import numpy as np
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission034_flicker_pex"
def read_raw(p):
    txt=p.read_text(errors='ignore')
    nv=int(re.search(r'No\. Variables: (\d+)',txt).group(1))
    nums=np.array([float(x) for x in re.findall(r'[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+',txt.split('Values:')[1])])
    return nums[:len(nums)//nv*nv].reshape(-1,nv)
rn=read_raw(BASE/"mission033_pm_flicker/raw/n_ss105_f1_biasmatch_noise.raw")
fx,psd=rn[:,0],rn[:,2]**2
def psd_at(f):
    s=np.exp(np.interp(np.log(np.maximum(f,10)),np.log(fx),np.log(psd)))
    s100=float(np.exp(np.interp(np.log(100),np.log(fx),np.log(psd))))
    s100k=float(np.exp(np.interp(np.log(1e5),np.log(fx),np.log(psd))))
    K=(s100-s100k)/(1/100-1/1e5); Sth=s100k-K/1e5
    fit=Sth+K/np.maximum(f,1.0)
    # cap HF input-referral rise: injection PSD <= fit + (15nV)^2 floor allowance
    return np.where(f<10,fit,np.minimum(s,fit+(15e-9)**2))
dt=10e-9; N=2**15; T=N*dt  # 327.68us synthesis, deck uses first 244.14us
freqs=np.fft.rfftfreq(N,dt); S=psd_at(freqs); S[0]=0
src=(BASE/"mission033_pm_flicker/decks/tran_cl3_ss105.spice").read_text()
# extend chop PWLs: they end 14648ns; replace with periodic PULSE equivalents
# chop: high 0..1162.7ns of 2441.406 period (approx from PWL), chop_b complement delayed
# Use PULSE(v1 v2 td tr tf pw per)
def sub_line(t, name, newline):
    return re.sub(rf"^{name} .*$", newline, t, count=1, flags=re.M)
for seed in [1,2,3]:
    rng=np.random.default_rng(7700+seed)
    X=np.sqrt(S*N/(4*dt))*(rng.standard_normal(len(freqs))+1j*rng.standard_normal(len(freqs)))
    X[0]=0; nz=np.fft.irfft(X,N)
    print(f"seed{seed} injected rms={nz.std()*1e6:.1f}uV (wideband to 50MHz)")
    # PWL points every 10ns to 250us
    npts=int(130e-6/dt)
    pwl=" ".join(f"{i*dt*1e9:.0f}n {nz[i]:.6e}" for i in range(npts))
    for mode in ["chop","unchop"]:
        name=f"inj_{mode}_s{seed}"
        t=src
        # Vin const; disable periodic rst (29.2969u in D deck) for long noise run
        t=sub_line(t,"Vin","Vin vin 0 1.65")
        t=sub_line(t,"Vrst","Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n 1)")
        # chop clocks as pulses (period 2441.406ns)
        if mode=="chop":
            t=sub_line(t,"Vchop","Vchop chop 0 PULSE(0 3.0 0 30n 30n 1162.7n 2441.406n)")
            t=sub_line(t,"Vchopb","Vchopb chop_b 0 PULSE(0 3.0 1224.7n 30n 30n 1158.7n 2441.406n)")
            t=sub_line(t,"Vchbr","Vchbr chbr 0 PULSE(0 1.6 0 2n 2n 1239.2n 2441.406n)")
            t=sub_line(t,"Vchbrb","Vchbrb chbr_b 0 PULSE(0 1.6 1248.2n 2n 2n 1193.2n 2441.406n)")
        else:
            t=sub_line(t,"Vchop","Vchop chop 0 3.0"); t=sub_line(t,"Vchopb","Vchopb chop_b 0 0")
            t=sub_line(t,"Vchbr","Vchbr chbr 0 1.6"); t=sub_line(t,"Vchbrb","Vchbrb chbr_b 0 0")
        # insert noise source in series with g1 inside ota_chop: rename pair gate node
        assert "Xmp1 nd1a g1 nt nt" in t
        t=t.replace("Xmp1 nd1a g1 nt nt","Xmp1 nd1a g1x nt nt",1)
        # Vnz defined at top level can't reach subckt node; put PWL source inside subckt
        t=t.replace(".ends ota_chop",f"Vnz g1x g1 PWL({pwl})\n.ends ota_chop",1)
        # tran: 244.1406us, 1ns
        t=re.sub(r"^\.tran .*$",".tran 2n 122.0703u 0 2n uic",t,flags=re.M)
        t=re.sub(r"write \S+.*",f"write {OUT}/raw/{name}.raw v(out) v(n1)",t)
        (OUT/f"decks/{name}.spice").write_text(t)
        print("wrote",name)
