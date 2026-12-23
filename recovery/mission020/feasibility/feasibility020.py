#!/usr/bin/env python3
"""Mission 020 child C: offline feasibility arithmetic on frozen autonomy016
paired-MC summary data. Zero simulations.

D per seed is recomputed as mean(pair_avg_uv) from
autonomy016/circuit/results.json (paired_mc rows, ff125/ffm40, seeds
101-111); producer D_pair_mean_uv / summary.json / gate flags are never
trusted. Criterion per corner (unchanged): |mean| + 3*sigma_sample <= 500 uV
AND max|D| <= 500 uV. n=11 is a screen statistic, not qualification.

Run: python3 feasibility020.py [--json OUT.json]
"""
import argparse
import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parents[1]
RESULTS = REC / "autonomy016" / "circuit" / "results.json"
GATE_UV = 500.0
SEEDS = list(range(101, 112))
CORNERS = ("ff125", "ffm40")


def load_d_by_corner(path=RESULTS):
    """Return {corner: {seed: D_uv}} with D = mean(pair_avg_uv), validated."""
    rows = json.loads(Path(path).read_text())
    out = {c: {} for c in CORNERS}
    for r in rows:
        if r.get("kind") != "paired_mc":
            continue
        corner, seed = r.get("corner"), r.get("seed")
        if corner not in out:
            raise ValueError(f"unexpected paired_mc corner {corner!r}")
        if seed in out[corner]:
            raise ValueError(f"duplicate paired_mc row {corner} seed {seed}")
        pair = r.get("pair_avg_uv")
        if not (isinstance(pair, list) and len(pair) == 4
                and all(isinstance(x, (int, float)) and math.isfinite(x)
                        for x in pair)):
            raise ValueError(f"bad pair_avg_uv for {corner} seed {seed}: {pair!r}")
        out[corner][seed] = sum(pair) / len(pair)
    for c in CORNERS:
        if sorted(out[c]) != SEEDS:
            raise ValueError(f"{c} seeds {sorted(out[c])} != {SEEDS}")
    return out


def corner_stats(values, gate=GATE_UV):
    """Screen statistics for one corner's D values (uV)."""
    vals = list(values)
    if len(vals) < 2:
        raise ValueError("need >=2 values for sample sigma")
    mean = statistics.mean(vals)
    sigma = statistics.stdev(vals)  # sample sigma, n-1
    metric = abs(mean) + 3.0 * sigma
    max_abs = max(abs(v) for v in vals)
    return {
        "n": len(vals), "mean_uv": mean, "sigma_sample_uv": sigma,
        "absmean_plus_3sigma_uv": metric, "max_abs_uv": max_abs,
        "min_uv": min(vals), "max_uv": max(vals),
        "n_exceed_gate": sum(1 for v in vals if abs(v) > gate),
        "metric_pass": metric <= gate, "max_pass": max_abs <= gate,
        "criterion_pass": metric <= gate and max_abs <= gate,
    }


def shift_interval_metric(mean, sigma, gate=GATE_UV):
    """Shifts s with |mean+s| + 3*sigma <= gate, as (lo, hi) or None.

    A uniform shift moves the mean only; sigma is shift-invariant, so if
    3*sigma > gate no shift can ever pass this corner.
    """
    budget = gate - 3.0 * sigma
    if budget < 0:
        return None
    return (-budget - mean, budget - mean)


def shift_interval_max(values, gate=GATE_UV):
    """Shifts s with max|v+s| <= gate for every observed v, or None."""
    lo = -gate - min(values)
    hi = gate - max(values)
    return (lo, hi) if lo <= hi else None


def _metric_at(stats_list, s):
    return max(abs(st["mean_uv"] + s) + 3.0 * st["sigma_sample_uv"]
               for st in stats_list)


def reject_uniform_shift(stats_by_corner, gate=GATE_UV):
    """Reusable test: can ONE common shift s pass |mean+s|+3sigma<=gate at
    every corner simultaneously?

    stats_by_corner: {name: {"mean_uv":..., "sigma_sample_uv":...}}.
    Returns feasible flag, per-corner shift intervals, the interval gap
    (amount by which the intersection is empty; <=0 when feasible), and
    the minimax ('best') shift with its worst-corner metric. The objective
    max_i |mean_i+s|+3sigma_i is convex piecewise-linear in s, so its
    minimum is at a kink s=-mean_i or a pairwise line intersection;
    enumerating those candidates is exact, no search tolerance.
    """
    if not stats_by_corner:
        raise ValueError("no corners supplied")
    intervals = {}
    for name, st in stats_by_corner.items():
        intervals[name] = shift_interval_metric(
            st["mean_uv"], st["sigma_sample_uv"], gate)
    stats_list = list(stats_by_corner.values())
    candidates = [-st["mean_uv"] for st in stats_list]
    for a in stats_list:
        for b in stats_list:
            # |ma+s|+3sa = |mb+s|+3sb with opposite signs on the abs terms:
            # -(ma+s)+3sa = (mb+s)+3sb  ->  s = (-ma-mb+3sa-3sb)/2
            candidates.append((-a["mean_uv"] - b["mean_uv"]
                               + 3.0 * a["sigma_sample_uv"]
                               - 3.0 * b["sigma_sample_uv"]) / 2.0)
    best_s = min(candidates, key=lambda s: _metric_at(stats_list, s))
    if any(iv is None for iv in intervals.values()):
        return {"feasible": False, "intervals_uv": intervals,
                "gap_uv": math.inf, "best_shift_uv": best_s,
                "best_worst_metric_uv": _metric_at(stats_list, best_s),
                "reason": "3*sigma exceeds gate at >=1 corner; "
                          "no shift can pass that corner"}
    lo = max(iv[0] for iv in intervals.values())
    hi = min(iv[1] for iv in intervals.values())
    return {"feasible": lo <= hi, "intervals_uv": intervals,
            "intersection_uv": (lo, hi) if lo <= hi else None,
            "gap_uv": lo - hi, "best_shift_uv": best_s,
            "best_worst_metric_uv": _metric_at(stats_list, best_s),
            "reason": ("common shift exists" if lo <= hi else
                       "shift intervals are disjoint; a uniform shift "
                       "cannot pass all corners")}


def pearson(xs, ys):
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs)
                    * sum((y - my) ** 2 for y in ys))
    return num / den


def paired_decomposition(hot, cold):
    """Split paired D into common-mode and temperature-dependent parts.

    common = (hot+cold)/2 (per-seed component shared by both corners),
    half_diff = (hot-cold)/2, so hot = common+half_diff and
    cold = common-half_diff exactly, seed by seed.
    """
    if len(hot) != len(cold) or len(hot) < 2:
        raise ValueError("paired series must have equal length >=2")
    diff = [h - c for h, c in zip(hot, cold)]
    common = [(h + c) / 2.0 for h, c in zip(hot, cold)]
    half = [d / 2.0 for d in diff]
    slope = (sum((h - statistics.mean(hot)) * (c - statistics.mean(cold))
                 for h, c in zip(hot, cold))
             / sum((h - statistics.mean(hot)) ** 2 for h in hot))
    intercept = statistics.mean(cold) - slope * statistics.mean(hot)
    resid = [c - (intercept + slope * h) for h, c in zip(hot, cold)]
    return {
        "diff_hot_minus_cold_uv": diff,
        "diff_mean_uv": statistics.mean(diff),
        "diff_sigma_sample_uv": statistics.stdev(diff),
        "common_uv": common,
        "common_mean_uv": statistics.mean(common),
        "common_sigma_sample_uv": statistics.stdev(common),
        "half_diff_mean_uv": statistics.mean(half),
        "half_diff_sigma_sample_uv": statistics.stdev(half),
        "var_common_uv2": statistics.variance(common),
        "var_half_diff_uv2": statistics.variance(half),
        "cov_common_half_diff_uv2": statistics.covariance(common, half),
        "correlation": pearson(hot, cold),
        "regression_cold_on_hot": {"slope": slope, "intercept_uv": intercept,
                                   "residual_sigma_sample_uv":
                                       statistics.stdev(resid)},
    }


def leave_one_seed_out(d_by_corner, gate=GATE_UV):
    """Recompute both corners + uniform-shift gap dropping each seed pair."""
    rows = []
    for omit in SEEDS:
        keep = [s for s in SEEDS if s != omit]
        stats = {c: corner_stats([d_by_corner[c][s] for s in keep], gate)
                 for c in CORNERS}
        verdict = reject_uniform_shift(stats, gate)
        diff = [d_by_corner["ff125"][s] - d_by_corner["ffm40"][s]
                for s in keep]
        rows.append({
            "omitted_seed": omit,
            "ff125_metric_uv": stats["ff125"]["absmean_plus_3sigma_uv"],
            "ffm40_metric_uv": stats["ffm40"]["absmean_plus_3sigma_uv"],
            "ff125_max_abs_uv": stats["ff125"]["max_abs_uv"],
            "ffm40_max_abs_uv": stats["ffm40"]["max_abs_uv"],
            "uniform_shift_gap_uv": verdict["gap_uv"],
            "uniform_shift_feasible": verdict["feasible"],
            "diff_mean_uv": statistics.mean(diff),
            "diff_sigma_sample_uv": statistics.stdev(diff),
        })
    return rows


# Lever ranking from prior MEASURED evidence only. Correlation in the paired
# data is not causality: it shows a shared per-seed component under identical
# seed draws / device order, not which device or mechanism causes it, and not
# that any lever below will move it. Each prediction is falsifiable.
LEVERS = {
    "corner_separation_rank1": {
        "lever": "Temperature-tracking / periodically recalibrated per-die "
                 "D trim (differential correction: hot correction differs "
                 "from cold correction), not a one-time room-temperature "
                 "trim and not a uniform mean shift",
        "why": "The paired decomposition is a near-constant -629.93 uV "
               "temperature offset (per-seed spread only 7.48 uV) on top "
               "of a shared per-seed component; only a correction that "
               "itself varies with temperature can shrink that separation "
               "without moving both corners together.",
        "prior_evidence": [
            "autonomy014 analog README S2 [ESTIMATE]: one-time 27C D trim "
            "leaves +239 uV at -40C / -350 uV at 125C systematic from "
            "~3.57 uV/K tempco; trim needs periodic recalibration or "
            "tempco compensation; trim range/resolution themselves easy "
            "(838 uV width, 5-bit/27 uV step, <=13.5 uV quantisation).",
            "mission014/015 [TRANSISTOR_SIM, PGA packet - analogy only, "
            "not chopper D]: fixed room-temperature packet trim FAILs "
            "other corners with sign flip; bipolar temperature-tracking "
            "trim/DAC + sampled servo was mandatory and passed as screen.",
            "autonomy015 [TRANSISTOR_SIM]: uniform/core-scaling shifts are "
            "corner-hostile - core2x ff125 -697.61 uV FAIL, core1.5x "
            "-512.76 FAIL, input-m13->7 counter-shift falsified at ss "
            "(ss125 -2298.36, ss-40 -961.05, fold collapse).",
            "autonomy014 [TRANSISTOR_SIM]: branch-chop timing 50->25/100 ns "
            "is a D null at ff-40 (paired diffs -0.2/+3.4 uV, sigma "
            "unchanged); mission015/016 timing+diode-clamp enabled the "
            "all-corner nominal PASS screen and excursion <=1.87 V but "
            "never measured a >=197 uV span shrink.",
        ],
        "falsifiable_prediction": "A tracking/recal trim whose hot-vs-cold "
            "differential correction is >=196.73 uV (the uniform-shift gap; "
            "equivalently hot correction >=+214.79 uV while cold correction "
            "<=+18.06 uV if no other change) brings both corners' "
            "|mean|+3sigma <=500 uV on a fresh paired MC; if the realised "
            "differential is <196.73 uV, or drift between recalibrations "
            "reopens >18.06 uV at cold, it FAILs by the same arithmetic. "
            "Pre-register differential, recal interval and drift budget "
            "before any sim; seen seeds 105/109 cannot qualify it.",
        "tradeoffs": "Calibration time/test cost, temperature sensing or "
            "recal scheduling, DAC range/resolution and drift between "
            "recalibrations, startup/relay behaviour before first cal, "
            "area against the existing 8,217 um2 AFE Option-C shortfall; "
            "analogy from PGA packet trim does not prove a chopper-D "
            "actuator exists with the needed authority/sign at both ff "
            "corners and ss.",
    },
    "spread_rank1": {
        "lever": "Moderate core-device WL area scaling (fold/cascode/mirror "
                 "w,l scaled together, input pair excluded) targeted at "
                 "the dominant dynamic-mismatch source, paired with a "
                 "corner counter-shift - not switch scaling, not input "
                 "WL, not naive x4",
        "why": "It is the only lever with measured sigma reduction on this "
               "chopper; the common-mode sigma (~94.4 uV) is the spread "
               "that must fall to <=61.7 uV even if perfectly centred.",
        "prior_evidence": [
            "autonomy014 [TRANSISTOR_SIM, ff-40 n=5 paired]: core2x "
            "(mnf/mpc/mnc/mpref/mpout w,l x sqrt2) sigma 139.6->97.6 uV "
            "(ratio 0.70), |mean|+3sigma 685->314 uV, but pre-registered "
            "criterion FAIL (ratio >0.6, mean shift -287 uV >100) and "
            "+4,218 um2/OTA gate area.",
            "autonomy016 [TRANSISTOR_SIM, n=11]: core1.25x sigma 92.45 "
            "(ff125) / 96.48 uV (ff-40) - modest, n-dependent; do not "
            "claim a sigma improvement factor from these screens.",
            "autonomy013 [TRANSISTOR_SIM, ff-40 paired]: naive WL "
            "falsified - switchx4 sigma 286 uV, core WLx4 sigma 218 uV "
            "(fold plateau collapse 0.466-0.484 V, settling broken), "
            "input WLx2 (m13->26) sigma unchanged 103 vs 102 uV (mean "
            "shifter only, tt -509.7 uV FAIL).",
            "autonomy015 [TRANSISTOR_SIM]: core scaling mean shift is "
            "fast-process/corner-hostile (core2x ff125 -697.61 FAIL, ss "
            "~0), so sigma work without corner recentring reopens the "
            "separation problem.",
        ],
        "falsifiable_prediction": "On a fresh pre-registered paired MC "
            "(unseen seeds, both ff corners), the scaled candidate must "
            "reach sigma <=61.7 uV at both corners with means centred "
            "enough that |mean|+3sigma <=500 and max|D| <=500; a sigma "
            "ratio >=0.70 from the ~94 uV common level (i.e. sigma "
            ">=~66 uV) or fold-plateau/settling collapse as in core WLx4 "
            "falsifies scaling-alone closure and forces trim/architecture "
            "change. Extrapolating Pelgrom 1/sqrt(area) past x2 is a "
            "prediction to test, not evidence - x4 already falsified it "
            "in naive form.",
        "tradeoffs": "Area (+4,218 um2/OTA at core2x before layout, x3 "
            "channels, against 8,217 um2 AFE shortfall), larger gate caps "
            "vs 1.22 us half-cycle settling, corner-hostile mean shift "
            "needing counter-shift that survives ss, excursion/power "
            "re-check; n=5/n=11 sigma estimates are screens with wide CI.",
    },
}


def analyse(path=RESULTS):
    d = load_d_by_corner(path)
    hot = [d["ff125"][s] for s in SEEDS]
    cold = [d["ffm40"][s] for s in SEEDS]
    stats = {c: corner_stats([d[c][s] for s in SEEDS]) for c in CORNERS}
    subset = {c: corner_stats([d[c][s] for s in range(101, 106)])
              for c in CORNERS}
    verdict = reject_uniform_shift(stats)
    max_intervals = {c: shift_interval_max([d[c][s] for s in SEEDS])
                     for c in CORNERS}
    loso = leave_one_seed_out(d)
    return {
        "source": str(path), "gate_uv": GATE_UV, "sims_run": 0,
        "d_uv_by_corner_seed": {c: {str(s): d[c][s] for s in SEEDS}
                                for c in CORNERS},
        "corners": stats, "subset_seeds101_105": subset,
        "uniform_shift": verdict,
        "max_abs_shift_intervals_uv": max_intervals,
        "paired": paired_decomposition(hot, cold),
        "leave_one_seed_out": loso,
        "levers": LEVERS,
        "verdict": "FAIL retained: ff125 fails both metrics; ffm40 thin "
                   "screen pass, subset-fragile; no uniform shift passes "
                   "both corners. Not qualified/adopted.",
    }


def _fmt(x, nd=2):
    return f"{x:+.{nd}f}" if isinstance(x, float) else str(x)


def render(a):
    L = []
    L.append("Mission020 feasibility (offline, 0 sims) - autonomy016 paired MC")
    L.append(f"source: {a['source']}")
    for c in CORNERS:
        st, sub = a["corners"][c], a["subset_seeds101_105"][c]
        vals = [a["d_uv_by_corner_seed"][c][str(s)] for s in SEEDS]
        L.append(f"{c} D uV seeds101-111: "
                 + ", ".join(f"{v:.4f}".rstrip('0').rstrip('.') for v in vals))
        L.append(f"{c}: n={st['n']} mean={st['mean_uv']:.2f} "
                 f"sigma={st['sigma_sample_uv']:.2f} "
                 f"|mean|+3sigma={st['absmean_plus_3sigma_uv']:.2f} "
                 f"max|D|={st['max_abs_uv']:.2f} exceed={st['n_exceed_gate']} "
                 f"-> {'PASS screen' if st['criterion_pass'] else 'FAIL'}")
        L.append(f"{c} subset101-105: mean={sub['mean_uv']:.2f} "
                 f"sigma={sub['sigma_sample_uv']:.2f} "
                 f"|mean|+3sigma={sub['absmean_plus_3sigma_uv']:.2f} "
                 f"max|D|={sub['max_abs_uv']:.2f} "
                 f"-> {'PASS' if sub['criterion_pass'] else 'FAIL'}")
    u = a["uniform_shift"]
    for c in CORNERS:
        lo, hi = u["intervals_uv"][c]
        L.append(f"uniform shift interval {c}: [{lo:+.2f}, {hi:+.2f}] uV")
    L.append(f"uniform shift feasible={u['feasible']} gap={u['gap_uv']:.2f} uV "
             f"best shift={u['best_shift_uv']:+.2f} uV "
             f"worst metric={u['best_worst_metric_uv']:.2f} uV")
    for c in CORNERS:
        lo, hi = a["max_abs_shift_intervals_uv"][c]
        L.append(f"max|D|-only shift interval {c}: [{lo:+.2f}, {hi:+.2f}] uV")
    p = a["paired"]
    L.append(f"paired hot-cold: mean={p['diff_mean_uv']:.2f} uV "
             f"sigma={p['diff_sigma_sample_uv']:.2f} uV "
             f"correlation={p['correlation']:.4f}")
    L.append(f"common-mode: mean={p['common_mean_uv']:.2f} uV "
             f"sigma={p['common_sigma_sample_uv']:.2f} uV; "
             f"half-diff mean={p['half_diff_mean_uv']:.2f} uV "
             f"sigma={p['half_diff_sigma_sample_uv']:.2f} uV")
    L.append("leave-one-seed-out (omit: ff125 metric / ffm40 metric / gap):")
    for r in a["leave_one_seed_out"]:
        L.append(f"  omit {r['omitted_seed']}: {r['ff125_metric_uv']:.2f} / "
                 f"{r['ffm40_metric_uv']:.2f} / gap {r['uniform_shift_gap_uv']:.2f} "
                 f"feasible={r['uniform_shift_feasible']}")
    for key in ("corner_separation_rank1", "spread_rank1"):
        lev = a["levers"][key]
        L.append(f"{key}: {lev['lever']}")
        L.append(f"  prediction: {lev['falsifiable_prediction']}")
        L.append(f"  tradeoffs: {lev['tradeoffs']}")
    L.append(a["verdict"])
    L.append("Correlation != causality: paired correlation reflects shared "
             "seed draws/device order, not a proven mechanism or lever.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", metavar="OUT", help="also write JSON report")
    args = ap.parse_args()
    a = analyse()
    print(render(a), end="")
    if args.json:
        Path(args.json).write_text(json.dumps(a, indent=1, default=str) + "\n")
        print(f"wrote {args.json}")


if __name__ == "__main__":
    main()
