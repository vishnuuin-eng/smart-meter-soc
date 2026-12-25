#!/usr/bin/env python3
"""FF TC investigation: seed2 length/type, R1/R2 ratio, diffused R2 segment.
Stage1: each candidate op tt25 (Vref), then -40/105 tt/ss/ff for box TC.
R2 total ohms held ~101.7k: ppolyf_u W2 =175ohm/um, pplus_u W2=92.5ohm/um.
Candidates (sub, params):
 base bg061_ibd
 seed2 140/560/1120/100000(off) (r2len retrim approx via tt25 result later)
 r1 47/67 with r2 scaled to keep ratio? ratio variants r2 500/660
 diffused fd=0.1/0.2/0.3 of R2 ohms -> r2poly=(1-fd)*581, r2diff=fd*101700/92.5
"""
import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run061 import batch
CANDS = [
 ('base','bg061_ibd',''),
 ('s2_140','bg061_ibd','seed2len=140u'),
 ('s2_560','bg061_ibd','seed2len=560u'),
 ('s2_1120','bg061_ibd','seed2len=1120u'),
 ('s2_off','bg061_ibd','seed2len=100000u'),
 ('r2_500','bg061_ibd','r2len=500u'),
 ('r2_660','bg061_ibd','r2len=660u'),
 ('r1_47','bg061_ibd','r1len=47u'),
 ('r1_67','bg061_ibd','r1len=67u'),
 ('fd10','bg061_tc','r2poly=523u r2diff=110u'),
 ('fd20','bg061_tc','r2poly=465u r2diff=220u'),
 ('fd30','bg061_tc','r2poly=407u r2diff=330u'),
]
if __name__ == '__main__':
    jobs = []
    for nm, sub, par in CANDS:
        for corner in ['tt','ss','ff']:
            for temp in [-40,25,105]:
                jobs.append((f'tc_{nm}_{corner}{temp}', sub, corner, temp, par))
    res = batch('op', jobs, 'tc_stage1.json')
    from collections import defaultdict
    by = defaultdict(dict)
    for d in res:
        nm = d['name'].split('_',1)[1].rsplit('_',1)[0]
        by[nm][(d['corner'],d['temp'])] = d.get('v(vref)')
    print(f"{'cand':8s} {'Vtt25':>8s} {'TCtt':>6s} {'TCss':>6s} {'TCff':>6s}  (box ppm/K, -40/25/105)")
    for nm,_,_ in CANDS:
        v = by[nm]
        def tc(c):
            vs=[v.get((c,t)) for t in (-40,25,105)]
            return (max(vs)-min(vs))/1.216/145*1e6 if all(vs) else float('nan')
        print(f"{nm:8s} {v.get(('tt',25),0)*1000:8.2f}m {tc('tt'):6.1f} {tc('ss'):6.1f} {tc('ff'):6.1f}")
