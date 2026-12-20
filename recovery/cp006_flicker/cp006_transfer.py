#!/usr/bin/env python3
"""CP006 transfer derivation checks + ND budget + behavioural SNDR
prediction (ESTIMATE) for flicker variants. Imports CP004 simulate()
read-only; CP005 Hdx/alias data read-only. Writes cp006_transfer_results.json.
Run after cp006_spice.py:  python3 cp006_transfer.py
"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'cp004_adc'))
import cp004_adc as C4

FS = 819200.0
spice = json.load(open(os.path.join(HERE, 'cp006_spice_results.json')))
cp005 = json.load(open(os.path.join(HERE, '..', 'cp005_adc', 'cp005_results.json')))
OUT = {}

# ---- 1. SC charge-conservation derivation (numeric check) ----
# vcm=0 ref. phi1 end: nb1=0 (Cs top=vin, Cd top=vdac), n1=e1.
# phi2 end: Cs/Cd tops=0, nb1=n1=e2. Charge on nb1 plates + Cf left
# plate conserved through phi2 connection.
# Q1 = Cs(0-vin)+Cd(0-vdac)+Cf(e1-out_old)
# Q2 = Cs(e2-0)+Cd(e2-0)+Cf(e2-out_new);  Q1=Q2 =>
# dx = out_new-out_old = [Cs*vin+Cd*vdac+(Cs+Cd+Cf)*e2-Cf*e1]/Cf
# (sign of vin term is topology convention; behavioural a1>0 absorbs it)
def dx_charge(Cs, Cd, Cf, vin, vdac, e1, e2, out_old=0.3):
    Q1 = Cs*(0-vin) + Cd*(0-vdac) + Cf*(e1-out_old)
    # solve Q2=Q1 for out_new
    out_new = e2 - (Q1 - (Cs+Cd)*e2)/Cf
    return out_new - out_old
rng = np.random.default_rng(1)
errs = []
for _ in range(1000):
    Cs, Cd, Cf = rng.uniform(0.1, 5, 3)
    vin, vdac, e1, e2 = rng.normal(0, 0.1, 4)
    dx = dx_charge(Cs, Cd, Cf, vin, vdac, e1, e2)
    formula = (Cs*vin + Cd*vdac + (Cs+Cd+Cf)*e2 - Cf*e1)/Cf
    errs.append(abs(dx-formula))
OUT['charge_conservation'] = dict(
    max_err=float(max(errs)),
    int1_NG=(2+2+4)/4, int1_slow_H=(2+2)/4, int1_input_ref_factor=((2+2)/4)/0.5,
    int2_NG=(0.25+0.25+1)/1, int2_slow_H=(0.25+0.25)/1,
    note='dx = a*vin + b*vdac + NG*e2 - e1; slow e1=e2=e => (NG-1)*e; '
         'Int1 (NG-1)/a1 = 2.0 input-referred; Int2 H=0.5 at dx2')
print(OUT['charge_conservation'])

# ---- 2. CP004 flicker normalisation fraction (replica) ----
# CP004: 1/f sequence length N=65536 at fs, RMS-normalised, DC zeroed.
# In-band (25-500 Hz) RMS fraction of total:
N = 65536
f = np.fft.rfftfreq(N, 1/FS)
psd = np.zeros_like(f); psd[1:] = 1.0/f[1:]
frac_var = psd[(f >= 25) & (f <= 500)].sum()/psd.sum()
OUT['cp004_flicker_norm'] = dict(inband_var_frac=float(frac_var),
                                 inband_rms_frac=float(np.sqrt(frac_var)),
                                 cp005_claimed=0.537)
print(OUT['cp004_flicker_norm'])
# ef=0.95 variant of the same definition
psd95 = np.zeros_like(f); psd95[1:] = 1.0/f[1:]**0.95
OUT['cp004_flicker_norm']['inband_rms_frac_ef095'] = float(
    np.sqrt(psd95[(f >= 25) & (f <= 500)].sum()/psd95.sum()))

# ---- 3. Flicker alias contribution via CP005 Hdx ----
# In-band ND^2 = (1/a1^2) * int_25^500 sum_k |H(f+k fs)|^2 S_e(f+k fs) df
# S_e = K/f^ef (base tt fit). H from alias10k rows (k=0..20, f0=10k)
# for k>=1 (f0 dependence negligible for flicker PSD), H=1 for k=0.
base = spice['ota']['base_typical']
K, ef = base['K'], base['ef_fit']
rows = cp005['alias10k_int1']['rows']  # [freq, H, fitresid]
alias_psd = 0.0
for freq, H, _ in rows[1:]:
    alias_psd += H**2 * K/freq**ef
nd_alias = math.sqrt(alias_psd*475)/0.5*1e6  # uV, approx flat over band
OUT['flicker_alias'] = dict(nd_alias_uv=float(nd_alias),
                            nd_direct_uv=base['flicker_nd_uv'],
                            alias_var_frac=float((nd_alias/base['flicker_nd_uv'])**2))
print(OUT['flicker_alias'])

# ---- 4. Int2 flicker shaping (analytic + behavioural injection) ----
# Y/N2 in-band ~ jwT/(a1*a2), dx2 noise = H2*e2, H2=0.5.
# ND2^2 = int_25^500 S_e(f) * H2^2 * (2pi f/(fs*a1*a2))^2 df
fg = np.linspace(25, 500, 2000)
Se = K/fg**ef
nd2 = math.sqrt(np.trapz(Se*(0.5*2*np.pi*fg/(FS*0.125))**2, fg))*1e6
OUT['int2_flicker'] = dict(nd2_uv=float(nd2),
                           transfer_225hz=float(0.5*2*np.pi*225/(FS*0.125)),
                           cp005_claimed_suppression=0.0035)
print(OUT['int2_flicker'])

# behavioural: inject flicker sequence at dx2 in a replica loop,
# compare output in-band ND vs analytic (no signal, no other noise,
# quantiser present; dither off). Uses CP003 CIC/droop via C4.C3.
def loop_dx2_flicker(flicker_rms_uv, M=8, seed=7, amp_mv=201.0):
    """Replica of cp004 equations, flicker added to dx2 only.
    flicker_rms_uv is record-normalised RMS of e2 sequence (uV);
    dx2 increment noise = 0.5*e2."""
    r = np.random.default_rng(seed)
    Nn = 65536
    w = r.standard_normal((Nn, M))
    F = np.fft.rfft(w, axis=0); fr = np.fft.rfftfreq(Nn, 1/FS); fr[0] = fr[1]
    F = F/np.sqrt(fr)[:, None]; F[0] = 0
    fl = np.fft.irfft(F, Nn, axis=0); fl = fl/fl.std(axis=0, keepdims=True)
    n = np.arange(Nn)
    sig = amp_mv*np.sin(2*np.pi*225*n/FS)/400.0
    a1 = b1 = 0.5; a2 = b2 = 0.25
    x1 = np.zeros(M); x2 = np.zeros(M); y = np.ones(M)
    bits = np.empty((Nn, M))
    e2 = (flicker_rms_uv/1000.0/400.0)*fl  # normalised FS units
    for nn in range(Nn):
        dx1 = a1*sig[nn] - b1*y
        dx2 = a2*x1 - b2*y + 0.5*e2[nn]
        x1 = x1 + dx1; x2 = x2 + dx2
        y = np.where(x2 > 0, 1.0, -1.0)
        bits[nn] = y
    pr = C4.C3.processed_sndr(bits, 225.0)
    m = C4.metrics(pr['dro'], 225.0, amp_mv)
    return dict(sndr_med=float(np.median(m['sndr'])),
                nd_rms_uv=float(np.median(m['nd_rms_uv'])))
# e2 record RMS equivalent of base OTA: inband_en/0.537
e2_rms = base['inband_en_uv']/OUT['cp004_flicker_norm']['inband_rms_frac']
OUT['int2_flicker']['behavioural_base_e2'] = loop_dx2_flicker(e2_rms)
OUT['int2_flicker']['behavioural_no_flicker'] = loop_dx2_flicker(0.0)
OUT['int2_flicker']['e2_record_rms_uv'] = float(e2_rms)
print(OUT['int2_flicker'])

# ---- 5. ND budget + analytic SNDR for every OTA variant ----
# white ND: CP005 alias-summed 2.72 uV at ew=15.67, scaled by ew ratio
# (Hdx shape assumed unchanged; flagged where follower BW < 15 MHz).
ND_KTC = 64*math.sqrt(1000/FS)      # 2.24 uV
ND_RESID = 0.566
def sndr_db(nd_uv, amp_mv):
    return 20*math.log10(amp_mv/math.sqrt(2)*1000/nd_uv)
budget = {}
for name, v in spice['ota'].items():
    nd_w = 2.72*v['ew_nv']/15.67
    nd_f = v['flicker_nd_uv']
    nd = math.sqrt(nd_w**2 + nd_f**2 + ND_KTC**2 + ND_RESID**2)
    budget[name] = dict(nd_white_uv=nd_w, nd_flicker_uv=nd_f, nd_total_uv=nd,
                        sndr_201_db=sndr_db(nd, 201), sndr_20_db=sndr_db(nd, 20),
                        ew_nv=v['ew_nv'], power_mw=v['power_mw'],
                        area_um2=v['ota_gate_area_um2'],
                        bw_mhz=v['follower_bw_hz']/1e6)
OUT['nd_budget'] = budget
OUT['nd_required_85db_uv'] = float(201/math.sqrt(2)*1000/10**(85/20))
for k in sorted(budget, key=lambda k: -budget[k]['sndr_201_db']):
    b = budget[k]
    print(f"{k:32s} flickND={b['nd_flicker_uv']:6.2f} whiteND={b['nd_white_uv']:5.2f} "
          f"ND={b['nd_total_uv']:6.2f}uV SNDR201={b['sndr_201_db']:6.2f} "
          f"SNDR20={b['sndr_20_db']:6.2f} P={b['power_mw']:.3f}mW area={b['area_um2']:.0f}um2")

# ---- 6. Behavioural SNDR (CP004 harness, M=32, paired seed) ----
# flicker_rms_uv (record-normalised) = flickND / inband_rms_frac
# white_noise_uv/sample = sqrt((77.9*ew/15.67)^2 + 64^2)  [CP005 equiv]
frac = OUT['cp004_flicker_norm']['inband_rms_frac']
sel = ['base_typical', 'base_ss', 'base_typical_T125',
       'base_typical_fnoicor1', 'foldWL2_typical', 'foldWL4_typical',
       'foldWL4_ss', 'foldWL4_typical_fnoicor1', 'inW2foldWL4_typical',
       'inW4foldWL4_typical', 'inW4_typical', 'base_ib24', 'base_ib6']
pred = {}
for name in sel:
    v = spice['ota'][name]
    white_uv = math.hypot(77.9*v['ew_nv']/15.67, 64.0)
    flick_uv = v['flicker_nd_uv']/frac
    for amp in (201.0, 20.0):
        row = C4.compute_row(name, 'cp006_predict', tone_hz=225.0,
                             amp_mv=amp, M=32, seed=20261224,
                             white_noise_uv=white_uv,
                             flicker_rms_uv=flick_uv)
        s = row['sndr']
        pred[f'{name}_{int(amp)}mV'] = dict(
            sndr_med=s['med'], sndr_min=s['min'], pass85=s['pass85'],
            white_uv=white_uv, flicker_rms_uv=flick_uv,
            nd_rms_uv=row['nd_rms_uv']['med'])
        print(name, int(amp), pred[f'{name}_{int(amp)}mV'], flush=True)
OUT['predict'] = pred
json.dump(OUT, open(os.path.join(HERE, 'cp006_transfer_results.json'), 'w'), indent=1)
print('done')
