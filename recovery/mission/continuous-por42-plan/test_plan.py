import json, pathlib, unittest
P=json.loads((pathlib.Path(__file__).parent/"plan.json").read_text())
class T(unittest.TestCase):
 def test_cap(self): self.assertEqual(len(P["runs"]),42); self.assertEqual(P["cap"],42); self.assertEqual(P["contingency"],0)
 def test_unique(self): self.assertEqual(len({r["id"] for r in P["runs"]}),42)
 def test_blocks(self):
  from collections import Counter; c=Counter(r["block"] for r in P["runs"])
  self.assertEqual(c,{"A_anchor":9,"B_gated_chV":9,"C_gated_all6":9,"D_brownout":6,"E_comparator":9})
 def test_limits(self):
  L=P["limits"]; self.assertEqual(L["L1_raw_nb_overshoot_mV_max"],50)
  self.assertTrue(all(v>50 for v in L["anchor_mV"].values()))  # raw FAIL today, retained
  lo,hi=L["L5_vref_band_V_proposed"]; self.assertLess(lo,1.216); self.assertGreater(hi,1.216)
 def test_mcu(self):
  m=P["mcu"]; self.assertEqual(m["reserve_B"]-m["measured_imem_B"],m["left_B"])
  self.assertLess(m["left_B"],m["reserve_target_B"])  # reserve target broken, owner pick required
 def test_no_production(self): self.assertFalse(P["production_approved"])
if __name__=="__main__": unittest.main()
