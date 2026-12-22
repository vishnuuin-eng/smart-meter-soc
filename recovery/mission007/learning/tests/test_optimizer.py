"""Contract tests for the strong optimizer. Analytic mock objective,
labelled as such: these test budget/init/stopping behaviour only and are
NOT electrical evidence. Run: python3 -m unittest discover -s tests
(from the learning/ directory)."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "code"))
from optimizer import strong_optimize  # noqa: E402

BOUNDS = [(-2.0, 2.0), (-2.0, 2.0)]


def bowl(x):
    pen = (x[0] - 0.7) ** 2 + (x[1] + 0.4) ** 2
    return pen, pen < 0.01


class TestStrongOptimizer(unittest.TestCase):
    def test_budget_never_exceeded(self):
        rec = strong_optimize(bowl, BOUNDS, 25, seed=1,
                              stop_at_first_feasible=False)
        self.assertLessEqual(rec.queries, 25)

    def test_finds_feasible_and_stops(self):
        rec = strong_optimize(bowl, BOUNDS, 60, seed=2)
        self.assertIsNotNone(rec.evals_to_first_feasible)
        self.assertEqual(rec.queries, rec.evals_to_first_feasible)
        self.assertTrue(rec.best_feasible)

    def test_init_is_first_query(self):
        rec = strong_optimize(bowl, BOUNDS, 40, seed=3,
                              init_x=[0.7, -0.4])
        self.assertEqual(rec.evals_to_first_feasible, 1)

    def test_common_random_numbers(self):
        # Same seed, different member 0: members 1..9 identical queries.
        a = strong_optimize(bowl, BOUNDS, 10, seed=4, init_x=[0.0, 0.0],
                            stop_at_first_feasible=False)
        b = strong_optimize(bowl, BOUNDS, 10, seed=4, init_x=[1.5, 1.5],
                            stop_at_first_feasible=False)
        self.assertEqual([h[1] for h in a.history[1:10]],
                         [h[1] for h in b.history[1:10]])

    def test_infeasible_everywhere_censored(self):
        rec = strong_optimize(lambda x: (1.0, False), BOUNDS, 30, seed=5)
        self.assertIsNone(rec.evals_to_first_feasible)
        self.assertEqual(rec.queries, 30)
        self.assertFalse(rec.best_feasible)

    def test_deterministic_same_seed(self):
        a = strong_optimize(bowl, BOUNDS, 40, seed=6)
        b = strong_optimize(bowl, BOUNDS, 40, seed=6)
        self.assertEqual(a.best_x, b.best_x)
        self.assertEqual(a.queries, b.queries)

    def test_bounds_respected(self):
        rec = strong_optimize(bowl, BOUNDS, 50, seed=7,
                              stop_at_first_feasible=False)
        for _, x, _, _ in rec.history:
            for v, (lo, hi) in zip(x, BOUNDS):
                self.assertTrue(lo - 1e-12 <= v <= hi + 1e-12)
            self.assertTrue(all(math.isfinite(v) for v in x))


if __name__ == "__main__":
    unittest.main()
