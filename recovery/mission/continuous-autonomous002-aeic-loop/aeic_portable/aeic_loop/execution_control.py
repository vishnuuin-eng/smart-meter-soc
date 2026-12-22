# MISSION005 PROMOTED copy of mission004/auth/execution_control.py
# (typed deny-default boundary). Keep all promoted copies identical;
# provenance + repo-sync debt: mission005/auth/PROVENANCE.md.
"""MISSION004 Phase A auth integrity: typed deny-default execution boundary.

Supersedes mission003/auth/execution_control.py in this slice. Residual
bypasses reproduced failing-first (reproduce_failing_first.py B5-B11) and
closed here:
 B5 routine budget cap was caller-asserted/escalatable -> constructor
    routine_budget_caps ceiling per ActionId; effective cap is the ceiling,
    never the caller's. No ceiling configured = routine execution denied.
 B6 scope change reset the routine budget key -> key is mission:action.
 B7 tool not bound to action/authorization -> register_tool requires
    allowed_actions; reserved AuthorizationRecord must bind tool_id +
    artifact SHA-256 (args digest binding supported and enforced if set).
 B8 closure/defaults substitution + silent artifact re-registration ->
    fingerprint covers source+consts+defaults+closure scalars, rechecked
    live at dispatch; any re-registration difference denies.
 B9 backdated caller `now` revived expired auth -> durable monotonic
    last-seen time in the store; dispatch before it denies.
 B10 reservation-row deletion replayed (events unchecked) -> DB event
    chain, JSONL mirror and reservations are cross-verified at open and
    before every dispatch; any divergence denies (fail closed).
 B11 duplicate arg keys collapsed -> strict args validation (unique
    identifier keys, JSON-canonical values only, finite floats).
Plus mission003 properties retained: no callable/free args at dispatch,
durable SQLite WAL/FULL + fsync'd hash-chained JSONL, atomic reservation,
restart replay deny, interrupted holds budget, proposal != execution,
free text audit-only, reserved = matching unexpired owner record.
Store is single-instance (flock): a second opener denies instead of
marking in-flight reservations INTERRUPTED. Store meta binds mission_id +
scope; reopening under a different mission/scope denies.
Trust boundary: TRUST_BOUNDARY.md (hash chain tamper-evident, not
authenticated; anchor head hash + owner records externally).
Stdlib only. Reserved gates preserved; no live reserved tool is registered
by this module.
"""
from __future__ import annotations
import fcntl, hashlib, inspect, json, math, os, re, sqlite3, threading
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

_ROUTINE_VALUES = {"offline_analysis", "offline_code_and_tests",
                   "ledger_kpi_recompute", "proposal_draft",
                   "routine_simulation", "routine_layout_experiment"}
RESERVED = frozenset(a for a in ActionId if a.value not in _ROUTINE_VALUES)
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
    (ActionId.ADOPT_PRODUCTION_CANDIDATE, r"\b(adopt|promote)\b.*\b(production|candidate|f5|candb)\b"),
    (ActionId.SEND_FOUNDRY_QUERY, r"\b(send|submit|email)\b.*\bfoundry\b"),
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

# --- legacy retirement: these names must never authorize/dispatch ----------
def legacy_gated(action): return audit_text(action)
def legacy_audit_action(action): return audit_text(action)
def legacy_chief_next(tasks): return schedule_proposals(tasks)
def legacy_sim_budget(*a, **k):
    return {"verdict": "DENY", "reason": "legacy_caller_asserted_budget_retired_use_durable_store",
            "execution_ready": False}
def legacy_dispatch(*a, **k):
    return {"verdict": "DENY", "reason": "legacy_dispatch_retired_use_execution_control",
            "execution_ready": False}
class LegacyExecutor:
    def execute(self, *a, **k):
        raise ExecutionDenied("legacy_executor_retired_use_execution_control")

def schedule_proposals(tasks):
    rank = {"active": 0, "ready": 1, "prep": 2, "queued": 3}
    props, excl = [], []
    for t in tasks:
        if not isinstance(t, dict):
            excl.append({"id": None, "status": None, "reason": "invalid_task"}); continue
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
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

def _json_value_ok(v, depth=0):
    if depth > 8: return False
    if v is None or isinstance(v, (bool, str)): return True
    if _is_int(v): return True
    if isinstance(v, float): return math.isfinite(v)
    if isinstance(v, list): return all(_json_value_ok(x, depth + 1) for x in v)
    if isinstance(v, dict):
        return all(isinstance(k, str) and _json_value_ok(x, depth + 1)
                   for k, x in v.items())
    return False

def args_error(args):
    """Strict bound-args validation; returns reason or None (B11)."""
    if not isinstance(args, tuple): return "args_must_be_tuple_of_pairs"
    seen = set()
    for p in args:
        if not (isinstance(p, tuple) and len(p) == 2): return "args_pair_malformed"
        k, v = p
        if not isinstance(k, str) or not _IDENT.match(k): return "args_key_not_identifier"
        if k in seen: return "args_duplicate_key_denied"
        seen.add(k)
        if not _json_value_ok(v): return "args_value_not_json_canonical"
    return None

def args_digest(args): return _sha(_canon(sorted([list(p) for p in args])))

@dataclass(frozen=True)
class ActionRequest:
    action_id: object; mode: object; mission_id: str; scope: frozenset
    budget_cap: int; budget_requested: int; expires_at: datetime
    tool_id: str = ""; tool_fingerprint: str = ""; artifact_sha256: str = ""
    args: tuple = ()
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
    bound_tool_id: str = ""; bound_artifact_sha256: str = ""
    bound_args_digest: str = ""
    def _payload(self):
        return {"auth_id": self.auth_id,
                "action_id": getattr(self.action_id, "value", str(self.action_id)),
                "mission_id": self.mission_id, "scope": sorted(self.scope or []),
                "budget_cap": self.budget_cap, "issuer": self.issuer,
                "issued_at": self.issued_at.isoformat() if _aware(self.issued_at) else str(self.issued_at),
                "expires_at": self.expires_at.isoformat() if _aware(self.expires_at) else str(self.expires_at),
                "prev_hash": self.prev_hash,
                "bound_tool_id": self.bound_tool_id,
                "bound_artifact_sha256": self.bound_artifact_sha256,
                "bound_args_digest": self.bound_args_digest}
    def computed_hash(self): return _sha(_canon(self._payload()))
    def verify(self): return bool(self.record_hash) and self.record_hash == self.computed_hash()

def issue(auth_id, action_id, mission_id, scope, budget_cap, issued_at,
          expires_at, issuer="owner", prev_hash="GENESIS",
          bound_tool_id="", bound_artifact_sha256="", bound_args_digest=""):
    r = AuthorizationRecord(auth_id, action_id, mission_id, frozenset(scope),
                            budget_cap, issuer, issued_at, expires_at, prev_hash,
                            "", bound_tool_id, bound_artifact_sha256, bound_args_digest)
    return AuthorizationRecord(**{**r.__dict__, "record_hash": r.computed_hash()})

def verify_chain(records):
    seen, prev = {}, "GENESIS"
    for r in records:
        if not isinstance(r, AuthorizationRecord):
            return {"valid": False, "reason": "invalid_authorization_record_type"}
        if r.auth_id in seen and seen[r.auth_id] != r.record_hash:
            return {"valid": False, "reason": f"contradictory_duplicate_auth_id:{r.auth_id}"}
        seen[r.auth_id] = r.record_hash
        if not r.verify(): return {"valid": False, "reason": f"tampered_record:{r.auth_id}"}
        if r.prev_hash != prev: return {"valid": False, "reason": f"broken_chain_link:{r.auth_id}"}
        prev = r.record_hash
    return {"valid": True, "reason": "chain_ok", "records": len(records), "head_hash": prev}

class ExecutionDenied(Exception):
    def __init__(self, reason): super().__init__(reason); self.reason = reason

def _scalar_repr(v):
    if v is None or isinstance(v, (bool, int, str)): return repr(v)
    if isinstance(v, float) and math.isfinite(v): return repr(v)
    if isinstance(v, tuple): return "(" + ",".join(_scalar_repr(x) for x in v) + ")"
    raise ExecutionDenied("tool_state_not_fingerprintable_scalar")

def tool_fingerprint(fn):
    """Source + code consts + defaults + closure scalars (B8). Mutating any
    of them changes the fingerprint; non-scalar closure state is denied."""
    try: src = inspect.getsource(fn)
    except (OSError, TypeError): src = f"{fn.__module__}.{fn.__qualname__}"
    parts = [src, getattr(fn, "__module__", ""), getattr(fn, "__qualname__", "")]
    code = getattr(fn, "__code__", None)
    if code is not None:
        parts.append(repr([c for c in code.co_consts
                           if c is None or isinstance(c, (bool, int, float, str))]))
    parts.append(_scalar_repr(tuple(getattr(fn, "__defaults__", None) or ())))
    kw = getattr(fn, "__kwdefaults__", None) or {}
    parts.append(_scalar_repr(tuple(sorted((k, v) for k, v in kw.items()))))
    cells = getattr(fn, "__closure__", None) or ()
    parts.append(_scalar_repr(tuple(c.cell_contents for c in cells)))
    return _sha("\x00".join(parts))

# --- durable store -----------------------------------------------------------
_SCHEMA = """
CREATE TABLE IF NOT EXISTS reservations(
  request_digest TEXT PRIMARY KEY, action_id TEXT, mission_id TEXT,
  budget_key TEXT, budget_requested INTEGER, state TEXT,
  created_at TEXT, updated_at TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS events(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, prev_hash TEXT, entry_hash TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
"""

class ExecutionControl:
    """Single dispatch boundary. dispatch(req, now, authorizations) is the
    ONLY way to run a registered tool; it takes no callable/free args."""
    def __init__(self, store_path, *, mission_id, mission_scope,
                 routine_budget_caps=None):
        if not isinstance(mission_id, str) or not mission_id:
            raise ExecutionDenied("invalid_mission_id")
        self.mission_id, self.mission_scope = mission_id, frozenset(mission_scope)
        if not self.mission_scope or not all(
                isinstance(s, str) and s for s in self.mission_scope):
            raise ExecutionDenied("invalid_or_empty_mission_scope")
        self.routine_budget_caps = {}
        for k, v in (routine_budget_caps or {}).items():
            if k not in ROUTINE or not _is_int(v) or v < 0:
                raise ExecutionDenied("invalid_routine_budget_ceiling")
            self.routine_budget_caps[k] = v
        self.store_path = Path(store_path)
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.jsonl_path = Path(str(self.store_path) + ".events.jsonl")
        self._lock = threading.Lock()
        self._tools = {}  # tool_id -> dict(fn, fingerprint, artifact, path, allowed)
        self._closed = False
        # single-instance flock: second opener denies (never marks another
        # instance's in-flight RESERVED rows INTERRUPTED)
        self._lock_fh = open(str(self.store_path) + ".lock", "a+")
        try:
            fcntl.flock(self._lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self._lock_fh.close()
            raise ExecutionDenied("store_locked_by_another_instance")
        try:
            self._db = sqlite3.connect(str(self.store_path), timeout=30,
                                       isolation_level=None, check_same_thread=False)
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA synchronous=FULL")
            self._db.executescript(_SCHEMA)
            self._bind_meta()
            self._verify_integrity()       # B10: fail closed on divergence
            self._recover_interrupted()
        except Exception:
            try: self._db.close()
            except Exception: pass
            fcntl.flock(self._lock_fh, fcntl.LOCK_UN); self._lock_fh.close()
            raise

    def close(self):
        with self._lock:
            if self._closed: return
            self._closed = True
            self._db.close()
            fcntl.flock(self._lock_fh, fcntl.LOCK_UN); self._lock_fh.close()

    def _bind_meta(self):
        want = {"mission_id": self.mission_id,
                "mission_scope": _canon(sorted(self.mission_scope))}
        rows = dict(self._db.execute("SELECT key,value FROM meta"))
        if not rows:
            # fresh meta but existing events/reservations = stripped store
            n = self._db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            m = self._db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0]
            if n or m: raise ExecutionDenied("store_meta_missing_with_history_tamper_denied")
            if self.jsonl_path.exists() and self.jsonl_path.stat().st_size:
                raise ExecutionDenied("store_reset_detected_jsonl_without_db_denied")
            self._db.execute("BEGIN IMMEDIATE")
            for k, v in want.items():
                self._db.execute("INSERT INTO meta VALUES(?,?)", (k, v))
            self._db.execute("COMMIT")
        elif rows.get("mission_id") != want["mission_id"] or \
                rows.get("mission_scope") != want["mission_scope"]:
            raise ExecutionDenied("store_bound_to_different_mission_or_scope")

    def _events(self):
        return [json.loads(b) for (b,) in
                self._db.execute("SELECT body FROM events ORDER BY seq")]

    def _verify_integrity(self):
        prev, bodies = "GENESIS", []
        for e in self._events():
            if e.get("prev_hash") != prev:
                raise ExecutionDenied("event_chain_broken_link_tamper_denied")
            h = e.get("entry_hash")
            body = {k: v for k, v in e.items() if k != "entry_hash"}
            if _sha(_canon(body)) != h:
                raise ExecutionDenied("event_tampered_denied")
            prev = h; bodies.append(_canon(e))
        mirror = []
        if self.jsonl_path.exists():
            mirror = [l for l in self.jsonl_path.read_text().splitlines() if l.strip()]
        if mirror != bodies:
            raise ExecutionDenied("event_mirror_divergence_tamper_denied")
        reserved_events = {e["request_digest"] for e in self._events()
                           if e.get("event") == "RESERVED"}
        rows = {r[0] for r in self._db.execute("SELECT request_digest FROM reservations")}
        if reserved_events != rows:
            raise ExecutionDenied("reservation_event_divergence_tamper_denied")
        return {"valid": True, "head_hash": prev, "events": len(bodies)}

    def verify_event_chain(self):
        with self._lock:
            try: return self._verify_integrity()
            except ExecutionDenied as e: return {"valid": False, "reason": e.reason}

    def _last_seen(self):
        row = self._db.execute("SELECT value FROM meta WHERE key='last_seen_at'").fetchone()
        return datetime.fromisoformat(row[0]) if row else None

    def _recover_interrupted(self):
        rows = [r[0] for r in self._db.execute(
            "SELECT request_digest FROM reservations WHERE state='RESERVED'")]
        if not rows: return
        at = self._last_seen()
        stamp = at.isoformat() if at else "1970-01-01T00:00:00+00:00"
        entries = []
        self._db.execute("BEGIN IMMEDIATE")
        try:
            for d in rows:
                self._db.execute("UPDATE reservations SET state='INTERRUPTED' "
                                 "WHERE request_digest=?", (d,))
                entries.append(self._event_locked(
                    {"event": "INTERRUPTED", "request_digest": d, "at": stamp,
                     "reason": "recovered_reserved_at_open"}))
            self._db.execute("COMMIT")
        except Exception:
            self._db.execute("ROLLBACK"); raise
        for e in entries: self._append_jsonl(e)

    def register_tool(self, tool_id, fn, *, allowed_actions,
                      artifact_bytes=None, artifact_path=None):
        if not isinstance(tool_id, str) or not tool_id or not callable(fn):
            raise ExecutionDenied("invalid_tool_registration")
        allowed = frozenset(allowed_actions or ())
        if not allowed or not all(isinstance(a, ActionId) for a in allowed):
            raise ExecutionDenied("tool_allowed_actions_required_typed")
        if (artifact_bytes is None) == (artifact_path is None):
            raise ExecutionDenied("exactly_one_artifact_source_required")
        data = artifact_bytes if artifact_bytes is not None else Path(artifact_path).read_bytes()
        fp, ah = tool_fingerprint(fn), _sha(data)
        if tool_id in self._tools:
            old = self._tools[tool_id]
            if (old["fingerprint"], old["artifact"], old["allowed"]) != (fp, ah, allowed):
                raise ExecutionDenied("tool_reregistration_with_different_binding_denied")
            return {"tool_id": tool_id, "tool_fingerprint": fp, "artifact_sha256": ah}
        self._tools[tool_id] = {"fn": fn, "fingerprint": fp, "artifact": ah,
                                "path": str(artifact_path) if artifact_path else None,
                                "allowed": allowed}
        return {"tool_id": tool_id, "tool_fingerprint": fp, "artifact_sha256": ah}

    def _validate(self, req, now, authorizations):
        if not isinstance(req, ActionRequest): return "invalid_request_type"
        if not isinstance(req.action_id, ActionId): return "unknown_action_id_deny_default"
        if not isinstance(req.mode, Mode): return "invalid_mode"
        if not _aware(now) or not _aware(req.expires_at): return "invalid_or_naive_timestamp"
        if req.mission_id != self.mission_id: return "mission_scope_mismatch"
        if not isinstance(req.scope, (frozenset, set)) or not req.scope or \
           not all(isinstance(s, str) and s for s in req.scope):
            return "invalid_or_empty_scope"
        if not set(req.scope) <= set(self.mission_scope): return "scope_outside_mission"
        if not (_is_int(req.budget_cap) and _is_int(req.budget_requested)):
            return "invalid_budget_type"
        if req.budget_cap < 0 or req.budget_requested < 0: return "negative_budget"
        if req.mode is Mode.PROPOSAL and req.claims_execution_ready:
            return "contradictory_proposal_claims_execution_ready"
        err = args_error(req.args)
        if err: return err
        if req.mode is Mode.PROPOSAL: return None
        # execution-only
        if req.expires_at <= now: return "stale_request_expired"
        last = self._last_seen()
        if last is not None and now < last: return "stale_backdated_time_denied"
        if req.budget_requested <= 0: return "execution_requires_positive_budget_request"
        if req.budget_requested > req.budget_cap: return "budget_exceeded"
        tool = self._tools.get(req.tool_id)
        if tool is None: return "unknown_or_unregistered_tool"
        if req.action_id not in tool["allowed"]:
            return "tool_not_authorized_for_action_id"
        if req.tool_fingerprint != tool["fingerprint"]:
            return "tool_fingerprint_mismatch_substitution_denied"
        try: live_fp = tool_fingerprint(tool["fn"])
        except ExecutionDenied as e: return e.reason
        if live_fp != tool["fingerprint"]:
            return "tool_state_mutated_since_registration_denied"
        if not _HEX64.match(req.artifact_sha256 or "") or \
                req.artifact_sha256 != tool["artifact"]:
            return "artifact_fingerprint_mismatch"
        if tool["path"] is not None:
            try: live = _sha(Path(tool["path"]).read_bytes())
            except OSError: return "artifact_unreadable"
            if live != req.artifact_sha256: return "artifact_modified_since_registration"
        if req.action_id in ROUTINE:
            ceiling = self.routine_budget_caps.get(req.action_id)
            if ceiling is None: return "routine_budget_ceiling_not_configured_denied"
            if req.budget_cap > ceiling: return "budget_cap_exceeds_routine_ceiling"
        else:
            auths = list(authorizations)
            chain = verify_chain(auths)
            if not chain["valid"]: return f"authorization_chain_invalid:{chain['reason']}"
            m = [r for r in auths if r.auth_id == req.authorization_id]
            if not req.authorization_id or len(m) != 1:
                return "reserved_action_without_matching_owner_authorization"
            r = m[0]
            if r.issuer != "owner": return "authorization_issuer_not_owner"
            if r.action_id is not req.action_id: return "authorization_action_mismatch"
            if r.mission_id != self.mission_id or not set(req.scope) <= set(r.scope):
                return "authorization_scope_mismatch"
            if r.bound_tool_id != req.tool_id or \
                    r.bound_artifact_sha256 != req.artifact_sha256:
                return "authorization_not_bound_to_tool_artifact"
            if r.bound_args_digest and r.bound_args_digest != args_digest(req.args):
                return "authorization_args_mismatch_altered_request"
            if not (_aware(r.issued_at) and _aware(r.expires_at)) or \
                    r.expires_at <= r.issued_at:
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
            f"{req.mission_id}:{req.action_id.value}"

    def _effective_cap(self, req, authorizations):
        if req.action_id in ROUTINE:
            return self.routine_budget_caps[req.action_id]
        return [r for r in authorizations
                if r.auth_id == req.authorization_id][0].budget_cap

    def _event_locked(self, body):
        row = self._db.execute(
            "SELECT entry_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        prev = row[0] if row else "GENESIS"
        entry = {**body, "prev_hash": prev}
        entry["entry_hash"] = _sha(_canon(entry))
        self._db.execute("INSERT INTO events(prev_hash,entry_hash,body) VALUES(?,?,?)",
                         (prev, entry["entry_hash"], _canon(entry)))
        return entry

    def _append_jsonl(self, entry):
        with open(self.jsonl_path, "a") as f:
            f.write(_canon(entry) + "\n"); f.flush(); os.fsync(f.fileno())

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
        if self._closed: raise ExecutionDenied("store_closed")
        if isinstance(req, ActionRequest) and req.mode is Mode.PROPOSAL:
            raise ExecutionDenied("proposal_is_not_execution")
        auths = list(authorizations) if authorizations is not None else []
        reason = self._validate(req, now, auths)
        if reason: raise ExecutionDenied(reason)
        digest, key = req.digest(), self._budget_key(req)
        cap = self._effective_cap(req, auths)
        fn = self._tools[req.tool_id]["fn"]
        with self._lock:
            self._verify_integrity()
            self._db.execute("BEGIN IMMEDIATE")
            try:
                if self._db.execute("SELECT 1 FROM reservations WHERE request_digest=?",
                                    (digest,)).fetchone():
                    self._db.execute("ROLLBACK")
                    raise ExecutionDenied("duplicate_request_replay_denied_durable")
                if self.spent(key) + req.budget_requested > cap:
                    self._db.execute("ROLLBACK")
                    raise ExecutionDenied("budget_exceeded_durable_spent")
                self._db.execute(
                    "INSERT INTO reservations VALUES(?,?,?,?,?,'RESERVED',?,?,?)",
                    (digest, req.action_id.value, req.mission_id, key,
                     req.budget_requested, now.isoformat(), now.isoformat(), ""))
                self._db.execute(
                    "INSERT INTO meta VALUES('last_seen_at',?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (now.isoformat(),))
                entry = self._event_locked(
                    {"event": "RESERVED", "request_digest": digest,
                     "action_id": req.action_id.value, "tool_id": req.tool_id,
                     "artifact_sha256": req.artifact_sha256, "at": now.isoformat()})
                self._db.execute("COMMIT")
            except ExecutionDenied: raise
            except Exception:
                self._db.execute("ROLLBACK"); raise
            try: self._append_jsonl(entry)
            except OSError as e:
                raise ExecutionDenied("event_mirror_write_failed_budget_held") from e
        try:
            result = fn(**req.args_dict())
        except Exception as exc:
            self._finish(digest, "INTERRUPTED", now, repr(exc)[:200])
            raise ExecutionDenied(
                f"tool_interrupted_budget_held:{type(exc).__name__}") from exc
        head = self._finish(digest, "COMMITTED", now, "")
        return {"verdict": "EXECUTED", "action_id": req.action_id.value,
                "request_digest": digest, "event_head_hash": head, "result": result}

    def _finish(self, digest, state, now, detail):
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("UPDATE reservations SET state=?,detail=?,updated_at=? "
                             "WHERE request_digest=? AND state='RESERVED'",
                             (state, detail, now.isoformat(), digest))
            entry = self._event_locked({"event": state, "request_digest": digest,
                                        "at": now.isoformat()})
            self._db.execute("COMMIT")
            self._append_jsonl(entry)
            return entry["entry_hash"]
