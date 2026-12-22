import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import kpi_recompute as K

class TestKpi(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.k = K.measure()

    def test_snapshot_26_of_48_verified_old_18_of_36(self):
        v = self.k["snapshot_verification"]
        self.assertEqual((v["recomputed"], v["verified"]), ("26/48", True))
        self.assertEqual(v["old_baseline"], "18/36")
        self.assertEqual((v["delta_done"], v["delta_total"]), (8, 12))
        self.assertEqual(self.k["tasks"]["duplicate_ids"], [])

    def test_status_counts_sum_to_total(self):
        t = self.k["tasks"]
        self.assertEqual(sum(t["by_status_prefix"].values()), t["total"])
        self.assertEqual(t["blocked_or_hold"], 13)

    def test_unknown_not_invented(self):
        u = self.k["unavailable_unknown"]
        self.assertEqual(u["headline_cpa"], "UNKNOWN")
        self.assertTrue(u["afe_layout_fit"].startswith("UNKNOWN"))
        self.assertTrue(self.k["approvals"]["freshness"].startswith("UNKNOWN"))
        self.assertTrue(self.k["experiments_freshness"].startswith("UNKNOWN"))

    def test_scheduler_never_execution_ready(self):
        s = self.k["scheduler_proposal_only"]
        self.assertFalse(s["execution_ready"])
        self.assertIn("C35", s["owner_authorization_flagged"])
        self.assertNotIn("C30", s["proposal_ids"])  # blocked POR42

if __name__ == "__main__":
    unittest.main(verbosity=2)
