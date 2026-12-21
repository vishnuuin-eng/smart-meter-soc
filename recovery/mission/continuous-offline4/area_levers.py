#!/usr/bin/env python3
"""AFE area-gap lever arithmetic vs R0 (offline, NO FIT CLAIM).

Inputs transcribed from continuous-offline2-layout/REPORT.md (R0) and
continuous-next-physical/AFE_AREA_REDUCTION.md (O1-O7 stacks).
All savings [E]; this module only does bookkeeping arithmetic and
compatibility checks so a stack is never subtracted from a baseline
variant it does not belong to. Units k um^2.
"""
from __future__ import annotations

R0_NOMINAL = 396.89
R0_LOW, R0_HIGH = 313.87, 485.49
KEEPOUT = 330.0
USABLE_RESERVE = 297.0
ROUTING_LINE = 79.38
OTA_ALLOWANCE_CEILING = 50.84  # OTA non-gate allowance; overlap ceiling

# Lever pools [E] from AFE_AREA_REDUCTION.md. (low, high) saving.
LEVERS = {
    "O1_REG_vs_1k": (1.5, 6.4),
    "O1_REG_vs_350": (22.5, 48.4),
    "O2_cap_dummy_25pct": (12.7, 12.7),
    "O2_cap_dummy_40pct": (20.3, 20.3),
    "O2_cap_dummy_50pct": (25.4, 25.4),
    "O3_decap_30_50pct": (5.4, 15.0),
    "O4_multiplier_4_to_3p5": (0.0, 11.3),  # 0 if cell already lands 2.5x
    "O5_guard_routing_3pt": (8.0, 11.0),
    "O5_guard_routing_5pt": (13.0, 19.0),
    "O5_guard_routing_8pt": (21.0, 30.0),
    # O6 retires uncertainty, saves 0 by construction; O7 moves the
    # constraint, is not an AFE saving. Neither appears as a saving.
}
STACKS = {  # published stacks, haircut already applied [E]
    "conservative_1k": (22.0, 31.0),
    "moderate_1k": (35.0, 48.0),
    "aggressive_350": (60.0, 95.0),
}
ADDERS = {  # excluded from R0; [U] items are never zero-by-default
    "AZ_CDS": (9.0, 15.0),
    "pingpong_branch_chop": (30.0, 50.0),  # mutually exclusive w/ AZ_CDS
}
BASELINES = {  # nominal totals per signed-reading variant
    "R0_OVL0_pair_included": (R0_NOMINAL, R0_NOMINAL),
    "R0_OVL25": (377.04, 377.04),
    "R0_OVL45": (361.17, 361.17),
    "R0_OVL50": (357.20, 357.20),
    "R0_pair_excluded_1k": (400.89, 404.89),
    "R0_pair_excluded_350": (421.89, 446.89),
    "R0_REG_incr_excluded": (398.49, 399.39),
}


def apply_stack(baseline, saving):
    """Interval total/gaps. Low total pairs low baseline with HIGH
    saving: an optimistic corner, not a forecast (labelled as such)."""
    blo, bhi = baseline
    slo, shi = saving
    total = (blo - shi, bhi - slo)
    return {
        "total_kum2": [round(total[0], 2), round(total[1], 2)],
        "gap_vs_keepout": [round(total[0] - KEEPOUT, 2),
                           round(total[1] - KEEPOUT, 2)],
        "gap_vs_usable_reserve": [round(total[0] - USABLE_RESERVE, 2),
                                  round(total[1] - USABLE_RESERVE, 2)],
        "fit_claim": False,
        "note": "low end = low baseline minus high saving (optimistic "
                "corner pairing); no fit claimed at any end",
    }


def moderate_without_o5():
    """Moderate stack with O5 removed, for use on an OVL baseline:
    overlap accounting and O5 routing discipline draw on the same
    routing/guard pool, so stacking both in full double-counts.
    Composition [E]: O1(1k) 1.5-6.4 + O2 40% 20.3 + O3 40% of
    18-30 = 7.2-12.0, less 20% overlap haircut."""
    lo = (1.5 + 20.3 + 7.2) * 0.8
    hi = (6.4 + 20.3 + 12.0) * 0.8
    return (round(lo, 2), round(hi, 2))


def required_saving(baseline_total, adder=(0.0, 0.0)):
    """Gross saving needed to reach keepout / usable-reserve."""
    return {
        "to_keepout": [round(baseline_total + adder[0] - KEEPOUT, 2),
                       round(baseline_total + adder[1] - KEEPOUT, 2)],
        "to_usable_reserve": [
            round(baseline_total + adder[0] - USABLE_RESERVE, 2),
            round(baseline_total + adder[1] - USABLE_RESERVE, 2)],
    }


def resize_adder_sensitivity(wl_multiplier, gate_share_of_ota_row,
                             ota_row=73.44):
    """[P] sensitivity: layout adder if offset-driven WL scaling
    (offline3 sigma split: input+fold x1.51 to sigma 0.61) is taken.
    gate_share_of_ota_row is [U]; caller supplies scenarios only."""
    if wl_multiplier < 1.0 or not (0.0 <= gate_share_of_ota_row <= 1.0):
        raise ValueError("multiplier>=1 and share in [0,1] required")
    return round((wl_multiplier - 1.0) * gate_share_of_ota_row * ota_row, 2)


def summary():
    out = {
        "label": "OFFLINE_ARITHMETIC_NO_FIT_CLAIM",
        "r0_nominal_kum2": R0_NOMINAL, "keepout_kum2": KEEPOUT,
        "usable_reserve_kum2": USABLE_RESERVE,
        "gap_nominal_vs_keepout": round(R0_NOMINAL - KEEPOUT, 2),
        "gap_nominal_vs_usable": round(R0_NOMINAL - USABLE_RESERVE, 2),
        "gap_pct_of_keepout": round(100 * (R0_NOMINAL - KEEPOUT) / KEEPOUT, 1),
        "levers_kum2_E": {k: list(v) for k, v in LEVERS.items()},
        "stacks_on_compatible_baselines": {
            "conservative_on_R0": apply_stack(
                BASELINES["R0_OVL0_pair_included"], STACKS["conservative_1k"]),
            "moderate_on_R0": apply_stack(
                BASELINES["R0_OVL0_pair_included"], STACKS["moderate_1k"]),
            "aggressive_on_pair_included_350_reading": apply_stack(
                BASELINES["R0_OVL0_pair_included"], STACKS["aggressive_350"]),
            "aggressive_on_pair_excluded_350": apply_stack(
                BASELINES["R0_pair_excluded_350"], STACKS["aggressive_350"]),
            "moderate_noO5_on_OVL45": apply_stack(
                BASELINES["R0_OVL45"], moderate_without_o5()),
            "moderate_noO5_on_OVL50": apply_stack(
                BASELINES["R0_OVL50"], moderate_without_o5()),
            "moderate_on_R0_plus_AZCDS_adder": apply_stack(
                (R0_NOMINAL + ADDERS["AZ_CDS"][0],
                 R0_NOMINAL + ADDERS["AZ_CDS"][1]), STACKS["moderate_1k"]),
            "moderate_on_R0_plus_pingpong_adder": apply_stack(
                (R0_NOMINAL + ADDERS["pingpong_branch_chop"][0],
                 R0_NOMINAL + ADDERS["pingpong_branch_chop"][1]),
                STACKS["moderate_1k"]),
        },
        "moderate_without_o5_kum2": list(moderate_without_o5()),
        "required_saving_from_R0": required_saving(R0_NOMINAL),
        "required_saving_from_R0_with_AZCDS": required_saving(
            R0_NOMINAL, ADDERS["AZ_CDS"]),
        "required_saving_from_R0_with_pingpong": required_saving(
            R0_NOMINAL, ADDERS["pingpong_branch_chop"]),
        "resize_adder_P_sensitivity_kum2": {
            f"WLx{m}_share{s}": resize_adder_sensitivity(m, s)
            for m in (1.39, 1.51, 1.92) for s in (0.10, 0.20, 0.30)},
        "incompatible_pairings_forbidden": [
            "aggressive_350 stack on a 1k baseline (O1 pool does not exist)",
            "full O5 saving on an OVL-25/45/50 baseline (same routing pool)",
            "O3 under-routing saving plus full O5 (already haircut; count once)",
            "AZ_CDS adder and pingpong adder together (mutually exclusive)",
            "O6/O7 booked as area savings (uncertainty retirement / "
            "constraint move)",
            "any stack subtracted from unsigned 0.31-0.42 roll-up",
        ],
    }
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(summary(), indent=1))
