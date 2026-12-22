"""Knowledge schema, failure DB and indexes (equation/LUT/topology/layout).

Every record: id, kind, title, body, source, evidence label, status
(active|superseded|retired|failed), tags, created_by agent. Superseded
records are marked, never deleted. Promotion of any candidate requires the
holdout regression in promotion.py to pass on records of status=active.
"""
from __future__ import annotations
import json
from pathlib import Path

KINDS = ("equation", "lut", "topology", "layout_pattern", "failure", "lesson", "requirement")
STATUSES = ("active", "superseded", "retired", "failed")
LABELS = ("[M]", "[E]", "[P]", "[U]")
SCHEMA = {
    "schema": "aeic-knowledge/v1",
    "required": ["id", "kind", "title", "body", "source", "evidence_label",
                 "status", "tags", "created_by"],
    "kinds": list(KINDS), "statuses": list(STATUSES), "evidence_labels": list(LABELS),
    "rules": ["superseded/retired records are retained and excluded from promotion evidence",
              "[U] records cannot support a PASS claim",
              "failure records are append-only; a fix adds a new record linking supersedes=<id>"],
}


def validate_record(r):
    errs = [f"missing {k}" for k in SCHEMA["required"] if k not in r]
    if errs:
        return errs
    if r["kind"] not in KINDS:
        errs.append(f"bad kind {r['kind']}")
    if r["status"] not in STATUSES:
        errs.append(f"bad status {r['status']}")
    if r["evidence_label"] not in LABELS:
        errs.append(f"bad evidence_label {r['evidence_label']}")
    if not isinstance(r["tags"], list) or not r["source"]:
        errs.append("tags must be list, source non-empty")
    return errs


class KnowledgeBase:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.records = []

    def add(self, record):
        errs = validate_record(record)
        if errs:
            raise ValueError(f"{record.get('id')}: {errs}")
        if any(r["id"] == record["id"] for r in self.records):
            raise ValueError(f"duplicate id {record['id']} (append-only; use new id + supersedes)")
        self.records.append(dict(record))
        return record["id"]

    def query(self, text="", kind=None, status="active", tag=None):
        q = text.lower()
        return [r for r in self.records
                if (status is None or r["status"] == status)
                and (kind is None or r["kind"] == kind)
                and (tag is None or tag in r["tags"])
                and (not q or q in (r["title"] + " " + json.dumps(r["body"])).lower())]

    def index(self, kind):
        return {r["id"]: {"title": r["title"], "status": r["status"],
                          "evidence_label": r["evidence_label"], "tags": r["tags"],
                          "source": r["source"]}
                for r in self.records if r["kind"] == kind}

    def write(self):
        (self.root / "schema.json").write_text(json.dumps(SCHEMA, indent=2) + "\n")
        with open(self.root / "failure_db.jsonl", "w") as f:
            for r in self.records:
                if r["kind"] == "failure":
                    f.write(json.dumps(r) + "\n")
        indexes = {k: self.index(k) for k in ("equation", "lut", "topology", "layout_pattern")}
        (self.root / "indexes.json").write_text(json.dumps(indexes, indent=2) + "\n")
        for name, kind in (("equation_index", "equation"), ("lut_index", "lut"),
                           ("topology_index", "topology"), ("layout_pattern_index", "layout_pattern")):
            (self.root / f"{name}.json").write_text(json.dumps(indexes[kind], indent=2) + "\n")
        (self.root / "records.json").write_text(json.dumps(self.records, indent=2) + "\n")
        return {"n_records": len(self.records),
                "n_failures": sum(r["kind"] == "failure" for r in self.records),
                "index_sizes": {k: len(v) for k, v in indexes.items()}}
