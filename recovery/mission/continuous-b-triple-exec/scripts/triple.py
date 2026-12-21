#!/usr/bin/env python3
"""B triple-gate campaign cap177, owner approved 2026-12-22 00:42 IST
('B triple-gate cap177'). Proposal: ../continuous-b-redesign/REPORT.md
sec2 extraction/gates, sec5 cold spec, sec6 budget. Limits 500/500/0.70
unchanged, dual reporting legacy. Adoption HOLD, F5 preferred research,
candB fallback, fnoicor=1 FAIL + 20mV FAIL retained. No push/ZIP/state
edits (parent).

Phase1 cap30: amplitude-scaling long-settle SC 3 subjects
(F5/candB/C05) x 3 corners (tt typical V3.3, cold ss V3.0 T-40,
hot ff V3.6 T125) x 2 amplitudes (0.5x,1x) = 18; follower+AC-gain
3x3 = 9; contingency 3 (infra/extraction failure only).
Extraction (proposal sec2): phi2 2600ns, period 3286ns, rst 200us,
t_sample=phi2+530ns, t_mid=phi2+1500ns, t_long=phi2+2500ns, linear
interp, endpoints samples 4..11, steps dx[3:] (8 steps), parity
s_j=+1 even j / -1 odd j, K0=666.7 uV/mV.
 e_j(t,amp) = (|dx_j(t,amp)| - 0.2*amp) uV ; amp=1 vin 1.25<->2.05,
 amp=0.5 vin 1.45<->1.85 (Cs/Cf=0.5, output step 0.2*amp).
 Amplitude solve at t_long: e(amp)=q_j*amp + s_j*K*Vos =>
 q_j = 2*(e1-e05), s_j*K*Vos = 2*e05-e1. Q_amp=max_j|q_j|.
 K0 method: qK_j = e1_long_j - s_j*K0*Vos_follower, Q_K0=max|qK_j|
 (dual: also with SC-deck op Vos, prior precedent).
 D = max_j |e1_sample_j - e1_long_j| (0.5x reported too).
 Tail fence per deck: max_j|e_long_j-e_mid_j| <= 50uV else invalid.
 Pairmean long 1x reported, never gated alone.
 K fence: A from follower/AC deck (L-servo precedent, gain at 10kHz
 primary, 1kHz dual); A<40dB => K0 alone not trusted, amplitude q
 required (this phase provides it), flagged per row.
Stop rules (Phase2 unauthorised if any): |Q_amp-Q_K0|>50uV any
subject/corner; candB-hot not G1 FAIL (Q>500, both methods);
F5-cold or candB-cold not G1/G2 PASS (both Q methods + D);
tail fence tripped any deck.
Phase2 cap147 ONLY Phase1 PASS AND explicit owner cold-spec pick
(proposal sec5) recorded. Approval message 'B triple-gate cap177'
contains no cold pick; records searched (APPROVAL_LEDGER.json,
CURRENT_STATE.json, NEXT_ACTION.md, TASK_QUEUE.json, CONTINUOUS_*.md)
show cold pick still pending => Phase2 BLOCKED, not executed, no
pick invented. This script has no Phase2 stage.
Ledger: every ngspice invocation counted vs phase1 cap30 / total
cap177, pre-incremented before launch, incl failures/repeats.
Pre-campaign `ngspice --version` probe by executor counted
fail-closed as 1 contingency infra entry (no circuit evaluated).
Subjects/bias verbatim from continuous-b-a2-exec/scripts/ba2.py
(VAR, bias_subckt); harness2 deck primitives reused.
"""
import json, math, os, sys, time, hashlib, statistics, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MISSION = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(MISSION, 'day2-shared-bias', 'scripts'))
import numpy as np
import harness2 as H
from harness2 import GEOM, as_dict, hdr, prints, NGSPICE
H.DECKS = os.path.join(ROOT, 'decks'); H.LOGS = os.path.join(ROOT, 'logs')
os.makedirs(H.DECKS, exist_ok=True); os.makedirs(H.LOGS, exist_ok=True)
LEDGER = os.path.join(ROOT, 'ledger.json'); RESULTS = os.path.join(ROOT, 'results.json')
CAPS = {'total': 177, 'phase1': 30, 'phase2': 147, 'phase1_contingency': 3}
K0 = 666.7; LIM = 500.0; TAIL_LIM = 50.0; DISC_LIM = 50.0
LOCK = threading.Lock()
led = json.load(open(LEDGER)) if os.path.exists(LEDGER) else {
 'caps': CAPS, 'counts': {'total': 0, 'phase1': 0, 'phase2': 0, 'phase1_contingency': 0},
 'entries': [],
 'counting_rule': 'every ngspice invocation=1 vs total177 and phase cap, pre-incremented, incl failures/repeats/contingency; phase1 cap30 (18 SC + 9 follower/AC + 3 contingency infra/extraction only); phase2 cap147 only Phase1 PASS + explicit owner cold-spec pick sec5',
 'approval': "owner 2026-12-22 00:42 IST 'B triple-gate cap177'; proposal continuous-b-redesign/REPORT.md; limits 500/500/0.70 unchanged; adoption HOLD; F5 preferred, candB fallback; fnoicor1/20mV FAIL retained",
 'cold_pick_search': 'no explicit owner cold-spec pick in approval message or records (APPROVAL_LEDGER/CURRENT_STATE/NEXT_ACTION/TASK_QUEUE/CONTINUOUS_*.md: cold pick pending) => Phase2 BLOCKED per proposal sec5/6, pick not invented'}
R = json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}

def save():
    with LOCK:
        json.dump(led, open(LEDGER, 'w'), indent=1)
        json.dump(R, open(RESULTS, 'w'), indent=1)

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(65536), b''): h.update(b)
    return h.hexdigest()

def reserve(name, phase, contingency=False, reason=None):
    with LOCK:
        if led['counts']['total'] >= CAPS['total']:
            raise SystemExit(f"STOP total cap177 before {name}")
        if led['counts'][phase] >= CAPS[phase]:
            raise SystemExit(f"STOP {phase} cap{CAPS[phase]} before {name}")
        if contingency and led['counts'][phase + '_contingency'] >= CAPS[phase + '_contingency']:
            raise SystemExit(f"STOP {phase} contingency exhausted before {name}")
        led['counts']['total'] += 1; led['counts'][phase] += 1
        if contingency: led['counts'][phase + '_contingency'] += 1
        e = {'n_total': led['counts']['total'], 'n_phase': led['counts'][phase],
             'name': name, 'phase': phase, 'kind': 'ngspice',
             'contingency': bool(contingency), 'reason': reason,
             'status': 'running', 't_start': time.time()}
        led['entries'].append(e); json.dump(led, open(LEDGER, 'w'), indent=1)
        return e

def run_deck(name, body, phase='phase1', timeout=900, contingency=False, reason=None):
    entry = reserve(name, phase, contingency, reason)
    print(f"[{phase} {led['counts'][phase]}/{CAPS[phase]} total {led['counts']['total']}/177] {name}", flush=True)
    p = os.path.join(H.DECKS, name + '.spice'); open(p, 'w').write(body)
    t0 = time.time()
    try:
        r = subprocess.run([NGSPICE, '-b', p], cwd=H.DECKS, capture_output=True, text=True, timeout=timeout)
        log = r.stdout + r.stderr; rc = r.returncode
    except subprocess.TimeoutExpired as ex:
        log = ((ex.stdout or b'').decode(errors='replace') if isinstance(ex.stdout, bytes) else (ex.stdout or '')) + '\nTIMEOUT\n'; rc = 'timeout'
    open(os.path.join(H.LOGS, name + '.log'), 'w').write(log)
    with LOCK:
        entry['status'] = 'done'; entry['rc'] = rc; entry['wall_s'] = round(time.time() - t0, 3)
        json.dump(led, open(LEDGER, 'w'), indent=1)
    if rc != 0: print(f"  !! {name} rc={rc}", flush=True)
    return log, time.time() - t0

# ---- bias variants verbatim from ba2.py (continuous-reg-cold-exec lineage) ----
def bias_subckt(s, name='bias_x'):
    d = as_dict(s); Wf, Lf = d['Wfold'], d['Lfold']; Wr = Wf / 5.0
    fw = d.get('Wref_finger', Wr / 2); fm = int(round(Wr / fw))
    ref = lambda nm, d_, g, ss, b: (f"X{nm} {d_} {g} {ss} {b} nfet_03v3 w={fw:g}u l={Lf:g}u m={fm} par={fm}")
    mode = d.get('bias_mode', 'R'); scale = d.get('src_scale', 1.0); sink = d.get('sink_scale', 1.0)
    L = [f".subckt {name} vdd vss pb_tail pb_fold nb_cascn pb_cascp",
         "Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
         ref('mbnr', 'pb_fold', 'pb_fold', 'vss', 'vss')]
    if mode == 'R': L.append(f"Rnb nb_cascn vdd {d['Rnb_k']:g}k")
    elif mode == 'REG': L.append(f"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w={10*scale:g}u l=2u m=1 par=1")
    if mode == 'REG':
        mw, mm = d.get('mbncs_finger', (10, int(round(d['Wmbncs'] / 10))))
        L.append(f"Xmbncs nb_cascn nb_cascn nx nx nfet_03v3 w={mw:g}u l=4u m={mm} par={mm}")
        rm = d.get('mbnref_m', fm)
        L.append(f"Xmbnref nx nx vss vss nfet_03v3 w={fw:g}u l={Lf:g}u m={rm} par={rm}")
        if d.get('clamp'):
            L.append("Xmcl1 nb_cascn nb_cascn ncl vss nfet_03v3 w=10u l=2u m=2 par=2")
            L.append("Xmcl2 ncl ncl vss vss nfet_03v3 w=11u l=4u m=1 par=1")
        L.append("Xmbpref px px vdd vdd pfet_03v3 w=10u l=2u m=3 par=3")
        pm = d.get('mbpcs_m', 12)
        L.append(f"Xmbpcs pb_cascp pb_cascp px px pfet_03v3 w=10u l=4u m={pm} par={pm}")
    else:
        L.append(H._dev('mbncs', 'nb_cascn', 'nb_cascn', 'nx', 'vss', 'nfet_03v3', d['Wmbncs'], 4))
        L.append(ref('mbnref', 'nx', 'pb_fold', 'vss', 'vss'))
        L.append("Xmbpref px pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1")
        L.append("Xmbpcs pb_cascp pb_cascp px vdd pfet_03v3 w=10u l=4u m=4 par=4")
    if mode == 'R': L.append(f"Rpb pb_cascp vss {d.get('Rpb_k', 162.):g}k")
    elif mode == 'REG': L.append(f"Xsrcp pb_cascp pb_fold vss vss nfet_03v3 w={fw*sink:g}u l={Lf:g}u m={fm} par={fm}")
    L.append(".ends " + name)
    return "\n".join(L) + "\n"
H.bias_subckt = bias_subckt
C = as_dict(GEOM['C']); Bgeom = {**as_dict(GEOM['B']), 'Wref_finger': 10.}
F5 = {**C, 'Wmsrc': 30., 'Wmcasc': 120., 'Rnb_k': 140.}
C05 = {**F5, 'bias_mode': 'REG', 'Wmbncs': 120., 'src_scale': 0.5}
VAR = {'F5': F5, 'candB': Bgeom, 'C05': C05}
CORNERS = [('tt', 'typical', dict(vdd=3.3)), ('cold', 'ss', dict(vdd=3.0, temp=-40)),
           ('hot', 'ff', dict(vdd=3.6, temp=125))]
OPKEYS = ['i(vdd)', 'v(out)', 'v(pb_fold)', 'v(pb_tail)', 'v(nb_cascn)', 'v(pb_cascp)',
          'v(xota.nt)', 'v(xota.nd1)', 'v(xota.nd2)', 'v(xota.na)', 'v(xota.nb)', 'v(xota.no)']

def op_fields(log, vdd):
    t = prints(log, OPKEYS)
    return dict(idd_ua=-t.get('i(vdd)', 0) * 1e6, power_mw=-t.get('i(vdd)', 0) * vdd * 1e3,
        vout_v=t.get('v(out)'), offset_mv=(t.get('v(out)', 1.65) - 1.65) * 1e3,
        pb_fold_v=t.get('v(pb_fold)'), pb_tail_v=t.get('v(pb_tail)'),
        nb_cascn_v=t.get('v(nb_cascn)'), pb_cascp_v=t.get('v(pb_cascp)'),
        nd1_v=t.get('v(xota.nd1)'), na_v=t.get('v(xota.na)'),
        na_minus_nd1_mv=(t.get('v(xota.na)', 0) - t.get('v(xota.nd1)', 0)) * 1e3)

def e_steps(vals, amp):
    return [float((abs(vals[i + 1] - vals[i]) - 0.2 * amp) * 1e6) for i in range(3, 11)]

def sc_deck(name, s, corner, amp, vdd=3.3, temp=None):
    """Long-settle SC Int1, ba2 sc_deck long_settle timing; vin swing
    1.65+-0.4*amp (amp=1 identical to ba2 controls)."""
    T = 3286e-9; lo, hi = 1.65 - 0.4 * amp, 1.65 + 0.4 * amp
    pwl = [f'0 {hi:g}']
    for k in range(1, 12):
        vin = hi if k % 2 == 0 else lo; prev = lo if k % 2 == 0 else hi
        pwl.append(f"{k*T*1e9:.3f}n {prev:g}"); pwl.append(f"{k*T*1e9+1:.3f}n {vin:g}")
    pwl.append(f"{12*T*1e9:.3f}n {lo:g}")
    body = hdr(corner, name, temp=temp) + H.circuit(s, vdd) + f"""
* amp={amp} long_settle phi2_2600ns period3286ns rst200u
Vcm vcm 0 1.65
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cs ns nb1 2p
Cd nd nb1 2p
Cf out n1 4p
Cl out 0 1p
.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
S1 ns vin phi1 0 swmod
S2 ns vcm phi2 0 swmod
S3 nb1 vcm phi1 0 swmod
S1d nd vdac phi1 0 swmod
S2d nd vcm phi2 0 swmod
S4 nb1 n1 phi2 0 swmod
Srst out n1 rst 0 swmod
Vin vin 0 PWL({' '.join(pwl)})
Vdac vdac 0 1.65
Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 534n {T*1e9:.4f}n)
Vphi2 phi2 0 PULSE(0 3.3 610n 2n 2n 2600n {T*1e9:.4f}n)
Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n 200u)
.ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65
.tran 0.5n {12*T:.6g} 0 0.5n uic
.control
set numdgt=10
op
print {' '.join(OPKEYS)}
run
set filetype=ascii
write {H.DECKS}/{name}.raw v(out) v(n1) v(nb_cascn)
.endc
.end
"""
    log, wall = run_deck(name, body)
    names, rows = H.read_raw(os.path.join(H.DECKS, name + '.raw'))
    tt, outv, n1v = rows[:, 0], rows[:, 1], rows[:, 2]
    out = {}
    for tag, dt in (('sample', 530), ('mid', 1500), ('long', 2500)):
        vals = np.interp([n * T + (610 + dt) * 1e-9 for n in range(12)], tt, outv)
        out[f'out_{tag}_v'] = [float(x) for x in vals]
        out[f'e_{tag}_uv'] = e_steps(vals, amp)
    n1s = np.interp([n * T + (610 + 530) * 1e-9 for n in range(12)], tt, n1v)
    tail = [out['e_long_uv'][j] - out['e_mid_uv'][j] for j in range(8)]
    r = dict(corner=corner, temp_c=temp, vdd=vdd, amp=amp, wall_s=wall,
        dxmax_sample_uv=float(max(abs(x) for x in out['e_sample_uv'])),
        dxmax_long_uv=float(max(abs(x) for x in out['e_long_uv'])),
        tail_uv=[float(x) for x in tail],
        tail_absmax_uv=float(max(abs(x) for x in tail)),
        tail_pass=bool(max(abs(x) for x in tail) <= TAIL_LIM),
        n1_err_mv=float((np.mean(n1s[4:]) - 1.65) * 1e3), **out)
    r.update(op_fields(log, vdd)); return r

def fol_ac_deck(name, s, corner, vdd=3.3, temp=None):
    """One invocation: follower op (Vos) + L-servo AC gain (A), two OTA
    instances sharing bias (gate-only bias loads). AC precedent
    harness2.ac_eval: Va/Vb +-0.5, Cac 10n, Lservo 100, gain at 10kHz."""
    body = hdr(corner, name, temp=temp) + H.circuit(s, vdd) + f"""
* follower Vos (Xota) + L-servo AC gain (Xota2), shared bias
Vin inp 0 DC 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
Va inp2 0 DC 1.65 AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn2 10n
Lservo out2 inn2 100
Xota2 inp2 inn2 out2 vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl2 out2 0 1p
.control
set numdgt=10
op
print {' '.join(OPKEYS)} v(out2)
ac dec 20 1k 10g
setplot ac1
set filetype=ascii
write {H.DECKS}/{name}_ac.raw v(out2)
.endc
.end
"""
    log, wall = run_deck(name, body)
    txt = open(os.path.join(H.DECKS, name + '_ac.raw')).read()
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
    def gain_at(f0):
        f, g = min(pts, key=lambda r: abs(math.log10(r[0] / f0)))
        return f, abs(g), 20 * math.log10(abs(g))
    f10, a10, db10 = gain_at(1e4); f1, a1, db1 = gain_at(1e3)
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
    r = dict(corner=corner, temp_c=temp, vdd=vdd, wall_s=wall,
        gain_db_10k=db10, gain_lin_10k=a10, gain_freq_10k_hz=f10,
        gain_db_1k=db1, gain_lin_1k=a1, gbw_hz=gbw, pm_deg=pm,
        k_fence_A_lt_40db=bool(db10 < 40.0),
        k_candidate_uv_per_mv=(1000.0 / 1.5) * a10 / (a10 + 1.5))
    t = prints(log, OPKEYS + ['v(out2)'])
    r.update(idd_ua_both_ota=-t.get('i(vdd)', 0) * 1e6,
        vos_mv=(t.get('v(out)', 1.65) - 1.65) * 1e3, vout_follower_v=t.get('v(out)'),
        vout_servo_v=t.get('v(out2)'), pb_fold_v=t.get('v(pb_fold)'),
        pb_tail_v=t.get('v(pb_tail)'), nb_cascn_v=t.get('v(nb_cascn)'),
        pb_cascp_v=t.get('v(pb_cascp)'), nd1_v=t.get('v(xota.nd1)'),
        na_v=t.get('v(xota.na)'),
        na_minus_nd1_mv=(t.get('v(xota.na)', 0) - t.get('v(xota.nd1)', 0)) * 1e3)
    return r

def batch(jobs, workers=3):
    def one(k, fn):
        try: return k, fn()
        except SystemExit: raise
        except Exception as e: return k, {'error': f'{type(e).__name__}: {e}'}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(lambda j: one(*j), jobs))

def phase1():
    # fail-closed: count pre-campaign version probe once
    if not any(e['name'] == 'ngspice_version_check_pre_campaign' for e in led['entries']):
        e = reserve('ngspice_version_check_pre_campaign', 'phase1', contingency=True,
                    reason='executor ngspice --version probe before campaign; no circuit evaluated; counted fail-closed vs contingency')
        with LOCK:
            e['status'] = 'done'; e['rc'] = 0; e['wall_s'] = None
            json.dump(led, open(LEDGER, 'w'), indent=1)
    R['phase0'] = dict(
        approval=led['approval'], caps=CAPS, K0_uv_per_mv=K0,
        limits=dict(G1_Q_uv=LIM, G2_D_uv=LIM, G3_sigma_tt_mv=0.70, tail_uv=TAIL_LIM,
                    Q_discrepancy_uv=DISC_LIM),
        subjects={k: VAR[k] for k in VAR},
        corners=[c[0] for c in CORNERS],
        cold_pick_search=led['cold_pick_search'],
        proposal_sha256=sha(os.path.join(MISSION, 'continuous-b-redesign', 'REPORT.md')),
        ba2_py_sha256=sha(os.path.join(MISSION, 'continuous-b-a2-exec', 'scripts', 'ba2.py')),
        harness2_sha256=sha(os.path.join(MISSION, 'day2-shared-bias', 'scripts', 'harness2.py')),
        triple_py_sha256_at_start=sha(os.path.abspath(__file__)))
    save()
    SC = R.setdefault('phase1_sc', {}); FOL = R.setdefault('phase1_follower_ac', {})
    jobs = []
    for subj in VAR:
        for ckey, corner, kw in CORNERS:
            for amp, atag in ((0.5, 'a05'), (1.0, 'a10')):
                k = f'{subj}_{ckey}_{atag}'
                if k not in SC:
                    jobs.append((k, lambda subj=subj, ckey=ckey, corner=corner, kw=kw, amp=amp, atag=atag:
                        sc_deck(f'p1_sc_{subj}_{ckey}_{atag}', VAR[subj], corner, amp, **kw)))
            k = f'{subj}_{ckey}'
            if k not in FOL:
                jobs.append((k, lambda subj=subj, ckey=ckey, corner=corner, kw=kw:
                    fol_ac_deck(f'p1_fol_{subj}_{ckey}', VAR[subj], corner, **kw)))
    print('jobs todo', len(jobs), 'counts', led['counts'], flush=True)
    for j in range(0, len(jobs), 9):
        for k, v in batch(jobs[j:j + 9], workers=3).items():
            (FOL if k.count('_') == 1 else SC)[k] = v
        save(); print(' chunk', j, 'counts', led['counts'], flush=True)
    gate()
    save(); print('PHASE1 GATE', json.dumps(R['phase1_gate'], indent=1))

def gate():
    SC, FOL = R['phase1_sc'], R['phase1_follower_ac']
    rows, stops = {}, []
    for subj in VAR:
        for ckey, corner, kw in CORNERS:
            k = f'{subj}_{ckey}'
            a05, a10, fol = SC.get(k + '_a05', {}), SC.get(k + '_a10', {}), FOL.get(k, {})
            if 'error' in a05 or 'error' in a10 or 'error' in fol or not a05 or not a10 or not fol:
                rows[k] = dict(error='missing/error deck', a05=a05.get('error'),
                               a10=a10.get('error'), fol=fol.get('error'))
                stops.append(f'{k}: deck error/missing'); continue
            e05, e1 = a05['e_long_uv'], a10['e_long_uv']
            sgn = [1.0 if j % 2 == 0 else -1.0 for j in range(8)]
            q_amp = [2 * (e1[j] - e05[j]) for j in range(8)]
            skvos = [2 * e05[j] - e1[j] for j in range(8)]  # = s_j*K*Vos implied
            vos = fol['vos_mv']; vos_sc = a10['offset_mv']
            q_k0 = [e1[j] - sgn[j] * K0 * vos for j in range(8)]
            q_k0_sc = [e1[j] - sgn[j] * K0 * vos_sc for j in range(8)]
            d1 = [a10['e_sample_uv'][j] - e1[j] for j in range(8)]
            d05 = [a05['e_sample_uv'][j] - e05[j] for j in range(8)]
            Q_amp = max(abs(x) for x in q_amp); Q_k0 = max(abs(x) for x in q_k0)
            Q_k0_sc = max(abs(x) for x in q_k0_sc); D = max(abs(x) for x in d1)
            disc = abs(Q_amp - Q_k0)
            row = dict(
                legacy_dxmax_uv=a10['dxmax_sample_uv'], long_dxmax_uv=a10['dxmax_long_uv'],
                legacy_dxmax_a05_uv=a05['dxmax_sample_uv'],
                Q_amp_uv=Q_amp, Q_K0_uv=Q_k0, Q_K0_scvos_uv=Q_k0_sc,
                Q_discrepancy_uv=disc,
                q_step_discrepancy_max_uv=max(abs(q_amp[j] - q_k0[j]) for j in range(8)),
                q_amp_uv=q_amp, q_K0_uv=q_k0, skvos_implied_uv=skvos,
                k_implied_uv_per_mv=(statistics.mean([skvos[j] * sgn[j] for j in range(8)]) / vos if abs(vos) > 0.02 else None),
                D_uv=D, D_a05_uv=max(abs(x) for x in d05), d_uv=d1,
                pairmean_long_uv=(statistics.mean(e1[0::2]) + statistics.mean(e1[1::2])) / 2,
                q_amp_parity_mean_uv=[statistics.mean(q_amp[0::2]), statistics.mean(q_amp[1::2])],
                q_K0_parity_mean_uv=[statistics.mean(q_k0[0::2]), statistics.mean(q_k0[1::2])],
                vos_follower_mv=vos, vos_sc_op_mv=vos_sc,
                gain_db_10k=fol['gain_db_10k'], gain_db_1k=fol['gain_db_1k'],
                gbw_hz=fol['gbw_hz'], pm_deg=fol['pm_deg'],
                k_fence_A_lt_40db=fol['k_fence_A_lt_40db'],
                k_candidate_uv_per_mv=fol['k_candidate_uv_per_mv'],
                tail_absmax_a10_uv=a10['tail_absmax_uv'], tail_absmax_a05_uv=a05['tail_absmax_uv'],
                tail_pass=bool(a10['tail_pass'] and a05['tail_pass']),
                G1_pass_amp=bool(Q_amp <= LIM), G1_pass_K0=bool(Q_k0 <= LIM),
                G2_pass=bool(D <= LIM),
                power_sc_op_mw=a10['power_mw'])
            rows[k] = row
            if disc > DISC_LIM: stops.append(f'{k}: Q discrepancy {disc:.1f}uV > 50')
            if not row['tail_pass']:
                stops.append(f"{k}: tail fence tripped a10={a10['tail_absmax_uv']:.1f} a05={a05['tail_absmax_uv']:.1f}uV > 50")
    ch = rows.get('candB_hot', {})
    if not (ch.get('Q_amp_uv', 0) > LIM and ch.get('Q_K0_uv', 0) > LIM):
        stops.append(f"candB_hot not G1 FAIL both methods Q_amp={ch.get('Q_amp_uv')} Q_K0={ch.get('Q_K0_uv')}")
    for k in ('F5_cold', 'candB_cold'):
        r = rows.get(k, {})
        if not (r.get('G1_pass_amp') and r.get('G1_pass_K0') and r.get('G2_pass')):
            stops.append(f"{k} cold control not G1/G2 PASS Q_amp={r.get('Q_amp_uv')} Q_K0={r.get('Q_K0_uv')} D={r.get('D_uv')}")
    R['phase1_rows'] = rows
    R['phase1_gate'] = dict(pass_=not stops, stop_reasons=stops,
        verdict='PASS' if not stops else 'FAIL',
        counts=dict(led['counts']),
        phase2='BLOCKED: no explicit owner cold-spec pick sec5 recorded (approval was cap177 only); Phase2 cap147 not executed regardless of Phase1 verdict; decision needed: cold purpose energy vs DC + sigma_cold 0.93 adoption + cal FW option',
        retained='adoption HOLD; F5 preferred research, candB fallback; fnoicor=1 FAIL, 20mV FAIL, tt sigma 0.720>0.70 FAIL retained; limits 500/500/0.70 unchanged')

if __name__ == '__main__':
    stage = sys.argv[1] if len(sys.argv) > 1 else 'phase1'
    if stage == 'phase1': phase1()
    elif stage == 'gate': gate(); save(); print(json.dumps(R['phase1_gate'], indent=1))
    else: raise SystemExit(f'unknown stage {stage} (no phase2 stage: cold pick missing)')
