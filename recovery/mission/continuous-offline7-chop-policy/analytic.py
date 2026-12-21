#!/usr/bin/env python3
"""Offline analytic only. NO ngspice/live/MC. Synthetic-labelled checks.

Recorded inputs [M] from continuous-branch-chop-exec/REPORT.md + decks/logs,
and [D-raw] excursions recomputed offline from existing .raw files
(out/n1/nb_cascn only; nd nodes were not saved). Estimates [E] labelled.
"""
import json, math

# --- recorded [M] ---
FLICKER_ND = {"f0": 4.80, "f1": 16.21}          # uVrms, C05 tt
EW_NV = {"f0": 13.22, "f1": 13.70}              # nV/sqrtHz
PSD_SHARE_F1 = {"input": 0.5421, "fold": 0.3439, "mirror_src_m1": 0.1140,
                "mirror_src_m2": 0.0398}        # method1 / method2(area x4)
NONFLICKER_ND = 3.25                            # uVrms [E, prior proposal]
ND_BUDGET = 7.99                                # uVrms for 85 dB @201mVpk [D]
CHOP_COLD_PAIRAVG = {20: 5411.1, 100: 4953.6, 300: 3872.9}   # uV [M]
CHOP_TT_PAIRAVG = {20: 0.2, 100: 20.1, 300: 100.9}            # uV [M]
COV_COLD = {0: 4953.6, 2: 4948.5, 5: 4662.7}   # fF -> uV pair-avg [M]
NOCHOP = {"typical": 9.8, "cold": 432.5, "hot": 10.1}         # legacy dxmax uV [M]
RIPPLE_MAX_MVPK = 1.916                         # fs/4 cold [M]
NB_V = {"typical": 1.458201, "cold": 1.791067, "ss": 1.6834, "ff": 1.2332,
        "hot": 1.0739}                          # nb_cascn OP [M log / D-raw]
# post-swap excursion, 500 ns window, mV rel. pre-swap mean [D-raw]
SWAP_EXCURSION_MV = {
    "cold":    {"out": (-46.6, 5.4), "n1": (-37.4, 5.3), "nb": (-23.4, 36.7)},
    "typical": {"out": (-0.1, 0.1), "n1": (-0.1, 0.2), "nb": (-0.4, 0.1)},
    "ss":      {"out": (-0.1, 0.1), "n1": (-0.1, 0.2), "nb": (-0.4, 0.1)},
    "ff":      {"out": (-0.1, 0.2), "n1": (-0.1, 0.2), "nb": (-0.4, 0.1)},
    "hot":     {"out": (-0.1, 0.2), "n1": (-0.1, 0.2), "nb": (-0.4, 0.1)},
    "nochop_cold": {"out": (0.0, 0.0), "n1": (0.0, 0.0), "nb": (0.0, 0.0)},
}

def sndr_db(vpk_mv, nd_uv):
    return 20 * math.log10(vpk_mv / math.sqrt(2) * 1000.0 / nd_uv)

def rss(*xs):
    return math.sqrt(sum(x * x for x in xs))

def total_nd(flicker_uv, nonflicker_uv=NONFLICKER_ND):
    return rss(flicker_uv, nonflicker_uv)

def chop_residual_nd(mirror_share, harmonic_uv=0.34):
    """[E] unmodulated mirror flicker + harmonic-folding residual (fs/2)."""
    return FLICKER_ND["f1"] * math.sqrt(mirror_share), harmonic_uv

def breakeven_multiplier():
    """Flicker-ND multiplier vs f0 at which 85 dB @201 mVpk just passes."""
    return math.sqrt(ND_BUDGET**2 - NONFLICKER_ND**2) / FLICKER_ND["f0"]

def pair_avg_dilution(swap_err_uv, nonswap_err_uv, cycles_per_swap):
    """[D] mean |err| if one swap cycle in N carries swap_err."""
    return (abs(swap_err_uv) + (cycles_per_swap - 1) * abs(nonswap_err_uv)) / cycles_per_swap

def injection_bound_uv(dq_fc, cf_pf=4.0):
    return dq_fc / cf_pf * 1000.0  # 1 fC / 4 pF = 250 uV

# --- policy-c bounded live proposal (NOT run; owner approval required) ---
PROPOSAL_C = {
    "policy": "c_foundry_model_validation",
    "status": "PROPOSAL_ONLY_NOT_APPROVED_NOT_RUN",
    "caps": {"ngspice_noise_decks": 50, "behavioural": 8,
             "contingency_inside_cap": 6, "wall_h": 3},
    "phases": [
        {"id": "C0", "ngspice": 0, "behavioural": 0,
         "work": "foundry query pack (fnoicor percentile/lots/geometry/bias/temp qualification, as-extracted mean-vs-median, NOIA n/p identity, test-structure data)"},
        {"id": "C1", "ngspice": 18, "behavioural": 0,
         "work": "C05 OTA noise f0/f1 x {tt,ss,ff} x {-40,27,125}C (2x3x3): is f1/f0 ND ratio a uniform multiplier across PVT?"},
        {"id": "C2", "ngspice": 16, "behavioural": 0,
         "work": "const-W/L area x4 {input,fold,mirror_src,mirror_casc} x f0/f1 x {tt,cold}: share stability vs corner/setting (tt f1 rows exist [M], rerun only if deck freeze requires identical extraction)"},
        {"id": "C3", "ngspice": 10, "behavioural": 0,
         "work": "isolated-device flicker decks nfet/pfet_03v3: area {x1,x4} x bias {0.5x,1x} f1 + f0 ref (2x2x2+2): NOIA area/bias scaling-law consistency"},
        {"id": "C4", "ngspice": 0, "behavioural": 8,
         "work": "SYNTHETIC sensitivity: SNDR vs assumed flicker multiplier k in {1.0,1.25,1.52,1.75,2.0,2.5,3.0,3.37} @201mV (breakeven k*=1.52)"},
        {"id": "contingency", "ngspice": 6, "behavioural": 0,
         "work": "infra/extraction rerun ONLY, ledger-disclosed; no new grid points, no topology change"},
    ],
    "stops": [
        "C0 answer defines fnoicor=1 percentile <= breakeven-equivalent (k<=1.52 ND) -> stop C1-C3, policy (a) evidence-closed",
        "C0 answer defines fnoicor=1 as required design corner (k~3.37) -> stop, policy (b) or spec disposition is owner's",
        "C1 f1/f0 ratio spread >10% across PVT or C2 share shift >10pt -> stop, model not a uniform corner; auditor review before more spend",
        "any headline C05 number contradicted -> stop and report",
        "cap/wall reached -> stop, partial report; unspent expires, no carry-over",
    ],
    "acceptance": [
        "evidence product only: fnoicor semantics + ratio/share stability table; this proposal CANNOT by itself close f1 SNDR or convert fnoicor to yield",
        "dual-report f0/f1; 20mV FAIL retained; adoption/freeze/RTL HOLD unchanged",
        "independent verification recomputes ND/ratio from raw, 0 extra decks",
    ],
}
# contingent policy-(b) discriminating matrix, NOT part of policy-c cap
CHOP_DISCRIMINATING = {
    "status": "CONTINGENT_ON_POLICY_B_OWNER_APPROVAL_NOT_RUN",
    "cap_ngspice": 48,
    "rows": [
        ["ablation: gate-swap only / nd-swap only / both, cold+tt", 6],
        ["break-before-make dead time {0,5,20,50}ns cold (+tt ref)", 5],
        ["swap placement: dead-time start/mid/end + phi1-mid, cold", 4],
        ["nb ideal voltage source {1.458,1.683,1.791}V cold + nb decoupling cap {1,10}pF cold", 5],
        ["corner decomposition: ss{-40,0,27}C x Vdd{3.0,3.3} + tt-40C, ron100", 7],
        ["ron {100,300,1000,3000} cold+tt (window, not minimum)", 8],
        ["clock ramp {0.2,2,10}ns + vt {0.5,1.65} cold (overlap test)", 5],
        ["differential Cov mismatch {0,1,2}fF + gate-node Cov cold/tt", 4],
        ["controls: no-chop cold, candB-hot gain-collapse, F5-hot", 3],
        ["contingency infra/extraction only", 1],
    ],
}

def main():
    m1, harm = chop_residual_nd(PSD_SHARE_F1["mirror_src_m1"])
    m2, _ = chop_residual_nd(PSD_SHARE_F1["mirror_src_m2"])
    out = {
        "label": "offline analytic; recorded [M] inputs, [E] projections, synthetic sensitivity labelled",
        "sndr_201mv_db": {
            "f0_bare": sndr_db(201, total_nd(FLICKER_ND["f0"])),
            "f1_bare": sndr_db(201, total_nd(FLICKER_ND["f1"])),
            "f1_chop_mirror_m1": sndr_db(201, rss(m1, harm, NONFLICKER_ND)),
            "f1_chop_mirror_m2": sndr_db(201, rss(m2, harm, NONFLICKER_ND)),
        },
        "sndr_20mv_db": {"f0_bare": sndr_db(20, total_nd(FLICKER_ND["f0"])),
                         "f1_bare": sndr_db(20, total_nd(FLICKER_ND["f1"]))},
        "mirror_residual_nd_uv": {"method1_11.40pct": m1, "method2_3.98pct": m2},
        "breakeven_flicker_multiplier_vs_f0": breakeven_multiplier(),
        "f1_f0_nd_ratio": FLICKER_ND["f1"] / FLICKER_ND["f0"],
        "cold_ron_trend_ratio_300_over_20": CHOP_COLD_PAIRAVG[300] / CHOP_COLD_PAIRAVG[20],
        "tt_ron_trend_ratio_300_over_20_uv": [CHOP_TT_PAIRAVG[20], CHOP_TT_PAIRAVG[300]],
        "cov5_cold_change_pct": 100 * (COV_COLD[5] / COV_COLD[0] - 1),
        "cold_gate_multiple": {str(k): v / 500.0 for k, v in CHOP_COLD_PAIRAVG.items()},
        "dilution_fs4_uv": pair_avg_dilution(-4000, -440, 2),
        "injection_bound_uv_per_fc": injection_bound_uv(1.0),
        "swap_excursion_mv_D_from_existing_raw": SWAP_EXCURSION_MV,
        "proposal_c_cap_check": sum(p["ngspice"] for p in PROPOSAL_C["phases"]),
        "chop_discriminating_cap_check": sum(r[1] for r in CHOP_DISCRIMINATING["rows"]),
    }
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
