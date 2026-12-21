#!/usr/bin/env python3
"""Synthetic/offline tests only. No ngspice, no live data."""
import json, math, os
import analytic as A

def approx(a, b, tol): assert abs(a - b) <= tol, (a, b)

# recorded SNDR classes reproduced from recorded ND [M inputs, D arithmetic]
approx(A.sndr_db(201, A.total_nd(4.80)), 87.8, 0.15)    # f0 ~87.9 PASS class
approx(A.sndr_db(201, A.total_nd(16.21)), 78.7, 0.15)   # f1 ~78.8 FAIL class
assert A.sndr_db(201, A.total_nd(4.80)) >= 85 > A.sndr_db(201, A.total_nd(16.21))
assert A.sndr_db(20, A.total_nd(4.80)) < 85              # 20 mV FAIL retained

# chop projection: mirror residual dominates, method1 conservative
m1, harm = A.chop_residual_nd(0.1140); m2, _ = A.chop_residual_nd(0.0398)
approx(m1, 5.47, 0.02); approx(m2, 3.24, 0.02)
approx(A.sndr_db(201, A.rss(m1, harm, 3.25)), 87.0, 0.15)  # 86-87 class [E]
assert A.sndr_db(201, A.rss(m2, harm, 3.25)) > A.sndr_db(201, A.rss(m1, harm, 3.25))

# breakeven multiplier: f0 design passes iff true flicker <=1.52x f0 ND
k = A.breakeven_multiplier(); approx(k, 1.52, 0.01)
approx(A.sndr_db(201, A.total_nd(k * 4.80)), 85.0, 0.05)
approx(A.FLICKER_ND["f1"] / A.FLICKER_ND["f0"], 3.38, 0.02)

# cold failure pattern: inverse ron trend cold, direct trend tt, Cov inert
assert A.CHOP_COLD_PAIRAVG[20] > A.CHOP_COLD_PAIRAVG[100] > A.CHOP_COLD_PAIRAVG[300] > 500
assert A.CHOP_TT_PAIRAVG[20] < A.CHOP_TT_PAIRAVG[100] < A.CHOP_TT_PAIRAVG[300] <= 500
assert abs(A.COV_COLD[5] / A.COV_COLD[0] - 1) < 0.06     # Cov5 changes cold <6%
assert A.NOCHOP["cold"] <= 500 < min(A.CHOP_COLD_PAIRAVG.values())
assert A.RIPPLE_MAX_MVPK <= 5.0

# swap excursion [D-raw]: cold >> all other corners; no-chop cold zero
cold_nb = A.SWAP_EXCURSION_MV["cold"]["nb"]
assert cold_nb[1] - cold_nb[0] > 50                       # ~60 mVpp
for c in ("typical", "ss", "ff", "hot"):
    lo, hi = A.SWAP_EXCURSION_MV[c]["nb"]; assert hi - lo <= 0.5
assert A.SWAP_EXCURSION_MV["nochop_cold"]["n1"] == (0.0, 0.0)
assert A.NB_V["cold"] > A.NB_V["ss"] > A.NB_V["typical"]

# dilution + injection arithmetic [D]
approx(A.pair_avg_dilution(-4000, -440, 2), 2220, 1)     # fs/4 class 2245-2358 [M]
approx(A.injection_bound_uv(1.0), 250.0, 1e-9)

# proposal caps are exact and internally summed; nothing marked approved/run
assert sum(p["ngspice"] for p in A.PROPOSAL_C["phases"]) == A.PROPOSAL_C["caps"]["ngspice_noise_decks"] == 50
assert sum(p["behavioural"] for p in A.PROPOSAL_C["phases"]) == 8
assert sum(r[1] for r in A.CHOP_DISCRIMINATING["rows"]) == A.CHOP_DISCRIMINATING["cap_ngspice"] == 48
assert "NOT_APPROVED" in A.PROPOSAL_C["status"] and "NOT_RUN" in A.CHOP_DISCRIMINATING["status"]

# proposal.json mirrors analytic caps
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "proposal.json")
if os.path.exists(p):
    d = json.load(open(p))
    assert d["policy_c"]["caps"] == A.PROPOSAL_C["caps"]
    assert d["policy_b_chop_discriminating_contingent"]["cap_ngspice"] == 48
    assert d["live_spend_this_task"] == {"ngspice": 0, "mc": 0, "behavioural": 0}

print("ALL_PASS synthetic/offline tests")
