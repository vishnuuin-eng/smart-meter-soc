#!/usr/bin/env python3
"""Tests for offline7 decision_calc. Stdlib only; run: python3 -m unittest."""
import json
import unittest
from pathlib import Path

import decision_calc as dc


class SecFrontier(unittest.TestCase):
    def test_offline6_326b_reproduced(self):
        # 256 hash + 32 rollback + 6 fixed + 32 trim = 326 > 256 (offline6)
        self.assertEqual(dc.max_rollback_bits(256, 32), -70 + 32)
        r = dc.required_capacity_bits(256, 32, 12, 32 / 12)
        self.assertEqual(r["total_bits"], 326)
        self.assertFalse(r["total_bits"] <= 256)

    def test_frontier_rows(self):
        f = dc.sec_frontier()["efuse_32x8_256b_[M]"]
        self.assertEqual(f["rom_pinned_or_se_no_secret_in_efuse"]["trim32b_[P]"], 218)
        self.assertEqual(f["hash128_or_cmac_key128"]["trim32b_[P]"], 90)
        self.assertEqual(f["hash160"]["trim32b_[P]"], 58)
        self.assertLess(f["hash256"]["trim0b_[P]"], 0)  # infeasible even trim=0

    def test_trim_break_even(self):
        # C/B-128 with 32 rollback steps breaks when trim > 90b.
        # (Offline6 said ">58b": 58b was the spare at trim=32, not the
        # break-even -- 128+32+6+58=224 fits. Corrected here, flagged in
        # REPORT.md; hash160's break-even at 32 steps IS 58b.)
        self.assertEqual(dc.max_rollback_bits(128, 90), 32)
        self.assertEqual(dc.max_rollback_bits(128, 91), 31)
        self.assertEqual(dc.max_rollback_bits(160, 58), 32)

    def test_cadence_matrix(self):
        m = dc.sec_cadence_matrix()
        self.assertFalse(m["hash128_or_cmac128"]["monthly_10yr"]["fits_256b"])
        self.assertEqual(m["hash128_or_cmac128"]["monthly_10yr"]["total_bits"], 286)
        self.assertTrue(m["rom_pinned"]["monthly_10yr"]["fits_256b"])
        self.assertTrue(m["rom_pinned"]["monthly_15yr"]["fits_256b"])
        self.assertFalse(m["hash160"]["monthly_5yr"]["fits_256b"])  # 160+6+32+60=258
        self.assertTrue(m["hash128_or_cmac128"]["quarterly_10yr"]["fits_256b"])

    def test_rotation_slots(self):
        self.assertFalse(dc.rotation_slot_cost(128, 2)["fits_256b"])  # 326b
        self.assertEqual(dc.rotation_slot_cost(128, 2)["total_bits"], 326)
        self.assertTrue(dc.rotation_slot_cost(128, 2)["fits_1024b"])

    def test_rom_scenarios_abstain_on_area(self):
        for row in dc.rom_size_scenarios().values():
            self.assertIsNone(row["macro_area_mm2"])
            self.assertIsNone(row["parser_code_b"])

    def test_invalid_inputs_abstain(self):
        for fn in (lambda: dc.max_rollback_bits(-1, 32),
                   lambda: dc.max_rollback_bits(128.5, 32),
                   lambda: dc.required_capacity_bits(128, 32, 0, 10),
                   lambda: dc.required_capacity_bits(128, 32, 12, float("inf"))):
            with self.assertRaises(dc.Abstain):
                fn()


class Dft(unittest.TestCase):
    def test_scan5pct_area(self):
        b = dc.scan_bundle(5, 4)
        self.assertAlmostEqual(b["scan_adder_kum2_[E]"], 51.85, places=2)
        self.assertEqual(b["dedicated_pins_[P_model]"], 10)
        self.assertIsNone(b["coverage_pct"])

    def test_chains_trade_time_for_pins(self):
        b1, b8 = dc.scan_bundle(5, 1), dc.scan_bundle(5, 8)
        self.assertGreater(b1["shift_s_per_die_[S]"], b8["shift_s_per_die_[S]"])
        self.assertLess(b1["dedicated_pins_[P_model]"],
                        b8["dedicated_pins_[P_model]"])
        self.assertAlmostEqual(b1["shift_s_per_die_[S]"], 1.852, places=3)

    def test_functional_only_zero(self):
        b = dc.scan_bundle(0, 1)
        self.assertEqual(b["scan_adder_kum2_[E]"], 0.0)
        self.assertEqual(b["shift_s_per_die_[S]"], 0.0)
        self.assertEqual(b["dedicated_pins_[P_model]"], 0)

    def test_mbist_and_cpu_fallback(self):
        m = dc.mbist_options()
        self.assertEqual(m["sram_bits_[M]"], 163840)
        self.assertAlmostEqual(
            m["rows"]["march_10ops"]["mbist_ms_at_10MHz_1op_per_cycle_[S]"],
            163.84, places=2)
        # CPU fallback at 20 cyc/op is 20x the 1-op/cycle MBIST time
        self.assertAlmostEqual(
            m["rows"]["march_10ops"]["cpu_march_ms_20cyc_per_op_10MHz_[S]"],
            20 * 163.84, delta=1.0)
        self.assertIsNone(m["macro_test_interface"])
        self.assertIsNone(m["retention_pause_ms"])


class Por(unittest.TestCase):
    def test_holdup_833uf_reproduced(self):
        r = dc.required_cap_uf(50, 5, 0.3)
        self.assertAlmostEqual(r["effective_uf_[S]"], 833.3, places=1)
        # derating inflates nominal cap, never shrinks it
        self.assertGreater(dc.required_cap_uf(50, 5, 0.3, 0.5)
                           ["nominal_uf_at_effective_frac_[S]"], 1600)

    def test_save_time_matrix(self):
        m = dc.por_holdup_matrix()["matrix"]
        self.assertAlmostEqual(m["C470uF_dV0.3V"]["save_ms_at_50mA_[S]"],
                               2.82, places=2)
        self.assertAlmostEqual(m["C100uF_dV0.3V"]["charge_uc_[S]"], 30.0)

    def test_window_checker(self):
        ex = dc.por_window_examples()
        a = ex["synth_A_vmin3.0_ripple25m_err25m_hyst75m_sep100m_[S]"]
        self.assertTrue(a["feasible_as_stated"])
        self.assertAlmostEqual(a["slack_v"], 0.05, places=3)
        b = ex["synth_B_same_but_sep530m_470uF_class_[S]"]
        self.assertFalse(b["feasible_as_stated"])  # separation eats window
        c = ex["synth_C_vmin2.7_ripple50m_err50m_hyst150m_sep530m_[S]"]
        self.assertFalse(c["feasible_as_stated"])

    def test_divider_leakage_grows_as_iq_falls(self):
        lo = dc.divider_leakage_error_mv(1, 2.7, 100)
        hi = dc.divider_leakage_error_mv(10, 2.7, 100)
        self.assertGreater(lo, hi)
        self.assertAlmostEqual(lo / hi, 10.0, delta=0.1)
        with self.assertRaises(dc.Abstain):
            dc.divider_leakage_error_mv(5, 3.3, 100)  # vth >= vnom

    def test_por_abstentions(self):
        with self.assertRaises(dc.Abstain):
            dc.required_cap_uf(50, 5, 0.3, effective_frac=1.5)
        with self.assertRaises(dc.Abstain):
            dc.por_window_check(3.3, -1, 0, 0, 0, 0)


class Package(unittest.TestCase):
    def test_options_structure_and_gates(self):
        o = dc.build_options()
        self.assertEqual(o["live_evals"], 0)
        self.assertFalse(o["approved"])
        self.assertFalse(o["freeze_signed"])
        self.assertIsNone(o["die_slack_claim"])
        self.assertIsNone(o["dft_scope"]["coverage_pct"])
        self.assertIsNone(o["por"]["threshold_values"])
        self.assertTrue(all(not p["approved"]
                            for p in o["proposals_not_approved"]))
        # every proposal carries a cap, prereq, stop and acceptance
        for p in o["proposals_not_approved"]:
            for k in ("cap", "prereq", "stop", "acceptance", "kind"):
                self.assertTrue(p[k], f"{p['id']} missing {k}")

    def test_owner_inputs_complete(self):
        o = dc.build_options()["owner_inputs_exact"]
        self.assertEqual([len(o[k]) for k in ("SEC-T", "DFT-SCOPE", "POR")],
                         [7, 7, 7])
        for rows in o.values():
            for r in rows:
                self.assertTrue(r["input"] and r["unit"] and r["if_missing"])

    def test_options_json_matches_calc(self):
        p = Path(__file__).with_name("options.json")
        if p.exists():
            self.assertEqual(json.loads(p.read_text()), dc.build_options())


if __name__ == "__main__":
    unittest.main(verbosity=2)
