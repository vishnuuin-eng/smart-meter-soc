#!/usr/bin/env python3
"""Generate results.json: SYNTHETIC regression benchmark vectors only.
No spec, sizing, or PPA claim. Deterministic; rerun must be identical."""
import json
import ldo_contract as L
import rtc_contract as R

results = {
    "label": "OFFLINE5_IP_UNREGISTERED_NO_LIVE_NO_SPEC",
    "ldo_synthetic": {
        "vout_setpoint_v_1p2ref_r175": L.vout_setpoint_v(1.2, 210e3, 120e3),
        "divider_iq_a_330k": L.divider_current_a(3.3, 210e3, 120e3),
        "accuracy_3p3_terms_1_0p5_0p4pct":
            L.accuracy_budget(3.3, {"ref": .01, "divider": .005,
                                    "vos": .004},
                              independence_declared=True),
        "dropout_v_100ma_2ohm": L.dropout_v(0.1, 2.0),
        "efficiency_3p6_to_3p3_100ma_1ma_iq": L.efficiency(3.6, 3.3, .1, .001),
        "psrr_cascade_40plus30_no_bypass_db": L.psrr_cascade_bound_db(40, 30),
        "psrr_cascade_60plus30_bypass0db": L.psrr_cascade_bound_db(60, 30, 0),
        "load_step_dv_v_50ma": L.load_step_dv_v(0.05, 0.1, 10e-6, 2e-6),
        "cout_needed_f_50ma_2us_10mv": L.cout_needed_f(0.05, 2e-6, 0.01),
        "window_synthetic": L.check_operating_window(
            3.6, 4.0, 3.3, 0.1, 2.0, rail_vout="vout_avdd"),
    },
    "rtc_synthetic": {
        "loaded_freq_hz": R.loaded_freq_hz(32768, 2e-15, 1e-12, 12.5e-12),
        "pulling_ppm_per_pf": R.pulling_ppm_per_pf(32768, 2e-15, 1e-12, 12.5e-12),
        "tc_ppm_k0p035_85c_t0_25": R.tc_ppm(0.035, 85, 25),
        "sec_per_day_20ppm": R.ppm_to_seconds_per_day(20),
        "gm_crit_s_esr50k_c25pf_margin5":
            R.gm_crit_s(50e3, 32768, 25e-12, 25e-12, margin=5.0),
        "startup_tau_s_margin5":
            R.startup_tau_s(2e-15, 32768, 250e3, 50e3),
        "check_startup_margin5": R.check_startup(
            R.gm_crit_s(50e3, 32768, 25e-12, 25e-12, margin=5.0),
            50e3, 25e-12, 25e-12, topology="pierce", margin_target=5.0),
    },
    "unknown_specs_U": [
        "LDO Vin range/spectrum (PSU decision)", "on-chip vs external LDO",
        "Vout tolerance AVDD/DVDD", "load inventory min/max/step",
        "Iq budget", "dropout/PSRR/transient targets (D-31 system limit)",
        "Cout/ESR contract (pin/BOM)", "compensation topology",
        "crystal part ESR/CL/Cm/C0/drive", "backup source",
        "RTC ppm target (licensed metering spec)", "temp-comp scope",
        "POR/LDO/RTC inside AFE keepout or not (offline4 [U] row)",
    ],
}
with open("results.json", "w") as fh:
    json.dump(results, fh, indent=1, sort_keys=True)
print(json.dumps(results, indent=1, sort_keys=True))
