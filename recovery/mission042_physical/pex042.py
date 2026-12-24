"""Mission042 PEX: parse Magic cap-only extraction (named-net sums, coupling
counted both sides, same method as 041) + analytic wire-cap estimate
(041 coefficients) from gen042 info_core_lv.json."""
import json, pathlib, re
M = pathlib.Path(__file__).parent
txt = (M/'magic_pex/ota042_magic_pex.spice').read_text()
named = ['VDD','VSS','OUT','NA','NB','NO','NT','G1','G2','ND1A','ND2A',
         'ND1B','ND2B','ND1C','ND2C','PB_FOLD','NB_CASCN','PB_TAIL']
caps = {n: 0.0 for n in named}; total = 0.0; ncaps = 0
for line in txt.splitlines():
    m = re.match(r'C\S+ (\S+) (\S+) ([\d.]+)f', line)
    if not m: continue
    a, b, v = m.group(1), m.group(2), float(m.group(3))
    total += v; ncaps += 1
    for n in (a, b):
        if n in caps: caps[n] += v
info = json.loads((M/'info_core_lv.json').read_text())
COEF = {'M2': (15.016, 45.790), 'M3': (10.094, 54.507), 'M4': (7.602, 61.684)}
analytic = {}
for net, g in info['pex_geom'].items():
    analytic[net] = round(sum((g[f'{l}_area']*ac + 2*g[f'{l}_len']*sw)/1000
                              for l, (ac, sw) in COEF.items()), 2)
out = dict(magic_named_fF={k.lower(): round(v, 1) for k, v in
                           sorted(caps.items(), key=lambda x: -x[1])},
           magic_total_fF=round(total), magic_ncaps=ncaps,
           analytic_fF=dict(sorted(analytic.items(), key=lambda x: -x[1])),
           analytic_total_fF=round(sum(analytic.values())))
json.dump(out, open(M/'pex_caps.json', 'w'), indent=1)
json.dump(out['magic_named_fF'], open(M/'magic_pex/per_net_caps.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
