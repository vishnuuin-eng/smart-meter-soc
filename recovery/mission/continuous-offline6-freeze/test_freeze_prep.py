#!/usr/bin/env python3
import unittest
from freeze_prep import (Abstain, area_ledger, build_results, efuse_budget,
                         fw_fit, graph_leverage, hash_time_ms, mbist_scenarios,
                         por_scenarios, rollback_years, scan_scenarios,
                         sec_scenarios, PROPOSALS)

class TestFreezePrep(unittest.TestCase):
    def test_full_hash_cannot_share_256b_efuse(self):
        s = sec_scenarios()["B_efuse_hash256_rollback32"]
        self.assertFalse(s["fits"]); self.assertEqual(s["remaining_bits"], -70)
    def test_rom_pinned_and_cmac32_fit_monthly10y_cmac_fails(self):
        s = sec_scenarios()
        self.assertTrue(s["B_rom_pinned_hash_rollback32"]["fits"])
        self.assertEqual(s["C_cmac_key128_rollback32"]["remaining_bits"], 58)
        self.assertFalse(s["C_cmac_key128_monthly_10y"]["fits"])
        self.assertTrue(s["B_rom_pinned_monthly_10y"]["fits"])
    def test_unary_rollback_lifetime(self):
        self.assertAlmostEqual(rollback_years(32, 12), 2.667, places=3)
        self.assertEqual(rollback_years(120, 12), 10.0)
    def test_efuse_rejects_fractional_bits(self):
        with self.assertRaises(Abstain): efuse_budget({"x": 1.5})
    def test_fw_fit_ed_deficit_cmac_margin(self):
        f = fw_fit()
        self.assertFalse(f["ed25519_verify"]["fits_reserve_at_hi"])
        self.assertEqual(f["ed25519_verify"]["margin_b_at_lo"], -1334)
        self.assertEqual(f["aes_cmac_interim"]["margin_b_at_hi"], 1066)
        self.assertEqual(f["overlay_sig_nor_b_[E_80Bx13]"], 1040)
    def test_hash_time_parametric(self):
        self.assertAlmostEqual(hash_time_ms(14718, 30), 44.154, places=3)
        with self.assertRaises(Abstain): hash_time_ms(14718, 0)
    def test_scan_overhead_and_no_coverage_claim(self):
        s = scan_scenarios()
        self.assertEqual(s["overhead"]["scan_overhead_5pct_logic_[E]"]["adder_kum2"], 51.85)
        self.assertIsNone(s["coverage_pct"])
    def test_mbist_bits_and_time(self):
        m = mbist_scenarios()
        self.assertEqual(m["sram_bits_[M]"], 163840)
        self.assertEqual(m["march_10ops_per_bit"]["ms_at_10MHz_[S]"], 163.84)
    def test_por_divider_hysteresis_holdup(self):
        p = por_scenarios()
        self.assertEqual(p["divider"]["iq_2uA_[P]"]["r_total_ohm"], 1650000)
        self.assertEqual(p["hysteresis_floor"]["ripple25_err25"]
                         ["min_hysteresis_mv_[P_inequality]"], 75)
        self.assertEqual(p["holdup_cap"]["I50mA_t5ms_dV0.3V"]["c_hold_uf_[S]"], 833.3)
        self.assertEqual(p["warn_separation"]["C100uF_I50mA_t5ms"]
                         ["min_warn_minus_fall_v_[S]"], 2.5)
    def test_area_ledger_no_slack_claim(self):
        a = area_ledger()
        self.assertEqual(a["efuse_plus_scan5pct_[E]"]["adder_kum2"], 132.85)
        self.assertIsNone(a["die_slack_claim"])
        self.assertEqual(a["efuse_pct_of_afe_keepout_if_inside"], 24.5)
    def test_graph_blockers_and_leverage(self):
        g = graph_leverage()
        self.assertEqual(g["graph_errors"], [])
        self.assertEqual(set(g["freeze_blockers_[M_graph]"]),
                         {"SEC-T","SEC-FIT","SEC-BOOT","SEC-PROV",
                          "DFT-SCOPE","CHOP","POR"})
        # SEC-T is highest-leverage blocker by descendant count
        counts = {n: g["descendant_count"][n] for n in g["freeze_blockers_[M_graph]"]}
        self.assertEqual(max(counts, key=counts.get), "SEC-T")
    def test_no_proposal_approved_and_zero_live(self):
        self.assertTrue(all(not p["approved"] for p in PROPOSALS))
        r = build_results(); self.assertEqual(r["live_evals"], 0)
        self.assertFalse(r["approved"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
