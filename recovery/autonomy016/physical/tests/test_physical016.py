import json,pathlib,re,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(HERE))
import ledger016 as L
class T(unittest.TestCase):
 def test_ledger_x3_x6(self):
  s=L.scenarios()
  self.assertAlmostEqual(s["core125_x3_gate_floor_k"]["total_k"],432.132,places=3)
  self.assertAlmostEqual(s["core125_x3_layout_scaled_k"]["total_k"],439.253,places=3)
  self.assertAlmostEqual(s["core125_x6_gate_floor_k"]["total_k"],435.297,places=3)
  self.assertAlmostEqual(s["core125_x6_layout_scaled_k"]["total_k"],449.539,places=3)
  self.assertAlmostEqual(s["core125_x6_layout_plus_routing_k"]["total_k"],454.683,places=3)
 def test_all_optionC_fail(self):
  for v in L.scenarios().values():
   t=v if isinstance(v,float) else v["total_k"]
   self.assertLess(L.margins(t)["C_1650x275"],0)
  self.assertLess(L.margins(449.539)["Cplus_1650x290"],0)
  self.assertGreater(L.margins(449.539)["Cplus_1650x300"],0)
  self.assertAlmostEqual(L.parity_h_um(428.967),280.0,places=1)
  self.assertAlmostEqual(L.parity_h_um(449.539),292.4,places=1)
 def test_logs_fresh(self):
  m=(HERE/"geometry/magic_rerun016.log").read_text()
  self.assertEqual([int(x) for x in re.findall(r"Total DRC errors found: (\d+)",m)],[0,0])
  self.assertNotIn("Error in loading technology",m)
  n=(HERE/"geometry/netgen_lvs016.log").read_text()
  self.assertIn("Final result: Circuits match uniquely.",n)
 def test_pex_cap_only(self):
  p=(HERE/"geometry/ws_cascode_2row_pex016.spice").read_text()
  caps=[float(x) for x in re.findall(r'^C\d+ \S+ \S+ ([\d.]+)f',p,re.M)]
  self.assertEqual(len(caps),13); self.assertAlmostEqual(sum(caps),271.336,places=3)
  self.assertEqual(len(re.findall(r'^R\d+',p,re.M)),0)
 def test_results_honest(self):
  r=json.loads((HERE/"results.json").read_text())
  self.assertFalse(r["system_ready"]); self.assertFalse(r["production_approved"])
  self.assertFalse(r["afe_ledger"]["core125_adopted"])
  self.assertEqual(r["pex"]["status"],"CAP_ONLY_FRESH")
  self.assertIn("TOOL_BLOCKED",r["physical_readiness"]["foundry_drc_klayout"])
if __name__=="__main__": unittest.main()
