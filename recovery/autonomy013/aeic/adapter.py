#!/usr/bin/env python3
"""AUTONOMY-013 dual-repo versioned adapter.

smart-meter-soc (chip outputs) <-> ai-analog-engineer-research (agent
code). A request carries a design question + constraints; the response
carries candidate / constraints / results / provenance / status /
defects / next. Feedback returning to either repo is sanitized:
whitelisted fields only, secrets/paths/emails stripped, NaN -> null
with the field named (JSON has no NaN; silently emitting it corrupts
the receiving repo's parser and hides an abstention).

Version mismatch -> ABSTAIN, never best-effort parse. Reserved gates
(production adoption, freeze, tapeout, foundry send, POR42, Phase B,
screen14) are named in every response as NOT_AUTHORIZED_BY_ADAPTER:
the adapter transports evidence, it grants no approval.
"""
import math
import re

try:
    from constraint_engine import Constraint, ConstraintSet, SCHEMA_VERSION
    from agents import (SpecFeasibilityAgent, ArchitectureRankingAgent,
                        PDKDeviceCharAgent, SizingAgent,
                        SystemIntegrationAgent, QualificationAgent)
except ImportError:
    from .constraint_engine import Constraint, ConstraintSet, SCHEMA_VERSION
    from .agents import (SpecFeasibilityAgent, ArchitectureRankingAgent,
                         PDKDeviceCharAgent, SizingAgent,
                         SystemIntegrationAgent, QualificationAgent)

ADAPTER_VERSION = "1.0"
DIRECTIONS = {"smart_meter_to_aeic", "aeic_to_smart_meter"}
RESERVED = ["production_adoption", "freeze_signing", "tapeout",
            "foundry_send", "por42_execution", "phase_b", "screen14"]
REQUEST_FIELDS = {"adapter_version", "direction", "request_id", "block",
                  "question", "spec", "constraints", "claims",
                  "provenance"}
_SECRET_KEY = re.compile(r"(token|password|secret|credential|api[_-]?key|"
                         r"private|auth)", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_ABS_PATH = re.compile(r"(/home/|/Users/|/root/|[A-Za-z]:\\)[^\s\"']*")
_LONG_HEX = re.compile(r"\b[0-9a-fA-F]{32,}\b")


def make_request(direction, request_id, block, question, spec=None,
                 constraints=None, claims=None, provenance=None):
    return {"adapter_version": ADAPTER_VERSION, "direction": direction,
            "request_id": request_id, "block": block,
            "question": question, "spec": spec or {},
            "constraints": [c.to_dict() if isinstance(c, Constraint) else c
                            for c in (constraints or [])],
            "claims": claims or [], "provenance": provenance or {}}


def validate_request(req):
    errs = []
    if not isinstance(req, dict):
        return ["request is not a dict"]
    if req.get("adapter_version") != ADAPTER_VERSION:
        errs.append(f"adapter_version {req.get('adapter_version')!r} != "
                    f"{ADAPTER_VERSION!r}: abstain, do not best-effort parse")
    if req.get("direction") not in DIRECTIONS:
        errs.append(f"bad direction {req.get('direction')!r}")
    for k in ("request_id", "block", "question"):
        if not req.get(k):
            errs.append(f"missing {k}")
    extra = set(req) - REQUEST_FIELDS
    if extra:
        errs.append(f"non-whitelisted request fields {sorted(extra)}")
    for c in req.get("constraints", []):
        try:
            errs += [f"constraint {c.get('id', '?')}: {e}"
                     for e in Constraint.from_dict(c).validate()]
        except Exception as exc:  # malformed constraint dict
            errs.append(f"constraint unparseable: {exc}")
    return errs


def sanitize(obj, _path=""):
    """Whitelist-free deep sanitize for feedback: drop secret-named keys,
    redact emails/abs paths/long hex, NaN/inf -> None (named in report).
    Returns (clean, redactions[list])."""
    redactions = []

    def walk(o, path):
        if isinstance(o, dict):
            out = {}
            for k, v in o.items():
                if _SECRET_KEY.search(str(k)):
                    redactions.append(f"{path}.{k}: secret-named key dropped")
                    continue
                out[k] = walk(v, f"{path}.{k}")
            return out
        if isinstance(o, (list, tuple)):
            return [walk(v, f"{path}[{i}]") for i, v in enumerate(o)]
        if isinstance(o, float) and not math.isfinite(o):
            redactions.append(f"{path}: non-finite -> null (abstention, "
                              "not a value)")
            return None
        if isinstance(o, str):
            s = _EMAIL.sub("<email-redacted>", o)
            s = _ABS_PATH.sub("<path-redacted>", s)
            s = _LONG_HEX.sub("<hex-redacted>", s)
            if s != o:
                redactions.append(f"{path}: string redacted")
            return s
        return o

    return walk(obj, _path or "$"), redactions


def run_request(req, lut_path=None):
    """Execute a smart-meter -> AEIC request through Agents 1/3/4/8/9
    as the spec provides inputs for. Response is sanitized before it
    crosses back. Status: OK | FAIL | DEFECT | ABSTAIN (worst of parts,
    DEFECT > FAIL > ABSTAIN > OK)."""
    errs = validate_request(req)
    base = {"adapter_version": ADAPTER_VERSION,
            "constraint_schema_version": SCHEMA_VERSION,
            "request_id": req.get("request_id") if isinstance(req, dict)
            else None,
            "reserved_gates": {g: "NOT_AUTHORIZED_BY_ADAPTER"
                               for g in RESERVED}}
    if errs:
        return {**base, "status": "ABSTAIN", "candidate": None,
                "constraints": [], "results": {}, "provenance": {},
                "defects": errs, "next": "fix request and resend; "
                "version/field mismatch is never parsed best-effort"}
    spec = req.get("spec", {})
    results, defects, statuses = {}, [], []

    def record(key, res):
        results[key] = res.to_dict()
        statuses.append(res.status)
        defects.extend(f"{res.agent}: {d}" for d in res.defects)

    if spec.get("sndr_db") is not None:
        record("spec_feasibility", SpecFeasibilityAgent().run(spec))
    if spec.get("device"):
        record("device_char",
               PDKDeviceCharAgent(lut_path).run(spec["device"]))
    if spec.get("sizing"):
        record("sizing", SizingAgent().run(spec["sizing"]))
    if spec.get("architecture"):
        record("architecture",
               ArchitectureRankingAgent().run(spec["architecture"]))
    if spec.get("system"):
        record("system", SystemIntegrationAgent().run(spec["system"]))
    if req.get("claims"):
        record("qualification",
               QualificationAgent().run({"claims": req["claims"]}))

    cs = ConstraintSet([Constraint.from_dict(c)
                        for c in req.get("constraints", [])])
    conflict_report = cs.conflicts()
    for c in conflict_report["conflicts"]:
        defects.append(f"constraint {c['status']}: {c['quantity']} "
                       f"{c['constraint_ids']} gap {c['gap_si']:.4g} SI")
        statuses.append("FAIL" if c["status"] == "INFEASIBLE" else "OK")

    candidate = None
    sizing = results.get("sizing", {}).get("outputs", {})
    if sizing.get("candidates_ranked_by_w"):
        candidate = {"screening_candidate":
                     sizing["candidates_ranked_by_w"][0],
                     "state": "SCREEN_ONLY_NOT_QUALIFIED"}
    order = {"DEFECT": 3, "FAIL": 2, "ABSTAIN": 1, "OK": 0}
    status = max(statuses, key=lambda s: order[s]) if statuses \
        else "ABSTAIN"
    if not results and not req.get("constraints"):
        defects.append("empty request: no spec section or constraints "
                       "to evaluate")
    resp = {**base, "status": status, "candidate": candidate,
            "constraints": [c.to_dict() for c in cs.by_id.values()],
            "constraint_conflicts": conflict_report,
            "results": results,
            "provenance": {"request_provenance": req.get("provenance", {}),
                           "agents_run": sorted(results),
                           "direction": req["direction"],
                           "block": req["block"]},
            "defects": defects,
            "next": "simulate screening candidate / supply missing "
                    "inputs; reserved gates unchanged"}
    clean, redactions = sanitize(resp)
    clean["sanitization_redactions"] = redactions
    return clean


def sanitized_feedback(response):
    """Feedback leg (AEIC -> smart-meter): only whitelisted summary
    fields cross back, sanitized. Full results stay in the AEIC repo
    under manifest; the chip repo gets status/defects/next/candidate."""
    keep = {k: response.get(k) for k in
            ("adapter_version", "request_id", "status", "candidate",
             "defects", "next", "reserved_gates")}
    clean, redactions = sanitize(keep)
    clean["sanitization_redactions"] = redactions
    return clean
