import copy, math, sys, unittest
sys.path.insert(0, __file__.rsplit("/tests/",1)[0]+"/src")
from evidence_adapter import (Gate, Record, AcceptanceManifest,
                              register_manifest, verify, sha256_bytes)

SCH=b"schematic-v1"; RAW=b"raw-v1"
PROV={"pdk":"gf180mcu","deck":"d1","model":"m1","simulator":"ngspice42","seed":"1"}
def manifest(**kw):
    d=dict(manifest_id="evo001-test-v1",
      gates=(Gate("gain_db","dB",lo=50,corners=("tt27","ss105")),
             Gate("power_w","W",hi=0.01,corners=("tt27","ss105"))),
      expected_artifacts=(("schematic",sha256_bytes(SCH)),("raw",sha256_bytes(RAW))),
      topology_hash="topo1",
      expected_provenance=tuple(sorted(PROV.items())))
    d.update(kw); return AcceptanceManifest(**d)
M=manifest(); register_manifest(M)
def base():
    return Record("cand1",{"schematic":SCH,"raw":RAW},
      {"gain_db":{"tt27":(60.0,"dB"),"ss105":(55.0,"dB")},
       "power_w":{"tt27":(0.001,"W"),"ss105":(0.0012,"W")}},
      M, topology_hash="topo1", provenance=dict(PROV))

class T(unittest.TestCase):
    # --- original 16 tests, preserved ---
    def bad(self,mut):
        r=base(); mut(r); v=verify(r)
        self.assertEqual(v["verdict"],"NOT_QUALIFIED",v); return v
    def test_positive(self): self.assertEqual(verify(base())["verdict"],"QUALIFIED")
    def test_false_flags_impossible_negative(self):
        def m(r):
            r.submitted_flags={"qualified":True,"reward":1,"drc":0}
            r.measurements["power_w"]["tt27"]=(-5.0,"W")
        self.assertIn("IMPOSSIBLE_NEGATIVE:power_w:tt27",self.bad(m)["errors"])
    def test_relative_win_absolute_fail(self):
        self.bad(lambda r: r.measurements["gain_db"].update(ss105=(49.9,"dB")))
    def test_missing_corner(self): self.bad(lambda r: r.measurements["gain_db"].pop("ss105"))
    def test_missing_gate(self): self.bad(lambda r: r.measurements.pop("power_w"))
    def test_stale_hash(self): self.bad(lambda r: r.artifact_bytes.update(schematic=b"other"))
    def test_partial_manifest(self): self.bad(lambda r: r.artifact_bytes.pop("raw"))
    def test_nan(self): self.bad(lambda r: r.measurements["gain_db"].update(tt27=(math.nan,"dB")))
    def test_inf(self): self.bad(lambda r: r.measurements["gain_db"].update(tt27=(math.inf,"dB")))
    def test_bool(self): self.bad(lambda r: r.measurements["gain_db"].update(tt27=(True,"dB")))
    def test_wrong_unit(self): self.bad(lambda r: r.measurements["gain_db"].update(tt27=(60.0,"V/V")))
    def test_timeout(self): self.bad(lambda r: setattr(r,"status","timeout"))
    def test_crash_partial(self):
        def m(r): r.status="crash"; r.artifact_bytes.pop("raw")
        self.bad(m)
    def test_topology_change(self): self.bad(lambda r: setattr(r,"topology_hash","topo2"))
    def test_missing_provenance(self): self.bad(lambda r: r.provenance.pop("seed"))
    def test_no_gates(self): self.bad(lambda r: setattr(r,"gates",[]))

    # --- corrective-closure defect regressions ---
    def test_unauthorized_manifest(self):
        r=base(); r.manifest=manifest(manifest_id="attacker")
        self.assertIn("UNAUTHORIZED_MANIFEST",verify(r)["errors"])
        self.assertEqual(verify(r)["verdict"],"NOT_QUALIFIED")
    def test_relaxed_threshold_substitution(self):
        r=base(); r.measurements["gain_db"]["ss105"]=(10.0,"dB")
        r.manifest=manifest(gates=(Gate("gain_db","dB",lo=5,corners=("tt27","ss105")),
                                   Gate("power_w","W",hi=0.01,corners=("tt27","ss105"))))
        self.assertEqual(verify(r)["verdict"],"NOT_QUALIFIED")
    def test_missing_mandatory_gate_in_manifest(self):
        r=base(); r.manifest=manifest(gates=(Gate("gain_db","dB",lo=50,corners=("tt27","ss105")),))
        self.assertEqual(verify(r)["verdict"],"NOT_QUALIFIED")
    def test_empty_manifest_rejected(self):
        with self.assertRaises(ValueError): manifest(gates=())
        with self.assertRaises(ValueError): manifest(expected_artifacts=())
    def test_duplicate_gate_rejected(self):
        g=Gate("gain_db","dB",lo=50,corners=("tt27",))
        with self.assertRaises(ValueError): manifest(gates=(g,g))
    def test_unbounded_gate_rejected(self):
        with self.assertRaises(ValueError): Gate("x","V")
    def test_topology_protection_disabled_rejected(self):
        with self.assertRaises(ValueError): manifest(topology_hash="")
    def test_wrong_provenance(self):
        self.bad(lambda r: r.provenance.update(pdk="other-pdk"))
    def test_unexpected_corner_validated(self):
        def m(r): r.measurements["power_w"]["ff105"]=(-1.0,"W")
        v=self.bad(m)
        self.assertTrue(any("UNEXPECTED_CORNER" in e for e in v["errors"]),v)
        self.assertTrue(any("IMPOSSIBLE_NEGATIVE" in e for e in v["errors"]),v)
    def test_unexpected_gate_validated(self):
        def m(r): r.measurements["evil"]={"tt27":(math.nan,"V")}
        v=self.bad(m); self.assertTrue(any("UNEXPECTED_GATE" in e for e in v["errors"]),v)
    def test_self_declared_hash_not_proof(self):
        # submitting the expected hash string instead of bytes must fail
        self.bad(lambda r: r.artifact_bytes.update(schematic=sha256_bytes(SCH)))
    def test_malformed_inputs_controlled(self):
        for mut in (lambda r: setattr(r,"measurements","junk"),
                    lambda r: setattr(r,"measurements",None),
                    lambda r: r.measurements.update(gain_db="junk"),
                    lambda r: r.measurements["gain_db"].update(tt27=60.0),
                    lambda r: r.measurements["gain_db"].update(tt27=("60","dB")),
                    lambda r: setattr(r,"artifact_bytes",[1,2]),
                    lambda r: setattr(r,"provenance",None),
                    lambda r: setattr(r,"manifest",None)):
            v=self.bad(mut); self.assertIn("digest",v)
        self.assertEqual(verify(None)["verdict"],"NOT_QUALIFIED")
        self.assertEqual(verify("junk")["verdict"],"NOT_QUALIFIED")
    def test_digest_binds_measurements_and_manifest(self):
        d0=verify(base())["digest"]
        r=base(); r.measurements["gain_db"]["tt27"]=(61.0,"dB")
        self.assertNotEqual(d0,verify(r)["digest"])
        r=base(); r.provenance["seed"]="2"  # wrong provenance + digest change
        self.assertNotEqual(d0,verify(r)["digest"])
    def test_manifest_immutable(self):
        with self.assertRaises(Exception): M.topology_hash="x"
    def test_forged_empty_manifest_object(self):
        r=base(); m=manifest(); object.__setattr__(m,"gates",())
        r.manifest=m
        self.assertEqual(verify(r)["verdict"],"NOT_QUALIFIED")
if __name__=="__main__": unittest.main(verbosity=2)
