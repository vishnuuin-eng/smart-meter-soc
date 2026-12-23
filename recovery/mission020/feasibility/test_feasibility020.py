#!/usr/bin/env python3
"""Tests for feasibility020. Offline, 0 sims.
Run: PYTHONPATH=mission020/feasibility python3 -m unittest test_feasibility020 -v
(from recovery/; or run this file directly from anywhere)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import feasibility020 as f


class TestFrozenRecompute(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = f.analyse()

    def test_d_is_mean_of_pair_avg_exact_rows(self):
        d = self.a["d_uv_by_corner_seed"]
        self.assertAlmostEqual(d["ff125"]["105"], -572.86, places=9)
        self.assertAlmostEqual(d["ff125"]["109"], -548.0125, places=9)
        self.assertAlmostEqual(d["ffm40"]["105"], 38.09, places=9)
        self.assertAlmostEqual(d["ffm40"]["109"], 86.835, places=9)

    def test_ff125_fails_both_metrics(self):
        st = self.a["corners"]["ff125"]
        self.assertAlmostEqual(st["absmean_plus_3sigma_uv"], 714.79, delta=0.01)
        self.assertAlmostEqual(st["max_abs_uv"], 572.86, delta=0.01)
        self.assertFalse(st["metric_pass"])
        self.assertFalse(st["max_pass"])
        self.assertFalse(st["criterion_pass"])
        self.assertEqual(st["n_exceed_gate"], 2)

    def test_ffm40_thin_screen_pass(self):
        st = self.a["corners"]["ffm40"]
        # 481.94 from pair averages (481.93 from producer-rounded D)
        self.assertAlmostEqual(st["absmean_plus_3sigma_uv"], 481.94, delta=0.01)
        self.assertAlmostEqual(st["max_abs_uv"], 330.96, delta=0.01)
        self.assertTrue(st["criterion_pass"])
        self.assertLess(500.0 - st["absmean_plus_3sigma_uv"], 20.0)

    def test_cold_subset_101_105_fails(self):
        sub = self.a["subset_seeds101_105"]["ffm40"]
        self.assertAlmostEqual(sub["absmean_plus_3sigma_uv"], 570.40, delta=0.01)
        self.assertFalse(sub["criterion_pass"])

    def test_uniform_shift_infeasible_gap_and_best(self):
        u = self.a["uniform_shift"]
        self.assertFalse(u["feasible"])
        hot_lo, _ = u["intervals_uv"]["ff125"]
        _, cold_hi = u["intervals_uv"]["ffm40"]
        self.assertAlmostEqual(hot_lo, 214.79, delta=0.01)   # need >= +214.79
        self.assertAlmostEqual(cold_hi, 18.06, delta=0.01)   # need <= +18.06
        self.assertAlmostEqual(u["gap_uv"], 196.73, delta=0.01)
        self.assertAlmostEqual(u["best_shift_uv"], 116.43, delta=0.01)
        self.assertAlmostEqual(u["best_worst_metric_uv"], 598.36, delta=0.01)
        self.assertGreater(u["best_worst_metric_uv"], 500.0)

    def test_max_abs_alone_would_be_shift_feasible(self):
        # Binding constraint is |mean|+3sigma, not max|D|: max-only shift
        # intervals intersect.
        iv = self.a["max_abs_shift_intervals_uv"]
        lo = max(iv[c][0] for c in iv)
        hi = min(iv[c][1] for c in iv)
        self.assertLessEqual(lo, hi)

    def test_paired_correlation_and_decomposition(self):
        p = self.a["paired"]
        self.assertAlmostEqual(p["correlation"], 0.9978, delta=0.0005)
        self.assertAlmostEqual(p["diff_mean_uv"], -629.93, delta=0.01)
        self.assertAlmostEqual(p["diff_sigma_sample_uv"], 7.48, delta=0.01)
        self.assertAlmostEqual(p["common_sigma_sample_uv"], 94.41, delta=0.01)
        self.assertAlmostEqual(p["half_diff_sigma_sample_uv"], 3.74, delta=0.01)
        # exact identity: hot = common + half_diff, cold = common - half_diff
        d = self.a["d_uv_by_corner_seed"]
        for i, s in enumerate(f.SEEDS):
            half = p["diff_hot_minus_cold_uv"][i] / 2.0
            self.assertAlmostEqual(p["common_uv"][i] + half,
                                   d["ff125"][str(s)], places=9)
            self.assertAlmostEqual(p["common_uv"][i] - half,
                                   d["ffm40"][str(s)], places=9)

    def test_leave_one_seed_out_never_rescues(self):
        rows = self.a["leave_one_seed_out"]
        self.assertEqual([r["omitted_seed"] for r in rows], f.SEEDS)
        for r in rows:
            self.assertFalse(r["uniform_shift_feasible"], r)
            self.assertGreater(r["ff125_metric_uv"], 500.0, r)   # hot always FAIL
            self.assertGreater(r["uniform_shift_gap_uv"], 100.0, r)
        gaps = [r["uniform_shift_gap_uv"] for r in rows]
        self.assertAlmostEqual(min(gaps), 145.94, delta=0.05)  # omit 105
        self.assertAlmostEqual(max(gaps), 226.18, delta=0.05)  # omit 103


class TestRejectUniformShiftReusable(unittest.TestCase):
    """The reusable test on synthetic corners (not frozen data)."""

    def test_feasible_when_intervals_overlap(self):
        stats = {"a": {"mean_uv": -100.0, "sigma_sample_uv": 50.0},
                 "b": {"mean_uv": 100.0, "sigma_sample_uv": 50.0}}
        u = f.reject_uniform_shift(stats)
        self.assertTrue(u["feasible"])
        self.assertLessEqual(u["gap_uv"], 0.0)
        self.assertLessEqual(u["best_worst_metric_uv"], 500.0)

    def test_rejects_disjoint_intervals(self):
        stats = {"hot": {"mean_uv": -437.44, "sigma_sample_uv": 92.45},
                 "cold": {"mean_uv": 192.49, "sigma_sample_uv": 96.48}}
        u = f.reject_uniform_shift(stats)
        self.assertFalse(u["feasible"])
        self.assertGreater(u["gap_uv"], 190.0)

    def test_rejects_when_sigma_alone_exceeds_gate(self):
        # 3*sigma > 500: no shift can pass even a single corner.
        stats = {"only": {"mean_uv": 0.0, "sigma_sample_uv": 200.0}}
        u = f.reject_uniform_shift(stats)
        self.assertFalse(u["feasible"])
        self.assertIsNone(u["intervals_uv"]["only"])

    def test_single_centred_corner_feasible(self):
        stats = {"only": {"mean_uv": 0.0, "sigma_sample_uv": 100.0}}
        u = f.reject_uniform_shift(stats)
        self.assertTrue(u["feasible"])
        self.assertAlmostEqual(u["best_shift_uv"], 0.0, places=9)
        self.assertAlmostEqual(u["best_worst_metric_uv"], 300.0, places=9)

    def test_best_shift_is_minimax(self):
        stats = {"a": {"mean_uv": -400.0, "sigma_sample_uv": 10.0},
                 "b": {"mean_uv": 0.0, "sigma_sample_uv": 10.0}}
        u = f.reject_uniform_shift(stats)
        # equalise 400-s+30 = s+30 -> s=200, worst=230
        self.assertAlmostEqual(u["best_shift_uv"], 200.0, places=9)
        self.assertAlmostEqual(u["best_worst_metric_uv"], 230.0, places=9)

    def test_empty_corners_rejected(self):
        with self.assertRaises(ValueError):
            f.reject_uniform_shift({})


class TestLeverRanking(unittest.TestCase):
    def test_ranked_levers_have_prediction_tradeoffs_citations(self):
        for key in ("corner_separation_rank1", "spread_rank1"):
            lev = f.LEVERS[key]
            self.assertTrue(lev["lever"])
            self.assertTrue(lev["falsifiable_prediction"])
            self.assertTrue(lev["tradeoffs"])
            self.assertGreaterEqual(len(lev["prior_evidence"]), 3)
            joined = " ".join(lev["prior_evidence"])
            self.assertTrue(any(m in joined for m in
                                ("autonomy013", "autonomy014", "autonomy015",
                                 "autonomy016", "mission014", "mission015")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
