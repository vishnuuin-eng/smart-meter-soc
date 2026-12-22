#!/usr/bin/env python3
"""Independent offline verification (0 ngspice): re-parse raws, per-transition
e extraction for multi-cycle decks, ledger/cap, abort-edge alignment,
cross-tolerance spread, K estimate, reference comparison."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_conv import read_raw, interp, DECKS, ROOT

led = json.load(open(os.path.join(ROOT, "ledger.json")))
res = json.load(open(os.path.join(ROOT, "results.json")))
ref = json.load(open(os.path.join(ROOT, "reference.json")))
checks = []
def check(name, cond, detail=""):
    checks.append({"name": name, "pass": bool(cond), "detail": detail})
    print(("PASS " if cond else "FAIL ") + name + (f" {detail}" if detail else ""))

check("ledger cap", led["counts"]["total"] <= 24, f"spent={led['counts']['total']}/24")
check("ledger entries = results decks",
      len(led["entries"]) == len(res["decks"]) == led["counts"]["total"])
check("no duplicate deck names",
      len({e["name"] for e in led["entries"]}) == len(led["entries"]))

# per-transition extraction from raw (all SCR decks; cycles inferred from tmax)
trans = {}
for name, d in res["decks"].items():
    raw = os.path.join(DECKS, name + ".raw")
    if not os.path.exists(raw) or "follower" in name:
        continue
    names, pts = read_raw(raw)
    assert "v(out)" in names
    tmax = pts[-1][0] * 1e9
    rows = []
    c = 0
    while 600 + c * 3286 + 610 + 2500 <= tmax + 1:
        phi1_t = 600 + c * 3286.0; phi2_t = phi1_t + 610.0
        pre = interp(pts, names, "v(out)", phi1_t - 10)
        row = {"cycle": c, "out_pre_v": pre}
        for tag, dt in (("sample", 530), ("mid", 1500), ("long", 2500)):
            v = interp(pts, names, "v(out)", phi2_t + dt)
            row[f"e_{tag}_uv"] = (abs(v - pre) - 0.2) * 1e6
        row["tail_uv"] = row["e_long_uv"] - row["e_mid_uv"]
        row["D_uv"] = abs(row["e_sample_uv"] - row["e_long_uv"])
        rows.append(row); c += 1
    trans[name] = rows
json.dump(trans, open(os.path.join(ROOT, "transitions.json"), "w"), indent=1)

# abort alignment: abort time = a phi1 edge (600 + c*3286 ns)
for name, d in res["decks"].items():
    if "abort" in d:
        t_ns = d["abort"]["time_s"] * 1e9
        c = (t_ns - 600) / 3286.0
        check(f"{name} abort at phi1 edge", abs(c - round(c)) < 1e-6,
              f"t={t_ns:.0f}ns cycle={c:.0f} node={d['abort']['node']}")

# Stage C cross-tolerance (first transition, IC-contaminated but common-mode)
e = {k: res["decks"][f"cx4_stagger_{k}"]["e_long_uv"]
     for k in ("tol2", "tol1", "gear_tol2", "default")}
spread = max(e[k] for k in ("tol2", "tol1", "gear_tol2")) - \
         min(e[k] for k in ("tol2", "tol1", "gear_tol2"))
check("cross-tol spread TOL1/TOL2/gear <=10uV", spread <= 10, f"spread={spread:.4f}uV {e}")
check("default tol shift reproduced >50uV", abs(e["default"] - e["tol2"]) > 50,
      f"shift={e['default']-e['tol2']:.2f}uV")

# conditioning: x4 exact cycle1 vs archived tight j7
c1 = trans["bx_scr_x4"][1]["e_long_uv"]
check("x4 cycle1 vs tight j7 <=10uV", abs(c1 - (-213.869)) <= 10,
      f"cycle1={c1:.3f} ref=-213.869 diff={c1+213.869:.3f}uV")
c1s = trans["cx4_stagger_tol2"][1]["e_long_uv"]
check("stagger cycle1 vs exact cycle1 <=10uV", abs(c1s - c1) <= 10,
      f"stagger={c1s:.3f} exact={c1:.3f} diff={c1s-c1:.3f}uV")
check("stagger cycle1 tail <=50uV", abs(trans["cx4_stagger_tol2"][1]["tail_uv"]) <= 50,
      f"tail={trans['cx4_stagger_tol2'][1]['tail_uv']:.3f}uV")
check("stagger cycle1 D <=500uV", trans["cx4_stagger_tol2"][1]["D_uv"] <= 500,
      f"D={trans['cx4_stagger_tol2'][1]['D_uv']:.3f}uV")

# K single-transition (cycle1, hi->lo, SGN=-1) across Vinj -0.5/0/+0.5
em = trans["cx4_stagger_tol2"][1]["e_long_uv"]
e0 = trans["cx4_stagger_vinj0"][1]["e_long_uv"]
ep = trans["cx4_stagger_vinjp05"][1]["e_long_uv"]
K = -(ep - em) / 1.0  # uV per mV, d=0.5 each side
mid = (ep + em) / 2 - e0
check("K positive ~986uV/mV archived", 900 < K < 1100, f"K={K:.2f}uV/mV")
check("midpoint resid <=10uV", abs(mid) <= 10, f"mid={mid:.3f}uV e-={em:.2f} e0={e0:.2f} e+={ep:.2f}")

# follower settling
f = res["decks"]["a1_follower_step10n"]
check("follower err_long small", abs(f["err_long_uv"]) < 5, f"err={f['err_long_uv']:.3f}uV")

out = {"checks": checks, "all_pass": all(c["pass"] for c in checks),
       "cross_tol_e_long_uv": e, "cross_tol_spread_uv": spread,
       "K_cycle1_uv_per_mv": K, "midpoint_resid_uv": mid}
json.dump(out, open(os.path.join(ROOT, "verification.json"), "w"), indent=1)
print("ALL_PASS" if out["all_pass"] else "SOME_FAIL")
sys.exit(0 if out["all_pass"] else 1)
