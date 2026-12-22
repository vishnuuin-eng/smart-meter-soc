import json, pathlib, subprocess, sys, unittest
HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE/"results.json").read_text())
REPORT = (HERE/"REPORT.md").read_text()

class TestOffline12(unittest.TestCase):
    def test_offline_zero_spend(self):
        self.assertTrue(R["offline_only"])
        self.assertTrue(all(v == 0 for v in R["live_spend"].values()))
    def test_state_retained(self):
        s = R["state_retained"]
        self.assertEqual(s["adoption"], "HOLD"); self.assertIn("FAIL", s["f6"])
        self.assertEqual(s["phase_b147"], "HOLD"); self.assertEqual(s["cpa"], "unknown")
    def test_diagnostic_delta(self):
        d = R["diagnostic_integration"]
        self.assertAlmostEqual(d["shift_delta_default_minus_tight_max_uv"], 123.974, places=3)
        self.assertGreater(d["shift_delta_default_minus_tight_max_uv"], d["limits_uv"]["extraction"])
    def test_foundry_gate(self):
        f = R["foundry_s1_op"]
        self.assertEqual(f["owner_fill_count"], 10)
        self.assertEqual(f["op_options"]["OP-1_tt27_3p3V_19devices"], 1)
        self.assertIn("S4", f["default_if_silence"])
        self.assertIn("excluded from any push", f["private_draft"])
    def test_sigma_mb_shortfall(self):
        s = R["sigma_balanced_screen"]
        self.assertAlmostEqual(s["mb_entry_mv"]["tt"], 0.665, places=6)
        self.assertAlmostEqual(s["mb_entry_mv"]["cold"], 0.8835, places=6)
        self.assertEqual(s["balanced_shortfall_vs_mb_mv"]["tt"], [0.027, 0.0296])
        self.assertEqual(s["balanced_shortfall_vs_mb_mv"]["cold"], [0.0358, 0.0371])
        self.assertFalse(s["balanced_meets_mb"]); self.assertEqual(s["mc_now"], 0)
    def test_screen_manifest(self):
        s = R["sigma_balanced_screen"]
        self.assertEqual(len(s["screen_manifest_12"]), 12)
        self.assertEqual(len(set(s["screen_manifest_12"])), 12)
        self.assertEqual(s["screen_cap"], 12 + s["infra_contingency"])
    def test_chv_manifest(self):
        c = R["chv"]
        self.assertEqual(len(c["phase1_manifest_24"]), 24)
        self.assertEqual(len(set(c["phase1_manifest_24"])), 24)
        self.assertEqual(c["phase1_cap"], 24 + c["infra_contingency"])
        self.assertEqual(c["evidence_mv"]["overshoot_1us_mv"]["ss"], 406.7)
    def test_afe_scenario(self):
        a = R["afe_boundary"]; sc = a["scenario_D"]
        self.assertEqual(a["expanded_slack_vs_r0_kum2_D"], 42.01)
        self.assertEqual(a["unbooked_upside_kum2_D"]["max_bandgap_plus_bias_plus_balanced"], 93.17)
        self.assertEqual(sc["max_upside_over_expanded_kum2"], 51.16)
        self.assertTrue(sc["min_upside_within_slack"])
        self.assertIn("no fit claim", a["recommended"])
    def test_sec_defaults_fail_closed(self):
        s = R["sec_dft_por"]
        self.assertEqual(s["reserve_bytes"], 1666)
        self.assertEqual(s["host_build_6G_P"]["cap_builds"], 1)
        self.assertIn("ABSTAIN", s["default_if_silence"])
        self.assertEqual(len(s["unified_owner_fill_por_chv"]), 7)
    def test_aeic_tol1_proposal_only(self):
        a = R["aeic_fixtures"]; t = a["new_fixture_proposal_TOL1_P"]
        self.assertEqual(t["cap_now"], 0); self.assertEqual(t["registry_mutation_now"], 0)
        self.assertIn("not adopted", t["status"]); self.assertTrue(a["kickback_abstain"])
    def test_caps_total(self):
        c = R["caps_if_all_recommended_approved_separately"]
        self.assertEqual(c["total_decks_excl_pilot"], 41)
        self.assertEqual(c["mc"], 0); self.assertEqual(c["host_builds"], 1)
    def test_report_defaults_and_no_invented_recipient(self):
        for token in ["S4 do not send", "no fit claim", "ABSTAIN", "41 decks",
                      "TOL1", "OWNER_FILL", "B147 HOLD"]:
            self.assertIn(token, REPORT)
    def test_replay_deterministic(self):
        before = (HERE/"results.json").read_bytes()
        subprocess.run([sys.executable, str(HERE/"analysis.py")],
                       check=True, capture_output=True)
        self.assertEqual(before, (HERE/"results.json").read_bytes())

if __name__ == "__main__":
    unittest.main()
