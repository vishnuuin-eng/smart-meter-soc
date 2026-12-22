#!/usr/bin/env python3
"""Independent verification (0 ngspice): ledger/cap, audit numbers,
spot re-extraction from a raw, limits, crosscheck gates."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import read_raw, transitions, LIMITS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
led = json.load(open(os.path.join(ROOT, "ledger.json")))
res = json.load(open(os.path.join(ROOT, "results.json")))["decks"]
ana = json.load(open(os.path.join(ROOT, "analysis.json")))
aud = json.load(open(os.path.join(ROOT, "audit.json")))
checks = []
def check(name, cond, detail=""):
    checks.append({"name": name, "pass": bool(cond), "detail": detail})
    print(("PASS " if cond else "FAIL ") + name + (f" {detail}" if detail else ""))

check("spent 33/36", led["counts"]["total"] == 33 and led["cap"] == 36)
check("all rc=0, no stop triggered", all(e["rc"] == 0 for e in led["entries"]))
check("ledger=results, unique", len(led["entries"]) == len(res) == 33
      and len({e["name"] for e in led["entries"]}) == 33)
check("audit reproduced", aud["reproduced"]
      and abs(aud["cycle0_spread_uv"] - 0.013892635486513427) < 1e-12
      and abs(aud["cycle1_spread_uv"] - 0.0902649404110889) < 1e-12)
# spot re-extract F5_hot im05 default cycle6 (the +125uV negative control)
names, arr = read_raw(os.path.join(ROOT, "decks/c34_F5_hot_im05_default.raw"))
rows = transitions(names, arr, range(7))
stored = res["c34_F5_hot_im05_default"]["transitions"]
check("raw re-extract matches stored",
      all(abs(a["e_long_uv"] - b["e_long_uv"]) < 1e-9 for a, b in zip(rows, stored)),
      f"cycle6 e={rows[6]['e_long_uv']:.6f}")
check("limits unchanged", LIMITS == {"Q_uv": 500.0, "D_uv": 500.0, "tail_uv": 50.0})
for label in ("C05_cold tol2-tol1", "F5_hot tol2-tol1", "F5_hot geartol2-tol1"):
    check(f"G-num {label} <=10uV", ana["crosschecks"][label]["max_abs_uv"] <= 10,
          f"max={ana['crosschecks'][label]['max_abs_uv']:.6f}uV")
for label in ("F5_hot stag100-stag200", "F5_hot stag400-stag200"):
    check(f"G-time {label} <=10uV", ana["crosschecks"][label]["max_abs_uv"] <= 10,
          f"max={ana['crosschecks'][label]['max_abs_uv']:.6f}uV")
check("default negative control fires (F5_hot im05 cycle6 >50uV)",
      ana["crosschecks"]["F5_hot im05 default-tol1"]["per_cycle_diff_uv"]["6"] > 50,
      f"shift={ana['crosschecks']['F5_hot im05 default-tol1']['per_cycle_diff_uv']['6']:.4f}uV")
check("C05 tt/cold Q6/D/tail within 500/500/50",
      all(ana["rows"][k]["within_limits"] for k in ("C05_tt", "C05_cold")))
check("hot controls Q6>500 retained",
      all(ana["rows"][k]["Q_uv"] > 500 for k in ("F5_hot", "candB_hot")))
out = {"checks": checks, "all_pass": all(c["pass"] for c in checks)}
json.dump(out, open(os.path.join(ROOT, "verification.json"), "w"), indent=1)
print("ALL_PASS" if out["all_pass"] else "SOME_FAIL")
sys.exit(0 if out["all_pass"] else 1)
