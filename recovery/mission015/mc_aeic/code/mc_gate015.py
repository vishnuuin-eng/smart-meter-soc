#!/usr/bin/env python3
"""MISSION015 workstream C: MC precondition verification + exact MC plan.

State inherited (Mission014, heads smart dbf1ea4 / AEIC 5f11705 per task):
best chopper point branch w0.6 swing0-1.6V, input TG2/2 edge30/gap2:
  tt27 -53.23, ff125 -265.01, ss125 -75.55, ssm40 +241.14 PASS,
  ffm40 +793.24 uV FAIL (gate |D|<=500).
MC precondition (014 protocol, unchanged): nominal mismatch-off
|D| <= 350uV (=500-150 margin) at ALL 5 corners before any MC deck.
ffm40 793.24 > 350 (and >500) => precondition NOT met => n=30 MC
must NOT run. This module verifies that gate, and pre-registers the
exact deck list / draw IDs / statistics so the run, when unblocked,
needs no new decisions. It runs ZERO simulations.

Seed honesty (014/D-08, unchanged): GF180 agauss mismatch is parse-time;
draw IDs are pre-registered identifiers, NOT reproducible RNG seeds.
Distribution is reproducible, individual draws are not. One fresh
ngspice process per draw; sw_stat_mismatch=1, sw_stat_global=0
explicit after design include; par=m audited on base decks.
"""
import hashlib, math, re
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REC = HERE.parents[1]
M014_CHOP = REC / "mission014" / "chopper"
GATE_UV = 500.0
PRECOND_LIMIT_UV = 350.0     # gate - 150uV margin (014, unchanged)
N_PER_CORNER = 30

# corner: (base deck in mission014/chopper/decks, lib, temp_C, vdd_V,
#          nominal D uV [014 measured], fold plateau V [014, mid sample])
CORNERS = {
    "tt27":  ("cand_tt27_s16w06_in22.spice",  "typical", 27,   3.3, -53.23, 0.303),
    "ff125": ("cand_ff125_s16w06_in22.spice", "ff",      125,  3.6, -265.01, 0.364),
    "ss125": ("cand_ss125_s16w06_in22.spice", "ss",      125,  3.0, -75.55, 0.191),
    "ssm40": ("cand_ssm40_s16w06_in22.spice", "ss",      -40,  3.0, 241.14, 0.121),
    "ffm40": ("cand_ffm40_s16w06_in22.spice", "ff",      -40,  3.6, 793.24, 0.328),
}
# Primary re-ranked vs 014 (was ssm40 when it was 3050uV): ffm40 is now
# the worst nominal (793, sole precondition failure); ssm40 secondary
# (fold-starved 0.121V, w0.6 near-minimum geometry => mismatch risk
# unmeasured). Order matters only after precondition passes.
PRIMARY, SECONDARY = "ffm40", "ssm40"


def precondition(nominal_by_corner, limit_uV=PRECOND_LIMIT_UV):
    """Hard gate BEFORE spending MC decks. Missing corner = FAIL.
    Boundary inclusive: |D| == limit passes (014 semantics)."""
    detail, allowed = {}, True
    for corner, d in nominal_by_corner.items():
        ok = d is not None and abs(d) <= limit_uV
        detail[corner] = {
            "D_nominal_uV": d,
            "abs_D_uV": (round(abs(d), 2) if d is not None else None),
            "margin_to_gate_uV": (round(GATE_UV - abs(d), 2)
                                  if d is not None else None),
            "margin_to_precond_limit_uV": (round(limit_uV - abs(d), 2)
                                           if d is not None else None),
            # sigma budget if MC mean ~= nominal: |mean|+3sigma<=500
            "sigma_budget_uV_if_mean_eq_nominal": (
                round((GATE_UV - abs(d)) / 3, 2) if d is not None else None),
            "precondition_pass": bool(ok)}
        allowed = allowed and ok
    return allowed, detail


def audit_deck(text):
    mos = [l for l in text.splitlines() if re.match(r"X\w+ .*fet_03v3", l)]
    bad = []
    for l in mos:
        m = re.search(r"\bm=([\d.]+)", l); p = re.search(r"\bpar=([\d.]+)", l)
        if not m or not p or float(m.group(1)) != float(p.group(1)):
            bad.append(l.strip())
    return {
        "mos_instances": len(mos),
        "par_eq_m_violations": bad, "par_eq_m_ok": not bad,
        "ideal_switches": re.findall(r"(?m)^(S\w+) .*sw(?:mod|chop)", text),
        "sw_stat_lines": re.findall(r"(?m)^\.param (sw_stat_\w+=\d+)", text),
        "lib_corner": (re.search(r"(?m)^\.lib \S+ (\w+)", text)
                       or [None, None])[1],
        "temp_C": float(re.search(r"\.options temp=([-\d.]+)", text).group(1)),
        "vdd_V": float(re.search(r"(?m)^Vdd vdd 0 ([\d.]+)", text).group(1)),
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
    }


def make_mc_deck(base_text, name, draw_id, raw_path):
    """Mismatch-only transform (014 make_mc_deck semantics, re-verified
    on 014 w0.6 base decks in tests; not executed here)."""
    t = re.sub(r"(?m)^\S+$", name, base_text, count=1)
    assert ".param sw_stat" not in t, "base deck already sets sw_stat"
    t = t.replace(
        ".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n",
        ".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
        ".param sw_stat_mismatch=1\n.param sw_stat_global=0\n", 1)
    assert ".param sw_stat_mismatch=1" in t
    assert "* seed_id=None mismatch=0" in t
    t = t.replace("* seed_id=None mismatch=0",
                  f"* draw_id={draw_id} mismatch=1 (agauss parse-time; "
                  f"draw_id is identifier, not reproducible RNG seed)", 1)
    t = re.sub(r"write \S+\.raw", f"write {raw_path}", t)
    return t


def deck_list():
    """Exact pre-registered deck list: primary ffm40 n=30, then
    secondary ssm40 n=30 (only after primary completes + precondition
    still holds on the as-run base decks). Filenames/draw IDs fixed."""
    out = []
    for order, corner in enumerate((PRIMARY, SECONDARY), start=1):
        base, lib, temp, vdd, dnom, fold = CORNERS[corner]
        for i in range(N_PER_CORNER):
            draw = f"MC015-{corner.upper()}-{i:03d}"
            out.append({
                "seq": len(out) + 1, "stage": order, "corner": corner,
                "draw_id": draw,
                "deck_file": f"mc015_{corner}_draw{i:03d}.spice",
                "raw_file": f"mc015_{corner}_draw{i:03d}.raw",
                "log_file": f"mc015_{corner}_draw{i:03d}.log",
                "base_deck": f"mission014/chopper/decks/{base}",
                "lib": lib, "temp_C": temp, "vdd_V": vdd,
                "nominal_D_uV_at_registration": dnom,
                "transform": "make_mc_deck: sw_stat_mismatch=1, "
                             "sw_stat_global=0 after design include; "
                             "title/draw_id/raw-path rewritten; "
                             "1 fresh ngspice process",
                "extraction": "014 chop_extract pair-mean D (identical "
                              "to 012/013/014), pair_avg + idd recorded",
            })
    return out


def stats_plan(n=N_PER_CORNER):
    """Pre-registered statistics. Acceptance unchanged from 014;
    CI/max-of-n factors below are for n=30 (df=29), computed from
    chi2/t quantiles (scipy check in run_all notes; values stated
    here so the plan is self-contained)."""
    return {
        "n_per_corner": n, "gate_uV": GATE_UV, "pooling": "none: per-corner verdicts",
        "acceptance_all_must_hold": [
            "n_valid >= 30 and n_invalid == 0 (aborted/failed decks "
            "counted, never dropped or silently replaced; replacement "
            "uses new draw ID MC015-<CORNER>-R01.. with reason logged, "
            "original stays in ledger)",
            "max|D| over n <= 500uV (max-of-n, no trimming/winsorizing)",
            "|mean| + 3*sigma_sample(n-1) <= 500uV",
            "nominal anchor at same corner |D_nom| <= 350uV "
            "(precondition, re-checked on as-run base deck)",
        ],
        "always_report": ["mean", "sigma_sample", "median", "p5", "p95",
                          "min", "max", "max_abs", "mean+-3sigma",
                          "mean CI95 (t, df=29)", "sigma CI95 (chi2, df=29)",
                          "yield k/n + Wilson CI95", "n_invalid",
                          "shift of each draw vs nominal"],
        "n30_factors": {
            "mean_ci95_halfwidth": "2.045*sigma/sqrt(30) = 0.373*sigma",
            "sigma_ci95": "[0.796*sigma_hat, 1.344*sigma_hat] "
                          "(chi2 df29: 16.047 / 45.722)",
            "sigma_ci_implication": "even if |mean|+3*sigma_hat just "
                "passes, true sigma may be 1.34x larger: report "
                "|mean|+3*sigma_ci95_upper as sensitivity, not as "
                "retroactive acceptance change",
            "max_of_n": "for normal draws E[max of 30] ~= mean+2.04sigma, "
                "E[max|D|] ~= 2.32sigma (mean~0), p95 of max|D| ~="
                "3.14sigma: max|D|<=500 is a weaker tail check than "
                "|mean|+3sigma<=500 when mean is small, stronger when "
                "a single outlier draw occurs; both required",
            "tolerance_bound_report_only": "one-sided normal tolerance "
                "k(n=30, 95% conf): 95% coverage k=2.220, 99% k=3.064, "
                "99.73% k=3.635; report mean+-k*sigma, do not change "
                "acceptance post-hoc",
            "yield_honesty": "30/30 pass => Wilson95 yield lower bound "
                "0.887; qualification screen, not production yield "
                "(99% @95% conf needs n>=299 all-pass)",
        },
        "stop_rules": [
            "precondition FAIL => 0 MC decks (CURRENT state: ffm40 793)",
            "early futility: first 10 draws of a corner max|D|>500 => "
            "stop that corner, verdict NOT_QUALIFIED, decks saved "
            "counted as not spent",
            "any abort => invalid counted; corner NOT_QUALIFIED until "
            "replacement under new draw ID; no silent rerun of same ID",
            "secondary ssm40 starts only after primary ffm40 ledger "
            "closed (pass or fail reported; if primary fails on "
            "sigma, secondary still informative but needs explicit "
            "budget note -- not automatic)",
        ],
        "sigma_budget_warning": "precondition |D|<=350 leaves sigma "
            "budget only (500-350)/3=50uV if mean=nominal; at current "
            "passing corners budget is ff125 78 / ssm40 86 / ss125 141 "
            "/ tt27 149uV. 014 tt smoke shifts were -101/-388uV (n=2, "
            "sigma unqualified). Precondition is necessary, not "
            "sufficient: a nominal near 350uV will likely fail "
            "|mean|+3sigma. Advisory design target |D_nom|<=200uV "
            "(sigma budget >=100uV) -- advisory only, hard gate "
            "unchanged at 350 without owner decision.",
        "unmodelled": ["SC integrator switches ideal ron20 (7 S-devices)",
                       "ideal caps/resistors/bias sources",
                       "ideal PWL drivers + fixed 1.6V branch rail",
                       "layout parasitics / cap mismatch"],
    }


def protocol():
    nominal = {k: v[4] for k, v in CORNERS.items()}
    allowed, detail = precondition(nominal)
    return {
        "mission": "MISSION015 workstream C (MC precondition + AEIC R9)",
        "heads_context": "smart dbf1ea4 / AEIC 5f11705 (per task; not "
                         "re-verified by this workstream, no push)",
        "candidate": "014 best: branch merged NMOS w0.6 swing0-1.6V, "
                     "input TG2/2 edge30/gap2, branch gap5/edge2",
        "nominal_D_uV": nominal,
        "fold_plateau_V": {k: v[5] for k, v in CORNERS.items()},
        "precondition": {"rule": "|D_nom|<=350uV at ALL 5 corners",
                         "allowed": allowed, "per_corner": detail,
                         "blocking_corner": "ffm40 (+793.24uV: 443.24uV "
                                            "over precondition limit, "
                                            "293.24uV over gate)"},
        "mc_run": False, "decks_run_this_workstream": 0,
        "primary_corner": PRIMARY, "secondary_corner": SECONDARY,
        "planned_decks_primary": N_PER_CORNER,
        "planned_decks_total_both_cold": 2 * N_PER_CORNER,
        "deck_list": deck_list(),
        "seed_honesty": "draw IDs are pre-registered identifiers, not "
                        "reproducible RNG seeds (agauss parse-time, "
                        "D-08); execution order = seq order; 1 fresh "
                        "process/draw; do not rerun a draw ID to "
                        "resample a bad result",
        "stats_plan": stats_plan(),
        "unblock_condition": "tracking-rail / fold-restoration (or "
            "equivalent) candidate with nominal |D|<=350uV at all 5 "
            "corners on mismatch-off decks, base decks re-audited "
            "(par=m, sw_stat off, ideal elements listed), then "
            "primary ffm40 n=30 exactly as deck_list seq 1-30",
    }


if __name__ == "__main__":
    import json, sys
    p = protocol()
    print(json.dumps({"mc_allowed": p["precondition"]["allowed"],
                      "blocking": p["precondition"]["blocking_corner"],
                      "planned": p["planned_decks_total_both_cold"]},
                     indent=1))
    if "--run-mc" in sys.argv:
        print("REFUSING MC n=30: precondition NOT met (ffm40 +793.24uV "
              "> 350uV limit). Fix ff-40 via tracking rail / fold "
              "restoration first; see protocol unblock_condition.")
        sys.exit(2)
