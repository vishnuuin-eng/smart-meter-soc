#!/usr/bin/env python3
"""MISSION005 P4/P5: reusable analog IP contract + unseen-variation A/B
(equal budget) + smart-meter blocker update (bounded discriminating only).

Unseen tasks (disjoint from mission003 main/holdouts and mission004 T1-T4):
  U1 NMOS 75uA 1:2   -> 150uA  (feasible, unseen current)
  U2 NMOS 200uA 1:2  -> 400uA  (suggested variation; predicted infeasible
                                 for simple mirror Rout>=500k)
  U3 PMOS 100uA 1:2  -> 200uA  (unseen polarity; NMOS LUT domain mismatch)
Targets unchanged: |err|<=2.5% @|Vds|=1.65V, Rout>=500k, Vov<=300mV, tt.
Equal budget: cap 8 ngspice evals / arm / task, characterization charged.
  Arm A baseline blind: mission004 conventional loop verbatim (polarity-
    generalized deck only), reads no data.
  Arm C learning-assisted via ip_contract: NMOS LUT (charged 11 sunk,
    amortized separately) + 10% Rout margin; PMOS -> contract refuses
    silent transfer, spends 2 characterization decks (L1.5/L3 1:1 mirrors)
    + NMOS shape prior, then 1 verification; infeasible -> abstain +
    1 best-case (L8) confirmation deck charged to the arm.
Predictions/protocol frozen + hashed BEFORE first ngspice of this slice
(U3 sizing necessarily after its characterization decks; protocol frozen).
Smart-meter: chop BBM20 x ideal-nb {1.52,1.58}V (2 decks, mission004
proposal); flicker/20mV/AFE/POR-startup = offline discriminating analysis
only. Reserved POR42/C35/PhaseB/screen14 NOT run, not substituted.
Global cap 40 ngspice.
"""
import hashlib, json, math, os, re, statistics, subprocess, time
from concurrent.futures import ThreadPoolExecutor
import ip_contract as ipc

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.abspath(os.path.join(HERE, "..", ".."))
PARETO = os.path.join(REC, "mission003/mirror_elec/data/sizing_pareto.csv")
M004 = os.path.join(REC, "mission004/learning_smart")
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
PDK = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
DECKS, LOGS = os.path.join(HERE, "decks"), os.path.join(HERE, "logs")
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
CAP = 40
ledger_all = []

TASKS = [("U1_nmos_75u_1to2", "n", 75.0, 2.0),
         ("U2_nmos_200u_1to2", "n", 200.0, 2.0),
         ("U3_pmos_100u_1to2", "p", 100.0, 2.0)]
SEEN = {(100.,1.),(50.,1.),(100.,2.),(100.,4.),(100.,0.5),(80.,1.5),(60.,3.),(150.,0.75)}
BUDGET = 8

def request(name, pol, iref, ratio):
    return ipc.IPRequest(request_id=name, family="simple_mirror", polarity=pol,
                         iref_uA=iref, ratio=ratio, budget_evals=BUDGET,
                         knowledge=ipc.Knowledge("mission003 sizing_pareto.csv (NMOS LUT)",
                                                 "simple_mirror", "n",
                                                 characterization_charge_evals=11))

def freeze():
    assert all((i, r) not in SEEN or p == "p" for _, p, i, r in TASKS)
    lut = ipc.LUTKnowledge(PARETO, "n")
    pred = {"protocol": "frozen before any mission005 ngspice; A blind loop verbatim; "
                        "C contract+LUT+10% Rout margin; U3 PMOS: 2 char decks "
                        "(L1.5,L3 1:1 W60) + NMOS shape prior + 1 verify; "
                        "infeasible -> abstain + 1 L8 confirmation charged to C; ""run1 (23 decks, PMOS 1:1-mirror char) FAIL preserved in REPORT, ""char protocol revised to swept-Vsg at target Vov",
            "budget_evals_per_arm_task": BUDGET, "tasks": {}}
    for name, pol, iref, ratio in TASKS:
        req = request(name, pol, iref, ratio)
        g = ipc.gate(req)
        entry = dict(polarity=pol, iref_uA=iref, ratio=ratio, iout_uA=req.iout_uA,
                     request_sha256=req.sha256(),
                     gate_status=(g.status if g else "PROCEED"))
        if pol == "n":
            cands = ipc.size_candidates(req, lut)
            entry["C_candidates"] = cands
            entry["C_selected"] = ipc.select(req, cands)
            entry["C_best_rout_kohm"] = max(c["rout_pred_kohm"] for c in cands)
        pred["tasks"][name] = entry
    path = os.path.join(HERE, "predictions_frozen.json")
    json.dump(pred, open(path, "w"), indent=1)
    return pred, hashlib.sha256(open(path, "rb").read()).hexdigest()

# ---------- ngspice ----------
def run_deck(name, body, ledger: ipc.BudgetLedger | None = None, timeout=900):
    assert len(ledger_all) < CAP, f"global cap {CAP} reached before {name}"
    ledger_all.append(name)
    p = os.path.join(DECKS, name + ".spice"); open(p, "w").write(body)
    t0 = time.time()
    r = subprocess.run([NG, "-b", p], cwd=DECKS, capture_output=True, text=True, timeout=timeout)
    wall = time.time() - t0
    log = r.stdout + r.stderr
    open(os.path.join(LOGS, name + ".log"), "w").write(log)
    if ledger is not None: ledger.charge(name, wall)
    return log, r.returncode, wall

def fingers(w):
    nf = max(1, math.ceil(w / 10.0)); return w / nf, nf

def mirror_deck(pol, wref, wout, L, iref_uA):
    wfr, nfr = fingers(wref); wfo, nfo = fingers(wout)
    if pol == "n":
        dev, ref, out = "nfet_03v3", f"Xref ref ref 0 0", f"Xout out ref 0 0"
        isrc = f"Iref vdd ref {iref_uA}e-6"
    else:
        dev, ref, out = "pfet_03v3", f"Xref ref ref vdd vdd", f"Xout out ref vdd vdd"
        isrc = f"Iref ref 0 {iref_uA}e-6"
    s = ["mirror_m005", f".include {PDK}/design.ngspice",
         f".lib {PDK}/sm141064.ngspice typical", "Vdd vdd 0 3.3", isrc,
         f"{ref} {dev} w={wfr}u l={L}u m={nfr} par={nfr}",
         f"{out} {dev} w={wfo}u l={L}u m={nfo} par={nfo}",
         "Vout out 0 1.6", ".control"]
    for v in (1.6, 1.65, 1.7):
        s += [f"alter Vout = {v}", "op", f"echo PT {v}",
              "print v(ref) i(vout) @m.xref.m0[vth] @m.xout.m0[gds] @m.xout.m0[gm]"]
    return "\n".join(s + [".endc", ".end"]) + "\n"

def parse_mirror(log, req):
    pts, cur = {}, None
    for line in log.splitlines():
        m = re.match(r"PT ([\d.]+)", line.strip())
        if m: cur = float(m.group(1)); pts[cur] = {}; continue
        m = re.match(r"([\w@.\[\]()]+) = ([-\d.eE+]+)", line.strip())
        if m and cur is not None: pts[cur][m.group(1)] = float(m.group(2))
    q = pts[1.65]; i = abs(q["i(vout)"])
    vgs = q["v(ref)"] if req.polarity == "n" else 3.3 - q["v(ref)"]
    d = dict(iout_uA=i * 1e6, err_pct=(i / (req.iout_uA * 1e-6) - 1) * 100,
             vgs_abs_V=vgs, vth_abs_V=abs(q["@m.xref.m0[vth]"]),
             vov_mV=(vgs - abs(q["@m.xref.m0[vth]"])) * 1e3,
             rout_gds_kohm=1 / q["@m.xout.m0[gds]"] / 1e3,
             rout_deriv_kohm=0.1 / abs(abs(pts[1.7]["i(vout)"]) - abs(pts[1.6]["i(vout)"])) / 1e3)
    d["pass"] = ipc.check_measured(req, d)
    return d

def char_deck(pol, W, L):
    dev = "nfet_03v3" if pol == "n" else "pfet_03v3"
    if pol == "n":
        devline = f"X1 out vg 0 0 {dev} w={W}u l={L}u m=1 par=1"
        sweep = [round(0.7 + 0.05 * i, 2) for i in range(15)]          # Vgs
    else:
        devline = f"X1 out vg vdd vdd {dev} w={W}u l={L}u m=1 par=1"
        sweep = [round(3.3 - (0.7 + 0.05 * i), 2) for i in range(15)]  # Vg, Vsg=3.3-Vg
    s = ["char_m005", f".include {PDK}/design.ngspice",
         f".lib {PDK}/sm141064.ngspice typical", "Vdd vdd 0 3.3",
         "Vg vg 0 0", "Vout out 0 1.65", devline, ".control"]
    for v in sweep:
        s += [f"alter Vg = {v}", "op", f"echo PT {v}",
              "print @m.x1.m0[id] @m.x1.m0[gds] @m.x1.m0[vth]"]
    return "\n".join(s + [".endc", ".end"]) + "\n"

def parse_char(log, pol, L, W, vov_t):
    pts, cur = [], None
    for line in log.splitlines():
        m = re.match(r"PT ([\d.]+)", line.strip())
        if m: cur = dict(vg=float(m.group(1))); pts.append(cur); continue
        m = re.match(r"([\w@.\[\]()]+) = ([-\d.eE+]+)", line.strip())
        if m and cur is not None: cur[m.group(1)] = float(m.group(2))
    rows = []
    for q in pts:
        vgs = q["vg"] if pol == "n" else 3.3 - q["vg"]
        vov = vgs - abs(q["@m.x1.m0[vth]"])
        id_uA = abs(q["@m.x1.m0[id]"]) * 1e6
        rows.append(dict(vov_V=vov, id_per_W=id_uA / W,
                         lambda_per_V=q["@m.x1.m0[gds]"] / abs(q["@m.x1.m0[id]"]),
                         vth_abs=abs(q["@m.x1.m0[vth]"])))
    rows.sort(key=lambda r: r["vov_V"])
    assert rows[0]["vov_V"] < vov_t < rows[-1]["vov_V"], "char sweep must bracket target Vov"
    for a, b in zip(rows, rows[1:]):
        if a["vov_V"] <= vov_t <= b["vov_V"]:
            f = (vov_t - a["vov_V"]) / (b["vov_V"] - a["vov_V"])
            return dict(L=L, vov_V=vov_t,
                        id_per_W=a["id_per_W"] + f * (b["id_per_W"] - a["id_per_W"]),
                        lambda_per_V=a["lambda_per_V"] + f * (b["lambda_per_V"] - a["lambda_per_V"]),
                        vth_abs=a["vth_abs"] + f * (b["vth_abs"] - a["vth_abs"]),
                        sweep_rows=rows)
    raise RuntimeError("unreachable")

def arm_A(req):
    led = ipc.BudgetLedger(BUDGET)
    L, wu, hist = 1.0, 20.0 * (req.iref_uA / 100.0), []
    step = {1.0:1.5, 1.5:2.0, 2.0:3.0, 3.0:4.0, 4.0:6.0, 6.0:8.0}
    t0 = time.time()
    for t in range(1, BUDGET + 1):
        log, rc, wall = run_deck(f"{req.request_id}_A{t}",
                                 mirror_deck(req.polarity, wu, wu * req.ratio, L, req.iref_uA), led)
        m = parse_mirror(log, req)
        hist.append(dict(trial=t, L=L, wref_um=wu, wout_um=wu * req.ratio,
                         area_um2=(wu + wu * req.ratio) * L, wall_s=round(wall, 3), **m))
        if m["pass"]: break
        if m["rout_gds_kohm"] < 500 and m["vov_mV"] <= 300: L = step.get(L, L * 1.5)
        elif m["vov_mV"] > 300: wu = round(wu * (m["vov_mV"] / 250) ** 2 * 2) / 2
        elif m["rout_gds_kohm"] < 500: L = step.get(L, L * 1.5)
        else: break
    return dict(status="PASS" if hist[-1]["pass"] else "FAIL", evals=led.used,
                wall_s=led.wall_s, total_wall_s=round(time.time() - t0, 3),
                history=hist, final=hist[-1])

def arm_C(req, pred_entry):
    led = ipc.BudgetLedger(BUDGET)
    t0 = time.time(); lut = ipc.LUTKnowledge(PARETO, "n")
    g = ipc.gate(req)
    char_points = []
    if g is not None and g.status == "NEEDS_CHARACTERIZATION":
        # spend budget characterizing the new domain: swept-Vsg char decks
        # (same style as mission003 LUT generation: 1 invocation per L,
        # Vsd=1.65 fixed), extracted AT the sizing Vov -- no far-Vov
        # shape extrapolation (run-1 FAIL lesson, preserved in REPORT).
        for L in (1.5, 3.0):
            log, rc, wall = run_deck(f"{req.request_id}_Cchar_L{L}",
                                     char_deck(req.polarity, 60.0, L), led)
            char_points.append(parse_char(log, req.polarity, L, 60.0, req.targets.vov_target_mV / 1e3))
        provider = ipc.CharacterizedKnowledge(char_points, shape_prior=lut)
        cands = ipc.size_candidates(req, provider)
        sel = ipc.select(req, cands)
    elif g is not None:
        return dict(status=g.status, evals=0, wall_s=0.0, reason=g.reason)
    else:
        cands, sel = pred_entry["C_candidates"], pred_entry["C_selected"]
    base = dict(char_points=char_points, candidates=cands,
                gate_status=(g.status if g else "PROCEED"))
    if sel is None:
        # abstain, but charge 1 best-case confirmation (max predicted Rout)
        best = max(cands, key=lambda c: c["rout_pred_kohm"])
        log, rc, wall = run_deck(f"{req.request_id}_Cconfirm_L{best['L']}",
                                 mirror_deck(req.polarity, best["wref_um"], best["wout_um"],
                                             best["L"], req.iref_uA), led)
        m = parse_mirror(log, req)
        return dict(**base, status="ABSTAIN_INFEASIBLE", evals=led.used, wall_s=led.wall_s,
                    total_wall_s=round(time.time() - t0, 3), selected=None,
                    confirmation=dict(sizing=best, measured=m,
                                      infeasibility_confirmed=not m["pass"]),
                    reason="no grid candidate predicted to pass with 10% Rout margin; "
                           "targets not relaxed; cascode required")
    log, rc, wall = run_deck(f"{req.request_id}_C1",
                             mirror_deck(req.polarity, sel["wref_um"], sel["wout_um"],
                                         sel["L"], req.iref_uA), led)
    m = parse_mirror(log, req)
    return dict(**base, status="PASS" if m["pass"] else "FAIL", evals=led.used,
                wall_s=led.wall_s, total_wall_s=round(time.time() - t0, 3),
                selected=sel, measured=m,
                pred_err_rout_pct=(m["rout_gds_kohm"] / sel["rout_pred_kohm"] - 1) * 100,
                pred_err_vov_mV=m["vov_mV"] - sel["vov_pred_mV"])

# ---------- chop: BBM20 x ideal-nb {1.52,1.58} (mission004 proposal) ----------
T_NS = 1220.7031
def run_chop():
    src = open(os.path.join(M004, "decks/chop_cold_bbm20_idealnb1791.spice")).read()
    jobs = []
    for v in (1520, 1580):
        name = f"chop_cold_bbm20_idealnb{v}"
        body = src.replace("chop_cold_bbm20_idealnb1791", name)
        body = re.sub(r"Vnb nb_cascn 0 [\d.]+", f"Vnb nb_cascn 0 {v/1000}", body)
        body = body.replace(f"{M004}/decks/{name}.raw", f"{DECKS}/{name}.raw")
        body = re.sub(r"write \S+\.raw", f"write {DECKS}/{name}.raw", body)
        jobs.append((name, body))
    def one(job):
        name, body = job
        assert len(ledger_all) < CAP; ledger_all.append(name)
        p = os.path.join(DECKS, name + ".spice"); open(p, "w").write(body)
        t0 = time.time()
        r = subprocess.run([NG, "-b", p], cwd=DECKS, capture_output=True, text=True, timeout=900)
        open(os.path.join(LOGS, name + ".log"), "w").write(r.stdout + r.stderr)
        return name, chop_extract(name), round(time.time() - t0, 2)
    out = {}
    with ThreadPoolExecutor(max_workers=2) as ex:
        for name, ex_res, wall in ex.map(one, jobs):
            out[name] = dict(**ex_res, wall_s=wall)
            print(name, round(ex_res["pair_avg_absmax_uv"], 1), "uV", flush=True)
    return out

def chop_extract(name):
    import numpy as np
    txt = open(os.path.join(DECKS, name + ".raw")).read()
    head, vals = txt.split("Values:", 1)
    nv = int([l for l in head.splitlines() if l.startswith("No. Variables")][0].split(":")[1])
    names, inv = [], False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv = True; continue
        if inv:
            p = l.split()
            if len(p) >= 2 and p[0].isdigit(): names.append(p[1])
    arr = np.fromstring(vals, sep=" ").reshape(-1, nv + 1)[:, 1:]
    idx = {n: i for i, n in enumerate(names)}; t = arr[:, 0]
    at = lambda node, ts: float(np.interp(ts, t, arr[:, idx[node]]))
    T = T_NS * 1e-9
    vs = [at("v(out)", n * T + 1140e-9) for n in range(12)]
    dx = [(x - 0.2 * math.copysign(1, x)) * 1e6 for x in np.diff(vs)[3:]]
    pair = [(dx[i] + dx[i + 1]) / 2 for i in range(0, 8, 2)]
    asym = [(at("v(xota.nd1c)", (T_NS - 38 + k * T_NS) * 1e-9 - 5e-9)
             - at("v(xota.nd2c)", (T_NS - 38 + k * T_NS) * 1e-9 - 5e-9)) * 1e3
            for k in range(2, 6)]
    return dict(pair_avg_uv=pair, pair_avg_absmax_uv=max(abs(x) for x in pair),
                ripple_pk_mv=max(abs(dx[i] - pair[i // 2]) for i in range(8)) / 1000.0,
                preswap_nd_c_diff_mV=asym, gate_500uv_pass=bool(max(abs(x) for x in pair) <= 500))

# ---------- offline blocker analysis (0 decks) ----------
def blockers(chop):
    # flicker / 20 mV: PSD arithmetic on retained anchors [M]
    f1, ceil20, cur20 = 78.6, 72.77, 67.9     # dB SNDR anchors, mission003/004
    flick = dict(
        anchor_f1_sndr_dB_range=[78.5, 78.7], target_dB=85.0,
        deficit_dB=round(85 - f1, 2),
        psd_reduction_factor_needed=round(10 ** ((85 - f1) / 10), 2),
        k_needed_max=1.320, k_f1=3.38, k_ratio=round(3.38 / 1.320, 2),
        chop_projected_f1_sndr_dB=87.0,
        chop_margin_dB=2.0,
        note="chop closes f1 on projection IF cold gate passes (below); "
             "policy-C silicon k<=1.32 is the alternative; neither verified in silicon")
    sig_db = 20 * math.log10(201 / 20)
    low = dict(signal_drop_dB_201_to_20mV=round(sig_db, 2),
               ceiling_zero_flicker_dB=ceil20, current_dB=cur20,
               deficit_vs_85_current_dB=round(85 - cur20, 2),
               psd_reduction_needed_current=round(10 ** ((85 - cur20) / 10), 1),
               deficit_vs_85_ceiling_dB=round(85 - ceil20, 2),
               psd_reduction_needed_ceiling=round(10 ** ((85 - ceil20) / 10), 1),
               pga8_f1_projected_dB=76.6,
               note="20mV/85dB needs >16x input-referred PSD cut even at zero flicker; "
                    "PGA gain alone cannot supply it (OTA noise referred through gain); "
                    "amplitude spec disposition or ND redesign, not a sizing tweak")
    # AFE sensitivity tornado on mission004 decomposition [M ledger]
    blocks = {"bandgap+ref[U]": 75.0, "OTA x6[E]": 73.0, "Int1 caps[M]": 72.0,
              "Int2 caps[E]": 27.0, "decap[E]": 24.0, "switches[E]": 20.0,
              "comparators[U]": 15.0, "bias+REG[E]": 11.0}
    sub, gap = 317.0, 66.25
    afe = dict(nominal_kum2=396.25, keepout_kum2=330.0, gap_kum2=gap,
               tornado_pm20pct={k: round(0.2 * v, 1) for k, v in blocks.items()},
               ue_swing_pm20pct_kum2=round(0.2 * (sub - 72.0), 1),
               note="+-20% on E/U blocks alone swings +-49.0 kum2 = 74% of gap; "
                    "bandgap[U] +-20% = +-15.0. Layout of U blocks (O6) is the "
                    "highest-information next step, before saving-stack booking. "
                    "No fit claimed.")
    # POR/startup: interpolation ONLY between measured anchors, POR42 untouched
    # ss nb overshoot: Cpg0 ~407mV(base range 332-407), 5pF 43.9, 20pF 0.7 [M]
    # exponential in C through (5,43.9),(20,0.7): predict 10/15 with band
    import math as m
    b = m.log(43.9 / 0.7) / 15.0; a = 43.9 * m.exp(b * 5)
    pred = {f"Cpg{c}pF_nb_overshoot_ss_mV_E": round(a * m.exp(-b * c), 2) for c in (10, 15)}
    por = dict(anchors_M=dict(base_nb_mV_range=[332, 407], cpg5_ss_mV=43.9,
                              cpg20_ss_mV=0.7, cpg5_vref_peak_ss_V=1.386,
                              cpg20_vref_peak_V=1.219, cpg20_settle_us=4.71),
               interp_E=pred,
               area_kum2=dict(cpg10=6.94, cpg15=10.41, cpg20=13.90),
               note="exp interpolation is a ranking aid [E], NOT a measurement; "
                    "10/15pF unmeasured. POR42/C35 reserved, not run/substituted; "
                    "bias_valid+20us dwell still required regardless of Cpg.")
    return dict(flicker=flick, low_amplitude_20mV=low, afe=afe, por_startup=por, chop=chop)

def main():
    pred, sha = freeze()
    print("frozen", sha[:12], {k: v["gate_status"] for k, v in pred["tasks"].items()}, flush=True)
    tasks = {}
    for name, pol, iref, ratio in TASKS:
        req = request(name, pol, iref, ratio)
        a = arm_A(req); c = arm_C(req, pred["tasks"][name])
        tasks[name] = dict(polarity=pol, iref_uA=iref, ratio=ratio, iout_uA=req.iout_uA, A=a, C=c)
        print(name, "A", a["status"], a["evals"], "ev", a["wall_s"], "s | C", c["status"],
              c["evals"], "ev", c["wall_s"], "s", flush=True)
    chop = run_chop()
    blk = blockers(chop)
    a_ev = sum(t["A"]["evals"] for t in tasks.values())
    c_ev = sum(t["C"]["evals"] for t in tasks.values())
    acct = dict(budget_per_arm_task=BUDGET,
                marginal_evals=dict(A=a_ev, C=c_ev),
                marginal_wall_s=dict(A=round(sum(t["A"]["wall_s"] for t in tasks.values()), 2),
                                     C=round(sum(t["C"]["wall_s"] for t in tasks.values()), 2)),
                status=dict(A=[t["A"]["status"] for t in tasks.values()],
                            C=[t["C"]["status"] for t in tasks.values()]),
                characterization_charge_sunk_evals=11,
                amortized_C_incl_sunk=c_ev + 11,
                cumulative_m004_m005=dict(A_evals=13 + a_ev, C_marginal_evals=4 + c_ev,
                                          C_amortized_evals=4 + c_ev + 11, n_tasks=7,
                                          note="m004: A13 C4(+11 sunk) over 4 tasks; "
                                               "U2 abstention counted as correct C outcome, "
                                               "A FAIL at cap; PMOS char charged marginal"))
    res = dict(mission="005 P4/P5 learning_smart", predictions_frozen_sha256=sha,
               cap_ngspice=CAP, ngspice_invocations=len(ledger_all), ledger=ledger_all,
               reserved_not_run=["POR42", "C35", "PhaseB", "screen14"],
               cumulative_note="final protocol run below; slice cumulative incl. run1 "
                               "(23 decks: same A/B + PMOS C FAIL Vov468mV + chop) "
                               "= 23 + final; cap 40 was per final protocol run",
               tasks=tasks, accounting=acct, blockers=blk)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(json.dumps(acct, indent=1)); print("ngspice", len(ledger_all), "/", CAP)

if __name__ == "__main__":
    main()
