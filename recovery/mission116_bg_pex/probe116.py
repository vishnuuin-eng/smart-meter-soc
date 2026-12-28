#!/usr/bin/env python3
import json,os
r=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results116.json')))
assert abs(r['A_schem_full_tt27']['vref_end']-1.190442)<1e-6
assert r['C_pex_asis_tt27']['vref_end']<0.71
assert abs(r['G3_pex_all_startup_noseed_tt27']['vref_end']-1.188202)<1e-6
assert abs(r['G3_dyn_notch2_tt27']['vout_pp']-1.005956e-04)<1e-9
print('probe116 PASS', r['G3_pex_all_startup_noseed_tt27']['vref_end'],
      r['G3_dyn_notch2_tt27']['vout_avg'], r['G3_dyn_notch2_tt27']['vout_pp'])
