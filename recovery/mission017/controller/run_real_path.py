#!/usr/bin/env python3
"""Real execution path for the Mission 017 corrected controller.

The controller drives actual ngspice decks (autonomy014
``ngspice_adapter.run_deck``, loaded by path, not copied) for the RC
recovery loop first demonstrated in autonomy016 ``run_evidence``:
vout at t=1us must reach >= 0.60 V; strategies lower R (tau = RC,
C = 1nF).  The verifier is the independent analytic 1-exp(-t/RC)
cross-check returning a literal bool.  Each deck is reserved at
cost_sims=1 before launch against max_sims=2 (exact boundary);
the initial r=3000 observation deck is run by the caller and is
disclosed as outside the controller ledger.

Writes evidence.json beside this file.  If ngspice is missing the
adapter returns ABSTAIN and the controller stops without a pass --
that outcome is reported, not hidden.
"""
import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from recovery_controller import RecoveryController  # noqa: E402


def _load_adapter():
    path = os.path.join(REC, "autonomy014", "aeic",
                        "ngspice_adapter.py")
    spec = importlib.util.spec_from_file_location(
        "aeic014_ngspice_adapter_m017", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def deck(r_ohm):
    return (f"RC recovery step\n"
            f"V1 in 0 PULSE(0 1 0 1n 1n 20u 40u)\n"
            f"R1 in out {r_ohm:.6g}\nC1 out 0 1e-9\n"
            f".tran 10n 3u\n"
            f".meas tran vout_1us FIND v(out) AT=1e-6\n.end\n")


def main():
    adapter = _load_adapter()

    def experiment(strategy):
        r_ohm = strategy["params"]["r_ohm"]
        res = adapter.run_deck(deck(r_ohm))
        metric = res.get("measurements", {}).get("vout_1us")
        defects = list(res.get("defects", []))
        # A measured-but-below-gate deck is an eligible failing
        # measurement; defects are only carried when the deck itself
        # failed to produce a trustworthy number.
        if res["status"] == "OK" and metric is not None:
            defects = []
        return {"status": res["status"], "metric_value": metric,
                "r_ohm": r_ohm, "cost_sims": 1,
                "deck_sha256": res["deck_sha256"],
                "tool_version": res.get("tool_version"),
                "defects": defects, "missing": [],
                "evidence_complete": metric is not None,
                "permissions_cleared": True}

    def verifier(obs):
        expected = 1.0 - math.exp(-1e-6 / (obs["r_ohm"] * 1e-9))
        rel = abs(obs["metric_value"] - expected) / expected
        return {"passed": bool(rel < 0.01),
                "method": "analytic 1-exp(-t/RC) cross-check",
                "detail": f"expected {expected:.6f} rel_err {rel:.2e}"}

    initial = experiment({"name": "initial_r3000",
                          "params": {"r_ohm": 3000.0}})
    ctl = RecoveryController(
        {"metric": "vout_1us_v", "threshold": 0.60, "direction": "ge"},
        strategies=[{"name": "r_2000", "params": {"r_ohm": 2000.0},
                     "cost_sims": 1},
                    {"name": "r_1000", "params": {"r_ohm": 1000.0},
                     "cost_sims": 1},
                    {"name": "r_500", "params": {"r_ohm": 500.0},
                     "cost_sims": 1}],
        max_sims=2, verifier=verifier)
    if initial["metric_value"] is None:
        rep = ctl.run({"status": initial["status"],
                       "metric_value": None,
                       "defects": initial["defects"]}, experiment)
    else:
        rep = ctl.run({"status": "FAIL",
                       "metric_value": initial["metric_value"],
                       "defects": ["vout_1us below 0.60V gate: tau "
                                   "too large"]},
                      experiment)
    evidence = {
        "path": "mission017 corrected RecoveryController -> "
                "autonomy014 ngspice_adapter.run_deck (real ngspice)",
        "initial_deck_outside_controller_ledger": {
            "r_ohm": 3000.0, "metric_value": initial["metric_value"],
            "status": initial["status"],
            "tool_version": initial["tool_version"]},
        "report": rep,
    }
    with open(os.path.join(HERE, "evidence.json"), "w") as f:
        json.dump(evidence, f, indent=1, sort_keys=True,
                  allow_nan=False)
    print(json.dumps({
        "status": rep["status"],
        "metric_history": rep["metric_history"],
        "experiments_executed": rep["experiments_executed"],
        "sims_spent": rep["sims_spent"], "max_sims": rep["max_sims"],
        "ledger": [(e["strategy"], e["state"], e["charged_sims"])
                   for e in rep["ledger"]],
        "verifier_state": rep["verifier_state"],
        "audit_chain_intact": rep["audit_chain_intact"]}, indent=1))
    return 0 if rep["status"] == "VERIFIED_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
