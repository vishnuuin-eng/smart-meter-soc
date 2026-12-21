#!/usr/bin/env python3
"""Offline6 freeze-blocker preparation arithmetic (SEC/DFT/POR/layout/IP/AEIC).

0 live/ngspice/MC/synthesis. Anchors are file-verified [M] from offline2/4/5
reports; every scenario input is labelled [E]/[P]/[S] in results and must not
be read as a spec, sizing, coverage, or adoption claim. B177/chop untouched.
"""
from __future__ import annotations
import importlib.util, math
from pathlib import Path

# [M] anchors (offline2-smart docs 1-2, offline4 POR, offline5 report/CURRENT_STATE)
ANCHORS = {
    "efuse_bits_32x8": 256, "efuse_area_mm2": 0.081,
    "fw_reserve_b": 1666, "stack_margin_b": 212, "fw_bytes": 14718,
    "logic_cells": 37030, "logic_mm2": 1.037, "sram_mm2": 3.109,
    "die_mm2": 3.3 * 3.3, "afe_keepout_mm2": 0.33,
    "imem_kb": 16, "dmem_kb": 4, "overlay_count": 13,
    "vref_v": 1.216, "avdd_nom_v": 3.3,
}

class Abstain(ValueError):
    pass

def _pos(name, v, allow_zero=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise Abstain(f"{name} nonfinite/bool: {v!r}")
    if v < 0 or (v == 0 and not allow_zero):
        raise Abstain(f"{name} must be >0: {v}")
    return float(v)

# --- SEC: eFuse bit budget -------------------------------------------------
# eFuse/OTP bits program one way, so a monotonic anti-rollback counter that
# must never decrease is unary/thermometer coded: N permitted version steps
# cost N bits. A binary counter would require clearing bits. [E mechanism]
def efuse_budget(fields: dict, capacity_bits=256):
    for k, v in fields.items():
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise Abstain(f"field {k} must be int>=0 bits, got {v!r}")
    total = sum(fields.values())
    return {"fields_bits_[P_scenario]": dict(fields), "total_bits": total,
            "capacity_bits_[M]": capacity_bits,
            "remaining_bits": capacity_bits - total,
            "fits": total <= capacity_bits}

def rollback_years(unary_bits, updates_per_year):
    return _pos("unary_bits", unary_bits) / _pos("updates_per_year", updates_per_year)

def sec_scenarios():
    # trim_reserve=32b is a [P] placeholder only: sigma_Vref is [U], trim
    # range/step unsized (offline2 doc1). Device identity excluded (NOR/SE).
    base = {"lifecycle": 4, "lock": 2, "trim_reserve_[P]": 32}
    scen = {
        "A_integrity_only_no_efuse": {},
        "B_rom_pinned_hash_rollback32": {"rollback_unary": 32, **base},
        "B_efuse_hash128_rollback32": {"pubkey_hash_trunc128_[P]": 128,
                                        "rollback_unary": 32, **base},
        "B_efuse_hash160_rollback32": {"pubkey_hash_trunc160_[P]": 160,
                                        "rollback_unary": 32, **base},
        "B_efuse_hash256_rollback32": {"pubkey_hash_full256": 256,
                                        "rollback_unary": 32, **base},
        "C_cmac_key128_rollback32": {"device_key128": 128,
                                      "rollback_unary": 32, **base},
        "C_cmac_key128_monthly_10y": {"device_key128": 128,
                                       "rollback_unary": 120, **base},
        "B_rom_pinned_monthly_10y": {"rollback_unary": 120, **base},
        "D_external_se_rollback32": {"rollback_unary": 32, **base},
    }
    return {k: efuse_budget(v) for k, v in scen.items()}

def fw_fit():
    r, s = ANCHORS["fw_reserve_b"], ANCHORS["stack_margin_b"]
    def row(lo, hi):  # [E] ranges from offline2 doc2 / C6
        return {"code_b_[E]": [lo, hi], "reserve_b_[M]": r,
                "margin_b_at_lo": r - lo, "margin_b_at_hi": r - hi,
                "fits_reserve_at_hi": hi <= r}
    return {
        "ed25519_verify": {**row(3000, 6000),
                           "stack_b_[E]": [1000, 2000], "stack_margin_b_[M]": s,
                           "stack_deficit_b": [1000 - s, 2000 - s]},
        "aes_cmac_interim": row(300, 600),
        "overlay_sig_nor_b_[E_80Bx13]": 80 * ANCHORS["overlay_count"],
        "note": "overlay sig bytes live in NOR slots, not imem reserve; "
                "OVL2 parser/format code size is [U] and eats the CMAC margin",
    }

def hash_time_ms(n_bytes, cycles_per_byte, clock_mhz=10.0):
    """[S] parametric only; cycles/byte unmeasured until S1, 10MHz from S1 text."""
    return (_pos("n_bytes", n_bytes) * _pos("cycles_per_byte", cycles_per_byte)
            / (_pos("clock_mhz", clock_mhz) * 1e6) * 1e3)

# --- DFT: scan / MBIST parametrics -----------------------------------------
def scan_scenarios():
    logic, die = ANCHORS["logic_mm2"], ANCHORS["die_mm2"]
    overhead = {}
    for pct in (0, 3, 5, 8, 12):  # [E] scenario band, not booked (M2 measures)
        a = logic * pct / 100.0
        overhead[f"scan_overhead_{pct}pct_logic_[E]"] = {
            "adder_mm2": round(a, 5), "adder_kum2": round(a * 1000, 2),
            "pct_of_die": round(100 * a / die, 3)}
    chains = {}
    for frac in (0.05, 0.10, 0.15):  # flop fraction [U]; scenario only
        flops = round(ANCHORS["logic_cells"] * frac)
        for n_chains in (1, 4, 8):
            length = math.ceil(flops / n_chains)
            # [S] shift time: patterns*(length+1) cycles at stated freq
            chains[f"flops{frac}_chains{n_chains}"] = {
                "flops_[S]": flops, "chain_len": length,
                "shift_s_5000pat_10MHz_[S]": round(5000 * (length + 1) / 1e7, 4),
                "shift_s_20000pat_1MHz_[S]": round(20000 * (length + 1) / 1e6, 3)}
    return {"overhead": overhead, "chains": chains,
            "coverage_pct": None,
            "coverage_note": "[U] no ATPG tool run; no coverage % claimed"}

def mbist_scenarios():
    bits = (ANCHORS["imem_kb"] + ANCHORS["dmem_kb"]) * 1024 * 8  # [M] sizes
    out = {"sram_bits_[M]": bits, "sram_mm2_[M]": ANCHORS["sram_mm2"],
           "sram_pct_of_die": round(100 * ANCHORS["sram_mm2"] / ANCHORS["die_mm2"], 2)}
    for ops in (6, 10, 14):  # March-class ops/bit [S/P], 1 op/cycle [S]
        out[f"march_{ops}ops_per_bit"] = {
            "cycles_[S]": bits * ops,
            "ms_at_10MHz_[S]": round(bits * ops / 1e7 * 1e3, 2)}
    out["macro_test_interface"] = "[U] OCD SRAM test pins/mode undocumented (M2 stop rule)"
    return out

# --- POR: window / divider / holdup parametrics -----------------------------
def por_scenarios():
    divider = {}
    for iq_ua in (1, 2, 5, 10):  # [P] Iq scenarios at AVDD nom [M]
        r = ANCHORS["avdd_nom_v"] / (iq_ua * 1e-6)
        divider[f"iq_{iq_ua}uA_[P]"] = {"r_total_ohm": round(r),
                                        "power_uw": round(ANCHORS["avdd_nom_v"] * iq_ua, 2)}
    # [S] illustrative Vth=2.7V only to expose Vos gain; NOT a threshold spec.
    gain = 2.7 / ANCHORS["vref_v"]
    vos = {f"vos_{mv}mV_[S]": {"vth_err_mv": round(gain * mv, 2)}
           for mv in (1, 3, 5)}
    hyst = {}
    for ripple_mv in (10, 25, 50):       # ripple [U] until PSU/LDO decision
        for err_mv in (10, 25, 50):      # total threshold err [U]
            hyst[f"ripple{ripple_mv}_err{err_mv}"] = {
                "min_hysteresis_mv_[P_inequality]": ripple_mv + 2 * err_mv}
    holdup = {}
    for i_ma in (10, 50):
        for t_ms in (1, 5, 20):
            for dv in (0.3,):
                c_uf = (i_ma * 1e-3) * (t_ms * 1e-3) / dv * 1e6
                holdup[f"I{i_ma}mA_t{t_ms}ms_dV{dv}V"] = {"c_hold_uf_[S]": round(c_uf, 1)}
    warn_sep = {}
    for c_uf in (10, 47, 100, 470):
        # required Vwarn-Vfall separation so save finishes before fall [E form]
        warn_sep[f"C{c_uf}uF_I50mA_t5ms"] = {
            "min_warn_minus_fall_v_[S]": round(0.050 * 0.005 / (c_uf * 1e-6), 3)}
    return {"divider": divider, "vos_gain_at_synth_vth2p7_[S]": round(gain, 3),
            "vos_err": vos, "hysteresis_floor": hyst, "holdup_cap": holdup,
            "warn_separation": warn_sep,
            "owner_numbers_still_[U]": ["vmin_op", "ripple_pp", "bias_valid_v",
                "d24_save_time_and_current", "iq_budget", "rtc_rail_supervision"]}

# --- Layout adder ledger ------------------------------------------------------
def area_ledger():
    logic, die = ANCHORS["logic_mm2"], ANCHORS["die_mm2"]
    efuse_k = ANCHORS["efuse_area_mm2"] * 1000
    scan5_k = logic * 0.05 * 1000
    scen = {
        "A_no_efuse_dft_none_[waiver]": 0.0,
        "C_or_B_efuse_only": efuse_k,
        "efuse_plus_scan5pct_[E]": efuse_k + scan5_k,
        "efuse_scan5_por_ldo_rtc_10k_each_[P_placeholder]":
            efuse_k + scan5_k + 30.0,
        "efuse128x8_class_plus_scan5_[E]": 170.0 + scan5_k,
    }
    out = {k: {"adder_kum2": round(v, 2),
               "pct_of_logic": round(100 * v / (logic * 1000), 2),
               "pct_of_die": round(100 * v / (die * 1000), 3)}
           for k, v in scen.items()}
    out["excluded_[U]_not_zero"] = ["ROM macro (B)", "MBIST controller",
        "analog test mux routing in AFE strip", "POR/LDO/RTC real area",
        "5V eFuse program rail/ESD domain", "pad/package changes"]
    out["efuse_pct_of_afe_keepout_if_inside"] = round(
        100 * ANCHORS["efuse_area_mm2"] / ANCHORS["afe_keepout_mm2"], 1)
    out["die_slack_claim"] = None  # pads/ring/routing remainder is [U]
    return out

# --- Backlog graph leverage (import offline5 graph, no copy drift) ----------
def graph_leverage():
    p = Path(__file__).resolve().parent.parent / \
        "continuous-offline5-aeic-smart" / "backlog.py"
    spec = importlib.util.spec_from_file_location("offline5_backlog", p)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    adj = {n: [] for n in mod.NODES}
    for a, b in mod.EDGES:
        adj[a].append(b)
    def descendants(n):
        seen, stack = set(), list(adj[n])
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x); stack.extend(adj[x])
        return sorted(seen)
    blockers = mod.freeze_blockers()
    return {"freeze_blockers_[M_graph]": blockers,
            "descendant_count": {n: len(descendants(n)) for n in mod.NODES},
            "blocker_descendants": {n: descendants(n) for n in blockers},
            "graph_errors": mod.validate_graph()}

PROPOSALS = [  # all NOT APPROVED; caps carried/refined, unspent expires
    {"id": "O6-SEC-FIT (=S1)", "cap": "6 target builds + 3 host suites",
     "approved": False, "unlocks": "SEC-FIT -> SEC-BOOT format choice",
     "prereq": "SEC-T option shortlist (Ed25519 vs CMAC vs SE)",
     "stop": "toolchain unavailable -> BLOCKED, no install"},
    {"id": "O6-EFUSE-PAPER (=S2)", "cap": "8 PDK inventory checks, 0 decks",
     "approved": False, "unlocks": "SEC-T B/C costing, 5V program question",
     "prereq": "none (paper)", "stop": "PDK silent -> foundry-query list"},
    {"id": "O6-DFT-FEAS (=M2)", "cap": "4 synth runs / 120 min, no PnR/ATPG install",
     "approved": False, "unlocks": "DFT-SCOPE area/timing delta [M from runs]",
     "prereq": "owner DFT shortlist incl. functional-only waiver option",
     "stop": "SRAM test interface undocumented -> MBIST row BLOCKED"},
    {"id": "O6-POR-NUMBERS", "cap": "0 live; owner input sheet + 12 host state cases",
     "approved": False, "unlocks": "POR freeze numbers (inequalities -> values)",
     "prereq": "PSU/LDO + D-24 save budget inputs",
     "stop": "any input [U] -> row stays parametric, no invented spec"},
    {"id": "O6-LIFECYCLE-DRILL", "cap": "16 host/paper cases, 0 RTL, test keys only",
     "approved": False, "unlocks": "SEC-PROV ordering + DFT-lock sequence",
     "prereq": "SEC-T + DFT-SCOPE picks",
     "stop": "case needs RTL -> requirement record only"},
    {"id": "O6-ANALOG-TEST-MUX", "cap": "0 live; 1 mux/observable matrix + leakage budget sheet",
     "approved": False, "unlocks": "DFT analog row + trim observable list",
     "prereq": "trim candidate priority (offline2) + AFE strip owner",
     "stop": "leakage limit [U] -> matrix only, no mux sizing"},
]

def build_results():
    return {
        "label": "OFFLINE6_FREEZE_PREP", "live_evals": 0, "approved": False,
        "anchors_[M]": ANCHORS,
        "sec_efuse_scenarios": sec_scenarios(),
        "rollback_unary_years": {
            "32b_monthly": round(rollback_years(32, 12), 2),
            "32b_quarterly": round(rollback_years(32, 4), 2),
            "120b_monthly": round(rollback_years(120, 12), 2)},
        "sec_fw_fit": fw_fit(),
        "hash_time_ms_[S]": {f"{c}cyc_per_B_fw14718_10MHz":
                              round(hash_time_ms(ANCHORS["fw_bytes"], c), 2)
                              for c in (10, 30, 100)},
        "dft_scan": scan_scenarios(), "dft_mbist": mbist_scenarios(),
        "por": por_scenarios(), "area_ledger": area_ledger(),
        "graph": graph_leverage(), "proposals_not_approved": PROPOSALS,
        "fails_retained": ["production security FAIL (CRC!=auth)",
            "fnoicor=1 FAIL", "20mV FAIL", "REG C05 MC FAIL",
            "DRT not converged 259", "AFE fit unproven", "CPA unknown"],
    }

if __name__ == "__main__":
    import json
    print(json.dumps(build_results(), indent=1))
