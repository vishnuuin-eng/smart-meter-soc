#!/usr/bin/env python3
"""Independent verification (NOT solver): identical-condition ngspice
A/B/C/F2/F5, CP008 compare_abc matrix + declared stress rows.
Optimizer/model does not certify; this fresh matrix decides.
A/B bias-ref fingerization restored to original decks (A 10x1, B 10x4)."""
import json, math, os, sys, time, statistics, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from harness import (GEOM, as_dict, sc_eval, noise_eval, ac_eval, follower_eval,
                     hdr, circuit, prints, NGSPICE, DECKS, ROOT, gate_area)

C = as_dict(GEOM['C'])
VARIANTS = {
 'A': {**as_dict(GEOM['A']), 'Wref_finger': 10.},
 'B': {**as_dict(GEOM['B']), 'Wref_finger': 10.},
 'C': C,
 'F2': {**C, 'Wmsrc': 30., 'Wmcasc': 120.},
 'F5': {**C, 'Wmsrc': 30., 'Wmcasc': 120., 'Rnb_k': 140.},
}
OUT = {'variants': {k: dict(geom=v, gate_area_um2=gate_area(v))
                    for k, v in VARIANTS.items()}}

# noise matrix
OUT['noise'] = {}
for v, g in VARIANTS.items():
    for corner in ('typical', 'ss', 'ff'):
        for fc in (0, 1):
            n = f"{v}_{corner}_fnoicor{fc}"
            OUT['noise'][n] = noise_eval(f'ver_{n}', g, corner, fnoicor=fc)
    for temp in (-40, 85, 125):
        n = f"{v}_typical_T{temp}"
        OUT['noise'][n] = noise_eval(f'ver_{n}', g, 'typical', temp=temp)
    for vdd in (3.0, 3.6):
        n = f"{v}_typical_V{vdd}"
        OUT['noise'][n] = noise_eval(f'ver_{n}', g, 'typical', vdd=vdd)
    r = OUT['noise'][f'{v}_typical_fnoicor0']
    print(v, 'noise tt ew', round(r['ew_nv'], 2), 'flickND', round(r['flicker_nd_uv'], 3),
          'P', round(r['power_mw'], 4), 'na-nd1 ss',
          round(OUT['noise'][f'{v}_ss_fnoicor0']['na_minus_nd1_mv']), flush=True)
json.dump(OUT, open(os.path.join(ROOT, 'verify_results.json'), 'w'), indent=1)

# ND budget (CP008 formulas)
FS = 819200.0; ND_KTC = 64 * math.sqrt(1000 / FS); ND_RESID = 0.566
OUT['nd_budget'] = {}
for name, v in OUT['noise'].items():
    nd_w = 2.72 * v['ew_nv'] / 15.67
    nd = math.sqrt(nd_w**2 + v['flicker_nd_uv']**2 + ND_KTC**2 + ND_RESID**2)
    OUT['nd_budget'][name] = dict(
        nd_total_uv=nd,
        sndr_201_analytic_db=20 * math.log10(201 / math.sqrt(2) * 1000 / nd),
        sndr_20_analytic_db=20 * math.log10(20 / math.sqrt(2) * 1000 / nd))

# AC matrix
OUT['ac'] = {}
for v, g in VARIANTS.items():
    for corner in ('typical', 'ss', 'ff'):
        OUT['ac'][f'{v}_{corner}'] = ac_eval(f'ver_ac_{v}_{corner}', g, corner)
    for temp in (-40, 125):
        OUT['ac'][f'{v}_typical_T{temp}'] = ac_eval(f'ver_ac_{v}_typical_T{temp}', g, 'typical', temp=temp)
    for vdd in (3.0, 3.6):
        OUT['ac'][f'{v}_typical_V{vdd}'] = ac_eval(f'ver_ac_{v}_typical_V{vdd}', g, 'typical', vdd=vdd)
    print(v, 'AC PM tt/ss/ff', [round(OUT['ac'][f'{v}_{c}']['pm_deg'], 1) for c in ('typical', 'ss', 'ff')],
          'GBW tt', round(OUT['ac'][f'{v}_typical']['gbw_hz'] / 1e6, 2),
          'gain tt', round(OUT['ac'][f'{v}_typical']['gain_db'], 2), flush=True)

# SC + follower matrix (+ declared stress rows)
OUT['sc'] = {}; OUT['follower'] = {}
for v, g in VARIANTS.items():
    for corner in ('typical', 'ss', 'ff'):
        OUT['sc'][f'{v}_{corner}'], _ = sc_eval(f'ver_sc_{v}_{corner}', g, corner)
        OUT['follower'][f'{v}_{corner}'] = follower_eval(f'ver_fol_{v}_{corner}', g, corner)
    OUT['sc'][f'{v}_typical_T125'], _ = sc_eval(f'ver_sc_{v}_typical_T125', g, 'typical', temp=125)
    OUT['sc'][f'{v}_typical_T-40'], _ = sc_eval(f'ver_sc_{v}_typical_T-40', g, 'typical', temp=-40)
    OUT['sc'][f'{v}_typical_V3.0'], _ = sc_eval(f'ver_sc_{v}_typical_V3p0', g, 'typical', vdd=3.0)
    # declared extra stress (not in CP008 matrix)
    OUT['sc'][f'{v}_ff_T125'], _ = sc_eval(f'ver_sc_{v}_ff_T125', g, 'ff', temp=125)
    OUT['sc'][f'{v}_typical_V3.6'], _ = sc_eval(f'ver_sc_{v}_typical_V3p6', g, 'typical', vdd=3.6)
    OUT['sc'][f'{v}_ff_V3.6'], _ = sc_eval(f'ver_sc_{v}_ff_V3p6', g, 'ff', vdd=3.6)
    print(v, 'SC tt/ss/ff/T125/ffT125/V3.6',
          [round(OUT['sc'][f'{v}_{c}']['dx_err_absmax_uv']) for c in
           ('typical', 'ss', 'ff', 'typical_T125', 'ff_T125', 'typical_V3.6')],
          'fol100ppm tt/ss/ff',
          [round(OUT['follower'][f'{v}_{c}']['settle_100ppm_ns']) for c in ('typical', 'ss', 'ff')],
          flush=True)
json.dump(OUT, open(os.path.join(ROOT, 'verify_results.json'), 'w'), indent=1)

# mismatch MC (fresh process per trial, par=m in decks)
def mc_trial(args):
    v, corner, idx = args
    g = VARIANTS[v]
    body = hdr(corner, f"mc_{v}_{corner}_{idx}", mismatch=True) + circuit(g) + """
Vin inp 0 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.control
op
print v(out) i(vdd)
.endc
.end
"""
    tmp = '/tmp/cfix_mc'; os.makedirs(tmp, exist_ok=True)
    path = os.path.join(tmp, f"mc_{v}_{corner}_{idx}.spice")
    open(path, 'w').write(body)
    r = subprocess.run([NGSPICE, '-b', path], cwd=DECKS,
                       capture_output=True, text=True, timeout=120)
    tot = prints(r.stdout + r.stderr, ['v(out)', 'i(vdd)'])
    if 'v(out)' not in tot: return None
    return (tot['v(out)'] - 1.65) * 1e3, -tot.get('i(vdd)', 0) * 1e6

def mc_stats(vals):
    v = sorted(vals); n = len(v)
    return dict(n=n, mean=float(statistics.mean(v)),
                sigma=float(statistics.stdev(v)) if n > 1 else 0.0,
                min=v[0], p5=v[n // 20], median=v[n // 2],
                p95=v[-n // 20 - 1], max=v[-1])

OUT['mismatch_mc'] = {}
for v in VARIANTS:
    for corner, n in (('typical', 200), ('ss', 100), ('ff', 100)):
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(mc_trial, [(v, corner, i) for i in range(n)]))
        res = [r for r in res if r]
        offs = [r[0] for r in res]
        OUT['mismatch_mc'][f'{v}_{corner}'] = dict(
            offset_mv=mc_stats(offs),
            frac_abs_off_le_5mv=float(np.mean(np.abs(offs) <= 5.0)),
            wall_s=time.time() - t0)
        s = OUT['mismatch_mc'][f'{v}_{corner}']['offset_mv']
        print(f"MC {v} {corner} N={s['n']} mean={s['mean']:+.3f} sigma={s['sigma']:.3f} mV",
              flush=True)
json.dump(OUT, open(os.path.join(ROOT, 'verify_results.json'), 'w'), indent=1)

# behavioural SNDR estimate (CP004 model, M=32 seed 20261224, CP008 method)
sys.path.insert(0, os.path.expanduser(
    "~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/cp004_adc"))
import cp004_adc as C4
OUT['predict'] = {}
for v in VARIANTS:
    for cond in ('typical_fnoicor0', 'ss_fnoicor0', 'ff_fnoicor0',
                 'typical_fnoicor1', 'ss_fnoicor1', 'typical_T125',
                 'typical_T-40', 'typical_V3.0'):
        name = f'{v}_{cond}'
        nv = OUT['noise'][name]
        white_uv = math.hypot(77.9 * nv['ew_nv'] / 15.67, 64.0)
        flick_uv = nv['flicker_nd_uv'] / 0.547
        for amp in (201.0, 20.0):
            row = C4.compute_row(name, 'cfix_predict', tone_hz=225.0,
                                 amp_mv=amp, M=32, seed=20261224,
                                 white_noise_uv=white_uv,
                                 flicker_rms_uv=flick_uv)
            s = row['sndr']
            OUT['predict'][f'{name}_{int(amp)}mV'] = dict(
                sndr_med=s['med'], sndr_min=s['min'], pass85=s['pass85'])
        print(name, 'SNDR201', round(OUT['predict'][f'{name}_201mV']['sndr_med'], 2),
              OUT['predict'][f'{name}_201mV']['pass85'],
              'SNDR20', round(OUT['predict'][f'{name}_20mV']['sndr_med'], 2), flush=True)
json.dump(OUT, open(os.path.join(ROOT, 'verify_results.json'), 'w'), indent=1)
print('done')
