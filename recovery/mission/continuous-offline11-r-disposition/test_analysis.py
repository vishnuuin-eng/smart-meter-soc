#!/usr/bin/env python3
"""Tests for offline11 analysis. Run: python3 -m unittest test_analysis -v"""
import json
import pathlib
import unittest

import analysis as A

R = json.load(open(pathlib.Path(__file__).parent / "results.json"))


class TestMidpoint(unittest.TestCase):
    def test_f6_numbers_reproduced(self):
        m = R["rows"]["F5_hot"]["midpoint_d05_uv"]
        self.assertAlmostEqual(max(abs(x) for x in m), 63.065, places=2)
        m1 = R["rows"]["F5_hot"]["midpoint_d1_uv"]
        self.assertAlmostEqual(max(abs(x) for x in m1), 62.619, places=2)

    def test_even_odd_split(self):
        m = R["rows"]["F5_hot"]["midpoint_d05_uv"]
        for j in (0, 2, 4, 6):
            self.assertGreater(m[j], 62.0)
        for j in (1, 3, 5, 7):
            self.assertLess(abs(m[j]), 1.5)

    def test_c05_gated_ecomb_pass(self):
        self.assertAlmostEqual(R["rows"]["C05_tt"]["E_comb_uv"], 7.282, places=2)
        self.assertAlmostEqual(R["rows"]["C05_cold"]["E_comb_uv"], 5.975, places=2)


class TestShiftModel(unittest.TestCase):
    def test_negative_side_shift_even_only(self):
        fh = R["rows"]["F5_hot"]
        for key in ("shift_minus05_vs_base_plus_line_uv",
                    "shift_minus1_vs_base_plus_line_uv"):
            for j in (0, 2, 4, 6):
                self.assertTrue(124.0 < fh[key][j] < 126.0, (key, j, fh[key][j]))
            for j in (1, 3, 5, 7):
                self.assertLess(abs(fh[key][j]), 2.0, (key, j))

    def test_base_and_plus_on_one_line(self):
        fh = R["rows"]["F5_hot"]
        for j in range(8):
            self.assertLess(abs(fh["plus05_resid_vs_base_plus_line_uv"][j]), 1.0)

    def test_shift_is_d_independent(self):
        fh = R["rows"]["F5_hot"]
        for j in (0, 2, 4, 6):
            d = abs(fh["shift_minus05_vs_base_plus_line_uv"][j]
                    - fh["shift_minus1_vs_base_plus_line_uv"][j])
            self.assertLess(d, 1.0)

    def test_midpoint_is_half_shift(self):
        fh = R["rows"]["F5_hot"]
        for j in (0, 2, 4, 6):
            self.assertAlmostEqual(
                fh["midpoint_d05_uv"][j],
                fh["shift_minus05_vs_base_plus_line_uv"][j] / 2, delta=0.6)

    def test_c05_no_shift(self):
        for row in ("C05_tt", "C05_cold"):
            for key in ("shift_minus05_vs_base_plus_line_uv",
                        "shift_minus1_vs_base_plus_line_uv"):
                self.assertLess(max(abs(x) for x in R["rows"][row][key]), 1.0)

    def test_candb_curvature_not_shift(self):
        # candB_tt shift grows with |v| and j: smooth curvature, not step
        cb = R["rows"]["candB_tt"]
        self.assertLess(abs(cb["shift_minus05_vs_base_plus_line_uv"][6]), 3.0)
        self.assertGreater(abs(cb["shift_minus1_vs_base_plus_line_uv"][6]),
                           2 * abs(cb["shift_minus05_vs_base_plus_line_uv"][6]))


class TestOnset(unittest.TestCase):
    def test_level_dev_onset_cycle_depends_on_d(self):
        d05 = R["rows"]["F5_hot"]["level_midpoint_dev_d05_uv"]
        d1 = R["rows"]["F5_hot"]["level_midpoint_dev_d1_uv"]
        self.assertLess(d05[3], 10.0)
        self.assertGreater(d05[4], 60.0)   # jump at H index 4 for d=0.5
        self.assertLess(d1[1], 10.0)
        self.assertGreater(d1[2], 60.0)    # jump at H index 2 for d=1

    def test_level_dev_increments_62_per_rising_step(self):
        d05 = R["rows"]["F5_hot"]["level_midpoint_dev_d05_uv"]
        for a, b in ((4, 6), (6, 8), (8, 10)):
            self.assertAlmostEqual(d05[b] - d05[a], 62.3, delta=1.0)
        # falling step adds ~0
        self.assertAlmostEqual(d05[5] - d05[4], 0.0, delta=1.0)

    def test_raw_dev_matches_results_dev(self):
        raw = R["f5_hot_raw_level_midpoint_dev_uv"]["d05"]
        dev = R["rows"]["F5_hot"]["level_midpoint_dev_d05_uv"]
        for k in range(12):
            self.assertAlmostEqual(raw[str(k)], dev[k], delta=0.5)

    def test_threshold_vstar_ordering(self):
        v = R["threshold_vstar_mv_by_H_index"]
        vals = [v[str(k)] for k in (4, 6, 8, 10)]
        self.assertTrue(all(-0.5 < x < -0.2 for x in vals))
        self.assertEqual(vals, sorted(vals))  # later cycles cross at smaller |v|


class TestSlopes(unittest.TestCase):
    def test_even_slope_anomaly_only_in_minus05_to_0_interval(self):
        fh = R["rows"]["F5_hot"]
        for j in (0, 2, 4, 6):
            s = fh["interval_slopes_uv_per_mv"][j]  # [-1,-.5],[-.5,0],[0,.5],[.5,1]
            self.assertGreater(s[0], 1000.0)
            self.assertLess(s[1], 820.0)
            self.assertGreater(s[2], 1000.0)
            self.assertGreater(s[3], 1000.0)

    def test_odd_slopes_uniform(self):
        fh = R["rows"]["F5_hot"]
        for j in (1, 3, 5, 7):
            s = fh["interval_slopes_uv_per_mv"][j]
            self.assertLess(max(s) - min(s), 10.0)


class TestRetained(unittest.TestCase):
    def test_no_simulator_no_carryover(self):
        self.assertEqual(R["simulator_runs"], 0)
        self.assertIn("HOLD", R["retained"]["phaseB147"])
        self.assertIn("FAIL retained", R["retained"]["F6"])

    def test_legacy_verdicts_unchanged(self):
        for row in A.ROWS:
            r = R["rows"][row]
            self.assertEqual(r["Q_archived_direct_uv"] <= 500,
                             r["Q_nominal_legacy_uv"] <= 500, row)


if __name__ == "__main__":
    unittest.main()
