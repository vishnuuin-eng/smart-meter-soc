"""Mission034 PEX capacitance ESTIMATE (not field-solver extraction).

Per-net routed-wire capacitance from generator geometry (info_core.json:
M2 stub / M3 bus / M4 trunk length+area) with GF180MCU Magic extract-tech
coefficients (libs.tech/magic/gf180mcuD-extract.tech, aF/um^2 area,
aF/um sidewall): M2 15.016/45.790, M3 10.094/54.507, M4 7.602/61.684.
C = area*areacap + 2*len*sidewall (long edges only).
EXCLUDES: M1 straps/pads, contacts/vias, junction/diffusion cap, gate cap,
inter-net coupling (adjacent M3 tracks 1.3um pitch, M4 trunks 0.9um gap),
dummy-fill cap. So this is the interconnect increment only, lower bound.
"""
import json, pathlib
M = pathlib.Path(__file__).parent
info = json.loads((M / 'info_core.json').read_text())
COEF = {'M2': (15.016, 45.790), 'M3': (10.094, 54.507), 'M4': (7.602, 61.684)}
rows = []
for net, g in info['pex_geom'].items():
    c = {}
    for lay, (ac, sw) in COEF.items():
        c[lay] = (g[f'{lay}_area'] * ac + 2 * g[f'{lay}_len'] * sw) / 1000.0
    rows.append((net, g, c, sum(c.values())))
rows.sort(key=lambda r: -r[3])
out = ['# PEX wire-capacitance estimate — mission034 core (see pex_est.py header)',
       '', '| net | M2 len/area | M3 len/area | M4 len/area | vias | C_M2 fF | C_M3 fF | C_M4 fF | C_wire fF |',
       '|---|---|---|---|---|---|---|---|---|']
for net, g, c, tot in rows:
    out.append(f"| {net} | {g['M2_len']}/{g['M2_area']} | {g['M3_len']}/{g['M3_area']} "
               f"| {g['M4_len']}/{g['M4_area']} | {g['vias']} | {c['M2']:.1f} | {c['M3']:.1f} "
               f"| {c['M4']:.1f} | {tot:.1f} |")
out += ['', f"Total routed wire cap (all nets, excl. supplies counted too): "
        f"{sum(r[3] for r in rows):.0f} fF. Lengths um, areas um2.",
        'Sensitive-node read: na/out/nd* wire cap is the layout increment on top of',
        'device junction+gate cap (not included); g1/g2 include full trunk to pin.',
        'Trunk-to-pin routing inflates single-row nets vs final floorplan (pins at',
        'east edge x~310-334); treat as upper-bound-ish for those, lower bound overall',
        'due to exclusions above. NOT a substitute for Magic/KLayout RC extraction.']
(M / 'PEX_ESTIMATE.md').write_text('\n'.join(out) + '\n')
print('\n'.join(out))
