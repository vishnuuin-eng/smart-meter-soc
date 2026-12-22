#!/usr/bin/env python3
"""Tests for fence_analysis. Pure stdlib; synthetic + existing-evidence checks."""
import math, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fence_analysis import (midpoint_q_error_uv, midpoint_allowable_uv,
    parity_contrib_uv, vos_gate_fol, p_sample_sigma_pass, main, rng_pct)

PASS = FAIL = 0
def check(name, cond):
    global PASS, FAIL
    PASS, FAIL = PASS + bool(cond), FAIL + (not cond)
    print(("PASS " if cond else "FAIL ") + name)

# 1. Quadratic model identity: q_est error = -m*(Vos/d)^2 exactly [S]
for (q, K, b, vos, d, s) in [(30, 1000, 62.6, 0.002, 1.0, 1),
                             (-676, 956, 62.6, 1.49, 1.0, -1),
                             (100, 998, -4.4, -2.26, 0.5, 1)]:
    e = lambda v: q + s*K*(vos+v) + b*(vos+v)**2
    m = (e(d)+e(-d))/2 - e(0)
    k_meas = s*(e(d)-e(-d))/(2*d)
    q_est = e(0) - s*k_meas*vos
    check(f"quad identity vos={vos} d={d}",
          abs(m - b*d*d) < 1e-9 and abs((q_est-q) + m*(vos/d)**2) < 1e-6)

# 2. Midpoint error scales as d^2 at fixed b; scaled fence keeps stringency
check("midpoint d^2 scaling", abs(midpoint_q_error_uv(62.6/4, 1.49, 0.5)
                                  - midpoint_q_error_uv(62.6, 1.49, 1.0)) < 1e-9)
check("allowable cold stricter than 50", midpoint_allowable_uv(2.256) < 10)
check("allowable inverts error", abs(midpoint_q_error_uv(
      midpoint_allowable_uv(2.256), 2.256) - 50) < 1e-9)

# 3. Vos gate from observed MC stats (legacy -> follower)
check("vos_gate tt ~1.49", abs(vos_gate_fol(0.080, 0.720) - 1.493) < 0.01)
check("vos_gate cold ~2.26", abs(vos_gate_fol(-0.522, 0.954) - 2.256) < 0.01)

# 4. Parity contribution: candB_tt at tt gate inside 50, relaxed 7.5% bound outside cold
check("candB_tt parity contrib <50", parity_contrib_uv(1016.9, 970.1, 1.493) < 50)
check("relaxed parity bound cold >50", 0.075*1000.05/2*2.256 > 50)
check("relaxed midpoint65 cold err >300", midpoint_q_error_uv(65, 2.256) > 300)

# 5. Sigma pass odds sane: true==limit -> ~0.5; true above limit -> <0.5
check("p pass true=limit ~0.5", abs(p_sample_sigma_pass(0.70, 0.70) - 0.5) < 0.03)
check("p tt pass true0.72 in 0.3-0.45", 0.3 < p_sample_sigma_pass(0.70, 0.72) < 0.45)

# 6. Existing-evidence integration
r = main()
rows = r["rows"]
check("PhaseA FAIL retained x3", len(r["phaseA_fail_retained"]) == 3)
check("within-parity range all rows <=5%",
      all(max(o["within_even_range_pct"], o["within_odd_range_pct"]) <= 5
          for o in rows.values()))
check("gated C05 tt/cold worst err@VosGate <50uV",
      rows["C05_tt"]["worst_sum_err_at_gate_uv"] < 50
      and rows["C05_cold"]["worst_sum_err_at_gate_uv"] < 50)
check("F5_hot err@det Vos negligible, @assumed gate >176 margin",
      rows["F5_hot"]["midpoint_err_at_det_vos_uv"] < 0.01
      and rows["F5_hot"]["worst_sum_err_at_gate_uv"] > 676.0 - 500)
check("cold controls Q<=500, hot controls Q>500",
      all(rows[n]["Q_uv"] <= 500 for n in ("F5_cold", "candB_cold", "C05_cold"))
      and all(rows[n]["Q_uv"] > 500 for n in ("F5_hot", "candB_hot")))
check("caps arithmetic 12+147=159, null-primary 279",
      r["caps"]["redesign_total_Aprime_plus_B"] == 159
      and r["caps"]["null_primary_total"] == 279)
check("rng_pct basic", abs(rng_pct([95, 105]) - 10) < 1e-9)

print(f"\n{PASS}/{PASS+FAIL} PASS")
sys.exit(1 if FAIL else 0)
