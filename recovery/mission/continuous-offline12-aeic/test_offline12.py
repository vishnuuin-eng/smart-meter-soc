#!/usr/bin/env python3
"""Offline12-AEIC: independent cap8 verification + tolerance-fence fixtures.

Offline only: 0 ngspice/live/push. Re-parses cap8 raws with fresh stdlib
code (no numpy, no harness import), recomputes sample/mid/long e, D, tail,
gates G0-G3, G3 level deviation, node H2/H4, ledger, manifest, deck text.
Then synthetic [S] failing-first tolerance-fence regression fixtures:
a naive fence (default-tolerance only) is shown ACCEPTING bad cases first,
the guarded tolerance fence must abstain/fail them. Writes results.json.
Run: python3 test_offline12.py   (exit 0 iff all checks pass)
"""
import bisect, hashlib, json, math, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
MISSION = HERE.parent
CAP8 = MISSION / "continuous-r-diagnostic-cap8-exec"
OFF11 = MISSION / "continuous-offline11-r-disposition"
CHECKS = []

def chk(name, cond, detail=""):
    CHECKS.append({"check": name, "pass": bool(cond), "detail": str(detail)})
    print(("PASS " if cond else "FAIL ") + name + (f"  {detail}" if detail else ""))
    return bool(cond)

# ---------- fresh raw parser (stdlib only, single pass, needed columns) ----
def read_raw_cols(path, wanted):
    txt = path.read_text()
    head, vals = txt.split("Values:", 1)
    nv = int(re.search(r"No\. Variables:\s*(\d+)", head).group(1))
    npts = int(re.search(r"No\. Points:\s*(\d+)", head).group(1))
    names, inv = [], False
    for line in head.splitlines():
        if line.startswith("Variables:"):
            inv = True; continue
        if inv:
            q = line.split()
            if len(q) >= 2 and q[0].isdigit():
                names.append(q[1])
    assert len(names) == nv, (path, names, nv)
    cols = {w: names.index(w) for w in wanted}  # arr col == names index
    stride = nv + 1
    toks = vals.split()
    assert len(toks) == npts * stride, (path, len(toks), npts, stride)
    out = {w: [] for w in wanted}
    idx_ok = True
    for i in range(npts):
        base = i * stride
        if float(toks[base]) != i:
            idx_ok = False
        for w, c in cols.items():
            out[w].append(float(toks[base + 1 + c]))
    return names, npts, idx_ok, out

def interp(xs, ys, x):
    i = bisect.bisect_left(xs, x)
    if i == 0: return ys[0]
    if i >= len(xs): return ys[-1]
    x0, x1, y0, y1 = xs[i-1], xs[i], ys[i-1], ys[i]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)

T = 3286e-9
def levels(cols, node="v(out)", dt_ns=2500):
    return [interp(cols["time"], cols[node], n * T + (610 + dt_ns) * 1e-9)
            for n in range(12)]

def e_steps(v):  # amp=1: e_j = (|step| - 0.2 V) in uV, j from H index 3
    return [(abs(v[i+1] - v[i]) - 0.2) * 1e6 for i in range(3, 11)]

def maxdiff(a, b): return max(abs(x - y) for x, y in zip(a, b))

# ---------- 1. cap8 evidence, independently recomputed --------------------
R = json.loads((CAP8 / "results.json").read_text())
LED = json.loads((CAP8 / "ledger.json").read_text())
VER = json.loads((CAP8 / "verification.json").read_text())
OFF = json.loads((OFF11 / "results.json").read_text())

# manifest: every listed file hashes, nothing unlisted except manifest itself
listed, bad = {}, []
for line in (CAP8 / "MANIFEST.sha256").read_text().splitlines():
    h, p = line.split(None, 1)
    listed[p.strip().lstrip("./")] = h
for p, h in listed.items():
    f = CAP8 / p
    if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != h:
        bad.append(p)
allf = {str(p.relative_to(CAP8)) for p in CAP8.rglob("*") if p.is_file()}
chk("manifest 27 files hash-match, only MANIFEST unlisted",
    not bad and allf - set(listed) == {"MANIFEST.sha256"},
    f"n={len(listed)} bad={bad} unlisted={sorted(allf-set(listed))}")

# provenance hashes + predictions identical to offline11 (pre-registered)
prov = {}
for key, path in [("offline11_report_sha256", OFF11 / "REPORT.md"),
                  ("offline11_results_sha256", OFF11 / "results.json"),
                  ("run_aprime_sha256", MISSION / "continuous-r-phase-a-prime-exec/scripts/run_aprime.py"),
                  ("harness2_sha256", MISSION / "day2-shared-bias/scripts/harness2.py")]:
    prov[key] = R["phase0"]["hashes"][key] == hashlib.sha256(path.read_bytes()).hexdigest()
chk("phase0 provenance hashes match files on disk", all(prov.values()), prov)
chk("predictions == offline11 diagnostic_predictions (pre-registered)",
    R["phase0"]["predictions"] == OFF["diagnostic_predictions_f5_hot"])

# ledger vs decks/logs on disk
names_led = [e["name"] for e in LED["entries"]]
chk("ledger 7/8, contingency 0, entries sequential rc=0",
    LED["caps"] == {"total": 8, "contingency": 0} and LED["counts"]["total"] == 7
    and [e["n"] for e in LED["entries"]] == list(range(1, 8))
    and all(e["rc"] == 0 and e["status"] == "done" for e in LED["entries"]))
chk("ledger names == results decks == spice/raw/log files; deck8 absent everywhere",
    names_led == list(R["decks"].keys())
    and all((CAP8 / "decks" / f"{n}.spice").exists()
            and (CAP8 / "decks" / f"{n}.raw").exists()
            and (CAP8 / "logs" / f"{n}.log").exists() for n in names_led)
    and not list(CAP8.rglob("*diag_C05_tt_i0*"))
    and R["gate"]["expired_unspent"] == 1 and R["gate"]["spent"] == 7)

# deck text: only tight deck carries tolerance options / 0.1n maxstep;
# Vinj per deck matches plan; all other decks identical modulo title/Vinj/write
plan = {p[0]: p for p in R["phase0"]["plan"]}
deck_ok, vinj_ok = True, True
for n in names_led:
    s = (CAP8 / "decks" / f"{n}.spice").read_text()
    tight = n.endswith("_tight")
    deck_ok &= (".options reltol=1e-5 abstol=1e-12 vntol=1e-7" in s) == tight
    deck_ok &= (".tran 0.5n 3.9432e-05 0 0.1n uic" in s) == tight
    deck_ok &= (".tran 0.5n 3.9432e-05 0 0.5n uic" in s) == (not tight)
    m = re.search(r"^Vinj inp_ota vcm (\S+)$", s, re.M)
    vinj_ok &= m is not None and abs(float(m.group(1)) - plan[n][3] * 1e-3) < 1e-12
chk("deck text: tight options+maxstep only on deck7, default tran elsewhere", deck_ok)
chk("deck text: Vinj matches plan for all 7 decks", vinj_ok)
chk("phase0 selfcheck unexpected diffs empty for all 8 planned decks",
    len(R["phase0"]["selfcheck"]) == 8
    and all(c["unexpected"] == [] for c in R["phase0"]["selfcheck"]))

# raws: recompute everything stored (sample/mid/long, D, tail, nodes)
recomp, node_cols = {}, None
for n, d in R["decks"].items():
    wanted = ["time", "v(out)"] + (["v(xota.na)", "v(xota.nd1)", "v(xota.nd2)",
             "v(xota.nb)", "v(xota.no)", "v(xota.nt)", "v(n1)", "v(nb_cascn)"]
             if n.endswith("_nodes") else [])
    names, npts, idx_ok, cols = read_raw_cols(CAP8 / "decks" / f"{n}.raw", wanted)
    if n.endswith("_nodes"):
        node_cols = cols
    mono = all(cols["time"][i] < cols["time"][i+1] for i in range(npts - 1))
    errs, es = {}, {}
    for tag, dt in (("sample", 530), ("mid", 1500), ("long", 2500)):
        v = levels(cols, dt_ns=dt); es[tag] = e_steps(v)
        errs[f"out_{tag}"] = maxdiff(v, d[f"out_{tag}_v"])
        errs[f"e_{tag}"] = maxdiff(es[tag], d[f"e_{tag}_uv"])
    D = max(abs(a - b) for a, b in zip(es["sample"], es["long"]))
    tail = [a - b for a, b in zip(es["long"], es["mid"])]
    recomp[n] = {"points": npts, "vars": names, "e_long_uv": es["long"],
                 "D_uv": D, "tail_absmax_uv": max(abs(x) for x in tail)}
    chk(f"{n}: raw idx/monotonic, out+e sample/mid/long exact, D/tail recomputed",
        idx_ok and mono and max(errs.values()) == 0.0
        and D == d["D_uv"] and tail == d["tail_uv"]
        and D <= 500 and max(abs(x) for x in tail) <= 50,
        f"pts={npts} D={D:.3f} tail={max(abs(x) for x in tail):.3f} maxerr={max(errs.values())}")

# gates recomputed from recomputed e + offline11 predictions/rows (not stored verdicts)
pred = OFF["diagnostic_predictions_f5_hot"]
f5e = OFF["rows"]["F5_hot"]["e_uv_by_vinj_mv"]
e = {n: recomp[n]["e_long_uv"] for n in recomp}
g0d1 = max(abs(e["diag_F5_hot_i0"][j] - f5e["0.0"][j]) for j in range(8))
g0d6 = max(abs(e["diag_F5_hot_im05_nodes"][j] - f5e["-0.5"][j]) for j in range(8))
chk("G0 deck1 PASS recomputed (<=5 uV)", g0d1 <= 5, f"absmax={g0d1:.4f} uV")
chk("G0 deck6 PASS recomputed (<=1 uV); G0 overall INCOMPLETE (deck8 not run)",
    g0d6 <= 1 and R["gate"]["G0"].startswith("INCOMPLETE"), f"absmax={g0d6:.4f} uV")
g1 = {}
for n, v in (("diag_F5_hot_im01", "-0.1"), ("diag_F5_hot_im025", "-0.25")):
    g1[n] = [(e[n][j] - pred[v][j]["unshifted_uv"],
              pred[v][j]["shifted_even_uv"] - e[n][j]) for j in (0, 2, 4, 6)]
g1d4 = max(abs(e["diag_F5_hot_ip01"][j] - pred["0.1"][j]["unshifted_uv"]) for j in range(8))
chk("G1 PASS recomputed: -0.1/-0.25 even on unshifted, >=50 below shifted; +0.1 on line",
    all(abs(a) <= 10 and b >= 50 for rows in g1.values() for a, b in rows) and g1d4 <= 10,
    f"dev_range=[{min(a for r in g1.values() for a,_ in r):.3f},"
    f"{max(a for r in g1.values() for a,_ in r):.3f}] deck4_absmax={g1d4:.3f} uV")
shift04 = [e["diag_F5_hot_im04"][j] - pred["-0.4"][j]["unshifted_uv"] for j in range(8)]
chk("G2 PASS recomputed: shift_0<=25 and shift_6>=50",
    shift04[0] <= 25 and shift04[6] >= 50,
    f"shift={[round(x,2) for x in shift04]}")
line_m05 = R["phase0"]["line_minus05_uv"]
shift_tight = [e["diag_F5_hot_im05_tight"][j] - line_m05[j] for j in range(8)]
even_tight = [shift_tight[j] for j in (0, 2, 4, 6)]
shift_nodes = [e["diag_F5_hot_im05_nodes"][j] - line_m05[j] for j in range(8)]
chk("G3 FAIL recomputed: tight even shift <50, ~124 uV from 124.6 (stopping gate)",
    max(even_tight) < 50 and all(abs(x - 124.6) > 10 for x in even_tight)
    and R["gates"]["G3"]["verdict"] == "FAIL" and R["gate"]["verdict"] == "FAIL",
    f"tight_even={[round(x,3) for x in even_tight]} default_even="
    f"{[round(shift_nodes[j],3) for j in (0,2,4,6)]}")
# G3 level deviation from archived raws (base triple + A' plus deck)
_, _, _, cbase = read_raw_cols(MISSION / "continuous-b-triple-exec/decks/p1_sc_F5_hot_a10.raw",
                               ["time", "v(out)"])
_, _, _, cplus = read_raw_cols(MISSION / "continuous-r-phase-a-prime-exec/decks/ap_inj_F5_hot_ip05.raw",
                               ["time", "v(out)"])
_, _, _, ctight = read_raw_cols(CAP8 / "decks/diag_F5_hot_im05_tight.raw", ["time", "v(out)"])
lv = lambda c: levels(c)
dev = [(lv(ctight)[k] - (2 * lv(cbase)[k] - lv(cplus)[k])) * 1e6 for k in range(12)]
chk("G3 level_dev recomputed exact; onset H0 (dev>=50 at k=0), ~249-258 uV all k",
    maxdiff(dev, R["gates"]["G3"]["level_dev_uv"]) == 0.0
    and R["gates"]["G3"]["onset_H_index"] == 0 and min(dev) > 249,
    f"range=[{min(dev):.1f},{max(dev):.1f}] uV")
# node H2/H4 from deck6 raw
node_delta = {}
for node in ("v(xota.na)", "v(xota.nd1)", "v(xota.nd2)", "v(xota.nb)",
             "v(xota.no)", "v(xota.nt)", "v(n1)", "v(nb_cascn)"):
    v = levels(node_cols, node=node)
    stored = R["gates"]["G0_deck6"]["nodes_H2_H4"][node]
    assert v[2] == stored["H2_long_v"] and v[4] == stored["H4_long_v"], node
    node_delta[node] = (v[4] - v[2]) * 1e6
chk("deck6 node H2/H4 long values exact; only nd2 moves >1 uV (-11.4), rest <=0.33",
    abs(node_delta["v(xota.nd2)"] + 11.381) < 0.01
    and all(abs(x) <= 0.33 for k, x in node_delta.items() if k != "v(xota.nd2)"),
    {k: round(x, 3) for k, x in node_delta.items()})
# extraction defect: original values are v(n1)-column steps, corrected exact (above)
corr = R["decks"]["diag_F5_hot_i0"]["extraction_correction"]
chk("extraction defect disclosed: original e ~-199.8 mV (v(n1) column), 0 extra ngspice",
    corr["extra_ngspice"] == 0 and corr["corrected_from_existing_raw"]
    and all(-200000 < x < -199000 for x in corr["original_e_long_uv"])
    and len(R["extraction_defects"]) == 1)
chk("stored verification.json 23/23 ALL_PASS (but see REPORT: it trusts stored "
    "gate verdicts/D/tail; this script recomputes them)",
    VER["n_pass"] == 23 and VER["n"] == 23 and VER["verdict"] == "ALL_PASS")
chk("retained state unchanged in results: F6 FAIL, Phase B147 HOLD, limits 500/500/50",
    "F6 FAIL retained" in R["gate"]["retained"]
    and "Phase B147 HOLD" in R["gate"]["retained"]
    and "500/500/50" in R["gate"]["retained"])

# ---------- 2. AEIC lesson: tolerance fence, synthetic failing-first ------
# Lesson [D from cap8]: an extraction quantity is a function of solver
# tolerance/maxstep, not only of the circuit. Every same-tolerance fence
# passed (reproduction 0.000 uV, D/tail, threshold pattern); only the paired
# tightened-tolerance deck exposed the 124.6 uV shift as measurement-chain
# sensitivity. Tolerance settings are therefore part of measurement-chain
# identity (like units): missing/mismatched metadata => abstain, and no
# shift/midpoint fence is qualified without a paired-tolerance invariance
# fixture. Fixtures below are synthetic [S]; thresholds 10/50 uV reuse the
# pre-registered G1/G3 bands, they are NOT new specs [P owner to freeze].
DEF = {"reltol": None, "abstol": None, "vntol": None, "maxstep_ns": 0.5,
       "declared": "ngspice-default"}          # default = undeclared values
TIGHT = {"reltol": 1e-5, "abstol": 1e-12, "vntol": 1e-7, "maxstep_ns": 0.1,
         "declared": "explicit"}

def naive_fence(rec):
    """Pre-cap8 style: default-tolerance shift + D/tail only. No pairing."""
    if max(abs(x - 124.6) for x in rec["even_shift_default"]) <= 10 \
            and rec["D_uv"] <= 500 and rec["tail_uv"] <= 50:
        return "ACCEPT_PHYSICAL_SHIFT"
    if max(abs(x) for x in rec["even_shift_default"]) <= 10:
        return "ACCEPT_NO_SHIFT"
    return "REJECT"

def _finite_list(xs):
    return isinstance(xs, list) and len(xs) == 4 and all(
        isinstance(x, (int, float)) and not isinstance(x, bool)
        and math.isfinite(x) for x in xs)

def tolerance_fence(rec):
    """Guarded: abstain unless paired, metadata-complete, strictly tighter."""
    for k in ("even_shift_default", "odd_shift_default"):
        if not _finite_list(rec.get(k)):
            return "ABSTAIN_NONFINITE_OR_SHAPE"
    if max(abs(x) for x in rec["even_shift_default"]) > 5000:
        return "ABSTAIN_IMPLAUSIBLE_MAGNITUDE"  # e.g. column-swap e~-199837 uV
    if rec.get("even_shift_tight") is None:
        return "ABSTAIN_NO_PAIRED_TIGHT_DECK"
    if not _finite_list(rec["even_shift_tight"]) or not _finite_list(rec.get("odd_shift_tight")):
        return "ABSTAIN_NONFINITE_OR_SHAPE"
    td, tt = rec.get("tol_default"), rec.get("tol_tight")
    if not td or not tt or tt.get("declared") != "explicit" \
            or any(tt.get(k) is None for k in ("reltol", "abstol", "vntol", "maxstep_ns")):
        return "ABSTAIN_TOLERANCE_METADATA_INCOMPLETE"
    if td.get("declared") == "explicit" and not (
            tt["reltol"] < td["reltol"] and tt["abstol"] < td["abstol"]
            and tt["vntol"] < td["vntol"] and tt["maxstep_ns"] < td["maxstep_ns"]):
        return "ABSTAIN_TIGHT_NOT_STRICTLY_TIGHTER"
    if rec.get("vinj_default_mv") != rec.get("vinj_tight_mv") \
            or rec.get("subject") != rec.get("subject_tight", rec.get("subject")):
        return "ABSTAIN_PAIR_MISMATCH"
    if rec["D_uv"] > 500 or rec["tail_uv"] > 50:
        return "FAIL_D_TAIL"
    if max(abs(x) for x in rec["odd_shift_default"] + rec["odd_shift_tight"]) > 10:
        return "FAIL_ODD_PARITY_SHIFT"
    agree = max(abs(a - b) for a, b in
                zip(rec["even_shift_default"], rec["even_shift_tight"]))
    if agree > 10:
        return "FAIL_TOLERANCE_SENSITIVE"
    if max(abs(x) for x in rec["even_shift_default"]) <= 10:
        return "PASS_NO_SHIFT_TOLERANCE_INVARIANT"
    return "PASS_PHYSICAL_SHIFT_TOLERANCE_INVARIANT"

def S(even_d, even_t, odd_d=(0.5, -0.3, 0.8, 1.2), odd_t=(0.4, -0.2, 0.6, 1.0),
      tol_d=DEF, tol_t=TIGHT, vinj=-0.5, vinj_t=None, D=19.0, tail=4.9, **kw):
    r = {"even_shift_default": list(even_d),
         "even_shift_tight": None if even_t is None else list(even_t),
         "odd_shift_default": list(odd_d), "odd_shift_tight": list(odd_t),
         "tol_default": tol_d, "tol_tight": tol_t,
         "vinj_default_mv": vinj, "vinj_tight_mv": vinj if vinj_t is None else vinj_t,
         "subject": "SYNTH", "D_uv": D, "tail_uv": tail}
    r.update(kw); return r

FIXTURES = [
    # name, record, expected guarded, naive-is-a-leak?
    ("S1 vanishing shift (cap8-like)", S([124.6,125.0,125.4,125.8],[0.6,0.5,0.3,0.1]),
     "FAIL_TOLERANCE_SENSITIVE", True),
    ("S2 persistent shift both tolerances", S([124.6,125.0,125.4,125.8],[124.1,124.8,125.0,125.5]),
     "PASS_PHYSICAL_SHIFT_TOLERANCE_INVARIANT", False),
    ("S3 no shift both tolerances", S([0.2,-0.1,0.3,0.1],[0.1,0.0,0.2,0.2]),
     "PASS_NO_SHIFT_TOLERANCE_INVARIANT", False),
    ("S4 missing paired tight deck", S([0.2,-0.1,0.3,0.1], None),
     "ABSTAIN_NO_PAIRED_TIGHT_DECK", True),
    ("S5 tight metadata incomplete", S([124.6]*4,[124.4]*4,
        tol_t={"reltol":1e-5,"abstol":None,"vntol":1e-7,"maxstep_ns":0.1,"declared":"explicit"}),
     "ABSTAIN_TOLERANCE_METADATA_INCOMPLETE", False),
    ("S6 tight not strictly tighter", S([124.6]*4,[124.4]*4,
        tol_d=TIGHT, tol_t=dict(TIGHT)), "ABSTAIN_TIGHT_NOT_STRICTLY_TIGHTER", False),
    ("S7 partial agreement (60 uV move)", S([124.6]*4,[64.6]*4),
     "FAIL_TOLERANCE_SENSITIVE", True),
    ("S8 odd-parity shift", S([124.6]*4,[124.4]*4,odd_t=(40.0,0,0,0)),
     "FAIL_ODD_PARITY_SHIFT", False),
    ("S9 NaN tight shift", S([124.6]*4,[float("nan")]*4),
     "ABSTAIN_NONFINITE_OR_SHAPE", False),
    ("S10 pair Vinj mismatch", S([124.6]*4,[124.4]*4,vinj_t=-1.0),
     "ABSTAIN_PAIR_MISMATCH", False),
    ("S11 column-swap magnitude", S([-199837.0]*4,[-199837.0]*4),
     "ABSTAIN_IMPLAUSIBLE_MAGNITUDE", False),
    ("S12 sign-flip under tightening", S([124.6]*4,[-124.6]*4),
     "FAIL_TOLERANCE_SENSITIVE", True),
    ("S13 bool shift value", S([True]*4,[0.0]*4),
     "ABSTAIN_NONFINITE_OR_SHAPE", False),
]
fixture_rows = []
for name, rec, want, leak in FIXTURES:
    naive, guarded = naive_fence(rec), tolerance_fence(rec)
    fixture_rows.append({"fixture": name, "naive": naive, "guarded": guarded,
                         "expected_guarded": want, "naive_leak": leak})
    chk(f"fixture {name}: guarded={want}" + (" (naive ACCEPTs = failing-first leak)" if leak else ""),
        guarded == want and (naive.startswith("ACCEPT") if leak else True),
        f"naive={naive} guarded={guarded}")
# cap8 itself through the guarded fence (measured shifts, synthetic harness)
cap8_rec = S([shift_nodes[j] for j in (0, 2, 4, 6)], even_tight,
             odd_d=[shift_nodes[j] for j in (1, 3, 5, 7)],
             odd_t=[shift_tight[j] for j in (1, 3, 5, 7)],
             D=recomp["diag_F5_hot_im05_tight"]["D_uv"],
             tail=recomp["diag_F5_hot_im05_tight"]["tail_absmax_uv"])
chk("cap8 measured record through guarded fence = FAIL_TOLERANCE_SENSITIVE "
    "(naive would ACCEPT_PHYSICAL_SHIFT)",
    tolerance_fence(cap8_rec) == "FAIL_TOLERANCE_SENSITIVE"
    and naive_fence(cap8_rec) == "ACCEPT_PHYSICAL_SHIFT",
    f"naive={naive_fence(cap8_rec)} guarded={tolerance_fence(cap8_rec)}")

out = {
    "offline_only": True, "simulator_runs": 0, "push": False,
    "cap8_dir": str(CAP8.relative_to(MISSION)),
    "verdict": "CAP8_EVIDENCE_CONFIRMED_G3_FAIL_TOLERANCE_SENSITIVITY",
    "recomputed": {n: {"points": v["points"], "vars": v["vars"],
                       "e_long_uv": v["e_long_uv"], "D_uv": v["D_uv"],
                       "tail_absmax_uv": v["tail_absmax_uv"]}
                   for n, v in recomp.items()},
    "gates_recomputed": {
        "G0_deck1_absmax_uv": g0d1, "G0_deck6_absmax_uv": g0d6,
        "G0_overall": "INCOMPLETE (deck8 diag_C05_tt_i0 not run, 1 unspent expired)",
        "G1": "PASS", "G1_deck4_absmax_uv": g1d4,
        "G2_shift_uv": shift04, "G2": "PASS",
        "G3": "FAIL (stopping)", "G3_tight_even_shift_uv": even_tight,
        "G3_default_even_shift_uv": [shift_nodes[j] for j in (0, 2, 4, 6)],
        "G3_level_dev_uv": dev, "node_H4_minus_H2_long_uv": node_delta},
    "ledger": {"spent": 7, "cap": 8, "expired_unspent": 1, "contingency": 0},
    "manifest_files": len(listed),
    "tolerance_fence_fixtures_synthetic": fixture_rows,
    "cap8_through_fence": {"naive": naive_fence(cap8_rec),
                           "guarded": tolerance_fence(cap8_rec)},
    "checks": CHECKS,
    "n_pass": sum(c["pass"] for c in CHECKS), "n": len(CHECKS),
    "retained": "F6 FAIL retained; Phase B147 HOLD; adoption/architecture/freeze "
                "HOLD; F5 preferred research, candB fallback; limits 500/500/50 "
                "unchanged; PPA unchanged (die 3.3x3.3, logic 1.037, SRAM 3.109, "
                "AFE 4.77 mW, FW 14718 B, CPA unknown)",
}
(HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n")
print(f"\n{out['n_pass']}/{out['n']} checks pass; results.json written")
sys.exit(0 if out["n_pass"] == out["n"] else 1)
