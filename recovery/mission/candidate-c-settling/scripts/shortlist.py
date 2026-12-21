#!/usr/bin/env python3
"""Counted shortlist evaluations (each ngspice deck = 1 solver/search eval).
F1 C+mcasc120, F2 C+mirrorA(msrc30/mcasc120), F3 F2+Rnb130k,
F4 C+msrc30/mcasc150."""
import json, os, sys, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import GEOM, as_dict, sc_eval, noise_eval, ac_eval, gate_area, ROOT

C = as_dict(GEOM['C'])
CANDS = {
 'F1_mcasc120': dict(Wmcasc=120.),
 'F2_mirrorA': dict(Wmsrc=30., Wmcasc=120.),
 'F3_mirrorA_rnb130': dict(Wmsrc=30., Wmcasc=120., Rnb_k=130.),
 'F4_msrc30_mcasc150': dict(Wmsrc=30., Wmcasc=150.),
}
OUT = {}; n = 0
for name, delta in CANDS.items():
    g = copy.deepcopy(C); g.update(delta)
    r = {}
    for corner, kw in [('ff', {}), ('ss', {}), ('typical', {'temp': 125}),
                       ('ff', {'temp': 125})]:
        tag = f"sc_{corner}" + (f"_T{kw['temp']}" if kw else '')
        res, _ = sc_eval(f'short_{name}_{tag}', g, corner, **kw); n += 1
        r[tag] = res
    for corner in ('typical', 'ff', 'ss'):
        r[f'noise_{corner}_f0'] = noise_eval(f'short_{name}_noise_{corner}', g, corner, fnoicor=0); n += 1
        r[f'ac_{corner}'] = ac_eval(f'short_{name}_ac_{corner}', g, corner); n += 1
    OUT[name] = r
    print(name, 'area', round(gate_area(g)[2]),
          'SC ff/ss/T125/ffT125', [round(r[k]['dx_err_absmax_uv']) for k in
          ('sc_ff', 'sc_ss', 'sc_typical_T125', 'sc_ff_T125')],
          'flickND tt/ff/ss', [round(r[f'noise_{c}_f0']['flicker_nd_uv'], 3) for c in ('typical', 'ff', 'ss')],
          'ew tt', round(r['noise_typical_f0']['ew_nv'], 2),
          'PM tt/ff/ss', [round(r[f'ac_{c}']['pm_deg'], 1) for c in ('typical', 'ff', 'ss')],
          'GBW tt', round(r['ac_typical']['gbw_hz'] / 1e6, 2),
          'gain tt', round(r['ac_typical']['gain_db'], 2),
          'P tt', round(r['noise_typical_f0']['power_mw'], 4),
          'na-nd1 ss', round(r['noise_ss_f0']['na_minus_nd1_mv']),
          'nb_cascn tt', round(r['noise_typical_f0']['nb_cascn_v'], 3), flush=True)
OUT['_decks_evaluated'] = n
json.dump(OUT, open(os.path.join(ROOT, 'shortlist_results.json'), 'w'), indent=1)
print('shortlist decks:', n)
