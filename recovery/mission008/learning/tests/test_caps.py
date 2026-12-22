"""Contract tests for Mission 008 slice C. Analytic mock objective,
labelled as such: budget/cache/cheap-label/statistics behaviour only,
NOT electrical evidence. Run: python3 -m unittest discover -s tests
(from the learning/ directory)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "code"))
from run_experiment import (CachedObjective, cheap_label_from_full,  # noqa: E402
                            holm, mcnemar)
from optimizer import strong_optimize  # noqa: E402

BOUNDS = [(-2.0, 2.0), (-2.0, 2.0)]


def bowl(x):
    pen = (x[0] - 0.7) ** 2 + (x[1] + 0.4) ** 2
    return pen, pen < 0.01


def never(x):
    return (x[0] ** 2 + x[1] ** 2 + 1.0, False)


class TestCaps(unittest.TestCase):
    def test_budget_never_exceeded_each_cap(self):
        for cap in (20, 40, 80, 160):
            rec = strong_optimize(never, BOUNDS, cap, seed=11)
            self.assertEqual(rec.queries, cap)
            self.assertIsNone(rec.evals_to_first_feasible)

    def test_truncation_of_long_run_is_not_small_cap_run(self):
        # DE phase = 80% of cap: cap-20 run switches to NM at query 17,
        # cap-160 run is still in DE. Sequences must diverge, which is
        # why the experiment runs each cap separately.
        small = strong_optimize(never, BOUNDS, 20, seed=12)
        big = strong_optimize(never, BOUNDS, 160, seed=12)
        self.assertEqual([h[1] for h in small.history[:16]],
                         [h[1] for h in big.history[:16]])
        self.assertNotEqual([h[1] for h in small.history[16:20]],
                            [h[1] for h in big.history[16:20]])

    def test_cache_preserves_sequence_and_queries(self):
        calls = {"n": 0}

        def counting(x):
            calls["n"] += 1
            return bowl(x)

        cached = CachedObjective(counting)
        a = strong_optimize(cached, BOUNDS, 40, seed=13,
                            init_x=[0.0, 0.0])
        calls_after_a = calls["n"]
        b = strong_optimize(cached, BOUNDS, 40, seed=13,
                            init_x=[0.0, 0.0])
        plain = strong_optimize(bowl, BOUNDS, 40, seed=13,
                                init_x=[0.0, 0.0])
        for rec in (a, b):
            self.assertEqual(rec.queries, plain.queries)
            self.assertEqual(rec.evals_to_first_feasible,
                             plain.evals_to_first_feasible)
            self.assertEqual(rec.best_x, plain.best_x)
            self.assertEqual([h[1] for h in rec.history],
                             [h[1] for h in plain.history])
        # Second run fully served from cache, queries still counted.
        self.assertEqual(calls["n"], calls_after_a)
        self.assertGreater(cached.hits, 0)

    def test_cheap_label_matches_early_stop_run(self):
        full = strong_optimize(bowl, BOUNDS, 60, seed=14, init_x=[0.0, 0.0],
                               stop_at_first_feasible=False)
        label, cost, feas = cheap_label_from_full(full)
        early = strong_optimize(bowl, BOUNDS, 60, seed=14,
                                init_x=[0.0, 0.0],
                                stop_at_first_feasible=True)
        self.assertTrue(feas)
        self.assertEqual(cost, early.queries)
        self.assertAlmostEqual(label.w_um,
                               min(max(2.718281828 ** early.best_x[0], 1.0),
                                   100.0), places=6)

    def test_cheap_label_never_feasible_costs_cap(self):
        full = strong_optimize(never, BOUNDS, 60, seed=15,
                               stop_at_first_feasible=False)
        _label, cost, feas = cheap_label_from_full(full)
        self.assertEqual(cost, 60)
        self.assertFalse(feas)

    def test_holm_and_mcnemar(self):
        self.assertEqual(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
        self.assertEqual(mcnemar(0, 0), 1.0)
        self.assertAlmostEqual(mcnemar(17, 0), 2 / 2 ** 17)


if __name__ == "__main__":
    unittest.main()
