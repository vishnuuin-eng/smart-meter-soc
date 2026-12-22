#!/usr/bin/env python3
import math, unittest
from physical_adc import *

class TestPrimitives(unittest.TestCase):
    def test_centroids_coincident(self):
        for p in all_primitives():
            a = audit_primitive(p)
            for k, v in a["checks"].items():
                if k.startswith("centroid"):
                    self.assertTrue(v["coincident"], (p.name, k, v))
    def test_dummies_and_guard_present(self):
        for p in all_primitives():
            self.assertGreater(p.count(tag="dummy") + p.count(tag="tie_mesh") + p.count(tag="guard_tap"), 0, p.name)
    def test_classification_not_qualified(self):
        for p in all_primitives():
            c = audit_primitive(p)["classification"]
            self.assertFalse(c["qualified"]); self.assertFalse(c["fit_claimed"])
            self.assertEqual(c["drc"], "NOT_RUN"); self.assertEqual(c["lvs"], "NOT_RUN")
            self.assertEqual(c["pex"], "NOT_RUN")
    def test_cap_ratio_1to4(self):
        p = cap_array_cc()
        cs = sum(r.area for r in p.rects if r.tag == "plate_Cs")
        cf = sum(r.area for r in p.rects if r.tag == "plate_Cf")
        self.assertAlmostEqual(cf / cs, 4.0)

class TestLedger(unittest.TestCase):
    def test_nominal_overflows_no_fit(self):
        led = area_ledger()
        self.assertGreater(led["scenarios"]["nominal"]["gap_vs_keepout_kum2"], 60)
        self.assertTrue(all(not s["fit_claimed"] for s in led["scenarios"].values()))
        self.assertAlmostEqual(led["scenarios"]["nominal"]["total_mm2"], 0.3962)

class TestCpg(unittest.TestCase):
    def test_mim2_magic_default_reproduces(self):
        # 5x5um val 54.516 fF [M PDK]: 1.99*25 + 0.2383*20
        self.assertAlmostEqual(1.99 * 25 + 0.2383 * 20, 54.516, places=3)
    def test_area_monotonic_and_corner(self):
        a5, a10, a20 = (cap_area_um2(c, "mim_2f0") for c in (5, 10, 20))
        self.assertLess(a5["plate_um2_nominal"], a10["plate_um2_nominal"])
        self.assertLess(a10["plate_um2_nominal"], a20["plate_um2_nominal"])
        self.assertGreater(a10["plate_um2_low_corner"], a10["plate_um2_nominal"])
        self.assertGreater(a10["with_overhead_um2"], a10["plate_um2_low_corner"])
    def test_mos_vdep_collapse(self):
        self.assertLess(mos_density_fF_um2("mos_nmos_03v3", 0), 0.1)
        self.assertGreater(mos_density_fF_um2("mos_nmos_03v3", 1.65), 3.9)
        self.assertLess(mos_density_fF_um2("mos_pmos_03v3", 1.65), 0.1)
        self.assertGreater(mos_density_fF_um2("mos_pmos_03v3", -1.65), 3.9)
        # charge-averaged over startup swing < final density
        self.assertLess(mos_charge_avg_density("mos_nmos_03v3", 0, 1.65), 3.983)
    def test_proposal_not_executed(self):
        q = cpg_qualification_proposal()
        self.assertFalse(q["executed"])
        self.assertEqual(q["axes"]["cpg_pf"], [0, 5, 10, 15, 20])
        self.assertLess(q["staged_proposal_decks"]["total"],
                        q["full_factorial_decks"])
    def test_interp_anchor(self):
        self.assertAlmostEqual(cpg_screening_interp(5)["nb_typ_mv_S"], 39.5, places=1)
        self.assertAlmostEqual(cpg_screening_interp(0)["nb_typ_mv_S"], 403.3, places=1)

class TestAdc(unittest.TestCase):
    def test_budgets(self):
        self.assertAlmostEqual(nd_budget_uv(201), 7.99, places=2)
        self.assertAlmostEqual(nd_budget_uv(20), 0.795, places=3)
    def test_ceiling_20mv(self):
        self.assertAlmostEqual(sndr_db(20, ADC["nd_nonflicker_uv"]), 72.77, places=1)
    def test_f1_anchor(self):
        nd = math.hypot(flicker_nd_uv(), ADC["nd_nonflicker_uv"])
        self.assertAlmostEqual(sndr_db(201, nd), 78.6, places=1)
    def test_digital_cal_zero_db(self):
        row = [r for r in adc_options() if r["option"] == "digital_cal"][0]
        self.assertAlmostEqual(row["sndr_201mv_f1_db_S"], 78.6, places=1)
        self.assertFalse(row["passes_201_f1"])
    def test_no_option_weakens_spec(self):
        for r in adc_options():
            self.assertEqual(r["passes_201_f1"], r["sndr_201mv_f1_db_S"] >= 85)
    def test_behavioral_chop_helps(self):
        base = behavioral_sdm(n=1 << 16)
        chop = behavioral_sdm(n=1 << 16, chop=True)
        self.assertGreater(chop["sndr_db_S"], base["sndr_db_S"] + 3)

if __name__ == "__main__":
    unittest.main(verbosity=2)
