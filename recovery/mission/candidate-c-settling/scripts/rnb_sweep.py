#!/usr/bin/env python3
"""Counted Rnb sweep extension: F5=mirrorA+R140k, F6=mirrorA+R150k."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import GEOM, as_dict, sc_eval, noise_eval, ac_eval, ROOT
C = as_dict(GEOM['C'])
OUT = {}; n = 0
for name, rnb in [('F5_mirrorA_rnb140', 140.), ('F6_mirrorA_rnb150', 150.)]:
    g = {**C, 'Wmsrc': 30., 'Wmcasc': 120., 'Rnb_k': rnb}
    r = {}
    for tag, corner, kw in [('ff', 'ff', {}), ('ss', 'ss', {}),
                            ('ff_T125', 'ff', dict(temp=125)),
                            ('typ_T125', 'typical', dict(temp=125)),
                            ('typ_V3.6', 'typical', dict(vdd=3.6)),
                            ('ff_V3.6', 'ff', dict(vdd=3.6)),
                            ('ss_V3.0', 'ss', dict(vdd=3.0)),
                            ('typ_V3.0', 'typical', dict(vdd=3.0))]:
        res, _ = sc_eval(f'rnb_{name}_sc_{tag}', g, corner, **kw); n += 1
        r[f'sc_{tag}'] = res
    r['noise_ss_f0'] = noise_eval(f'rnb_{name}_noise_ss', g, 'ss', fnoicor=0); n += 1
    r['noise_typ_f0'] = noise_eval(f'rnb_{name}_noise_typ', g, 'typical', fnoicor=0); n += 1
    for corner in ('ss', 'ff'):
        r[f'ac_{corner}'] = ac_eval(f'rnb_{name}_ac_{corner}', g, corner); n += 1
    OUT[name] = r
    print(name, 'SC', {k[3:]: round(v['dx_err_absmax_uv']) for k, v in r.items() if k.startswith('sc_')},
          'nd1_ss', round(r['noise_ss_f0']['nd1_v'], 3),
          'pb_fold_ss', round(r['noise_ss_f0']['pb_fold_v'], 3),
          'nb_tt', round(r['noise_typ_f0']['nb_cascn_v'], 3),
          'flick_tt', round(r['noise_typ_f0']['flicker_nd_uv'], 3),
          'P_tt', round(r['noise_typ_f0']['power_mw'], 4),
          'PM ss/ff', round(r['ac_ss']['pm_deg'], 1), round(r['ac_ff']['pm_deg'], 1), flush=True)
OUT['_decks'] = n
json.dump(OUT, open(os.path.join(ROOT, 'rnb_sweep_results.json'), 'w'), indent=1)
print('decks', n)
