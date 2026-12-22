import unittest
from analysis import res, FAIL, chop, cpg, afe, hot

class T(unittest.TestCase):
    def test_retained_fails(self):
        self.assertEqual(FAIL["fnoicor1_sndr_db"], [78.5, 78.7])
        self.assertEqual(FAIL["mv20_ceiling_db"], 72.77)
        self.assertLessEqual(FAIL["k_max"], 1.320)
        self.assertEqual(FAIL["afe_nominal_mm2"], 0.3962)
    def test_chop_cold(self):
        # 3872.9uV = recorded 3.9mV rounded
        self.assertTrue(all(3.87 <= v/1000 <= 5.5 for v in chop["pair_avg_cold_uv"].values()))
        self.assertLess(chop["ron300_vs_ron20_pct"], 0)  # ron up => error down cold
        self.assertEqual(chop["discriminating_matrix_total"], 32)
    def test_cpg_smaller_than_408(self):
        self.assertEqual(cpg["cap_total"], 90)
        self.assertLess(cpg["cap_total"], 408/4)
        self.assertLess(cpg["expected_if_10pf_passes_A_no_oneup"], cpg["cap_total"])
    def test_afe_ledger(self):
        self.assertAlmostEqual(afe["nominal_total_kum2"], 396.25, places=2)
        self.assertAlmostEqual(afe["gap_keepout_kum2"], 66.25, places=2)
        self.assertGreater(afe["nominal+cpg10+pga8chop"]["gap_keepout"],
                           afe["saving_stacks_kum2"]["moderate"][1])
    def test_hot(self):
        self.assertTrue(all(v > 40 for v in hot["sc_margin_x_vs_500"].values()))
        self.assertLess(hot["pm_margin_deg_vs_28"]["tt_t125"], 0.5)  # thin PM margin

if __name__ == "__main__":
    unittest.main(verbosity=2)
