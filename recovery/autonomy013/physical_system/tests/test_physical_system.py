import json, pathlib, sys, unittest
HERE = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(HERE))
import validate as v

class TestArithmetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = v.compute()
        cls.m = json.loads((HERE / "METRICS.json").read_text())

    def test_ledger_sums(self):
        t = self.c["ledger_totals"]
        self.assertAlmostEqual(t["nominal"]["subtotal_k"], 317.509, places=3)
        self.assertAlmostEqual(t["nominal"]["total_k"], 396.886, places=3)
        self.assertAlmostEqual(t["low"]["total_k"], 313.874, places=3)
        self.assertAlmostEqual(t["high"]["total_k"], 485.493, places=3)

    def test_optionC_margins(self):
        g = self.c["margins_k"]
        self.assertAlmostEqual(g["baseline_pga1"]["C_1650x275"]["usable_k"], 7.864, places=3)
        self.assertAlmostEqual(g["baseline_pga1"]["C_1650x275"]["reserve90_k"], -4.511, places=3)
        self.assertAlmostEqual(g["chop_x3_pga1"]["C_1650x275"]["usable_k"], -6.452, places=3)
        self.assertAlmostEqual(g["chop_x6_pga1"]["C_1650x275"]["usable_k"], -20.393, places=3)
        self.assertLess(g["chop_x3_pga1"]["A_1650x200"]["usable_k"], 0)

    def test_gate_delta_and_unledgered(self):
        self.assertAlmostEqual(self.c["gate_delta_check_um2"], 1084.8, places=1)
        lo, hi = self.c["unledgered_mission016"]["range_total_k"]
        self.assertTrue(0 < lo < hi < 2.0)

    def test_parity_heights(self):
        p = self.c["parity_height_um"]["chop_x3_pga1"]
        self.assertAlmostEqual(p["usable"], 278.9, places=1)
        self.assertAlmostEqual(p["reserve90"], 287.7, places=1)

    def test_fw(self):
        f = self.c["fw"]
        self.assertEqual(f["overlay_gate_margin_B"], 37)
        self.assertEqual(f["overlay_reserve_B"], 1676)
        self.assertEqual(f["integrated_gate_margin_B"], -1271)

    def test_metrics_consistent_and_honest(self):
        self.assertEqual(v.validate_metrics(self.m, self.c), [])
        self.assertEqual(self.m["blockers"]["parent_retired"], 0)
        self.assertEqual(self.m["cpa"], "UNKNOWN")
        self.assertFalse(self.m["afe"]["fit_claim"])
        self.assertFalse(self.m["production_approved"])

    def test_negative_control(self):
        bad = json.loads(json.dumps(self.m))
        bad["blockers"]["parent_retired"] = 1
        self.assertTrue(v.validate_metrics(bad, self.c))

if __name__ == "__main__":
    unittest.main()
