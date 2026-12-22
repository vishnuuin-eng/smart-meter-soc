"""MISSION003-A KPI (D005) + PGA plane (D012) tests."""
import json, tempfile, unittest
from pathlib import Path
import kpi_snapshot, pga_noise

class TestKpi(unittest.TestCase):
    def test_as_file_snapshot_not_hardcoded(self):
        out = kpi_snapshot.kpi_snapshot(claimed="26/48")
        self.assertEqual(out["snapshot"], "31/51")          # as-file 2026-12-22
        self.assertFalse(out["claim_check"]["verified"])    # stale claim flagged
        self.assertEqual(out["tasks"]["done"], 31)
        self.assertEqual(out["tasks"]["duplicate_ids"], [])
    def test_recomputed_from_any_queue_no_hardcode(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.json"
            p.write_text(json.dumps({"updated": "t", "tasks": [
                {"id": "A", "status": "done_x"}, {"id": "B", "status": "ready"},
                {"id": "C", "status": "blocked_owner"}]}))
            out = kpi_snapshot.kpi_snapshot(p, claimed="1/3")
            self.assertEqual(out["snapshot"], "1/3")
            self.assertTrue(out["claim_check"]["verified"])

class TestPga(unittest.TestCase):
    def test_corrected_86_25_not_89_44(self):
        nd = pga_noise.pga_nd20_uv(fl_resid=0.10, nf_factor=1.05, gain=8,
                                   add_nd_uv=0.5, add_plane="pga_input")
        self.assertAlmostEqual(pga_noise.sndr_db(20, nd), 86.25, places=2)
        nd_old = pga_noise.pga_nd20_uv(fl_resid=0.10, nf_factor=1.05, gain=8,
                                       add_nd_uv=0.5, add_plane="adc_input")
        self.assertAlmostEqual(pga_noise.sndr_db(20, nd_old), 89.44, places=2)
    def test_plane_required_and_validated(self):
        with self.assertRaises(TypeError):
            pga_noise.pga_nd20_uv(fl_resid=0.1, nf_factor=1.05, gain=8, add_nd_uv=0.5)
        with self.assertRaises(ValueError):
            pga_noise.pga_nd20_uv(fl_resid=0.1, nf_factor=1.05, gain=8,
                                  add_nd_uv=0.5, add_plane="somewhere")
    def test_table_margins(self):
        rows = {r["option"]: r for r in pga_noise.corrected_table()["rows"]}
        r = rows["pga_x8_plus_chop_adc"]
        self.assertEqual(r["sndr20_corrected_db_S"], 86.25)
        self.assertEqual(r["margin_db_S"], 1.25)
        self.assertTrue(r["passes_20mv_85db_S"])   # arithmetic [S] only

if __name__ == "__main__":
    unittest.main()
