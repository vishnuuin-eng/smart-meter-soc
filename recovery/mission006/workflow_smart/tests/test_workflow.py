"""Unit tests for slice D contracts/workflow.

The evaluator here is an analytic mock (square-law-ish), used ONLY to
test contract behaviour fast. It is not electrical evidence; that comes
from code/run_holdout.py on ngspice/GF180. Run:
  python3 -m unittest discover -s tests -v   (from workflow_smart/)
"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "code"))

from contracts import (Budget, BudgetExhausted, ContractError, EvalResult,
                       Sizing, TaskSpec, accept)
from workflow import (NOMINAL, LearnedInitializer, assert_disjoint, solve)


def mock_evaluator(task, sizing):
    vov = max(task.vg_v - 0.65, 0.05)
    id_a = 2.0e-4 * (sizing.w_um / sizing.l_um) * vov ** 2 \
        * (1.0 - 0.001 * (task.temp_c - 27.0))
    gm = 2.0 * id_a / vov
    gds = id_a * 0.02 / sizing.l_um
    return EvalResult(id_a=id_a, gm_s=gm, gds_s=gds,
                      vdsat_v=vov, vth_v=0.65)


def make_task(task_id="t", id_target=1e-4, vg=1.0, temp=27.0):
    return TaskSpec(task_id=task_id, id_target_a=id_target, vg_v=vg,
                    vd_v=1.65, temp_c=temp, gm_id_min_per_v=5.0,
                    rout_min_ohm=2e5)


class TestContracts(unittest.TestCase):
    def test_nan_and_inf_rejected_everywhere(self):
        for bad in (float("nan"), float("inf")):
            with self.assertRaises(ContractError):
                Sizing(w_um=bad, l_um=1.0)
            with self.assertRaises(ContractError):
                make_task(id_target=bad)
            with self.assertRaises(ContractError):
                EvalResult(id_a=bad, gm_s=1e-3, gds_s=1e-6,
                           vdsat_v=0.3, vth_v=0.65)

    def test_bounds_rejected(self):
        with self.assertRaises(ContractError):
            Sizing(w_um=1e6, l_um=1.0)
        with self.assertRaises(ContractError):
            Sizing(w_um=10.0, l_um=0.01)

    def test_budget_is_hard_cap(self):
        b = Budget(cap=2)
        b.spend(); b.spend()
        with self.assertRaises(BudgetExhausted):
            b.spend()
        self.assertEqual(b.spent, 2)

    def test_acceptance_must_fail_controls(self):
        task = make_task()
        good = Sizing(w_um=4.08, l_um=1.0)  # mock Id ~= 1e-4 at Vg=1.0
        self.assertTrue(accept(task, good,
                               mock_evaluator(task, good)).passed)
        shrunk = Sizing(w_um=3.0, l_um=1.0)  # Id far below target
        verdict = accept(task, shrunk, mock_evaluator(task, shrunk))
        self.assertFalse(verdict.passed)
        self.assertFalse(verdict.checks["id_within_tol"])


class TestWorkflow(unittest.TestCase):
    def _trained(self):
        tasks, labels = [], []
        for i, (it, vg, temp) in enumerate([
                (5e-5, 0.9, -20.0), (1e-4, 1.0, 27.0), (2e-4, 1.1, 85.0),
                (8e-5, 0.95, 27.0), (1.5e-4, 1.05, 50.0),
                (6e-5, 0.9, 85.0), (1.2e-4, 1.15, -20.0),
                (9e-5, 1.0, 60.0)]):
            t = make_task(f"seen-{i}", it, vg, temp)
            rec = solve(t, NOMINAL, 36, mock_evaluator, "train",
                        stop_at_first_feasible=False)
            tasks.append(t); labels.append(rec.final_sizing)
        return tasks, LearnedInitializer.train(tasks, labels)

    def test_equal_budget_accounting(self):
        _, model = self._trained()
        task = make_task("holdout-x", 1.1e-4, 1.02, 40.0)
        pred, _ = model.predict(task)
        for start in (NOMINAL, pred):
            rec = solve(task, start, 14, mock_evaluator, "m")
            self.assertLessEqual(rec.queries, 14)
            self.assertEqual(rec.budget_cap, 14)

    def test_domain_fence_abstains_far_outside(self):
        _, model = self._trained()
        far = make_task("far", 5e-3, 1.0, 27.0)  # Id way beyond training
        pred, extrap = model.predict(far)
        self.assertIsNone(pred)
        self.assertTrue(extrap)

    def test_freeze_hash_changes_with_labels(self):
        tasks, model = self._trained()
        other = LearnedInitializer.train(
            tasks, [Sizing(w_um=20.0, l_um=2.0)] * len(tasks))
        self.assertNotEqual(model.freeze_hash, other.freeze_hash)

    def test_disjointness_assertion(self):
        seen = [make_task("seen-0")]
        with self.assertRaises(ContractError):
            assert_disjoint(seen, [make_task("holdout-0")])  # same conditions
        assert_disjoint(seen, [make_task("holdout-1", 2e-4, 1.1, 50.0)])

    def test_solver_respects_cap_under_mock(self):
        task = make_task("hard", 3e-4, 0.85, 85.0)
        rec = solve(task, NOMINAL, 5, mock_evaluator, "m")
        self.assertLessEqual(rec.queries, 5)


if __name__ == "__main__":
    unittest.main()
