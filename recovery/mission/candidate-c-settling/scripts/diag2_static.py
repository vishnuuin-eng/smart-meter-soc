#!/usr/bin/env python3
"""Diag2: static-error mechanism tests on existing C (and A/B gain-vs-Vout).
- A0/GBW/PM vs forced output level (L-servo AC, inp DC = Vout target)
- SC C ff with: stiff ideal bias nodes, Cl 0.2/5p, Cf+Cs scaled x2,
  nb_cascn shifted -100/-200mV (ideal source), pb_fold stiff only.
Diagnostic decks only; no candidate resizing."""
import json, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from harness import GEOM, hdr, circuit, run_deck, read_raw, prints, sc_body, DECKS, ROOT, FS

OUT = {}

def ac_at_vout(name, s, corner, vout):
    body = hdr(corner, name) + circuit(s) + f"""
Va inp 0 DC {vout} AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn 10n
Lservo out inn 100
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.control
op
print i(vdd) v(out) v(xota.nd1) v(xota.nd2) v(xota.na) v(xota.no)
ac dec 20 1k 10g
setplot ac1
set filetype=ascii
write {DECKS}/{name}_ac.raw v(out)
.endc
.end
"""
    log, wall = run_deck(name, body)
    txt = open(os.path.join(DECKS, f'{name}_ac.raw')).read()
    toks = []
    for line in txt.split('Values:', 1)[1].strip().splitlines():
        p = line.split()
        if len(p) == 2 and p[0].isdigit(): toks.append(p[1])
        elif len(p) == 1: toks.append(p[0])
    pts, i = [], 0
    while i < len(toks):
        fr = float(toks[i].split(',')[0]); i += 1
        a, b = toks[i].split(','); i += 1
        pts.append((fr, complex(float(a), float(b))))
    gain0 = abs(min(pts, key=lambda r: abs(math.log10(r[0] / 1e4)))[1])
    gbw = pm = None
    for a, b in zip(pts, pts[1:]):
        if a[0] < 1e5: continue
        ga, gb = abs(a[1]), abs(b[1])
        if ga >= 1.0 > gb:
            t = math.log10(ga) / (math.log10(ga) - math.log10(gb))
            gbw = 10 ** (math.log10(a[0]) + t * (math.log10(b[0]) - math.log10(a[0])))
            ph = math.degrees(math.atan2(a[1].imag, a[1].real))
            pm = 180 + ph if ph < 0 else ph - 180
            break
    nodes = prints(log, ['i(vdd)', 'v(out)', 'v(xota.nd1)', 'v(xota.nd2)',
                         'v(xota.na)', 'v(xota.no)'])
    res = dict(vout_target=vout, gain_db=20 * math.log10(gain0),
               gbw_mhz=gbw / 1e6 if gbw else None, pm_deg=pm, nodes=nodes)
    print(name, f"Vout={vout} gain={res['gain_db']:.2f}dB GBW={res['gbw_mhz']:.2f} "
          f"PM={pm:.1f} nd2={nodes.get('v(xota.nd2)',0):.4f} na={nodes.get('v(xota.na)',0):.4f}", flush=True)
    return res

for v in 'ABC':
    for corner in ('ff', 'typical'):
        for vout in (1.25, 1.32, 1.40, 1.52, 1.65):
            OUT[f'ac_{v}_{corner}_v{vout}'] = ac_at_vout(
                f'diag2_ac_{v}_{corner}_v{int(vout*100)}', GEOM[v], corner, vout)

# SC diagnostics on C ff: modify sc_body text
def sc_variant(name, modify):
    body = sc_body(name, GEOM['C'], 'ff')
    body = modify(body)
    log, wall = run_deck(name, body)
    names, rows = read_raw(os.path.join(DECKS, name + '.raw'))
    t, outv = rows[:, 0], rows[:, 1]
    T = 1 / FS
    ts = np.array([n * T + 1140e-9 for n in range(12)])
    vals = np.interp(ts, t, outv); dx = np.diff(vals)
    dx_err = [float((abs(x) - 0.2) * 1e6) for x in dx[3:]]
    res = dict(dx_err_uv=dx_err, dx_err_absmax_uv=max(abs(x) for x in dx_err),
               out_v=[float(x) for x in vals])
    print(name, 'dx_err', [round(x) for x in dx_err],
          'out_lo/hi', round(min(vals[3:]), 4), round(max(vals[3:]), 4), flush=True)
    return res

# OP bias voltages C ff: pb_tail 2.26291 pb_fold 0.77998 nb_cascn 1.96562
OUT['sc_C_ff_stiffbias'] = sc_variant('diag2_sc_C_ff_stiffbias', lambda b: b.replace(
    'Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x',
    'Vbt pb_tail 0 2.26291\nVbf pb_fold 0 0.77998\nVbn nb_cascn 0 1.96562'))
OUT['sc_C_ff_stiff_nbcascn'] = sc_variant('diag2_sc_C_ff_stiffnbn', lambda b: b.replace(
    'Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x',
    'Xbg vdd 0 pb_tail pb_fold nbn_x pb_cascp bias_x\nVbn nb_cascn 0 1.96562'))
for dv in (-0.1, -0.2, 0.1):
    OUT[f'sc_C_ff_nbn{dv:+.1f}'] = sc_variant(
        f'diag2_sc_C_ff_nbn{int(dv*1000):+d}mv', lambda b, dv=dv: b.replace(
            'Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x',
            f'Xbg vdd 0 pb_tail pb_fold nbn_x pb_cascp bias_x\nVbn nb_cascn 0 {1.96562+dv:.5f}'))
OUT['sc_C_ff_cl0p2'] = sc_variant('diag2_sc_C_ff_cl0p2',
                                  lambda b: b.replace('Cl out 0 1p', 'Cl out 0 0.2p'))
OUT['sc_C_ff_cl5'] = sc_variant('diag2_sc_C_ff_cl5',
                                lambda b: b.replace('Cl out 0 1p', 'Cl out 0 5p'))
OUT['sc_C_ff_capsx2'] = sc_variant('diag2_sc_C_ff_capsx2', lambda b: b.replace(
    'Cs ns nb1 2p', 'Cs ns nb1 4p').replace('Cd nd nb1 2p', 'Cd nd nb1 4p')
    .replace('Cf out n1 4p', 'Cf out n1 8p'))
OUT['sc_C_ff_capsx05'] = sc_variant('diag2_sc_C_ff_capsx05', lambda b: b.replace(
    'Cs ns nb1 2p', 'Cs ns nb1 1p').replace('Cd nd nb1 2p', 'Cd nd nb1 1p')
    .replace('Cf out n1 4p', 'Cf out n1 2p'))

json.dump(OUT, open(os.path.join(ROOT, 'diag2_results.json'), 'w'), indent=1)
print('done')
