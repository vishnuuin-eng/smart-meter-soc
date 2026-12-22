#!/usr/bin/env python3
"""R Phase A' cap12 exact, owner-approved (cap12 only, Phase B147 HOLD).

Prep: continuous-next-mission/task1-2/R_PHASE_A_PRIME_PREP.md + phase_a_prime.json
Fences: continuous-offline9-b/{proposal.json,fence_analysis.py} verbatim scope.
Deck construction copied verbatim from continuous-b-v2-exec/scripts/bv2.py
(sc_body, bias_subckt, VAR F5/candB/C05, CORNERS, e_steps, OPKEYS; harness2
primitives) except Vinj values and deck names/write path. Self-check (0 ngspice)
diffs every new body vs its archived counterpart and asserts only
title/comment/Vinj/Xota/write lines differ.

Campaign exactly 10 planned + 2 infra contingency = cap12:
  +-0.5mV x [C05_tt, C05_cold, candB_tt, F5_hot]  (pair order, gate after pair)
  +-1.0mV x [F5_tt holdout, never injected before]
Contingency ONLY infrastructure/extraction failure, never result retry.
Every ngspice invocation counts incl failures, pre-incremented in ledger.json
before the run. No version probes, no retries of results, no threshold edits.
Stop remaining pairs on any stopping-gate failure determinable after a pair:
  F1/F5/F4(D,tail) all rows; F6 F5_hot; F2/F3/E_comb gated C05 tt/cold only
  (candB_tt/F5_hot known pooled-fence failures are object of study, not new
  FAILs, except F5/F6 -- and F1-within-parity/F4 which apply to them).
Phase B147 HOLD unchanged regardless of A' verdict. No push/commit.

Definitions (frozen):
  steps dx[3:] 8 steps, parity s_j=+1 even / -1 odd (bv2.py gate()),
  e_j=(|dx_j|-0.2*amp) uV, amp=1, e_long at phi2+2500ns.
  K_j = s_j*(e(+d)-e(-d))/(2d) uV/mV  (d=0.5 => /(1mV); holdout d=1 => /2mV)
  m_j = (e(+d)+e(-d))/2 - e_base_j ; m_max=max|m_j| ; e_base = archived
        Phase A Vinj=0 e_long (bv2 phaseA_reused, hash-checked manifests,
        cross-checked identical vs triple-exec phase1_sc *_a10).
  F1 within-parity range each parity <=5%:
        (max-min)/mean of K_j[0::2] and K_j[1::2]  (offline9 rng_pct).
  F2 |K_ev-K_od|/2*Vos_gate <=50uV, C05 tt (1.494mV) / cold (2.257mV) gated.
        Exact Vos_gate from offline9: tt 1.4935019086787626,
        cold 2.256560945151009 mV (prep rounds 1.494/2.257).
  F3 m_max*(Vos_gate/d)^2 <=50uV, C05 gated, d=0.5mV for A' rows.
  F4 archived controls replay (0 ngspice): cold F5/candB/C05 Q<=500 MUST-PASS,
        hot F5/candB Q>500 MUST-FAIL with margin > extraction error at
        deterministic Vos; null-vs-direct archived <=50uV same verdict;
        plus D<=500 and tail<=50uV on every new deck.
  F5 shifted-Q invariance <=50uV: for v in {+d,-d},
        q_shift_j(v)=e_j(v)-s_j*K_arch_row*(Vos_fol+v), Q_shift(v)=max|q_shift|,
        Q_base=max|e_base_j-s_j*K_arch_row*Vos_fol| (=archived Q_direct_Kmeas),
        metric=max_v |Q_shift(v)-Q_base|. K_arch_row = archived +-1mV K_row
        (mean_j K_j). Parity-K and archived corner-median-K dual-reported.
        Holdout F5_tt has no archived K: K from its own new +-1mV pair,
        stated explicitly; base e_long exists in phaseA_reused.
  F6 F5_hot m_max at d=0.5 predicted 15.654862uV, accept
        [7.827431, 31.309723]uV; outside => model rejected STOP.
  E_comb(Vos_gate)=max_j|K_j-K_used|*Vos_gate + m_max*(Vos_gate/d)^2 + tail_max
        <=50uV gated C05, K_used=new row K (primary, task1-2 replay def);
        parity-K and corner-median variants dual-reported. EXTRAPOLATED
        beyond probed |Vinj|; ABSTAIN if extrapolated curvature term >25uV.
  Q/D limits 500/500uV unchanged; legacy (K_nom=1000.05, sample dxmax)
        dual-reported.
"""
import json, os, sys, time, hashlib, statistics, subprocess, threading, difflib
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MISSION = os.path.dirname(ROOT); RECOVERY = os.path.dirname(MISSION)
sys.path.insert(0, os.path.join(MISSION, 'day2-shared-bias', 'scripts'))
import numpy as np
import harness2 as H
from harness2 import GEOM, as_dict, hdr, prints, NGSPICE
H.DECKS = os.path.join(ROOT, 'decks'); H.LOGS = os.path.join(ROOT, 'logs')
os.makedirs(H.DECKS, exist_ok=True); os.makedirs(H.LOGS, exist_ok=True)
LEDGER = os.path.join(ROOT, 'ledger.json'); RESULTS = os.path.join(ROOT, 'results.json')
BV2 = os.path.join(MISSION, 'continuous-b-v2-exec')
P1 = os.path.join(MISSION, 'continuous-b-triple-exec')
CAP = 12; PLANNED = 10; CONTINGENCY = 2
K_NOM = 1000.05; LIM = 500.0; TAIL_LIM = 50.0; BUDGET = 50.0
VOS_GATE = {'tt': 1.4935019086787626, 'cold': 2.256560945151009,
            'hot': 1.4935019086787626}  # hot assumed tt-like [P], not MC-gated
F6_PRED = 15.654861577812923; F6_LO = 7.827430788906462; F6_HI = 31.309723155625846
SGN = [1.0 if j % 2 == 0 else -1.0 for j in range(8)]
LOCK = threading.Lock()
led = json.load(open(LEDGER)) if os.path.exists(LEDGER) else {
 'caps': {'total': CAP, 'planned': PLANNED, 'contingency': CONTINGENCY},
 'counts': {'total': 0, 'planned': 0, 'contingency': 0}, 'entries': [],
 'counting_rule': 'every ngspice invocation=1 vs cap12, pre-incremented before run, incl failures; 10 planned + 2 contingency infra/extraction ONLY, never result retry; no version probes; unspent expires, no carry-over (Bv2 27/177 Phase A FAIL retained)',
 'approval': "owner approved R Phase A' cap12 only, Phase B147 HOLD (task statement 2026-12-22); prep continuous-next-mission/task1-2/R_PHASE_A_PRIME_PREP.md; limits Q/D 500/500 unchanged; F5 preferred research, candB fallback, C05 gated subject"}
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
        if led['counts']['total'] >= CAP:
            raise SystemExit(f"STOP cap12 before {name}")
        if contingency and led['counts']['contingency'] >= CONTINGENCY:
            raise SystemExit(f"STOP contingency exhausted before {name}")
        if not contingency and led['counts']['planned'] >= PLANNED:
            raise SystemExit(f"STOP planned10 before {name}")
        led['counts']['total'] += 1
        led['counts']['contingency' if contingency else 'planned'] += 1
        e = {'n': led['counts']['total'], 'name': name, 'kind': 'ngspice',
             'contingency': bool(contingency), 'reason': reason,
             'status': 'running', 't_start': time.time()}
        led['entries'].append(e); json.dump(led, open(LEDGER, 'w'), indent=1)
        return e

def run_deck(name, body, timeout=900, contingency=False, reason=None):
    entry = reserve(name, contingency, reason)  # pre-increment BEFORE invocation
    print(f"[cap {led['counts']['total']}/12] {name}"
          f"{' CONTINGENCY' if contingency else ''}", flush=True)
    p = os.path.join(H.DECKS, name + '.spice'); open(p, 'w').write(body)
    t0 = time.time()
    try:
        r = subprocess.run([NGSPICE, '-b', p], cwd=H.DECKS,
                           capture_output=True, text=True, timeout=timeout)
        log = r.stdout + r.stderr; rc = r.returncode
    except subprocess.TimeoutExpired as ex:
        log = ((ex.stdout or b'').decode(errors='replace')
               if isinstance(ex.stdout, bytes) else (ex.stdout or '')) + '\nTIMEOUT\n'
        rc = 'timeout'
    open(os.path.join(H.LOGS, name + '.log'), 'w').write(log)
    with LOCK:
        entry['status'] = 'done'; entry['rc'] = rc
        entry['wall_s'] = round(time.time() - t0, 3)
        json.dump(led, open(LEDGER, 'w'), indent=1)
    if rc != 0: print(f"  !! {name} rc={rc}", flush=True)
    return log, time.time() - t0, rc

# ---- bias variants verbatim from bv2.py (triple.py/ba2.py lineage) ----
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
# pair order: gated C05 first, then controls, then holdout
PAIRS = [('C05', 'tt', 0.5), ('C05', 'cold', 0.5), ('candB', 'tt', 0.5),
         ('F5', 'hot', 0.5), ('F5', 'tt', 1.0)]

def e_steps(vals, amp):
    return [float((abs(vals[i + 1] - vals[i]) - 0.2 * amp) * 1e6) for i in range(3, 11)]

def sc_body(name, s, corner, amp, vinj_v=0.0, vdd=3.3, temp=None):
    # verbatim bv2.py sc_body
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

def deck_name(subj, ckey, d_mv, sgn):
    tag = 'ip05' if (d_mv == 0.5 and sgn > 0) else 'im05' if d_mv == 0.5 else \
          'ip1' if sgn > 0 else 'im1'
    return f'ap_inj_{subj}_{ckey}_{tag}'

def verify_manifests():
    out = {}
    for label, root in (('bv2', BV2), ('triple', P1)):
        man = {}
        for line in open(os.path.join(root, 'MANIFEST.sha256')):
            if not line.strip(): continue
            h, p = line.split(None, 1); man[p.strip().lstrip('./')] = h
        bad = [p for p, h in sorted(man.items())
               if not os.path.exists(os.path.join(root, p))
               or sha(os.path.join(root, p)) != h]
        out[label] = {'manifest_files': len(man), 'mismatches': bad,
                      'manifest_sha256': sha(os.path.join(root, 'MANIFEST.sha256')),
                      'results_sha256': sha(os.path.join(root, 'results.json'))}
        print(f'{label} manifest: {len(man)} files mismatches={bad}', flush=True)
        if bad: raise SystemExit(f'STOP {label} hash mismatch {bad}; reuse not authorised, 0 spent')
    out['bv2_py_sha256'] = sha(os.path.join(BV2, 'scripts', 'bv2.py'))
    out['harness2_sha256'] = sha(os.path.join(MISSION, 'day2-shared-bias', 'scripts', 'harness2.py'))
    out['prep_sha256'] = sha(os.path.join(RECOVERY, 'continuous-next-mission', 'task1-2', 'R_PHASE_A_PRIME_PREP.md'))
    out['phase_a_prime_json_sha256'] = sha(os.path.join(RECOVERY, 'continuous-next-mission', 'task1-2', 'phase_a_prime.json'))
    out['proposal_json_sha256'] = sha(os.path.join(MISSION, 'continuous-offline9-b', 'proposal.json'))
    out['fence_analysis_sha256'] = sha(os.path.join(MISSION, 'continuous-offline9-b', 'fence_analysis.py'))
    return out

def selfcheck():
    """0 ngspice: each new body vs archived counterpart; only title/comment/
    Vinj/Xota/write lines may differ."""
    checks = []
    for subj, ckey, d_mv in PAIRS:
        corner, kw = CORNERS[ckey]
        for sgn in (+1, -1):
            name = deck_name(subj, ckey, d_mv, sgn)
            body = sc_body(name, VAR[subj], corner, 1.0, sgn * d_mv * 1e-3, **kw)
            if (subj, ckey) == ('F5', 'tt'):
                refp = os.path.join(P1, 'decks', 'p1_sc_F5_tt_a10.spice')
            else:
                refp = os.path.join(BV2, 'decks',
                                    f"a_inj_{subj}_{ckey}_{'ip1' if sgn>0 else 'im1'}.spice")
            ref = open(refp).read()
            diff = [l for l in difflib.unified_diff(ref.splitlines(), body.splitlines(), lineterm='')
                    if l[:1] in '+-' and not l.startswith(('+++', '---'))]
            allowed_new = ('+* amp=', '+Vinj ', '+Xota inp_ota', '+write ', '+ap_inj_')
            allowed_old = ('-* amp=', '-Vinj ', '-Xota ', '-write ', '-a_inj_', '-p1_sc_')
            bad = [l for l in diff if not (l.startswith(allowed_new) or l.startswith(allowed_old))]
            checks.append({'deck': name, 'ref': os.path.relpath(refp, MISSION),
                           'diff_lines': diff, 'unexpected': bad})
            print(f'selfcheck {name} vs {os.path.basename(refp)}: '
                  f'{len(diff)} diff lines unexpected={bad}', flush=True)
            if bad: raise SystemExit(f'STOP selfcheck {name}: {bad}; 0 spent')
    return checks

def sc_deck(name, s, corner, amp, vinj_v=0.0, vdd=3.3, temp=None,
            contingency=False, reason=None):
    body = sc_body(name, s, corner, amp, vinj_v, vdd=vdd, temp=temp)
    log, wall, rc = run_deck(name, body, contingency=contingency, reason=reason)
    if rc != 0:
        return dict(error=f'ngspice rc={rc}', rc=rc, wall_s=wall, amp=amp, vinj_v=vinj_v)
    try:
        names, rows = H.read_raw(os.path.join(H.DECKS, name + '.raw'))
        tt, outv = rows[:, 0], rows[:, 1]
        out = {}; T = 3286e-9
        for tag, dt in (('sample', 530), ('mid', 1500), ('long', 2500)):
            vals = np.interp([n * T + (610 + dt) * 1e-9 for n in range(12)], tt, outv)
            out[f'out_{tag}_v'] = [float(x) for x in vals]
            out[f'e_{tag}_uv'] = e_steps(vals, amp)
    except Exception as e:
        return dict(error=f'extraction {type(e).__name__}: {e}', rc=rc,
                    wall_s=wall, amp=amp, vinj_v=vinj_v)
    tail = [out['e_long_uv'][j] - out['e_mid_uv'][j] for j in range(8)]
    t = prints(log, OPKEYS)
    return dict(corner=corner, temp_c=temp, vdd=vdd, amp=amp, vinj_v=vinj_v,
        rc=rc, wall_s=wall,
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

def rng_pct(xs):  # offline9 fence_analysis.py verbatim
    return (max(xs) - min(xs)) / statistics.mean(xs) * 100.0

def q_of(e, vos_mv, k_row=None, k_ev=None, k_od=None):
    if k_ev is not None:
        q = [e[j] - SGN[j] * (k_ev if j % 2 == 0 else k_od) * vos_mv for j in range(8)]
    else:
        q = [e[j] - SGN[j] * k_row * vos_mv for j in range(8)]
    return q, max(abs(x) for x in q)

def analyse_pair(subj, ckey, d_mv, bv2, p1):
    """Returns row dict + list of stopping failures (empty = continue)."""
    k = f'{subj}_{ckey}'; D = R['decks']
    ep = D[deck_name(subj, ckey, d_mv, +1)]; em = D[deck_name(subj, ckey, d_mv, -1)]
    reused = bv2['phaseA_reused'][k]
    e_base = reused['e_long_uv']; vos = reused['vos_fol_mv']
    # base cross-check vs triple-exec (identical required)
    e_p1 = p1['phase1_sc'][k + '_a10']['e_long_uv']
    assert e_base == e_p1, f'{k} base e_long bv2 != triple'
    e_plus, e_minus = ep['e_long_uv'], em['e_long_uv']
    kj = [SGN[j] * (e_plus[j] - e_minus[j]) / (2 * d_mv) for j in range(8)]
    k_row = statistics.mean(kj)
    k_ev, k_od = statistics.mean(kj[0::2]), statistics.mean(kj[1::2])
    mid = [(e_plus[j] + e_minus[j]) / 2 - e_base[j] for j in range(8)]
    m_max = max(abs(x) for x in mid)
    vg = VOS_GATE[ckey]
    tail_max = max(ep['tail_absmax_uv'], em['tail_absmax_uv'])
    # archived K for F5 (holdout: own new K, no archived injection)
    arch = bv2['phaseA_K_rows'].get(k)
    k_arch = arch['K_row_uv_per_mv'] if arch else k_row
    k_arch_ev = arch['K_even_mean'] if arch else k_ev
    k_arch_od = arch['K_odd_mean'] if arch else k_od
    corner_med = bv2['phaseA_corner_K'][f'corner_{ckey}']['K_median']
    def shifted(k_row_u=None, k_ev_u=None, k_od_u=None):
        _, q_base = q_of(e_base, vos, k_row_u, k_ev_u, k_od_u)
        qs = {}
        for sgn, e in ((+1, e_plus), (-1, e_minus)):
            _, qs[sgn] = q_of(e, vos + sgn * d_mv, k_row_u, k_ev_u, k_od_u)
        return q_base, qs, max(abs(qs[+1] - q_base), abs(qs[-1] - q_base))
    qb, qs, f5_metric = shifted(k_row_u=k_arch)
    qb_par, qs_par, f5_par = shifted(k_ev_u=k_arch_ev, k_od_u=k_arch_od)
    qb_cm, qs_cm, f5_cm = shifted(k_row_u=corner_med)
    # E_comb variants
    curv = m_max * (vg / d_mv) ** 2
    def e_comb(max_dev):
        return max_dev * vg + curv + tail_max
    ec_row = e_comb(max(abs(x - k_row) for x in kj))
    ec_par = e_comb(max(max(abs(x - k_ev) for x in kj[0::2]),
                        max(abs(x - k_od) for x in kj[1::2])))
    ec_cm = e_comb(max(abs(x - corner_med) for x in kj))
    extrapolated = vg > d_mv
    abstain = extrapolated and curv > 25.0
    q_new, Q_new = q_of(e_base, vos, k_row=k_row)
    q_new_par, Q_new_par = q_of(e_base, vos, k_ev=k_ev, k_od=k_od)
    q_nom, Q_nom = q_of(e_base, vos, k_row=K_NOM)
    row = dict(
        subj=subj, corner=ckey, d_mv=d_mv, vos_fol_mv=vos, vos_gate_mv=vg,
        e_base_uv=e_base, e_plus_uv=e_plus, e_minus_uv=e_minus,
        K_j_uv_per_mv=kj, K_row_uv_per_mv=k_row, K_even_mean=k_ev, K_odd_mean=k_od,
        K_archived_row_uv_per_mv=(arch['K_row_uv_per_mv'] if arch else None),
        K_corner_median_archived_uv_per_mv=corner_med,
        pooled_range_pct=rng_pct(kj),
        F1_within_even_range_pct=rng_pct(kj[0::2]),
        F1_within_odd_range_pct=rng_pct(kj[1::2]),
        parity_mean_diff_pct=abs(k_ev - k_od) / abs(k_row) * 100,
        F2_parity_contrib_uv=abs(k_ev - k_od) / 2 * vg,
        midpoint_resid_uv=mid, midpoint_absmax_uv=m_max,
        F3_midpoint_err_uv=curv,
        tail_max_uv=tail_max, D_plus_uv=ep['D_uv'], D_minus_uv=em['D_uv'],
        D_archived_base_uv=reused['D_uv'],
        F5_Q_base_uv=qb, F5_Q_shift_plus_uv=qs[+1], F5_Q_shift_minus_uv=qs[-1],
        F5_metric_uv=f5_metric, F5_K_used_uv_per_mv=k_arch,
        F5_K_source=('archived +-1mV K_row (bv2 phaseA_K_rows)' if arch
                     else 'own new +-1mV K_row (holdout, no archived injection)'),
        F5_parityK=dict(Q_base_uv=qb_par, Q_shift_plus_uv=qs_par[+1],
                        Q_shift_minus_uv=qs_par[-1], metric_uv=f5_par),
        F5_cornerMedianK=dict(Q_base_uv=qb_cm, Q_shift_plus_uv=qs_cm[+1],
                              Q_shift_minus_uv=qs_cm[-1], metric_uv=f5_cm,
                              K_used_uv_per_mv=corner_med),
        E_comb=dict(K_used='new row K', value_uv=ec_row,
                    parityK_value_uv=ec_par, cornerMedianK_value_uv=ec_cm,
                    max_K_dev_uv_per_mv=max(abs(x - k_row) for x in kj),
                    curvature_term_uv=curv, tail_term_uv=tail_max,
                    extrapolated=extrapolated, abstain=abstain,
                    verdict=('ABSTAIN' if abstain else
                             'PASS' if ec_row <= BUDGET else 'FAIL')),
        Q_newK_uv=Q_new, q_newK_uv=q_new, Q_newParityK_uv=Q_new_par,
        Q_nominal_legacy_uv=Q_nom, Q_archived_direct_uv=(arch['Q_direct_Kmeas_uv'] if arch else None),
        legacy_dxmax_sample_base_uv=reused['legacy_dxmax_uv'],
        legacy_dxmax_sample_plus_uv=ep['dxmax_sample_uv'],
        legacy_dxmax_sample_minus_uv=em['dxmax_sample_uv'],
        archived=dict(K_j_uv_per_mv=(arch['K_j_uv_per_mv'] if arch else None),
                      midpoint_absmax_uv=(arch['midpoint_absmax_uv'] if arch else None),
                      pooled_range_pct=(arch['parity_range_pct'] if arch else None)))
    if k == 'F5_hot':
        row['F6'] = dict(predicted_uv=F6_PRED, accept_lo_uv=F6_LO, accept_hi_uv=F6_HI,
                         measured_m_max_uv=m_max, ratio_to_pred=m_max / F6_PRED,
                         verdict='PASS' if F6_LO <= m_max <= F6_HI else 'FAIL')
    # ---- stopping failures ----
    fails = []
    if row['F1_within_even_range_pct'] > 5.0:
        fails.append(f"{k}: F1 within-even {row['F1_within_even_range_pct']:.3f}% >5%")
    if row['F1_within_odd_range_pct'] > 5.0:
        fails.append(f"{k}: F1 within-odd {row['F1_within_odd_range_pct']:.3f}% >5%")
    if f5_metric > BUDGET:
        fails.append(f"{k}: F5 shifted-Q {f5_metric:.3f}uV >50uV")
    for tag, deck in (('+', ep), ('-', em)):
        if deck['D_uv'] > LIM: fails.append(f"{k}{tag}: F4 D {deck['D_uv']:.3f}uV >500")
        if deck['tail_absmax_uv'] > TAIL_LIM:
            fails.append(f"{k}{tag}: F4 tail {deck['tail_absmax_uv']:.3f}uV >50")
    if k == 'F5_hot' and row['F6']['verdict'] != 'PASS':
        fails.append(f"F5_hot: F6 midpoint {m_max:.3f}uV outside [{F6_LO:.3f},{F6_HI:.3f}] model rejected STOP")
    if subj == 'C05' and ckey in ('tt', 'cold'):  # gated rows only
        if row['F2_parity_contrib_uv'] > BUDGET:
            fails.append(f"{k}: F2 parity contrib {row['F2_parity_contrib_uv']:.3f}uV >50")
        if row['F3_midpoint_err_uv'] > BUDGET:
            fails.append(f"{k}: F3 midpoint err {row['F3_midpoint_err_uv']:.3f}uV >50")
        if row['E_comb']['verdict'] == 'FAIL':
            fails.append(f"{k}: E_comb {ec_row:.3f}uV >50")
    row['stopping_failures'] = fails
    return row, fails

def f4_replay(bv2):
    rows, fails = {}, []
    for k, arch in bv2['phaseA_K_rows'].items():
        reused = bv2['phaseA_reused'][k]; vos = abs(arch['vos_fol_mv'])
        kj = arch['K_j_uv_per_mv']; m = arch['midpoint_absmax_uv']
        tail = max(arch['tail_inj_uv'])
        ec_det = max(abs(x - arch['K_row_uv_per_mv']) for x in kj) * vos + m * vos ** 2 + tail
        worst_det = (abs(arch['K_even_mean'] - arch['K_odd_mean']) / 2 * vos
                     + m * vos ** 2 + abs(arch['K_row_uv_per_mv'] - K_NOM) * vos + tail)
        rows[k] = dict(Q_uv=arch['Q_direct_Kmeas_uv'], D_uv=arch['D_reused_uv'],
                       vos_det_mv=arch['vos_fol_mv'], tail_uv=tail,
                       E_comb_at_det_vos_uv=ec_det, worst_sum_at_det_vos_uv=worst_det,
                       verdict_margin_uv=abs(arch['Q_direct_Kmeas_uv'] - LIM))
    for k in ('F5_cold', 'candB_cold', 'C05_cold'):
        ok = rows[k]['Q_uv'] <= LIM and rows[k]['D_uv'] <= LIM
        rows[k]['control'] = 'cold MUST-PASS'; rows[k]['control_pass'] = bool(ok)
        if not ok: fails.append(f'F4 cold control {k} Q={rows[k]["Q_uv"]:.1f} D={rows[k]["D_uv"]:.1f}')
    for k in ('F5_hot', 'candB_hot'):
        ok = (rows[k]['Q_uv'] > LIM
              and rows[k]['verdict_margin_uv'] > rows[k]['worst_sum_at_det_vos_uv'])
        rows[k]['control'] = 'hot MUST-FAIL'; rows[k]['control_pass'] = bool(ok)
        if not ok: fails.append(f'F4 hot control {k} Q={rows[k]["Q_uv"]:.1f} margin={rows[k]["verdict_margin_uv"]:.1f} worst={rows[k]["worst_sum_at_det_vos_uv"]:.1f}')
    nulls = {}
    for k, n in bv2['phaseA_null'].items():
        ok = n['abs_diff_uv'] <= BUDGET and n['verdict_null'] == n['verdict_direct']
        nulls[k] = dict(Q_null_uv=n['Q_null_uv'], Q_direct_uv=n['Q_direct_Kmeas_uv'],
                        abs_diff_uv=n['abs_diff_uv'], verdict_null=n['verdict_null'],
                        verdict_direct=n['verdict_direct'], pass_=bool(ok))
        if not ok: fails.append(f'F4 null-vs-direct {k} diff={n["abs_diff_uv"]:.3f}')
    return dict(rows=rows, null_vs_direct=nulls, failures=fails,
                verdict='PASS' if not fails else 'FAIL')

def main():
    hashes = verify_manifests()
    checks = selfcheck()
    bv2 = json.load(open(os.path.join(BV2, 'results.json')))
    p1 = json.load(open(os.path.join(P1, 'results.json')))
    f4 = f4_replay(bv2)
    print('F4 replay', f4['verdict'], f4['failures'], flush=True)
    R.setdefault('phase0', dict(
        approval=led['approval'], caps=led['caps'], hashes=hashes,
        selfcheck=[{k: c[k] for k in ('deck', 'ref', 'unexpected')} for c in checks],
        pair_order=[f'{s}_{c} d={d}mV' for s, c, d in PAIRS],
        vos_gate_mv=VOS_GATE, limits=dict(Q_uv=LIM, D_uv=LIM, tail_uv=TAIL_LIM,
                                          extraction_budget_uv=BUDGET),
        subjects=VAR, corners={k: dict(corner=v[0], kw=v[1]) for k, v in CORNERS.items()},
        base_source='bv2 phaseA_reused e_long (Vinj=0), hash-checked manifests, identical vs triple phase1_sc *_a10 e_long for all 5 rows',
        retained='Bv2 Phase A FAIL 27/177 retained, no carry-over; adoption/architecture/freeze HOLD; F5 preferred research, candB fallback; fnoicor=1 + 20mV + tt sigma 0.720>0.70 FAIL retained; Phase B147 HOLD even if A-prime passes'))
    R['F4_replay'] = f4
    R.setdefault('decks', {}); R.setdefault('rows', {})
    save()
    if f4['failures']:
        R['gate'] = dict(verdict='FAIL', stopping_failures=f4['failures'],
                         note='F4 replay failed before spend; 0 ngspice spent')
        save(); print('STOP F4 replay FAIL, 0 spent'); return
    if R.get('stopped'):
        print('already stopped:', R['stopped']); return
    stopping = []
    for subj, ckey, d_mv in PAIRS:
        k = f'{subj}_{ckey}'
        if k in R['rows'] and not R['rows'][k].get('stopping_failures'):
            print(f'{k} already done, skip (no re-spend)', flush=True); continue
        corner, kw = CORNERS[ckey]
        jobs = []
        for sgn in (+1, -1):
            name = deck_name(subj, ckey, d_mv, sgn)
            if name in R['decks'] and 'error' not in R['decks'][name]:
                continue
            retry = name in R['decks']  # prior infra/extraction failure only
            jobs.append((name, sgn, retry))
        def one(job):
            name, sgn, retry = job
            try:
                return name, sc_deck(name, VAR[subj], corner, 1.0,
                                     vinj_v=sgn * d_mv * 1e-3,
                                     contingency=retry,
                                     reason='infra/extraction-failure retry of same deck' if retry else None,
                                     **kw)
            except SystemExit: raise
            except Exception as e:
                return name, {'error': f'{type(e).__name__}: {e}'}
        if jobs:
            with ThreadPoolExecutor(max_workers=2) as ex:
                for name, v in ex.map(one, jobs):
                    R['decks'][name] = v; save()
                    print(' done', name, 'ERROR ' + v['error'] if 'error' in v else
                          f"tail={v['tail_absmax_uv']:.2f} D={v['D_uv']:.2f} "
                          f"e_long_max={v['dxmax_long_uv']:.1f}", flush=True)
        # infra/extraction contingency retries (never result retry)
        for sgn in (+1, -1):
            name = deck_name(subj, ckey, d_mv, sgn)
            while 'error' in R['decks'].get(name, {}) and \
                    led['counts']['contingency'] < CONTINGENCY and \
                    led['counts']['total'] < CAP:
                print(f'contingency retry {name}: {R["decks"][name]["error"]}', flush=True)
                _, v = one((name, sgn, True))
                R['decks'][name] = v; save()
                print(' done', name, 'ERROR ' + v['error'] if 'error' in v else
                      f"tail={v['tail_absmax_uv']:.2f} D={v['D_uv']:.2f}", flush=True)
        errs = [deck_name(subj, ckey, d_mv, s) for s in (+1, -1)
                if 'error' in R['decks'].get(deck_name(subj, ckey, d_mv, s), {})]
        if errs:
            stopping = [f'{k}: infrastructure/extraction failure unresolved {errs} '
                        f'(contingency exhausted or cap reached); STOP']
            R['stopped'] = stopping; break
        row, fails = analyse_pair(subj, ckey, d_mv, bv2, p1)
        R['rows'][k] = row; save()
        print(f"PAIR {k} d={d_mv} K_row={row['K_row_uv_per_mv']:.3f} "
              f"Kev={row['K_even_mean']:.3f} Kod={row['K_odd_mean']:.3f} "
              f"F1ev={row['F1_within_even_range_pct']:.3f}% F1od={row['F1_within_odd_range_pct']:.3f}% "
              f"m_max={row['midpoint_absmax_uv']:.3f}uV F2={row['F2_parity_contrib_uv']:.3f} "
              f"F3={row['F3_midpoint_err_uv']:.3f} F5={row['F5_metric_uv']:.3f} "
              f"Ecomb={row['E_comb']['value_uv']:.3f}({row['E_comb']['verdict']}) "
              f"fails={fails}", flush=True)
        if fails:
            stopping = fails; R['stopped'] = fails
            print('STOPPING GATE FAILURE - remaining pairs not run, unspent expires', flush=True)
            break
    # final gate summary
    all_fails = list(stopping)
    complete = len(R['rows']) == len(PAIRS)
    f6 = R['rows'].get('F5_hot', {}).get('F6')
    R['gate'] = dict(
        verdict=('PASS' if complete and not all_fails else 'FAIL'),
        complete_all_5_pairs=complete, stopping_failures=all_fails,
        counts=dict(led['counts']),
        spent=led['counts']['total'], cap=CAP,
        expired_unspent=CAP - led['counts']['total'],
        contingency_used=led['counts']['contingency'],
        F4_replay_verdict=f4['verdict'],
        F6=(f6 if f6 else 'not run (stopped before F5_hot pair)'),
        phaseB147='HOLD unchanged (separate fresh owner decision even if A-prime PASS; not authorised by this campaign)',
        ppa='unchanged (as tasked): die 3.3x3.3mm, logic 1.037, SRAM 3.109, AFE 4.77mW, FW 14718B -- no layout/RTL/firmware change in this campaign',
        retained=R['phase0']['retained'])
    save()
    print('GATE', json.dumps(R['gate'], indent=1), flush=True)

if __name__ == '__main__':
    main()
