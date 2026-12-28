"""Mission119 AUX PEX wire-capacitance extraction (estimate, not field solver).

Magic ext2spice unavailable: magic 8.3.105 segfaults reading this GDS
(and the Mission118 GDS as control) in this environment, so per-net
routed-wire capacitance is extracted from generator geometry
(info119_aux.json pex_geom: M2 stub/jog, M3 bus, M4 trunk length+area)
with GF180MCU Magic extract-tech coefficients (same as Mission034
pex_est.py; libs.tech/magic/gf180mcuD-extract.tech, aF/um^2 area,
aF/um sidewall): M2 15.016/45.790, M3 10.094/54.507, M4 7.602/61.684.
C = area*areacap + 2*len*sidewall (long edges only), lumped to vss.
EXCLUDES: M1 straps/pads, cap plates/tabs, contacts/vias, junction/
diffusion cap, gate cap, inter-net coupling, dummy-fill cap.
Interconnect increment only, lower bound. NOT signoff RC extraction.
"""
import json, pathlib
M = pathlib.Path(__file__).parent
info = json.loads((M / 'info119_aux.json').read_text())
COEF = {'M2': (15.016, 45.790), 'M3': (10.094, 54.507), 'M4': (7.602, 61.684)}
rows = []
for net, g in info['pex_geom'].items():
    c = {lay: (g[f'{lay}_area'] * ac + 2 * g[f'{lay}_len'] * sw) / 1000.0
         for lay, (ac, sw) in COEF.items()}
    rows.append((net, g, c, sum(c.values())))
rows.sort(key=lambda r: -r[3])
total = sum(r[3] for r in rows)
out = ['# Mission119 AUX PEX wire capacitance (see pex119_aux.py header)',
       '', f'Caps: {len(rows)} lumped net caps to vss, total {total:.1f} fF.',
       '', '| net | M2 len/area | M3 len/area | M4 len/area | C_M2 fF | C_M3 fF | C_M4 fF | C_wire fF |',
       '|---|---|---|---|---|---|---|---|']
for net, g, c, tot in rows:
    out.append(f"| {net} | {g['M2_len']}/{g['M2_area']} | {g['M3_len']}/{g['M3_area']} "
               f"| {g['M4_len']}/{g['M4_area']} | {c['M2']:.1f} | {c['M3']:.1f} "
               f"| {c['M4']:.1f} | {tot:.1f} |")
out += ['', 'Lengths um, areas um2. Sensitive nets: nt1/nt2/vref/pg/nb/gsin1/gsin2 '
        'wire cap is the layout increment on top of device/MIM cap (excluded). '
        'Lower bound; coupling and M1 excluded.']
(M / 'PEX_AUX119.md').write_text('\n'.join(out) + '\n')
sp = ['* Mission119 AUX PEX lumped wire caps to vss (pex119_aux.py)']
for net, g, c, tot in rows:
    if net != 'vss':
        sp.append(f'Cpex_{net} {net} vss {tot:.3f}f')
(M / 'pex_caps.spice').write_text('\n'.join(sp) + '\n')
print(f'PEX caps {len(rows)} nets total {total:.1f} fF')
for net, g, c, tot in rows[:8]:
    print(net, round(tot, 1), 'fF')
