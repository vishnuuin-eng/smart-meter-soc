#!/usr/bin/env python3
"""Audit prior campaign cross-tolerance spread from RAW waveforms
(0 ngspice). Reproduces cycle0 0.0138926 (conditioning, void) and
cycle1 0.0902649 uV (identical-transition, citable)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import read_raw, transitions, drift

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MISSION = os.path.dirname(ROOT)
PRIOR = os.path.join(MISSION, "continuous-autonomous-convergence", "decks")
DECKS = {"tol2": "cx4_stagger_tol2", "tol1": "cx4_stagger_tol1",
         "gear_tol2": "cx4_stagger_gear_tol2", "default": "cx4_stagger_default",
         "vinj0_tol2": "cx4_stagger_vinj0", "vinjp05_tol2": "cx4_stagger_vinjp05"}

rows = {}
for tag, name in DECKS.items():
    names, arr = read_raw(os.path.join(PRIOR, name + ".raw"))
    rows[tag] = transitions(names, arr, range(4))
    print(tag, [(r["cycle"], round(r["e_long_uv"], 6)) for r in rows[tag]])

per_cycle = {}
for c in range(4):
    e = {k: rows[k][c]["e_long_uv"] for k in ("tol2", "tol1", "gear_tol2", "default")}
    spread = max(e[k] for k in ("tol2", "tol1", "gear_tol2")) - \
        min(e[k] for k in ("tol2", "tol1", "gear_tol2"))
    per_cycle[c] = {"cycle": c, "parity": rows["tol2"][c]["parity"],
                    "direction": rows["tol2"][c]["direction"],
                    "conditioning": c == 0, "e_long_uv": e,
                    "spread_tol1_tol2_gear_uv": spread,
                    "default_minus_tol2_uv": e["default"] - e["tol2"],
                    "tol1_minus_tol2_uv": e["tol1"] - e["tol2"],
                    "gear_minus_tol2_uv": e["gear_tol2"] - e["tol2"]}
    print(per_cycle[c])

audit = {
    "source": "prior raws re-parsed, 0 ngspice invocations",
    "decks": DECKS,
    "per_cycle": [per_cycle[c] for c in range(4)],
    "cycle0_spread_uv": per_cycle[0]["spread_tol1_tol2_gear_uv"],
    "cycle0_verdict": "VOID as evidence: conditioning cycle, IC-contaminated "
                      "(prior report: do not extract cycle 0)",
    "cycle1_spread_uv": per_cycle[1]["spread_tol1_tol2_gear_uv"],
    "cycle1_verdict": "citable identical-transition cross-tolerance spread",
    "task_stated": {"cycle0": 0.0138926, "cycle1": 0.0902649},
    "reproduced": bool(abs(per_cycle[0]["spread_tol1_tol2_gear_uv"] - 0.0138926) < 5e-7
                       and abs(per_cycle[1]["spread_tol1_tol2_gear_uv"] - 0.0902649) < 5e-7),
    "default_shift_parity": {
        "even_rising_cycles02_uv": [per_cycle[c]["default_minus_tol2_uv"] for c in (0, 2)],
        "odd_falling_cycles13_uv": [per_cycle[c]["default_minus_tol2_uv"] for c in (1, 3)]},
    "drift_tol2": drift(rows["tol2"]),
    "transitions": rows,
}
json.dump(audit, open(os.path.join(ROOT, "audit.json"), "w"), indent=1)
print("REPRODUCED" if audit["reproduced"] else "MISMATCH",
      audit["cycle0_spread_uv"], audit["cycle1_spread_uv"])
sys.exit(0 if audit["reproduced"] else 1)
