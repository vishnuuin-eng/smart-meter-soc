#!/usr/bin/env python3
"""Mission020 child A: reusable offline run lifecycle (fixed).

ZERO simulations.  The only launcher is a counting fake supplied by the
caller (CountingFakeLauncher below, or any callable with the same
receipt contract).  Production HOLD, owner gates preserved.  This
module reimplements the Mission019 controller+adapter concepts in one
durable state file instead of importing the frozen 019 modules: the
019 defects were precisely that controller checkpoint, adapter state
and runner entry mode could disagree (stop lost without the resume
flag, missing-resume silently fresh, launch_id not carried into the
controller ledger or checked on return, nested permission unchecked,
rc=False == 0, rerun/cut-recovery double spend, completed reopen not
revalidated -- see probe020.py / evidence_failing_first.log).

Design: one storage directory per run, one checksummed JSON state
file, one exclusive flock held across each whole entry transaction
(reserve -> launch -> record -> commit), atomic persist
(tmp + fsync + os.replace + dir fsync) at every transition.

Entry contract -- run_lifecycle(storage_dir, run_id=..., resume=...,
permission=..., request=..., launcher=..., gate_checker=...):

  * run_id is explicit and stable.  A new job requires an explicit
    new run_id AND unused storage (no state file).  An existing run
    is never silently replaced: entry without resume on an existing
    run either returns the persisted stop / reconciles a recorded
    attempt / idempotently returns a completed duplicate attempt, or
    refuses REJECTED_EXISTING_RUN.  It never spends again.
  * resume=True with no saved state refuses
    REFUSED_NO_SAVED_STATE, 0 calls, and creates nothing.
  * An owner stop (permission disposition pending/blocked, unresolved
    owner flags, or gate_checker not cleared) is persisted BEFORE
    any debit and remains the verdict on every later entry mode,
    even if the gate later clears or the flags are edited away.
    A different run_id on the same storage is refused, not a bypass.
  * run_id + attempt_id (+ deck_id) are carried through the request
    sent to the launcher, the adapter ledger, the controller ledger,
    the stored receipt and the decision.  A returned receipt whose
    IDs do not match is REJECTED_RECEIPT with the debit kept.
  * Strict permission schema at every boundary (entry, launcher
    request, receipt, stored state on reopen/reconcile): exact key
    sets, unknown fields refused, contradictory nested disposition /
    permission_status / flags refused, scope must match
    run/attempt/deck exactly, authority must be present, unresolved
    flags stop pre-spend.  Malformed permission (unknown field,
    nested contradiction, scope mismatch, missing authority) refuses
    pre-spend and creates no state, so a corrected entry can start;
    a well-formed but unresolved owner gate persists a stop.
  * rc must be int 0 exactly (type(rc) is int); bool is excluded
    even though False == 0.  Invalid receipt => rejected, debit kept,
    attempt terminal (a retry must be an explicit new attempt_id on
    resume within budget; the same attempt_id is idempotent).
  * Debit is reserved and persisted in BOTH ledgers before the
    launcher is called.  The receipt is then persisted as adapter
    RECORDED before the controller commit.  A cut in between
    (process exit, SimulatedCut) is reconciled exactly once from the
    durable receipt on the next entry in EITHER mode: 0 duplicate
    calls, no lost debit, reconcile_count stays 1.  A cut before a
    receipt is recorded leaves a RESERVED attempt that escalates
    ESCALATED_INTERRUPTED_UNKNOWN and never respawns (the launcher
    may or may not have run; debit kept).
  * Duplicate completed request (same run_id + attempt_id + request
    fingerprint) is idempotent in both modes: stored result is
    revalidated (decision recomputed from the stored receipt and
    compared), same decision returned, no launch.  Same attempt_id
    with a different request is REJECTED_ATTEMPT_CONFLICT.
  * Two writers cannot both spend the last reservation: the flock is
    non-blocking, a concurrent entry refuses REJECTED_LOCKED with
    0 calls, and the budget check + reservation happen under the
    lock.  A budget change on an existing run refuses
    REFUSED_BUDGET_MISMATCH (no silent budget increase on resume).
  * A pass is OFFLINE_FAKE_CONTROL_PASS, qualified=False,
    adopted=False, real_sims_spent=0.  It is a wiring control, never
    GF180 qualification.

Request schema (exact keys):
  {"attempt_id": str, "deck_id": str,
   "measurement": {"id": str, "unit": str},
   "metric_limit_uv": positive finite number}
Permission schema (exact keys):
  {"disposition": "cleared"|"pending"|"blocked",
   "authority": non-empty str,
   "scope": {"run_id":..., "attempt_id":..., "deck_id":...},
   "requires_owner_approval": bool,
   "pending_permissions": list, "reserved_gates": list,
   "owner_gates": list}
Receipt schema (exact keys, returned by the launcher):
  {"run_id":..., "attempt_id":..., "deck_id":..., "rc": int,
   "metric_value_uv": finite number,
   "measurement": {"id":..., "unit":...},
   "permission": <permission schema, identical to entry permission>,
   "evidence_complete": True}
"""
import copy
import fcntl
import hashlib
import json
import math
import os
import uuid
from contextlib import contextmanager
from pathlib import Path

STATE_NAME = "lifecycle_state.json"
LOCK_NAME = ".lifecycle.lock"
VERSION = 20

VERDICT_PASS = "OFFLINE_FAKE_CONTROL_PASS"
VERDICT_FAIL_METRIC = "FAIL_METRIC"
VERDICT_STOP = "ESCALATED_OWNER_GATE"

_REQUEST_KEYS = {"attempt_id", "deck_id", "measurement", "metric_limit_uv"}
_MEASUREMENT_KEYS = {"id", "unit"}
_PERMISSION_KEYS = {"disposition", "authority", "scope",
                    "requires_owner_approval", "pending_permissions",
                    "reserved_gates", "owner_gates"}
_SCOPE_KEYS = {"run_id", "attempt_id", "deck_id"}
_RECEIPT_KEYS = {"run_id", "attempt_id", "deck_id", "rc",
                 "metric_value_uv", "measurement", "permission",
                 "evidence_complete"}
_FLAG_LISTS = ("pending_permissions", "reserved_gates", "owner_gates")
# Keys that may only appear at their one schema position; anywhere
# else they are a contradictory nested permission statement.
_NESTED_FORBIDDEN = {"disposition", "permission_status",
                     "permissions_cleared", "requires_owner_approval",
                     "permission_disposition"}


class SimulatedCut(BaseException):
    """Raised by a cut_hook to simulate process death mid-entry.
    BaseException so ordinary error handling cannot swallow it; the
    durable state at the cut point is what the next entry sees."""


class CountingFakeLauncher:
    """Counting fake only.  outcomes: dicts merged over a well-formed
    receipt echoing the request identity, callables(request), or
    exception instances to raise.  Exhausted outcomes return the
    well-formed receipt with metric_value_uv."""
    def __init__(self, outcomes=(), metric_value_uv=100.0):
        self.outcomes = list(outcomes)
        self.metric_value_uv = metric_value_uv
        self.calls = 0
        self.requests = []

    def __call__(self, request):
        self.calls += 1
        self.requests.append(copy.deepcopy(request))
        receipt = {"run_id": request["run_id"],
                   "attempt_id": request["attempt_id"],
                   "deck_id": request["deck_id"],
                   "rc": 0,
                   "metric_value_uv": self.metric_value_uv,
                   "measurement": copy.deepcopy(request["measurement"]),
                   "permission": copy.deepcopy(request["permission"]),
                   "evidence_complete": True}
        if self.outcomes:
            out = self.outcomes.pop(0)
            if isinstance(out, BaseException):
                raise out
            if callable(out):
                return out(request)
            receipt.update(copy.deepcopy(out))
        return receipt


def make_request(attempt_id, deck_id, measurement_id="D_pair_mean",
                 unit="uV", metric_limit_uv=500.0):
    return {"attempt_id": attempt_id, "deck_id": deck_id,
            "measurement": {"id": measurement_id, "unit": unit},
            "metric_limit_uv": metric_limit_uv}


def make_permission(run_id, attempt_id, deck_id, disposition="cleared",
                    authority="offline-fake-control"):
    return {"disposition": disposition, "authority": authority,
            "scope": {"run_id": run_id, "attempt_id": attempt_id,
                      "deck_id": deck_id},
            "requires_owner_approval": False,
            "pending_permissions": [], "reserved_gates": [],
            "owner_gates": []}


# ------------------------------------------------------------ validation
def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


def _nonempty_str(x):
    return isinstance(x, str) and bool(x)


def validate_request(request):
    """Schema errors for a request dict (empty list == valid)."""
    if not isinstance(request, dict):
        return ["request: not a dict"]
    errs = []
    if set(request) != _REQUEST_KEYS:
        errs.append(f"request: keys {sorted(request)} != "
                    f"{sorted(_REQUEST_KEYS)} (unknown/missing field)")
    for k in ("attempt_id", "deck_id"):
        if k in request and not _nonempty_str(request[k]):
            errs.append(f"request.{k}: non-empty string required")
    meas = request.get("measurement")
    if not isinstance(meas, dict) or set(meas) != _MEASUREMENT_KEYS \
            or not _nonempty_str(meas.get("id")) \
            or not _nonempty_str(meas.get("unit")):
        errs.append("request.measurement: exact {id, unit} non-empty "
                    "strings required")
    if "metric_limit_uv" in request:
        lim = request["metric_limit_uv"]
        if not _is_number(lim) or lim <= 0:
            errs.append("request.metric_limit_uv: positive finite "
                        "number required (bool excluded)")
    return errs


def validate_permission(permission, run_id, attempt_id, deck_id):
    """Returns (schema_errors, unresolved_reasons).

    schema_errors: malformed permission -- unknown/missing fields,
    contradictory nested statements, scope mismatch, missing
    authority, unknown disposition.  Refuse pre-spend, no stop state.
    unresolved_reasons: well-formed but not cleared -- disposition
    pending/blocked, requires_owner_approval True, non-empty flag
    lists.  Persist an owner stop pre-spend.
    """
    if not isinstance(permission, dict):
        return ["permission: not a dict"], []
    errs, unresolved = [], []
    if set(permission) != _PERMISSION_KEYS:
        errs.append(f"permission: keys {sorted(permission)} != "
                    f"{sorted(_PERMISSION_KEYS)} (unknown/missing field)")
    # Contradictory nested statements anywhere below the top level.
    def scan(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                p = f"{path}.{k}"
                if k in _NESTED_FORBIDDEN and path != "permission":
                    errs.append(f"permission: contradictory nested "
                                f"{k}={v!r} at {p} refused")
                scan(v, p)
        elif isinstance(node, (list, tuple)):
            for i, v in enumerate(node):
                scan(v, f"{path}[{i}]")
    for k, v in permission.items():
        if k not in ("disposition", "requires_owner_approval"):
            scan(v, f"permission.{k}")
    disp = permission.get("disposition")
    if disp not in ("cleared", "pending", "blocked"):
        errs.append(f"permission.disposition: {disp!r} not in "
                    f"cleared/pending/blocked")
    elif disp != "cleared":
        unresolved.append(f"permission disposition {disp!r} is not "
                          f"cleared (owner gate unresolved)")
    if not _nonempty_str(permission.get("authority")):
        errs.append("permission.authority: missing (non-empty string "
                    "naming the clearing authority required)")
    scope = permission.get("scope")
    expected_scope = {"run_id": run_id, "attempt_id": attempt_id,
                      "deck_id": deck_id}
    if not isinstance(scope, dict) or set(scope) != _SCOPE_KEYS:
        errs.append("permission.scope: exact {run_id, attempt_id, "
                    "deck_id} required")
    elif scope != expected_scope:
        errs.append(f"permission.scope {scope!r} != expected "
                    f"{expected_scope!r} (scope mismatch refused)")
    roa = permission.get("requires_owner_approval")
    if not isinstance(roa, bool):
        errs.append("permission.requires_owner_approval: literal bool "
                    "required")
    elif roa is True:
        unresolved.append("requires_owner_approval is True "
                          "(owner gate unresolved)")
    for k in _FLAG_LISTS:
        v = permission.get(k)
        if not isinstance(v, list):
            errs.append(f"permission.{k}: list required")
        elif v:
            unresolved.append(f"permission.{k} not cleared: {v!r}")
    return errs, unresolved


def validate_receipt(receipt, run_id, request, permission):
    """Receipt boundary errors (empty == valid).  Any error rejects
    the attempt with the debit kept; it can never become a pass."""
    if not isinstance(receipt, dict):
        return [f"receipt: not a dict ({type(receipt).__name__})"]
    if "_invalid_receipt_repr" in receipt:
        return [f"receipt: launcher returned non-dict/unserializable "
                f"receipt {receipt['_invalid_receipt_repr']!r}"]
    errs = []
    if set(receipt) != _RECEIPT_KEYS:
        errs.append(f"receipt: keys {sorted(receipt)} != "
                    f"{sorted(_RECEIPT_KEYS)} (unknown/missing field)")
    for k, expected in (("run_id", run_id),
                        ("attempt_id", request["attempt_id"]),
                        ("deck_id", request["deck_id"])):
        if receipt.get(k) != expected:
            errs.append(f"receipt.{k} {receipt.get(k)!r} != expected "
                        f"{expected!r} (returned ID mismatch rejected, "
                        f"debit kept)")
    rc = receipt.get("rc")
    if type(rc) is not int:
        errs.append(f"receipt.rc {rc!r} is not int "
                    f"({type(rc).__name__}; bool excluded, rc must be "
                    f"int 0)")
    elif rc != 0:
        errs.append(f"receipt.rc {rc} != 0")
    if not _is_number(receipt.get("metric_value_uv")):
        errs.append("receipt.metric_value_uv: finite number required "
                    "(bool excluded)")
    if receipt.get("measurement") != request["measurement"]:
        errs.append(f"receipt.measurement "
                    f"{receipt.get('measurement')!r} != request "
                    f"{request['measurement']!r} (identity/unit "
                    f"mismatch)")
    if receipt.get("evidence_complete") is not True:
        errs.append("receipt.evidence_complete is not literal True")
    rperm = receipt.get("permission")
    perrs, unresolved = validate_permission(
        rperm, run_id, request["attempt_id"], request["deck_id"])
    errs += [f"receipt.{e}" for e in perrs]
    errs += [f"receipt permission unresolved: {u}" for u in unresolved]
    if not perrs and rperm != permission:
        errs.append("receipt.permission != entry permission "
                    "(permission changed across the launch boundary)")
    return errs


def _decision(run_id, request, receipt, permission):
    errs = validate_receipt(receipt, run_id, request, permission)
    metric = receipt.get("metric_value_uv") \
        if isinstance(receipt, dict) else None
    if errs:
        verdict = "REJECTED_RECEIPT"
    elif metric <= request["metric_limit_uv"]:
        verdict = VERDICT_PASS
    else:
        verdict = VERDICT_FAIL_METRIC
        errs = [f"metric {metric}uV exceeds limit "
                f"{request['metric_limit_uv']}uV (valid measured "
                f"failure, retained)"]
    return {"verdict": verdict, "run_id": run_id,
            "attempt_id": request["attempt_id"],
            "deck_id": request["deck_id"],
            "metric_value_uv": metric if _is_number(metric) else None,
            "metric_limit_uv": request["metric_limit_uv"],
            "errors": errs, "qualified": False, "adopted": False,
            "real_sims_spent": 0}


# ------------------------------------------------------------ durable state
def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _fingerprint(obj):
    return hashlib.sha256(_canonical(obj).encode()).hexdigest()


def _new_state(run_id, budget):
    return {"version": VERSION, "run_id": run_id, "status": "CREATED",
            "budget": budget, "spent": 0, "controller_spent": 0,
            "adapter_ledger": [], "controller_ledger": [],
            "attempts": {}, "stop": None, "last_decision": None,
            "generation": 0}


def _persist(storage, state):
    state["spent"] = len(state["adapter_ledger"])
    state["controller_spent"] = sum(
        e["charged_sims"] for e in state["controller_ledger"])
    state["generation"] += 1
    body = {k: v for k, v in state.items() if k != "checksum"}
    state["checksum"] = _fingerprint(body)
    tmp = storage / f".{STATE_NAME}.tmp.{os.getpid()}.{uuid.uuid4().hex}"
    with open(tmp, "w") as fh:
        fh.write(json.dumps(state, indent=1, sort_keys=True))
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, storage / STATE_NAME)
    dfd = os.open(storage, os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)


def _load(storage):
    """State dict, or None if no state file.  Raises ValueError on a
    corrupt/tampered state (checksum or structure); never repairs."""
    path = storage / STATE_NAME
    if not path.is_file():
        return None
    try:
        state = json.loads(path.read_text())
    except Exception as exc:
        raise ValueError(f"state file unparseable: {exc}")
    if not isinstance(state, dict) or "checksum" not in state:
        raise ValueError("state file missing checksum")
    body = {k: v for k, v in state.items() if k != "checksum"}
    if _fingerprint(body) != state["checksum"]:
        raise ValueError("state checksum mismatch (tampered/corrupt "
                         "state refused, not repaired)")
    for k in ("version", "run_id", "status", "budget", "spent",
              "controller_spent", "adapter_ledger",
              "controller_ledger", "attempts", "stop",
              "last_decision", "generation"):
        if k not in state:
            raise ValueError(f"state missing field {k}")
    if state["version"] != VERSION:
        raise ValueError(f"state version {state['version']} != {VERSION}")
    if state["spent"] != len(state["adapter_ledger"]) or \
            state["controller_spent"] != sum(
                e["charged_sims"] for e in state["controller_ledger"]):
        raise ValueError("state ledgers do not reconcile with spent")
    return state


@contextmanager
def _locked(storage):
    """Exclusive non-blocking flock.  Yields True if acquired.
    Released by the OS if the holder dies, so a cut never leaves a
    stale lock; a live concurrent writer is refused, not queued."""
    fd = os.open(storage / LOCK_NAME, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        yield True
    finally:
        os.close(fd)


def _report(verdict, storage, run_id, request=None, state=None,
            calls=0, errors=(), decision=None, reconciled=False,
            idempotent=False, revalidated=False):
    attempt_id = request.get("attempt_id") \
        if isinstance(request, dict) else None
    deck_id = request.get("deck_id") \
        if isinstance(request, dict) else None
    if decision:
        attempt_id = decision.get("attempt_id", attempt_id)
        deck_id = decision.get("deck_id", deck_id)
    return {"verdict": verdict, "run_id": run_id,
            "attempt_id": attempt_id, "deck_id": deck_id,
            "spent": state["spent"] if state else 0,
            "controller_spent": state["controller_spent"]
            if state else 0,
            "budget": state["budget"] if state else None,
            "calls_this_entry": calls,
            "qualified": False, "adopted": False,
            "real_sims_spent": 0,
            "errors": list(errors), "decision": decision,
            "reconciled": reconciled, "idempotent": idempotent,
            "revalidated": revalidated,
            "state_status": state["status"] if state else None,
            "storage_dir": str(storage)}


def _stop_report(storage, run_id, request, state):
    stop = state["stop"] or {}
    return _report(VERDICT_STOP, storage, run_id, request, state,
                   errors=[f"owner stop persisted before debit "
                           f"(spent_at_stop="
                           f"{stop.get('spent_at_stop')}): "
                           f"{stop.get('reason')}"])


def _persist_stop(storage, state, request, reason):
    state["status"] = "STOPPED_OWNER_GATE"
    state["stop"] = {"reason": reason, "run_id": state["run_id"],
                     "attempt_id": request.get("attempt_id"),
                     "deck_id": request.get("deck_id"),
                     "spent_at_stop": state["spent"]}
    _persist(storage, state)


def _commit_decision(storage, state, attempt, decision,
                     reconciled=False):
    """Controller commit: exactly-once transition of the controller
    ledger entry RESERVED -> COMMITTED plus the decision.  Calling
    this on an already-committed attempt is a programming error."""
    assert attempt["status"] in ("RECORDED", "RESERVED"), attempt
    attempt["status"] = "COMMITTED"
    attempt["decision"] = decision
    if reconciled:
        attempt["reconciled"] = True
        attempt["reconcile_count"] = attempt.get("reconcile_count", 0) + 1
    for entry in state["controller_ledger"]:
        if entry["attempt_id"] == attempt["attempt_id"]:
            assert entry["state"] == "RESERVED", entry
            entry["state"] = "COMMITTED"
            entry["reconciled_from_recorded"] = bool(reconciled)
    state["last_decision"] = decision
    state["status"] = "COMPLETED" if decision["verdict"] in (
        VERDICT_PASS, VERDICT_FAIL_METRIC) else "REJECTED"
    _persist(storage, state)


def _revalidate_completed(state, attempt):
    """Recompute the decision from durable evidence; compare with the
    stored decision.  Returns error list (empty == revalidated)."""
    errs = []
    perrs, unresolved = validate_permission(
        attempt["permission"], state["run_id"], attempt["attempt_id"],
        attempt["deck_id"])
    errs += perrs + unresolved
    stored = attempt["decision"]
    if attempt["receipt"] is None:
        # Launcher-error terminal decision: no receipt to recompute.
        if stored["verdict"] != "REJECTED_LAUNCHER_ERROR":
            errs.append("attempt has no receipt but decision is not "
                        "REJECTED_LAUNCHER_ERROR")
        return errs
    recomputed = _decision(state["run_id"], attempt["request"],
                           attempt["receipt"], attempt["permission"])
    for k in ("verdict", "metric_value_uv", "errors"):
        if recomputed[k] != stored[k]:
            errs.append(f"stored decision {k}={stored[k]!r} != "
                        f"recomputed {recomputed[k]!r} from stored "
                        f"receipt")
    return errs


# ------------------------------------------------------------ entry point
def run_lifecycle(storage_dir, *, run_id, resume, permission, request,
                  launcher, gate_checker=None, budget=None,
                  cut_hook=None):
    """One lifecycle entry.  Returns a report dict; refusals/stops are
    reported, not raised.  cut_hook(point) may raise SimulatedCut (or
    os._exit in a child) at "after_reserve" / "after_recorded" to
    simulate process death; durable state is already persisted."""
    storage = Path(storage_dir)
    if not _nonempty_str(run_id):
        return _report("REFUSED_RUN_ID", storage, run_id, request,
                       errors=["run_id: explicit non-empty string "
                               "required (new job needs a new run_id)"])
    if not isinstance(resume, bool):
        return _report("REFUSED_ENTRY_MODE", storage, run_id, request,
                       errors=["resume: literal bool required"])
    if launcher is not None and not callable(launcher):
        return _report("REFUSED_LAUNCHER", storage, run_id, request,
                       errors=["launcher: callable fake required"])
    if budget is not None and (type(budget) is not int or budget < 1):
        return _report("REFUSED_BUDGET", storage, run_id, request,
                       errors=["budget: int >= 1 required (bool "
                               "excluded)"])
    if storage.exists() and not storage.is_dir():
        return _report("REFUSED_STORAGE", storage, run_id, request,
                       errors=["storage_dir exists and is not a "
                               "directory"])
    if not storage.exists():
        if resume:
            return _report("REFUSED_NO_SAVED_STATE", storage, run_id,
                           request,
                           errors=["resume requested but no saved "
                                   "state exists; refusing instead "
                                   "of silently starting fresh, "
                                   "0 calls, nothing created"])
        storage.mkdir(parents=True)

    with _locked(storage) as acquired:
        if not acquired:
            state = None
            try:
                state = _load(storage)
            except ValueError:
                pass
            return _report("REJECTED_LOCKED", storage, run_id, request,
                           state,
                           errors=["another writer holds the run "
                                   "lock; refused with 0 calls "
                                   "(two writers cannot both spend)"])
        try:
            state = _load(storage)
        except ValueError as exc:
            return _report("REFUSED_STATE_CORRUPT", storage, run_id,
                           request, errors=[str(exc)])

        if state is not None:
            if state["run_id"] != run_id:
                return _report(
                    "REJECTED_EXISTING_RUN", storage, run_id, request,
                    state,
                    errors=[f"storage already holds run "
                            f"{state['run_id']!r}; a new job requires "
                            f"an explicit new run_id AND unused "
                            f"storage (existing run never replaced)"])
            if budget is not None and budget != state["budget"]:
                return _report(
                    "REFUSED_BUDGET_MISMATCH", storage, run_id, request,
                    state,
                    errors=[f"budget {budget} != stored budget "
                            f"{state['budget']} (no silent budget "
                            f"change on resume)"])
            # Owner stop wins over every entry mode and every later
            # permission/gate edit.
            if state["stop"] is not None:
                return _stop_report(storage, run_id, request, state)
            # Entry boundary is strict even when no launch will
            # happen: malformed request/permission refuses with the
            # durable evidence untouched (retry with corrected input
            # can still reconcile/reopen).  Unresolved-but-well-formed
            # permission is handled per path below.
            req_errs = validate_request(request)
            if req_errs:
                return _report("REFUSED_REQUEST", storage, run_id,
                               request, state, errors=req_errs)
            perrs, unresolved = validate_permission(
                permission, run_id, request["attempt_id"],
                request["deck_id"])
            if perrs:
                return _report("REFUSED_PERMISSION", storage, run_id,
                               request, state, errors=perrs)
            # Reconcile a recorded-but-uncommitted attempt exactly
            # once, in either entry mode, before anything else can
            # spend.  Durable receipt is the evidence; no launch.
            for attempt in state["attempts"].values():
                if attempt["status"] == "RECORDED":
                    if unresolved:
                        return _report(
                            "REFUSED_PERMISSION", storage, run_id,
                            request, state,
                            errors=["entry permission unresolved: "
                                    + "; ".join(unresolved)
                                    + " (recorded evidence preserved, "
                                      "not reconciled under an "
                                      "uncleared permission)"])
                    decision = _decision(
                        run_id, attempt["request"], attempt["receipt"],
                        attempt["permission"])
                    _commit_decision(storage, state, attempt, decision,
                                     reconciled=True)
                    return _report(decision["verdict"], storage, run_id,
                                   attempt["request"], state,
                                   decision=decision, reconciled=True,
                                   errors=decision["errors"])
            # Nonterminal reserved attempt: launcher may have run,
            # no receipt recorded.  Escalate, never respawn.
            for attempt in state["attempts"].values():
                if attempt["status"] in ("RESERVED",
                                         "INTERRUPTED_UNKNOWN"):
                    return _report(
                        "ESCALATED_INTERRUPTED_UNKNOWN", storage,
                        run_id, attempt["request"], state,
                        errors=[f"attempt {attempt['attempt_id']!r} "
                                f"was reserved/debited but no receipt "
                                f"was recorded; dispatch blocked, "
                                f"debit kept, scoped reconciliation "
                                f"required before any new spend"])
            # Duplicate completed attempt: idempotent + revalidated,
            # in either entry mode.
            attempt_id = request.get("attempt_id") \
                if isinstance(request, dict) else None
            attempt = state["attempts"].get(attempt_id) \
                if attempt_id else None
            if attempt is not None:
                if attempt["status"] != "COMMITTED":
                    return _report(
                        "ESCALATED_INTERRUPTED_UNKNOWN", storage,
                        run_id, request, state,
                        errors=[f"attempt {attempt_id!r} in state "
                                f"{attempt['status']!r}; dispatch "
                                f"blocked, debit kept"])
                if _fingerprint(request) != \
                        attempt["request_fingerprint"]:
                    return _report(
                        "REJECTED_ATTEMPT_CONFLICT", storage, run_id,
                        request, state,
                        errors=[f"attempt_id {attempt_id!r} already "
                                f"completed with a different request; "
                                f"refused, 0 calls"])
                if unresolved:
                    return _report(
                        "REFUSED_PERMISSION", storage, run_id, request,
                        state,
                        errors=["entry permission unresolved: "
                                + "; ".join(unresolved)
                                + " (completed evidence preserved, "
                                  "not reopened under an uncleared "
                                  "permission)"])
                errs = _revalidate_completed(state, attempt)
                if errs:
                    return _report("REFUSED_STATE_INCONSISTENT",
                                   storage, run_id, request, state,
                                   errors=errs)
                decision = attempt["decision"]
                return _report(decision["verdict"], storage, run_id,
                               request, state, decision=decision,
                               idempotent=True, revalidated=True,
                               errors=decision["errors"])
            # A genuinely new attempt on an existing run requires
            # resume mode; without it the existing run is refused,
            # never replaced or silently continued.
            if not resume:
                return _report(
                    "REJECTED_EXISTING_RUN", storage, run_id, request,
                    state,
                    errors=["existing run on this storage and resume "
                            "flag absent; refusing instead of "
                            "replacing/continuing it (new job needs "
                            "new run_id + unused storage; a new "
                            "attempt on this run needs resume=True)"])
        else:
            if resume:
                return _report(
                    "REFUSED_NO_SAVED_STATE", storage, run_id, request,
                    errors=["resume requested but no saved state "
                            "exists; refusing instead of silently "
                            "starting fresh, 0 calls"])

        # ---- pre-spend validation (fresh run, or resume new attempt)
        req_errs = validate_request(request)
        if req_errs:
            return _report("REFUSED_REQUEST", storage, run_id, request,
                           state, errors=req_errs)
        perrs, unresolved = validate_permission(
            permission, run_id, request["attempt_id"],
            request["deck_id"])
        if perrs:
            # Malformed permission: refuse pre-spend, create no state
            # (fresh) / change no state (existing), so a corrected
            # entry can proceed.  Not an owner stop.
            return _report("REFUSED_PERMISSION", storage, run_id,
                           request, state, errors=perrs)
        if unresolved:
            # Well-formed but uncleared owner gate: persist the stop
            # before any debit.
            if state is None:
                state = _new_state(run_id, budget if budget else 1)
            _persist_stop(storage, state, request,
                          "; ".join(unresolved))
            return _stop_report(storage, run_id, request, state)
        if gate_checker is None or not callable(gate_checker):
            return _report("REFUSED_PERMISSION", storage, run_id,
                           request, state,
                           errors=["gate_checker missing: no clearing "
                                   "authority supplied at the launch "
                                   "boundary (refusing unrestricted "
                                   "launch, 0 calls)"])
        try:
            gate_out = gate_checker()
        except Exception as exc:  # fail closed; interrupts propagate
            if state is None:
                state = _new_state(run_id, budget if budget else 1)
            _persist_stop(storage, state, request,
                          f"gate_checker raised "
                          f"{type(exc).__name__}: {exc}")
            return _stop_report(storage, run_id, request, state)
        if gate_out is not True and gate_out != "cleared":
            if state is None:
                state = _new_state(run_id, budget if budget else 1)
            _persist_stop(storage, state, request,
                          f"gate not cleared at launch boundary: "
                          f"{gate_out!r}")
            return _stop_report(storage, run_id, request, state)
        if launcher is None:
            return _report("REFUSED_LAUNCHER", storage, run_id, request,
                           state,
                           errors=["launcher fake required to launch"])
        if state is None:
            state = _new_state(run_id, budget if budget else 1)
            _persist(storage, state)
        if state["spent"] >= state["budget"]:
            return _report("REFUSED_BUDGET_EXHAUSTED", storage, run_id,
                           request, state,
                           errors=[f"budget exhausted: spent "
                                   f"{state['spent']}/"
                                   f"{state['budget']}; 0 calls"])
        # ---- reserve: debit persisted in BOTH ledgers before launch
        attempt = {"attempt_id": request["attempt_id"],
                   "deck_id": request["deck_id"],
                   "request": copy.deepcopy(request),
                   "permission": copy.deepcopy(permission),
                   "request_fingerprint": _fingerprint(request),
                   "status": "RESERVED", "receipt": None,
                   "decision": None, "reconciled": False,
                   "reconcile_count": 0}
        state["attempts"][attempt["attempt_id"]] = attempt
        state["adapter_ledger"].append(
            {"n": len(state["adapter_ledger"]) + 1, "run_id": run_id,
             "attempt_id": attempt["attempt_id"],
             "deck_id": attempt["deck_id"], "status": "LAUNCHED",
             "charged_sims": 1})
        state["controller_ledger"].append(
            {"seq": len(state["controller_ledger"]), "run_id": run_id,
             "attempt_id": attempt["attempt_id"],
             "deck_id": attempt["deck_id"], "state": "RESERVED",
             "charged_sims": 1, "reconciled_from_recorded": False})
        state["status"] = "RUNNING"
        _persist(storage, state)
        if cut_hook is not None:
            cut_hook("after_reserve")

        launch_request = {"run_id": run_id,
                          "attempt_id": request["attempt_id"],
                          "deck_id": request["deck_id"],
                          "measurement": copy.deepcopy(
                              request["measurement"]),
                          "metric_limit_uv": request["metric_limit_uv"],
                          "permission": copy.deepcopy(permission)}
        try:
            receipt = launcher(launch_request)
        except Exception as exc:
            # Launcher error after the boundary: debit kept, attempt
            # terminal, never a pass, duplicate is idempotent.
            state["adapter_ledger"][-1]["status"] = "FAILED"
            attempt["status"] = "RECORDED"
            decision = {"verdict": "REJECTED_LAUNCHER_ERROR",
                        "run_id": run_id,
                        "attempt_id": attempt["attempt_id"],
                        "deck_id": attempt["deck_id"],
                        "metric_value_uv": None,
                        "metric_limit_uv": request["metric_limit_uv"],
                        "errors": [f"launcher raised "
                                   f"{type(exc).__name__}: {exc} "
                                   f"(debit kept)"],
                        "qualified": False, "adopted": False,
                        "real_sims_spent": 0}
            _commit_decision(storage, state, attempt, decision)
            return _report(decision["verdict"], storage, run_id,
                           request, state, calls=1, decision=decision,
                           errors=decision["errors"])
        except BaseException:
            # Interrupted across the boundary: outcome unknown.
            state["adapter_ledger"][-1]["status"] = \
                "INTERRUPTED_UNKNOWN"
            attempt["status"] = "INTERRUPTED_UNKNOWN"
            _persist(storage, state)
            raise

        # ---- record receipt durably BEFORE controller commit
        if not isinstance(receipt, dict):
            receipt = {"_invalid_receipt_repr": repr(receipt)}
        else:
            try:
                _canonical(receipt)
            except (TypeError, ValueError):
                receipt = {"_invalid_receipt_repr": repr(receipt)}
        attempt["receipt"] = copy.deepcopy(receipt)
        attempt["status"] = "RECORDED"
        state["adapter_ledger"][-1]["status"] = "RECORDED"
        _persist(storage, state)
        if cut_hook is not None:
            cut_hook("after_recorded")

        # ---- controller commit / decision
        decision = _decision(run_id, request, receipt, permission)
        _commit_decision(storage, state, attempt, decision)
        return _report(decision["verdict"], storage, run_id, request,
                       state, calls=1, decision=decision,
                       errors=decision["errors"])
