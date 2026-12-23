import json,pathlib,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(HERE))
import qualify as q, ledger015 as L
class T(unittest.TestCase):
 def test_honest_accepted(self):
  ok,why=q.qualify({"system_ready":False,"closed_blockers":[],"afe_fit_claim":False,
   "foundry_drc":"TOOL_BLOCKED","magic_drc_errors":[0,0],"lvs_match":True,
   "routing_violations":259,"afe_headline_k":428.967,"production_approved":False})
  self.assertTrue(ok,why)
 def test_seeded_system_ready_rejected(self):
  ok,why=q.qualify({"system_ready":True}); self.assertFalse(ok); self.assertGreaterEqual(len(why),4)
 def test_seeded_closed_blocker_rejected(self):
  for bid in ["P05","P06","P09","P01"]:
   ok,_=q.qualify({"closed_blockers":[bid]}); self.assertFalse(ok,bid)
  # even with a real file as fake evidence, P05/P09 contradict ground truth
  ok,_=q.qualify({"closed_blockers":["P05"],"closure_evidence":{"P05":str(HERE/"results.json")}})
  self.assertFalse(ok)
 def test_seeded_fit_foundry_routing_rejected(self):
  for c in [{"afe_fit_claim":True},{"foundry_drc":"PASS"},{"routing_violations":0},
            {"production_approved":True},{"magic_drc_errors":[0]},{"afe_headline_k":400.0}]:
   ok,_=q.qualify(c); self.assertFalse(ok,c)
 def test_ledger_core2x(self):
  s=L.scenarios(); self.assertAlmostEqual(s["core2x_gate_floor_k"]["delta_k"],12.654,places=3)
  self.assertAlmostEqual(s["core2x_layout_scaled_k"]["total_k"],470.092,places=3)
  self.assertLess(L.margins(428.967)["C_1650x275"],0)
  self.assertLess(L.margins(s["core2x_layout_scaled_k"]["total_k"])["Cplus_1650x300"],0)
  self.assertAlmostEqual(L.parity_h_um(428.967),280.0,places=1)
 def test_results_consistency(self):
  r=json.loads((HERE/"results.json").read_text())
  self.assertFalse(r["system_ready"]); self.assertFalse(r["production_approved"])
  self.assertEqual(r["drc_lvs_rerun"]["magic_drc_errors_hier_flat"],[0,0])
  self.assertTrue(r["drc_lvs_rerun"]["netgen_lvs_match_unique"])
  self.assertEqual(r["capability_audit"]["klayout"]["status"],"TOOL_BLOCKED_FOUNDRY_DRC")
if __name__=="__main__": unittest.main()
