#!/usr/bin/env python3
import json, pathlib, sys, unittest
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "code"))
import agents013 as A

M012 = HERE.parents[2] / "mission012"

class TestSeeded012(unittest.TestCase):
    d, v = A.DiagnosisAgent013(), A.VerificationAgent013()
    def test_seeded_diagnosis(self):
        for name, kind, ev, expect in A.SEEDED_DIAGNOSIS:
            self.assertEqual(self.d.diagnose(kind, ev).label, expect, name)
    def test_servo_interval_quantity(self):
        r = self.d.diagnose("pga_servo_drift",
                            {"drift_uV_per_us": 514,
                             "leakage_droop_uV_per_us": 10,
                             "disturbance_budget_uV": 100})
        self.assertAlmostEqual(
            r.quantities["required_correction_interval_us"], 0.1946,
            places=3)
    def test_seeded_claims_defect_and_clean_pass(self):
        for claim, expect in A.SEEDED_CLAIMS:
            self.assertEqual(self.v.verify(claim).status, expect,
                             claim["claim"])

class TestAbstention(unittest.TestCase):
    d, v = A.DiagnosisAgent013(), A.VerificationAgent013()
    def test_missing_ablation_abstains(self):
        r = self.d.diagnose("mos_chop_switch", {"ideal_D_uV": 187})
        self.assertEqual(r.confidence, "ABSTAIN")
        self.assertIn("mos_large_D_uV", r.missing_ablations)
        r = self.d.diagnose("mc_margin", {"n": 3})
        self.assertEqual(r.confidence, "ABSTAIN")
    def test_unknown_kind_and_missing_evidence(self):
        self.assertEqual(self.d.diagnose("pll", {}).confidence, "ABSTAIN")
        self.assertEqual(self.v.verify(
            {"claim": "x", "kind": "sndr_qualified",
             "evidence": {}}).status, "ABSTAIN")
        self.assertEqual(self.v.verify(
            {"claim": "x", "kind": "nope", "evidence": {}}).status,
            "ABSTAIN")
    def test_ideal_fail_confounds_switch_diagnosis(self):
        r = self.d.diagnose("mos_chop_switch",
                            {"ideal_D_uV": 900, "mos_large_D_uV": -9000,
                             "mos_small_D_uV": 9000, "gate_uV": 500})
        self.assertEqual(r.label, "FAIL_PRESENT_WITH_IDEAL_SWITCHES")

class TestHoldout(unittest.TestCase):
    def test_holdout_beats_naive(self):
        h = A.holdout()
        self.assertEqual(h["total"]["agent"], h["total"]["cases"])
        self.assertGreater(h["total"]["cases"], 20)
        self.assertLess(h["drift"]["naive_always_leakage"],
                        h["drift"]["cases"])
        self.assertLess(h["verification"]["naive_always_pass"],
                        h["verification"]["cases"])
        self.assertIn("NOT learning", h["note"])

class TestAfeFit(unittest.TestCase):
    def test_recompute_matches_012_ledger(self):
        led = json.loads((M012 / "physical_fw/evidence/afe_ledger.json")
                         .read_text())
        afe = A.afe_fit_status(led)
        self.assertTrue(afe["rollup_consistent"])
        self.assertEqual(afe["scenarios"]["pga1_mosCl"]
                         ["reserve90_margin_k"], -4.511)
        self.assertEqual(afe["scenarios"]["pga1_mimCl"]
                         ["usable_margin_k"], -3.136)
        self.assertLess(
            afe["usable_margin_if_switches_remainder_plus50pct_k"], 0)
        self.assertIn("NO_CLOSURE", afe["verdict"])

class TestRegisterAndKnowledge(unittest.TestCase):
    def test_blocker_draft_counts(self):
        reg = json.loads((HERE.parent / "BLOCKER_REGISTER_DRAFT.json")
                         .read_text())
        c = reg["counts"]
        self.assertEqual(c["start_parents"] + c["new_parents"]
                         - c["retired_parents"], c["open_parents"])
        self.assertEqual(len(reg["blockers"]), 12)
        open_ch = sum(1 for b in reg["blockers"] for ch in b["children"]
                      if ch["status"] == "FAIL")
        self.assertEqual(open_ch, c["open_children"])
    def test_knowledge_schema_and_lifecycle(self):
        kb = json.loads((HERE.parent / "code/knowledge_registry.json")
                        .read_text())
        self.assertGreaterEqual(len(kb["entries"]), 14)
        ids = [e["id"] for e in kb["entries"]]
        self.assertEqual(len(ids), len(set(ids)))
        for e in kb["entries"]:
            self.assertTrue(e["applicability_limits"], e["id"])
            self.assertTrue(e["invalidation"], e["id"])
            self.assertTrue(e["evidence"], e["id"])
        chop1 = next(e for e in kb["entries"] if e["id"] == "KB-CHOP-001")
        self.assertIn("INVALIDATED", chop1["status"])

class TestHonestMetrics(unittest.TestCase):
    def test_cpa_unknown(self):
        res = json.loads((HERE.parent / "results.json").read_text())
        self.assertIn("UNKNOWN", res["metrics"]["CPA"])
        self.assertIn("UNKNOWN", res["metrics"]["sims_avoided"])
        self.assertEqual(res["sims_run"], 0)
        self.assertEqual(res["push"], "none")

if __name__ == "__main__":
    unittest.main(verbosity=2)
