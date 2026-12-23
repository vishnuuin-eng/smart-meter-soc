#!/usr/bin/env python3
"""Mission019 integration (replaces the flawed Mission018 adapter test,
whose request used measurement.name and a provenance list, so it never
launched successfully and proved nothing about restart debit/gate).

Valid request (measurement.id, provenance.inputs), successful fake
control with persisted debit, reopen state changing ONLY the gate to
"POR42 owner gate": exact AdapterRefusal gate reason, unchanged spend,
zero additional calls. Plus adapter->controller decisive wiring.
Offline, counting fakes, 0 sims.
Run: python3 -m unittest test_integration019 -v"""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "controller"))
from gf180_adapter import GF180Adapter, CountingFakeLauncher, AdapterRefusal
import recovery_controller as rc

VERIFIER = lambda req, res: {"passed": True,
                             "method": "independent D recompute"}


def make_request(deck):
    return {"name": "diag_s105_ff125",
            "measurement": {"id": "D_pair_mean", "unit": "uV"},
            "evidence_complete": True,
            "permission": {"disposition": "cleared"},
            "provenance": {"inputs": [{
                "path": str(deck),
                "sha256": hashlib.sha256(deck.read_bytes()).hexdigest()}]},
            "gate": {"max_abs": 500.0}}


def make_result(req, deck, metric=-450.0):
    return {"rc": 0, "metric_value": metric, "evidence_complete": True,
            "permission": {"disposition": "cleared"},
            "measurement": dict(req["measurement"]),
            "provenance": req["provenance"],
            "verifier": {"method": "producer check", "level": "independent",
                         "passed": True, "module_path": str(deck),
                         "module_sha256": hashlib.sha256(
                             deck.read_bytes()).hexdigest()}}


class TestIntegration019(unittest.TestCase):
    def test_gate_blocks_after_restart_exact_reason(self):
        with tempfile.TemporaryDirectory() as td:
            deck = Path(td) / "deck.spice"
            deck.write_text("deck\n")
            state = str(Path(td) / "adapter.json")
            req = make_request(deck)
            launcher = CountingFakeLauncher(
                [make_result(req, deck), make_result(req, deck)])
            a1 = GF180Adapter(launcher, max_launches=12, state_path=state,
                              gate_checker=lambda: "cleared",
                              independent_verifier=VERIFIER)
            obs = a1.launch(req)                     # successful control
            self.assertEqual(obs["status"], "OK")
            self.assertEqual(obs["adapter"]["qualification"]["status"],
                             "QUALIFIED_SCREEN")
            self.assertEqual((launcher.calls, a1.spent), (1, 1))
            # Reopen the same persisted state; change ONLY the gate.
            a2 = GF180Adapter(launcher, max_launches=12, state_path=state,
                              gate_checker=lambda: "POR42 owner gate",
                              independent_verifier=VERIFIER)
            self.assertEqual(a2.spent, 1)            # debit persisted
            with self.assertRaises(AdapterRefusal) as cm:
                a2.launch(dict(req, name="after-restart"))
            self.assertEqual(
                cm.exception.reasons,
                ["gate not cleared at launch boundary: 'POR42 owner gate'"])
            self.assertEqual(a2.spent, 1)            # unchanged spend
            self.assertEqual(launcher.calls, 1)      # zero additional calls

    def test_adapter_broken_measurement_never_passes_controller(self):
        with tempfile.TemporaryDirectory() as td:
            deck = Path(td) / "deck.spice"
            deck.write_text("deck\n")
            req = make_request(deck)
            broken = make_result(req, deck, metric=400.0)
            broken["measurement"] = {"id": "D_pair_mean", "unit": "mV"}
            launcher = CountingFakeLauncher([broken])
            ad = GF180Adapter(launcher, gate_checker=lambda: "cleared",
                              independent_verifier=VERIFIER)
            ctl = rc.RecoveryController(
                {"metric": "absD_uv", "direction": "le", "threshold": 500},
                strategies=[{"name": "A", "params": {}, "cost_sims": 1},
                            {"name": "B", "params": {}, "cost_sims": 1}],
                max_sims=4, verifier=lambda o: {
                    "passed": True, "method": "always-True outer"})
            rep = ctl.run({"status": "FAIL", "metric_value": 715,
                           "defects": ["settling D error exceeds gate"]},
                          ad.as_experiment_fn(req))
            self.assertEqual(rep["status"], "DEFECT_INVALID_OBSERVATION")
            self.assertEqual((launcher.calls, ad.spent), (1, 1))
            self.assertEqual(rep["sims_spent"], 1)

    def test_valid_negative_failure_then_qualified_pass(self):
        with tempfile.TemporaryDirectory() as td:
            deck = Path(td) / "deck.spice"
            deck.write_text("deck\n")
            req = make_request(deck)
            launcher = CountingFakeLauncher(
                [make_result(req, deck, metric=-600.0),   # valid failure
                 make_result(req, deck, metric=-450.0)])  # qualified
            ad = GF180Adapter(launcher, gate_checker=lambda: "cleared",
                              independent_verifier=VERIFIER)
            ctl = rc.RecoveryController(
                {"metric": "absD_uv", "direction": "le", "threshold": 500},
                strategies=[{"name": "A", "params": {}, "cost_sims": 1},
                            {"name": "B", "params": {}, "cost_sims": 1}],
                max_sims=4, verifier=lambda o: {
                    "passed": True, "method": "outer independent"})
            rep = ctl.run({"status": "FAIL", "metric_value": 715,
                           "defects": ["settling D error exceeds gate"]},
                          ad.as_experiment_fn(req))
            self.assertEqual(rep["status"], "VERIFIED_PASS")
            self.assertEqual((launcher.calls, ad.spent), (2, 2))
            self.assertEqual(rep["sims_spent"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
