import json,pathlib,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(HERE))
import validate as v, contract_v2 as c
class T(unittest.TestCase):
    def setUp(self):
        self.c=v.compute(); self.m=json.loads((HERE/"METRICS.json").read_text())
        self.b=json.loads((HERE/"BLOCKER_REGISTER.json").read_text())
    def test_ledger(self):
        self.assertAlmostEqual(self.c["ledger_totals"]["nominal"]["total_k"],396.886,places=3)
        self.assertAlmostEqual(self.c["scenarios_k"]["headline_014_chop3_clamp_pgaWL2"],428.967,places=3)
        self.assertLess(self.c["margins_k"]["headline_014_chop3_clamp_pgaWL2"]["C_1650x275"]["usable_k"],0)
    def test_validate_pass_and_negative(self):
        self.assertEqual(v.validate(self.m,self.c,self.b),[])
        bad=json.loads(json.dumps(self.b)); bad["counts"]["retired_parents"]=1
        self.assertTrue(v.validate(self.m,self.c,bad))
    def test_geometry_model(self):
        g=self.c["geometry"]; self.assertEqual(g["counts"]["BO"],16); self.assertAlmostEqual(g["bbox_area_um2"],3559.8,places=1)
    def test_contract_v2(self):
        env,red,errs=c.make_envelope("smart_meter_to_aeic","r1","afe","fit?",
          {"source_mission":"autonomy014","evidence_level":"estimate","label":"[E]"},
          metrics={"cpa":"UNKNOWN"},geometry={"status":"TOOL_BLOCKED"},blocker_delta={"retired":0})
        self.assertEqual(errs,[])
        bad=dict(env); bad["contract_version"]="1.0"; self.assertTrue(c.validate_envelope(bad))
        bad2=json.loads(json.dumps(env)); bad2["metrics"]={"cpa":1.5}; self.assertTrue(c.validate_envelope(bad2))
        bad3=json.loads(json.dumps(env)); bad3["blocker_delta"]={"retired":1}; self.assertTrue(c.validate_envelope(bad3))
    def test_sanitize(self):
        clean,red=c.sanitize({"api_key":"x","v":float("nan"),"p":"/home/u/f"})
        self.assertNotIn("api_key",clean); self.assertIsNone(clean["v"]); self.assertTrue(red)
if __name__=="__main__": unittest.main()
