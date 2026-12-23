#!/usr/bin/env python3
"""AUTONOMY-014 knowledge store: verified / provisional / hypothesis /
rejected, with disciplined transitions.

Rules (the point of the store):
- hypothesis: an idea.  Needs a statement + a falsification test.
- provisional: some evidence, limits stated.  Needs >=1 evidence ref.
- verified: >=2 independent evidence refs (distinct producers) AND
  applicability limits AND an invalidation condition.  One simulation,
  however pretty, is provisional -- the 013 ideal-switch lesson.
- rejected: evidence against it, kept forever with the reason.
  Rejected entries can never be cited as support; revival is a NEW
  entry superseding the old one, never an edit.
- Demotion is always allowed (verified -> provisional/rejected) and
  recorded; promotion must re-earn its evidence.
History is append-only: every transition is a new immutable record in
a hash chain (see orchestrator.RecordLog for the shared mechanism).
"""
from dataclasses import dataclass, field

STATUSES = ("hypothesis", "provisional", "verified", "rejected")
# allowed transitions; anything else is a defect, not a shortcut
TRANSITIONS = {
    "hypothesis": {"provisional", "rejected"},
    "provisional": {"verified", "rejected", "hypothesis"},
    "verified": {"provisional", "rejected"},
    "rejected": set(),          # terminal; supersede with a new entry
}


class KnowledgeError(ValueError):
    pass


@dataclass
class Entry:
    entry_id: str
    statement: str
    status: str
    evidence: list = field(default_factory=list)   # [{ref, producer}]
    applicability_limits: list = field(default_factory=list)
    invalidation: str = ""
    falsification_test: str = ""
    supersedes: str = ""
    history: list = field(default_factory=list)    # [{from,to,reason}]

    def to_dict(self):
        return {"entry_id": self.entry_id, "statement": self.statement,
                "status": self.status, "evidence": list(self.evidence),
                "applicability_limits": list(self.applicability_limits),
                "invalidation": self.invalidation,
                "falsification_test": self.falsification_test,
                "supersedes": self.supersedes,
                "history": list(self.history)}


def _evidence_problems(entry, target):
    problems = []
    refs = [e for e in entry.evidence if e.get("ref")]
    producers = {e.get("producer") for e in refs if e.get("producer")}
    if target == "provisional" and not refs:
        problems.append("provisional needs >=1 evidence ref")
    if target == "verified":
        if len(refs) < 2:
            problems.append("verified needs >=2 evidence refs")
        if len(producers) < 2:
            problems.append("verified needs >=2 independent producers "
                            "(same tool twice is one witness)")
        if not entry.applicability_limits:
            problems.append("verified needs applicability_limits")
        if not entry.invalidation:
            problems.append("verified needs an invalidation condition")
    if target == "hypothesis" and not entry.falsification_test:
        problems.append("hypothesis needs a falsification_test")
    return problems


class KnowledgeStore:
    def __init__(self, max_entries=1024):
        self.max_entries = max_entries
        self._entries = {}

    def add(self, entry_id, statement, status="hypothesis",
            evidence=None, applicability_limits=None, invalidation="",
            falsification_test="", supersedes=""):
        if entry_id in self._entries:
            raise KnowledgeError(f"duplicate entry id {entry_id!r}: "
                                 "entries are immutable, supersede "
                                 "with a new id")
        if len(self._entries) >= self.max_entries:
            raise KnowledgeError("knowledge store bound reached")
        if status not in STATUSES:
            raise KnowledgeError(f"bad status {status!r}")
        if status == "rejected":
            raise KnowledgeError("an entry is born hypothesis/"
                                 "provisional/verified and rejected "
                                 "by transition with a reason")
        if supersedes:
            old = self._entries.get(supersedes)
            if old is None:
                raise KnowledgeError(f"supersedes unknown {supersedes!r}")
            if old.status != "rejected":
                raise KnowledgeError("only a rejected entry is "
                                     "superseded; demote/transition "
                                     "live entries instead")
        e = Entry(entry_id, statement, status, list(evidence or []),
                  list(applicability_limits or []), invalidation,
                  falsification_test, supersedes,
                  history=[{"from": None, "to": status,
                            "reason": "created"}])
        problems = _evidence_problems(e, status)
        if problems:
            raise KnowledgeError("; ".join(problems))
        self._entries[entry_id] = e
        return e

    def transition(self, entry_id, target, reason, evidence=None):
        e = self._entries.get(entry_id)
        if e is None:
            raise KnowledgeError(f"unknown entry {entry_id!r}")
        if target not in TRANSITIONS[e.status]:
            allowed = sorted(TRANSITIONS[e.status]) or \
                "none; supersede with a new entry"
            raise KnowledgeError(
                f"{e.status} -> {target} is not an allowed transition "
                f"(allowed: {allowed})")
        if not reason:
            raise KnowledgeError("transition needs a reason")
        if evidence:
            e.evidence.extend(evidence)
        problems = _evidence_problems(e, target)
        if problems:
            raise KnowledgeError("; ".join(problems))
        e.history.append({"from": e.status, "to": target,
                          "reason": reason})
        e.status = target
        return e

    def get(self, entry_id):
        return self._entries.get(entry_id)

    def cite(self, entry_id):
        """Citation check: rejected/hypothesis entries cannot support a
        claim; provisional support must be labelled provisional."""
        e = self._entries.get(entry_id)
        if e is None:
            return {"entry_id": entry_id, "usable": False,
                    "detail": "unknown entry"}
        if e.status == "rejected":
            return {"entry_id": entry_id, "usable": False,
                    "detail": "rejected entry cited as support: defect"}
        if e.status == "hypothesis":
            return {"entry_id": entry_id, "usable": False,
                    "detail": "hypothesis is not evidence"}
        return {"entry_id": entry_id, "usable": True,
                "detail": e.status,
                "must_label_provisional": e.status == "provisional"}

    def by_status(self):
        out = {s: 0 for s in STATUSES}
        for e in self._entries.values():
            out[e.status] += 1
        return out

    def audit(self):
        """Re-derive every entry's status legitimacy; catches entries
        smuggled in by direct mutation."""
        defects = []
        for e in self._entries.values():
            if e.status != "rejected":
                problems = _evidence_problems(e, e.status)
                defects += [f"{e.entry_id}: {p}" for p in problems]
            for h in e.history[1:]:
                if h["to"] not in TRANSITIONS.get(h["from"], set()):
                    defects.append(f"{e.entry_id}: illegal recorded "
                                   f"transition {h['from']}->{h['to']}")
        return defects
