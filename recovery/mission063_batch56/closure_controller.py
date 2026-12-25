#!/usr/bin/env python3
"""Mission063 closure controller: machine-readable blocker register gate.

Register: closure_register063.json (seeded from Mission047 register,
updated with Batch5/6 measured evidence; no status upgraded on estimates).
Rules enforced:
  * schema: unique id, sev P0/P1/P2, status in STATUSES, non-empty
    criterion/measured/next/evidence, reserved is bool.
  * RETIRED requires evidence_kind=measured (estimate/screen/analytic
    evidence can never retire a blocker).
  * reserved (owner-gated) blockers are never auto-dispatched as next
    actions; they are reported separately.
  * --gate exits 1 while any P0 is FAIL/BLOCKED/CONDITIONAL (closure
    not claimable), 0 only when all P0 are RETIRED.
Usage: closure_controller.py [--register PATH] [--check|--gate|--summary|--next]
"""
import argparse, json, sys
from pathlib import Path

STATUSES = {"FAIL", "BLOCKED", "CONDITIONAL", "RETIRED"}
SEVS = {"P0", "P1", "P2"}
EVIDENCE_KINDS = {"measured", "estimate", "screen", "analytic", "documented",
                  "owner_decision"}
REQUIRED = ["id", "sev", "status", "criterion", "measured", "next",
            "evidence", "evidence_kind", "reserved"]
DEFAULT = Path(__file__).with_name("closure_register063.json")

def validate(reg):
    errors = []
    if not isinstance(reg, dict) or not isinstance(reg.get("blockers"), list):
        return ["register must be an object with a 'blockers' list"]
    seen = set()
    for b in reg["blockers"]:
        bid = b.get("id", "<missing id>")
        for f in REQUIRED:
            if f not in b or (isinstance(b[f], str) and not b[f].strip()):
                errors.append(f"{bid}: missing/empty '{f}'")
        if bid in seen: errors.append(f"{bid}: duplicate id")
        seen.add(bid)
        if b.get("sev") not in SEVS: errors.append(f"{bid}: bad sev {b.get('sev')!r}")
        if b.get("status") not in STATUSES:
            errors.append(f"{bid}: bad status {b.get('status')!r}")
        if b.get("evidence_kind") not in EVIDENCE_KINDS:
            errors.append(f"{bid}: bad evidence_kind {b.get('evidence_kind')!r}")
        if not isinstance(b.get("reserved"), bool):
            errors.append(f"{bid}: reserved must be bool")
        if (b.get("status") == "RETIRED"
                and b.get("evidence_kind") not in ("measured", "owner_decision")):
            errors.append(f"{bid}: RETIRED on {b.get('evidence_kind')} evidence "
                          "(estimate/screen/analytic cannot retire)")
    return errors

def summary(reg):
    bs = reg["blockers"]
    by = lambda key: {v: sum(1 for b in bs if b[key] == v)
                      for v in sorted({b[key] for b in bs})}
    open_p0 = [b["id"] for b in bs if b["sev"] == "P0" and b["status"] != "RETIRED"]
    return {"total": len(bs), "by_status": by("status"), "by_sev": by("sev"),
            "open_p0": open_p0, "closure_claimable": not open_p0,
            "reserved_open": [b["id"] for b in bs
                              if b["reserved"] and b["status"] != "RETIRED"]}

def next_actions(reg):
    """Auto-dispatchable actions only: open, non-reserved, P0 first.
    Reserved owner gates are returned separately, never dispatched."""
    rank = {"P0": 0, "P1": 1, "P2": 2}
    open_ = [b for b in reg["blockers"] if b["status"] != "RETIRED"]
    auto = sorted((b for b in open_ if not b["reserved"]),
                  key=lambda b: (rank[b["sev"]], b["id"]))
    owner = sorted((b for b in open_ if b["reserved"]),
                   key=lambda b: (rank[b["sev"]], b["id"]))
    fmt = lambda b: {"id": b["id"], "sev": b["sev"], "status": b["status"],
                     "next": b["next"]}
    return {"auto_dispatchable": [fmt(b) for b in auto],
            "owner_gated": [fmt(b) for b in owner]}

def can_retire(blocker, evidence_kind, owner_approved=False):
    """Transition guard for a proposed retirement."""
    if evidence_kind not in ("measured", "owner_decision"):
        return False, f"{evidence_kind} evidence cannot retire a blocker"
    if evidence_kind == "owner_decision" and not owner_approved:
        return False, "owner_decision retirement needs the owner decision on record"
    if blocker.get("reserved") and not owner_approved:
        return False, "reserved owner gate: explicit owner approval required"
    return True, "ok"

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--register", default=str(DEFAULT))
    ap.add_argument("--check", action="store_true", help="schema/rules only")
    ap.add_argument("--gate", action="store_true", help="exit 1 if any P0 open")
    ap.add_argument("--next", action="store_true", help="next actions JSON")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args(argv)
    reg = json.loads(Path(a.register).read_text())
    errors = validate(reg)
    if errors:
        print("INVALID register:"); [print(" -", e) for e in errors]
        return 2
    if a.next:
        print(json.dumps(next_actions(reg), indent=1)); return 0
    s = summary(reg)
    print(json.dumps(s, indent=1))
    if a.gate and not s["closure_claimable"]:
        print(f"GATE FAIL: {len(s['open_p0'])} P0 open: {s['open_p0']}",
              file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
