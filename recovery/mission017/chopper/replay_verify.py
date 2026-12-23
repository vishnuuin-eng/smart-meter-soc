#!/usr/bin/env python3
"""Mission017 worker2: INDEPENDENT replay of autonomy016 chopper ledger (23 entries).

Independence: verdict/statistics recomputed here from per-row pair_avg_uv only.
Producer summary.json, gate500_pass and valid flags are NEVER trusted for the
verdict; they are only cross-checked and mismatches are reported as errors.
Summary-level replay: raw .raw waveforms are absent from autonomy016/circuit
(checked 2026-12-23), so D cannot be re-extracted from waveforms; D is
recomputed from the four stored pair averages. No simulations are run.
"""
import json, math, re, statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parents[1]
SRC = REC / "autonomy016" / "circuit"
SEEDS = list(range(101, 112))
CORNERS = {"ff125": 125, "ffm40": -40}
GATE_UV = 500.0
ROUND_TOL_UV = 0.011   # pair_avg and D both stored rounded to 0.01 uV
EXPECTED = {(c, s) for c in CORNERS for s in SEEDS}          # 22 paired MC
NOMINAL_NAME = "core1125_ff125_nom"                          # +1 = 23


def stats(vals):
    m, s = st.mean(vals), st.stdev(vals)
    return {"n": len(vals), "mean_uv": round(m, 2), "sigma_sample_uv": round(s, 2),
            "absmean_plus_3sigma_uv": round(abs(m) + 3 * s, 2),
            "max_abs_uv": round(max(abs(v) for v in vals), 2),
            "n_exceed_500": sum(abs(v) > GATE_UV for v in vals),
            "both_metrics_le_500": bool(abs(m) + 3 * s <= GATE_UV
                                        and max(abs(v) for v in vals) <= GATE_UV)}


def verify(ledger, results, decks, logs, summary_claim=None):
    """decks/logs: {name: text}. Returns (errors, report). Pure: testable."""
    errors = []
    # --- ledger structure: count, duplicates, rc, kind ---
    names = [e.get("name") for e in ledger]
    if len(ledger) != 23:
        errors.append(f"ledger count {len(ledger)} != 23")
    if len(set(names)) != len(names):
        errors.append("duplicate ledger names")
    for e in ledger:
        if e.get("rc") != 0:
            errors.append(f"{e.get('name')}: ledger rc={e.get('rc')}")
    rnames = [r.get("name") for r in results]
    if len(results) != 23:
        errors.append(f"results count {len(results)} != 23")
    if len(set(rnames)) != len(rnames):
        errors.append("duplicate results names")
    if set(names) != set(rnames):
        errors.append("ledger/results name sets differ")

    rows, nominal = {}, None
    for r in results:
        name = r.get("name", "?")
        # --- units / finiteness (changed-unit control lands here) ---
        if "pair_avg_uv" not in r or "D_pair_mean_uv" not in r:
            errors.append(f"{name}: missing *_uv fields (unit/schema change?)")
            continue
        pa, d = r["pair_avg_uv"], r["D_pair_mean_uv"]
        if not (isinstance(pa, list) and len(pa) == 4
                and all(isinstance(x, (int, float)) and math.isfinite(x) for x in pa)
                and isinstance(d, (int, float)) and math.isfinite(d)):
            errors.append(f"{name}: pair_avg_uv/D not 4 finite numbers")
            continue
        if max(abs(x) for x in pa) > 5000 or abs(d) > 5000:
            errors.append(f"{name}: |D| implausible in uV (unit scale change?)")
        # --- D recomputed from four pair averages, producer D only compared ---
        d_re = sum(pa) / 4.0
        if abs(d_re - d) > ROUND_TOL_UV:
            errors.append(f"{name}: D {d} != mean(pair_avg) {d_re:.4f} beyond rounding")
        # producer pass flag cross-check only (never used for verdict)
        if r.get("gate500_pass") is not None and bool(r["gate500_pass"]) != (abs(d_re) <= GATE_UV):
            errors.append(f"{name}: producer gate500_pass disagrees with recomputed D")
        if r.get("rc") != 0:
            errors.append(f"{name}: results rc={r.get('rc')}")

        # --- identity: name vs fields vs deck vs log ---
        deck, log = decks.get(name), logs.get(name)
        if deck is None:
            errors.append(f"{name}: deck missing")
        if log is None:
            errors.append(f"{name}: log missing")
        if name == NOMINAL_NAME:
            if r.get("kind") != "recentre_nominal" or r.get("seed") is not None \
                    or r.get("mismatch") is not False or r.get("corner") != "ff125" \
                    or r.get("variant") != "core1125":
                errors.append(f"{name}: nominal identity fields wrong")
            nominal = d_re
            if deck is not None and ("sw_stat_mismatch=1" in deck
                                     or ".options seed=" in deck):
                errors.append(f"{name}: nominal deck carries mismatch/seed")
        else:
            m = re.fullmatch(r"pair_core125_s(\d+)_(ff125|ffm40)", name or "")
            if not m:
                errors.append(f"{name}: unexpected MC name")
                continue
            seed, corner = int(m.group(1)), m.group(2)
            if (r.get("seed"), r.get("corner"), r.get("kind"), r.get("variant"),
                    r.get("mismatch")) != (seed, corner, "paired_mc", "core125", True):
                errors.append(f"{name}: field identity mismatch "
                              f"seed={r.get('seed')} corner={r.get('corner')} "
                              f"kind={r.get('kind')} variant={r.get('variant')} "
                              f"mismatch={r.get('mismatch')}")
            if (corner, seed) in rows:
                errors.append(f"duplicate (corner,seed) {(corner, seed)}")
            rows[(corner, seed)] = d_re
            if deck is not None:
                for needle, what in [
                        ("sw_stat_mismatch=1", "mismatch on"),
                        ("sw_stat_global=0", "global off"),
                        (f".options seed={seed}", "deck seed"),
                        (f".options temp={CORNERS[corner]}", "deck temp"),
                        ("sm141064.ngspice ff", "ff lib corner")]:
                    if needle not in deck:
                        errors.append(f"{name}: deck missing {what} ({needle})")
        if deck is not None and not deck.startswith(name):
            errors.append(f"{name}: deck title != name (mismatched deck?)")
        if log is not None:
            if f"Circuit: {name}" not in log:
                errors.append(f"{name}: log circuit title mismatch")
            if "No. of Data Rows" not in log or "ASCII raw file" not in log:
                errors.append(f"{name}: log shows no completed tran/raw write")
            if re.search(r"(timestep too small|singular matrix|gmin stepping failed|"
                         r"simulation\(s\) aborted|Error on line)", log, re.I):
                errors.append(f"{name}: log contains simulator failure marker")

    missing = EXPECTED - set(rows)
    extra = set(rows) - EXPECTED
    if missing:
        errors.append(f"missing (corner,seed): {sorted(missing)}")
    if extra:
        errors.append(f"extra (corner,seed): {sorted(extra)}")
    if nominal is None:
        errors.append("nominal core1125 row missing")

    report = {"level": "SUMMARY_REPLAY (raw waveforms absent; D from stored pair averages)",
              "sims_spent_mission017": 0}
    if not missing and nominal is not None:
        per = {c: stats([rows[(c, s)] for s in SEEDS]) for c in CORNERS}
        sub = {c: stats([rows[(c, s)] for s in range(101, 106)]) for c in CORNERS}
        diffs = [rows[("ff125", s)] - rows[("ffm40", s)] for s in SEEDS]
        hot, cold = [rows[("ff125", s)] for s in SEEDS], [rows[("ffm40", s)] for s in SEEDS]
        mh, mc = st.mean(hot), st.mean(cold)
        corr = (sum((a - mh) * (b - mc) for a, b in zip(hot, cold))
                / math.sqrt(sum((a - mh) ** 2 for a in hot)
                            * sum((b - mc) ** 2 for b in cold)))
        report.update({
            "per_corner": per, "subset_seeds101_105": sub,
            "exceeding_seeds_ff125": [s for s in SEEDS if abs(rows[("ff125", s)]) > GATE_UV],
            "paired_ff125_minus_ffm40": {
                "mean_uv": round(st.mean(diffs), 2),
                "sigma_sample_uv": round(st.stdev(diffs), 2),
                "correlation": round(corr, 3)},
            "nominal_core1125_ff125_uv": round(nominal, 2),
            "nominal_in_mc_stats": False,
            "feasibility_gap_uv": {
                "hot_excess_over_gate": round(per["ff125"]["absmean_plus_3sigma_uv"] - 500, 2),
                "cold_margin_under_gate": round(500 - per["ffm40"]["absmean_plus_3sigma_uv"], 2),
                # uniform-shift infeasibility: sum of signed excesses;
                # >0 means no single mean shift passes both corners
                "uniform_shift_infeasibility": round(
                    per["ff125"]["absmean_plus_3sigma_uv"] - 500
                    + per["ffm40"]["absmean_plus_3sigma_uv"] - 500, 2)},
            "verdict_recomputed": ("PASS" if all(per[c]["both_metrics_le_500"]
                                                 for c in CORNERS) else "FAIL"),
        })
        # fabricated passing summary control: claim is checked, never trusted
        if summary_claim is not None and summary_claim != report["verdict_recomputed"]:
            errors.append(f"summary claim {summary_claim!r} != recomputed verdict "
                          f"{report['verdict_recomputed']!r} (fabricated/stale summary)")
    report["errors"] = errors
    return errors, report


def load_src():
    ledger = json.loads((SRC / "ledger.json").read_text())
    results = json.loads((SRC / "results.json").read_text())
    decks = {p.stem: p.read_text(errors="replace") for p in (SRC / "decks").glob("*.spice")}
    logs = {p.stem: p.read_text(errors="replace") for p in (SRC / "logs").glob("*.log")}
    return ledger, results, decks, logs


if __name__ == "__main__":
    errors, report = verify(*load_src())
    (HERE / "replay.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))
    print("ERRORS:", errors if errors else "none")
    raise SystemExit(1 if errors else 0)
