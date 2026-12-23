#!/usr/bin/env python3
"""Mission017 worker3 integration tests. Run: python3 -m unittest
test_integration017 -v  (from this directory)"""
import json, pathlib, subprocess, sys, unittest
HERE = pathlib.Path(__file__).resolve().parent
def load(n): return json.loads((HERE / n).read_text())

class T(unittest.TestCase):
    def test_heads(self):
        h = load("heads_verification.json")
        self.assertEqual([r["head_short"] for r in h["repos"]],
                         ["a491aa8", "229eda6"])
        self.assertTrue(all(r["match"] and r["is_tip_of_main"]
                            for r in h["repos"]))
        self.assertFalse(h["pushed_by_this_worker"])

    def test_capability_not_inflated(self):
        c = load("capability_audit.json")
        self.assertEqual([t["id"] for t in c["targets"]],
                         ["C07", "C09", "C05"])
        self.assertTrue(all(t["classification_017_worker3"]
                            .startswith("PARTIAL") for t in c["targets"]))
        self.assertEqual(c["counts_unchanged"],
                         {"VERIFIED": 3, "PARTIAL": 9, "BLOCKED": 0})
        self.assertFalse(c["system_ready"])

    def test_physical_ledger(self):
        led = load("physical_ledger_corrected.json")
        a = led["afe_ledger"]
        self.assertEqual(a["headline_k_um2"], 428.967)
        self.assertEqual(round(a["frames_usable_k_um2"]["C_1650x275"]
                               - a["headline_k_um2"], 3), -8.217)
        self.assertEqual(a["optionC_shortfall_um2"], 8217)
        self.assertIn("MC WAS run",
                      led["stale_statement_corrected"]["correction"])
        self.assertIn("714.79",
                      led["stale_statement_corrected"]["correction"])
        cell = led["cell_level_evidence_separate_from_signoff"]
        self.assertIn("271.336", cell["cap_pex"])
        self.assertIn("NOT rerun", cell["r_pex"])
        self.assertEqual(led["not_done_or_blocked"]
                         ["klayout_foundry_drc"].split()[0], "TOOL_BLOCKED")

    def test_blockers_12_open(self):
        r = load("blocker_register.json")
        self.assertEqual(r["counts"]["open_parents"], 12)
        self.assertEqual(r["counts"]["retired_parents"], 0)
        self.assertEqual([b["id"] for b in r["blockers"]],
                         [f"P{i:02d}" for i in range(1, 13)])
        self.assertTrue(all(b["status"] == "OPEN" for b in r["blockers"]))

    def test_clean_checkout_script_records(self):
        p = subprocess.run([sys.executable,
                            str(HERE / "clean_checkout_integration_test.py")],
                           capture_output=True, text=True, timeout=180)
        res = load("integration_test_results.json")
        self.assertEqual(res["n_failures"], 0, res["failures"])
        self.assertIn(res["verdict"], ("PASS", "PASS_WITH_FINDINGS"))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_manifest_verify(self):
        subprocess.run([sys.executable, str(HERE / "generate_manifest.py")],
                       check=True, capture_output=True)
        p = subprocess.run([sys.executable,
                            str(HERE / "generate_manifest.py"), "--verify"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)

if __name__ == "__main__":
    unittest.main()
