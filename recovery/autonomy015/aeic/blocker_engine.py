#!/usr/bin/env python3
"""AUTONOMY-015 blocker-closure engine (strengthens C12).

The 12 parent blockers (autonomy014 BLOCKER_REGISTER: 12 open /
0 retired) as machine-readable closure gates: acceptance criteria
(field, comparator, threshold, minimum fidelity tier, minimum
independent producers), dependencies, budgets, owner gates.
Closure is impossible without evidence meeting every criterion --
empty/partial/wrong-tier/single-witness/dependency-open/reserved-
without-owner submissions are refused with named reasons (negative
controls in tests). Reopen on contradicting evidence cascades to
closed dependents. Every transition is hash-chained (014 artifacts
content_hash) and persistence is snapshot-hash verified: a tampered
register file is refused, not trusted.

Honest limit: the engine enforces evidence shape, tier, independence
and arithmetic. It cannot judge whether a supplied measurement is
true; that remains qualification.py + owner gates. Initial state is
12 OPEN / 0 CLOSED -- this engine retires nothing by itself.
"""
import json
import math
import os
import re

from _reuse import mod014

artifacts = mod014("artifacts")
fidelity = mod014("fidelity")
TIER_INDEX = fidelity.TIER_INDEX
_SHA = re.compile(r"^[0-9a-f]{64}$")


def _crit(cid, desc, field, op, threshold, tier, producers=1):
    return {"id": cid, "description": desc, "field": field, "op": op,
            "threshold": threshold, "min_tier": tier,
            "min_producers": producers}


def _blocker(bid, title, severity, criteria, deps=(), owner=False,
             budget_sims=48):
    return {"id": bid, "title": title, "severity": severity,
            "status": "OPEN", "criteria": criteria,
            "depends_on": list(deps), "owner_gate": owner,
            "budget": {"max_sims": budget_sims, "spent_sims": 0},
            "closure": None, "history": []}


# Titles/severities copied from autonomy014/physical_system/
# BLOCKER_REGISTER.json (P01-P12). Thresholds from the mission record
# (500uV D gate, 85dB @20mV, 50mV raw overshoot, 20us dwell, 10% FW
# reserve); none relaxed here.
def default_blockers():
    return [
     _blocker("P01", "chopper mismatch MC sigma FAIL (FR-002)", "FAIL",
       [_crit("mc_n", "paired-seed MC sample count", "mc_n", ">=", 30,
              "T3_sim_qualified", 2),
        _crit("mc_gate", "|mean|+3sigma D error, worst corner (uV)",
              "mean_plus_3sigma_uv", "<=", 500, "T3_sim_qualified", 2),
        _crit("mc_corners", "corners covered by MC", "corners_covered",
              ">=", 5, "T3_sim_qualified")],
       deps=["P02"], budget_sims=180),
     _blocker("P02", "device rating/excursion abs-max UNKNOWN (FR-003)",
       "BLOCKED",
       [_crit("rating_margin", "rating minus max terminal excursion (V)",
              "rating_margin_v", ">=", 0, "T0_analytic"),
        _crit("rating_dispositioned", "foundry/rating disposition recorded",
              "rating_dispositioned", "is_true", True, "T0_analytic")],
       owner=True, budget_sims=12),
     _blocker("P03", "PGA flicker + fnoicor model, "
       "CHOPPED_NOISE_BLOCKED (FR-004/006)", "BLOCKED",
       [_crit("flicker_sndr", "fnoicor=1 chopped SNDR at 20mV (dB)",
              "fnoicor1_sndr20_db", ">=", 85, "T3_sim_qualified", 2),
        _crit("noise_method", "PSS/Pnoise or tran-noise method qualified",
              "chopped_noise_method_qualified", "is_true", True,
              "T3_sim_qualified")],
       deps=["P10"], budget_sims=96),
     _blocker("P04", "ADC 20mV SNDR FAIL (FR-005)", "FAIL",
       [_crit("sndr20", "measured SNDR at 20mVpk (dB)", "sndr20_db",
              ">=", 85, "T3_sim_qualified", 2),
        _crit("vin", "input amplitude of the measurement (mVpk)",
              "vin_pk_mv", "==", 20, "T3_sim_qualified")],
       deps=["P03", "P10"], budget_sims=96),
     _blocker("P05", "AFE area/floorplan fit FAIL (FR-007)", "FAIL",
       [_crit("afe_margin", "keepout minus AFE total incl. guard (um2)",
              "afe_margin_um2", ">=", 0, "T4_physical", 2),
        _crit("unproven", "unproven-geometry fraction of AFE",
              "unproven_frac", "<=", 0.10, "T4_physical")],
       deps=["P09", "P10"], budget_sims=24),
     _blocker("P06", "digital detailed routing 259 iter4, freeze "
       "unsigned (FR-008)", "FAIL",
       [_crit("violations", "detailed-routing violations",
              "routing_violations", "==", 0, "T4_physical", 2),
        _crit("freeze", "RTL freeze signed", "freeze_signed", "is_true",
              True, "T0_analytic")],
       deps=["P05"], owner=True, budget_sims=24),
     _blocker("P07", "bandgap startup/POR bias_valid, POR42 reserved "
       "(FR-009)", "FAIL",
       [_crit("raw_overshoot", "raw nb overshoot (mV)",
              "raw_overshoot_mv", "<=", 50, "T3_sim_qualified", 2),
        _crit("dwell", "uninterrupted bias_valid dwell (us)",
              "bias_valid_dwell_us", ">=", 20, "T3_sim_qualified"),
        _crit("por42", "POR42 runs executed", "por42_runs", ">=", 42,
              "T3_sim_qualified")],
       owner=True, budget_sims=60),
     _blocker("P08", "security CRC-only + FW integrated fit "
       "(FR-010/011)", "FAIL",
       [_crit("fw_reserve", "integrated FW reserve fraction",
              "fw_reserve_frac", ">=", 0.10, "T2_sim_nominal", 2),
        _crit("aes", "hardware AES in integrated build", "aes_hardware",
              "is_true", True, "T2_sim_nominal"),
        _crit("not_crc_only", "CRC-only security removed", "crc_only",
              "is_false", False, "T2_sim_nominal")],
       budget_sims=24),
     _blocker("P09", "KLayout foundry DRC TOOL_BLOCKED (FR-012)",
       "BLOCKED",
       [_crit("deck_done", "foundry deck completed", "deck_completed",
              "is_true", True, "T4_physical"),
        _crit("drc_errors", "foundry DRC errors", "foundry_drc_errors",
              "==", 0, "T4_physical", 2)],
       owner=True, budget_sims=12),
     _blocker("P10", "sensor scaling/spec freeze owner (FR-014)",
       "BLOCKED",
       [_crit("frozen", "sensor scaling frozen and recorded",
              "sensor_scaling_frozen", "is_true", True, "T0_analytic")],
       owner=True, budget_sims=1),
     _blocker("P11", "AEIC qualification RD-011B/RD-012 (FR-015)",
       "BLOCKED",
       [_crit("py313", "RD-011B Python3.13 prescribed rerun pass",
              "py313_rerun_pass", "is_true", True, "T2_sim_nominal"),
        _crit("rd012", "RD-012 independent sign-off",
              "rd012_signoff", "is_true", True, "T2_sim_nominal", 2)],
       owner=True, budget_sims=12),
     _blocker("P12", "conditional screens unqualified: chopper "
       "nominal/PGA servo (FR-001/013)", "CONDITIONAL_PASS",
       [_crit("real_mos", "real-MOS chopper all-corner pass (not ideal)",
              "real_mos_chopper_pass", "is_true", True,
              "T3_sim_qualified", 2),
        _crit("servo", "PGA servo qualified incl. startup/leakage",
              "pga_servo_qualified", "is_true", True,
              "T3_sim_qualified")],
       deps=["P01", "P03"], budget_sims=96),
    ]


def _satisfies(value, op, threshold):
    if value is None or (isinstance(value, float)
                         and not math.isfinite(value)):
        return False
    if op == "is_true":
        return value is True
    if op == "is_false":
        return value is False
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return {">=": value >= threshold, "<=": value <= threshold,
            "==": value == threshold}[op]


class BlockerEngine:
    def __init__(self, blockers=None):
        self.blockers = {b["id"]: b for b in
                         (blockers or default_blockers())}
        self.audit = []          # hash-chained events
        defects = self.validate()
        if defects:
            raise ValueError(f"invalid blocker register: {defects}")

    # ---------------------------------------------------------- audit
    def _record(self, event, data):
        rec = {"seq": len(self.audit), "event": event, "data": data,
               "prev_hash": self.audit[-1]["record_hash"]
               if self.audit else "GENESIS"}
        rec["record_hash"] = artifacts.content_hash(rec)
        self.audit.append(rec)
        return rec

    def verify_audit(self):
        prev = "GENESIS"
        for i, r in enumerate(self.audit):
            if r["seq"] != i or r["prev_hash"] != prev:
                return False, f"chain break at seq {i}"
            body = {k: r[k] for k in r if k != "record_hash"}
            if artifacts.content_hash(body) != r["record_hash"]:
                return False, f"edited record at seq {i}"
            prev = r["record_hash"]
        return True, f"{len(self.audit)} records, chain intact"

    # ------------------------------------------------------- validate
    def validate(self):
        defects = []
        if len(self.blockers) != 12:
            defects.append(f"expected 12 blockers, got "
                           f"{len(self.blockers)}")
        for b in self.blockers.values():
            if not b["criteria"]:
                defects.append(f"{b['id']}: no acceptance criteria")
            for c in b["criteria"]:
                if c["min_tier"] not in TIER_INDEX:
                    defects.append(f"{b['id']}/{c['id']}: bad tier")
                if c["op"] not in (">=", "<=", "==", "is_true",
                                   "is_false"):
                    defects.append(f"{b['id']}/{c['id']}: bad op")
            for d in b["depends_on"]:
                if d not in self.blockers:
                    defects.append(f"{b['id']}: unknown dependency {d}")
            if b["budget"]["max_sims"] <= 0:
                defects.append(f"{b['id']}: non-positive budget")
        # acyclicity
        state = {}

        def visit(bid, stack):
            if state.get(bid) == "done":
                return
            if state.get(bid) == "open":
                defects.append(f"dependency cycle {stack + [bid]}")
                return
            state[bid] = "open"
            for d in self.blockers[bid]["depends_on"]:
                if d in self.blockers:
                    visit(d, stack + [bid])
            state[bid] = "done"

        for bid in self.blockers:
            visit(bid, [])
        return defects

    def counts(self):
        closed = [b for b in self.blockers.values()
                  if b["status"] == "CLOSED"]
        return {"open_parents": len(self.blockers) - len(closed),
                "retired_parents": len(closed),
                "production_approved": False}

    def ready(self):
        """Blockers whose dependencies are closed (workable now)."""
        return sorted(b["id"] for b in self.blockers.values()
                      if b["status"] != "CLOSED" and all(
                          self.blockers[d]["status"] == "CLOSED"
                          for d in b["depends_on"]))

    # --------------------------------------------------------- closure
    def attempt_closure(self, blocker_id, evidence):
        """evidence: {criteria:{crit_id:{value,tier,refs:[{ref,
        producer,sha256?}]}}, owner_approval:{approver,ref}|None,
        spent_sims:int}. Returns verdict dict; never closes on
        insufficient evidence."""
        b = self.blockers.get(blocker_id)
        if b is None:
            return {"blocker": blocker_id, "status": "REFUSED",
                    "reasons": [f"unknown blocker {blocker_id!r}"]}
        reasons = []
        if b["status"] == "CLOSED":
            reasons.append("already CLOSED; reopen first if evidence "
                           "changed")
        for d in b["depends_on"]:
            if self.blockers[d]["status"] != "CLOSED":
                reasons.append(f"dependency {d} is "
                               f"{self.blockers[d]['status']}, not CLOSED")
        if b["owner_gate"]:
            oa = (evidence or {}).get("owner_approval") or {}
            if not oa.get("approver") or not oa.get("ref"):
                reasons.append("owner-gated blocker: closure needs "
                               "owner_approval {approver, ref}")
        spent = (evidence or {}).get("spent_sims", 0)
        if not isinstance(spent, (int, float)) or isinstance(spent, bool) \
                or spent < 0:
            reasons.append("spent_sims must be a non-negative number")
        elif b["budget"]["spent_sims"] + spent > b["budget"]["max_sims"]:
            reasons.append(
                f"budget exceeded: spent {b['budget']['spent_sims']}"
                f"+{spent} > max_sims {b['budget']['max_sims']}; "
                "escalate, do not close over budget")
        supplied = (evidence or {}).get("criteria") or {}
        for c in b["criteria"]:
            ev = supplied.get(c["id"])
            if not ev:
                reasons.append(f"criterion {c['id']}: no evidence "
                               f"({c['description']})")
                continue
            if not _satisfies(ev.get("value"), c["op"], c["threshold"]):
                reasons.append(
                    f"criterion {c['id']}: value {ev.get('value')!r} "
                    f"does not satisfy {c['field']} {c['op']} "
                    f"{c['threshold']!r}")
            tier = ev.get("tier")
            if tier not in TIER_INDEX:
                reasons.append(f"criterion {c['id']}: missing/unknown "
                               f"evidence tier {tier!r}")
            elif TIER_INDEX[tier] < TIER_INDEX[c["min_tier"]]:
                reasons.append(
                    f"criterion {c['id']}: evidence tier {tier} below "
                    f"required {c['min_tier']} (claim exceeds fidelity "
                    "ceiling)")
            refs = [r for r in ev.get("refs") or [] if r.get("ref")]
            producers = {r.get("producer") for r in refs
                         if r.get("producer")}
            if not refs:
                reasons.append(f"criterion {c['id']}: no evidence refs")
            if len(producers) < c["min_producers"]:
                reasons.append(
                    f"criterion {c['id']}: {len(producers)} independent "
                    f"producer(s), needs >={c['min_producers']}")
            for r in refs:
                if r.get("sha256") and not _SHA.match(str(r["sha256"])):
                    reasons.append(f"criterion {c['id']}: ref "
                                   f"{r['ref']!r} sha256 malformed")
        if reasons:
            self._record("closure_refused",
                         {"blocker": blocker_id, "reasons": reasons})
            return {"blocker": blocker_id, "status": "REFUSED",
                    "reasons": reasons, "counts": self.counts()}
        b["budget"]["spent_sims"] += spent
        b["status"] = "CLOSED"
        b["closure"] = {"evidence": supplied,
                        "owner_approval": evidence.get("owner_approval"),
                        "spent_sims": spent}
        b["history"].append({"event": "closed", "spent_sims": spent})
        self._record("closed", {"blocker": blocker_id,
                                "spent_sims": spent})
        return {"blocker": blocker_id, "status": "CLOSED",
                "reasons": [], "counts": self.counts()}

    def reopen(self, blocker_id, reason, refs=()):
        b = self.blockers.get(blocker_id)
        if b is None:
            return {"blocker": blocker_id, "status": "REFUSED",
                    "reasons": [f"unknown blocker {blocker_id!r}"]}
        if b["status"] != "CLOSED":
            return {"blocker": blocker_id, "status": "REFUSED",
                    "reasons": [f"only a CLOSED blocker reopens "
                                f"(status {b['status']})"]}
        if not reason or not [r for r in refs if r.get("ref")]:
            return {"blocker": blocker_id, "status": "REFUSED",
                    "reasons": ["reopen needs a reason + contradicting "
                                "evidence refs"]}
        reopened = []
        queue = [blocker_id]
        while queue:
            bid = queue.pop(0)
            cur = self.blockers[bid]
            if cur["status"] != "CLOSED":
                continue
            cur["status"] = "REOPENED"
            cur["history"].append({"event": "reopened",
                                   "reason": reason if bid == blocker_id
                                   else f"dependency {blocker_id} "
                                        "reopened"})
            cur["closure"] = None
            reopened.append(bid)
            queue += [o["id"] for o in self.blockers.values()
                      if bid in o["depends_on"]
                      and o["status"] == "CLOSED"]
        self._record("reopened", {"blocker": blocker_id,
                                  "reason": reason,
                                  "cascade": reopened})
        return {"blocker": blocker_id, "status": "REOPENED",
                "cascade": reopened, "counts": self.counts()}

    # ----------------------------------------------------- persistence
    def to_dict(self):
        body = {"register": "AUTONOMY015 BLOCKER_CLOSURE_ENGINE",
                "counts": self.counts(),
                "blockers": [self.blockers[k]
                             for k in sorted(self.blockers)],
                "audit": self.audit}
        body["snapshot_hash"] = artifacts.content_hash(body)
        return body

    def save(self, path):
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            f.write(artifacts.canonical_json(self.to_dict()))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)

    @classmethod
    def load(cls, path):
        with open(path) as f:
            body = json.load(f)
        expect = body.pop("snapshot_hash", None)
        if artifacts.content_hash(body) != expect:
            raise ValueError("blocker register snapshot_hash mismatch: "
                             "tampered/corrupted, load refused")
        eng = cls.__new__(cls)
        eng.blockers = {b["id"]: b for b in body["blockers"]}
        eng.audit = body["audit"]
        ok, detail = eng.verify_audit()
        if not ok:
            raise ValueError(f"audit chain invalid: {detail}")
        defects = eng.validate()
        if defects:
            raise ValueError(f"invalid blocker register: {defects}")
        return eng
