#!/usr/bin/env python3
import json, pathlib, sys, unittest
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "code"))
from agent_contracts import (FailureDiagnosisAgent, ArchitectureAgent,
                            SizingAgent, forward_mirror_id)
import prospective_gate

class TestDiagnosis(unittest.TestCase):
    d = FailureDiagnosisAgent()
    def test_abstains_without_ablation(self):
        r = self.d.diagnose("chop_offset", {"base_uV": 400})
        self.assertEqual(r.confidence, "ABSTAIN")
        self.assertIn("zero_sig_uV", r.missing_ablations)
    def test_bias_tracking_vs_settling(self):
        self.assertEqual(self.d.diagnose("chop_offset", {
            "base_uV": -1157, "zero_sig_uV": -1100, "chop_off_uV": -50,
            "stiff_bias_uV": -318}).label, "BIAS_NODE_TRACKING")
        self.assertEqual(self.d.diagnose("chop_offset", {
            "base_uV": 800, "zero_sig_uV": 780, "chop_off_uV": 30,
            "bias2x_uV": 300}).label, "CHOP_CHARGE_SETTLING")
    def test_servo_and_startup(self):
        self.assertEqual(self.d.diagnose("servo_gain", {
            "loop_sign_measured": 1, "dc_path_model": "Rf"}).label,
            "POSITIVE_LOOP_SIGN")
        self.assertEqual(self.d.diagnose("startup_rail", {
            "reset_state_known": False, "leakage_injected_A": 1e-12}).label,
            "STARTUP_STATE_UNDEFINED")
    def test_unknown_kind_abstains(self):
        self.assertEqual(self.d.diagnose("pll", {}).confidence, "ABSTAIN")

class TestArchitecture(unittest.TestCase):
    a = ArchitectureAgent()
    def test_gain8_forced_gain4_rejected(self):
        r = self.a.pga(0.795271, 3.25)
        self.assertEqual(r.choice, "PGAx8_DIGITAL_SERVO")
        self.assertIn(4, r.rejected)
        self.assertAlmostEqual(r.margins["pga_nd_max_uV"], 0.683679, places=5)
    def test_impossible_spec_abstains(self):
        self.assertTrue(self.a.pga(0.1, 3.25).abstain)
    def test_nb_window(self):
        self.assertEqual(self.a.nb_strategy(
            {"a": (1.163, 1.3), "b": (0.95, 1.168)}).choice,
            "PARTIAL_VTH_TRACKING_STACK")
        self.assertEqual(self.a.nb_strategy(
            {"a": (1.0, 1.3), "b": (1.05, 1.25)}).choice, "CONSTANT_NB")

class TestSizingHoldout(unittest.TestCase):
    s = SizingAgent()
    def test_mirror_inversion_independent(self):
        for i, ratio, vov, length, mu in [(17e-6, 3, 0.17, 1.3, 170e-6),
                                          (210e-6, 0.5, 0.35, 2.7, 90e-6),
                                          (3e-6, 7, 0.11, 0.5, 260e-6)]:
            r = self.s.mirror(i, ratio, vov, length, mu, 0.04, 4.0)
            self.assertFalse(r.abstain)
            fwd = forward_mirror_id(r.params["W_out_um"], length, vov, mu)
            self.assertLess(abs(fwd - i) / i, 0.01)
    def test_abstention_outside_applicability(self):
        self.assertTrue(self.s.mirror(1e-5, 1, 0.05, 1, 170e-6, .04, 4).abstain)
        self.assertTrue(self.s.diffpair(2e-5, 0.5, 1, 170e-6, 4).abstain)
    def test_diffpair_monotonic(self):
        lo = self.s.diffpair(10e-6, 0.2, 1.0, 170e-6, 4.0)
        hi = self.s.diffpair(40e-6, 0.2, 1.0, 170e-6, 4.0)
        self.assertGreater(hi.predicted["gm_uS"], lo.predicted["gm_uS"])
        self.assertLess(hi.predicted["en_nV_sqrtHz"],
                        lo.predicted["en_nV_sqrtHz"])

class TestProspectiveGate(unittest.TestCase):
    def test_clean_no_fp_seeded_caught(self):
        findings, m = prospective_gate.run()
        self.assertTrue(m["false_positives_on_clean"].startswith("0/"))
        seeded = [f for f in findings if f["kind"] == "seeded_draft_synthetic"]
        self.assertTrue(seeded and all(f["status"] == "DEFECT" for f in seeded))
    def test_cpa_unknown_honest(self):
        _, m = prospective_gate.run()
        self.assertIn("UNKNOWN", m["CPA"]); self.assertIn("UNKNOWN", m["sims_avoided"])

class TestRegistry(unittest.TestCase):
    def test_entries_have_limits_and_invalidation(self):
        reg = json.loads((HERE.parent / "code" /
                          "knowledge_registry.json").read_text())
        self.assertGreaterEqual(len(reg["entries"]), 7)
        for e in reg["entries"]:
            self.assertTrue(e["applicability_limits"], e["id"])
            self.assertTrue(e["invalidation"], e["id"])
            self.assertTrue(e["evidence"], e["id"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
