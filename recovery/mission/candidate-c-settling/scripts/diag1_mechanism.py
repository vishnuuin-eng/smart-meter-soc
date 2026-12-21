#!/usr/bin/env python3
"""Mechanism diagnostics BEFORE resizing. Existing A/B/C only.
1) Reproduce SC dx err tt/ff with internal nodes; trajectory in phi2.
2) Extended period (scale 2,4): static vs dynamic error.
3) OP device table (gm/gds/caps/id/vdsat) tt/ff -> node poles, Rout, slew."""
import json, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from harness import GEOM, sc_eval, op_eval, parse_show, prints, FS, ROOT

OUT = {}
# 1) reproduction + trajectory
for v in 'ABC':
    for corner in ('typical', 'ff'):
        res, (names, rows) = sc_eval(f'diag_sc_{v}_{corner}', GEOM[v], corner,
                                     extra_nodes=True)
        OUT[f'sc_{v}_{corner}'] = res
        print(v, corner, 'dx_err', [round(x) for x in res['dx_err_uv']], flush=True)
        # trajectory: cycle 5 (down step? dx index) phi2 window
        t = rows[:, 0]; T = 1 / FS
        idx = {n: i + 1 for i, n in enumerate(names)}
        traj = {}
        for cyc in (4, 5):
            t0 = cyc * T + 610e-9
            pts = {}
            for dt_ns in (0, 5, 10, 20, 40, 80, 160, 320, 480, 530):
                j = np.argmin(abs(t - (t0 + dt_ns * 1e-9)))
                pts[str(dt_ns)] = {n: float(rows[j, idx[n]]) for n in
                                   ('v(out)', 'v(n1)', 'v(xota.nd1)', 'v(xota.nd2)',
                                    'v(xota.na)', 'v(xota.nb)', 'v(xota.no)',
                                    'v(pb_fold)', 'v(nb_cascn)')}
            # max slew in window
            m = (t >= t0) & (t <= t0 + 534e-9)
            dv = np.gradient(rows[m, idx['v(out)']], t[m])
            traj[f'cycle{cyc}'] = dict(points=pts,
                                       max_slew_v_us=float(np.max(np.abs(dv)) / 1e6),
                                       out_start=float(rows[m, idx['v(out)']][0]),
                                       out_end=float(rows[m, idx['v(out)']][-1]))
        OUT[f'traj_{v}_{corner}'] = traj
        for cyc in (4, 5):
            tr = traj[f'cycle{cyc}']
            print(f"  {v} {corner} cyc{cyc} slew_max={tr['max_slew_v_us']:.2f}V/us "
                  f"out {tr['out_start']:.4f}->{tr['out_end']:.4f} "
                  f"n1@530={tr['points']['530']['v(n1)']:.5f} "
                  f"nd1@530={tr['points']['530']['v(xota.nd1)']:.4f} "
                  f"nd2@530={tr['points']['530']['v(xota.nd2)']:.4f} "
                  f"na@530={tr['points']['530']['v(xota.na)']:.4f}", flush=True)

# 2) extended settling time (period scaled; sample at phi2_start+530*scale)
for v in 'BC':
    for scale in (2.0, 4.0):
        res, _ = sc_eval(f'diag_sc_{v}_ff_scale{scale:g}', GEOM[v], 'ff', scale=scale)
        OUT[f'sc_{v}_ff_scale{scale:g}'] = res
        print(v, 'ff scale', scale, 'dx_err', [round(x) for x in res['dx_err_uv']], flush=True)
for scale in (0.5,):
    res, _ = sc_eval(f'diag_sc_C_ff_scale{scale:g}', GEOM['C'], 'ff', scale=scale)
    OUT[f'sc_C_ff_scale{scale:g}'] = res
    print('C ff scale', scale, 'dx_err', [round(x) for x in res['dx_err_uv']], flush=True)

# 3) OP device tables
for v in 'ABC':
    for corner in ('typical', 'ff'):
        log = op_eval(f'diag_op_{v}_{corner}', GEOM[v], corner)
        devs = parse_show(log)
        keep = {}
        for dname, p in devs.items():
            if 'xota' in dname or 'xbg' in dname:
                keep[dname] = {k: p[k] for k in
                               ('id', 'vgs', 'vds', 'vth', 'vdsat', 'gm', 'gds',
                                'gmb', 'cgs', 'cgd', 'cgb', 'cbd', 'cbs', 'capbd', 'capbs')
                               if k in p}
        nodes = prints(log, ['i(vdd)', 'v(out)', 'v(pb_fold)', 'v(pb_tail)',
                             'v(nb_cascn)', 'v(xota.nt)', 'v(xota.nd1)',
                             'v(xota.nd2)', 'v(xota.na)', 'v(xota.nb)', 'v(xota.no)'])
        OUT[f'op_{v}_{corner}'] = dict(nodes=nodes, devices=keep)
        print(v, corner, 'nodes', {k: round(x, 4) for k, x in nodes.items()}, flush=True)
        for dname in sorted(keep):
            p = keep[dname]
            if 'xota' in dname:
                print(f"   {dname:28s} id={p.get('id',0)*1e6:7.2f}u gm={p.get('gm',0)*1e6:7.1f}uS "
                      f"gds={p.get('gds',0)*1e6:6.3f}uS vds={p.get('vds',0):+.3f} vdsat={p.get('vdsat',0):+.3f} "
                      f"cgs={p.get('cgs',0)*1e15:8.1f}f cgd={p.get('cgd',0)*1e15:7.1f}f "
                      f"cbd={p.get('cbd', p.get('capbd',0))*1e15:7.1f}f", flush=True)

json.dump(OUT, open(os.path.join(ROOT, 'diag1_results.json'), 'w'), indent=1)
print('done')
