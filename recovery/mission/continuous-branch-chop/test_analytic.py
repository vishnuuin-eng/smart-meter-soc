#!/usr/bin/env python3
"""Plain-python tests: python3 test_analytic.py"""
import math, analytic as A

def close(a, b, tol): assert abs(a-b) <= tol, (a, b)

# acceptance arithmetic
close(A.nd_budget_uv(201), 7.99, 0.02)
close(A.nd_budget_uv(20), 0.80, 0.01)
assert A.ND_NONFLICKER > A.nd_budget_uv(20)          # 20mV unclosable
close(A.sndr_db(201, A.nd_budget_uv(201)), 85.0, 1e-6)

# flicker reconciliation: W-only vs constant-W/L
obs = A.build()["flicker_reconciliation"]["psd_ratio_vs_C05_D"]
close(obs["inputx2_Wonly"], 0.478, 0.002)
close(obs["foldx2_Wonly"], 0.919, 0.002)
close(obs["mirrorx4_Wonly"], 0.946, 0.002)
# fold-dominant share (CP006 7.3% PSD) implies gm ratio ~sqrt2, as square law predicts
close(A.implied_gm_ratio(obs["inputx2_Wonly"], 0.073), math.sqrt(2), 0.04)
# input-dominant share would need implausible gm ratio / impossible
assert A.implied_gm_ratio(obs["inputx2_Wonly"], 0.9) is None or \
       A.implied_gm_ratio(obs["inputx2_Wonly"], 0.9) > 1.8
close(A.build()["flicker_reconciliation"]["cp006_input_psd_share_D"], 0.073, 0.002)

# CIC sinc3 OSR128: nulls at fs/2,fs/4,fs/8; band-edge rejection still large
for d in (2, 4, 8):
    assert A.cic_db(A.FS/d + 1.0) < -60
    assert A.cic_min_rejection_db(A.FS/d) > 55
assert A.cic_db(500.0) > -1.0                        # in-band ~flat

# residual flicker folding falls with fchop, well under target
vals = [A.residual_flicker_nd_uv(A.FS/d) for d in (8, 4, 2)]
assert vals[0] > vals[1] > vals[2] and vals[0] < 3.5

# ripple / duty / injection / feedthrough / ron / zin / ktc
close(A.ripple_leakage_uv(1.0, 60), 1.0, 1e-9)
close(A.duty_residual_uv(0.565, 0.01), 11.3, 1e-9)
close(A.charge_inj_uv(5), 1250.0, 1e-9)
close(A.feedthrough_mv(5), 16.5, 1e-9)
close(A.ron_tau_ns(300), 0.3, 1e-9)
close(A.zin_mohm(204.8e3), 1.22, 0.01)
close(A.ktc_nd_uv(2.0), 1.59, 0.02)
assert A.ktc_nd_uv(0.25) > 4.0                       # Int2 caps too small

# budget sums exactly
b = A.build()["budget_exact"]
assert b["ngspice_cap_total"] == 170, b
assert b["behavioural_cap_total"] == 32, b
assert b["p1a_chop_det_ng"] == 30 and b["p2_mc_ng"] == 80 and b["p3_qual_ng"] == 33

print("ALL_PASS")
