#!/usr/bin/env python3
"""Independent verification, 0 ngspice: separate ASCII-raw parser,
recompute e_long/e_sample/tail for every Phase A deck and reused
Phase1 1x/0.5x base decks from raw, then K/null/Q/acceptance, and
compare against results.json. Writes verification.json."""
import json, os, statistics, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MISSION = os.path.dirname(ROOT); P1 = os.path.join(MISSION, 'continuous-b-triple-exec')
R = json.load(open(os.path.join(ROOT, 'results.json')))
P1R = json.load(open(os.path.join(P1, 'results.json')))
LED = json.load(open(os.path.join(ROOT, 'ledger.json')))

def read_raw(path):
    txt = open(path).read()
    head, vals = txt.split('Values:', 1)
    nvars = int([l for l in head.splitlines() if l.startswith('No. Variables')][0].split(':')[1])
    toks = vals.split()
    assert len(toks) % (nvars + 1) == 0, (path, len(toks), nvars)
    rows = []
    for i in range(0, len(toks), nvars + 1):
        rows.append([float(x) for x in toks[i + 1:i + 1 + nvars]])
    return rows  # time, v(out), v(n1), v(nb_cascn)

def interp(xs, ys, x):
    import bisect
    i = bisect.bisect_left(xs, x)
    if i == 0: return ys[0]
    if i >= len(xs): return ys[-1]
    x0, x1, y0, y1 = xs[i - 1], xs[i], ys[i - 1], ys[i]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)

def e_from_raw(path, amp):
    rows = read_raw(path); tt = [r[0] for r in rows]; out = [r[1] for r in rows]
    T = 3286e-9; res = {}
    for tag, dt in (('sample', 530), ('mid', 1500), ('long', 2500)):
        vals = [interp(tt, out, n * T + (610 + dt) * 1e-9) for n in range(12)]
        res[tag] = [(abs(vals[i + 1] - vals[i]) - 0.2 * amp) * 1e6 for i in range(3, 11)]
    res['tail_absmax'] = max(abs(a - b) for a, b in zip(res['long'], res['mid']))
    res['D'] = max(abs(a - b) for a, b in zip(res['sample'], res['long']))
    return res

mism = []
def cmp(name, a, b, tol=0.05):
    if a is None or b is None or abs(a - b) > tol:
        mism.append(f'{name}: verify={a} results={b}')

# new decks from raw
deck_e = {}
for key, v in sorted(R['phaseA_decks'].items()):
    if 'error' in v: mism.append(f'{key}: error in results'); continue
    name = {'inj': 'a_inj_', 'null': 'a_null_', 'amp': 'a_amp_'}[key.split('_')[0]] + key.split('_', 1)[1]
    e = e_from_raw(os.path.join(ROOT, 'decks', name + '.raw'), v['amp'])
    deck_e[key] = e
    for j in range(8): cmp(f'{key} e_long[{j}]', e['long'][j], v['e_long_uv'][j])
    cmp(f'{key} tail', e['tail_absmax'], v['tail_absmax_uv'])
    cmp(f'{key} D', e['D'], v['D_uv'])
# reused base from Phase1 raw
base = {}
for subj in ('F5', 'candB', 'C05'):
    for ckey in ('tt', 'cold', 'hot'):
        for amp, tag in ((1.0, 'a10'), (0.5, 'a05')):
            e = e_from_raw(os.path.join(P1, 'decks', f'p1_sc_{subj}_{ckey}_{tag}.raw'), amp)
            base[f'{subj}_{ckey}_{tag}'] = e
            ref = P1R['phase1_sc'][f'{subj}_{ckey}_{tag}']['e_long_uv']
            for j in range(8): cmp(f'p1 {subj}_{ckey}_{tag} e_long[{j}]', e['long'][j], ref[j])

sgn = [1.0 if j % 2 == 0 else -1.0 for j in range(8)]
K_NOM, LIM = 1000.05, 500.0
fails = []
krow = {}
for k, row in R['phaseA_K_rows'].items():
    ep = deck_e[f'inj_{k}_ip1']['long']; em = deck_e[f'inj_{k}_im1']['long']
    eb = base[k + '_a10']['long']
    kj = [sgn[j] * (ep[j] - em[j]) / 2.0 for j in range(8)]
    km = statistics.mean(kj); krow[k] = km
    cmp(f'{k} K_row', km, row['K_row_uv_per_mv'], 0.1)
    cmp(f'{k} midpoint', max(abs((ep[j] + em[j]) / 2 - eb[j]) for j in range(8)),
        row['midpoint_absmax_uv'])
    vos = P1R['phase1_follower_ac'][k]['vos_mv']
    q = max(abs(eb[j] - sgn[j] * km * vos) for j in range(8))
    cmp(f'{k} Q_direct', q, row['Q_direct_Kmeas_uv'])
    if (max(kj) - min(kj)) / abs(km) > 0.05: fails.append(f'{k} parity range')
    if abs(statistics.mean(kj[0::2]) - statistics.mean(kj[1::2])) / abs(km) > 0.05:
        fails.append(f'{k} parity mean')
    if abs(km - K_NOM) / K_NOM > 0.10: fails.append(f'{k} K nominal dev')
    if max(abs((ep[j] + em[j]) / 2 - eb[j]) for j in range(8)) > 50: fails.append(f'{k} midpoint')
for k, nd in R['phaseA_null'].items():
    qn = max(abs(x) for x in deck_e[f'null_{k}']['long'])
    cmp(f'{k} Q_null', qn, nd['Q_null_uv'])
    if abs(qn - nd['Q_direct_Kmeas_uv']) > 50: fails.append(f'{k} null diff')
    if (qn <= LIM) != (nd['Q_direct_Kmeas_uv'] <= LIM): fails.append(f'{k} null verdict')
for k in ('candB_hot', 'F5_hot'):
    vos = P1R['phase1_follower_ac'][k]['vos_mv']; eb = base[k + '_a10']['long']
    q = max(abs(eb[j] - sgn[j] * krow[k] * vos) for j in range(8))
    if not q > LIM: fails.append(f'{k} control must FAIL q={q}')
for s in ('F5', 'candB', 'C05'):
    k = f'{s}_cold'; vos = P1R['phase1_follower_ac'][k]['vos_mv']; eb = base[k + '_a10']['long']
    q = max(abs(eb[j] - sgn[j] * krow[k] * vos) for j in range(8))
    if not q <= LIM: fails.append(f'{k} cold must PASS q={q}')
for key, e in deck_e.items():
    if e['tail_absmax'] > 50: fails.append(f'{key} tail')
verdict_match = (not fails) == (R['phaseA_gate']['verdict'] == 'PASS')
# acceptance failures list from gate may include items not recomputed
# here (corner spread/contribution/ratio/A/D-reused); check those too:
for ckey in ('tt', 'cold', 'hot'):
    ks = [krow[k] for k in krow if k.endswith('_' + ckey)]
    if len(ks) >= 2 and (max(ks) - min(ks)) / abs(statistics.mean(ks)) > 0.10:
        fails.append(f'{ckey} subject spread')
    maxvos = max(abs(P1R['phase1_follower_ac'][f'{s}_{ckey}']['vos_mv']) for s in ('F5', 'candB', 'C05'))
    for k in krow:
        if k.endswith('_' + ckey) and abs(krow[k] - K_NOM) * maxvos > 50:
            fails.append(f'{k} contribution')
for subj in ('F5', 'candB', 'C05'):
    for ckey in ('tt', 'cold', 'hot'):
        k = f'{subj}_{ckey}'
        if base[k + '_a10']['D'] > LIM: fails.append(f'{k} D reused')
        vos = P1R['phase1_follower_ac'][k]['vos_mv']
        voff = P1R['phase1_sc'][k + '_a10']['offset_mv']
        if abs(vos) >= 0.2 and abs(voff / vos - 1.5) > 0.05: fails.append(f'{k} ratio')
        if ckey in ('tt', 'cold') and P1R['phase1_follower_ac'][k]['gain_db_10k'] < 40:
            fails.append(f'{k} A10k')
verdict_match = (not fails) == (R['phaseA_gate']['verdict'] == 'PASS')
out = dict(ngspice_invocations=0, mismatches=mism, recomputed_failures=sorted(set(fails)),
           gate_verdict=R['phaseA_gate']['verdict'],
           gate_failures=R['phaseA_gate']['acceptance_failures'],
           verdict_match=bool(verdict_match and not mism),
           ledger_counts=LED['counts'],
           K_row_recomputed={k: round(v, 3) for k, v in sorted(krow.items())})
json.dump(out, open(os.path.join(ROOT, 'verification.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
