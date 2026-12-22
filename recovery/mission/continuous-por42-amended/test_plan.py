import json,pathlib,unittest
P=json.loads((pathlib.Path(__file__).parent/"plan.json").read_text())
class T(unittest.TestCase):
 def test_cap(self): self.assertEqual((len(P["runs"]),P["cap"],P["contingency"]),(42,42,0))
 def test_amend(self):
  a=P["amendments_2026_12_22"]; L=P["limits"]
  self.assertTrue(P["diagnostic_only"]); self.assertEqual(P["temperature_qualification"],"OPEN_NOT_IN_CAP42")
  self.assertEqual(L["L1_raw_nb_overshoot_mV_max"],50)
  self.assertTrue(all(6.6<=v<=8.2 for v in L["L1_exceedance_x"].values()))
  self.assertIn("not_metering",L["L5_vref_band_status"])
  self.assertTrue(L["L6_dwell_uninterrupted"] and L["L6_timer_reset_on_invalid"] and not L["L6_partial_credit"])
  self.assertEqual(L["L8_timing_origin"],"t0_ramp_start")
  self.assertEqual((L["L10_premature_conversion_events_max"],L["L10_premature_relay_events_max"]),(0,0))
  self.assertTrue(P["mcu"]["separate_approval"]); self.assertFalse(P["production_approved"])
if __name__=="__main__": unittest.main()
