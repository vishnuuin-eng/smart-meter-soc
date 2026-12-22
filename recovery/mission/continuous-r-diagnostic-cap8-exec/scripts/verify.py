#!/usr/bin/env python3
"""Independent verification: re-parse raws manually, recompute e_long + gates."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MISSION = os.path.dirname(ROOT)
R = json.load(open(os.path.join(ROOT, 'results.json')))
led = json.load(open(os.path.join(ROOT, 'ledger.json')))
OFF = json.load(open(os.path.join(MISSION, 'continuous-offline11-r-disposition',
                                  'results.json')))
def read_raw(p):
    txt = open(p).read(); head, vals = txt.split('Values:', 1)
    nv = int([l for l in head.splitlines()
              if l.startswith('No. Variables')][0].split(':')[1])
    names = []
    inv = False
    for l in head.splitlines():
        if l.startswith('Variables:'): inv = True; continue
        if inv:
            q = l.split()
            if len(q) >= 2 and q[0].isdigit(): names.append(q[1])
    arr = np.fromstring(vals, sep=' ').reshape(-1, nv + 1)[:, 1:]
    return names, arr
def e_long(p):
    names, rows = read_raw(p); T = 3286e-9
    vals = np.interp([n * T + 3110e-9 for n in range(12)],
                     rows[:, 0], rows[:, names.index('v(out)')])
    return [float((abs(vals[i + 1] - vals[i]) - 0.2) * 1e6) for i in range(3, 11)], vals
checks = []
def chk(name, cond, detail=''):
    checks.append(dict(check=name, pass_=bool(cond), detail=str(detail)))
    print(('PASS' if cond else 'FAIL'), name, detail)
chk('ledger spent 7/8', led['counts']['total'] == 7 and len(led['entries']) == 7)
chk('deck8 not run', 'diag_C05_tt_i0' not in R['decks'])
for name, d in R['decks'].items():
    e, _ = e_long(os.path.join(ROOT, 'decks', name + '.raw'))
    chk(f'{name} e_long recompute', max(abs(a - b) for a, b in zip(e, d['e_long_uv'])) < 1e-6,
        max(abs(a - b) for a, b in zip(e, d['e_long_uv'])))
    chk(f'{name} D/tail limits', d['D_uv'] <= 500 and d['tail_absmax_uv'] <= 50)
g = R['gates']
chk('G0 deck1 PASS', g['G0_deck1']['verdict'] == 'PASS' and g['G0_deck1']['absmax_uv'] <= 5,
    g['G0_deck1']['absmax_uv'])
chk('G1 PASS', all(g[k]['verdict'] == 'PASS' for k in
    ('G1_diag_F5_hot_im01', 'G1_diag_F5_hot_im025', 'G1_deck4')))
chk('G2 PASS', g['G2']['verdict'] == 'PASS' and g['G2']['shift_0_uv'] <= 25
    and g['G2']['shift_6_uv'] >= 50, (g['G2']['shift_0_uv'], g['G2']['shift_6_uv']))
chk('G0 deck6 PASS', g['G0_deck6']['verdict'] == 'PASS' and g['G0_deck6']['absmax_uv'] <= 1)
chk('G3 FAIL shift<50', g['G3']['verdict'] == 'FAIL'
    and max(g['G3']['even_shift_uv']) < 50, g['G3']['even_shift_uv'])
chk('gate verdict FAIL spent7 expired1',
    R['gate']['verdict'] == 'FAIL' and R['gate']['spent'] == 7
    and R['gate']['expired_unspent'] == 1)
chk('extraction defect disclosed',
    'extraction_correction' in R['decks']['diag_F5_hot_i0']
    and R['decks']['diag_F5_hot_i0']['extraction_correction']['extra_ngspice'] == 0)
out = dict(checks=checks, n_pass=sum(c['pass_'] for c in checks), n=len(checks),
           verdict='ALL_PASS' if all(c['pass_'] for c in checks) else 'FAIL')
json.dump(out, open(os.path.join(ROOT, 'verification.json'), 'w'), indent=1)
print(out['verdict'], out['n_pass'], '/', out['n'])
sys.exit(0 if out['verdict'] == 'ALL_PASS' else 1)
