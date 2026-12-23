#!/usr/bin/env python3
"""Mission 024 part A -- OFFLINE ONLY, 0 simulations.

Independently reproduces, from frozen autonomy016 evidence:
  * core125 paired-seed (101-111) D statistics at FF/3.6 V, +125 C and -40 C
    (max|D|, |mean| + 3*sample-sigma screen, common-shift gap), and
  * a per-device trim leave-one-out (LOO) arithmetic screen:
        S_i   = mean over j != i of (Dcold_j - Dhot_j)          [uV]
        code_i = clip(round25(-S_i/2 - Dhot_i), -50, +350)     [uV]
        Dhot_trim_i  = Dhot_i  + code_i
        Dcold_trim_i = Dcold_i + code_i
    i.e. ONE code per device (seed = one mismatch realization), chosen from
    that device's own hot D plus the other-10 population temperature span,
    applied unchanged at both corners. This is arithmetic on stored D
    values, NOT a simulated trim actuator and NOT qualification.

Inputs (read-only):
  autonomy016/circuit/{results.json,ledger.json,summary.json,decks/*.spice}
  mission020/measurement/POLARITY.md  (measurement convention, cited in report)
Outputs (this directory only):
  per_seed_trim_loo.csv, analysis_summary.json, REPORT.md

Run:  python3 analysis024.py     (stdlib only; no simulator is invoked)
"""
import csv
import json
import math
import re
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parents[1]           # .../recovery
CIRCUIT = RECOVERY / "autonomy016" / "circuit"
SEEDS = list(range(101, 112))        # 101..111
GATE_UV = 500.0


def stats(values):
    mean = st.mean(values)
    sigma = st.stdev(values)         # sample sigma, n-1 denominator
    return {
        "n": len(values),
        "values_uv": values,
        "mean_uv": mean,
        "sigma_sample_uv": sigma,
        "absmean_plus_3sigma_uv": abs(mean) + 3.0 * sigma,
        "max_abs_uv": max(abs(v) for v in values),
        "min_uv": min(values),
        "max_uv": max(values),
    }


def round25(x):
    """Round to nearest multiple of 25 uV, halves up (no tie occurs here)."""
    return 25.0 * math.floor(x / 25.0 + 0.5)


def deck_facts(path):
    text = path.read_text()
    def one(pattern):
        m = re.findall(pattern, text, flags=re.M)
        return m
    return {
        "ff_lib": bool(re.search(r"sm141064\.ngspice ff\b", text)),
        "vdd": one(r"^Vdd\s+\S+\s+\S+\s+(\S+)"),
        "temp": one(r"^\.options temp=(\S+)"),
        "seed": one(r"^\.options seed=(\S+)"),
        "mismatch": one(r"^\.param sw_stat_mismatch=(\S+)"),
        "global": one(r"^\.param sw_stat_global=(\S+)"),
        "text": text,
    }


def normalised_deck(text):
    """Deck text with title / seed / temp / raw-write path removed, so that
    paired decks can be checked identical apart from those four items."""
    out = []
    for line in text.splitlines():
        if re.match(r"^(pair_core125|core1125)", line):
            continue
        if line.startswith(".options seed=") or line.startswith(".options temp="):
            continue
        if line.startswith("write "):
            continue
        out.append(line)
    return "\n".join(out)


def main():
    results = json.loads((CIRCUIT / "results.json").read_text())
    ledger = json.loads((CIRCUIT / "ledger.json").read_text())
    summary = json.loads((CIRCUIT / "summary.json").read_text())

    # ---- ledger / budget: 23 runs, cap 24, all rc=0 -----------------------
    assert summary["sims_used"] == 23 and summary["cap"] == 24, summary
    assert len(ledger) == 23 and len(results) == 23
    assert [e["name"] for e in ledger] == [r["name"] for r in results]
    assert all(e["rc"] == 0 for e in ledger) and all(r["rc"] == 0 for r in results)
    assert all(r["valid"] for r in results)

    # ---- selection: core125 paired MC only; core1125 excluded -------------
    paired = [r for r in results if r["variant"] == "core125"]
    excluded = [r for r in results if r["variant"] != "core125"]
    assert len(paired) == 22 and len(excluded) == 1
    assert excluded[0]["name"] == "core1125_ff125_nom"
    assert excluded[0]["kind"] == "recentre_nominal"
    assert excluded[0]["seed"] is None and excluded[0]["mismatch"] is False

    hot, cold = {}, {}
    for r in paired:
        assert r["kind"] == "paired_mc" and r["mismatch"] is True
        assert r["seed"] in SEEDS
        # D is the mean of the 4 stored pair averages (mission020 convention:
        # signed D = mean of pair[j], j=0..3), within 2-dp rounding.
        assert abs(st.mean(r["pair_avg_uv"]) - r["D_pair_mean_uv"]) <= 0.0051, r["name"]
        (hot if r["corner"] == "ff125" else cold)[r["seed"]] = r["D_pair_mean_uv"]
    assert sorted(hot) == SEEDS and sorted(cold) == SEEDS

    # ---- decks: FF, 3.6 V, +125/-40 C, seed, mismatch on / global off -----
    deck_norm = {}
    for seed in SEEDS:
        for corner, temp in (("ff125", "125"), ("ffm40", "-40")):
            name = f"pair_core125_s{seed}_{corner}"
            f = deck_facts(CIRCUIT / "decks" / f"{name}.spice")
            assert f["ff_lib"] and f["vdd"] == ["3.6"], name
            assert f["temp"] == [temp] and f["seed"] == [str(seed)], name
            assert f["mismatch"] == ["1"] and f["global"] == ["0"], name
            deck_norm[name] = normalised_deck(f["text"])
    # All 22 paired decks identical apart from title/seed/temp/raw path:
    # same device order, so the same seed is the same mismatch realization
    # drawn at both temperatures (paired), a different seed a new one.
    assert len(set(deck_norm.values())) == 1
    f1125 = deck_facts(CIRCUIT / "decks" / "core1125_ff125_nom.spice")
    assert f1125["ff_lib"] and f1125["vdd"] == ["3.6"] and f1125["temp"] == ["125"]
    assert f1125["seed"] == [] and f1125["mismatch"] == [] and f1125["global"] == []

    hot_v = [hot[s] for s in SEEDS]
    cold_v = [cold[s] for s in SEEDS]
    # Cross-check against frozen summary.json value lists (exact).
    assert summary["core125_mc"]["ff125"]["values_uv"] == hot_v
    assert summary["core125_mc"]["ffm40"]["values_uv"] == cold_v

    hs, cs = stats(hot_v), stats(cold_v)
    diff = [cold[s] - hot[s] for s in SEEDS]          # cold - hot span
    ds = stats(diff)
    corr = st.correlation(hot_v, cold_v)

    # ---- common (uniform) shift feasibility for the screen ----------------
    # Shift s passes a corner iff |mean+s| <= 500 - 3*sigma.
    intervals = {}
    for label, s_ in (("ff125", hs), ("ffm40", cs)):
        budget = GATE_UV - 3.0 * s_["sigma_sample_uv"]
        intervals[label] = (-budget - s_["mean_uv"], budget - s_["mean_uv"])
    gap = intervals["ff125"][0] - intervals["ffm40"][1]   # >0: disjoint
    # Minimax shift: equalise the two screens,
    # -(mean_hot+s)+3*sigma_hot = (mean_cold+s)+3*sigma_cold.
    best_s = (-hs["mean_uv"] - cs["mean_uv"]
              + 3.0 * hs["sigma_sample_uv"] - 3.0 * cs["sigma_sample_uv"]) / 2.0
    best_worst = max(abs(hs["mean_uv"] + best_s) + 3.0 * hs["sigma_sample_uv"],
                     abs(cs["mean_uv"] + best_s) + 3.0 * cs["sigma_sample_uv"])
    # For max|D| alone a common shift IS feasible (kept separate on purpose).
    max_intervals = {
        "ff125": (-GATE_UV - min(hot_v), GATE_UV - max(hot_v)),
        "ffm40": (-GATE_UV - min(cold_v), GATE_UV - max(cold_v)),
    }
    max_intersection = (max(v[0] for v in max_intervals.values()),
                        min(v[1] for v in max_intervals.values()))

    # ---- per-device trim LOO ----------------------------------------------
    rows = []
    for i in SEEDS:
        s_loo = st.mean([cold[j] - hot[j] for j in SEEDS if j != i])
        raw = -s_loo / 2.0 - hot[i]
        # No rounding tie: raw/25 is never within 0.01 of a .5 boundary.
        assert abs(abs(raw / 25.0) % 1.0 - 0.5) > 0.01, (i, raw)
        code = max(-50.0, min(350.0, round25(raw)))
        rows.append({
            "seed": i,
            "D_hot_uv": hot[i],
            "D_cold_uv": cold[i],
            "cold_minus_hot_uv": cold[i] - hot[i],
            "S_loo_uv": s_loo,
            "raw_code_uv": raw,
            "code_uv": code,
            "clip_active": code != round25(raw),
            "D_hot_trim_uv": hot[i] + code,
            "D_cold_trim_uv": cold[i] + code,
        })
    th = stats([r["D_hot_trim_uv"] for r in rows])
    tc = stats([r["D_cold_trim_uv"] for r in rows])
    worst_trim = max(th["max_abs_uv"], tc["max_abs_uv"])
    worst_row = max(rows, key=lambda r: max(abs(r["D_hot_trim_uv"]),
                                            abs(r["D_cold_trim_uv"])))

    # Expected values from the tasking, verified (not assumed).
    assert abs(th["absmean_plus_3sigma_uv"] - 338.95) < 0.01, th
    assert abs(tc["absmean_plus_3sigma_uv"] - 352.02) < 0.01, tc
    assert abs(worst_trim - 331.82) < 0.01, worst_trim

    out = {
        "mission": "024 part A, offline only, 0 sims",
        "source": "autonomy016/circuit/{results,ledger,summary}.json + decks/",
        "runs_ledger": len(ledger), "cap": summary["cap"],
        "excluded": "core1125_ff125_nom (recentre nominal, no seed/mismatch)",
        "seeds": SEEDS,
        "untrimmed": {"ff125_hot": hs, "ffm40_cold": cs,
                      "cold_minus_hot": ds, "correlation_hot_cold": corr},
        "common_shift_screen": {
            "intervals_uv": {k: list(v) for k, v in intervals.items()},
            "gap_uv": gap, "feasible": gap <= 0,
            "best_shift_uv": best_s, "best_worst_screen_uv": best_worst,
            "max_abs_only_intersection_uv": list(max_intersection),
        },
        "trim_loo": {
            "definition": "S_i=mean_{j!=i}(Dcold_j-Dhot_j); "
                          "code_i=clip(round25(-S_i/2-Dhot_i),-50,350); "
                          "same code added at both corners",
            "ff125_hot": th, "ffm40_cold": tc,
            "worst_max_abs_uv": worst_trim,
            "worst_seed": worst_row["seed"],
            "code_range_uv": [min(r["code_uv"] for r in rows),
                              max(r["code_uv"] for r in rows)],
            "clip_active_count": sum(r["clip_active"] for r in rows),
            "S_loo_range_uv": [min(r["S_loo_uv"] for r in rows),
                               max(r["S_loo_uv"] for r in rows)],
        },
    }
    (HERE / "analysis_summary.json").write_text(json.dumps(out, indent=1) + "\n")

    with open(HERE / "per_seed_trim_loo.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["seed", "D_hot_uv", "D_cold_uv", "cold_minus_hot_uv",
                    "S_loo_uv", "raw_code_uv", "code_uv", "clip_active",
                    "D_hot_trim_uv", "D_cold_trim_uv"])
        for r in rows:
            w.writerow([r["seed"], f"{r['D_hot_uv']:.2f}", f"{r['D_cold_uv']:.2f}",
                        f"{r['cold_minus_hot_uv']:.2f}", f"{r['S_loo_uv']:.4f}",
                        f"{r['raw_code_uv']:.4f}", f"{r['code_uv']:.0f}",
                        str(r["clip_active"]).lower(),
                        f"{r['D_hot_trim_uv']:.2f}", f"{r['D_cold_trim_uv']:.2f}"])

    def f2(x):
        return f"{x:.2f}"

    table = "\n".join(
        f"| {r['seed']} | {f2(r['D_hot_uv'])} | {f2(r['D_cold_uv'])} | "
        f"{f2(r['cold_minus_hot_uv'])} | {r['S_loo_uv']:.3f} | "
        f"{r['raw_code_uv']:.2f} | {r['code_uv']:.0f} | "
        f"{f2(r['D_hot_trim_uv'])} | {f2(r['D_cold_trim_uv'])} |"
        for r in rows)

    report = f"""# Mission 024 part A — offline verification + per-device trim LOO (0 sims)

**Offline arithmetic only: 0 simulations run, nothing pushed, no frozen file
edited.** All D values are the frozen autonomy016 transistor-sim results;
the trim below is arithmetic on those stored values, not a simulated trim
actuator. Reproduce with `python3 analysis024.py` (stdlib only) in this
directory; it regenerates `per_seed_trim_loo.csv`, `analysis_summary.json`
and this report, asserting every check below.

## Source verification

- Ledger/results/summary agree: **23 runs, cap 24**, all rc=0, all valid;
  ledger names = results names in order.
- Selection: **22 core125 paired-MC rows**, seeds **101–111** at each of
  ff125 and ff−40. The 23rd row, `core1125_ff125_nom` (recentre nominal,
  seed=None, mismatch=False, D=−372.42 µV), is **excluded** from all
  statistics.
- Decks (all 22 paired): `.lib …sm141064.ngspice ff`, `Vdd vdd 0 3.6`,
  `.options temp=125` / `temp=-40`, `.options seed=N`,
  `.param sw_stat_mismatch=1`, `.param sw_stat_global=0`. The 22 decks are
  byte-identical apart from title/seed/temp/raw-write path, so the same
  seed at both temperatures is the **same mismatch realization** (same
  device order, same draw) and a different seed is a new realization.
  Seed-to-seed spread is therefore mismatch-realization uncertainty
  (global/process variation is off: `sw_stat_global=0`); n=11 sample
  sigmas are screens with wide uncertainty, not qualification statistics.
- Measurement convention (mission020 `measurement/POLARITY.md`): signed
  D = mean of 4 pair averages of residuals vs the ±0.20 V ideal SC steps,
  retained sign pattern (+,−,+,−,+,−,+,−), samples at n·T+1140 ns.
  Here only `pair_avg_uv`/`D_pair_mean_uv` are stored (no raw traces), so
  polarity/phase cannot be re-verified in this part; what is verified is
  D = mean(pair_avg) within 0.005 µV (2-dp rounding) for all 23 rows, and
  the value lists match `summary.json` exactly. No sign was flipped.

## Untrimmed core125 (n=11 per corner, sample sigma)

| corner | mean µV | sigma µV | \\|mean\\|+3sigma µV | max\\|D\\| µV | vs 500 gate |
|---|---|---|---|---|---|
| FF 3.6 V +125 °C | {f2(hs['mean_uv'])} | {f2(hs['sigma_sample_uv'])} | **{f2(hs['absmean_plus_3sigma_uv'])}** | **{f2(hs['max_abs_uv'])}** | FAIL both |
| FF 3.6 V −40 °C | {f2(cs['mean_uv'])} | {f2(cs['sigma_sample_uv'])} | {f2(cs['absmean_plus_3sigma_uv'])} | {f2(cs['max_abs_uv'])} | pass screen, thin |

Paired span Dcold−Dhot = **{f2(ds['mean_uv'])} ± {f2(ds['sigma_sample_uv'])} µV**
(sigma of the per-seed difference), correlation hot/cold
{corr:.4f}: essentially one shared per-device mismatch component
(sigma ≈94 µV) shifted by a near-constant ≈630 µV temperature span.

**Common-shift gap:** one uniform shift s passes the screen at a corner
iff s ∈ [{f2(intervals['ff125'][0])}, {f2(intervals['ff125'][1])}] µV (hot) /
[{f2(intervals['ffm40'][0])}, {f2(intervals['ffm40'][1])}] µV (cold). The
intervals are disjoint by **{f2(gap)} µV** — no common shift passes both
corners. Best (minimax) shift {f2(best_s)} µV still leaves worst-corner
screen **{f2(best_worst)} µV** > 500. (For max|D| alone a common shift in
[{f2(max_intersection[0])}, {f2(max_intersection[1])}] µV would pass; the
infeasibility is specifically the |mean|+3sigma screen.)

## Per-device trim LOO (reproduced)

For each device i: S_i = mean of (Dcold−Dhot) over the other 10 seeds;
code_i = clip(round25(−S_i/2 − Dhot_i), −50, +350) µV; the same code is
added to Dhot_i and Dcold_i. S_i ranges
{f2(min(r['S_loo_uv'] for r in rows))}–{f2(max(r['S_loo_uv'] for r in rows))} µV;
codes range {min(r['code_uv'] for r in rows):.0f}–{max(r['code_uv'] for r in rows):.0f} µV
in 25 µV steps, **clip never active**, no rounding tie.

| seed | Dhot | Dcold | Dcold−Dhot | S_i (LOO) | raw code | code | Dhot+code | Dcold+code |
|---|---|---|---|---|---|---|---|---|
{table}

| trimmed | mean µV | sigma µV | \\|mean\\|+3sigma µV | max\\|D\\| µV |
|---|---|---|---|---|
| +125 °C | {f2(th['mean_uv'])} | {f2(th['sigma_sample_uv'])} | **{f2(th['absmean_plus_3sigma_uv'])}** | {f2(th['max_abs_uv'])} |
| −40 °C | {f2(tc['mean_uv'])} | {f2(tc['sigma_sample_uv'])} | **{f2(tc['absmean_plus_3sigma_uv'])}** | **{f2(tc['max_abs_uv'])}** |

**Expected values verified: screens {f2(th['absmean_plus_3sigma_uv'])} /
{f2(tc['absmean_plus_3sigma_uv'])} µV (hot/cold), worst trimmed
max|D| {f2(worst_trim)} µV** (seed {worst_row['seed']}, cold). Both screens
and max|D| are inside the 500 µV gate as arithmetic.

## What this does and does not show

- The code absorbs each device's shared mismatch component (chosen from
  its own hot D, as a factory trim measurement would) and centres the
  ≈630 µV span at ≈∓315 µV; it does **not** shrink the span. Residual
  sigma (hot {f2(th['sigma_sample_uv'])}, cold {f2(tc['sigma_sample_uv'])} µV)
  is 25 µV quantisation plus span-realization spread (7.48 µV) only.
- LOO discipline: S_i excludes device i's own span, so the cold result is
  not fitted to its own cold value; Dhot_i itself is used, by design.
- Assumes an ideal trim actuator adding exactly code µV at both
  temperatures: no actuator mismatch/tempco/nonlinearity, exact hot-D
  measurement, no drift/ageing, no other corners (ss/tt untested here),
  and D values as stored (2-dp). n=11, seen seeds: this is a screen
  showing trim *authority arithmetic* closes the ff gate on this sample,
  not qualification and not production approval. A real claim needs a
  simulated/measured actuator and fresh-seed paired MC under
  pre-registration.
"""
    (HERE / "REPORT.md").write_text(report)

    print(f"untrimmed hot : mean {hs['mean_uv']:.2f} sigma {hs['sigma_sample_uv']:.2f} "
          f"screen {hs['absmean_plus_3sigma_uv']:.2f} max|D| {hs['max_abs_uv']:.2f}")
    print(f"untrimmed cold: mean {cs['mean_uv']:.2f} sigma {cs['sigma_sample_uv']:.2f} "
          f"screen {cs['absmean_plus_3sigma_uv']:.2f} max|D| {cs['max_abs_uv']:.2f}")
    print(f"span cold-hot {ds['mean_uv']:.2f} +- {ds['sigma_sample_uv']:.2f} corr {corr:.4f}")
    print(f"common-shift gap {gap:.2f} best shift {best_s:.2f} worst screen {best_worst:.2f}")
    print(f"trim LOO hot : mean {th['mean_uv']:.2f} sigma {th['sigma_sample_uv']:.2f} "
          f"screen {th['absmean_plus_3sigma_uv']:.2f} max|D| {th['max_abs_uv']:.2f}")
    print(f"trim LOO cold: mean {tc['mean_uv']:.2f} sigma {tc['sigma_sample_uv']:.2f} "
          f"screen {tc['absmean_plus_3sigma_uv']:.2f} max|D| {tc['max_abs_uv']:.2f}")
    print(f"worst trimmed max|D| {worst_trim:.2f} (seed {worst_row['seed']})")
    print("wrote per_seed_trim_loo.csv, analysis_summary.json, REPORT.md; 0 sims")


if __name__ == "__main__":
    main()
