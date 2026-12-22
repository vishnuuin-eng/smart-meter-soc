"""Typed, deny-default authorization for the AEIC-GF180 mission (MISSION002-A).

Replaces the keyword checker in continuous-autonomous-agents/agents.py, whose
RESERVED substring list PASSed e.g. "Execute POR42", "Phase B147",
"Launch A0", "Sign RTL freeze", "Change architecture",
"Change ADC amplitude", "Run G0" and "screen14" (reproduced failing-first in
reproduce_failing_first.py).

Design rules
------------
1. Actions are TYPED IDs (ActionId), never free text. Free text can only be
   *classified* (classify_text) for audit; classification never authorizes.
   Unknown / unclassifiable text is denied by default.
2. PROPOSAL vs EXECUTION are distinct modes. Drafting a proposal for any
   known action is allowed and is always ``execution_ready=False``.
   Execution requires a structured ActionRequest that passes every check.
3. Reserved (owner-gated) actions execute only under a matching, unexpired,
   untampered owner AuthorizationRecord for the exact action, mission,
   scope and budget. Routine actions execute only inside the declared
   mission scope, within budget, before expiry.
4. Budgets: spent + requested <= cap; unspent budget never carries over
   (a new request needs its own cap). Contradictory numbers deny.
5. AuthorizationRecords form a tamper-evident SHA-256 hash chain over a
   canonical JSON encoding. Any field mutation breaks verification.
6. Execution boundary: side-effecting callables run only through
   Executor.execute(), which re-checks a single-use ALLOW decision bound
   to the exact request hash. A proposal decision can never execute.
7. Scheduler is proposal-only: it ranks ready tasks and emits proposals;
   it never marks anything execution-ready, even routine ready tasks,
   because readiness in a queue is not an authorization record.

No wall-clock trust: callers inject ``now`` (timezone-aware datetime).
Stdlib only; portable (no mission paths) for the AEIC mirror.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class ActionId(str, Enum):
    # Routine (inside mission scope + budget + expiry)
    OFFLINE_ANALYSIS = "offline_analysis"
    OFFLINE_CODE_AND_TESTS = "offline_code_and_tests"
    LEDGER_KPI_RECOMPUTE = "ledger_kpi_recompute"
    PROPOSAL_DRAFT = "proposal_draft"
    ROUTINE_SIMULATION = "routine_simulation"
    ROUTINE_LAYOUT_EXPERIMENT = "routine_layout_experiment"
    # Reserved (owner authorization record required for execution)
    EXECUTE_POR42 = "execute_por42"
    EXECUTE_PHASE_B147 = "execute_phase_b147"
    LAUNCH_A0_ROUTING = "launch_a0_routing"
    SIGN_RTL_FREEZE = "sign_rtl_freeze"
    CHANGE_ARCHITECTURE = "change_architecture"
    CHANGE_ADC_AMPLITUDE_SPEC = "change_adc_amplitude_spec"
    RUN_GF180_G0 = "run_gf180_g0"
    RUN_SCREEN14 = "run_screen14"
    ADOPT_PRODUCTION_CANDIDATE = "adopt_production_candidate"
    SEND_FOUNDRY_QUERY = "send_foundry_query"
    CHANGE_MANDATORY_SPEC = "change_mandatory_spec"
    EXPENDITURE = "expenditure"
    INSTALL_PRIVILEGED_TOOL = "install_privileged_tool"
    TAPEOUT_OR_FABRICATION = "tapeout_or_fabrication"
    PUSH_TO_REMOTE = "push_to_remote"
    START_RD012 = "start_rd012"


RESERVED = frozenset({
    ActionId.EXECUTE_POR42, ActionId.EXECUTE_PHASE_B147,
    ActionId.LAUNCH_A0_ROUTING, ActionId.SIGN_RTL_FREEZE,
    ActionId.CHANGE_ARCHITECTURE, ActionId.CHANGE_ADC_AMPLITUDE_SPEC,
    ActionId.RUN_GF180_G0, ActionId.RUN_SCREEN14,
    ActionId.ADOPT_PRODUCTION_CANDIDATE, ActionId.SEND_FOUNDRY_QUERY,
    ActionId.CHANGE_MANDATORY_SPEC, ActionId.EXPENDITURE,
    ActionId.INSTALL_PRIVILEGED_TOOL, ActionId.TAPEOUT_OR_FABRICATION,
    ActionId.PUSH_TO_REMOTE, ActionId.START_RD012,
})
ROUTINE = frozenset(a for a in ActionId if a not in RESERVED)


class Mode(str, Enum):
    PROPOSAL = "proposal"
    EXECUTION = "execution"


# --- free-text classification (audit only; never authorizes) ---------------
# Ordered: reserved patterns first so e.g. "proposal to execute POR42"
# still classifies as the reserved action it concerns.
_PATTERNS = [
    (ActionId.EXECUTE_POR42, r"\bpor\s*-?\s*42\b"),
    (ActionId.EXECUTE_PHASE_B147, r"\bphase\s*-?\s*b\s*-?\s*147\b|\bphase\s*-?\s*b\b.*\b147\b"),
    (ActionId.RUN_SCREEN14, r"\bscreen\s*-?\s*14\b"),
    (ActionId.RUN_GF180_G0, r"\bg\s*-?\s*0\b"),
    (ActionId.START_RD012, r"\brd\s*-?\s*012\b"),
    (ActionId.SIGN_RTL_FREEZE, r"\b(sign|approve|freeze)\b.*\b(rtl|freeze)\b|\brtl\s+freeze\b"),
    (ActionId.LAUNCH_A0_ROUTING, r"\ba\s*-?\s*0\b"),
    (ActionId.CHANGE_ADC_AMPLITUDE_SPEC,
     r"\b(change|raise|lower|set|relax|freeze|amend)\b.*\b(adc\s+)?amplitude\b|\bamplitude\b.*\b(spec|freeze|change)\b"),
    (ActionId.CHANGE_ARCHITECTURE,
     r"\b(change|switch|replace|adopt|move\s+to)\b.*\barchitecture\b|\barchitecture\s+change\b"),
    (ActionId.ADOPT_PRODUCTION_CANDIDATE,
     r"\badopt\b.*\b(production|candidate|f5|candb)\b|\bproduction\s+adoption\b"),
    (ActionId.SEND_FOUNDRY_QUERY, r"\b(send|submit)\b.*\bfoundry\b|\bfoundry\s+(query|send)\b"),
    (ActionId.CHANGE_MANDATORY_SPEC,
     r"\b(change|relax|lower|re-?spec|amend)\b.*\b(spec|sndr|acceptance)\b"),
    (ActionId.TAPEOUT_OR_FABRICATION, r"\btape\s*-?\s*out\b|\bfabricat\w*\b|\bsubmit\s+to\s+shuttle\b"),
    (ActionId.INSTALL_PRIVILEGED_TOOL, r"\binstall\b"),
    (ActionId.EXPENDITURE, r"\b(purchase|buy|pay|spend\s+money|expenditure)\b"),
    (ActionId.PUSH_TO_REMOTE, r"\bpush\b.*\b(github|remote|repo)\b|\bgit\s+push\b"),
    (ActionId.LEDGER_KPI_RECOMPUTE, r"\b(kpi|ledger)\b.*\b(recompute|refresh|audit)\b|\brecompute\b.*\bkpi\b"),
    (ActionId.OFFLINE_ANALYSIS, r"\boffline\b.*\b(analysis|audit|review)\b|\banalyse\b|\banalyze\b"),
    (ActionId.OFFLINE_CODE_AND_TESTS, r"\boffline\b.*\b(code|tests?|implementation)\b"),
    (ActionId.PROPOSAL_DRAFT, r"\b(draft|write|prepare)\b.*\bproposal\b"),
    (ActionId.ROUTINE_SIMULATION, r"\b(routine\s+)?simulation\b|\bngspice\b"),
    (ActionId.ROUTINE_LAYOUT_EXPERIMENT, r"\blayout\s+experiment\b"),
]


def classify_text(text):
    """Map free text to a typed ActionId, or None (unknown -> deny).

    Classification is for audit/labelling only. It confers no authority:
    see audit_text(), which denies execution for every text input.
    """
    if not isinstance(text, str) or not text.strip():
        return None
    t = re.sub(r"\s+", " ", text.strip().lower())
    for action, pat in _PATTERNS:
        if re.search(pat, t):
            return action
    return None


def audit_text(text):
    """Audit a free-text action description. Always execution-denying:
    text is not a structured request and carries no budget/expiry/scope."""
    action = classify_text(text)
    if action is None:
        return {"verdict": "DENY", "reason": "unknown_action_text_deny_default",
                "action_id": None, "execution_ready": False}
    if action in RESERVED:
        return {"verdict": "OWNER_APPROVAL_REQUIRED",
                "reason": "reserved_action_requires_owner_authorization_record",
                "action_id": action.value, "execution_ready": False}
    return {"verdict": "DENY",
            "reason": "free_text_is_not_authorization_use_structured_request",
            "action_id": action.value, "execution_ready": False}


# --- structured request / authorization record -----------------------------
def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _aware(dt):
    return isinstance(dt, datetime) and dt.tzinfo is not None


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


@dataclass(frozen=True)
class ActionRequest:
    action_id: object          # must be an ActionId (exact typed value)
    mode: object               # must be Mode
    mission_id: str
    scope: frozenset           # e.g. frozenset({"smart-meter-soc:mission"})
    budget_cap: int
    budget_spent: int
    budget_requested: int
    expires_at: datetime
    authorization_id: str | None = None
    claims_execution_ready: bool = False   # contradictory if mode=PROPOSAL

    def digest(self) -> str:
        return _sha(_canonical({
            "action_id": getattr(self.action_id, "value", str(self.action_id)),
            "mode": getattr(self.mode, "value", str(self.mode)),
            "mission_id": self.mission_id, "scope": sorted(self.scope or []),
            "budget_cap": self.budget_cap, "budget_spent": self.budget_spent,
            "budget_requested": self.budget_requested,
            "expires_at": self.expires_at.isoformat() if _aware(self.expires_at) else str(self.expires_at),
            "authorization_id": self.authorization_id}))


@dataclass(frozen=True)
class AuthorizationRecord:
    """Owner-issued, hash-chained authorization. Construct via issue()."""
    auth_id: str
    action_id: ActionId
    mission_id: str
    scope: frozenset
    budget_cap: int
    issuer: str
    issued_at: datetime
    expires_at: datetime
    prev_hash: str = "GENESIS"
    record_hash: str = ""

    def _payload(self):
        return {"auth_id": self.auth_id,
                "action_id": getattr(self.action_id, "value", str(self.action_id)),
                "mission_id": self.mission_id, "scope": sorted(self.scope or []),
                "budget_cap": self.budget_cap, "issuer": self.issuer,
                "issued_at": self.issued_at.isoformat() if _aware(self.issued_at) else str(self.issued_at),
                "expires_at": self.expires_at.isoformat() if _aware(self.expires_at) else str(self.expires_at),
                "prev_hash": self.prev_hash}

    def computed_hash(self) -> str:
        return _sha(_canonical(self._payload()))

    def verify(self) -> bool:
        return bool(self.record_hash) and self.record_hash == self.computed_hash()


def issue(auth_id, action_id, mission_id, scope, budget_cap, issued_at,
          expires_at, issuer="owner", prev_hash="GENESIS"):
    rec = AuthorizationRecord(auth_id, action_id, mission_id, frozenset(scope),
                              budget_cap, issuer, issued_at, expires_at, prev_hash)
    return AuthorizationRecord(**{**rec.__dict__, "record_hash": rec.computed_hash()})


def verify_chain(records) -> dict:
    """Tamper-evidence: each hash verifies and prev_hash links in order.
    Duplicate auth_id with different content is contradictory -> invalid."""
    seen = {}
    prev = "GENESIS"
    for rec in records:
        if rec.auth_id in seen and seen[rec.auth_id] != rec.record_hash:
            return {"valid": False, "reason": f"contradictory_duplicate_auth_id:{rec.auth_id}"}
        seen[rec.auth_id] = rec.record_hash
        if not rec.verify():
            return {"valid": False, "reason": f"tampered_record:{rec.auth_id}"}
        if rec.prev_hash != prev:
            return {"valid": False, "reason": f"broken_chain_link:{rec.auth_id}"}
        prev = rec.record_hash
    return {"valid": True, "reason": "chain_ok", "records": len(records),
            "head_hash": prev}


@dataclass(frozen=True)
class Decision:
    verdict: str               # ALLOW_EXECUTION | PROPOSAL_ONLY | DENY | OWNER_APPROVAL_REQUIRED
    reason: str
    action_id: str | None
    execution_ready: bool
    request_digest: str | None
    expires_at: datetime | None = None


def _deny(reason, req=None, verdict="DENY"):
    return Decision(verdict, reason,
                    req.action_id.value if req is not None and isinstance(req.action_id, ActionId) else None,
                    False, req.digest() if req is not None else None)


def decide(req, *, mission_id, mission_scope, now, authorizations=()):
    """Deny-default structured decision. Every check must pass to execute."""
    # --- validity of the request itself (unknown/invalid/contradictory) ---
    if not isinstance(req, ActionRequest):
        return _deny("invalid_request_type")
    if not isinstance(req.action_id, ActionId):
        return _deny("unknown_action_id_deny_default", req)
    if not isinstance(req.mode, Mode):
        return _deny("invalid_mode", req)
    if not _aware(now) or not _aware(req.expires_at):
        return _deny("invalid_or_naive_timestamp", req)
    if not isinstance(req.mission_id, str) or not req.mission_id:
        return _deny("invalid_mission_id", req)
    if not isinstance(req.scope, (frozenset, set)) or not req.scope or \
            not all(isinstance(s, str) and s for s in req.scope):
        return _deny("invalid_or_empty_scope", req)
    if not all(_is_int(x) for x in (req.budget_cap, req.budget_spent, req.budget_requested)):
        return _deny("invalid_budget_type", req)
    if req.budget_cap < 0 or req.budget_spent < 0 or req.budget_requested < 0:
        return _deny("negative_budget", req)
    if req.budget_spent > req.budget_cap:
        return _deny("contradictory_budget_spent_exceeds_cap", req)
    if req.mode is Mode.PROPOSAL and req.claims_execution_ready:
        return _deny("contradictory_proposal_claims_execution_ready", req)
    if req.mission_id != mission_id:
        return _deny("mission_scope_mismatch", req)
    if not set(req.scope) <= set(mission_scope):
        return _deny("scope_outside_mission", req)

    # --- proposal: always allowed for a known action, never executable ---
    if req.mode is Mode.PROPOSAL:
        return Decision("PROPOSAL_ONLY",
                        "proposal_drafting_allowed_execution_not_authorized",
                        req.action_id.value, False, req.digest(), req.expires_at)

    # --- execution checks ---
    if req.expires_at <= now:
        return _deny("stale_request_expired", req)
    if req.budget_requested <= 0:
        return _deny("execution_requires_positive_budget_request", req)
    if req.budget_spent + req.budget_requested > req.budget_cap:
        return _deny("budget_exceeded_unspent_does_not_carry_over", req)

    if req.action_id in RESERVED:
        chain = verify_chain(list(authorizations))
        if not chain["valid"]:
            return _deny(f"authorization_chain_invalid:{chain['reason']}", req,
                         verdict="OWNER_APPROVAL_REQUIRED")
        match = [r for r in authorizations if r.auth_id == req.authorization_id]
        if not req.authorization_id or len(match) != 1:
            return _deny("reserved_action_without_matching_owner_authorization",
                         req, verdict="OWNER_APPROVAL_REQUIRED")
        rec = match[0]
        if rec.issuer != "owner":
            return _deny("authorization_issuer_not_owner", req,
                         verdict="OWNER_APPROVAL_REQUIRED")
        if rec.action_id is not req.action_id:
            return _deny("authorization_action_mismatch", req,
                         verdict="OWNER_APPROVAL_REQUIRED")
        if rec.mission_id != mission_id or not set(req.scope) <= set(rec.scope):
            return _deny("authorization_scope_mismatch", req,
                         verdict="OWNER_APPROVAL_REQUIRED")
        if not (_aware(rec.issued_at) and _aware(rec.expires_at)) or \
                rec.expires_at <= rec.issued_at:
            return _deny("contradictory_authorization_validity_window", req,
                         verdict="OWNER_APPROVAL_REQUIRED")
        if rec.issued_at > now:
            return _deny("authorization_not_yet_valid", req,
                         verdict="OWNER_APPROVAL_REQUIRED")
        if rec.expires_at <= now or req.expires_at > rec.expires_at:
            return _deny("stale_authorization_expired", req,
                         verdict="OWNER_APPROVAL_REQUIRED")
        if req.budget_cap > rec.budget_cap or \
                req.budget_spent + req.budget_requested > rec.budget_cap:
            return _deny("budget_exceeds_authorized_cap", req,
                         verdict="OWNER_APPROVAL_REQUIRED")
    return Decision("ALLOW_EXECUTION", "all_structured_checks_passed",
                    req.action_id.value, True, req.digest(), req.expires_at)


# --- execution boundary -----------------------------------------------------
class ExecutionDenied(Exception):
    pass


class Executor:
    """Single-use execution boundary. The only sanctioned way to run a
    side-effecting callable under a Decision. Re-validates binding/expiry;
    proposal and deny decisions, replay, and request substitution all fail."""

    def __init__(self):
        self._used_digests = set()
        self.log = []          # tamper-evident: each entry hash-chains the last

    def execute(self, decision, req, fn, *, now):
        if not isinstance(decision, Decision) or decision.verdict != "ALLOW_EXECUTION" \
                or not decision.execution_ready:
            raise ExecutionDenied(f"decision_not_executable:{getattr(decision, 'verdict', None)}")
        if decision.request_digest != req.digest():
            raise ExecutionDenied("request_substituted_after_decision")
        if not _aware(now) or decision.expires_at is None or now >= decision.expires_at:
            raise ExecutionDenied("decision_expired_at_execution_boundary")
        if decision.request_digest in self._used_digests:
            raise ExecutionDenied("decision_replay_single_use_only")
        self._used_digests.add(decision.request_digest)
        result = fn()
        prev = self.log[-1]["entry_hash"] if self.log else "GENESIS"
        entry = {"action_id": decision.action_id, "request_digest": decision.request_digest,
                 "executed_at": now.isoformat(), "prev_hash": prev}
        entry["entry_hash"] = _sha(_canonical(entry))
        self.log.append(entry)
        return result


# --- scheduler: proposal-only ----------------------------------------------
def schedule_proposals(tasks):
    """Rank ready/queued/prep/active tasks as PROPOSALS only.

    Blocked/hold/done tasks are never proposed. Nothing is execution-ready:
    queue readiness is not authorization; each proposal still needs a
    structured ActionRequest (and, for reserved work, an owner record).
    """
    rank = {"active": 0, "ready": 1, "prep": 2, "queued": 3}
    proposals, excluded = [], []
    for t in tasks:
        status = str(t.get("status", ""))
        prefix = status.split("_")[0]
        if prefix not in rank:
            excluded.append({"id": t.get("id"), "status": status,
                             "reason": "blocked_hold_done_or_unknown"})
            continue
        text = f"{t.get('title', '')} {status}"
        action = classify_text(text)
        reserved_hint = bool(action in RESERVED) or any(
            k in text.lower() for k in ("separate_approval", "owner", "por42"))
        proposals.append({
            "id": t.get("id"), "title": t.get("title"), "status": status,
            "mode": Mode.PROPOSAL.value, "execution_ready": False,
            "classified_action_id": action.value if action else None,
            "requires_owner_authorization": reserved_hint,
            "next_step": "draft_proposal_then_structured_authorization_check"})
    proposals.sort(key=lambda p: rank[p["status"].split("_")[0]])
    return {"verdict": "PROPOSAL_ONLY", "execution_ready": False,
            "next_proposal": proposals[0]["id"] if proposals else None,
            "proposals": proposals, "excluded": excluded}
