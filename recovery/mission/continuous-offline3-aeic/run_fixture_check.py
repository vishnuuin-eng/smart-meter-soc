#!/usr/bin/env python3
"""Offline evidence runner: UNREGISTERED dxmax evaluator vs REG C05
MC120 fixture, plus naive K=r / K=1+r failure demonstration and the
historical-gate reachability verdict. Pure python, no simulation.
Writes fixture_check_results.json next to this file.
"""
import json
import statistics
from pathlib import Path

from dxmax_sc_offset import check_reachability, sigma_report
from test_dxmax_sc_offset import (INTERCEPTS_UV, fixture_path, ols,
                                  predict_dxmax_uv, rows_of,
                                  verify_fixture)

HERE = Path(__file__).resolve().parent


def main():
    data = verify_fixture(fixture_path())
    out = {"label": "UNREGISTERED", "fixture": "REG-C05-MC120",
           "evidence": "[M] existing draws / [E] model form; CPA unknown",
           "conditions": {}}
    for cond in ("tt", "cold"):
        rows = rows_of(data, cond)
        xs = [r["offset_mv"] for r in rows]
        entry = {"n": len(rows), "parity_ols": [], "prediction_err_uv": {}}
        for parity in (0, 1):
            slope, intercept, resid = ols(
                xs, [r["dx_err_uv"][parity] for r in rows])
            entry["parity_ols"].append(
                {"parity": parity, "slope_uv_per_mv": slope,
                 "intercept_uv": intercept,
                 "spec_intercept_uv": INTERCEPTS_UV[cond][parity],
                 "resid_max_uv": resid})
        for name, k in (("evaluator_K_formula", None),
                        ("naive_K_eq_r", 500.0),
                        ("naive_K_eq_1_plus_r", 1500.0)):
            errs = [abs(predict_dxmax_uv(r["offset_mv"], cond,
                                         k_uv_per_mv=k)
                        - r["dx_err_absmax_uv"]) for r in rows]
            entry["prediction_err_uv"][name] = {
                "mean_abs": statistics.mean(errs), "max_abs": max(errs),
                "passes_spec_thresholds_mean15_max25":
                    statistics.mean(errs) <= 15.0 and max(errs) <= 25.0}
        rep = sigma_report(xs, gate=0.70 if cond == "tt" else None)
        entry["offset_sigma"] = {
            k: rep[k] for k in ("n", "mean", "sigma_sample_ddof1",
                                "sigma_population_ddof0", "sigma_ci")}
        out["conditions"][cond] = entry
        e = entry["prediction_err_uv"]
        print(f"{cond}: evaluator err mean {e['evaluator_K_formula']['mean_abs']:.3f} "
              f"max {e['evaluator_K_formula']['max_abs']:.3f} uV | "
              f"naive K=r mean {e['naive_K_eq_r']['mean_abs']:.1f} "
              f"max {e['naive_K_eq_r']['max_abs']:.1f} | "
              f"naive K=1+r mean {e['naive_K_eq_1_plus_r']['mean_abs']:.1f} "
              f"max {e['naive_K_eq_1_plus_r']['max_abs']:.1f} uV")
    hist = check_reachability(500.0, 666.6, -0.662, 0.954, 3.0, 15.0)
    out["historical_gate"] = {
        "budget_uv": hist.budget_uv, "required_uv": hist.required_uv,
        "verdict": hist.verdict, "systematic_uv": hist.systematic_uv,
        "random_3sigma_uv": hist.random_uv, "dynamic_uv": hist.dynamic_uv}
    print(f"historical cold gate: budget {hist.budget_uv:.0f} uV vs "
          f"required {hist.required_uv:.1f} uV -> {hist.verdict}")
    (HERE / "fixture_check_results.json").write_text(
        json.dumps(out, indent=2) + "\n")
    print("wrote fixture_check_results.json (UNREGISTERED, offline only)")


if __name__ == "__main__":
    main()
