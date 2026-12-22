import math, unittest
from analytic import *

class Ledger(unittest.TestCase):
    def test_r0_identity(self):
        self.assertAlmostEqual(R0_SUB, 317.509, places=3)
        self.assertAlmostEqual(R0_TOTAL, 396.886, places=3)
        self.assertAlmostEqual(R0_TOTAL - KEEPOUT, 66.89, places=2)
        self.assertAlmostEqual(R0_TOTAL - RESERVE, 99.89, places=2)
    def test_phantom_when_pair_out(self):  # the double-count, quantified
        c = o1_vs_r0(50.0, 1.5825, False, False)
        self.assertAlmostEqual(c["relief_subtotal_kum2"], -1.5825, places=3)  # REG costs vs R0
        self.assertAlmostEqual(c["phantom_credit_kum2"], 50.0)      # = full pair
    def test_only_bookable_branch(self):
        c = o1_vs_r0(8.0, 1.5825, True, False)
        self.assertAlmostEqual(c["relief_subtotal_kum2"], 6.4175, places=3)
        self.assertAlmostEqual(c["phantom_credit_kum2"], 0.0)
        self.assertTrue(c["feasible_nominal"])  # B_other = 11-8 = 3
    def test_350_pair_in_infeasible_child_gt_parent(self):
        for p in (25.0, 50.0):
            c = o1_vs_r0(p, 2.0, True, False)
            self.assertFalse(c["feasible_nominal"])
            self.assertFalse(c["feasible_any_row_in_range"])  # row max 20 < 25
    def test_hybrid_flagged(self):
        c = o1_vs_r0(6.0, 2.0, True, True)
        self.assertTrue(c["hybrid_nonphysical"])
        self.assertAlmostEqual(c["phantom_credit_kum2"], -2.0)  # overstates vs F5
    def test_unknown_inclusion_abstains(self):
        for args in ((6, 2, None, False), (6, 2, True, None), (6, 2, None, None)):
            r = o1_vs_r0(*args)
            self.assertEqual(r["verdict"], "ABSTAIN")
            self.assertIsNone(r["relief_subtotal_kum2"])
    def test_routing_bracket_not_silent_x125(self):
        self.assertEqual(relief_bracket(10.0), [10.0, 12.5])
        self.assertEqual(relief_bracket(-2.0), [-2.5, -2.0])  # ordered for costs
    def test_reg_absolute_total_branch_invariant(self):
        lo, hi = o1_table()["reg_absolute_total_if_pair_out_kum2"]
        self.assertAlmostEqual(lo, 398.86, places=2)
        self.assertAlmostEqual(hi, 400.05, places=2)
        self.assertGreater(lo, KEEPOUT)  # REG alone nowhere near fit
    def test_core_alone_exceeds_keepout(self):
        self.assertGreater(CORE_SUB * 1.25, KEEPOUT)
    def test_restated_350_total_corrected(self):
        b = restated_baseline_totals()["F5_350_pair_out_total_bracket"]
        self.assertEqual(b[0], [421.89, 428.14])   # draft D2 said 421.9 flat
        self.assertEqual(b[1], [446.89, 459.39])   # draft said 446.9 flat
    def test_entry_level_and_flag_validation(self):
        with self.assertRaises(ValueError): Entry("x", 1, "bogus", "E", True, "s")
        with self.assertRaises(ValueError): Entry("x", 1, "subtotal", "E", "yes", "s")
        with self.assertRaises(ValueError): Entry("x", math.inf, "total", "E", True, "s")

class O2Reserve(unittest.TestCase):
    def test_o2_cannot_close_either_target(self):
        o = o2_and_reserve()
        for c in o["cases"].values():
            self.assertFalse(c["closes_keepout"]); self.assertFalse(c["closes_reserve"])
    def test_required_cut_exceeds_dummy_pool(self):
        req = o2_and_reserve()["required_subtotal_cut_kum2_S"]
        self.assertEqual(req["keepout"], [53.51, 66.89])
        self.assertEqual(req["reserve"], [79.91, 99.89])
        self.assertLess(DUMMY_POOL, req["keepout"][0])
    def test_geometry_residuals(self):
        c = o2_and_reserve()["cases"]["geometry_adjacency_a"]
        self.assertEqual(c["total_relief_bracket_kum2_S"], [11.04, 13.8])
        self.assertEqual(c["residual_gap_keepout_kum2_S"], [53.09, 55.85])
        self.assertEqual(c["residual_gap_reserve_kum2_S"], [86.09, 88.85])
    def test_stack_residuals_positive(self):
        s = o2_and_reserve()["stack_O1_1k_bookable_branch_plus_O2_geometry"]
        self.assertGreater(s["residual_gap_keepout_kum2_S"][0], 40)
        self.assertGreater(s["residual_gap_reserve_kum2_S"][0], 70)

class Kickback(unittest.TestCase):
    def ev(self, q, cf=(1.0, "pF"), dv=(100, "uV"), **kw):
        kw.setdefault("q_definition", "single_ended_into_cf2")
        return kickback_evaluate(q, cf, dv, **kw)
    def test_ceiling_0p1fC(self):
        r = kickback_ceiling((100, "uV"), (1.0, "pF"))
        self.assertAlmostEqual(r["q_max_fC"], 0.1)
        self.assertAlmostEqual(r["derivative_dV_dQ_uV_per_fC"], 1000.0)  # 1mV/fC
        self.assertTrue(600 < r["q_max_electrons_S"] < 650)
    def test_no_silent_defaults(self):
        self.assertEqual(kickback_ceiling()["verdict"], "ABSTAIN")
        self.assertEqual(kickback_ceiling((100, "uV"))["verdict"], "ABSTAIN")
        self.assertEqual(self.ev(None)["verdict"], "ABSTAIN")  # measured Q [U]
    def test_boundary_inclusive_and_epsilon_fail(self):
        self.assertEqual(self.ev((0.1, "fC"))["verdict"], "PASS")
        self.assertEqual(self.ev((0.100001, "fC"))["verdict"], "FAIL")
        self.assertEqual(self.ev((0.0, "fC"))["verdict"], "PASS")
    def test_signed_charge_magnitude(self):
        r = self.ev((-0.05, "fC"))
        self.assertEqual(r["verdict"], "PASS")
        self.assertAlmostEqual(r["dv_actual_uV"], 50.0)
        self.assertAlmostEqual(r["q_kick_fC_signed"], -0.05)
    def test_unit_conversions(self):  # 0.0001pC = 0.1fC; 1000fF = 1pF; 0.1mV=100uV
        r = self.ev((0.0001, "pC"), cf=(1000, "fF"), dv=(0.1, "mV"))
        self.assertEqual(r["verdict"], "PASS")
        self.assertAlmostEqual(r["q_max_fC"], 0.1)
    def test_dimension_mismatch_abstains(self):
        self.assertEqual(self.ev((0.1, "pF"))["verdict"], "ABSTAIN")
        self.assertEqual(self.ev((0.1, "fC"), cf=(1.0, "uV"))["verdict"], "ABSTAIN")
        self.assertEqual(self.ev(0.1)["verdict"], "ABSTAIN")  # bare number
    def test_adversarial_inputs_abstain(self):
        for q in ((math.nan, "fC"), (math.inf, "fC"), (True, "fC"),
                  ("0.1", "fC"), (1e9, "fC")):  # last: outside fence [P]
            self.assertEqual(self.ev(q)["verdict"], "ABSTAIN", q)
        self.assertEqual(self.ev((0.1, "fC"), cf=(0, "pF"))["verdict"], "ABSTAIN")
        self.assertEqual(self.ev((0.1, "fC"), cf=(-1, "pF"))["verdict"], "ABSTAIN")
        self.assertEqual(self.ev((0.1, "fC"), dv=(0, "uV"))["verdict"], "ABSTAIN")
    def test_definition_and_extra_kwargs_fenced(self):
        self.assertEqual(kickback_evaluate((0.1, "fC"), (1, "pF"), (100, "uV"))["verdict"],
                         "ABSTAIN")  # no definition declared
        self.assertEqual(self.ev((0.1, "fC"), q_definition="differential")["verdict"],
                         "ABSTAIN")
        self.assertEqual(self.ev((0.1, "fC"), bogus=1)["verdict"], "ABSTAIN")
    def test_pass_scope_not_product_claim(self):
        r = self.ev((0.05, "fC"))
        self.assertIn("not measured", r["scope"])
        self.assertFalse(r["context_declared"])
    def test_sensitivity_table(self):
        s = kickback_sensitivity()["q_max_fC_at_Cf2_1pF_S"]
        self.assertEqual(s, {"dv_50uV": 0.05, "dv_100uV": 0.1, "dv_200uV": 0.2,
                             "dv_416uV": 0.416, "dv_500uV": 0.5})

class Claims(unittest.TestCase):
    def test_no_claims_no_spend_unregistered(self):
        r = run_all()
        self.assertFalse(r["fit_claimed"]); self.assertFalse(r["adoption_claimed"])
        self.assertFalse(r["registered"])
        self.assertEqual(r["live_spend"], {"ngspice": 0, "mc": 0, "builds": 0})
        self.assertEqual(r["kickback_measured_q_U"]["verdict"], "ABSTAIN")

if __name__ == "__main__":
    unittest.main()
