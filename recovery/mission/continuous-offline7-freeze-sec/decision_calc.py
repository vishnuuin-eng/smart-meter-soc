#!/usr/bin/env python3
"""Offline7 decision-ready prep: SEC-T / DFT-SCOPE / POR.

0 live/ngspice/MC/synthesis/builds. Anchors [M] are carried from offline6
REPORT.md/results.json (read 2026-12-22); every other input is a labelled
[E] estimate, [P] proposal/owner-to-freeze, [S] synthetic arithmetic, or
[U] unknown (returned as None, never filled in). This module prices the
*frontier* each owner decision sits on; it recommends no security length,
no coverage %, no POR threshold, and signs no freeze.
"""
from __future__ import annotations
import math

# [M] anchors carried from offline6 (do not re-derive here)
ANCHORS = {
    "efuse_bits_32x8": 256, "efuse_area_mm2": 0.081,
    "efuse128x8_area_mm2_[E]": 0.170,
    "fw_reserve_b": 1666, "stack_margin_b": 212, "fw_bytes": 14718,
    "logic_cells": 37030, "logic_mm2": 1.037, "sram_mm2": 3.109,
    "die_mm2": 3.3 * 3.3, "sram_bits": 163840,
    "overlay_count": 13, "vref_v": 1.216, "avdd_nom_v": 3.3,
    "sec_t_descendants_[M_graph]": 14,
}
LIFECYCLE_LOCK_BITS = 6  # 4 lifecycle + 2 lock [P scenario, offline6]


class Abstain(ValueError):
    """Raised instead of inventing a number from invalid/missing inputs."""


def _pos(name, v, allow_zero=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise Abstain(f"{name} nonfinite/bool: {v!r}")
    if v < 0 or (v == 0 and not allow_zero):
        raise Abstain(f"{name} must be >0: {v}")
    return float(v)


def _int_bits(name, v):
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise Abstain(f"{name} must be int>=0 bits, got {v!r}")
    return v


# ---------------------------------------------------------------- SEC-T ----
def max_rollback_bits(hash_or_key_bits, trim_bits, capacity_bits=256,
                      fixed_bits=LIFECYCLE_LOCK_BITS):
    """Unary rollback bits that still fit: capacity - secret - fixed - trim.

    Negative means the combination is infeasible before any rollback bit.
    """
    _int_bits("hash_or_key_bits", hash_or_key_bits)
    _int_bits("trim_bits", trim_bits)
    _int_bits("capacity_bits", capacity_bits)
    return capacity_bits - hash_or_key_bits - fixed_bits - trim_bits


def required_capacity_bits(hash_or_key_bits, trim_bits, updates_per_year,
                           service_years, fixed_bits=LIFECYCLE_LOCK_BITS):
    """eFuse bits a cadence x life promise costs (unary rollback [E mech.])."""
    _int_bits("hash_or_key_bits", hash_or_key_bits)
    _int_bits("trim_bits", trim_bits)
    steps = math.ceil(_pos("updates_per_year", updates_per_year)
                      * _pos("service_years", service_years))
    return {"rollback_steps": steps,
            "total_bits": hash_or_key_bits + fixed_bits + trim_bits + steps}


def sec_frontier():
    """Max rollback steps vs secret size x trim ceiling, 256b and 1024b class."""
    out = {}
    for cap, cap_name in ((256, "efuse_32x8_256b_[M]"),
                          (1024, "efuse_128x8_1024b_[E_class]")):
        rows = {}
        for secret in (0, 128, 160, 256):
            label = {0: "rom_pinned_or_se_no_secret_in_efuse",
                     128: "hash128_or_cmac_key128",
                     160: "hash160", 256: "hash256"}[secret]
            rows[label] = {
                f"trim{trim}b_[P]": max_rollback_bits(secret, trim, cap)
                for trim in (0, 16, 32, 48, 64)}
        out[cap_name] = rows
    return out


def sec_cadence_matrix():
    """Total eFuse bits for cadence x life at trim=32b [P placeholder]."""
    out = {}
    for secret, label in ((0, "rom_pinned"), (128, "hash128_or_cmac128"),
                          (160, "hash160"), (256, "hash256")):
        rows = {}
        for upy, cad in ((12, "monthly"), (4, "quarterly"), (2, "semiannual")):
            for yrs in (5, 10, 15):
                r = required_capacity_bits(secret, 32, upy, yrs)
                rows[f"{cad}_{yrs}yr"] = {
                    **r, "fits_256b": r["total_bits"] <= 256,
                    "fits_1024b": r["total_bits"] <= 1024}
        out[label] = rows
    return out


def rotation_slot_cost(slot_bits, slots, trim_bits=32, rollback_bits=32):
    """Key-rotation reserve: N hash/key slots in eFuse [P design pattern].

    A ROM-pinned hash has exactly one slot per mask; an eFuse design can
    reserve a second slot, but each slot is paid in full, up front.
    """
    _int_bits("slot_bits", slot_bits); _int_bits("slots", slots)
    total = slot_bits * slots + LIFECYCLE_LOCK_BITS + trim_bits + rollback_bits
    return {"slots": slots, "slot_bits": slot_bits, "total_bits": total,
            "fits_256b": total <= 256, "fits_1024b": total <= 1024}


def rom_size_scenarios():
    """ROM-resident verify sizing [E code range from offline6; macro area [U]].

    Ed25519 verify 3-6 KB [E] does not fit the 1,666 B imem reserve [M], so
    option B implies verify code in mask ROM (or bigger imem [U]). ROM bits
    are shown only to size the macro class the owner must get quoted.
    """
    rows = {}
    for code_kb in (3, 4, 6, 8):  # [E]/[S] classes, parser code still [U]
        rows[f"verify_code_{code_kb}KB_[E]"] = {
            "rom_bits": code_kb * 1024 * 8,
            "plus_hash32B_bits": code_kb * 1024 * 8 + 256,
            "macro_area_mm2": None,  # [U] no ROM macro quoted
            "parser_code_b": None}   # [U] OVL2 parser unmeasured
    return rows


# ------------------------------------------------------------------ DFT ----
def scan_bundle(scan_pct, chains, flop_frac=0.10, patterns=5000,
                tester_mhz=10.0):
    """One DFT bundle row: area [E band], shift time [S], pin cost [P].

    Pin model [P]: 2 dedicated pins/chain (in+out) + 2 shared
    (clock+enable); whether pads exist is [U] (IO-PAD). Coverage is None:
    no ATPG has run, so no % is claimable at any bundle.
    """
    _pos("scan_pct", scan_pct, allow_zero=True)
    _pos("chains", chains); _pos("patterns", patterns)
    _pos("tester_mhz", tester_mhz)
    flops = round(ANCHORS["logic_cells"] * _pos("flop_frac", flop_frac))
    chain_len = math.ceil(flops / chains) if scan_pct > 0 else 0
    shift_s = patterns * (chain_len + 1) / (tester_mhz * 1e6) if chain_len else 0.0
    return {
        "scan_adder_kum2_[E]": round(ANCHORS["logic_mm2"] * scan_pct / 100 * 1000, 2),
        "flops_[S]": flops, "chain_len": chain_len,
        "shift_s_per_die_[S]": round(shift_s, 4),
        "shift_hours_per_1000_dies_[S]": round(shift_s * 1000 / 3600, 3),
        "dedicated_pins_[P_model]": (2 * chains + 2) if scan_pct > 0 else 0,
        "coverage_pct": None,
    }


def dft_bundles():
    bundles = {}
    for name, pct, chains in (
            ("D0_functional_only_waiver", 0, 1),
            ("D1_scan_1chain", 5, 1), ("D2_scan_4chain", 5, 4),
            ("D3_scan_8chain", 5, 8)):
        bundles[name] = scan_bundle(pct, chains)
    # sensitivity: pattern count and tester clock swing sort time >100x
    sens = {}
    for patterns in (1000, 5000, 20000):
        for mhz in (1.0, 10.0, 50.0):
            sens[f"pat{patterns}_tester{mhz:g}MHz_4chain"] = \
                scan_bundle(5, 4, patterns=patterns, tester_mhz=mhz)[
                    "shift_s_per_die_[S]"]
    return {"bundles_at_5pct_5000pat_10MHz_[E_S]": bundles,
            "shift_s_sensitivity_4chain_[S]": sens,
            "scan_area_band_kum2_[E]": {
                f"{p}pct": round(ANCHORS["logic_mm2"] * p / 100 * 1000, 1)
                for p in (3, 5, 8, 12)},
            "lbist_controller_area_kum2": None,   # [U] no LBIST design exists
            "analog_mux_area_kum2": None,          # [U] strip routing unbooked
            "analog_mux_leakage_limit": None,      # [U] ND budget
            "coverage_pct": None}


def mbist_options():
    """MBIST time [S] vs CPU-driven March fallback if macro has no test mode.

    The fallback needs no macro test interface (functional port only) but
    costs firmware/test-mode code [U] and runs at CPU speed; retention
    pause, if required, is an owner/test-spec input [U], added verbatim.
    """
    bits = ANCHORS["sram_bits"]
    rows = {}
    for ops in (6, 10, 14):
        rows[f"march_{ops}ops"] = {
            "mbist_ms_at_10MHz_1op_per_cycle_[S]":
                round(bits * ops / 1e7 * 1e3, 2),
            "cpu_march_ms_5cyc_per_op_10MHz_[S]":
                round(bits * ops * 5 / 1e7 * 1e3, 1),
            "cpu_march_ms_20cyc_per_op_10MHz_[S]":
                round(bits * ops * 20 / 1e7 * 1e3, 1)}
    return {"sram_bits_[M]": bits,
            "sram_pct_of_die_[M]": round(100 * ANCHORS["sram_mm2"]
                                         / ANCHORS["die_mm2"], 2),
            "rows": rows,
            "macro_test_interface": None,  # [U] OCD SRAM test mode undocumented
            "mbist_controller_area_kum2": None,  # [U]
            "retention_pause_ms": None}          # [U] test-spec input


# ------------------------------------------------------------------ POR ----
def holdup_charge(c_uf, dv_v):
    """Charge a board cap can deliver over an allowed droop: Q = C*dV [S]."""
    return _pos("c_uf", c_uf) * 1e-6 * _pos("dv_v", dv_v)  # coulombs


def save_time_ms(c_uf, dv_v, i_ma):
    return holdup_charge(c_uf, dv_v) / (_pos("i_ma", i_ma) * 1e-3) * 1e3


def required_cap_uf(i_ma, t_ms, dv_v, effective_frac=1.0):
    """Nominal board cap for a save budget; effective_frac derates it [P].

    effective_frac <1 models tolerance/temperature/DC-bias derating as an
    owner/board input -- no part is specified or claimed here.
    """
    _pos("effective_frac", effective_frac)
    if effective_frac > 1:
        raise Abstain("effective_frac must be <=1")
    c_eff = (_pos("i_ma", i_ma) * 1e-3) * (_pos("t_ms", t_ms) * 1e-3) \
        / _pos("dv_v", dv_v) * 1e6
    return {"effective_uf_[S]": round(c_eff, 1),
            "nominal_uf_at_effective_frac_[S]": round(c_eff / effective_frac, 1)}


def por_holdup_matrix():
    rows = {}
    for c in (47, 100, 220, 470, 1000):
        for dv in (0.2, 0.3, 0.5):
            rows[f"C{c}uF_dV{dv}V"] = {
                "charge_uc_[S]": round(holdup_charge(c, dv) * 1e6, 1),
                "save_ms_at_10mA_[S]": round(save_time_ms(c, dv, 10), 2),
                "save_ms_at_50mA_[S]": round(save_time_ms(c, dv, 50), 2)}
    derate = {}
    for frac in (1.0, 0.7, 0.5):
        derate[f"50mA_5ms_dV0.3_eff{frac}"] = required_cap_uf(50, 5, 0.3, frac)
    return {"matrix": rows, "derating_[P_scenarios]": derate}


def por_window_check(vnom_v, vmin_op_v, ripple_pp_v, err_v, hysteresis_v,
                     warn_minus_fall_v):
    """Feasibility of a POR threshold window from owner numbers [P form].

    Budget identity: the usable window (vnom - vmin_op) must absorb ripple,
    threshold error on both edges, hysteresis, and the warn->fall separation
    that buys D-24 save time. Returns the slack; negative = infeasible as
    stated, and the owner must move a term -- this code moves none.
    """
    for n, v in (("vnom_v", vnom_v), ("vmin_op_v", vmin_op_v),
                 ("ripple_pp_v", ripple_pp_v), ("err_v", err_v),
                 ("hysteresis_v", hysteresis_v),
                 ("warn_minus_fall_v", warn_minus_fall_v)):
        _pos(n, v, allow_zero=True)
    window = vnom_v - vmin_op_v
    consumed = ripple_pp_v + 2 * err_v + hysteresis_v + warn_minus_fall_v
    return {"window_v": round(window, 4), "consumed_v": round(consumed, 4),
            "slack_v": round(window - consumed, 4),
            "feasible_as_stated": window >= consumed}


def por_window_examples():
    """Synthetic [S] examples only -- vmin_op/ripple/err are still [U]."""
    return {
        "synth_A_vmin3.0_ripple25m_err25m_hyst75m_sep100m_[S]":
            por_window_check(3.3, 3.0, 0.025, 0.025, 0.075, 0.100),
        "synth_B_same_but_sep530m_470uF_class_[S]":
            por_window_check(3.3, 3.0, 0.025, 0.025, 0.075, 0.530),
        "synth_C_vmin2.7_ripple50m_err50m_hyst150m_sep530m_[S]":
            por_window_check(3.3, 2.7, 0.050, 0.050, 0.150, 0.530),
    }


def divider_leakage_error_mv(iq_ua, vth_v, leak_na, vnom_v=3.3):
    """Threshold error from tap leakage through divider Thevenin R [S form].

    R_total = vnom/Iq; tap ratio k=vth/vnom; R_th = R_total*k*(1-k);
    tap error = I_leak*R_th, referred to the rail by /k. Leakage itself
    (junction/gate/ESD at temperature) is [U] -- scenarios only.
    """
    _pos("iq_ua", iq_ua); _pos("vth_v", vth_v); _pos("leak_na", leak_na)
    if vth_v >= vnom_v:
        raise Abstain("vth_v must be < vnom_v for a passive divider")
    r_total = vnom_v / (iq_ua * 1e-6)
    k = vth_v / vnom_v
    r_th = r_total * k * (1 - k)
    return round(leak_na * 1e-9 * r_th / k * 1e3, 3)


def por_divider_matrix():
    rows = {}
    for iq in (1, 2, 5, 10):
        rows[f"iq_{iq}uA_[P]"] = {
            "r_total_ohm": round(3.3 / (iq * 1e-6)),
            "power_uw": round(3.3 * iq, 2),
            "leak_err_mv_at_vth2.7_leak10nA_[S]":
                divider_leakage_error_mv(iq, 2.7, 10),
            "leak_err_mv_at_vth2.7_leak100nA_[S]":
                divider_leakage_error_mv(iq, 2.7, 100),
            "leak_err_mv_at_vth2.7_leak1uA_[S]":
                divider_leakage_error_mv(iq, 2.7, 1000)}
    return rows


# ------------------------------------------------------- owner input forms --
# Exact inputs the owner must supply. "if_missing" is the abstention rule:
# the dependent row stays parametric/[U]; nothing is defaulted silently.
OWNER_INPUTS = {
    "SEC-T": [
        {"id": "SEC-T1", "input": "threat scope: board-access attacker in/out; "
         "invasive + side-channel in/out (explicit)", "unit": "enum",
         "unlocks": "option A/B/C/D admissibility",
         "if_missing": "no option can be ruled in or out"},
        {"id": "SEC-T2", "input": "option pick A/B/C/D; if B: hash in ROM vs "
         "eFuse and truncation length if eFuse", "unit": "enum+bits",
         "unlocks": "eFuse/ROM sizing, SEC-FIT, SEC-PROV",
         "if_missing": "all options stay priced, none designed"},
        {"id": "SEC-T3", "input": "signed-update cadence x service life "
         "(updates/yr, years) = rollback steps promised", "unit": "steps",
         "unlocks": "unary rollback bits; 256b vs 1024b eFuse class",
         "if_missing": "eFuse size undecidable (offline6 finding 2)"},
        {"id": "SEC-T4", "input": "trim-bit ceiling shared with SEC budget "
         "(max bits analog trim may claim)", "unit": "bits",
         "unlocks": "frontier row in sec_frontier",
         "if_missing": "32b [P] placeholder only; C/B-128 break if trim>90b "
         "at 32 rollback steps (corrects offline6 '>58b' slip: 58b was the "
         "spare at trim=32, not the break-even)"},
        {"id": "SEC-T5", "input": "key-rotation policy: slots reserved (1/2), "
         "per-batch vs fleet-wide key, compromise response",
         "unit": "enum+slots", "unlocks": "ROM (1 slot/mask) vs eFuse slots",
         "if_missing": "rotation assumed impossible; state it or reserve it"},
        {"id": "SEC-T6", "input": "provisioning site + who holds signing/"
         "device keys (factory, test house, in-house HSM)", "unit": "enum",
         "unlocks": "SEC-PROV ordering, cloning-risk acceptance for C",
         "if_missing": "lifecycle drill cannot be written"},
        {"id": "SEC-T7", "input": "boot-time budget for hash+verify",
         "unit": "ms", "unlocks": "SEC-FIT acceptance (14.7-147ms [S] band)",
         "if_missing": "latency measured later has no pass/fail"},
    ],
    "DFT-SCOPE": [
        {"id": "DFT-1", "input": "scope pick: none-waiver / scan / scan+MBIST "
         "/ +analog mux / LBIST", "unit": "enum",
         "unlocks": "RTL/netlist change set before freeze",
         "if_missing": "freeze prices DFT blind (31-124 kum2 [E] band)"},
        {"id": "DFT-2", "input": "sort-time budget per die and tester clock",
         "unit": "s/die, MHz", "unlocks": "chain count + pattern budget",
         "if_missing": "shift time swings >100x across [S] scenarios"},
        {"id": "DFT-3", "input": "dedicated DFT pin budget", "unit": "pins",
         "unlocks": "max chains (2/chain+2 shared [P model])",
         "if_missing": "chain count capped by unknown pad ring [U]"},
        {"id": "DFT-4", "input": "coverage target + who sets it (customer/"
         "internal/waiver)", "unit": "% or waiver",
         "unlocks": "ATPG pattern count; acceptance for M2",
         "if_missing": "coverage stays null; no % claimable"},
        {"id": "DFT-5", "input": "SRAM macro test-interface documentation "
         "(foundry/OCD doc or written absence)", "unit": "document",
         "unlocks": "MBIST vs CPU-March fallback choice",
         "if_missing": "MBIST row BLOCKED; 28.6% of die functional-only"},
        {"id": "DFT-6", "input": "analog observable list + leakage limit into "
         "sense path", "unit": "list, nA", "unlocks": "analog mux scope",
         "if_missing": "mux matrix only, no sizing (leakage [U])"},
        {"id": "DFT-7", "input": "retention/pause test requirement for SRAM",
         "unit": "ms or none", "unlocks": "MBIST/CPU-March total test time",
         "if_missing": "test time quoted without retention term"},
    ],
    "POR": [
        {"id": "POR-1", "input": "vmin_op: lowest rail voltage at which "
         "logic/analog must still work", "unit": "V",
         "unlocks": "threshold window (por_window_check)",
         "if_missing": "no threshold number is derivable"},
        {"id": "POR-2", "input": "PSU/LDO ripple_pp at POR sense point + "
         "bypass register (D-31)", "unit": "mVpp",
         "unlocks": "hysteresis floor > ripple + 2*err",
         "if_missing": "hysteresis stays an inequality"},
        {"id": "POR-3", "input": "D-24 save budget: current x time, and "
         "accept-loss yes/no", "unit": "mA, ms, bool",
         "unlocks": "warn-fall separation + board cap class",
         "if_missing": "833uF-class surprise stays hidden in board BOM"},
        {"id": "POR-4", "input": "board cap ceiling (max uF / size / cost the "
         "board accepts) + derating assumption", "unit": "uF, frac",
         "unlocks": "separation feasible or save budget must shrink",
         "if_missing": "cap options unpriced against board"},
        {"id": "POR-5", "input": "POR Iq budget (always-on current)",
         "unit": "uA", "unlocks": "divider R_total + leakage-error row",
         "if_missing": "1-10uA [P] band; area/noise untraded"},
        {"id": "POR-6", "input": "bias_valid voltage + RTC-rail supervision "
         "scope (supervised or not)", "unit": "V, bool",
         "unlocks": "por_n release contract across IP",
         "if_missing": "interface freeze only, sequencing [P]"},
        {"id": "POR-7", "input": "threshold programmability: fixed divider "
         "vs trim/register bits (bits charged to SEC-T4 budget)",
         "unit": "enum+bits",
         "unlocks": "whether threshold values may post-date freeze",
         "if_missing": "values must freeze with the divider"},
    ],
}

# ------------------------------------------------- bounded next proposals --
# All NOT APPROVED. Caps are ceilings; unspent expires; none is additive to
# the offline6 O6 caps it refines (stated per row). Live = ngspice/builds/
# synthesis; offline = paper/host only.
PROPOSALS = [
    {"id": "O7-SEC-DECIDE", "kind": "offline", "cap": "0 live; owner fills "
     "SEC-T1..T7 form (this package) + 1-page signed disposition",
     "approved": False, "prereq": "none",
     "unlocks": "SEC-T (14 descendants [M graph])",
     "stop": "any field blank -> that row stays [U], no default assumed",
     "acceptance": "every field enum/number or explicit waiver text"},
    {"id": "O7-EFUSE-ROM-PAPER", "kind": "offline", "cap": "0 live; 10 PDK/"
     "foundry inventory checks (eFuse 32x8+128x8, ROM macro classes, 5V "
     "program rail, program time/current, read disturb)",
     "approved": False, "prereq": "SEC-T2 shortlist (refines O6-EFUSE-PAPER, "
     "not additive)", "unlocks": "ROM vs eFuse area/program costing [M]",
     "stop": "PDK silent -> foundry-query list, no invented macro",
     "acceptance": "each check answered with doc ref or [U]+query"},
    {"id": "O7-SEC-FIT", "kind": "live-builds", "cap": "max 6 target builds + "
     "3 host suites (same ceiling as O6-SEC-FIT, not additive)",
     "approved": False, "prereq": "SEC-T2 + SEC-T7 boot budget",
     "unlocks": "parser+verify code/stack/cycles measured",
     "stop": "toolchain unavailable -> BLOCKED, no install",
     "acceptance": "code+stack vs 1666B/212B [M]; latency vs SEC-T7"},
    {"id": "O7-DFT-DECIDE", "kind": "offline", "cap": "0 live; owner fills "
     "DFT-1..DFT-7 form", "approved": False, "prereq": "none",
     "unlocks": "DFT-SCOPE pick or written functional-only waiver",
     "stop": "DFT-5 doc absent -> MBIST row stays BLOCKED",
     "acceptance": "scope enum + budgets or waiver text"},
    {"id": "O7-DFT-FEAS", "kind": "live-synthesis", "cap": "max 4 synth runs / "
     "120 min, no PnR, no ATPG install (same ceiling as O6-DFT-FEAS/M2)",
     "approved": False, "prereq": "DFT-1 shortlist incl. waiver option",
     "unlocks": "scan area/timing delta [E]->[M]; flop count [U]->[M]",
     "stop": "SRAM interface undocumented -> MBIST row BLOCKED, scan rows "
     "still reported", "acceptance": "delta vs 37030-cell/1.037mm2 [M] "
     "baseline; coverage still null without ATPG"},
    {"id": "O7-CPU-MARCH-PAPER", "kind": "offline", "cap": "0 live; 1 design "
     "note: CPU-driven March via functional SRAM port (test-mode entry, "
     "lock interaction with SEC-T, code size estimate [E])",
     "approved": False, "prereq": "DFT-5 outcome (only if no macro test mode)",
     "unlocks": "SRAM screening fallback without MBIST macro risk",
     "stop": "test-mode entry conflicts DFT lock -> requirement record only",
     "acceptance": "time table vs DFT-2 budget; lock ordering fenced"},
    {"id": "O7-POR-DECIDE", "kind": "offline", "cap": "0 live; owner fills "
     "POR-1..POR-7 form; window checker rerun on stated numbers",
     "approved": False, "prereq": "PSU/LDO + D-24 owners named",
     "unlocks": "POR thresholds derivable; board cap class priced",
     "stop": "window slack <0 -> owner moves a term; no silent relaxation",
     "acceptance": "por_window_check feasible_as_stated on owner numbers"},
    {"id": "O7-POR-SIM", "kind": "live-ngspice", "cap": "max 12 ngspice decks "
     "(divider+comparator threshold/hysteresis/Iq at tt/ss/ff x 2 supply "
     "points), 0 MC", "approved": False,
     "prereq": "O7-POR-DECIDE complete + POR-7 programmability pick",
     "unlocks": "threshold error err term [U]->measured; hysteresis check",
     "stop": "owner numbers incomplete -> do not spend; decks unspent expire",
     "acceptance": "err vs POR-2 inequality; Iq vs POR-5; no adoption claim"},
    {"id": "O7-LIFECYCLE-DRILL", "kind": "offline", "cap": "16 host/paper "
     "cases, test keys only, 0 RTL (same ceiling as O6, not additive)",
     "approved": False, "prereq": "SEC-T2/T6 + DFT-1 picks",
     "unlocks": "provisioning/DFT-lock ordering evidence",
     "stop": "case needs RTL -> requirement record only",
     "acceptance": "forbidden orderings fenced; FA path defined"},
]

FAILS_RETAINED = [
    "production security FAIL (CRC != authentication)",
    "fnoicor=1 FAIL", "20 mV FAIL", "REG C05 MC FAIL",
    "DRT not converged (259)", "AFE fit unproven", "CPA unknown",
    "coverage_pct null (no ATPG)", "die_slack_claim null",
]


def build_options():
    return {
        "label": "OFFLINE7_FREEZE_SEC_DECISION_PREP",
        "live_evals": 0, "approved": False, "freeze_signed": False,
        "anchors_[M_from_offline6]": ANCHORS,
        "sec_t": {
            "frontier_max_rollback_bits": sec_frontier(),
            "cadence_matrix_trim32_[P]": sec_cadence_matrix(),
            "rotation_slots_[P]": {
                "hash128_x2slots": rotation_slot_cost(128, 2),
                "hash160_x2slots": rotation_slot_cost(160, 2),
                "cmac128_x2slots": rotation_slot_cost(128, 2),
                # hybrid: slot1 hash in ROM (0 eFuse bits), slot2 reserve
                # hash128 in eFuse -- rotation without the 1024b class [P]
                "hybrid_rom_slot1_plus_efuse_hash128_slot2":
                    rotation_slot_cost(128, 1),
                "rom_pinned_slots_per_mask": 1},
            "rom_size_scenarios": rom_size_scenarios(),
            "fw_fit_[M_reserve_E_code]": {
                "ed25519_code_b_[E]": [3000, 6000],
                "imem_reserve_b_[M]": ANCHORS["fw_reserve_b"],
                "resident_verify_fits": False,
                "aes_cmac_code_b_[E]": [300, 600],
                "parser_code_b": None},
            "provisioning_options_[P]": [
                {"option": "A_integrity_only", "secret_location": "none",
                 "per_device_unique": False, "rotation": "n/a",
                 "residual": "production claim BLOCKED without waiver"},
                {"option": "B_rom_pinned_hash", "secret_location": "mask ROM",
                 "per_device_unique": False,
                 "rotation": "new mask only (1 slot/mask)",
                 "residual": "ROM bug/key compromise unpatchable in field"},
                {"option": "B_efuse_hash", "secret_location": "eFuse per lot/"
                 "device programming", "per_device_unique": "possible_[P]",
                 "rotation": "only if 2nd slot reserved up front (priced)",
                 "residual": "truncation policy [P/U]; 5V program rail [U]"},
                {"option": "C_cmac_key128", "secret_location": "eFuse, "
                 "factory-injected per device", "per_device_unique": True,
                 "rotation": "only if 2nd slot reserved; rekey = new slot",
                 "residual": "verify key = sign key; injection site = "
                 "cloning risk; key database custody [U]"},
                {"option": "D_external_se", "secret_location": "external SE",
                 "per_device_unique": True, "rotation": "SE-dependent_[U]",
                 "residual": "BOM [U]; bus snooping without secure channel"},
            ],
        },
        "dft_scope": {**dft_bundles(), "mbist": mbist_options()},
        "por": {
            "holdup": por_holdup_matrix(),
            "window_examples_[S]": por_window_examples(),
            "divider_[P_Iq_S_leak]": por_divider_matrix(),
            "hysteresis_floor_form_[P]": "deltaV > ripple_pp + 2*err_total",
            "threshold_values": None,  # [U] until POR-1..POR-7 supplied
        },
        "owner_inputs_exact": OWNER_INPUTS,
        "proposals_not_approved": PROPOSALS,
        "fails_retained": FAILS_RETAINED,
        "die_slack_claim": None,
    }


if __name__ == "__main__":
    import json
    from pathlib import Path
    out = Path(__file__).with_name("options.json")
    out.write_text(json.dumps(build_options(), indent=1) + "\n")
    print(f"wrote {out}")
