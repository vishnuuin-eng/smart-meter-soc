#!/usr/bin/env python3
"""MISSION016 workstream C: area ledger delta + MC gate prep (offline, 0 sims).

Candidate = Mission015 chopper (Rnb45k + branch w3 + pcas m24/m6 +
branch chop +300ns), D worst 295.05uV ff125, fold>=0.316V, excursion
3.491V ff-40 undispositioned. This module only does arithmetic and
pre-registration; it runs no simulator and refuses MC until the
excursion disposition (workstream A, unknown here) is recorded.
Labels: [M] measured/file, [E] estimate, [P] proposal, [U] unknown.
"""
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
M015_CHOP = HERE.parents[1] / "mission015" / "chopper"

# ------------------------------------------------------------- area [M/E]
# Device sizes from mission015 chopper deck cand_tt27_r45w3pcas_broff300
# vs Mission014 best (mpc m12, mpref/mpout m3, branch w0.6, Rnb 21k).
GATE_ROWS = [  # id, description, count_per_OTA, delta_gate_um2_each
    ("mpc1_mpc2", "cascode mirror mpc1/2 w10 l4 m12->24 (W120->240)",
     2, 10*4*(24-12)),                      # 480 ea
    ("mpref_mpout", "mirror ref/out w10 l2 m3->6 (W30->60)",
     2, 10*2*(6-3)),                        # 60 ea
    ("branch_sw", "branch chop NMOS x4 w0.6->3.0 l0.5",
     4, (3.0-0.6)*0.5),                     # 1.2 ea
    ("input_tg", "input TG2/2 x8 w2 l0.5 (unchanged vs 014)",
     8, 0.0),
]
GATE_DELTA_PER_OTA = sum(c*d for _, _, c, d in GATE_ROWS)   # 1084.8
INPUT_TG_FULL_GATE = 8*2.0*0.5                              # 8.0
BRANCH_FULL_GATE = 4*3.0*0.5                                # 6.0
OTA_GATE_LEDGER = 3766.0        # [M] F5 core gate excl bias R (009)
OTA_MULT = {"gate_only_floor": 1.0, "low": 2.5, "nominal": 3.25,
            "high": 4.0}        # [E] 009 layout multiplier
ROUTING_FRAC = 0.25             # [E] 009 nominal routing/guard of subtotal

# AFE ledger nominal (009 restated / 011 OptionC) [M arithmetic on E rows]
AFE_NOMINAL_K = 396.886         # subtotal 317.509 + routing 79.377
KEEPOUT_K, USABLE_K = 330.0, 297.0          # 1650x200, guard 10+10
OPTC_TOTAL_PGA_K = 412.886                  # nominal + 1 PGA 16.0
OPTC_USABLE_K, OPTC_RESERVE_K = 420.75, 408.375   # 1650x275
OPTC_KEEPOUT_K = 453.75

# Resistor Rnb 21k->45k, delta 24k. Sheet from local PDK
# gf180mcuD sm141064.ngspice typical: ppolyf_u 350, high-R 1k/2k/3k ohm/sq.
RNB_DELTA_OHM = 24000.0
RSH = {"ppolyf_u_350": 350.0, "ppolyf_u_1k": 1000.0,
       "ppolyf_u_2k": 2000.0, "ppolyf_u_3k": 3000.0}
RES_WIDTHS_UM = [1.0, 2.0, 4.0]
SERPENTINE_FACTOR = 2.0   # [E] pitch=2W footprint vs body; contacts extra


def resistor_delta_um2(rsh, width_um, serpentine=True):
    body = RNB_DELTA_OHM / rsh * width_um**2
    return body * (SERPENTINE_FACTOR if serpentine else 1.0)


def area_ledger():
    per_ota = {s: GATE_DELTA_PER_OTA*m for s, m in OTA_MULT.items()}
    scenarios = {}
    for n_ota, label in ((3, "x3_Int1_only_primary"),
                         (6, "x6_all_OTA_upper_bound")):
        scenarios[label] = {}
        for scen, mult in OTA_MULT.items():
            sub_k = n_ota * GATE_DELTA_PER_OTA * mult / 1000.0
            total_k = sub_k * (1 + ROUTING_FRAC)
            scenarios[label][scen] = {
                "layout_multiplier": mult,
                "subtotal_delta_kum2": round(sub_k, 3),
                "total_delta_kum2_incl_routing25": round(total_k, 3),
                "afe_nominal_new_kum2": round(AFE_NOMINAL_K + total_k, 3),
                "gap_vs_keepout330_kum2":
                    round(AFE_NOMINAL_K + total_k - KEEPOUT_K, 3),
                "gap_vs_usable297_kum2":
                    round(AFE_NOMINAL_K + total_k - USABLE_K, 3),
                "optionC_total_pga_new_kum2":
                    round(OPTC_TOTAL_PGA_K + total_k, 3),
                "optionC_usable_margin_kum2":
                    round(OPTC_USABLE_K - OPTC_TOTAL_PGA_K - total_k, 3),
                "optionC_reserve90_margin_kum2":
                    round(OPTC_RESERVE_K - OPTC_TOTAL_PGA_K - total_k, 3),
                "optionC_keepout_margin_kum2":
                    round(OPTC_KEEPOUT_K - OPTC_TOTAL_PGA_K - total_k, 3),
            }
    # multiplier ceiling that preserves OptionC usable margin (+7.864k)
    margin_k = OPTC_USABLE_K - OPTC_TOTAL_PGA_K
    mult_ceiling = {f"x{n}": round(margin_k*1000 /
                                   (n*GATE_DELTA_PER_OTA*1.25), 3)
                    for n in (3, 6)}
    return {
        "candidate": "015 Rnb45k+branch w3+pcas m24/m6+branch chop +300ns",
        "ota_count_evidence": "OTA x6 = Int1+Int2 x 3ch (009 ledger); "
            "chopper deck is a single SC integrator (Cs2p/Cf4p, Int1-like) "
            "and no prior file states Int2 is chopped -> primary booking "
            "x3 (Int1/ch), x6 upper bound if Int2 also chopped. "
            "Architecture confirmation still required [U].",
        "gate_rows_per_OTA": [
            {"id": i, "desc": d, "count": c,
             "delta_gate_um2_each": round(v, 3),
             "delta_gate_um2_total": round(c*v, 3)}
            for i, d, c, v in GATE_ROWS],
        "gate_delta_per_OTA_um2": GATE_DELTA_PER_OTA,
        "gate_delta_frac_of_ledger_OTA_gate":
            round(GATE_DELTA_PER_OTA / OTA_GATE_LEDGER, 4),
        "full_chop_switch_gate_per_OTA_um2":
            INPUT_TG_FULL_GATE + BRANCH_FULL_GATE,
        "full_switch_note": "if chop switches were absent from F5 3766 "
            "ledger gate [U], add full 14.0um2/OTA gate instead of "
            "branch-delta-only 4.8: negligible vs 1084.8 mirror delta",
        "layout_delta_per_OTA_um2": {k: round(v, 1)
                                     for k, v in per_ota.items()},
        "scenarios_excl_resistor_sequencer": scenarios,
        "optionC_usable_margin_before_kum2": round(margin_k, 3),
        "multiplier_ceiling_preserving_optionC_usable": mult_ceiling,
        "resistor_Rnb_delta": {
            "delta_ohm": RNB_DELTA_OHM,
            "sheet_source": "local PDK gf180mcuD sm141064.ngspice typical "
                            "rsh_ppolyf_u=350, _1k=1000, _2k=2000, _3k=3000",
            "footprint_um2_per_resistor_serpentine_x2": {
                name: {f"W{w:g}um": round(resistor_delta_um2(r, w), 1)
                       for w in RES_WIDTHS_UM}
                for name, r in RSH.items()},
            "nominal_planning": "1k sheet, W2um, serpentine x2 = 192um2 "
                "per Rnb [E]; count [U]: 1 shared / 3 per-ch / 6 per-OTA "
                "=> 0.19/0.58/1.15kum2 subtotal, x1.25 with routing",
            "range_um2_per_resistor": [16.0, 2194.3],
            "rejected_convention": "009 bandgap poly floor used "
                "4.0um2/ohm (would price delta at 96kum2/resistor): "
                "inconsistent with PDK sheet at any sane width "
                "(W^2/Rsh=4 => W=37um at 350ohm/sq); NOT applied, "
                "baseline resistor inclusion remains ambiguous [U] "
                "as flagged in 009",
            "also_unledgered": "Cnb 10pF in deck vs 2pF REG decap row "
                "[U]; nb startup tau with 45k unchecked (POR42 reserved)",
        },
        "sequencer_300ns": {
            "estimate_kum2_shared_x1": [0.05, 0.5],
            "basis": "[E/U] 300ns is too long for an inverter chain; "
                "assumes counter/phase derivation from existing "
                "phi/chop clocks or current-starved one-shot, shared "
                "x1, excl per-OTA branch drivers + 1.6V rail generator "
                "(both undesigned, switches row 20k/3ch allowance "
                "cannot be claimed as absorbing them without design)",
            "drivers_note": "branch switch gate cap x5 vs w0.6: driver "
                "growth negligible in gate, level-shift/rail [U]",
        },
        "headline_nominal_incl_resistor_sequencer": {
            # x3/x6 nominal + Rnb nominal (x3: per-ch 0.576k; x6: 1.152k)
            # + sequencer mid 0.3k, all x1.25 routing
            "x3_total_delta_kum2": round(
                scenarios["x3_Int1_only_primary"]["nominal"]
                ["total_delta_kum2_incl_routing25"]
                + (0.576 + 0.3) * 1.25, 3),
            "x6_total_delta_kum2": round(
                scenarios["x6_all_OTA_upper_bound"]["nominal"]
                ["total_delta_kum2_incl_routing25"]
                + (1.152 + 0.3) * 1.25, 3),
        },
        "verdict": "OptionC usable margin +7.864k (1.9%) is consumed by "
            "the chopper delta at every layout multiplier >=2.5 even "
            "x3-only; reserve-90% already FAIL deepens. Baseline "
            "keepout gap grows. No fit claim; area FAIL retained, "
            "now ledgered for this candidate (sequencer/rail/Cnb [U]).",
    }


# ------------------------------------------------------------------ MC prep
# Nominal D exact from mission015 chopper results.json [M]
CORNERS = {  # name: (base_deck, lib, temp_C, vdd_V, D_nom_uV, fold_min_V,
             #        excursion_max_V)
    "tt27":  ("cand_tt27_r45w3pcas_broff300.spice", "typical", 27, 3.3,
              -233.92, 0.588, 3.148),
    "ff125": ("cand_ff125_r45w3pcas_broff300.spice", "ff", 125, 3.6,
              -295.05, 0.597, 3.438),
    "ss125": ("cand_ss125_r45w3pcas_broff300.spice", "ss", 125, 3.0,
              -183.36, 0.349, 2.664),
    "ssm40": ("cand_ssm40_r45w3pcas_broff300.spice", "ss", -40, 3.0,
              -91.71, 0.316, 2.772),
    "ffm40": ("cand_ffm40_r45w3pcas_broff300.spice", "ff", -40, 3.6,
              291.23, 0.631, 3.491),
}
GATE_UV, PRECOND_UV, ADVISORY_UV = 500.0, 350.0, 200.0
N_PER_CORNER = 30
PRIMARY, SECONDARY = "ffm40", "ssm40"


def precondition(nominal):
    detail, allowed = {}, True
    for corner in CORNERS:
        d = nominal.get(corner)
        ok = d is not None and abs(d) <= PRECOND_UV
        allowed = allowed and ok
        detail[corner] = {
            "D_nominal_uV": d,
            "margin_to_gate_uV": None if d is None else
                round(GATE_UV - abs(d), 2),
            "margin_to_precond_limit_uV": None if d is None else
                round(PRECOND_UV - abs(d), 2),
            "sigma_budget_uV_if_mean_eq_nominal": None if d is None else
                round((GATE_UV - abs(d)) / 3, 2),
            "advisory_absD_le_200": None if d is None else
                abs(d) <= ADVISORY_UV,
            "precondition_pass": ok}
    return allowed, detail


def mc_gate(excursion_dispositioned=False, candidate_frozen=False,
            nominal=None):
    """MC allowed only if D precondition AND excursion dispositioned
    AND candidate frozen (any clamp/offset change re-runs nominal)."""
    nominal = nominal or {k: v[4] for k, v in CORNERS.items()}
    d_ok, detail = precondition(nominal)
    blockers = []
    if not d_ok:
        blockers.append("nominal |D|<=350uV all corners not met")
    if not excursion_dispositioned:
        blockers.append("fold excursion 3.44-3.49V ff rating "
                        "undispositioned (workstream A outcome unknown "
                        "to this workstream): MC spend blocked, a "
                        "mitigated candidate changes the MC base decks")
    if not candidate_frozen:
        blockers.append("candidate not frozen for MC (offset/clamp "
                        "mitigation pending): nominal + base-deck audit "
                        "must be re-run on the frozen candidate")
    return {"mc_allowed": not blockers, "blockers": blockers,
            "d_precondition_met": d_ok, "per_corner": detail}


def deck_list():
    out, seq = [], 0
    for stage, corner in ((1, PRIMARY), (2, SECONDARY)):
        base, lib, temp, vdd, dnom, fold, exc = CORNERS[corner]
        for i in range(N_PER_CORNER):
            seq += 1
            tag = f"MC016-{corner.upper()}-{i:03d}"
            out.append({
                "seq": seq, "stage": stage, "corner": corner,
                "draw_id": tag,
                "deck_file": f"mc016_{corner}_draw{i:03d}.spice",
                "raw_file": f"mc016_{corner}_draw{i:03d}.raw",
                "log_file": f"mc016_{corner}_draw{i:03d}.log",
                "base_deck": f"mission015/chopper/decks/{base}",
                "lib": lib, "temp_C": temp, "vdd_V": vdd,
                "nominal_D_uV_at_registration": dnom,
                "nominal_fold_min_V": fold,
                "nominal_excursion_max_V": exc,
                "transform": "sw_stat_mismatch=1, sw_stat_global=0 after "
                    "design include; title/draw_id/raw-path rewritten; "
                    "1 fresh ngspice process/draw; never rerun a draw "
                    "ID to resample (agauss parse-time, IDs are "
                    "identifiers not seeds)",
                "extraction": "pair-mean D identical to 012-015 PLUS "
                    "fold plateau min, fold excursion max, asym, "
                    "ripple, power per draw (excursion distribution "
                    "is a qualification output, not a by-product)"})
    return out


def base_deck_audit():
    audit = {}
    for corner, v in CORNERS.items():
        p = M015_CHOP / "decks" / v[0]
        text = p.read_text() if p.exists() else ""
        audit[corner] = {
            "deck": v[0], "exists": p.exists(),
            "sha256": hashlib.sha256(text.encode()).hexdigest()
                      if text else None,
            "mos_lines": sum(1 for ln in text.splitlines()
                             if ln.startswith("X")),
            "sw_stat_lines": [ln for ln in text.splitlines()
                              if "sw_stat" in ln],
            "ideal_sc_switches": sum(1 for ln in text.splitlines()
                                     if ln.startswith("S")
                                     and "swmod" in ln)}
    return audit


def protocol():
    gate = mc_gate()   # excursion unknown here -> blocked by design
    return {
        "mission": "MISSION016 workstream C (area + MC prep + AEIC R10)",
        "candidate": "015 Rnb45k+branch w3+pcas m24/m6+branch chop "
                     "+300ns; nominal worst |D| 295.05uV ff125 "
                     "<=350 precondition met on D alone",
        "mc_run": False, "decks_run_this_workstream": 0,
        "gate": gate,
        "primary_corner": PRIMARY, "secondary_corner": SECONDARY,
        "primary_rationale": "ff-40: D +291.23 (sigma budget 69.6uV), "
            "worst excursion 3.491V; ss-40 secondary: fold min 0.316V "
            "closest to 0.30 target, D -91.71 (budget 136.1uV). "
            "ff125 budget 68.3uV is tightest overall but warm; cold "
            "pair pre-registered per task, ff125 MC is a follow-on "
            "decision if cold pair passes (not auto-spent)",
        "planned_decks_total": 2 * N_PER_CORNER,
        "deck_list": deck_list(),
        "base_deck_audit": base_deck_audit(),
        "acceptance_per_corner_no_pooling": {
            "n": ">=30 valid, 0 invalid counted as pass",
            "D": "max|D|<=500uV AND |mean|+3sigma<=500uV (sample sigma), "
                 "nominal anchor <=350uV, no trimming",
            "excursion": "max excursion per draw <= limit fixed by "
                "workstream-A rating disposition BEFORE seq 1; if no "
                "numeric limit exists MC does not start (distribution "
                "without a limit qualifies nothing)",
            "fold": "fold plateau min >=0.30V every draw",
        },
        "early_futility": [
            "first-10 max|D|>500uV -> stop corner NOT_QUALIFIED, "
            "remaining decks unspent",
            "first-10 any excursion > dispositioned limit or fold "
            "<0.30V -> stop corner, mitigation before any respend",
            "first-10 sigma > 2x sigma budget (ff-40 >139.2uV, "
            "ss-40 >272.2uV) or |mean10|>350uV -> stop: |mean|+3sigma "
            "cannot recover within budget headroom",
            "invalid/aborted deck: counted, replacement MC016-<CORNER>"
            "-R01.. with reason logged, original retained; >3 invalid "
            "in first 10 -> stop, deck/measurement defect review",
        ],
        "sequencing": "stage1 ff-40 seq1-30 ledger closes before "
            "stage2 ss-40 seq31-60; stage2 needs explicit budget note "
            "if stage1 fails on sigma/excursion (no automatic spend)",
        "stats_always_reported": "mean, sigma, median, p5/p95, min/max, "
            "max|D|, mean+-3sigma, mean CI95 (half-width 0.373sigma, "
            "t29), sigma CI95 [0.796,1.344]sigma_hat, yield+Wilson CI95 "
            "(30/30 -> lower 0.887, screen not production yield), "
            "excursion max/p95, fold min, shifts vs nominal; "
            "|mean|+3sigma_CI-upper as sensitivity only",
        "unmodelled": "ideal SC switches/caps/Rnb/bias, ideal PWL chop "
            "clocks incl +300ns sequencing (jitter/skew = separate "
            "R10b gate, not in n30), 1.6V rail PVT, layout parasitics/"
            "cap mismatch: MC qualifies MOS mismatch only, conditional "
            "on ideals",
        "unblock_condition": "workstream-A excursion disposition with "
            "numeric limit + frozen candidate (mitigated or as-is with "
            "rating evidence) + nominal all-5-corner |D|<=350 re-verify "
            "on frozen decks + base-deck re-audit, then seq1-30 exactly",
    }


if __name__ == "__main__":
    import json, sys
    a, p = area_ledger(), protocol()
    print(json.dumps({
        "gate_delta_per_OTA_um2": a["gate_delta_per_OTA_um2"],
        "headline": a["headline_nominal_incl_resistor_sequencer"],
        "optionC_usable_margin_x3_nominal_kum2":
            a["scenarios_excl_resistor_sequencer"]
             ["x3_Int1_only_primary"]["nominal"]
             ["optionC_usable_margin_kum2"],
        "mc_allowed": p["gate"]["mc_allowed"],
        "blockers": p["gate"]["blockers"]}, indent=1))
    if "--run-mc" in sys.argv:
        print("REFUSING MC: excursion disposition unknown + candidate "
              "unfrozen. See protocol unblock_condition.")
        sys.exit(2)
