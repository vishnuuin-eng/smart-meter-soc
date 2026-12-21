#!/usr/bin/env python3
"""Plain-python3 tests (pytest not assumed). Run: python3 test_offset_scaling.py"""
import math
from offset_scaling import (area_factor, input_only_factor, folded_abs,
                            solve_sigma_dx, pair_layout_delta_k, main)

def approx(a, b, tol=1e-3): assert abs(a - b) <= tol, (a, b)

# Pelgrom factors from sigma_tt = 0.720195 mV
approx(area_factor(0.720195, 0.70), 1.059, 1e-3)
approx(area_factor(0.720195, 0.61), 1.394, 1e-3)
approx(area_factor(0.720195, 0.50), 2.075, 1e-3)
approx(area_factor(0.720195, 0.288), 6.25, 0.02)
# Input-only scaling hits a floor when other contributors dominate
assert input_only_factor(0.720195, 0.50, 0.5) is None
approx(input_only_factor(0.720195, 0.70, 0.6), 1.10, 0.01)
assert input_only_factor(0.720195, 0.61, 0.6) > area_factor(0.720195, 0.61)
# Folded-normal cold model: systematic 432.5 uV leaves almost no sigma room
s = solve_sigma_dx(432.5); approx(s, 22.5, 0.5)
m, sd = folded_abs(432.5, s); approx(m + 3 * sd, 500.0, 0.5)
# Systematic removed: sigma_dx <= ~191.8 uV  =>  Vos <= ~0.288 mV
approx(solve_sigma_dx(0.0), 191.8, 0.5)
approx(solve_sigma_dx(0.0) / 666.0, 0.288, 0.002)
# Observed cold row is in the model neighbourhood (mean 592.7, sd 407.2 [M])
m, sd = folded_abs(432.5, 666 * 0.95)
assert 580 < m < 640 and 420 < sd < 480, (m, sd)
# Pair delta: 0.50 mV target, 6 OTAs
dg, lo, hi = pair_layout_delta_k(area_factor(0.720195, 0.50))
approx(dg, 3.02, 0.02); approx(lo, 7.55, 0.05); approx(hi, 12.07, 0.05)
# Baseline arithmetic
r = main()
approx(r["gap_keepout_k"], 66.89, 0.01); approx(r["gap_usable_k"], 99.89, 0.01)
approx(r["c05_delta_gate_once_um2"], 863.0, 0.1)
assert r["stack_residual_vs_keepout_k"]["moderate_35_48"][0] > 0  # still over
assert r["stack_residual_vs_keepout_k"]["aggressive_60_95"][0] < 0
print("ALL TESTS PASS")
