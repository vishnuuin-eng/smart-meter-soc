#!/usr/bin/env python3
"""Contract tests (0 ngspice). Run: python3 -m unittest test_ip_contract"""
import os, unittest
import ip_contract as ipc

REC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PARETO = os.path.join(REC, "mission003/mirror_elec/data/sizing_pareto.csv")

def req(**kw):
    d = dict(request_id="t", family="simple_mirror", polarity="n",
             iref_uA=75.0, ratio=2.0, budget_evals=8,
             knowledge=ipc.Knowledge("lut", "simple_mirror", "n",
                                     characterization_charge_evals=11))
    d.update(kw); return ipc.IPRequest(**d)

class TestGate(unittest.TestCase):
    def test_reserved_denied(self):
        for a in ("POR42", "C35", "PHASE_B", "SCREEN14", "TAPEOUT", "WHATEVER"):
            self.assertEqual(ipc.gate(req(action_id=a)).status, "DENIED_RESERVED")
    def test_generate_proceeds(self): self.assertIsNone(ipc.gate(req()))
    def test_polarity_mismatch_needs_char(self):
        g = ipc.gate(req(polarity="p"))
        self.assertEqual(g.status, "NEEDS_CHARACTERIZATION")
    def test_family_mismatch_needs_char(self):
        r = req(); r.knowledge.family = "ota"
        self.assertEqual(ipc.gate(r).status, "NEEDS_CHARACTERIZATION")
    def test_invalid(self):
        self.assertEqual(ipc.gate(req(ratio=0)).status, "INVALID")
        self.assertEqual(ipc.gate(req(budget_evals=0)).status, "INVALID")
        r = req(); r.targets.vov_target_mV = 400
        self.assertEqual(ipc.gate(r).status, "INVALID")

class TestSizing(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.lut = ipc.LUTKnowledge(PARETO, "n")
    def test_feasible_selected_with_margin(self):
        r = req(); sel = ipc.select(r, ipc.size_candidates(r, self.lut))
        self.assertIsNotNone(sel)
        self.assertGreaterEqual(sel["rout_pred_kohm"], 550.0)  # 500 + 10%
    def test_200u_1to2_infeasible(self):
        r = req(iref_uA=200.0)
        cands = ipc.size_candidates(r, self.lut)
        self.assertIsNone(ipc.select(r, cands))
        self.assertLess(max(c["rout_pred_kohm"] for c in cands), 500.0)
    def test_margin_can_flip_selection(self):
        r = req(); r.targets.rout_margin_frac = 0.0
        sel0 = ipc.select(r, ipc.size_candidates(r, self.lut))
        r2 = req(); sel1 = ipc.select(r2, ipc.size_candidates(r2, self.lut))
        self.assertLessEqual(sel0["area_um2"], sel1["area_um2"])
    def test_char_provider_shape_transfer(self):
        pts = [dict(L=1.5, vov_V=0.25, id_per_W=1.67, lambda_per_V=0.020, vth_abs=0.85),
               dict(L=3.0, vov_V=0.27, id_per_W=1.67, lambda_per_V=0.012, vth_abs=0.85)]
        p = ipc.CharacterizedKnowledge(pts, shape_prior=self.lut)
        idw, lam, vth = p.predict(3.0, 0.220)
        self.assertGreater(idw, 0); self.assertGreater(lam, 0.012)  # lam rises at lower Vov
        r = req(polarity="p", iref_uA=100.0)
        self.assertEqual(len(ipc.size_candidates(r, p)), len(ipc.L_GRID))
    def test_far_vov_char_refused(self):
        pts = [dict(L=1.5, vov_V=0.404, id_per_W=1.67, lambda_per_V=0.0094, vth_abs=0.778),
               dict(L=3.0, vov_V=0.608, id_per_W=1.67, lambda_per_V=0.0048, vth_abs=0.772)]
        p = ipc.CharacterizedKnowledge(pts, shape_prior=self.lut)
        with self.assertRaises(ValueError): p.predict(3.0, 0.220)
    def test_check_measured(self):
        r = req()
        self.assertTrue(ipc.check_measured(r, dict(err_pct=1.0, rout_gds_kohm=600, vov_mV=250)))
        self.assertFalse(ipc.check_measured(r, dict(err_pct=1.0, rout_gds_kohm=499.3, vov_mV=250)))

class TestBudget(unittest.TestCase):
    def test_cap_enforced(self):
        led = ipc.BudgetLedger(2); led.charge("a", 0.1); led.charge("b", 0.2)
        with self.assertRaises(RuntimeError): led.charge("c")
        self.assertEqual(led.used, 2); self.assertAlmostEqual(led.wall_s, 0.3)
    def test_request_hash_stable_and_sensitive(self):
        self.assertEqual(req().sha256(), req().sha256())
        self.assertNotEqual(req().sha256(), req(ratio=3.0).sha256())

if __name__ == "__main__":
    unittest.main()
