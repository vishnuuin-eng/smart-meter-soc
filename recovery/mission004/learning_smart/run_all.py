#!/usr/bin/env python3
"""MISSION004 Phase E/F: learning holdout (A/B/C) + smart-meter transfer.

Protocol (frozen before any ngspice in this slice):
- Tasks are mirror ratios/currents NOT in mission003 (main 100u 1:1;
  holdouts 50u 1:1, 100u 1:2, 100u 1:4). Targets unchanged from
  mission003 holdouts: |err|<=2.5% @Vout=1.65V, Rout>=500kohm at actual
  Iout, Vov<=300mV, tt, VDD=3.3V, simple NMOS mirror nfet_03v3.
- Arm A (cold/blind): mission003 conventional procedure verbatim
  (start L=1, Wunit=20*Iref/100u; if Rout<500k & Vov<=300 step L up
  1->1.5->2->3->4->6; elif Vov>300 Wunit*=(Vov/250)^2 rounded 0.5;
  cap 8 decks/task). Reads NO mission003 data.
- Arm B (analytic only): square law with single anchor kn'=155.496
  uA/V^2, Vth=0.66925V, lambda(L)=0.012693*2/L (all = the L=2/Vov=250mV
  row of mission003 sizing_pareto.csv; charged 1 characterization deck).
- Arm C (LUT): per-L Id/W and lambda interpolated in Vov from
  mission003 sizing_pareto.csv only (charged 11 characterization decks:
  8 L-char + 3 W-scale, as counted in mission003).
- B and C share identical selection rule: Vov_t=220mV (mission003 robust
  target), L grid {0.5,1,1.5,2,3,4,6,8}, smallest gate area
  (Wref+Wout)*L with predicted Rout>=500k, |err_pred|<=2.5%
  (err_pred=lambda*(1.65-Vgs_pred)), Vov_pred=220mV. One verification
  deck each; a first-shot FAIL is preserved, not iterated away.
- predictions_frozen.json (+sha256) is written BEFORE the first ngspice
  invocation of this slice; sizing code reads only sizing_pareto.csv
  (B/C) and nothing (A). No holdout/result/log file is read by sizing.
- Chop: 12-deck bounded discriminating subset of mission003 P-CHOP-32
  (8 stage-1 + 4 interaction/threshold decks added after stage-1 showed
  BBM and ideal-nb are the discriminating levers; disclosed, not frozen),
  derived by text transform of the existing p1a_chop100_cold/typical
  decks (read-only source). Not POR42/C35/PhaseB/screen14.
- AFE: offline decomposition of mission003 smartmeter ledger (read-only).
Cap: 48 ngspice invocations total (A<=32, B=4, C=4, chop=12).
"""
import csv, hashlib, json, math, os, re, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.abspath(os.path.join(HERE, "..", ".."))
PARETO = os.path.join(REC, "mission003/mirror_elec/data/sizing_pareto.csv")
AFE_SRC = os.path.join(REC, "mission003/smartmeter/results.json")
CHOP_SRC = os.path.join(REC, "mission/continuous-branch-chop-exec/decks")
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
PDK = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
DECKS = os.path.join(HERE, "decks"); LOGS = os.path.join(HERE, "logs")
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
CAP = 48
ledger = []

TASKS = [  # name, Iref uA, ratio Iout/Iref  (all unseen in mission003)
    ("T1_100u_1to0p5", 100.0, 0.5),
    ("T2_80u_1to1p5",   80.0, 1.5),
    ("T3_60u_1to3",     60.0, 3.0),
    ("T4_150u_1to0p75", 150.0, 0.75),
]
MISSION003_SEEN = {(100.0, 1.0), (50.0, 1.0), (100.0, 2.0), (100.0, 4.0)}
L_GRID = [0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0]
VOV_T = 0.220

# ---------- sizing models (no ngspice, no result files) ----------
def load_pareto():
    rows = list(csv.DictReader(open(PARETO)))
    return [{k: float(v) for k, v in r.items()} for r in rows]

def interp_vov(rows, L, vov, col):
    pts = sorted((r["vov_t"], r[col]) for r in rows if r["L"] == L)
    if vov <= pts[0][0]:
        (x0, y0), (x1, y1) = pts[0], pts[1]
    elif vov >= pts[-1][0]:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
    else:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 <= vov <= x1:
                break
    return y0 + (y1 - y0) * (vov - x0) / (x1 - x0)

def size_B(iref_uA, ratio):
    """Analytic square-law, single L2 anchor."""
    kn, vth, lam2 = 155.4964269915778, 0.6692479, 0.012693027397848456
    cands = []
    for L in L_GRID:
        lam = lam2 * 2.0 / L
        wref = 2.0 * iref_uA * L / (kn * VOV_T ** 2)
        wout = wref * ratio
        iout = iref_uA * ratio
        rout = 1.0 / (lam * iout * 1e-6) / 1e3
        err = lam * (1.65 - (vth + VOV_T)) * 100
        cands.append(dict(L=L, wref=wref, wout=wout, rout_pred_kohm=rout,
                          err_pred_pct=err, vov_pred_mV=VOV_T * 1e3,
                          area_um2=(wref + wout) * L))
    ok = [c for c in cands if c["rout_pred_kohm"] >= 500 and abs(c["err_pred_pct"]) <= 2.5]
    return (min(ok, key=lambda c: c["area_um2"]) if ok else None), cands

def size_C(rows, iref_uA, ratio):
    """LUT interpolation from sizing_pareto.csv only."""
    cands = []
    for L in L_GRID:
        idw = interp_vov(rows, L, VOV_T, "id_per_W_uA_um")
        lam = interp_vov(rows, L, VOV_T, "lambda_per_V")
        vth = interp_vov(rows, L, VOV_T, "vth")
        wref = iref_uA / idw
        wout = wref * ratio
        iout = iref_uA * ratio
        rout = 1.0 / (lam * iout * 1e-6) / 1e3
        err = lam * (1.65 - (vth + VOV_T)) * 100
        cands.append(dict(L=L, wref=wref, wout=wout, rout_pred_kohm=rout,
                          err_pred_pct=err, vov_pred_mV=VOV_T * 1e3,
                          area_um2=(wref + wout) * L, id_per_W=idw, lam=lam))
    ok = [c for c in cands if c["rout_pred_kohm"] >= 500 and abs(c["err_pred_pct"]) <= 2.5]
    return (min(ok, key=lambda c: c["area_um2"]) if ok else None), cands

def freeze_predictions():
    assert all((i, r) not in MISSION003_SEEN for _, i, r in TASKS), "leakage: seen task"
    rows = load_pareto()
    pred = {"protocol": "B/C predictions frozen before any mission004 ngspice; "
                        "sizing reads only mission003 sizing_pareto.csv (C) / its L2 anchor row (B); "
                        "A reads no data",
            "targets": dict(err_pct_max=2.5, rout_kohm_min=500, vov_mV_max=300,
                            vout_V=1.65, vov_target_mV=220),
            "tasks": {}}
    for name, iref, ratio in TASKS:
        b, bc = size_B(iref, ratio)
        c, cc = size_C(rows, iref, ratio)
        pred["tasks"][name] = dict(iref_uA=iref, ratio=ratio, iout_target_uA=iref * ratio,
                                   B=b, C=c, B_candidates=bc, C_candidates=cc)
    path = os.path.join(HERE, "predictions_frozen.json")
    with open(path, "w") as f:
        json.dump(pred, f, indent=1)
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    return pred, sha

# ---------- ngspice ----------
def run_deck(name, body, timeout=600):
    assert len(ledger) < CAP, f"cap {CAP} reached before {name}"
    ledger.append(name)
    p = os.path.join(DECKS, name + ".spice")
    open(p, "w").write(body)
    r = subprocess.run([NG, "-b", p], cwd=DECKS, capture_output=True,
                       text=True, timeout=timeout)
    log = r.stdout + r.stderr
    open(os.path.join(LOGS, name + ".log"), "w").write(log)
    return log, r.returncode

def fingers(w):
    nf = max(1, math.ceil(w / 10.0)); return w / nf, nf

def mirror_deck(wref, wout, L, iref_uA):
    wfr, nfr = fingers(wref); wfo, nfo = fingers(wout)
    s = ["mirror_m004", f".include {PDK}/design.ngspice",
         f".lib {PDK}/sm141064.ngspice typical", "Vdd vdd 0 3.3",
         f"Iref vdd ref {iref_uA}e-6",
         f"Xref ref ref 0 0 nfet_03v3 w={wfr}u l={L}u m={nfr} par={nfr}",
         f"Xout out ref 0 0 nfet_03v3 w={wfo}u l={L}u m={nfo} par={nfo}",
         "Vout out 0 1.6", ".control"]
    for v in (1.6, 1.65, 1.7):
        s += [f"alter Vout = {v}", "op", f"echo PT {v}",
              "print v(ref) i(vout) @m.xref.m0[vth] @m.xref.m0[vdsat] "
              "@m.xout.m0[gds] @m.xout.m0[gm] @m.xout.m0[id]"]
    return "\n".join(s + [".endc", ".end"]) + "\n"

def parse_mirror(log, iref_uA, ratio):
    pts, cur = {}, None
    for line in log.splitlines():
        m = re.match(r"PT ([\d.]+)", line.strip())
        if m: cur = float(m.group(1)); pts[cur] = {}; continue
        m = re.match(r"([\w@.\[\]()]+) = ([-\d.eE+]+)", line.strip())
        if m and cur is not None: pts[cur][m.group(1)] = float(m.group(2))
    q = pts[1.65]; i = -q["i(vout)"]
    d = dict(iout_uA=i * 1e6, err_pct=(i / (ratio * iref_uA * 1e-6) - 1) * 100,
             vgs_V=q["v(ref)"], vth_V=q["@m.xref.m0[vth]"],
             vov_mV=(q["v(ref)"] - q["@m.xref.m0[vth]"]) * 1e3,
             rout_gds_kohm=1 / q["@m.xout.m0[gds]"] / 1e3,
             rout_deriv_kohm=0.1 / ((-pts[1.7]["i(vout)"]) - (-pts[1.6]["i(vout)"])) / 1e3)
    d["pass"] = abs(d["err_pct"]) <= 2.5 and d["rout_gds_kohm"] >= 500 and d["vov_mV"] <= 300
    return d

def arm_A(name, iref, ratio):
    L, wu, hist = 1.0, 20.0 * (iref / 100.0), []
    step = {1.0: 1.5, 1.5: 2.0, 2.0: 3.0, 3.0: 4.0, 4.0: 6.0, 6.0: 8.0}
    for t in range(1, 9):
        log, rc = run_deck(f"{name}_A{t}", mirror_deck(wu, wu * ratio, L, iref))
        m = parse_mirror(log, iref, ratio)
        hist.append(dict(trial=t, L=L, wref=wu, wout=wu * ratio,
                         area_um2=(wu + wu * ratio) * L, **m))
        if m["pass"]:
            break
        if m["rout_gds_kohm"] < 500 and m["vov_mV"] <= 300:
            L = step.get(L, L * 1.5)
        elif m["vov_mV"] > 300:
            wu = round(wu * (m["vov_mV"] / 250) ** 2 * 2) / 2
        elif m["rout_gds_kohm"] < 500:
            L = step.get(L, L * 1.5)
        else:
            break
    return dict(evals=len(hist), history=hist, final=hist[-1],
                pass_=hist[-1]["pass"])

def arm_BC(name, iref, ratio, arm, sized):
    if sized is None:
        return dict(evals=0, abstain=True, pass_=False,
                    reason="no L in grid predicted to pass (infeasible, target not relaxed)")
    log, rc = run_deck(f"{name}_{arm}1",
                       mirror_deck(sized["wref"], sized["wout"], sized["L"], iref))
    m = parse_mirror(log, iref, ratio)
    return dict(evals=1, abstain=False, sized=sized, measured=m, pass_=m["pass"],
                pred_err_rout_pct=(m["rout_gds_kohm"] / sized["rout_pred_kohm"] - 1) * 100,
                pred_err_err_pp=m["err_pct"] - sized["err_pred_pct"],
                pred_err_vov_mV=m["vov_mV"] - sized["vov_pred_mV"])

# ---------- chop discriminating subset ----------
T_NS = 1220.7031
def chop_body(variant):
    src = "p1a_chop100_cold.spice" if variant != "tt_both" else "p1a_chop100_typical.spice"
    body = open(os.path.join(CHOP_SRC, src)).read()
    name = f"chop_{variant}"
    body = body.replace(src.replace(".spice", ""), name, 1)
    # save internal nd/g nodes too (the mission003 evidence hole)
    body = re.sub(r"write \S+ v\(out\) v\(n1\) v\(nb_cascn\)",
                  f"write {DECKS}/{name}.raw v(out) v(n1) v(nb_cascn) "
                  "v(xota.nd1a) v(xota.nd2a) v(xota.nd1b) v(xota.nd2b) "
                  "v(xota.nd1c) v(xota.nd2c) v(xota.g1) v(xota.g2) v(chop) v(chop_b)",
                  body)
    if variant == "cold_gate_only":
        for s in ("Swa1 nd1a nd1c chop 0 swchop", "Swa2 nd1a nd2c chop_b 0 swchop",
                  "Swa3 nd2a nd2c chop 0 swchop", "Swa4 nd2a nd1c chop_b 0 swchop",
                  "Swb1 nd1b nd1c chop 0 swchop", "Swb2 nd1b nd2c chop_b 0 swchop",
                  "Swb3 nd2b nd2c chop 0 swchop", "Swb4 nd2b nd1c chop_b 0 swchop"):
            body = body.replace(s + "\n", "")
        body = body.replace(".ends ota_chop",
                            "Rwa1 nd1a nd1c 0.001\nRwa2 nd2a nd2c 0.001\n"
                            "Rwb1 nd1b nd1c 0.001\nRwb2 nd2b nd2c 0.001\n.ends ota_chop")
    elif variant == "cold_nd_only":
        for s in ("Swi1 inp g1 chop 0 swchop", "Swi2 inn g1 chop_b 0 swchop",
                  "Swi3 inn g2 chop 0 swchop", "Swi4 inp g2 chop_b 0 swchop"):
            body = body.replace(s + "\n", "")
        body = body.replace(".ends ota_chop",
                            "Rwi1 inp g1 0.001\nRwi2 inn g2 0.001\n.ends ota_chop")
    if "bbm" in variant:
        dead = 50.0 if "bbm50" in variant else 20.0
        # PWL clocks: both off 20ns at every swap transition
        t0, per = T_NS - 38.0, 2 * T_NS
        def pwl(first_high):
            pts, state, t = [], first_high, 0.0
            pts.append(f"0 {3.3 if state else 0}")
            k = 0
            while True:
                tr = t0 + k * T_NS
                if tr > 12 * T_NS: break
                pts.append(f"{tr:.3f}n {3.3 if state else 0}")
                pts.append(f"{tr+2:.3f}n 0")                    # fall (both off)
                pts.append(f"{tr+dead:.3f}n 0")
                state = not state
                pts.append(f"{tr+dead+2:.3f}n {3.3 if state else 0}")  # rise after dead time
                k += 1
            pts.append(f"{12*T_NS:.3f}n {3.3 if state else 0}")
            return " ".join(pts)
        body = re.sub(r"Vchop chop 0 PULSE\(.*\)", f"Vchop chop 0 PWL({pwl(True)})", body)
        body = re.sub(r"Vchopb chop_b 0 PULSE\(.*\)", f"Vchopb chop_b 0 PWL({pwl(False)})", body)
    if "idealnb" in variant:
        v = int(re.search(r"idealnb(\d+)", variant).group(1)) / 1000.0
        body = body.replace("Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x",
                            "Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x\n"
                            f"Vnb nb_cascn 0 {v}")
    if "ron1000" in variant:
        body = body.replace("ron=100 roff", "ron=1000 roff")
    return name, body

def read_raw(path):
    txt = open(path).read(); head, vals = txt.split("Values:", 1)
    nv = int([l for l in head.splitlines()
              if l.startswith("No. Variables")][0].split(":")[1])
    names, inv = [], False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv = True; continue
        if inv:
            p = l.split()
            if len(p) >= 2 and p[0].isdigit(): names.append(p[1])
    import numpy as np
    arr = np.fromstring(vals, sep=" ").reshape(-1, nv + 1)[:, 1:]
    return names, arr

def chop_extract(name, log):
    import numpy as np
    names, rows = read_raw(os.path.join(DECKS, name + ".raw"))
    idx = {n: i for i, n in enumerate(names)}
    t = rows[:, 0]
    def at(node, ts):
        return float(np.interp(ts, t, rows[:, idx[node]]))
    T = T_NS * 1e-9
    vals = [at("v(out)", n * T + 1140e-9) for n in range(12)]
    dx = [float((x - 0.2 * math.copysign(1, x)) * 1e6)
          for x in np.diff(vals)[3:]]
    pair = [(dx[i] + dx[i + 1]) / 2 for i in range(0, 8, 2)]
    ripple = max(abs(dx[i] - pair[i // 2]) for i in range(8)) / 1000.0
    # pre-swap asymmetry + post-swap kick at swaps k=2..5 (settled cycles)
    asym, kicks = [], []
    for k in range(2, 6):
        tr = (T_NS - 38.0 + k * T_NS) * 1e-9
        asym.append(dict(
            nd_c_diff_mV=(at("v(xota.nd1c)", tr - 5e-9) - at("v(xota.nd2c)", tr - 5e-9)) * 1e3,
            nd_a_diff_mV=(at("v(xota.nd1a)", tr - 5e-9) - at("v(xota.nd2a)", tr - 5e-9)) * 1e3,
            nd_b_diff_mV=(at("v(xota.nd1b)", tr - 5e-9) - at("v(xota.nd2b)", tr - 5e-9)) * 1e3,
            g_diff_mV=(at("v(xota.g1)", tr - 5e-9) - at("v(xota.g2)", tr - 5e-9)) * 1e3,
            nb_pre_V=at("v(nb_cascn)", tr - 5e-9)))
        win = (t >= tr) & (t <= tr + 100e-9)
        def peak(node):
            return float(np.max(np.abs(rows[win, idx[node]] - at(node, tr - 5e-9)))) * 1e3
        kicks.append(dict(out_peak100_mV=peak("v(out)"), n1_peak100_mV=peak("v(n1)"),
                          nb_peak100_mV=peak("v(nb_cascn)")))
    op = {}
    for line in log.splitlines():
        m = re.match(r"(v\(nb_cascn\)|v\(out\)|i\(vdd\)) = ([-\d.eE+]+)", line.strip())
        if m: op[m.group(1)] = float(m.group(2))
    return dict(pair_avg_uv=pair, pair_avg_absmax_uv=max(abs(x) for x in pair),
                ripple_pk_mv=ripple, dx_err_signed_uv=dx, op=op,
                preswap_asym=asym, kick_peak100=kicks,
                gate_500uv_pass=max(abs(x) for x in pair) <= 500)

CHOP_VARIANTS = ["cold_both", "cold_gate_only", "cold_nd_only", "cold_bbm20",
                 "cold_idealnb1791", "cold_idealnb1458", "cold_ron1000", "tt_both",
                 "cold_bbm50", "cold_bbm20_ron1000", "cold_idealnb1650",
                 "cold_bbm20_idealnb1791"]

def run_chop():
    jobs = [chop_body(v) for v in CHOP_VARIANTS]
    # reserve ledger slots in declared order, run 4-way parallel
    for name, _ in jobs:
        assert len(ledger) < CAP; ledger.append(name)
    def one(job):
        name, body = job
        p = os.path.join(DECKS, name + ".spice"); open(p, "w").write(body)
        r = subprocess.run([NG, "-b", p], cwd=DECKS, capture_output=True,
                           text=True, timeout=900)
        log = r.stdout + r.stderr
        open(os.path.join(LOGS, name + ".log"), "w").write(log)
        return name, log, r.returncode
    out = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for name, log, rc in ex.map(one, jobs):
            out[name] = dict(rc=rc, **chop_extract(name, log))
            print(name, "pair_absmax_uV", round(out[name]["pair_avg_absmax_uv"], 1),
                  "ripple_mV", round(out[name]["ripple_pk_mv"], 3), flush=True)
    return out

# ---------- AFE decomposition (offline) ----------
def afe_decomp():
    src = json.load(open(AFE_SRC))["afe"]
    blocks = src["blocks"]; sub = src["subtotal_kum2"]; rout = src["routing_guard_kum2"]
    tot = src["nominal_total_kum2"]; keep = src["keepout_kum2"]
    shared_names = {"bandgap+reference (shared)", "bias_gen+REG incr (shared)",
                    "decap supply+bias (shared)"}
    shared = sum(b["nominal_kum2"] for b in blocks if b["name"] in shared_names)
    per_ch_total = sub - shared
    by_label = {}
    for b in blocks:
        by_label[b["label"]] = by_label.get(b["label"], 0) + b["nominal_kum2"]
    ranked = sorted(blocks, key=lambda b: -b["nominal_kum2"])
    gap = tot - keep
    return dict(
        source="mission003/smartmeter/results.json afe (read-only)",
        blocks=[dict(**b, share_subtotal_pct=round(100 * b["nominal_kum2"] / sub, 1),
                     share_total_pct=round(100 * b["nominal_kum2"] / tot, 1),
                     gap_if_alone_pct_of_block=round(100 * gap / b["nominal_kum2"], 1))
                for b in ranked],
        subtotal_kum2=sub, routing_guard_kum2=rout, nominal_total_kum2=tot,
        keepout_kum2=keep, reserve_kum2=src["reserve_target_kum2"],
        gap_keepout_kum2=gap, gap_reserve_kum2=tot - src["reserve_target_kum2"],
        shared_kum2=shared, per_channel_blocks_total_kum2=per_ch_total,
        per_channel_kum2=round(per_ch_total / 3, 2),
        shared_share_subtotal_pct=round(100 * shared / sub, 1),
        by_confidence_label_kum2=by_label,
        confidence_note="M=drawn/measured, E=estimate, U=unknown single estimate; "
                        "U+E share dominates -> nominal is not a layout result",
        ue_share_subtotal_pct=round(100 * (sub - by_label.get("M", 0)) / sub, 1),
        routing_overlap_scenarios={f"{p}pct_overlap": round(sub + rout * (1 - p / 100), 2)
                                   for p in (0, 50, 100)},
        adders_kum2=src["adders_kum2"],
        scenarios={k: src[k] for k in ("nominal+cpg10", "nominal+cpg15",
                                       "nominal+cpg10+pga8chop")},
        saving_stacks_kum2=src["saving_stacks_kum2"],
        stack_vs_gap={k: dict(stack=v, closes_keepout_gap=bool(v[1] >= gap),
                              closes_cpg10_gap=bool(v[1] >= src["nominal+cpg10"]["gap_keepout"]),
                              closes_reserve_gap=bool(v[1] >= tot - src["reserve_target_kum2"]))
                      for k, v in src["saving_stacks_kum2"].items()},
        top3_share_subtotal_pct=round(100 * sum(b["nominal_kum2"] for b in ranked[:3]) / sub, 1),
        strip_height_um_at_1650w={k: round(v * 1000 / 1650) for k, v in
                                  dict(nominal=tot, keepout=keep).items()},
        verdict="no fit claimed; decomposition only")

def main():
    pred, sha = freeze_predictions()
    print("predictions frozen sha256", sha, flush=True)
    for n, t in pred["tasks"].items():
        print(n, "B", t["B"]["L"], round(t["B"]["wref"], 1), "C", t["C"]["L"],
              round(t["C"]["wref"], 1), flush=True)
    tasks = {}
    for name, iref, ratio in TASKS:
        a = arm_A(name, iref, ratio)
        b = arm_BC(name, iref, ratio, "B", pred["tasks"][name]["B"])
        c = arm_BC(name, iref, ratio, "C", pred["tasks"][name]["C"])
        tasks[name] = dict(iref_uA=iref, ratio=ratio, A=a, B=b, C=c)
        print(name, "A evals", a["evals"], a["pass_"], "B", b["pass_"],
              round(b["measured"]["err_pct"], 2), round(b["measured"]["rout_gds_kohm"]),
              "C", c["pass_"], round(c["measured"]["err_pct"], 2),
              round(c["measured"]["rout_gds_kohm"]), flush=True)
    chop = run_chop()
    afe = afe_decomp()
    # accounting
    a_evals = [t["A"]["evals"] for t in tasks.values()]
    acct = dict(
        marginal_evals=dict(A_total=sum(a_evals), A_per_task=a_evals,
                            B_total=sum(t["B"]["evals"] for t in tasks.values()),
                            C_total=sum(t["C"]["evals"] for t in tasks.values())),
        first_shot_pass=dict(A=sum(t["A"]["history"][0]["pass"] for t in tasks.values()),
                             B=sum(t["B"]["pass_"] for t in tasks.values()),
                             C=sum(t["C"]["pass_"] for t in tasks.values()), n_tasks=4),
        final_pass=dict(A=sum(t["A"]["pass_"] for t in tasks.values()),
                        B=sum(t["B"]["pass_"] for t in tasks.values()),
                        C=sum(t["C"]["pass_"] for t in tasks.values())),
        characterization_charge_decks=dict(A=0, B=1, C=11),
        amortized_total_4tasks=dict(A=sum(a_evals), B=1 + 4, C=11 + 4),
        area_um2=dict(A=[t["A"]["final"]["area_um2"] for t in tasks.values()],
                      B=[t["B"]["sized"]["area_um2"] for t in tasks.values()],
                      C=[t["C"]["sized"]["area_um2"] for t in tasks.values()]),
    )
    a_mean = statistics.mean(a_evals)
    acct["breakeven_tasks_vs_A"] = dict(
        B=round(1 / (a_mean - 1), 2) if a_mean > 1 else None,
        C=round(11 / (a_mean - 1), 2) if a_mean > 1 else None,
        note="char_charge/(mean A evals per task - 1 marginal eval); "
             "only valid where B/C first-shot passes")
    acct["area_totals_um2"] = {k: round(sum(v), 1) for k, v in acct["area_um2"].items()}
    res = dict(mission="004 Phase E/F learning_smart",
               predictions_frozen_sha256=sha, cap_ngspice=CAP,
               ngspice_invocations=len(ledger), ledger=ledger,
               reserved_not_run=["POR42", "C35", "PhaseB", "screen14"],
               tasks=tasks, accounting=acct, chop=chop, afe=afe)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(json.dumps(acct, indent=1))
    print("ngspice", len(ledger), "/", CAP)

if __name__ == "__main__":
    main()
