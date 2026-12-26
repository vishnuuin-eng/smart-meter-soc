#!/usr/bin/env python3
"""Mission094-C Int2 freeze: behavioural quantizer-imperfection injection.
Physical loop (MOD2_RESULTS / sd_mod2.spice): fs=819.2k, DAC +-400mV,
 x1 += 0.5*(u - 0.4*y)          [a1=b1=0.5, Cs1=Cd1=2p Cf1=4p]
 x2s += 0.25*k*(x1_prev - 0.4*y) [a2=b2=0.25k state scaling; k=1 is as-built
                                  Cs2=Cd2=0.25p Cf2=1p]
 y = sign(x2s_prev - Vos - n_dec)   comparator threshold imperfections in
                                  VOLTS at comparator input (unscaled)
 kick: after decision, x2s += kick_sign*y*kick_V (state perturbation, volts)
SNDR500: Hann FFT 262144, coherent 53.125Hz, band 1-500Hz (086 method).
Also swing/step stats, DC density, analytic 093-style referral for contrast.
Labels: [E] model. No transistor noise here; sigmas from mission093 [M]."""
import json, math, pathlib
import numpy as np
OUT = pathlib.Path(__file__).parent.parent
FS = 819200.0; N = 327680; NFFT = 262144; DISC = N - NFFT; BIN = 17
FIN = BIN * FS / NFFT

def run(amp, k=1.0, vos=0.0, sig_n=0.0, kick=0.0, kick_mode="opp",
        seed=11, dc=None, collect=False):
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, sig_n, N) if sig_n > 0 else np.zeros(N)
    if dc is not None:
        u = np.full(N, dc)
    else:
        u = amp * np.sin(2 * math.pi * FIN * np.arange(N) / FS)
    x1 = x2 = 0.0; bits = np.empty(N)
    x1s = np.empty(N); x2s = np.empty(N); steps = np.empty(N)
    for i in range(N):
        y = 1.0 if (x2 - vos - noise[i]) >= 0 else -1.0
        x1p = x1
        x1 += 0.5 * (u[i] - 0.4 * y)
        dx2 = 0.25 * k * (x1p - 0.4 * y)
        x2 += dx2
        if kick:
            s = -y if kick_mode == "opp" else y
            x2 += s * kick
        bits[i] = y; x1s[i] = x1; x2s[i] = x2; steps[i] = dx2
    r = {}
    if dc is not None:
        r["density_y_pos"] = float(np.mean(bits[DISC:] > 0))
        r["expect_density"] = 0.5 + dc / 0.8  # y=+1 frac: mean(0.4y)=u -> frac=0.5+u/0.8
    else:
        Y = np.fft.rfft(bits[DISC:] * np.hanning(NFFT)); p = np.abs(Y) ** 2
        df = FS / NFFT; band = int(500 / df)
        fund = p[BIN-1:BIN+2].sum(); nz = p[1:band+1].sum() - fund
        r["sndr500_dB"] = round(float(10 * math.log10(fund / nz)), 2)
    a2 = np.abs(x2s[DISC:]); a1 = np.abs(x1s[DISC:])
    r.update(x2_rms_mV=round(float(np.sqrt(np.mean(x2s[DISC:]**2))*1e3), 1),
             x2_p50abs_mV=round(float(np.percentile(a2, 50))*1e3, 1),
             x2_p99abs_mV=round(float(np.percentile(a2, 99))*1e3, 1),
             x2_maxabs_mV=round(float(a2.max())*1e3, 1),
             x2_mean_mV=round(float(np.mean(x2s[DISC:]))*1e3, 2),
             x1_maxabs_mV=round(float(a1.max())*1e3, 1),
             step2_p99abs_mV=round(float(np.percentile(np.abs(steps[DISC:]), 99))*1e3, 1),
             step2_maxabs_mV=round(float(np.abs(steps[DISC:]).max())*1e3, 1),
             frac_absx2_gt50mV=round(float(np.mean(a2 > 0.050)), 4),
             frac_absx2_gt25mV=round(float(np.mean(a2 > 0.025)), 4))
    return r

R = {"loop": "x1+=0.5(u-0.4y); x2+=0.25k(x1prev-0.4y); y=sign(x2-Vos-n)",
     "fs_Hz": FS, "fin_Hz": FIN, "cases": {}}
C = R["cases"]
# swing vs k and amplitude (20mV PGAx8 -> 160mV ADC pk; 201mV direct; 320mV max lin)
for amp, tag in ((0.160, "amp160_PGAx8_20mV"), (0.201, "amp201"), (0.320, "amp320")):
    for k in (0.0625, 0.125, 0.25, 0.5, 1.0, 2.0):
        C[f"swing_{tag}_k{k}"] = run(amp, k=k)
        print(f"swing_{tag}_k{k}", C[f"swing_{tag}_k{k}"], flush=True)
# imperfection injection at amp160 (SNDR20 condition) and amp201
IMP = {
 "ideal": {},
 "vos_1sig_0.71mV": dict(vos=0.00071),
 "vos_3sig_2.12mV": dict(vos=0.00212),
 "vos_10mV_stress": dict(vos=0.010),
 "noise_27uV": dict(sig_n=27e-6),
 "noise_100uV_stress": dict(sig_n=100e-6),
 "noise_600uV_stress": dict(sig_n=600e-6),
 "kick_0.176mV_opp": dict(kick=0.000176),
 "kick_1mV_opp_stress": dict(kick=0.001),
 "all_3sig": dict(vos=0.00212, sig_n=27e-6, kick=0.000176),
}
for amp, tag in ((0.160, "amp160"), (0.201, "amp201")):
    for k in (0.0625, 0.125, 0.25, 0.5, 1.0):
        for name, kw in IMP.items():
            vals = [run(amp, k=k, seed=s, **kw) for s in (11, 22, 33)]
            med = float(np.median([v["sndr500_dB"] for v in vals]))
            C[f"imp_{tag}_k{k}_{name}"] = dict(
                sndr_median_dB=med, sndr_seeds=[v["sndr500_dB"] for v in vals],
                x2_maxabs_mV=vals[0]["x2_maxabs_mV"], x2_mean_mV=vals[0]["x2_mean_mV"])
            print(f"imp_{tag}_k{k}_{name}", med, flush=True)
# DC density error with offset/kick (energy-accuracy view), k sweep
for dc in (0.0, 0.1, 0.2, 0.32):
    for k in (0.125, 0.25, 1.0):
        for name, kw in (("ideal", {}), ("vos3sig", dict(vos=0.00212)),
                         ("all3sig", dict(vos=0.00212, sig_n=27e-6, kick=0.000176))):
            r = run(0, k=k, dc=dc, **kw)
            r["density_err_ppm_of_FS"] = round((r["density_y_pos"] - r["expect_density"]) * 1e6, 1)
            C[f"dc{dc}_k{k}_{name}"] = r
            print(f"dc{dc}_k{k}_{name}", r["density_y_pos"], r["density_err_ppm_of_FS"], flush=True)
# analytic contrast: 093 unshaped referral vs shaped quantizer-noise estimate
sig = 27e-6
R["analytic"] = {
 "093_unshaped_uV_at_meter_Gint4_16_64": [round(sig/(8*g)*1e6, 3) for g in (4, 16, 64)],
 "note_093": "treats per-decision sigma as unshaped in-band input noise: no OSR, no NTF",
 "osr_only_uV_at_ADC": round(sig*math.sqrt(2*500/FS)*1e6, 4),
 "ntf_shaped_factor_rms_approx": (2*math.pi*500/FS)**2 * math.sqrt(2*500/(5*FS)),
 "budget_total_uV_SNDR20_85dB": round(0.020/math.sqrt(2)/10**(85/20)*1e6, 3),
 "system093_uV_f1_ktc2": 0.654,
}
json.dump(R, open(OUT/"results/behav094.json", "w"), indent=1)
print("DONE", R["analytic"])
