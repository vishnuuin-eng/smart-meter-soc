import json, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
R = json.loads((HERE/"results.json").read_text())
REPORT = (HERE/"REPORT.md").read_text()

class TestItem2Noise(unittest.TestCase):
    def test_kmin_and_fails(self):
        n = R["item2_noise_product"]
        self.assertAlmostEqual(n["k_max_min"], 1.319582, places=5)
        self.assertEqual(n["k_max_min_condition"], "ss_t125")
        self.assertEqual(n["rows_below_85db_at_k1p52"], "5/9")
    def test_20mv_ceiling(self):
        a = R["item2_noise_product"]["amp_20mvpk"]
        self.assertEqual(a["zero_flicker_ceiling_db"], 72.77)
        self.assertLess(a["zero_flicker_ceiling_db"], 85)
    def test_gain_table(self):
        g = {x["G"]: x for x in R["item2_noise_product"]["gain_ranging"]}
        self.assertEqual(g[16]["signal_at_ota_mvpk"], 320)
        self.assertEqual(g[20]["signal_at_ota_mvpk"], 400)
        self.assertIsNone(g[10.05]["preamp_allowance_uv_rms"])
        self.assertGreater(g[20]["preamp_allowance_uv_rms"], g[16]["preamp_allowance_uv_rms"])
    def test_options_and_wording(self):
        for s in ["N1","N2","N3","N4","Approve N1","Approve N2 Stage 0 only, cap 0"]:
            self.assertIn(s, REPORT)

class TestItem2Foundry(unittest.TestCase):
    def test_s1_and_exclusion(self):
        f = R["item2_foundry_s1"]
        self.assertIn("S1", f["recommended_channel"])
        self.assertIn("excluded from any push", f["private_draft"])
        self.assertIn("excluded from any push", REPORT)
    def test_op_caps(self):
        self.assertEqual(R["caps_summary"]["op_extraction"], [0,1,2])
        for s in ["OP-1, cap 1","OP-2, cap 2","zero OWNER_FILL"]:
            self.assertIn(s, REPORT)
    def test_no_private_content(self):
        # pack must not embed private draft/annex bodies or invented recipient
        self.assertNotIn("FOUNDRY_DRAFT_PRIVATE.md` +", REPORT)
        self.assertIn("No recipient is invented", REPORT)

class TestItem3Sigma(unittest.TestCase):
    def test_balanced_anchors(self):
        b = R["item3_sigma_margin"]["balanced_plus5pct_WL"]
        self.assertAlmostEqual(b["gate_um2"], 5397.67, places=2)
        self.assertAlmostEqual(b["spare_um2"], 2.33, places=2)
        self.assertLess(max(b["sigma_tt_mv_range"]), 0.70)
    def test_margin_policy(self):
        m = R["item3_sigma_margin"]["proposed_mc_entry_margin_5pct"]
        self.assertEqual(m["sigma_est_max_mv"], {"tt":0.665,"cold":0.8835})
        self.assertFalse(m["balanced_meets_entry"])
        self.assertEqual(R["item3_sigma_margin"]["robust_90pct_sample_pass"]["over_5400_cap_um2"], 212)
    def test_screen_cap_no_mc(self):
        self.assertEqual(R["caps_summary"]["balanced_screen_deterministic"], 14)
        self.assertEqual(R["caps_summary"]["balanced_mc_now"], 0)
        for s in ["M-A","M-B","M-C","M-D","cap 14 decks","28.32"]:
            self.assertIn(s, REPORT)

class TestItem4Chv(unittest.TestCase):
    def test_evidence(self):
        e = R["item4_chv_topology_por"]["evidence_mv"]
        self.assertEqual(e["c05_chv_overshoot_1us"]["ss"], 406.7)
        self.assertEqual(e["ff_residue"]["10ms"], 29.0)
    def test_caps_and_criteria(self):
        self.assertEqual(R["caps_summary"]["chv_phase1_incl_contingency"], 26)
        self.assertEqual(R["caps_summary"]["chv_phase2_phase3_now"], 0)
        p = R["item4_chv_topology_por"]["por_criteria_proposed_P"]
        self.assertEqual(p["overshoot_limit_mv_all_six_all_ramps"], 50)
        for s in ["T1","T2","T3","T4","P1","P2","P3","cap 26 decks","testbench-asymmetric"]:
            self.assertIn(s, REPORT)

class TestDefaults(unittest.TestCase):
    def test_hold_defaults(self):
        self.assertIn("all HOLD", R["defaults_if_no_decision"])
        self.assertIn("0 simulator", R["provenance"])
        for s in ["Default/recommendation","nothing\nsent/run/pushed"]:
            self.assertIn(s.replace("\n"," "), REPORT.replace("\n"," "))

if __name__ == "__main__":
    unittest.main()
