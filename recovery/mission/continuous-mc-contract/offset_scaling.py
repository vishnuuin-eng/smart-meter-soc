#!/usr/bin/env python3
"""Offline arithmetic for LAYOUT_IP_NEXT.md. No simulation, no fit claim.

Inputs are file-verified mission numbers (see LAYOUT_IP_NEXT.md sources):
R0 nominal 396.89 k um2 vs keepout 330 / usable 297; C05 gate 5337 um2
(OTA+bias, bias shared x1); OTA offset sigma tt 0.720 mV, cold ~0.95 mV;
cold deterministic SC error 432.5 uV; dx ~666 uV per mV |offset|.
"""
from __future__ import annotations
import json, math
from statistics import NormalDist

N = NormalDist()
R0_NOMINAL, KEEPOUT, USABLE = 396.89, 330.0, 297.0
SIG_TT, SIG_COLD, K_UV_PER_MV, MU_COLD_UV = 0.720195, 0.95, 666.0, 432.5
PAIR_GATE_UM2 = 2 * 130 * 1.8          # mp1/mp2 130/1.8 each [M decks]
C05_GATE, F5_GATE = 5337.0, 4474.0     # OTA+bias complete; bias shared x1

def area_factor(sig_now: float, sig_target: float) -> float:
    """Pelgrom sigma ~ 1/sqrt(WL): WL multiplier to reach target."""
    return (sig_now / sig_target) ** 2

def input_only_factor(sig_now, sig_target, var_fraction_in):
    """WL multiplier if only the input pair (variance fraction f) scales.
    None = floor from other contributors makes target unreachable."""
    den = (sig_target / sig_now) ** 2 - (1.0 - var_fraction_in)
    return None if den <= 0 else var_fraction_in / den

def folded_abs(mu: float, s: float):
    """Mean/sd of |X|, X~N(mu,s) -- model for absmax SC error [P]."""
    a = mu / s
    mean = s * math.sqrt(2 / math.pi) * math.exp(-a * a / 2) + mu * (2 * N.cdf(a) - 1)
    return mean, math.sqrt(max(mu * mu + s * s - mean * mean, 0.0))

def solve_sigma_dx(mu: float, limit: float = 500.0) -> float:
    lo, hi = 1e-6, 5000.0
    for _ in range(80):
        mid = (lo + hi) / 2
        m, sd = folded_abs(mu, mid)
        lo, hi = (mid, hi) if m + 3 * sd <= limit else (lo, mid)
    return lo

def pair_layout_delta_k(a: float, mult=(2.5, 4.0)):
    """Delta gate for 6 OTA input pairs at WL factor a, and layout
    sensitivity applying the 2.5-4x multiplier to the delta only [P]."""
    dgate_k = 6 * PAIR_GATE_UM2 * (a - 1) / 1000.0
    return dgate_k, dgate_k * mult[0], dgate_k * mult[1]

def main() -> dict:
    out = {
        "gap_keepout_k": R0_NOMINAL - KEEPOUT,
        "gap_usable_k": R0_NOMINAL - USABLE,
        "c05_delta_gate_once_um2": C05_GATE - F5_GATE,
        "c05_delta_layout_once_k": [(C05_GATE - F5_GATE) * m / 1000 for m in (2.5, 4.0)],
        "area_factors_tt": {str(t): area_factor(SIG_TT, t)
                            for t in (0.70, 0.61, 0.565, 0.50, 0.40, 0.288)},
        "input_only": {str(f): {str(t): input_only_factor(SIG_TT, t, f)
                                for t in (0.70, 0.61, 0.50, 0.40)}
                       for f in (1.0, 0.8, 0.6, 0.5)},
        "cold_sigma_dx_needed_uv": solve_sigma_dx(MU_COLD_UV),
        "cold_vos_needed_mv": solve_sigma_dx(MU_COLD_UV) / K_UV_PER_MV,
        "mu0_sigma_dx_needed_uv": solve_sigma_dx(0.0),
        "mu0_vos_needed_mv": solve_sigma_dx(0.0) / K_UV_PER_MV,
        "pair_delta_k": {str(t): pair_layout_delta_k(area_factor(SIG_TT, t))
                         for t in (0.70, 0.61, 0.50, 0.40, 0.288)},
        "stack_residual_vs_keepout_k": {
            "conservative_22_31": [R0_NOMINAL - 31 - KEEPOUT, R0_NOMINAL - 22 - KEEPOUT],
            "moderate_35_48": [R0_NOMINAL - 48 - KEEPOUT, R0_NOMINAL - 35 - KEEPOUT],
            "aggressive_60_95": [R0_NOMINAL - 95 - KEEPOUT, R0_NOMINAL - 60 - KEEPOUT],
        },
    }
    return out

if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
