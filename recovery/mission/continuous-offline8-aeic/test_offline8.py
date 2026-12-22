#!/usr/bin/env python3
import copy, math, pathlib, sys, unittest
HERE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
import coverage_audit, fence_guard as G, cpa_telemetry_v2 as C2
from prototypes.rd010 import Quantity
Q=Quantity

class Coverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.cov=coverage_audit.audit()
    def test_registry_36(self):
        self.assertEqual(self.cov["registry_equations"],36)
        self.assertEqual(sum(self.cov["registry_families"].values()),36)
        self.assertEqual(self.cov["mapping_errors"],[])
    def test_bounds_deriv(self):
        self.assertEqual(self.cov["inputs_total"],118)
        self.assertEqual(self.cov["inputs_no_hi_bound"],107)
        self.assertEqual(self.cov["inputs_no_bounds"],1)
        self.assertEqual(self.cov["derivative_coverage"],"80/118")
    def test_zero_coverage_product_families(self):
        z={r["id"] for r in self.cov["families_ranked"] if r["registered_count"]==0}
        self.assertTrue({"switch_level_shifter","comparator","chop_az_cds",
                         "ref_buffer_vcm_dac","por","temp_sensor","drivers"}<=z)
    def test_ranking_sorted(self):
        s=[r["priority_score_E"] for r in self.cov["families_ranked"]]
        self.assertEqual(s,sorted(s,reverse=True))

class Guard(unittest.TestCase):
    def test_absurd_registry(self):
        with self.assertRaises(G.GuardAbstain):
            G.guarded_evaluate("intrinsic_gain",gm_s=Q(1e-3,"S"),ro_ohm=Q(1e308,"ohm"))
        with self.assertRaises(G.GuardAbstain):  # vbe unbounded in registry
            G.guarded_evaluate("bandgap_vref",vbe_v=Q(-1,"V"),k_ratio=Q(10,"1"),
                               n_area_ratio=Q(8,"1"),temp_k=Q(300,"K"))
        with self.assertRaises(G.GuardAbstain):  # extra kw
            G.guarded_evaluate("thermal_voltage",temp_k=Q(300,"K"),zzz=Q(1,"1"))
    def test_legit_passes(self):
        self.assertAlmostEqual(G.guarded_evaluate("thermal_voltage",temp_k=Q(300,"K")).value,0.02585,places=4)
    def test_dxmax_leaks_closed(self):
        dx=G._load("dx8","continuous-offline3-aeic/dxmax_sc_offset.py")
        base=dict(vos_sys=dx.volt_from_mv(-0.662),vos_rand=dx.volt(0),gain_db=dx.db(70),
                  r=dx.dimensionless(0.5),c0=dx.volt_from_uv(10),c1=dx.volt_from_uv(-10))
        self.assertGreater(G.guarded_dxmax(**base).dxmax_uv,400)
        for mut in (dict(zzz=1),dict(vos_sys=dx.volt(100),vos_rand=dx.volt(-100))):
            with self.assertRaises(G.GuardAbstain): G.guarded_dxmax(**{**base,**mut})
        q=dx.volt(0.001); object.__setattr__(q,"value",float("nan"))
        with self.assertRaises(G.GuardAbstain): G.guarded_dxmax(**{**base,"vos_sys":q})
    def test_sens_nan_closed(self):
        for kw in (dict(budget=float("nan")),dict(budget=True),dict(trust=float("nan")),dict(tau=float("inf"))):
            with self.assertRaises(G.GuardAbstain): G.guarded_guided([0]*4,**kw)

class CpaV2(unittest.TestCase):
    def syn(self): return C2.synthetic_example()
    def test_synthetic_labelled(self):
        r=self.syn(); self.assertEqual(r["cpa"],6000.0); self.assertEqual(r["ttvd_s_computed"],12600.0)
        self.assertEqual(r["cpa_basis"],"synthetic_illustrative")
    def test_headline_unknown_censored(self):
        r=C2.real_headline_record(); self.assertIsNone(r["cpa"]); self.assertIsNone(r["ttvd_s_computed"])
        self.assertTrue(any("censored" in x for x in r["unknown_reasons"]))
    def test_v01_holes_closed(self):
        base=self.syn()
        for mut in (dict(n_false_accept=99),dict(evals_by_kind={"a":True,"b":69}),
                    dict(n_reuse=True),dict(verdict="FAIL")):
            r=copy.deepcopy(base); r.update(mut)
            # recompute cpa as make_record would, then validate must still fail
            with self.assertRaises(C2.Invalid,msg=str(mut)):
                kw={k:v for k,v in r.items() if k not in ("schema","cpa","unknown_reasons","ttvd_s_computed")}
                C2.make_record(**kw)
    def test_censored_no_number(self):
        r=self.syn(); kw={k:v for k,v in r.items() if k not in ("schema","cpa","unknown_reasons","ttvd_s_computed")}
        kw["ttvd"]={"status":"censored","ttvd_s":5,"censored_at_s":10,"clock_basis":"active_only"}
        with self.assertRaises(C2.Invalid): C2.make_record(**kw)
    def test_phase_leak(self):
        r=self.syn(); kw={k:v for k,v in r.items() if k not in ("schema","cpa","unknown_reasons","ttvd_s_computed")}
        kw["ttvd"]=dict(r["ttvd"],phase_s={"opt":1})
        with self.assertRaises(C2.Invalid): C2.make_record(**kw)
    def test_roundtrip(self):
        p=HERE/"telemetry_sample_v2.jsonl"; C2.emit([self.syn(),C2.real_headline_record()],p)
        self.assertEqual(len(C2.read(p)),2)

if __name__=="__main__": unittest.main(verbosity=2)

class CpaHetero(unittest.TestCase):
    def test_hetero_units_no_numeric_cpa(self):
        r=C2.synthetic_example()
        kw={k:v for k,v in r.items() if k not in ("schema","cpa","unknown_reasons","ttvd_s_computed")}
        kw["costs"]={f:{"value":1,"provenance":"synthetic","unit":u}
                     for f,u in zip(C2.COST_FIELDS,["a","b","c","d","e"])}
        out=C2.make_record(**kw)
        self.assertIsNone(out["cpa"])
        self.assertTrue(any("heterogeneous" in x for x in out["unknown_reasons"]))
