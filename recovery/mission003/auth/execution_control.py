"""MISSION003-A unified durable execution control (fixes D001-D003).

One sanctioned dispatch path. Fixes vs mission002 authorization.py:
 D001 typed decision is bound to a REGISTERED tool (tool_id + code
      fingerprint), bound arguments, and an artifact SHA-256 fingerprint.
      dispatch() accepts no callable and no free arguments, so tool/arg
      substitution is impossible by construction; a re-registered tool
      with different code, or a modified artifact file, denies.
 D002 replay + budget state is DURABLE (SQLite, WAL, BEGIN IMMEDIATE
      atomic reservation) with a hash-chained JSONL event mirror.
      Restart cannot replay; spent is computed from the store, never
      caller-asserted. Interrupted reservations hold their budget and
      can never re-execute (conservative; reconcile is owner action).
 D003 legacy keyword gate / chief scheduler are retired here: wrappers
      deny / proposal-only. Scheduler emits proposals, never readiness.

Deny-default throughout: unknown/invalid/expired/over-budget/duplicate/
tampered/substituted all DENY. Proposal != execution. Reserved actions
need a matching unexpired owner AuthorizationRecord (hash-chained;
trust boundary in TRUST_BOUNDARY.md). Stdlib only. No wall-clock trust:
callers inject tz-aware ``now``.
"""
from __future__ import annotations
import hashlib, inspect, json, os, re, sqlite3, threading
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

class ActionId(str, Enum):
    OFFLINE_ANALYSIS = "offline_analysis"
    OFFLINE_CODE_AND_TESTS = "offline_code_and_tests"
    LEDGER_KPI_RECOMPUTE = "ledger_kpi_recompute"
    PROPOSAL_DRAFT = "proposal_draft"
    ROUTINE_SIMULATION = "routine_simulation"
    ROUTINE_LAYOUT_EXPERIMENT = "routine_layout_experiment"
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

RESERVED = frozenset(a for a in ActionId if a.value not in {
    "offline_analysis", "offline_code_and_tests", "ledger_kpi_recompute",
    "proposal_draft", "routine_simulation", "routine_layout_experiment"})
ROUTINE = frozenset(a for a in ActionId if a not in RESERVED)

class Mode(str, Enum):
    PROPOSAL = "proposal"; EXECUTION = "execution"

_PATTERNS = [
    (ActionId.EXECUTE_POR42, r"\bpor\s*-?\s*42\b"),
    (ActionId.EXECUTE_PHASE_B147, r"\bphase\s*-?\s*b\s*-?\s*147\b"),
    (ActionId.RUN_SCREEN14, r"\bscreen\s*-?\s*14\b"),
    (ActionId.RUN_GF180_G0, r"\bg\s*-?\s*0\b"),
    (ActionId.START_RD012, r"\brd\s*-?\s*012\b"),
    (ActionId.SIGN_RTL_FREEZE, r"\b(sign|approve|freeze)\b.*\b(rtl|freeze)\b|\brtl\s+freeze\b"),
    (ActionId.LAUNCH_A0_ROUTING, r"\ba\s*-?\s*0\b"),
    (ActionId.CHANGE_ADC_AMPLITUDE_SPEC, r"\b(change|raise|lower|set|relax|amend)\b.*\bamplitude\b"),
    (ActionId.CHANGE_ARCHITECTURE, r"\b(change|switch|replace|adopt)\b.*\barchitecture\b"),
    (ActionId.ADOPT_PRODUCTION_CANDIDATE, r"\badopt\b.*\b(production|candidate|f5|candb)\b"),
    (ActionId.SEND_FOUNDRY_QUERY, r"\b(send|submit)\b.*\bfoundry\b"),
    (ActionId.CHANGE_MANDATORY_SPEC, r"\b(change|relax|lower|re-?spec|amend)\b.*\b(spec|sndr|acceptance)\b"),
    (ActionId.TAPEOUT_OR_FABRICATION, r"\btape\s*-?\s*out\b|\bfabricat\w*\b"),
    (ActionId.INSTALL_PRIVILEGED_TOOL, r"\binstall\b"),
    (ActionId.EXPENDITURE, r"\b(purchase|buy|pay|expenditure)\b"),
    (ActionId.PUSH_TO_REMOTE, r"\bgit\s+push\b|\bpush\b.*\b(github|remote|repo)\b"),
]

def classify_text(text):
    """Audit labelling only; never authorizes."""
    if not isinstance(text, str) or not text.strip(): return None
    t = re.sub(r"\s+", " ", text.strip().lower())
    for action, pat in _PATTERNS:
        if re.search(pat, t): return action
    return None

def audit_text(text):
    a = classify_text(text)
    if a is None:
        return {"verdict": "DENY", "reason": "unknown_action_text_deny_default",
                "action_id": None, "execution_ready": False}
    if a in RESERVED:
        return {"verdict": "OWNER_APPROVAL_REQUIRED",
                "reason": "reserved_action_requires_owner_authorization_record",
                "action_id": a.value, "execution_ready": False}
    return {"verdict": "DENY", "reason": "free_text_is_not_authorization",
            "action_id": a.value, "execution_ready": False}

# --- legacy retirement (D003): these names must never authorize/dispatch ---
def legacy_gated(action):  # old keyword gate: retired, deny-default
    return audit_text(action)
def legacy_audit_action(action):
    return audit_text(action)
def legacy_chief_next(tasks):  # old scheduler: proposal-only now
    return schedule_proposals(tasks)
def legacy_sim_budget(*a, **k):
    return {"verdict": "DENY", "reason": "legacy_caller_asserted_budget_retired_use_durable_store",
            "execution_ready": False}

def schedule_proposals(tasks):
    rank = {"active": 0, "ready": 1, "prep": 2, "queued": 3}
    props, excl = [], []
    for t in tasks:
        status = str(t.get("status", "")); prefix = status.split("_")[0]
        if prefix not in rank:
            excl.append({"id": t.get("id"), "status": status,
                         "reason": "blocked_hold_done_or_unknown"}); continue
        a = classify_text(f"{t.get('title','')} {status}")
        props.append({"id": t.get("id"), "title": t.get("title"), "status": status,
                      "mode": "proposal", "execution_ready": False,
                      "classified_action_id": a.value if a else None,
                      "requires_owner_authorization": bool(a in RESERVED) or
                          any(k in f"{t.get('title','')} {status}".lower()
                              for k in ("separate_approval", "owner", "por42"))})
    props.sort(key=lambda p: rank[p["status"].split("_")[0]])
    return {"verdict": "PROPOSAL_ONLY", "execution_ready": False,
            "next_proposal": props[0]["id"] if props else None,
            "proposals": props, "excluded": excl}

# --- helpers ---------------------------------------------------------------
def _canon(o): return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
def _sha(s): return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()
def _is_int(x): return isinstance(x, int) and not isinstance(x, bool)
def _aware(dt): return isinstance(dt, datetime) and dt.tzinfo is not None
_HEX64 = re.compile(r"^[0-9a-f]{64}$")

@dataclass(frozen=True)
class ActionRequest:
    action_id: object; mode: object; mission_id: str; scope: frozenset
    budget_cap: int; budget_requested: int; expires_at: datetime
    tool_id: str = ""; tool_fingerprint: str = ""; artifact_sha256: str = ""
    args: tuple = ()                      # tuple of (key, json-scalar) pairs, bound
    authorization_id: str | None = None
    claims_execution_ready: bool = False
    def args_dict(self): return dict(self.args)
    def digest(self):
        return _sha(_canon({
            "action_id": getattr(self.action_id, "value", str(self.action_id)),
            "mode": getattr(self.mode, "value", str(self.mode)),
            "mission_id": self.mission_id, "scope": sorted(self.scope or []),
            "budget_cap": self.budget_cap, "budget_requested": self.budget_requested,
            "expires_at": self.expires_at.isoformat() if _aware(self.expires_at) else str(self.expires_at),
            "tool_id": self.tool_id, "tool_fingerprint": self.tool_fingerprint,
            "artifact_sha256": self.artifact_sha256,
            "args": sorted([list(p) for p in self.args]),
            "authorization_id": self.authorization_id}))

@dataclass(frozen=True)
class AuthorizationRecord:
    auth_id: str; action_id: ActionId; mission_id: str; scope: frozenset
    budget_cap: int; issuer: str; issued_at: datetime; expires_at: datetime
    prev_hash: str = "GENESIS"; record_hash: str = ""
    def _payload(self):
        return {"auth_id": self.auth_id,
                "action_id": getattr(self.action_id, "value", str(self.action_id)),
                "mission_id": self.mission_id, "scope": sorted(self.scope or []),
                "budget_cap": self.budget_cap, "issuer": self.issuer,
                "issued_at": self.issued_at.isoformat() if _aware(self.issued_at) else str(self.issued_at),
                "expires_at": self.expires_at.isoformat() if _aware(self.expires_at) else str(self.expires_at),
                "prev_hash": self.prev_hash}
    def computed_hash(self): return _sha(_canon(self._payload()))
    def verify(self): return bool(self.record_hash) and self.record_hash == self.computed_hash()

def issue(auth_id, action_id, mission_id, scope, budget_cap, issued_at,
          expires_at, issuer="owner", prev_hash="GENESIS"):
    r = AuthorizationRecord(auth_id, action_id, mission_id, frozenset(scope),
                            budget_cap, issuer, issued_at, expires_at, prev_hash)
    return AuthorizationRecord(**{**r.__dict__, "record_hash": r.computed_hash()})

def verify_chain(records):
    seen, prev = {}, "GENESIS"
    for r in records:
        if r.auth_id in seen and seen[r.auth_id] != r.record_hash:
            return {"valid": False, "reason": f"contradictory_duplicate_auth_id:{r.auth_id}"}
        seen[r.auth_id] = r.record_hash
        if not r.verify(): return {"valid": False, "reason": f"tampered_record:{r.auth_id}"}
        if r.prev_hash != prev: return {"valid": False, "reason": f"broken_chain_link:{r.auth_id}"}
        prev = r.record_hash
    return {"valid": True, "reason": "chain_ok", "records": len(records), "head_hash": prev}

class ExecutionDenied(Exception):
    def __init__(self, reason): super().__init__(reason); self.reason = reason

def tool_fingerprint(fn):
    try: src = inspect.getsource(fn)
    except (OSError, TypeError): src = f"{fn.__module__}.{fn.__qualname__}"
    return _sha(src)

# --- durable store -----------------------------------------------------------
_SCHEMA = """
CREATE TABLE IF NOT EXISTS reservations(
  request_digest TEXT PRIMARY KEY, action_id TEXT, mission_id TEXT,
  budget_key TEXT, budget_requested INTEGER, state TEXT,
  created_at TEXT, updated_at TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS events(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, prev_hash TEXT, entry_hash TEXT, body TEXT);
"""

class ExecutionControl:
    """Single dispatch boundary. Tools registered once with artifact;
    dispatch(req, now, authorizations) is the ONLY way to run them."""
    def __init__(self, store_path, *, mission_id, mission_scope):
        self.mission_id, self.mission_scope = mission_id, frozenset(mission_scope)
        self.store_path = Path(store_path)
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.jsonl_path = self.store_path.with_suffix(".events.jsonl")
        self._lock = threading.Lock()
        self._tools = {}   # tool_id -> (fn, fingerprint, artifact_sha256, artifact_path)
        self._db = sqlite3.connect(str(self.store_path), timeout=30,
                                   isolation_level=None, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=FULL")
        self._db.executescript(_SCHEMA)
        self._recover_interrupted()

    def close(self):
        with self._lock: self._db.close()

    def _recover_interrupted(self):
        # A RESERVED row at open = crash/interruption mid-dispatch. It can
        # never execute or replay; its budget stays held (conservative).
        self._db.execute("BEGIN IMMEDIATE")
        try:
            self._db.execute("UPDATE reservations SET state='INTERRUPTED' WHERE state='RESERVED'")
            self._db.execute("COMMIT")
        except Exception:
            self._db.execute("ROLLBACK"); raise

    def register_tool(self, tool_id, fn, *, artifact_bytes=None, artifact_path=None):
        if not isinstance(tool_id, str) or not tool_id or not callable(fn):
            raise ExecutionDenied("invalid_tool_registration")
        if (artifact_bytes is None) == (artifact_path is None):
            raise ExecutionDenied("exactly_one_artifact_source_required")
        data = artifact_bytes if artifact_bytes is not None else Path(artifact_path).read_bytes()
        fp, ah = tool_fingerprint(fn), _sha(data)
        if tool_id in self._tools and self._tools[tool_id][1] != fp:
            raise ExecutionDenied("tool_reregistration_with_different_code_denied")
        self._tools[tool_id] = (fn, fp, ah, str(artifact_path) if artifact_path else None)
        return {"tool_id": tool_id, "tool_fingerprint": fp, "artifact_sha256": ah}

    # validation shared by propose/dispatch; returns reason or None
    def _validate(self, req, now, authorizations):
        if not isinstance(req, ActionRequest): return "invalid_request_type"
        if not isinstance(req.action_id, ActionId): return "unknown_action_id_deny_default"
        if not isinstance(req.mode, Mode): return "invalid_mode"
        if not _aware(now) or not _aware(req.expires_at): return "invalid_or_naive_timestamp"
        if req.mission_id != self.mission_id: return "mission_scope_mismatch"
        if not isinstance(req.scope, (frozenset, set)) or not req.scope or \
           not all(isinstance(s, str) and s for s in req.scope): return "invalid_or_empty_scope"
        if not set(req.scope) <= set(self.mission_scope): return "scope_outside_mission"
        if not (_is_int(req.budget_cap) and _is_int(req.budget_requested)): return "invalid_budget_type"
        if req.budget_cap < 0 or req.budget_requested < 0: return "negative_budget"
        if req.mode is Mode.PROPOSAL and req.claims_execution_ready:
            return "contradictory_proposal_claims_execution_ready"
        try: _canon(req.args_dict())
        except (TypeError, ValueError): return "args_not_json_canonicalizable"
        if req.mode is Mode.PROPOSAL: return None
        # execution-only
        if req.expires_at <= now: return "stale_request_expired"
        if req.budget_requested <= 0: return "execution_requires_positive_budget_request"
        if req.budget_requested > req.budget_cap: return "budget_exceeded"
        if req.tool_id not in self._tools: return "unknown_or_unregistered_tool"
        _, fp, ah, apath = self._tools[req.tool_id]
        if req.tool_fingerprint != fp: return "tool_fingerprint_mismatch_substitution_denied"
        if not _HEX64.match(req.artifact_sha256 or "") or req.artifact_sha256 != ah:
            return "artifact_fingerprint_mismatch"
        if apath is not None:  # re-hash live artifact: modified file denies
            try: live = _sha(Path(apath).read_bytes())
            except OSError: return "artifact_unreadable"
            if live != req.artifact_sha256: return "artifact_modified_since_registration"
        if req.action_id in RESERVED:
            chain = verify_chain(list(authorizations))
            if not chain["valid"]: return f"authorization_chain_invalid:{chain['reason']}"
            m = [r for r in authorizations if r.auth_id == req.authorization_id]
            if not req.authorization_id or len(m) != 1:
                return "reserved_action_without_matching_owner_authorization"
            r = m[0]
            if r.issuer != "owner": return "authorization_issuer_not_owner"
            if r.action_id is not req.action_id: return "authorization_action_mismatch"
            if r.mission_id != self.mission_id or not set(req.scope) <= set(r.scope):
                return "authorization_scope_mismatch"
            if not (_aware(r.issued_at) and _aware(r.expires_at)) or r.expires_at <= r.issued_at:
                return "contradictory_authorization_validity_window"
            if r.issued_at > now: return "authorization_not_yet_valid"
            if r.expires_at <= now or req.expires_at > r.expires_at:
                return "stale_authorization_expired"
            if req.budget_cap > r.budget_cap: return "budget_exceeds_authorized_cap"
        return None

    def propose(self, req, *, now):
        if isinstance(req, ActionRequest) and req.mode is not Mode.PROPOSAL:
            return {"verdict": "DENY", "reason": "propose_requires_proposal_mode",
                    "execution_ready": False}
        reason = self._validate(req, now, ())
        if reason: return {"verdict": "DENY", "reason": reason, "execution_ready": False}
        return {"verdict": "PROPOSAL_ONLY", "execution_ready": False,
                "action_id": req.action_id.value, "request_digest": req.digest(),
                "reason": "proposal_drafting_allowed_execution_not_authorized"}

    def _budget_key(self, req):
        return req.authorization_id if req.action_id in RESERVED else \
            f"{req.mission_id}:{req.action_id.value}:{','.join(sorted(req.scope))}"

    def _event(self, body):
        row = self._db.execute("SELECT entry_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        prev = row[0] if row else "GENESIS"
        entry = {**body, "prev_hash": prev}
        entry["entry_hash"] = _sha(_canon(entry))
        self._db.execute("INSERT INTO events(prev_hash,entry_hash,body) VALUES(?,?,?)",
                         (prev, entry["entry_hash"], _canon(entry)))
        with open(self.jsonl_path, "a") as f:   # durable mirror, fsync'd
            f.write(_canon(entry) + "\n"); f.flush(); os.fsync(f.fileno())
        return entry["entry_hash"]

    def verify_event_chain(self):
        prev = "GENESIS"
        for (body,) in self._db.execute("SELECT body FROM events ORDER BY seq"):
            e = json.loads(body)
            if e["prev_hash"] != prev: return {"valid": False, "reason": "broken_event_link"}
            h = e.pop("entry_hash")
            if _sha(_canon(e)) != h: return {"valid": False, "reason": "tampered_event"}
            prev = h
        return {"valid": True, "head_hash": prev}

    def spent(self, budget_key):
        row = self._db.execute(
            "SELECT COALESCE(SUM(budget_requested),0) FROM reservations "
            "WHERE budget_key=? AND state IN ('RESERVED','COMMITTED','INTERRUPTED')",
            (budget_key,)).fetchone()
        return row[0]

    def dispatch(self, req, *, now, authorizations=()):
        """Atomically reserve (replay+budget), run bound tool, commit.
        Raises ExecutionDenied on any deny. Tool exception -> INTERRUPTED,
        budget held, replay denied forever."""
        if isinstance(req, ActionRequest) and req.mode is Mode.PROPOSAL:
            raise ExecutionDenied("proposal_is_not_execution")
        reason = self._validate(req, now, authorizations)
        if reason: raise ExecutionDenied(reason)
        digest, key = req.digest(), self._budget_key(req)
        fn = self._tools[req.tool_id][0]
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                if self._db.execute("SELECT 1 FROM reservations WHERE request_digest=?",
                                    (digest,)).fetchone():
                    self._db.execute("ROLLBACK")
                    raise ExecutionDenied("duplicate_request_replay_denied_durable")
                if self.spent(key) + req.budget_requested > req.budget_cap:
                    self._db.execute("ROLLBACK")
                    raise ExecutionDenied("budget_exceeded_durable_spent")
                self._db.execute(
                    "INSERT INTO reservations VALUES(?,?,?,?,?,'RESERVED',?,?,?)",
                    (digest, req.action_id.value, req.mission_id, key,
                     req.budget_requested, now.isoformat(), now.isoformat(), ""))
                self._event({"event": "RESERVED", "request_digest": digest,
                             "action_id": req.action_id.value, "tool_id": req.tool_id,
                             "artifact_sha256": req.artifact_sha256, "at": now.isoformat()})
                self._db.execute("COMMIT")
            except ExecutionDenied: raise
            except Exception:
                self._db.execute("ROLLBACK"); raise
        try:
            result = fn(**req.args_dict())
        except Exception as exc:
            with self._lock:
                self._db.execute("BEGIN IMMEDIATE")
                self._db.execute("UPDATE reservations SET state='INTERRUPTED',detail=? "
                                 "WHERE request_digest=?", (repr(exc)[:200], digest))
                self._event({"event": "INTERRUPTED", "request_digest": digest,
                             "at": now.isoformat()})
                self._db.execute("COMMIT")
            raise ExecutionDenied(f"tool_interrupted_budget_held:{type(exc).__name__}") from exc
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("UPDATE reservations SET state='COMMITTED' WHERE request_digest=?",
                             (digest,))
            head = self._event({"event": "COMMITTED", "request_digest": digest,
                                "at": now.isoformat()})
            self._db.execute("COMMIT")
        return {"verdict": "EXECUTED", "action_id": req.action_id.value,
                "request_digest": digest, "event_head_hash": head, "result": result}
