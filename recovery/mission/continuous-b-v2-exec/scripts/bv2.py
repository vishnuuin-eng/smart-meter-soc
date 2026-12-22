#!/usr/bin/env python3
"""B v2 cap177 exact, owner-approved 2026-12-22 01:03 IST.
Proposal: continuous-offline7-b-redesign/{REPORT.md,proposal.json,
b_extraction_model.py}. Prior Phase1 FAIL: continuous-b-triple-exec/
(28/177, hashes verified vs MANIFEST.sha256 before spend; reuse raw
only on hash match else STOP). Adoption HOLD, F5 preferred research,
candB fallback, limits 500/500/0.70 unchanged, fnoicor=1 + 20mV +
tt sigma 0.720>0.70 FAIL retained. No push/state edit (parent).

PHASE A cap30 exactly: injection-K 16 (8 rows x Vinj=+1mV,-1mV:
tt[candB,C05] cold[F5,candB,C05] hot[F5,candB,C05]) + null 3
(candB_cold,C05_cold,candB_hot, Vinj=-Vos_fol exact Phase1 follower
value) + amplitude-diagnostic 8 (candB_tt,F5_hot,candB_hot,C05_cold
x 0.25x,0.75x) + contingency 3 (infra/extraction failure ONLY, never
retry a result). Every ngspice invocation counts 1 vs PhaseA30 and
total177, pre-incremented in ledger.json incl failures/probes.
No version probe is run by this script.

Deck: Phase1 long-settle SC verbatim (phi2 2600ns, period 3286ns,
rst 200us, t_sample=phi2+530ns, t_mid=+1500ns, t_long=+2500ns,
linear interp, steps dx[3:] 8 steps, parity s_j=+1 even/-1 odd,
e_j(amp)=(|dx_j|-0.2*amp) uV, vin 1.65+-0.4*amp) with ONE change:
series injection source at OTA non-inverting input,
  Vinj inp_ota vcm <Vinj> ; Xota inp_ota n1 out ...
so inp = vcm+Vinj, mimicking input-referred offset Vos_fol exactly.
Self-check (0 ngspice) diffs a Vinj=0 amp=1 body vs Phase1 deck and
asserts only the comment/Xota/Vinj lines differ.
Corners tt(typical,3.3V) cold(ss,3.0V,-40C) hot(ff,3.6V,125C).
Subjects/bias verbatim ba2/triple lineage (F5/candB/C05 REG
src_scale0.5); harness2 primitives reused.

PRE-REGISTERED Phase A acceptance (ALL required; proposal.json):
 tail max|e_long-e_mid|<=50uV every new deck;
 K_j=s_j*(e(+1mV)-e(-1mV))/2mV [uV/mV], K_row=mean_j K_j;
 parity spread <=5% of K_row BOTH as (max-min)/mean over 8 K_j and
   |mean_even-mean_odd|/mean;
 per-corner subject spread (max-min)/mean of K_row <=10%;
 |K_row-1000.05|<=10% nominal every row;
 contribution |K_row-1000.05|*max|Vos_fol| in corner (all Phase1
   subjects that corner) <=50uV;
 midpoint max_j |(e(+1)+e(-1))/2-e_base|<=50uV (e_base=Phase1 1x);
 null: Q_null=max|e_null_long| vs Q_direct(K_meas row)=
   max|e_base_j-s_j*K_row*Vos_fol|: |diff|<=50uV and same G1
   verdict, all 3 null rows;
 gain-collapse controls MUST FAIL G1: candB_hot and F5_hot
   Q_direct(K_meas)>500 (and candB_hot Q_null>500);
 cold MUST PASS: F5/candB/C05 cold Q_direct(K_meas)<=500;
 D=max|e_sample-e_long|<=500 all 9 reused Phase1 1x rows
   (new-deck D dual-reported);
 Voff_sc/Vos_fol=1.5+-0.05 reused rows |Vos_fol|>=0.2mV;
 A(10kHz)>=40dB reused follower rows tt+cold.
Diagnostic separate (never gates Phase A): NL index from amps
0.25/0.5/0.75/1.0 e_long (model amplitude_diagnostic); expected
>50uV/unit-amp on F5_hot+candB_hot else diagnostic retired.
K_primary for Phase B = median K_row per corner (tt,cold; hot
reported), pre-registered here before Phase B spend.
Any acceptance failure => Phase A FAIL, Phase B NOT authorised,
no post-hoc K/definition/limit change.

PHASE B cap147 NOT executed in this script: owner cold-spec pick
was NOT separately stated in the 2026-12-22 01:03 approval (task
statement) and no fresh MC seed block was assigned by parent;
proposal preconditions unmet regardless of Phase A verdict.
det19 verbatim from prior contract continuous-b-a2-exec/scripts/
ba2.py DET19=SCREEN_SC+SC_P3 (subject C05 in ba2 b_main), recorded
in results.json phase0 for parent pre-registration.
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
P1 = os.path.join(MISSION, 'continuous-b-triple-exec')
CAPS = {'total': 177, 'phaseA': 30, 'phaseB': 147, 'phaseA_contingency': 3}
K_NOM = 1000.05; LIM = 500.0; TAIL_LIM = 50.0
LOCK = threading.Lock()
led = json.load(open(LEDGER)) if os.path.exists(LEDGER) else {
 'caps': CAPS, 'counts': {'total': 0, 'phaseA': 0, 'phaseB': 0, 'phaseA_contingency': 0},
 'entries': [],
 'counting_rule': 'every ngspice invocation=1 vs total177 and phase cap, pre-incremented, incl failures/repeats/probes; PhaseA cap30 (injection16+null3+ampdiag8+contingency3 infra/extraction only); PhaseB cap147 only PhaseA PASS + owner cold pick + det19 pre-registered + fresh seed (cold pick absent in 2026-12-22 01:03 approval => PhaseB not started)',
 'approval': "owner 2026-12-22 01:03 IST 'B v2 cap177 exact'; proposal continuous-offline7-b-redesign; limits 500/500/0.70 unchanged; adoption HOLD; F5 preferred, candB fallback; fnoicor1/20mV/tt sigma0.720 FAIL retained"}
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

def reserve(name, contingency=False, reason=None):
    with LOCK:
        if led['counts']['total'] >= CAPS['total']:
            raise SystemExit(f"STOP total cap177 before {name}")
        if led['counts']['phaseA'] >= CAPS['phaseA']:
            raise SystemExit(f"STOP phaseA cap30 before {name}")
        if contingency and led['counts']['phaseA_contingency'] >= CAPS['phaseA_contingency']:
            raise SystemExit(f"STOP phaseA contingency exhausted before {name}")
        led['counts']['total'] += 1; led['counts']['phaseA'] += 1
        if contingency: led['counts']['phaseA_contingency'] += 1
        e = {'n_total': led['counts']['total'], 'n_phaseA': led['counts']['phaseA'],
             'name': name, 'phase': 'phaseA', 'kind': 'ngspice',
             'contingency': bool(contingency), 'reason': reason,
             'status': 'running', 't_start': time.time()}
        led['entries'].append(e); json.dump(led, open(LEDGER, 'w'), indent=1)
        return e

def run_deck(name, body, timeout=900, contingency=False, reason=None):
    entry = reserve(name, contingency, reason)
    print(f"[phaseA {led['counts']['phaseA']}/30 total {led['counts']['total']}/177] {name}", flush=True)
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
    return log, time.time() - t0, rc

# ---- bias variants verbatim from triple.py/ba2.py ----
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
CORNERS = {'tt': ('typical', dict(vdd=3.3)), 'cold': ('ss', dict(vdd=3.0, temp=-40)),
           'hot': ('ff', dict(vdd=3.6, temp=125))}
OPKEYS = ['i(vdd)', 'v(out)', 'v(pb_fold)', 'v(pb_tail)', 'v(nb_cascn)', 'v(pb_cascp)',
          'v(xota.nt)', 'v(xota.nd1)', 'v(xota.nd2)', 'v(xota.na)', 'v(xota.nb)', 'v(xota.no)']
INJ_ROWS = [('candB', 'tt'), ('C05', 'tt'), ('F5', 'cold'), ('candB', 'cold'),
            ('C05', 'cold'), ('F5', 'hot'), ('candB', 'hot'), ('C05', 'hot')]
NULL_ROWS = [('candB', 'cold'), ('C05', 'cold'), ('candB', 'hot')]
AMP_ROWS = [('candB', 'tt'), ('F5', 'hot'), ('candB', 'hot'), ('C05', 'cold')]
DET19 = [  # verbatim ba2.py SCREEN_SC+SC_P3 (subject C05 in ba2 b_main)
 ('ss_V3.0_T-40', 'ss', dict(vdd=3.0, temp=-40)), ('ss_V3.0', 'ss', dict(vdd=3.0)),
 ('ff_V3.6_T125', 'ff', dict(vdd=3.6, temp=125)), ('typical', 'typical', {}),
 ('ss', 'ss', {}), ('ff', 'ff', {}), ('ff_V3.6', 'ff', dict(vdd=3.6)),
 ('typical_V3.0', 'typical', dict(vdd=3.0)), ('typical_V3.6', 'typical', dict(vdd=3.6)),
 ('typical_T-40', 'typical', dict(temp=-40)), ('typical_T125', 'typical', dict(temp=125)),
 ('ss_V3.6', 'ss', dict(vdd=3.6)), ('ss_T-40', 'ss', dict(temp=-40)),
 ('ss_T125', 'ss', dict(temp=125)), ('ff_V3.0', 'ff', dict(vdd=3.0)),
 ('ff_T-40', 'ff', dict(temp=-40)), ('ff_T125', 'ff', dict(temp=125)),
 ('ss_V3.0_T125', 'ss', dict(vdd=3.0, temp=125)), ('ff_V3.6_T-40', 'ff', dict(vdd=3.6, temp=-40))]

def e_steps(vals, amp):
    return [float((abs(vals[i + 1] - vals[i]) - 0.2 * amp) * 1e6) for i in range(3, 11)]

def sc_body(name, s, corner, amp, vinj_v=0.0, vdd=3.3, temp=None):
    T = 3286e-9; lo, hi = 1.65 - 0.4 * amp, 1.65 + 0.4 * amp
    pwl = [f'0 {hi:g}']
    for k in range(1, 12):
        vin = hi if k % 2 == 0 else lo; prev = lo if k % 2 == 0 else hi
        pwl.append(f"{k*T*1e9:.3f}n {prev:g}"); pwl.append(f"{k*T*1e9+1:.3f}n {vin:g}")
    pwl.append(f"{12*T*1e9:.3f}n {lo:g}")
    return hdr(corner, name, temp=temp) + H.circuit(s, vdd) + f"""
* amp={amp} vinj_v={vinj_v:.9g} long_settle phi2_2600ns period3286ns rst200u
Vcm vcm 0 1.65
Vinj inp_ota vcm {vinj_v:.9g}
Xota inp_ota n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x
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

def selfcheck():
    """0 ngspice: Vinj=0 body vs Phase1 deck diff must be only
    title/comment/Xota/Vinj/write-path lines."""
    body = sc_body('p1_sc_candB_cold_a10', VAR['candB'], 'ss', 1.0, 0.0, vdd=3.0, temp=-40)
    ref = open(os.path.join(P1, 'decks', 'p1_sc_candB_cold_a10.spice')).read()
    import difflib
    diff = [l for l in difflib.unified_diff(ref.splitlines(), body.splitlines(), lineterm='')
            if l[:1] in '+-' and not l.startswith(('+++', '---'))]
    print('selfcheck diff lines:')
    for l in diff: print(' ', l[:160])
    allowed_new = ('+* amp=', '+Vinj ', '+Xota inp_ota', '+write ')
    allowed_old = ('-* amp=', '-Xota vcm', '-write ')
    bad = [l for l in diff if not (l.startswith(allowed_new) or l.startswith(allowed_old))]
    assert not bad, f'unexpected deck diff: {bad}'
    print('selfcheck PASS: only injection/comment/write-path lines differ')

def verify_p1_hashes():
    """Reuse Phase1 raw only if hashes match MANIFEST else STOP."""
    man = {}
    for line in open(os.path.join(P1, 'MANIFEST.sha256')):
        h, p = line.split(None, 1); man[p.strip().lstrip('./')] = h
    bad = []
    for p, h in sorted(man.items()):
        fp = os.path.join(P1, p)
        if not os.path.exists(fp) or sha(fp) != h: bad.append(p)
    print(f'phase1 manifest: {len(man)} files, mismatches={bad}')
    if bad: raise SystemExit(f'STOP phase1 hash mismatch {bad}; reuse not authorised')
    return {'manifest_files': len(man), 'mismatches': bad,
            'manifest_sha256': sha(os.path.join(P1, 'MANIFEST.sha256')),
            'results_sha256': sha(os.path.join(P1, 'results.json')),
            'triple_py_sha256': sha(os.path.join(P1, 'scripts', 'triple.py')),
            'ba2_py_sha256': sha(os.path.join(MISSION, 'continuous-b-a2-exec', 'scripts', 'ba2.py')),
            'harness2_sha256': sha(os.path.join(MISSION, 'day2-shared-bias', 'scripts', 'harness2.py')),
            'proposal_json_sha256': sha(os.path.join(MISSION, 'continuous-offline7-b-redesign', 'proposal.json')),
            'proposal_report_sha256': sha(os.path.join(MISSION, 'continuous-offline7-b-redesign', 'REPORT.md'))}

def sc_deck(name, s, corner, amp, vinj_v=0.0, vdd=3.3, temp=None, contingency=False, reason=None):
    body = sc_body(name, s, corner, amp, vinj_v, vdd=vdd, temp=temp)
    log, wall, rc = run_deck(name, body, contingency=contingency, reason=reason)
    if rc != 0:
        return dict(error=f'ngspice rc={rc}', rc=rc, wall_s=wall, amp=amp, vinj_v=vinj_v)
    names, rows = H.read_raw(os.path.join(H.DECKS, name + '.raw'))
    tt, outv, n1v = rows[:, 0], rows[:, 1], rows[:, 2]
    out = {}
    T = 3286e-9
    for tag, dt in (('sample', 530), ('mid', 1500), ('long', 2500)):
        vals = np.interp([n * T + (610 + dt) * 1e-9 for n in range(12)], tt, outv)
        out[f'out_{tag}_v'] = [float(x) for x in vals]
        out[f'e_{tag}_uv'] = e_steps(vals, amp)
    tail = [out['e_long_uv'][j] - out['e_mid_uv'][j] for j in range(8)]
    t = prints(log, OPKEYS)
    r = dict(corner=corner, temp_c=temp, vdd=vdd, amp=amp, vinj_v=vinj_v, rc=rc, wall_s=wall,
        dxmax_sample_uv=float(max(abs(x) for x in out['e_sample_uv'])),
        dxmax_long_uv=float(max(abs(x) for x in out['e_long_uv'])),
        D_uv=float(max(abs(a - b) for a, b in zip(out['e_sample_uv'], out['e_long_uv']))),
        tail_uv=[float(x) for x in tail],
        tail_absmax_uv=float(max(abs(x) for x in tail)),
        tail_pass=bool(max(abs(x) for x in tail) <= TAIL_LIM), **out,
        idd_ua=-t.get('i(vdd)', 0) * 1e6, power_mw=-t.get('i(vdd)', 0) * vdd * 1e3,
        vout_v=t.get('v(out)'), offset_mv=(t.get('v(out)', 1.65) - 1.65) * 1e3,
        pb_fold_v=t.get('v(pb_fold)'), pb_tail_v=t.get('v(pb_tail)'),
        nb_cascn_v=t.get('v(nb_cascn)'), pb_cascp_v=t.get('v(pb_cascp)'))
    return r

def jobs_spec(p1):
    fol = p1['phase1_follower_ac']
    jobs = []  # (key, name, subj, ckey, amp, vinj_v)
    for subj, ckey in INJ_ROWS:
        for sgn, tag in ((+1, 'ip1'), (-1, 'im1')):
            jobs.append((f'inj_{subj}_{ckey}_{tag}', f'a_inj_{subj}_{ckey}_{tag}', subj, ckey, 1.0, sgn * 1e-3))
    for subj, ckey in NULL_ROWS:
        vos_mv = fol[f'{subj}_{ckey}']['vos_mv']
        jobs.append((f'null_{subj}_{ckey}', f'a_null_{subj}_{ckey}', subj, ckey, 1.0, -vos_mv * 1e-3))
    for subj, ckey in AMP_ROWS:
        for amp, tag in ((0.25, 'a025'), (0.75, 'a075')):
            jobs.append((f'amp_{subj}_{ckey}_{tag}', f'a_amp_{subj}_{ckey}_{tag}', subj, ckey, amp, 0.0))
    assert len(jobs) == 27, len(jobs)
    # interleave subjects so slow C05 decks spread across workers
    order = {'C05': 0, 'candB': 1, 'F5': 2}
    jobs.sort(key=lambda j: (order[j[2]], j[0]))
    return jobs

def phaseA():
    hashes = verify_p1_hashes()
    selfcheck()
    p1 = json.load(open(os.path.join(P1, 'results.json')))
    R['phase0'] = dict(
        approval=led['approval'], caps=CAPS, K_nominal_uv_per_mv=K_NOM,
        limits=dict(G1_Q_uv=LIM, G2_D_uv=LIM, G3_sigma_tt_mv_legacy=0.70, tail_uv=TAIL_LIM),
        subjects={k: VAR[k] for k in VAR}, hashes=hashes,
        injection_rows=[f'{s}_{c}' for s, c in INJ_ROWS],
        null_rows={f'{s}_{c}': dict(vos_fol_mv=p1['phase1_follower_ac'][f'{s}_{c}']['vos_mv'],
                                   vinj_v=-p1['phase1_follower_ac'][f'{s}_{c}']['vos_mv'] * 1e-3)
                   for s, c in NULL_ROWS},
        amp_diag_rows=[f'{s}_{c}' for s, c in AMP_ROWS],
        det19_verbatim_ba2=[dict(name=n, corner=c, kw=kw) for n, c, kw in DET19],
        det19_source='continuous-b-a2-exec/scripts/ba2.py DET19=SCREEN_SC+SC_P3, subject C05 (ba2 b_main); recorded for parent pre-registration, PhaseB not started',
        phaseB_preconditions=dict(
            phaseA_pass='pending', owner_cold_pick='ABSENT: not separately stated in 2026-12-22 01:03 approval (task statement); not invented',
            det19='found verbatim (above)', fresh_mc_seed='NOT assigned by parent in task; proposal requires parent-assigned fresh block; prior ba2 B_tt/B_cold seed blocks exist unspent but not adopted here'),
        retained='adoption HOLD; F5 preferred research, candB fallback; fnoicor=1 FAIL, 20mV FAIL, tt sigma 0.720>0.70 legacy FAIL retained; limits 500/500/0.70 unchanged')
    save()
    D = R.setdefault('phaseA_decks', {})
    todo = []
    for key, name, subj, ckey, amp, vinj in jobs_spec(p1):
        if key in D and 'error' not in D[key]:
            continue
        retry = key in D  # prior attempt failed => contingency only
        corner, kw = CORNERS[ckey]
        todo.append((key, lambda name=name, subj=subj, corner=corner, kw=kw, amp=amp, vinj=vinj, retry=retry:
            sc_deck(name, VAR[subj], corner, amp, vinj_v=vinj, contingency=retry,
                    reason='infra/extraction-failure retry of same deck' if retry else None, **kw)))
    print('jobs todo', len(todo), 'counts', led['counts'], flush=True)
    def one(k, fn):
        try: return k, fn()
        except SystemExit: raise
        except Exception as e: return k, {'error': f'{type(e).__name__}: {e}'}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for k, v in ex.map(lambda j: one(*j), todo):
            D[k] = v; save()
            print(' done', k, 'error' if 'error' in v else f"tail={v['tail_absmax_uv']:.1f} D={v['D_uv']:.1f}", flush=True)
    gate(); save()
    print('PHASE A GATE', json.dumps(R['phaseA_gate'], indent=1))

def gate():
    p1 = json.load(open(os.path.join(P1, 'results.json')))
    SC1, FOL1, D = p1['phase1_sc'], p1['phase1_follower_ac'], R['phaseA_decks']
    sgn = [1.0 if j % 2 == 0 else -1.0 for j in range(8)]
    fails, rows = [], {}
    # reused rows: D, ratio, A, Q_nominal
    reused = {}
    for subj in VAR:
        for ckey in CORNERS:
            k = f'{subj}_{ckey}'; a10 = SC1[k + '_a10']; fol = FOL1[k]
            e = a10['e_long_uv']; vos = fol['vos_mv']; voff = a10['offset_mv']
            q_nom = [e[j] - sgn[j] * K_NOM * vos for j in range(8)]
            reused[k] = dict(vos_fol_mv=vos, voff_sc_mv=voff,
                ratio_voff_vos=(voff / vos if vos else None),
                A_db_10k=fol['gain_db_10k'],
                D_uv=max(abs(a - b) for a, b in zip(a10['e_sample_uv'], e)),
                legacy_dxmax_uv=a10['dxmax_sample_uv'], long_dxmax_uv=a10['dxmax_long_uv'],
                Q_nominal_uv=max(abs(x) for x in q_nom), q_nominal_uv=q_nom,
                e_long_uv=e, tail_absmax_uv=a10['tail_absmax_uv'])
            if reused[k]['D_uv'] > LIM: fails.append(f"{k}: reused D {reused[k]['D_uv']:.1f}>500")
            if abs(vos) >= 0.2 and abs(voff / vos - 1.5) > 0.05:
                fails.append(f"{k}: Voff_sc/Vos_fol {voff/vos:.3f} not 1.5+-0.05")
            if ckey in ('tt', 'cold') and fol['gain_db_10k'] < 40.0:
                fails.append(f"{k}: A(10kHz) {fol['gain_db_10k']:.1f}dB <40")
    # new deck tail / errors
    for key, v in sorted(D.items()):
        if 'error' in v: fails.append(f"{key}: deck error {v['error']}")
        elif v['tail_absmax_uv'] > TAIL_LIM:
            fails.append(f"{key}: tail {v['tail_absmax_uv']:.1f}uV >50")
    if len(D) != 27: fails.append(f"phaseA decks present {len(D)} != 27")
    # injection K rows
    maxvos_corner = {c: max(abs(FOL1[f'{s}_{c}']['vos_mv']) for s in VAR) for c in CORNERS}
    krows = {}
    for subj, ckey in INJ_ROWS:
        k = f'{subj}_{ckey}'
        ep = D.get(f'inj_{k}_ip1', {}); em = D.get(f'inj_{k}_im1', {})
        if 'error' in ep or 'error' in em or not ep or not em:
            fails.append(f'{k}: injection deck missing/error'); continue
        e_plus, e_minus, e_base = ep['e_long_uv'], em['e_long_uv'], reused[k]['e_long_uv']
        kj = [sgn[j] * (e_plus[j] - e_minus[j]) / 2.0 for j in range(8)]  # per mV
        kmean = statistics.mean(kj)
        parity_range_pct = (max(kj) - min(kj)) / abs(kmean) * 100 if kmean else float('inf')
        parity_mean_pct = abs(statistics.mean(kj[0::2]) - statistics.mean(kj[1::2])) / abs(kmean) * 100 if kmean else float('inf')
        mid = [(e_plus[j] + e_minus[j]) / 2 - e_base[j] for j in range(8)]
        mid_max = max(abs(x) for x in mid)
        vos = reused[k]['vos_fol_mv']
        q_meas = [e_base[j] - sgn[j] * kmean * vos for j in range(8)]
        contrib = abs(kmean - K_NOM) * maxvos_corner[ckey]
        row = dict(K_j_uv_per_mv=kj, K_row_uv_per_mv=kmean,
            K_even_mean=statistics.mean(kj[0::2]), K_odd_mean=statistics.mean(kj[1::2]),
            parity_range_pct=parity_range_pct, parity_mean_diff_pct=parity_mean_pct,
            K_dev_nominal_pct=(kmean - K_NOM) / K_NOM * 100,
            contribution_uv=contrib, midpoint_resid_uv=mid, midpoint_absmax_uv=mid_max,
            Q_direct_Kmeas_uv=max(abs(x) for x in q_meas), q_direct_Kmeas_uv=q_meas,
            Q_nominal_uv=reused[k]['Q_nominal_uv'], vos_fol_mv=vos,
            D_reused_uv=reused[k]['D_uv'],
            tail_inj_uv=[ep['tail_absmax_uv'], em['tail_absmax_uv']])
        krows[k] = row
        if parity_range_pct > 5.0: fails.append(f"{k}: K parity range spread {parity_range_pct:.2f}% >5%")
        if parity_mean_pct > 5.0: fails.append(f"{k}: K parity mean diff {parity_mean_pct:.2f}% >5%")
        if abs(kmean - K_NOM) / K_NOM > 0.10: fails.append(f"{k}: K_row {kmean:.1f} deviates >10% from 1000.05")
        if contrib > 50.0: fails.append(f"{k}: K contribution {contrib:.1f}uV >50")
        if mid_max > 50.0: fails.append(f"{k}: injection midpoint {mid_max:.1f}uV >50")
    for ckey in CORNERS:
        ks = [krows[f'{s}_{ckey}']['K_row_uv_per_mv'] for s, c in INJ_ROWS if c == ckey and f'{s}_{ckey}' in krows]
        if len(ks) >= 2:
            spread = (max(ks) - min(ks)) / abs(statistics.mean(ks)) * 100
            rows[f'corner_{ckey}'] = dict(K_rows=ks, subject_spread_pct=spread,
                K_median=statistics.median(ks), max_abs_vos_fol_mv=maxvos_corner[ckey])
            if spread > 10.0: fails.append(f"{ckey}: K subject spread {spread:.2f}% >10%")
    # null rows
    nulls = {}
    for subj, ckey in NULL_ROWS:
        k = f'{subj}_{ckey}'; nd = D.get(f'null_{k}', {})
        if 'error' in nd or not nd or k not in krows:
            fails.append(f'{k}: null deck/K missing'); continue
        q_null = max(abs(x) for x in nd['e_long_uv'])
        q_dir = krows[k]['Q_direct_Kmeas_uv']
        nulls[k] = dict(vinj_v=nd['vinj_v'], vos_fol_mv=reused[k]['vos_fol_mv'],
            e_null_long_uv=nd['e_long_uv'], Q_null_uv=q_null, Q_direct_Kmeas_uv=q_dir,
            abs_diff_uv=abs(q_null - q_dir),
            verdict_null='PASS' if q_null <= LIM else 'FAIL',
            verdict_direct='PASS' if q_dir <= LIM else 'FAIL',
            tail_uv=nd['tail_absmax_uv'], D_null_uv=nd['D_uv'],
            offset_mv_op=nd['offset_mv'])
        if abs(q_null - q_dir) > 50.0: fails.append(f"{k}: null vs direct |{q_null:.1f}-{q_dir:.1f}|>50uV")
        if (q_null <= LIM) != (q_dir <= LIM): fails.append(f"{k}: null/direct verdict mismatch")
    # controls
    for k in ('candB_hot', 'F5_hot'):
        q = krows.get(k, {}).get('Q_direct_Kmeas_uv')
        if not (q is not None and q > LIM): fails.append(f"{k}: gain-collapse control must FAIL G1, Q_direct={q}")
    if 'candB_hot' in nulls and not nulls['candB_hot']['Q_null_uv'] > LIM:
        fails.append(f"candB_hot: null control must FAIL G1, Q_null={nulls['candB_hot']['Q_null_uv']:.1f}")
    for subj in VAR:
        k = f'{subj}_cold'; q = krows.get(k, {}).get('Q_direct_Kmeas_uv')
        if not (q is not None and q <= LIM): fails.append(f"{k}: cold control must PASS, Q_direct={q}")
    # amplitude diagnostic (separate verdict)
    diag = {}
    for subj, ckey in AMP_ROWS:
        k = f'{subj}_{ckey}'
        e_by_amp = {0.5: SC1[k + '_a05']['e_long_uv'], 1.0: SC1[k + '_a10']['e_long_uv']}
        ok = True
        for amp, tag in ((0.25, 'a025'), (0.75, 'a075')):
            v = D.get(f'amp_{k}_{tag}', {})
            if 'error' in v or not v: ok = False
            else: e_by_amp[amp] = v['e_long_uv']
        if not ok: diag[k] = dict(error='amp deck missing/error'); continue
        amps = sorted(e_by_amp); slopes = []
        for a0, a1 in zip(amps, amps[1:]):
            slopes.append([(e1 - e0) / (a1 - a0) for e0, e1 in zip(e_by_amp[a0], e_by_amp[a1])])
        nl = max(abs(slopes[-1][j] - slopes[0][j]) for j in range(8))
        fixed = [e_by_amp[amps[0]][j] - amps[0] * slopes[0][j] for j in range(8)]
        diag[k] = dict(amps=amps, slopes_uv_per_amp=slopes, nl_index_uv_per_amp=nl,
                       fixed_term_est_uv=fixed, e_by_amp={str(a): e_by_amp[a] for a in amps})
    diag_sens = {k: (diag.get(k, {}).get('nl_index_uv_per_amp', 0) > 50.0) for k in ('F5_hot', 'candB_hot')}
    R['phaseA_reused'] = reused; R['phaseA_K_rows'] = krows
    R['phaseA_corner_K'] = rows; R['phaseA_null'] = nulls; R['phaseA_amp_diag'] = diag
    R['phaseA_gate'] = dict(
        verdict='PASS' if not fails else 'FAIL', acceptance_failures=fails,
        counts=dict(led['counts']),
        K_primary_median_uv_per_mv={c: rows.get(f'corner_{c}', {}).get('K_median') for c in CORNERS},
        diagnostic_sensitivity_NL_gt50=diag_sens,
        diagnostic_verdict=('sensitivity control met' if all(diag_sens.values())
                            else 'NL<=50 on a hot control: diagnostic retired, direct verdict unaffected'),
        phaseB='NOT STARTED: owner cold-spec pick absent in approval + fresh MC seed not parent-assigned (preconditions unmet); det19 verbatim recorded in phase0. If Phase A FAIL, Phase B additionally not authorised on that ground.',
        retained='adoption HOLD; F5 preferred research, candB fallback; fnoicor=1 FAIL, 20mV FAIL, tt sigma 0.720>0.70 legacy FAIL retained; limits 500/500/0.70 unchanged')

if __name__ == '__main__':
    stage = sys.argv[1] if len(sys.argv) > 1 else 'phaseA'
    if stage == 'selfcheck': verify_p1_hashes(); selfcheck()
    elif stage == 'phaseA': phaseA()
    elif stage == 'gate': gate(); save(); print(json.dumps(R['phaseA_gate'], indent=1))
    else: raise SystemExit(f'unknown stage {stage} (no phaseB stage: cold pick absent)')
