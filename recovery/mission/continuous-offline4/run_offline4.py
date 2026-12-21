#!/usr/bin/env python3
"""Generate results.json (offline, synthetic examples labelled)."""
import json
import pathlib

import area_levers as AL
import por_contract as POR
import dxmax_triple_gate as TG
from test_offline4 import tg_kwargs

hist = TG.dxmax_triple_gate(**tg_kwargs())
results = {
    "label": "OFFLINE4_NO_FIT_NO_REGISTRATION_NO_LIVE",
    "area": AL.summary(),
    "por_contract_v0p2": {
        "advanced": "POR/brown-out only; LDO and RTC not advanced",
        "label": POR.LABEL, "evidence": POR.EVIDENCE,
        "synthetic_examples": {
            "threshold_1p2V_1to1_divider_v":
                POR.threshold_from_divider(1.2, 1e6, 1e6),
            "divider_current_3p3V_2Mohm_a":
                POR.divider_current_a(3.3, 1e6, 1e6),
            "holdup_cap_10mA_5ms_0p3V_f":
                POR.holdup_cap_needed_f(10e-3, 5e-3, 0.3),
            "error_budget_2p4V_synthetic_terms":
                POR.threshold_error_budget(
                    2.4, {"ref": 0.01, "divider_ratio": 0.005,
                          "vos_referred": 0.004, "tempco": 0.006}),
            "window_check_synthetic":
                POR.check_threshold_window(2.7, 2.9, 2.85, 0.05, 0.02),
        },
        "unknowns_not_invented": [
            "supply/PSU spec and vmin_op", "bias-valid voltage",
            "D-24 save time/energy", "ripple assumption",
            "RTC-rail supervision scope", "Iq/area budgets (owner [P])"],
    },
    "dxmax_triple_gate": {
        "label": TG.LABEL,
        "evidence": "SYNTHETIC inputs; historical-class magnitudes "
                    "from offline3 fixture report, not re-measured",
        "historical_class_example": {
            "gates": hist.gates, "overall": hist.overall,
            "composed_dxmax_uv": hist.composed_dxmax_uv,
            "k_uv_per_mv": hist.k_uv_per_mv, "extra": hist.extra},
    },
    "fails_retained": [
        "REG C05 MC FAIL (offset-dominated)", "fnoicor=1 SNDR FAIL",
        "20 mV FAIL", "AFE R0 396.89 vs 330 keepout, fit unproven",
        "chV overshoot reported", "DRT not converged (259 @iter4)"],
    "gates_untouched": ["adoption HOLD", "RTL freeze unsigned",
                        "KLayout install", "RD-012 HOLD",
                        "3-hourly job paused", "no live budget spent"],
}
path = pathlib.Path(__file__).with_name("results.json")
path.write_text(json.dumps(results, indent=1) + "\n")
print(f"wrote {path}")
