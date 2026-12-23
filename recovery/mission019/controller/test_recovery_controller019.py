#!/usr/bin/env python3
"""Mission019 controller tests: adapter NOT_QUALIFIED is decisive.

An adapter observation with qualification NOT_QUALIFIED /
measurement_valid False / nonempty defects must never pass, even with
a passing metric and an always-True outer verifier; a fresh passing
observation or checkpoint restart cannot override the quarantine.
Valid measured failure (incl. negative D) stays eligible-failing.
Run: python3 -m unittest test_recovery_controller019 -v"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recovery_controller import RecoveryController

GOAL = {"metric": "absD_uv", "direction": "le", "threshold": 500}
INIT = {"status": "FAIL", "metric_value": 715,
        "defects": ["settling D error exceeds 500uV gate"]}
PASSING = {"status": "OK", "metric_value": 100, "defects": [],
           "evidence_complete": True, "permissions_cleared": True}
PASS_STATUSES = ("VERIFIED_PASS", "UNVERIFIED_PASS")


def strat(name):
    return {"name": name, "params": {}, "cost_sims": 1}


def adapter_obs(metric=400.0, signed=None, qual="NOT_QUALIFIED",
                measurement_valid=False, defects=("bad unit mV",),
                status="FAIL", **over):
    obs = {"status": status, "metric_value": metric,
           "signed_metric_value": metric if signed is None else signed,
           "cost_sims": 1, "defects": list(defects), "missing": [],
           "evidence_complete": True, "permissions_cleared": True,
           "measurement_valid": measurement_valid,
           "adapter": {"launch_id": "L1",
                       "measurement_valid": measurement_valid,
                       "qualification": {
                           "status": qual,
                           "qualified": qual == "QUALIFIED_SCREEN",
                           "measurement_valid": measurement_valid,
                           "errors": list(defects)}}}
    obs.update(over)
    return obs


class Harness:
    def __init__(self, results, checkpoint_path=None):
        self.results = list(results)
        self.calls, self.vcalls = [], []
        self.ctl = RecoveryController(
            GOAL, strategies=[strat("A"), strat("B")], max_sims=4,
            verifier=self._verifier, checkpoint_path=checkpoint_path)

    def _verifier(self, obs):
        self.vcalls.append(1)
        return {"passed": True, "method": "always-True outer"}

    def exp(self, strategy):
        self.calls.append(strategy["name"])
        return self.results.pop(0)


class TestDecisiveRejection(unittest.TestCase):
    def test_not_qualified_broken_never_passes(self):
        h = Harness([adapter_obs()])
        rep = h.ctl.run(INIT, h.exp)
        self.assertEqual(rep["status"], "DEFECT_INVALID_OBSERVATION")
        self.assertEqual(h.calls, ["A"])       # B never dispatched
        self.assertEqual(h.vcalls, [])         # outer verifier not asked

    def test_not_qualified_variants_never_pass(self):
        variants = [
            adapter_obs(status="OK", defects=()),          # defects hidden
            adapter_obs(measurement_valid=True),           # valid but
            # NOT_QUALIFIED with passing metric: inconsistent
            adapter_obs(evidence_complete=None),
            adapter_obs(permissions_cleared=None),
            adapter_obs(adapter={"qualification": {"status": "MAYBE"}}),
            adapter_obs(adapter={}),                       # no qualification
            adapter_obs(adapter="nope"),
            adapter_obs(qual="QUALIFIED_SCREEN",
                        measurement_valid=False, defects=()),
            adapter_obs(qual="QUALIFIED_SCREEN", measurement_valid=True,
                        defects=("hidden defect",), status="OK"),
        ]
        # evidence/permissions absent entirely (adapter present)
        obs = adapter_obs()
        del obs["evidence_complete"]
        variants.append(obs)
        obs = adapter_obs()
        del obs["permissions_cleared"]
        variants.append(obs)
        for obs in variants:
            with self.subTest(obs=str(obs)[:80]):
                h = Harness([obs])
                rep = h.ctl.run(INIT, h.exp)
                self.assertNotIn(rep["status"], PASS_STATUSES)
                self.assertEqual(h.calls, ["A"])

    def test_initial_adapter_obs_also_decisive(self):
        h = Harness([adapter_obs(metric=100.0, qual="QUALIFIED_SCREEN",
                                 measurement_valid=True, defects=(),
                                 status="OK")])
        rep = h.ctl.run(adapter_obs(), h.exp)   # broken initial obs
        self.assertNotIn(rep["status"], PASS_STATUSES)
        self.assertEqual(h.calls, [])

    def test_fresh_passing_and_restart_cannot_override(self):
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "ckpt.json")
            h = Harness([adapter_obs()], checkpoint_path=path)
            first = h.ctl.run(INIT, h.exp)
            self.assertEqual(first["status"], "DEFECT_INVALID_OBSERVATION")
            for initial in (None, PASSING):
                rep = h.ctl.run(initial, h.exp)
                self.assertEqual(rep["status"], first["status"])
                self.assertEqual(h.calls, ["A"])
            ctl2 = RecoveryController.resume(
                path, verifier=lambda o: {"passed": True, "method": "new"})
            rep = ctl2.run(PASSING, h.exp)
            self.assertEqual(rep["status"], first["status"])
            self.assertEqual(h.calls, ["A"])    # zero new launches
            self.assertEqual(rep["sims_spent"], first["sims_spent"])


class TestValidFailureAndNegativeD(unittest.TestCase):
    def test_negative_d_valid_failure_continues_then_passes(self):
        # D = -600 uV: |D| metric 600 fails le-500, measurement valid.
        h = Harness([
            adapter_obs(metric=600.0, signed=-600.0,
                        measurement_valid=True,
                        defects=("|metric| 600.0 > gate 500.0 "
                                 "(signed D -600.0)",)),
            adapter_obs(metric=450.0, signed=-450.0,
                        qual="QUALIFIED_SCREEN", measurement_valid=True,
                        defects=(), status="OK")])
        rep = h.ctl.run(INIT, h.exp)
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(h.calls, ["A", "B"])
        self.assertEqual(rep["sims_spent"], 2)

    def test_signed_inconsistent_with_metric_quarantined(self):
        # Old-style signed metric -600 would pass le-500; adapter obs
        # must carry |D|, so this is contradictory evidence.
        h = Harness([adapter_obs(metric=-600.0, signed=-600.0,
                                 measurement_valid=True, defects=(),
                                 status="OK", qual="QUALIFIED_SCREEN")])
        rep = h.ctl.run(INIT, h.exp)
        self.assertNotIn(rep["status"], PASS_STATUSES)
        self.assertEqual(rep["status"], "DEFECT_INVALID_OBSERVATION")

    def test_qualified_adapter_pass_control(self):
        h = Harness([adapter_obs(metric=400.0, signed=-400.0,
                                 qual="QUALIFIED_SCREEN",
                                 measurement_valid=True, defects=(),
                                 status="OK")])
        rep = h.ctl.run(INIT, h.exp)
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(h.vcalls, [1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
