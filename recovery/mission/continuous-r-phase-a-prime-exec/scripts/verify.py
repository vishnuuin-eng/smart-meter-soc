#!/usr/bin/env python3
"""Independent verification of R Phase A' campaign. 0 ngspice.

Recomputes e_sample/e_mid/e_long, D, tail from the raw ascii files in decks/
with its own parser + linear interpolation (no harness2/numpy), then
K_j/midpoint/F1/F2/F3/F5/F6/E_comb from those + archived bv2 base/K, and
compares against results.json. Also checks ledger accounting, Vinj lines in
the .spice decks, and archived manifest hashes. Writes verification.json.
"""
import json, os, hashlib, statistics, bisect, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
MISSION = ROOT.parent
SGN = [1.0 if j % 2 == 0 else -1.0 for j in range(8)]
VOS_GATE = {'tt': 1.4935019086787626, 'cold': 2.256560945151009, 'hot': 1.4935019086787626}
F6_LO, F6_HI = 7.827430788906462, 31.309723155625846

def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def read_raw(path):
    txt = pathlib.Path(path).read_text()
    head, vals = txt.split('Values:', 1)
    nv = int([l for l in head.splitlines()
              if l.startswith('No. Variables')][0].split(':')[1])
    nums = [float(x) for x in vals.split()]
    stride = nv + 1
    assert len(nums) % stride == 0, (path, len(nums), stride)
    t = nums[1::stride]; out = nums[2::stride]  # col0=index,1=time,2=v(out)
    return t, out

def interp(xs, ys, x):
    i = bisect.bisect_left(xs, x)
    if i == 0: return ys[0]
    if i >= len(xs): return ys[-1]
    x0, x1, y0, y1 = xs[i-1], xs[i], ys[i-1], ys[i]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)

def e_steps(vals, amp=1.0):
    return [(abs(vals[i+1] - vals[i]) - 0.2 * amp) * 1e6 for i in range(3, 11)]

def deck_e(name):
    t, out = read_raw(ROOT / 'decks' / f'{name}.raw')
    T = 3286e-9; res = {}
    for tag, dt in (('sample', 530), ('mid', 1500), ('long', 2500)):
        vals = [interp(t, out, n * T + (610 + dt) * 1e-9) for n in range(12)]
        res[tag] = e_steps(vals)
    res['D'] = max(abs(a - b) for a, b in zip(res['sample'], res['long']))
    res['tail'] = max(abs(a - b) for a, b in zip(res['long'], res['mid']))
    return res

def rng_pct(xs):
    return (max(xs) - min(xs)) / statistics.mean(xs) * 100.0

def close(a, b, tol=1e-6):
    return abs(a - b) <= tol + 1e-9 * abs(b)

def main():
    R = json.loads((ROOT / 'results.json').read_text())
    led = json.loads((ROOT / 'ledger.json').read_text())
    bv2 = json.loads((MISSION / 'continuous-b-v2-exec/results.json').read_text())
    checks = []
    def chk(name, ok, detail=''):
        checks.append(dict(check=name, pass_=bool(ok), detail=str(detail)))
        print(('PASS' if ok else 'FAIL'), name, detail)
    # ledger
    chk('ledger counts = entries', led['counts']['total'] == len(led['entries']),
        f"{led['counts']} entries={len(led['entries'])}")
    chk('ledger within cap12', led['counts']['total'] <= 12, led['counts'])
    chk('contingency accounting',
        led['counts']['contingency'] == sum(e['contingency'] for e in led['entries'])
        and led['counts']['planned'] == sum(not e['contingency'] for e in led['entries']))
    chk('all entries done rc0',
        all(e['status'] == 'done' and e['rc'] == 0 for e in led['entries']))
    chk('results decks = ledger names',
        sorted(R['decks']) == sorted(e['name'] for e in led['entries']))
    # manifests
    for label in ('continuous-b-v2-exec', 'continuous-b-triple-exec'):
        root = MISSION / label; bad = []
        for line in (root / 'MANIFEST.sha256').read_text().splitlines():
            if not line.strip(): continue
            h, p = line.split(None, 1); p = p.strip().lstrip('./')
            if not (root / p).exists() or sha(root / p) != h: bad.append(p)
        chk(f'{label} manifest', not bad, f'mismatches={bad}')
    # per-deck raw recompute + Vinj line
    deck_re = {}
    for name, d in sorted(R['decks'].items()):
        spice = (ROOT / 'decks' / f'{name}.spice').read_text()
        vinj_line = [l for l in spice.splitlines() if l.startswith('Vinj ')][0]
        chk(f'{name} Vinj line', close(float(vinj_line.split()[-1]), d['vinj_v'], 1e-12),
            vinj_line)
        re_ = deck_e(name); deck_re[name] = re_
        ok = (all(close(a, b, 1e-6) for a, b in zip(re_['long'], d['e_long_uv']))
              and close(re_['D'], d['D_uv'], 1e-6)
              and close(re_['tail'], d['tail_absmax_uv'], 1e-6))
        chk(f'{name} raw e_long/D/tail recompute', ok,
            f"D={re_['D']:.4f} tail={re_['tail']:.4f}")
    # per-row recompute
    for k, row in sorted(R['rows'].items()):
        subj, ckey, d_mv = row['subj'], row['corner'], row['d_mv']
        tag = '05' if d_mv == 0.5 else '1'
        ep = deck_re[f'ap_inj_{subj}_{ckey}_ip{tag}']['long']
        em = deck_re[f'ap_inj_{subj}_{ckey}_im{tag}']['long']
        e_base = bv2['phaseA_reused'][k]['e_long_uv']
        vos = bv2['phaseA_reused'][k]['vos_fol_mv']; vg = VOS_GATE[ckey]
        kj = [SGN[j] * (ep[j] - em[j]) / (2 * d_mv) for j in range(8)]
        k_row = statistics.mean(kj)
        k_ev, k_od = statistics.mean(kj[0::2]), statistics.mean(kj[1::2])
        mid = [(ep[j] + em[j]) / 2 - e_base[j] for j in range(8)]
        m_max = max(abs(x) for x in mid)
        arch = bv2['phaseA_K_rows'].get(k)
        k_arch = arch['K_row_uv_per_mv'] if arch else k_row
        def Q(e, v, kk):
            return max(abs(e[j] - SGN[j] * kk * v) for j in range(8))
        f5 = max(abs(Q(ep, vos + d_mv, k_arch) - Q(e_base, vos, k_arch)),
                 abs(Q(em, vos - d_mv, k_arch) - Q(e_base, vos, k_arch)))
        tail_max = max(deck_re[f'ap_inj_{subj}_{ckey}_ip{tag}']['tail'],
                       deck_re[f'ap_inj_{subj}_{ckey}_im{tag}']['tail'])
        curv = m_max * (vg / d_mv) ** 2
        ec = max(abs(x - k_row) for x in kj) * vg + curv + tail_max
        vals = dict(K_row=k_row, F1ev=rng_pct(kj[0::2]), F1od=rng_pct(kj[1::2]),
                    m_max=m_max, F2=abs(k_ev - k_od) / 2 * vg, F3=curv,
                    F5=f5, E_comb=ec)
        ref = dict(K_row=row['K_row_uv_per_mv'], F1ev=row['F1_within_even_range_pct'],
                   F1od=row['F1_within_odd_range_pct'], m_max=row['midpoint_absmax_uv'],
                   F2=row['F2_parity_contrib_uv'], F3=row['F3_midpoint_err_uv'],
                   F5=row['F5_metric_uv'], E_comb=row['E_comb']['value_uv'])
        ok = all(close(vals[f], ref[f], 1e-6) for f in vals)
        chk(f'{k} K/F1/F2/F3/F5/E_comb recompute', ok,
            ' '.join(f'{f}={vals[f]:.4f}' for f in vals))
        if k == 'F5_hot':
            chk('F6 verdict recompute',
                row['F6']['verdict'] == ('PASS' if F6_LO <= m_max <= F6_HI else 'FAIL'),
                f"m_max={m_max:.4f} accept=[{F6_LO:.3f},{F6_HI:.3f}]")
    # gate consistency
    chk('gate verdict consistent',
        R['gate']['verdict'] == ('PASS' if R['gate']['complete_all_5_pairs']
                                 and not R['gate']['stopping_failures'] else 'FAIL'),
        R['gate']['verdict'])
    chk('holdout not run after stop (if stopped)',
        ('F5_tt' not in R['rows']) if R.get('stopped') else True,
        f"rows={sorted(R['rows'])}")
    out = dict(ngspice_invocations_by_verify=0,
               checks=checks, n_checks=len(checks),
               n_pass=sum(c['pass_'] for c in checks),
               verdict='PASS' if all(c['pass_'] for c in checks) else 'FAIL',
               gate_verdict=R['gate']['verdict'], counts=led['counts'])
    (ROOT / 'verification.json').write_text(json.dumps(out, indent=1) + '\n')
    print(f"verification {out['verdict']} {out['n_pass']}/{out['n_checks']} (0 ngspice)")

if __name__ == '__main__':
    main()
