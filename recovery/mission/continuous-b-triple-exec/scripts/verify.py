#!/usr/bin/env python3
"""Independent recompute of B triple Phase1 from raw/logs only.
Separate parser (no triple.py/harness2 import): reads decks/*.raw
(SC tran), decks/*_ac.raw (complex), logs/*.log (op prints),
recomputes e/Q_amp/Q_K0/D/tail/pairmean/Vos/A and stop rules,
compares against results.json. 0 ngspice. Writes verification.json.
Exit 0 iff all compared fields match within tolerance and gate
verdict reproduced."""
import json, math, os, re, statistics, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K0, LIM, TAIL, DISC = 666.7, 500.0, 50.0, 50.0
SUBJ = ['F5', 'candB', 'C05']; CORN = ['tt', 'cold', 'hot']

def read_tran(path):
    txt = open(path).read(); head, vals = txt.split('Values:', 1)
    nv = int([l for l in head.splitlines() if l.startswith('No. Variables')][0].split(':')[1])
    nums = [float(x) for x in vals.split()]
    rows = [nums[i:i + nv + 1] for i in range(0, len(nums), nv + 1)]
    return [r[1] for r in rows], [r[2] for r in rows]  # time, v(out)

def interp(t, y, x):
    import bisect
    i = bisect.bisect_left(t, x)
    if i == 0: return y[0]
    if i >= len(t): return y[-1]
    f = (x - t[i - 1]) / (t[i] - t[i - 1])
    return y[i - 1] + f * (y[i] - y[i - 1])

def e_steps(t, out, dt_ns, amp):
    T = 3286e-9
    vals = [interp(t, out, n * T + (610 + dt_ns) * 1e-9) for n in range(12)]
    return [(abs(vals[i + 1] - vals[i]) - 0.2 * amp) * 1e6 for i in range(3, 11)]

def op_print(logpath, key):
    v = None
    for line in open(logpath):
        m = re.match(r'\s*' + re.escape(key) + r'\s*=\s*([-+0-9.eE]+)', line)
        if m: v = float(m.group(1))
    return v

def ac_gain(path, f0):
    txt = open(path).read().split('Values:', 1)[1]
    toks = []
    for line in txt.strip().splitlines():
        p = line.split()
        if len(p) == 2 and p[0].isdigit(): toks.append(p[1])
        elif len(p) == 1: toks.append(p[0])
    pts, i = [], 0
    while i < len(toks):
        fr = float(toks[i].split(',')[0]); i += 1
        a, b = toks[i].split(','); i += 1
        pts.append((fr, math.hypot(float(a), float(b))))
    f, g = min(pts, key=lambda r: abs(math.log10(r[0] / f0)))
    return 20 * math.log10(g)

def main():
    R = json.load(open(os.path.join(ROOT, 'results.json')))
    led = json.load(open(os.path.join(ROOT, 'ledger.json')))
    rows, stops, mism = {}, [], []
    for subj in SUBJ:
        for corn in CORN:
            k = f'{subj}_{corn}'
            e = {}
            for amp, atag in ((0.5, 'a05'), (1.0, 'a10')):
                t, out = read_tran(os.path.join(ROOT, 'decks', f'p1_sc_{k}_{atag}.raw'))
                e[atag] = {tag: e_steps(t, out, dt, amp)
                           for tag, dt in (('sample', 530), ('mid', 1500), ('long', 2500))}
            vos = (op_print(os.path.join(ROOT, 'logs', f'p1_fol_{k}.log'), 'v(out)') - 1.65) * 1e3
            gdb = ac_gain(os.path.join(ROOT, 'decks', f'p1_fol_{k}_ac.raw'), 1e4)
            sgn = [1.0 if j % 2 == 0 else -1.0 for j in range(8)]
            e05, e1 = e['a05']['long'], e['a10']['long']
            q_amp = [2 * (e1[j] - e05[j]) for j in range(8)]
            q_k0 = [e1[j] - sgn[j] * K0 * vos for j in range(8)]
            D = max(abs(e['a10']['sample'][j] - e1[j]) for j in range(8))
            tail = max(max(abs(e[a]['long'][j] - e[a]['mid'][j]) for j in range(8))
                       for a in ('a05', 'a10'))
            row = dict(Q_amp_uv=max(abs(x) for x in q_amp), Q_K0_uv=max(abs(x) for x in q_k0),
                D_uv=D, tail_absmax_uv=tail, vos_follower_mv=vos, gain_db_10k=gdb,
                legacy_dxmax_uv=max(abs(x) for x in e['a10']['sample']),
                long_dxmax_uv=max(abs(x) for x in e1),
                pairmean_long_uv=(statistics.mean(e1[0::2]) + statistics.mean(e1[1::2])) / 2)
            row['Q_discrepancy_uv'] = abs(row['Q_amp_uv'] - row['Q_K0_uv'])
            rows[k] = row
            if row['Q_discrepancy_uv'] > DISC: stops.append(f'{k} discrepancy')
            if tail > TAIL: stops.append(f'{k} tail')
            ref = R['phase1_rows'][k]
            for f in ('Q_amp_uv', 'Q_K0_uv', 'D_uv', 'legacy_dxmax_uv', 'long_dxmax_uv',
                      'pairmean_long_uv', 'Q_discrepancy_uv'):
                if abs(row[f] - ref[f]) > 0.05: mism.append(f'{k}.{f}: verify {row[f]} vs results {ref[f]}')
            if abs(row['tail_absmax_uv'] - max(ref['tail_absmax_a10_uv'], ref['tail_absmax_a05_uv'])) > 0.05:
                mism.append(f'{k}.tail mismatch')
            if abs(vos - ref['vos_follower_mv']) > 1e-6: mism.append(f'{k}.vos mismatch')
            if abs(gdb - ref['gain_db_10k']) > 0.01: mism.append(f'{k}.gain mismatch')
    if not (rows['candB_hot']['Q_amp_uv'] > LIM and rows['candB_hot']['Q_K0_uv'] > LIM):
        stops.append('candB_hot not G1 FAIL')
    for k in ('F5_cold', 'candB_cold'):
        r = rows[k]
        if not (r['Q_amp_uv'] <= LIM and r['Q_K0_uv'] <= LIM and r['D_uv'] <= LIM):
            stops.append(f'{k} cold control not PASS')
    verdict = 'PASS' if not stops else 'FAIL'
    out = dict(rows=rows, stop_reasons=stops, verdict=verdict,
               results_verdict=R['phase1_gate']['verdict'],
               verdict_match=verdict == R['phase1_gate']['verdict'],
               mismatches=mism, ledger_counts=led['counts'], caps=led['caps'],
               ledger_entries=len(led['entries']),
               all_entries_done=all(e['status'] == 'done' for e in led['entries']))
    json.dump(out, open(os.path.join(ROOT, 'verification.json'), 'w'), indent=1)
    for k, r in rows.items():
        print(f"{k:12s} Qamp={r['Q_amp_uv']:8.1f} QK0={r['Q_K0_uv']:8.1f} disc={r['Q_discrepancy_uv']:6.1f} "
              f"D={r['D_uv']:6.1f} tail={r['tail_absmax_uv']:5.1f} legacy={r['legacy_dxmax_uv']:8.1f} "
              f"Vos={r['vos_follower_mv']:+.3f}mV A={r['gain_db_10k']:.1f}dB")
    print('verdict', verdict, 'match', out['verdict_match'], 'mismatches', mism,
          'counts', led['counts'])
    return 0 if (out['verdict_match'] and not mism) else 1

if __name__ == '__main__':
    sys.exit(main())
