#!/usr/bin/env python3
"""Tests for closure_controller.py. Run: python3 -m unittest test_closure_controller -v"""
import copy, json, unittest
from pathlib import Path
import closure_controller as cc

REG = json.loads((Path(__file__).parent / "closure_register063.json").read_text())

def one(**kw):
    b = {"id": "T-1", "sev": "P0", "status": "FAIL", "criterion": "c",
         "measured": "m", "next": "n", "evidence": "e",
         "evidence_kind": "measured", "reserved": False}
    b.update(kw); return {"blockers": [b]}

class TestRegister063(unittest.TestCase):
    def test_shipped_register_valid(self):
        self.assertEqual(cc.validate(REG), [])
    def test_closure_not_claimable_six_p0_open(self):
        s = cc.summary(REG)
        self.assertFalse(s["closure_claimable"]); self.assertEqual(len(s["open_p0"]), 6)
    def test_reserved_never_auto_dispatched(self):
        nxt = cc.next_actions(REG)
        auto = {a["id"] for a in nxt["auto_dispatchable"]}
        owner = {a["id"] for a in nxt["owner_gated"]}
        self.assertFalse(auto & owner)
        self.assertIn("SM-P1-POR", owner); self.assertIn("SM-P1-DIGITAL-LINT", auto)
    def test_next_sorted_p0_first(self):
        sevs = [a["sev"] for a in cc.next_actions(REG)["auto_dispatchable"]]
        self.assertEqual(sevs, sorted(sevs, key={"P0":0,"P1":1,"P2":2}.get))

class TestRules(unittest.TestCase):
    def test_estimate_cannot_retire(self):
        errs = cc.validate(one(status="RETIRED", evidence_kind="estimate"))
        self.assertTrue(any("cannot retire" in e for e in errs))
        self.assertFalse(cc.can_retire(one()["blockers"][0], "screen")[0])
    def test_measured_can_retire(self):
        self.assertEqual(cc.validate(one(status="RETIRED")), [])
        self.assertTrue(cc.can_retire(one()["blockers"][0], "measured")[0])
    def test_owner_decision_retirement_needs_owner(self):
        b = one(status="RETIRED", evidence_kind="owner_decision")["blockers"][0]
        self.assertEqual(cc.validate({"blockers": [b]}), [])
        self.assertFalse(cc.can_retire(b, "owner_decision")[0])
        self.assertTrue(cc.can_retire(b, "owner_decision", owner_approved=True)[0])
    def test_reserved_retirement_needs_owner(self):
        b = one(reserved=True)["blockers"][0]
        self.assertFalse(cc.can_retire(b, "measured")[0])
        self.assertTrue(cc.can_retire(b, "measured", owner_approved=True)[0])
    def test_duplicate_and_bad_fields_rejected(self):
        reg = one(); reg["blockers"].append(copy.deepcopy(reg["blockers"][0]))
        self.assertTrue(any("duplicate" in e for e in cc.validate(reg)))
        self.assertTrue(cc.validate(one(sev="P9")))
        self.assertTrue(cc.validate(one(status="PASS")))
        self.assertTrue(cc.validate(one(measured="  ")))
        self.assertTrue(cc.validate(one(reserved="yes")))
    def test_all_p0_retired_is_claimable(self):
        reg = one(status="RETIRED")
        self.assertTrue(cc.summary(reg)["closure_claimable"])

if __name__ == "__main__":
    unittest.main()
