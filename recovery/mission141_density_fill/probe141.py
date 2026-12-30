#!/usr/bin/env python3
"""Stdlib probe: verify Mission141 results JSON + DRC logs + LVS logs in this directory."""
import json,re,pathlib,sys
root=pathlib.Path(__file__).parent
res=json.load(open(root/'fill141_results.json'))
assert len(res)==9, len(res)
for d in res:
 b=d['block']
 assert sum(d['fill_adjacent_overlap_um2'].values())==0.0, b
 log=(root/f'drc141_{b}.log').read_text()
 cats=dict(re.findall(r"'([A-Z][A-Z0-9]*\.[0-9]+[a-z]?)'\s*:\s*(\d+)",log))
 allowed={'DCF.1a','DCF.1b','M1.4','M2.4','M3.4','M4.4','M5.4','MT.3','PL.8','MT.2a'}
 assert set(cats)<=allowed,(b,cats)
 lvs=(root/f'lvs141_{b}.log').read_text()
 assert 'Netlists match' in lvs,b
 print(b,'OK cov_after',d['cov_after_pct'],'DRC',cats)
print('PROBE141 PASS 9/9 LVS match, DRC density-only (+pre-existing BIAS MT.2a), adjacent overlap 0')
