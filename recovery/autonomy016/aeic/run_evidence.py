#!/usr/bin/env python3
"""AUTONOMY-016 evidence run -> evidence/results.json.

Runs the capability verification harness (all 12 capabilities
executed on real inputs) plus recovery-controller demos, including
one loop whose experiments are real ngspice decks (014 adapter,
reused) with an independent analytic verifier. Deterministic except
for the ngspice runs themselves (known-answer RC). Blockers stay
12 open / 0 retired; system_ready stays False; production not
approved. No push, no ZIP (per task).
"""
import json
import math
import os
import tempfile

from capability_harness import run_capability_harness, validate_results
from recovery_controller import RecoveryController
from reuse016 import mod014

ngspice014 = mod014("ngspice_adapter")  # autonomy014/aeic, reused
HERE = os.path.dirname(os.path.abspath(__file__))
GOAL = {"metric": "d_error_uv", "threshold": 500.0, "direction": "le"}


def _strat(name, cost=4, **params):
    return {"name": name, "params": params, "cost_sims": cost}


def demo_converging():
    values = {"scale_core": 700.0, "delay_chop": 320.0}
    ctl = RecoveryController(
        GOAL, strategies=[_strat(n) for n in values],
        verifier=lambda o: {"passed": o["metric_value"] <= 500,
                            "method": "independent_recompute"})
    return ctl.run({"status": "FAIL", "metric_value": 900.0,
                    "defects": ["settling D error 900uV > 500uV gate"]},
                   lambda s: {"status": "OK",
                              "metric_value": values[s["name"]]})


def demo_ngspice_rc_recovery():
    """Real-tool loop: vout at fixed t=1us must reach >=0.60 V.
    Strategies lower R (tau=RC, C=1nF); verifier is the analytic
    1-exp(-t/RC) cross-check, independent of the deck measurement."""
    def deck(r_ohm):
        return (f"RC recovery step\n"
                f"V1 in 0 PULSE(0 1 0 1n 1n 20u 40u)\n"
                f"R1 in out {r_ohm:.6g}\nC1 out 0 1e-9\n"
                f".tran 10n 3u\n"
                f".meas tran vout_1us FIND v(out) AT=1e-6\n.end\n")

    def experiment(strategy):
        r_ohm = strategy["params"]["r_ohm"]
        res = ngspice014.run_deck(deck(r_ohm))
        return {"status": res["status"],
                "metric_value": res.get("measurements", {})
                .get("vout_1us"),
                "r_ohm": r_ohm, "cost_sims": 1,
                "deck_sha256": res["deck_sha256"],
                "tool_version": res.get("tool_version"),
                "defects": res.get("defects", [])}

    def verifier(obs):
        expected = 1.0 - math.exp(-1e-6 / (obs["r_ohm"] * 1e-9))
        rel = abs(obs["metric_value"] - expected) / expected
        return {"passed": rel < 0.01,
                "method": "analytic 1-exp(-t/RC) cross-check",
                "detail": f"expected {expected:.6f} rel_err {rel:.2e}"}

    initial = experiment(_strat("initial_r3000", r_ohm=3000.0))
    ctl = RecoveryController(
        {"metric": "vout_1us_v", "threshold": 0.60, "direction": "ge"},
        strategies=[_strat("r_2000", cost=1, r_ohm=2000.0),
                    _strat("r_1000", cost=1, r_ohm=1000.0),
                    _strat("r_500", cost=1, r_ohm=500.0)],
        max_sims=8, verifier=verifier)
    rep = ctl.run({"status": "FAIL",
                   "metric_value": initial["metric_value"],
                   "defects": ["vout_1us below 0.60V gate: tau too "
                               "large (convergence of RC step)"]},
                  experiment)
    rep["initial_r_ohm"] = 3000.0
    return rep


def demo_stall_and_oscillation():
    ctl = RecoveryController(
        GOAL, strategies=[_strat(f"s{i}") for i in range(6)],
        stall_window=3, stall_epsilon=5.0)
    seq = iter([895.0, 893.0, 892.0, 891.0, 890.0, 889.0])
    stall = ctl.run({"status": "FAIL", "metric_value": 900.0,
                     "defects": ["flat metric"]},
                    lambda s: {"status": "FAIL",
                               "metric_value": next(seq)})
    ctl2 = RecoveryController(
        GOAL, strategies=[_strat(f"s{i}") for i in range(8)],
        stall_window=99, stall_epsilon=0.0)
    seq2 = iter([700.0, 850.0, 690.0, 860.0, 680.0, 870.0])
    osc = ctl2.run({"status": "FAIL", "metric_value": 900.0,
                    "defects": ["sign flips with sizing"]},
                   lambda s: {"status": "FAIL",
                              "metric_value": next(seq2)})
    return {"stall": stall, "oscillation": osc}


def demo_resume():
    values = {"a": 800.0, "b": 650.0, "c": 300.0}
    calls = []

    def experiment(s):
        calls.append(s["name"])
        return {"status": "FAIL" if values[s["name"]] > 500 else "OK",
                "metric_value": values[s["name"]]}

    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "ckpt.json")
        ctl = RecoveryController(
            GOAL, strategies=[_strat(n) for n in values],
            max_experiments=1, checkpoint_path=path,
            verifier=lambda o: {"passed": True, "method": "recompute"})
        first = ctl.run({"status": "FAIL", "metric_value": 900.0,
                         "defects": ["D error"]}, experiment)
        ctl2 = RecoveryController.resume(
            path, verifier=lambda o: {"passed": True,
                                      "method": "recompute"})
        ctl2.max_experiments = 6
        second = ctl2.run(None, experiment)
    return {"first_status": first["status"],
            "resumed_status": second["status"],
            "experiment_call_order": calls,
            "repeated_experiment": len(calls) != len(set(calls)),
            "total_experiments": second["experiments_executed"],
            "audit_chain_intact": second["audit_chain_intact"]}


def demo_guards():
    reserved = RecoveryController(
        GOAL, strategies=[_strat("a")],
        context="POR42 execution approval").run(
        {"status": "FAIL", "metric_value": 900.0, "defects": []},
        lambda s: {"status": "OK", "metric_value": 1.0})
    nan = RecoveryController(GOAL, strategies=[_strat("a")]).run(
        {"status": "FAIL", "metric_value": float("nan"),
         "defects": ["nan measurement"]},
        lambda s: {"status": "OK", "metric_value": 1.0})
    dup_calls = []
    dup = _strat("same", width=2.0)
    dup_rep = RecoveryController(
        GOAL, strategies=[dup, dict(dup), _strat("other", width=2.0)],
        stall_window=99).run(
        {"status": "FAIL", "metric_value": 900.0, "defects": ["x"]},
        lambda s: (dup_calls.append(s["name"]),
                   {"status": "FAIL", "metric_value": 800.0})[1])
    return {"reserved_gate": {"status": reserved["status"],
                              "experiments_executed":
                              reserved["experiments_executed"]},
            "nan_metric": {"status": nan["status"],
                           "experiments_executed":
                           nan["experiments_executed"]},
            "identical_retry": {
                "executed": dup_calls,
                "refused_cycles": sum(
                    1 for c in dup_rep["cycles"]
                    if c["experiment"].get("refused_identical"))}}


def main():
    results = run_capability_harness()
    results["recovery_controller_demos"] = {
        "converging_verified": demo_converging(),
        "ngspice_rc_recovery": demo_ngspice_rc_recovery(),
        **demo_stall_and_oscillation(),
        "checkpoint_resume": demo_resume(),
        "guards": demo_guards(),
    }
    results["validate_defects"] = validate_results(results)
    ev = os.path.join(HERE, "evidence")
    os.makedirs(ev, exist_ok=True)
    with open(os.path.join(ev, "results.json"), "w") as f:
        json.dump(results, f, indent=1, sort_keys=True,
                  allow_nan=False)
    print(json.dumps({
        "classification_counts": results["classification_counts"],
        "system_ready": results["system_ready"],
        "blockers": results["blockers"],
        "checks": f"{sum(c['checks_passed'] for c in results['capabilities'])}"
                  f"/{sum(c['checks_total'] for c in results['capabilities'])}",
        "negative_controls_caught": {
            k: v["caught"]
            for k, v in results["negative_controls"].items()},
        "controller_demos": {
            k: (v.get("status") if isinstance(v, dict) else v)
            for k, v in results["recovery_controller_demos"].items()},
        "validate_defects": results["validate_defects"]}, indent=1))
    return results


if __name__ == "__main__":
    main()
