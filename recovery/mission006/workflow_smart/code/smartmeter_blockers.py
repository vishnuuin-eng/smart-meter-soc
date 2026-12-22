"""Smart-meter blocker update, Mission 006 slice D.

Scope discipline: NO new simulation campaign was run for the smart meter
in this slice, no reserved campaign (POR42, Phase B147, screen14,
foundry send) was touched, and no specification was changed or relaxed.
Every number below is either (a) a previously recorded result, cited to
the project memory that carries it, or (b) arithmetic derived from (a),
labelled "derived". Root-cause statements separate mechanism evidence
from hypothesis, and each blocker names the discriminating evidence
still missing and whether obtaining it is routine or owner-reserved.
"""
from __future__ import annotations

import math

# Recorded values (source: ~/MEMORY.md, AEIC/smart-meter sections,
# checkpoint reports recorded 2026-12-22). Do not edit without new evidence.
RECORDED = {
    "chop_cold_err_mv": (3.9, 5.4),        # branch-chop/CDS G1, cold
    "nochop_control_mv": 0.430,            # no-chop control, same gate
    "flicker_sndr_db_fnoicor1": (78.5, 78.7),
    "sndr_target_db": 85.0,
    "flicker_k_max": 1.319582,             # corrected noise grid, ss/125C
    "flicker_f1_multiplier": 3.38,
    "sndr_20mv_db": 70.9,
    "sndr_20mv_ceiling_db": 72.77,
    "afe_area_mm2": 0.396,
    "afe_keepout_mm2": 0.33,
    "afe_strip_overflow_um": 175.5,
    "afe_expanded_frame_overflow_um": 66.0,
    "por_nb_overshoot_mv": (332.0, 407.0),  # at 1 us, baseline feed
    "por_nb_ideal_feed_mv": (10.0, 48.0),
    "por_vref_peak_v": (2.32, 2.73),
    "por_vref_final_v": 1.216,
    "cpg20_nb_overshoot_mv": (0.0, 0.7),    # tt / ss screen, preliminary
    "cpg20_vref_peak_v": (1.216, 1.219),
    "cpg20_settling_us": 4.71,
    "f5_sndr_db": 88.11,
    "f5_pm_deg": 31.0,
    "reg_mc_offset_sigma_mv": 0.720,
    "reg_mc_offset_sigma_limit_mv": 0.70,
}


def derived() -> dict:
    r = RECORDED
    return {
        "chop_cold_vs_control_ratio": [
            r["chop_cold_err_mv"][0] / r["nochop_control_mv"],
            r["chop_cold_err_mv"][1] / r["nochop_control_mv"]],
        "flicker_sndr_shortfall_db": [
            r["sndr_target_db"] - r["flicker_sndr_db_fnoicor1"][1],
            r["sndr_target_db"] - r["flicker_sndr_db_fnoicor1"][0]],
        # Noise power must fall by this factor to close the SNDR gap at
        # fixed signal, if the gap is purely noise-power (derived).
        "flicker_noise_power_reduction_needed_x": [
            10 ** ((r["sndr_target_db"] - r["flicker_sndr_db_fnoicor1"][1]) / 10),
            10 ** ((r["sndr_target_db"] - r["flicker_sndr_db_fnoicor1"][0]) / 10)],
        "sndr_20mv_shortfall_db": r["sndr_target_db"] - r["sndr_20mv_db"],
        "sndr_20mv_ceiling_shortfall_db":
            r["sndr_target_db"] - r["sndr_20mv_ceiling_db"],
        # Signal-power ratio 201 mVpk (provisional pass point) vs 20 mV:
        # explains why a fixed noise floor cannot pass both (derived).
        "signal_power_ratio_201mv_vs_20mv_db":
            20 * math.log10(201.0 / 20.0),
        "afe_area_over_keepout_pct":
            100.0 * (r["afe_area_mm2"] / r["afe_keepout_mm2"] - 1.0),
        "afe_area_gap_mm2": r["afe_area_mm2"] - r["afe_keepout_mm2"],
        "por_vref_overshoot_ratio": [
            r["por_vref_peak_v"][0] / r["por_vref_final_v"],
            r["por_vref_peak_v"][1] / r["por_vref_final_v"]],
        "por_nb_overshoot_removed_by_ideal_feed_pct": [
            100.0 * (1 - r["por_nb_ideal_feed_mv"][1]
                     / r["por_nb_overshoot_mv"][0]),
            100.0 * (1 - r["por_nb_ideal_feed_mv"][0]
                     / r["por_nb_overshoot_mv"][1])],
        "reg_mc_sigma_over_limit_pct": 100.0 * (
            r["reg_mc_offset_sigma_mv"]
            / r["reg_mc_offset_sigma_limit_mv"] - 1.0),
    }


BLOCKERS = [
    {
        "id": "SM-1 chop-cold",
        "status": "FAIL retained; no new campaign in this slice",
        "recorded": "branch-chop/CDS G1 cold error 3.9-5.4 mV vs "
                    "430 uV no-chop control (derived: 9.1-12.6x worse)",
        "root_cause": "Mechanism, evidenced: chopping as implemented "
                      "trades DC offset for a cold swap-settling / "
                      "charge-injection error that exceeds the offset it "
                      "removes at the cold corner; standalone chopping "
                      "was already shown not to be a complete fix, and "
                      "auto-zero destroys integrator state in this "
                      "topology. Hypothesis, not yet discriminated: how "
                      "much of the cold error is switch charge injection "
                      "vs OTA settling after the swap vs bias-node "
                      "disturbance. The no-chop control passing at "
                      "430 uV localises the defect to the chop network, "
                      "not the core OTA.",
        "next_evidence": "Offline (routine): error decomposition proposal "
                         "separating injection, settling tail and bias "
                         "disturbance with must-fail controls, prepared "
                         "before any live budget is requested. Any live "
                         "chop campaign needs its own approval; flicker "
                         "policy (SM-2) decides whether chopping is "
                         "needed at all.",
        "reserved_gate": "none touched; live campaign = new approval",
    },
    {
        "id": "SM-2 flicker (fnoicor=1)",
        "status": "FAIL retained for all candidates; policy C/A/B-v2 as "
                  "approved 2026-12-22; foundry pack corrected but unsent",
        "recorded": "SNDR ~78.5-78.7 dB vs 85 dB at fnoicor=1 "
                    "(derived shortfall 6.3-6.5 dB, i.e. ~4.3-4.5x "
                    "noise-power reduction needed at fixed signal); "
                    "corrected grid closure needs model multiplier "
                    "k<=1.320 (min k_max 1.319582, ss/125C); f1 3.38x",
        "root_cause": "Two separable causes must not be conflated: "
                      "(1) model uncertainty - fnoicor=1 is the PDK "
                      "worst-case noise switch, fnoicor=0 as-extracted; "
                      "which one silicon follows is a foundry/model "
                      "question, and the breakeven k<=1.320 quantifies "
                      "exactly how much model pessimism the design can "
                      "absorb; (2) design margin - even the interim "
                      "fnoicor=0 path has no demonstrated 6+ dB of "
                      "extra noise headroom, so a foundry answer of "
                      "'worst case is real' forces guardband sizing or "
                      "architecture change (chopping, SM-1), not a "
                      "paperwork fix. Note for this slice: the holdout "
                      "workflow evaluator is OP-only and its fnoicor "
                      "default enters no result; it is not flicker "
                      "evidence either way.",
        "next_evidence": "Owner-reserved: foundry send (S1 channel + "
                         "OWNER_FILL). Routine meanwhile: keep policy A "
                         "interim reporting dual (fnoicor 0 and 1) so no "
                         "checkpoint silently picks the favourable model.",
        "reserved_gate": "foundry send NOT authorized; screen14 unapproved",
    },
    {
        "id": "SM-3 20 mV low-amplitude SNDR",
        "status": "FAIL retained; spec unchanged in this slice",
        "recorded": "~70.9 dB at 20 mV, ceiling 72.77 dB, vs 85 dB "
                    "(derived shortfall 14.1 dB, ceiling shortfall "
                    "12.2 dB); pass point is provisional at 201 mVpk",
        "root_cause": "Architecture/noise-floor ceiling, not a sizing "
                      "miss: derived signal-power ratio 201 mV vs 20 mV "
                      "is 20.0 dB, so a noise floor that passes at "
                      "201 mV with ~3 dB margin (F5 88.11 dB) must fail "
                      "at 20 mV unless the floor itself drops by "
                      ">12 dB. The recorded ceiling (72.77 dB) sitting "
                      "above the achieved 70.9 dB says ~1.9 dB is "
                      "implementation loss and the rest is the floor. "
                      "Closing it needs a different lever (gain/PGA "
                      "range, OSR/loop order, input-referred noise) - "
                      "an architecture/spec decision, explicitly not "
                      "taken here. Energy-accuracy (R-EN worst 0.387% "
                      "vs proposed 0.5%) already holds and must stay "
                      "dual-reported so the proxy spec and the product "
                      "metric are not conflated.",
        "next_evidence": "Routine: costed options paper (PGA gain "
                         "stepping vs OSR vs noise sizing) with PPA per "
                         "option. Owner: any amplitude/spec redefinition.",
        "reserved_gate": "spec/amplitude change = owner only",
    },
    {
        "id": "SM-4 AFE area fit",
        "status": "NO FIT CLAIM; unchanged in this slice",
        "recorded": "AFE nominal 0.396 mm2 vs 0.33 mm2 keepout "
                    "(derived: +20.0%, gap 0.066 mm2); strip overflow "
                    "+175.5 um, expanded frame +66 um north; balanced "
                    "+5% sizing is a fragile arithmetic pass "
                    "(5,397.67 um2, 2.33 um2 spare, grid rounding "
                    "breaks the cap)",
        "root_cause": "Shelf-packing, not just area arithmetic: block "
                      "heights do not divide the keepout dimension, so "
                      "growing one dimension buys less than the area "
                      "product suggests, and overhead discipline alone "
                      "was already shown unable to close the gap. The "
                      "fragile +5% pass proves the point - 2.33 um2 of "
                      "spare is not a layout margin, it is rounding "
                      "noise. Real closure needs placed-block evidence "
                      "(Mission 003/004 mirror layouts are the method "
                      "proof) applied to AFE sub-blocks, or a "
                      "keepout/floorplan decision.",
        "next_evidence": "Routine: sub-block layout primitives with "
                         "DRC/LVS per block and a shelf pack from placed "
                         "heights. Owner: keepout/die change if placed "
                         "evidence still overflows.",
        "reserved_gate": "floorplan/keepout change = owner; A0/freeze HOLD",
    },
    {
        "id": "SM-5 POR / startup overshoot",
        "status": "Root cause confirmed earlier; containment screened; "
                  "qualification NOT done; POR42 still owner-reserved",
        "recorded": "nb overshoot 332-407 mV @1 us baseline vs "
                    "10-48 mV with ideal feed (derived: ideal feed "
                    "removes ~86-98%); vref peaks 2.32-2.73 V vs "
                    "1.216 V final (derived 1.9-2.2x); Cpg 20 pF "
                    "soft-start screen: nb ~0 mV tt / 0.7 mV ss, vref "
                    "peak ~1.216/1.219 V, settling ~4.71 us "
                    "(preliminary screening only)",
        "root_cause": "Mechanism, evidenced by the ideal-feed "
                      "experiment: the bandgap startup transient drives "
                      "the overshoot through the ibp/ibn bias feed; it "
                      "is not a POR-logic defect. Two different fixes "
                      "must stay separate: POR/bias_valid gating "
                      "contains the consequence (no conversion/relay "
                      "before bias_valid) but does not cure the raw "
                      "overshoot, which still FAILs its <=50 mV limit "
                      "by 6.6-8.1x ungated; the Cpg soft-start attacks "
                      "the cause and screened well, but a screen at "
                      "tt/ss is not qualification across ramp rates, "
                      "temperature and mismatch. Conflating containment "
                      "with cure is the failure mode to avoid in "
                      "reporting.",
        "next_evidence": "Owner-reserved: POR42 execution (owner fills "
                         "L3/L9/topology T/acceptance/checker interval "
                         "still open) and any production adoption of "
                         "Cpg. Routine: keep the 42-run plan and Cpg "
                         "proposal staged and current; no execution.",
        "reserved_gate": "POR42, adoption, Phase B147 all HOLD",
    },
]


def report() -> dict:
    return {"recorded": RECORDED, "derived": derived(),
            "blockers": BLOCKERS,
            "campaigns_run_in_this_slice": 0,
            "spec_changes_in_this_slice": 0,
            "reserved_gates_touched": []}
