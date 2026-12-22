#!/usr/bin/env python3
"""R diagnostic cap8 exact (offline11 REPORT.md sec2B), owner-approved cap8 only.

Decks verbatim sc_body (bv2.py via run_aprime.py import), amp=1, only
Vinj/write/options as stated; ledger pre-increment; order as listed;
any stopping gate FAIL stops the rest, spent counted, no retry,
contingency 0, F6 FAIL and Phase B147 HOLD unchanged whatever outcome.
Gates G0-G3 exactly as pre-registered; D<=500/tail<=50 (unchanged
500/500/50 limits) also stopping. Q reported (F5_hot known MUST-FAIL
control Q676, not a new gate). Limits 500/500/50 unchanged.
"""
import json, os, sys, time, hashlib, subprocess, difflib, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MISSION = os.path.dirname(ROOT)
spec = importlib.util.spec_from_file_location(
    'run_aprime', os.path.join(MISSION, 'continuous-r-phase-a-prime-exec',
                               'scripts', 'run_aprime.py'))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
H = A.H
import numpy as np
DECKS = os.path.join(ROOT, 'decks'); LOGS = os.path.join(ROOT, 'logs')
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
H.DECKS = DECKS; H.LOGS = LOGS
LEDGER = os.path.join(ROOT, 'ledger.json'); RESULTS = os.path.join(ROOT, 'results.json')
CAP = 8
# name, subj, cornerkey, vinj_mV, kind
PLAN = [
 ('diag_F5_hot_i0', 'F5', 'hot', 0.0, 'base'),
 ('diag_F5_hot_im01', 'F5', 'hot', -0.1, 'plain'),
 ('diag_F5_hot_im025', 'F5', 'hot', -0.25, 'plain'),
 ('diag_F5_hot_ip01', 'F5', 'hot', 0.1, 'plain'),
 ('diag_F5_hot_im04', 'F5', 'hot', -0.4, 'plain'),
 ('diag_F5_hot_im05_nodes', 'F5', 'hot', -0.5, 'nodes'),
 ('diag_F5_hot_im05_tight', 'F5', 'hot', -0.5, 'tight'),
 ('diag_C05_tt_i0', 'C05', 'tt', 0.0, 'base'),
]
OFF11 = json.load(open(os.path.join(MISSION, 'continuous-offline11-r-disposition',
                                    'results.json')))
PRED = OFF11['diagnostic_predictions_f5_hot']
F5E = OFF11['rows']['F5_hot']['e_uv_by_vinj_mv']
C05E = OFF11['rows']['C05_tt']['e_uv_by_vinj_mv']
# line at -0.5: base + slope(+0.5->+1)*(-0.5)
LINE_M05 = [F5E['0.0'][j] - 0.5 * (F5E['1.0'][j] - F5E['0.5'][j]) / 0.5
            for j in range(8)]
led = json.load(open(LEDGER)) if os.path.exists(LEDGER) else {
 'caps': {'total': CAP, 'contingency': 0},
 'counts': {'total': 0}, 'entries': [],
 'counting_rule': 'every ngspice invocation=1 vs cap8, pre-incremented before run, incl failures; contingency 0, no retry; unspent expires, no carry-over',
 'approval': 'owner approved R diagnostic cap8 only 2026-12-22 09:09 IST; offline11 REPORT.md sec2B exact decks/gates/stop; F6 FAIL retained, Phase B147 HOLD, limits 500/500/50 unchanged'}
R = json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}

def save():
    json.dump(led, open(LEDGER, 'w'), indent=1)
    json.dump(R, open(RESULTS, 'w'), indent=1)

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(65536), b''): h.update(b)
    return h.hexdigest()

def body_for(name, subj, ckey, vinj_mv, kind):
    corner, kw = A.CORNERS[ckey]
    body = A.sc_body(name, A.VAR[subj], corner, 1.0, vinj_mv * 1e-3, **kw)
    if kind == 'nodes':
        body = body.replace('v(out) v(n1) v(nb_cascn)',
                            'v(out) v(n1) v(nb_cascn) v(xota.na) v(xota.nd1) '
                            'v(xota.nd2) v(xota.nb) v(xota.no) v(xota.nt)')
    if kind == 'tight':
        body = body.replace('.options temp=125\n',
                            '.options temp=125\n.options reltol=1e-5 abstol=1e-12 vntol=1e-7\n')
        body = body.replace('.tran 0.5n 3.9432e-05 0 0.5n uic',
                            '.tran 0.5n 3.9432e-05 0 0.1n uic')
    return body

def selfcheck():
    checks = []
    for name, subj, ckey, vinj, kind in PLAN:
        body = body_for(name, subj, ckey, vinj, kind)
        refname = ('ap_inj_C05_tt_im05' if subj == 'C05' else
                   'ap_inj_F5_hot_ip05' if vinj > 0 else 'ap_inj_F5_hot_im05')
        refp = os.path.join(MISSION, 'continuous-r-phase-a-prime-exec',
                            'decks', refname + '.spice')
        ref = open(refp).read()
        diff = [l for l in difflib.unified_diff(ref.splitlines(),
                body.splitlines(), lineterm='')
                if l[:1] in '+-' and not l.startswith(('+++', '---'))]
        ok_new = ('+* amp=', '+Vinj ', '+Xota inp_ota', '+write ', '+diag_',
                  '+.options reltol', '+.tran ')
        ok_old = ('-* amp=', '-Vinj ', '-Xota ', '-write ', '-ap_inj_', '-.tran ')
        bad = [l for l in diff if not (l.startswith(ok_new) or l.startswith(ok_old))]
        checks.append({'deck': name, 'ref': refname, 'diff_lines': diff,
                       'unexpected': bad})
        print(f'selfcheck {name} vs {refname}: {len(diff)} diff unexpected={bad}',
              flush=True)
        if bad: raise SystemExit(f'STOP selfcheck {name}: {bad}; 0 spent')
    return checks

def run_one(name, subj, ckey, vinj, kind):
    if led['counts']['total'] >= CAP:
        raise SystemExit(f'STOP cap8 before {name}')
    led['counts']['total'] += 1
    entry = {'n': led['counts']['total'], 'name': name, 'kind': 'ngspice',
             'status': 'running', 't_start': time.time()}
    led['entries'].append(entry); save()  # pre-increment BEFORE invocation
    print(f"[cap {led['counts']['total']}/8] {name}", flush=True)
    body = body_for(name, subj, ckey, vinj, kind)
    p = os.path.join(DECKS, name + '.spice'); open(p, 'w').write(body)
    t0 = time.time()
    try:
        r = subprocess.run([H.NGSPICE, '-b', p], cwd=DECKS,
                           capture_output=True, text=True, timeout=1800)
        log = r.stdout + r.stderr; rc = r.returncode
    except subprocess.TimeoutExpired as ex:
        log = ((ex.stdout or b'').decode(errors='replace')
               if isinstance(ex.stdout, bytes) else (ex.stdout or '')) + '\nTIMEOUT\n'
        rc = 'timeout'
    open(os.path.join(LOGS, name + '.log'), 'w').write(log)
    entry['status'] = 'done'; entry['rc'] = rc
    entry['wall_s'] = round(time.time() - t0, 3); save()
    if rc != 0:
        return {'error': f'ngspice rc={rc}', 'rc': rc, 'wall_s': entry['wall_s']}
    try:
        names, rows = H.read_raw(os.path.join(DECKS, name + '.raw'))
        tt = rows[:, 0]; outv = rows[:, names.index('v(out)')]  # read_raw arr col == names index
        out = {}; T = 3286e-9
        for tag, dt in (('sample', 530), ('mid', 1500), ('long', 2500)):
            vals = np.interp([n * T + (610 + dt) * 1e-9 for n in range(12)], tt, outv)
            out[f'out_{tag}_v'] = [float(x) for x in vals]
            out[f'e_{tag}_uv'] = A.e_steps(vals, 1.0)
        extra = {}
        if kind == 'nodes':
            for node in ('v(xota.na)', 'v(xota.nd1)', 'v(xota.nd2)',
                         'v(xota.nb)', 'v(xota.no)', 'v(xota.nt)',
                         'v(n1)', 'v(nb_cascn)'):
                col = rows[:, names.index(node)]
                extra[node] = {
                    tag: [float(x) for x in np.interp(
                        [n * T + (610 + dt) * 1e-9 for n in range(12)], tt, col)]
                    for tag, dt in (('sample', 530), ('mid', 1500), ('long', 2500))}
    except Exception as e:
        return {'error': f'extraction {type(e).__name__}: {e}', 'rc': rc,
                'wall_s': entry['wall_s']}
    tail = [out['e_long_uv'][j] - out['e_mid_uv'][j] for j in range(8)]
    corner, kw = A.CORNERS[ckey]
    return dict(subj=subj, corner=ckey, vinj_mv=vinj, kind=kind, rc=rc,
                wall_s=entry['wall_s'],
                D_uv=float(max(abs(a - b) for a, b in
                               zip(out['e_sample_uv'], out['e_long_uv']))),
                tail_uv=[float(x) for x in tail],
                tail_absmax_uv=float(max(abs(x) for x in tail)),
                dxmax_long_uv=float(max(abs(x) for x in out['e_long_uv'])),
                nodes=extra, **out)

def pred(vinj):
    return PRED[str(vinj)]

def gate_after(name):
    """Determinable stopping-gate parts after this deck. Returns fails list."""
    d = R['decks'][name]; fails = []
    if 'error' in d:
        return [f'{name}: {d["error"]} (contingency 0, no retry) STOP']
    e = d['e_long_uv']
    if d['D_uv'] > 500: fails.append(f'{name}: D {d["D_uv"]:.3f}uV >500')
    if d['tail_absmax_uv'] > 50:
        fails.append(f'{name}: tail {d["tail_absmax_uv"]:.3f}uV >50')
    g = R.setdefault('gates', {})
    if name == 'diag_F5_hot_i0':
        dev = [e[j] - F5E['0.0'][j] for j in range(8)]
        g['G0_deck1'] = dict(dev_uv=dev, absmax_uv=max(abs(x) for x in dev),
                             limit_uv=5, verdict='PASS' if max(abs(x) for x in dev) <= 5 else 'FAIL')
        if g['G0_deck1']['verdict'] == 'FAIL':
            fails.append(f'G0 deck1 base dev {g["G0_deck1"]["absmax_uv"]:.3f}uV >5 STOP')
    if name in ('diag_F5_hot_im01', 'diag_F5_hot_im025'):
        v = -0.1 if name.endswith('im01') else -0.25
        rows = []
        for j in range(0, 8, 2):
            un = pred(v)[j]['unshifted_uv']; sh = pred(v)[j]['shifted_even_uv']
            rows.append(dict(j=j, e_uv=e[j], unshifted_uv=un, shifted_uv=sh,
                             dev_unshifted_uv=e[j] - un,
                             below_shifted_uv=sh - e[j],
                             pass_=bool(abs(e[j] - un) <= 10 and sh - e[j] >= 50)))
        key = 'G1_' + name
        g[key] = dict(rows=rows, verdict='PASS' if all(r['pass_'] for r in rows) else 'FAIL')
        if g[key]['verdict'] == 'FAIL':
            fails.append(f'G1 {name} even-j threshold FAIL {rows} STOP')
    if name == 'diag_F5_hot_ip01':
        rows = [dict(j=j, e_uv=e[j], line_uv=pred(0.1)[j]['unshifted_uv'],
                     dev_uv=e[j] - pred(0.1)[j]['unshifted_uv']) for j in range(8)]
        g['G1_deck4'] = dict(rows=rows,
                             absmax_dev_uv=max(abs(r['dev_uv']) for r in rows),
                             verdict='PASS' if max(abs(r['dev_uv']) for r in rows) <= 10 else 'FAIL')
        if g['G1_deck4']['verdict'] == 'FAIL':
            fails.append(f'G1 deck4 +side dev {g["G1_deck4"]["absmax_dev_uv"]:.3f}uV >10 STOP')
    if name == 'diag_F5_hot_im04':
        shift = [e[j] - pred(-0.4)[j]['unshifted_uv'] for j in range(8)]
        g['G2'] = dict(shift_uv=shift, shift_0_uv=shift[0], shift_6_uv=shift[6],
                       verdict='PASS' if shift[0] <= 25 and shift[6] >= 50 else 'FAIL')
        if g['G2']['verdict'] == 'FAIL':
            fails.append(f'G2 onset shift0={shift[0]:.3f} (<=25) shift6={shift[6]:.3f} (>=50) FAIL STOP')
    if name == 'diag_F5_hot_im05_nodes':
        dev = [e[j] - F5E['-0.5'][j] for j in range(8)]
        nodes = {}
        for node, series in d['nodes'].items():
            nodes[node] = {f'H{k}_{tag}_v': series[tag][k]
                           for k in (2, 4) for tag in ('sample', 'mid', 'long')}
        g['G0_deck6'] = dict(dev_uv=dev, absmax_uv=max(abs(x) for x in dev),
                             limit_uv=1, nodes_H2_H4=nodes,
                             verdict='PASS' if max(abs(x) for x in dev) <= 1 else 'FAIL')
        if g['G0_deck6']['verdict'] == 'FAIL':
            fails.append(f'G0 deck6 reproduction dev {g["G0_deck6"]["absmax_uv"]:.3f}uV >1 STOP')
    if name == 'diag_F5_hot_im05_tight':
        shift = [e[j] - LINE_M05[j] for j in range(8)]
        even = [shift[j] for j in range(0, 8, 2)]
        # onset: level dev vs unshifted prediction 2*base-plus05 archived levels
        def levels(p):
            names, rows = H.read_raw(p); T = 3286e-9
            return np.interp([k * T + 3110e-9 for k in range(12)],
                             rows[:, 0], rows[:, names.index('v(out)')])
        base = levels(os.path.join(MISSION, 'continuous-b-triple-exec',
                                   'decks', 'p1_sc_F5_hot_a10.raw'))
        plus = levels(os.path.join(MISSION, 'continuous-r-phase-a-prime-exec',
                                   'decks', 'ap_inj_F5_hot_ip05.raw'))
        dev_uv = [(d['out_long_v'][k] - (2 * base[k] - plus[k])) * 1e6
                  for k in range(12)]
        onset = next((k for k in range(12) if dev_uv[k] >= 50), None)
        g['G3'] = dict(shift_uv=shift, even_shift_uv=even,
                       even_dev_from_124p6_uv=[x - 124.6 for x in even],
                       level_dev_uv=[float(x) for x in dev_uv],
                       onset_H_index=onset,
                       verdict='PASS' if all(abs(x - 124.6) <= 10 for x in even)
                       and onset == 4 else 'FAIL')
        if g['G3']['verdict'] == 'FAIL':
            fails.append(f'G3 numerical even_shift={even} onset_H={onset} FAIL STOP Phase B path')
    if name == 'diag_C05_tt_i0':
        dev = [e[j] - C05E['0.0'][j] for j in range(8)]
        g['G0_deck8'] = dict(dev_uv=dev, absmax_uv=max(abs(x) for x in dev),
                             limit_uv=5, verdict='PASS' if max(abs(x) for x in dev) <= 5 else 'FAIL')
        if g['G0_deck8']['verdict'] == 'FAIL':
            fails.append(f'G0 deck8 C05 base dev {g["G0_deck8"]["absmax_uv"]:.3f}uV >5 STOP')
    return fails

def reextract(name, subj, ckey, vinj, kind):
    # Re-extract from EXISTING raw (0 ngspice). Used only for the disclosed
    # column-index extraction defect on deck1 (read_raw arr col == names
    # index; original code added +1 and read v(n1) as v(out)).
    names, rows = H.read_raw(os.path.join(DECKS, name + '.raw'))
    tt = rows[:, 0]; outv = rows[:, names.index('v(out)')]
    out = {}; T = 3286e-9
    for tag, dt in (('sample', 530), ('mid', 1500), ('long', 2500)):
        vals = np.interp([n * T + (610 + dt) * 1e-9 for n in range(12)], tt, outv)
        out[f'out_{tag}_v'] = [float(x) for x in vals]
        out[f'e_{tag}_uv'] = A.e_steps(vals, 1.0)
    tail = [out['e_long_uv'][j] - out['e_mid_uv'][j] for j in range(8)]
    old = R['decks'][name]
    new = dict(old); new.update(out)
    new['D_uv'] = float(max(abs(a - b) for a, b in zip(out['e_sample_uv'], out['e_long_uv'])))
    new['tail_uv'] = [float(x) for x in tail]
    new['tail_absmax_uv'] = float(max(abs(x) for x in tail))
    new['dxmax_long_uv'] = float(max(abs(x) for x in out['e_long_uv']))
    new['extraction_correction'] = dict(
        defect='column index +1 read v(n1) as v(out); read_raw arr col == names index',
        original_e_long_uv=old['e_long_uv'], original_out_long_v=old['out_long_v'],
        corrected_from_existing_raw=True, extra_ngspice=0)
    R['decks'][name] = new
    R.setdefault('extraction_defects', []).append(
        dict(deck=name, defect=new['extraction_correction']['defect'],
             original_gate='G0_deck1 FAIL on erroneous extraction, superseded by corrected extraction of same raw; no result retry, no extra invocation'))
    R.get('gates', {}).pop('G0_deck1', None)
    R.pop('stopped', None); R.pop('gate', None)
    save()
    print(f're-extracted {name} from existing raw (0 ngspice) e_long={new["e_long_uv"]}', flush=True)

def main():
    checks = selfcheck()
    if 'diag_F5_hot_i0' in R.get('decks', {}) and \
            'extraction_correction' not in R['decks']['diag_F5_hot_i0']:
        reextract('diag_F5_hot_i0', 'F5', 'hot', 0.0, 'base')
    R.setdefault('phase0', dict(
        approval=led['approval'], cap=CAP, contingency=0,
        plan=[list(p) for p in PLAN],
        selfcheck=[{k: c[k] for k in ('deck', 'ref', 'unexpected')} for c in checks],
        hashes=dict(
            offline11_report_sha256=sha(os.path.join(
                MISSION, 'continuous-offline11-r-disposition', 'REPORT.md')),
            offline11_results_sha256=sha(os.path.join(
                MISSION, 'continuous-offline11-r-disposition', 'results.json')),
            run_aprime_sha256=sha(os.path.join(
                MISSION, 'continuous-r-phase-a-prime-exec', 'scripts', 'run_aprime.py')),
            harness2_sha256=sha(os.path.join(
                MISSION, 'day2-shared-bias', 'scripts', 'harness2.py'))),
        predictions=PRED, line_minus05_uv=LINE_M05,
        retained='F6 FAIL retained; Phase B147 HOLD whatever outcome; adoption/architecture/freeze HOLD; F5 preferred research, candB fallback; fnoicor=1/20mV/tt sigma FAIL retained; limits 500/500/50 unchanged; PPA unchanged die 3.3x3.3 logic 1.037 SRAM 3.109 AFE 4.77mW FW 14718B'))
    R.setdefault('decks', {}); R.setdefault('gates', {})
    save()
    if R.get('stopped'):
        print('already stopped:', R['stopped']); return
    stopping = []
    for name, subj, ckey, vinj, kind in PLAN:
        if name in R['decks']:
            print(f'{name} already done, skip (no re-spend)', flush=True)
            stopping = gate_after(name); save()
            if stopping: break
            continue
        R['decks'][name] = run_one(name, subj, ckey, vinj, kind); save()
        d = R['decks'][name]
        print(' done', name, 'ERROR ' + d['error'] if 'error' in d else
              f"e_long={[round(x,2) for x in d['e_long_uv']]} D={d['D_uv']:.2f} "
              f"tail={d['tail_absmax_uv']:.2f}", flush=True)
        stopping = gate_after(name); save()
        print(' gates so far:', {k: v.get('verdict') for k, v in R['gates'].items()},
              'fails:', stopping, flush=True)
        if stopping:
            R['stopped'] = stopping
            print('STOPPING GATE FAILURE - remaining decks not run, unspent expires',
                  flush=True)
            break
    complete = len([n for n, *_ in PLAN if n in R['decks']
                    and 'error' not in R['decks'][n]]) == CAP
    # G0 overall
    g = R['gates']
    g0_parts = [g.get(k, {}).get('verdict') for k in
                ('G0_deck1', 'G0_deck6', 'G0_deck8')]
    R['gate'] = dict(
        verdict='PASS' if complete and not stopping else 'FAIL',
        complete_all_8=complete, stopping_failures=stopping,
        spent=led['counts']['total'], cap=CAP,
        expired_unspent=CAP - led['counts']['total'],
        G0='PASS' if g0_parts == ['PASS'] * 3 else
           ('FAIL' if 'FAIL' in g0_parts else 'INCOMPLETE ' + str(g0_parts)),
        G1='PASS' if [g.get(k, {}).get('verdict') for k in
                      ('G1_diag_F5_hot_im01', 'G1_diag_F5_hot_im025', 'G1_deck4')]
           == ['PASS'] * 3 else 'see gates',
        G2=g.get('G2', {}).get('verdict', 'not run'),
        G3=g.get('G3', {}).get('verdict', 'not run'),
        phaseB147='HOLD unchanged whatever outcome; diagnostic only licenses writing A-double-prime fence set for fresh owner decision',
        retained=R['phase0']['retained'])
    save()
    print('GATE', json.dumps(R['gate'], indent=1), flush=True)

if __name__ == '__main__':
    main()
