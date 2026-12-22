import math, unittest
from analytic import *

class T(unittest.TestCase):
    def test_tau_order(self):
        self.assertGreater(tau_ns("ss"), tau_ns("tt")); self.assertGreater(tau_ns("tt"), tau_ns("ff"))
    def test_delay_reproduces_M_points(self):
        for c,(d5,d20) in DELAY.items():
            self.assertAlmostEqual(delay_ns(c,5),d5); self.assertAlmostEqual(delay_ns(c,20),d20)
    def test_delay_monotone_and_vid0_rejected(self):
        self.assertGreater(delay_ns("ss",0.1),delay_ns("ss",5))
        with self.assertRaises(ValueError): delay_ns("ss",0)
    def test_ss_margin_128(self):
        self.assertAlmostEqual(EN_BUDGET_NS-DELAY["ss"][0],127.7)  # C3 rounds to 128
    def test_meta_factor_small_not_rate(self):
        m=comparator_table()["metastability"]
        self.assertLess(m["exp(-margin/tau_ss)_S"],1e-4); self.assertIn("NOT an error rate",m["note"])
    def test_kickback_charge(self):
        self.assertAlmostEqual(comparator_table()["kickback_budget"]["Qkick_max_fC_S"],0.1)
    def test_noise_unknown_not_filled(self):
        self.assertIsNone(comparator_table()["offset_noise"]["sigma_noise_mV_U"])
        self.assertIsNone(comparator_table()["energy"]["fs_U"])
    def test_priority_comparator_top_base(self):
        p=priority_ranking(); self.assertEqual(max(p["base_score_P"],key=p["base_score_P"].get),"comparator")
        self.assertEqual(p["rank_range_weight_sweep_S"]["comparator"][0],1)
    def test_o1_breakeven(self):
        self.assertAlmostEqual(o1_net(1.5825,2.5),0,places=3)
        self.assertLess(o1_net(4,4.0),o1_net(8,2.5))
    def test_o1_350_exceeds_bias_row(self):
        c=o1_table()["cases"]; self.assertTrue(c["350_lo"]["pair_exceeds_bias_row_high20"])
        self.assertFalse(c["1k_hi"]["pair_exceeds_bias_row_high20"])
        self.assertFalse(o1_table()["bookable"])
    def test_o2_full_deletion_cannot_close(self):
        g=o2_geometry(); self.assertFalse(g["full_deletion_closes_gap"])
        self.assertAlmostEqual(g["full_deletion_total_relief_S"],63.5)
    def test_o2_geometry_below_40pct_pool(self):
        g=o2_geometry(); self.assertLess(g["a_3ch_row_2_interfaces_kum2_S"],20.3)
        self.assertGreater(g["implied_ring_width_um_S"],20)
    def test_stacks_no_fit_claim(self):
        s=o1_o2_stacks(); self.assertFalse(s["fit_claimed"])
        self.assertAlmostEqual(s["need_subtotal_cut_kum2"],53.51,places=2)
    def test_comms_proof_zero(self):
        p=comms_proof(); self.assertEqual(p["policy_violations"],0)
        self.assertGreater(p["wired_through_violations"],p["combos"]//2)
    def test_comms_specific_denials(self):
        self.assertFalse(comms_allow("relay_control",1,1,1,"LOCKED_FIELD",1))   # read role
        self.assertFalse(comms_allow("cal_write",3,0,1,"LOCKED_FIELD",1))       # unauth
        self.assertFalse(comms_allow("key_change",3,1,0,"LOCKED_FIELD",1))      # replay
        self.assertFalse(comms_allow("tariff_write",2,1,1,"LOCKED_FIELD",0))    # unaudited
        self.assertFalse(comms_allow("trim_write",4,1,1,"LOCKED_FIELD",1))      # factory in field
        self.assertFalse(comms_allow("read_energy",1,1,1,"DECOMMISSIONED",1))
        self.assertTrue(comms_allow("relay_control",2,1,1,"LOCKED_FIELD",1))
        self.assertTrue(comms_allow("read_energy",1,1,0,"LOCKED_FIELD",0))      # read: no counter/audit req
    def test_comms_sizing_unknowns(self):
        s=comms_sizing(); self.assertIsNone(s["authz_code_size_B_U"])
        self.assertGreater(s["counter_wrap_years_S"]["32bit@100/day"],1000)
    def test_dft_coverage_null(self):
        self.assertIsNone(dft_sheet_calc()["coverage_U"])
    def test_por_abstain_on_unknown(self):
        r=por_window(); self.assertEqual(r["verdict"],"ABSTAIN"); self.assertIsNone(r["slack_V"])
        self.assertEqual(len(r["missing_U"]),5)
    def test_por_window_signs(self):
        s=por_scenarios()["illustrative_S"]
        self.assertEqual(s["roomy"]["verdict"],"PASS"); self.assertEqual(s["tight"]["verdict"],"FAIL")
    def test_no_claims(self):
        r=run_all(); self.assertFalse(r["fit_claimed"]); self.assertFalse(r["adoption_claimed"])
        self.assertEqual(r["live_spend"],{"ngspice":0,"mc":0,"builds":0})
if __name__=="__main__": unittest.main()
