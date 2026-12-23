#!/usr/bin/env python3
"""Mission019 worker B: GF180 adapter boundary, decisive rejection.

Evolves the Mission018 adapter (same API: GF180Adapter,
CountingFakeLauncher, AdapterRefusal, validate_request, launch, qualify,
as_experiment_fn, acknowledge_interrupted, state_dict/from_state) and
fixes the probe019 defects: a NOT_QUALIFIED result produced an OK
observation with defects=[] that the controller VERIFIED_PASSed;
contradictory permission fields plus an unknown (None) gate launched;
an abrupt child exit left a LAUNCHED ledger entry that restart treated
as resolved and relaunched. No simulations in this file.

Constructor
-----------
    adapter = GF180Adapter(
        launcher,                  # callable(request) -> result dict
        max_launches=12,           # hard launch budget
        gate_checker=None,         # callable() -> True or "cleared" ONLY;
                                   # None/[]/unknown/malformed refuse.
                                   # No gate_checker refuses too, unless
        test_mode=False,           # explicit unrestricted-fake test mode
                                   # (documented opt-in; never default)
        independent_verifier=None, # callable(request, result) -> dict
                                   # {"passed": literal bool, "method": str}
                                   # independently selected by the caller,
                                   # run on the exact evidence and bound
                                   # by evidence_hash. Without it nothing
                                   # can QUALIFY (fixture scope only):
                                   # a producer module path/hash/Boolean
                                   # in the result is never sufficient.
        state_path=None)           # JSON state, atomically persisted
                                   # (tmp+fsync+rename) BEFORE each launch

Permission is unambiguous or it refuses (before spend/launch):
permission.disposition and permission_disposition must agree and be
"cleared"; any pending/reserved/owner flag anywhere in the request or
result (pending_permissions, reserved_gates, owner_gates,
requires_owner_approval=True, permissions_cleared not literal True,
permission_status not "CLEARED") refuses / disqualifies.

Decisive rejection: launch() observation status is FAIL with
defects = qualification reasons and cost_sims=1 whenever the result is
NOT_QUALIFIED for any reason (bad identity/unit, provenance,
incomplete evidence, missing/negative verifier, rc != 0).
measurement_valid is separate from qualified:
  * valid measured circuit failure -- integrity-complete evidence, an
    independent verifier decision, but |D| > gate and/or verifier
    passed=False: measurement_valid=True, status FAIL, defects name
    the gate exceedance / rejection; usable for diagnosis.
  * broken measurement -- any integrity failure: measurement_valid=
    False, defects = NOT_QUALIFIED reasons; never a pass, never
    diagnosis-grade.
D is signed: signed_metric_value preserves it, the gate is on |D|
(negative D < -500 fails), and the controller-facing metric_value is
|D| so a le-threshold controller cannot pass a large negative D.
evidence_complete/permissions_cleared reflect the result strictly
(literal True / unambiguous cleared only).

Restart recovery: pending is derived from every nonterminal ledger
entry (LAUNCHED / INTERRUPTED_UNKNOWN) on restore, regardless of the
stored pending_interrupted flag; the debit is preserved and dispatch
blocks until scoped reconciliation:
acknowledge_interrupted(actual_launches=1, launch_id=<id>) or
acknowledge_interrupted(record={"launch_id":..., "reconciled": True,
"actual_launches": 1}). Wrong/stale scope refuses and stays blocked.
Every launch carries a stable launch_id (request-supplied or uuid) in
ledger and observation; a duplicate launch_id refuses before spend.
A stale writer (state file changed/deleted by another instance since
load/last persist) refuses before spend/launch instead of overwriting.
Budget: refusals spend nothing and never call the launcher; once the
boundary is crossed the launch counts before the launcher runs --
success, rc failure, exception and interruption all count.
"""
import copy
import hashlib
import json
import math
import os
import re
import uuid
from pathlib import Path

_SHA = re.compile(r"^[0-9a-f]{64}$")
_NONTERMINAL = ("LAUNCHED", "INTERRUPTED_UNKNOWN")
_FLAG_LISTS = ("pending_permissions", "reserved_gates", "owner_gates",
               "pending_gates", "reserved_permissions")


class AdapterRefusal(Exception):
    """Launch refused before the boundary (launcher not called, no spend)."""
    def __init__(self, reasons):
        self.reasons = list(reasons)
        super().__init__("; ".join(self.reasons))


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      default=repr, allow_nan=True)


def _hash_obj(obj):
    return hashlib.sha256(_canonical(obj).encode()).hexdigest()


def _permission_errors(obj, label):
    """Unambiguous cleared permission, or the exact reasons it is not."""
    if not isinstance(obj, dict):
        return [f"{label}: permission disposition must be 'cleared'"]
    errs, dispositions = [], []
    perm = obj.get("permission")
    if isinstance(perm, dict) and "disposition" in perm:
        dispositions.append(perm["disposition"])
    elif isinstance(perm, str):
        dispositions.append(perm)
    elif perm is not None and not isinstance(perm, dict):
        errs.append(f"{label}: permission malformed: {perm!r}")
    if "permission_disposition" in obj:
        dispositions.append(obj["permission_disposition"])
    if not dispositions:
        errs.append(f"{label}: permission disposition missing "
                    f"(must be 'cleared')")
    elif len(set(map(repr, dispositions))) > 1:
        errs.append(f"{label}: contradictory permission dispositions "
                    f"{dispositions!r} (must agree on 'cleared')")
    elif dispositions[0] != "cleared":
        errs.append(f"{label}: permission disposition "
                    f"{dispositions[0]!r} != 'cleared'")

    def scan(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                p = f"{path}.{k}" if path else k
                if k == "requires_owner_approval":
                    if v is True:
                        errs.append(f"{label}: requires_owner_approval "
                                    f"is True at {p}")
                    elif v is not False:
                        errs.append(f"{label}: requires_owner_approval "
                                    f"must be literal False at {p} "
                                    f"(got {v!r})")
                elif k in _FLAG_LISTS:
                    if v not in ([], (), False, None):
                        errs.append(f"{label}: {k} not cleared at {p}: "
                                    f"{v!r}")
                elif k == "permissions_cleared" and v is not True:
                    errs.append(f"{label}: permissions_cleared must be "
                                f"literal True at {p} (got {v!r})")
                elif k == "permission_status" and v != "CLEARED":
                    errs.append(f"{label}: permission_status {v!r} != "
                                f"'CLEARED' at {p}")
                scan(v, p)
        elif isinstance(node, (list, tuple)):
            for i, v in enumerate(node):
                scan(v, f"{path}[{i}]")
    scan(obj, "")
    return errs


def _permission_cleared(obj):
    return not _permission_errors(obj, "permission")


def _provenance_errors(prov, label="provenance"):
    inputs = prov.get("inputs") if isinstance(prov, dict) else None
    if not isinstance(inputs, list) or not inputs:
        return [f"{label}: inputs must be a non-empty list"]
    errs = []
    for i, inp in enumerate(inputs):
        if not isinstance(inp, dict) or not inp.get("path") \
                or not _SHA.match(str(inp.get("sha256", ""))):
            errs.append(f"{label}.inputs[{i}]: needs path + sha256 (64 hex)")
            continue
        p = Path(inp["path"])
        if not p.is_file():
            errs.append(f"{label}.inputs[{i}]: path missing: {inp['path']}")
        elif _sha256(p) != inp["sha256"]:
            errs.append(f"{label}.inputs[{i}]: sha256 mismatch for "
                        f"{inp['path']} (unverified provenance)")
    return errs


def _measurement_errors(obj, label, expect=None):
    m = obj.get("measurement") if isinstance(obj, dict) else None
    if not isinstance(m, dict) or not isinstance(m.get("id"), str) \
            or not m["id"] or not isinstance(m.get("unit"), str) \
            or not m["unit"]:
        return [f"{label}: measurement identity+unit required "
                f"(measurement.id and measurement.unit)"]
    if expect and (m["id"] != expect.get("id")
                   or m["unit"] != expect.get("unit")):
        return [f"{label}: measurement {m!r} != expected {expect!r} "
                f"(identity/unit mismatch)"]
    return []


class CountingFakeLauncher:
    """Test/coordinator fake: counts every call incl. failed/interrupted.
    outcomes consumed in order: dict returned, BaseException raised,
    callable(request) called. Exhausted outcomes return a fixture-level
    rc=0 result echoing the request (no verifier: cannot qualify)."""
    def __init__(self, outcomes=()):
        self.outcomes = list(outcomes)
        self.calls = 0
        self.call_names = []

    def __call__(self, request):
        self.calls += 1
        self.call_names.append(request.get("name"))
        if self.outcomes:
            out = self.outcomes.pop(0)
            if isinstance(out, BaseException):
                raise out
            return out(request) if callable(out) else out
        return {"rc": 0, "metric_value": 0.0, "evidence_complete": True,
                "permission": {"disposition": "cleared"},
                "measurement": dict(request.get("measurement") or {}),
                "provenance": request.get("provenance")}


class GF180Adapter:
    def __init__(self, launcher, max_launches=12, gate_checker=None,
                 state_path=None, test_mode=False,
                 independent_verifier=None, _state=None):
        if not callable(launcher):
            raise ValueError("launcher must be callable")
        if not isinstance(max_launches, int) \
                or isinstance(max_launches, bool) or max_launches <= 0:
            raise ValueError("max_launches must be a positive int")
        if gate_checker is not None and not callable(gate_checker):
            raise ValueError("gate_checker must be callable or None")
        if independent_verifier is not None \
                and not callable(independent_verifier):
            raise ValueError("independent_verifier must be callable or None")
        self.launcher = launcher
        self.max_launches = max_launches
        self.gate_checker = gate_checker
        self.test_mode = test_mode is True
        self.independent_verifier = independent_verifier
        self.state_path = Path(state_path) if state_path else None
        self.spent = 0
        self.ledger = []
        self.pending_interrupted = False
        self._known_file_hash = None
        self._stale = False
        if self.state_path and self.state_path.is_file():
            self._known_file_hash = hashlib.sha256(
                self.state_path.read_bytes()).hexdigest()
        if _state is not None:
            self._restore(_state)
            if self.state_path and self.state_path.is_file():
                on_disk = json.loads(self.state_path.read_text())
                if on_disk.get("checksum") != _state.get("checksum"):
                    self._stale = True   # supplied state != file: refuse
        elif self.state_path and self.state_path.is_file():
            self._restore(json.loads(self.state_path.read_text()))

    # -- state (restart safety) -------------------------------------------
    def _sync_pending(self):
        self.pending_interrupted = any(
            e.get("status") in _NONTERMINAL for e in self.ledger)
        return self.pending_interrupted

    def state_dict(self):
        self._sync_pending()
        body = {"version": 19, "max_launches": self.max_launches,
                "spent": self.spent, "ledger": copy.deepcopy(self.ledger),
                "pending_interrupted": self.pending_interrupted}
        body["checksum"] = _hash_obj(body)
        return body

    def _restore(self, state):
        if not isinstance(state, dict):
            raise AdapterRefusal(["adapter state must be a dict"])
        body = {k: v for k, v in state.items() if k != "checksum"}
        if state.get("checksum") != _hash_obj(body):
            # Mission018 states checksummed only the four legacy keys.
            legacy = {k: state.get(k) for k in
                      ("max_launches", "spent", "ledger",
                       "pending_interrupted")}
            legacy_hash = hashlib.sha256(json.dumps(
                legacy, sort_keys=True).encode()).hexdigest()
            if state.get("checksum") != legacy_hash:
                raise AdapterRefusal(["adapter state checksum mismatch "
                                      "(tampered/reset state refused)"])
            body = legacy
        if body.get("max_launches") != self.max_launches:
            raise AdapterRefusal(["adapter state max_launches "
                                  f"{body.get('max_launches')} != "
                                  f"{self.max_launches}"])
        ledger = body.get("ledger")
        if not isinstance(ledger, list) or any(
                not isinstance(e, dict) for e in ledger) \
                or not isinstance(body.get("spent"), int) \
                or isinstance(body.get("spent"), bool) \
                or body["spent"] != len(ledger):
            raise AdapterRefusal(["adapter state spent != ledger length"])
        self.spent = body["spent"]
        self.ledger = copy.deepcopy(ledger)
        for e in self.ledger:      # legacy entries: stable scoped id
            e.setdefault("launch_id", f"legacy-{e.get('n')}")
        # Pending is DERIVED from nonterminal entries, whatever the
        # stored flag says: a crash after persist-before-launch leaves
        # LAUNCHED + pending_interrupted=False and must stay blocked.
        self._sync_pending()

    @classmethod
    def from_state(cls, launcher, state, gate_checker=None, state_path=None,
                   test_mode=False, independent_verifier=None):
        return cls(launcher, max_launches=state["max_launches"],
                   gate_checker=gate_checker, state_path=state_path,
                   test_mode=test_mode,
                   independent_verifier=independent_verifier, _state=state)

    def _stale_error(self):
        if not self.state_path:
            return None
        if self._stale:
            return ("adapter state stale: supplied state does not match "
                    "state file (refusing to overwrite)")
        exists = self.state_path.is_file()
        if self._known_file_hash is None and exists:
            return ("adapter state stale: state file created by another "
                    "instance since load (refusing to overwrite)")
        if self._known_file_hash is not None:
            if not exists:
                return ("adapter state stale: state file deleted since "
                        "load (refusing to reset budget)")
            now = hashlib.sha256(self.state_path.read_bytes()).hexdigest()
            if now != self._known_file_hash:
                return ("adapter state stale: state file changed by "
                        "another instance since load/last persist "
                        "(refusing to overwrite)")
        return None

    def _persist(self):
        if not self.state_path:
            return
        stale = self._stale_error()
        if stale:
            raise AdapterRefusal([stale])
        text = json.dumps(self.state_dict(), indent=1) + "\n"
        tmp = self.state_path.with_name(
            f".{self.state_path.name}.tmp.{os.getpid()}.{uuid.uuid4().hex}")
        try:
            with open(tmp, "w") as fh:
                fh.write(text)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, self.state_path)     # atomic rename
            dfd = os.open(self.state_path.parent, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        finally:
            if tmp.exists():
                tmp.unlink()
        self._known_file_hash = hashlib.sha256(text.encode()).hexdigest()

    @property
    def remaining(self):
        return self.max_launches - self.spent

    # -- validation ---------------------------------------------------------
    def validate_request(self, request):
        if not isinstance(request, dict):
            return ["request must be a dict"]
        errs = []
        if not isinstance(request.get("name"), str) or not request["name"]:
            errs.append("name: non-empty string required")
        if "launch_id" in request and (not isinstance(
                request["launch_id"], str) or not request["launch_id"]):
            errs.append("launch_id: non-empty string required if present")
        errs += _measurement_errors(request, "request")
        if request.get("evidence_complete") is not True:
            errs.append("evidence_complete must be literal True "
                        f"(got {request.get('evidence_complete')!r})")
        errs += _permission_errors(request, "request")
        errs += _provenance_errors(request.get("provenance"))
        gate = request.get("gate")
        if gate is not None:
            max_abs = gate.get("max_abs") if isinstance(gate, dict) else None
            if not isinstance(max_abs, (int, float)) \
                    or isinstance(max_abs, bool) \
                    or not math.isfinite(max_abs) or max_abs <= 0:
                errs.append(f"gate.max_abs must be a positive finite "
                            f"number (got {max_abs!r})")
        return errs

    def _gate_errors(self):
        if self.gate_checker is None:
            if self.test_mode:
                return []        # explicit unrestricted-fake test mode
            return ["gate_checker required: no gate checker supplied and "
                    "test_mode is not True (refusing unrestricted launch)"]
        try:
            out = self.gate_checker()
        except BaseException as exc:  # fail closed, incl. interruption
            return [f"gate_checker raised {type(exc).__name__}: {exc}"]
        if out is True or out == "cleared":   # explicit cleared ONLY
            return []
        return [f"gate not cleared at launch boundary: {out!r}"]

    # -- launch boundary ------------------------------------------------------
    def launch(self, request):
        """Boundary-checked launch -> controller-compatible observation.
        Raises AdapterRefusal before the boundary (no spend, launcher
        not called); re-raises BaseException interruptions after
        counting and persisting INTERRUPTED_UNKNOWN."""
        errs = self.validate_request(request)
        if isinstance(request, dict) and request.get("launch_id") \
                and any(e.get("launch_id") == request["launch_id"]
                        for e in self.ledger):
            errs.append(f"duplicate launch_id {request['launch_id']!r}: "
                        f"already recorded/pending (refused, no spend)")
        errs += self._gate_errors()      # re-checked every launch,
        self._sync_pending()             # incl. first after restart
        if self.pending_interrupted:
            pending = [e.get("launch_id") for e in self.ledger
                       if e.get("status") in _NONTERMINAL]
            errs.append(f"interrupted/unresolved launch pending scoped "
                        f"reconciliation {pending}; dispatch blocked")
        if self.spent + 1 > self.max_launches:
            errs.append(f"launch budget exhausted: spent {self.spent}/"
                        f"{self.max_launches}")
        stale = self._stale_error()
        if stale:
            errs.append(stale)
        if errs:
            raise AdapterRefusal(errs)
        # Cross the boundary: count + persist BEFORE calling launcher.
        launch_id = request.get("launch_id") or uuid.uuid4().hex
        fingerprint = _hash_obj({k: v for k, v in request.items()
                                 if k != "launch_id"})
        entry = {"n": self.spent + 1, "name": request["name"],
                 "status": "LAUNCHED", "launch_id": launch_id,
                 "request_fingerprint": fingerprint}
        self.spent += 1
        self.ledger.append(entry)
        try:
            self._persist()
        except BaseException:
            self.spent -= 1
            self.ledger.pop()
            self._sync_pending()
            raise
        try:
            result = self.launcher(request)
        except BaseException as exc:
            if isinstance(exc, Exception):
                entry["status"] = "FAILED"
                entry["error"] = f"{type(exc).__name__}: {exc}"
                self._persist()
                return self._observation(
                    request, None, entry,
                    extra=[f"launcher raised {entry['error']}"])
            entry["status"] = "INTERRUPTED_UNKNOWN"
            entry["error"] = type(exc).__name__
            self._sync_pending()
            self._persist()
            raise
        if not isinstance(result, dict):
            entry["status"] = "FAILED"
            entry["error"] = "launcher result not a dict"
            self._persist()
            return self._observation(request, None, entry,
                                     extra=[entry["error"]])
        verdict = self.qualify(request, result)
        entry["status"] = "RECORDED" if result.get("rc") == 0 else "FAILED"
        entry["rc"] = result.get("rc")
        entry["qualification"] = verdict["status"]
        entry["measurement_valid"] = verdict["measurement_valid"]
        self._persist()
        return self._observation(request, result, entry, verdict=verdict)

    def _observation(self, request, result, entry, verdict=None, extra=()):
        if verdict is None:
            verdict = self.qualify(request, result if result else {})
        defects = list(extra) + list(verdict["errors"])
        if verdict["qualified"] and not extra:
            defects = []
        result = result or {}
        cleared = _permission_cleared(result)
        return {
            "status": "OK" if verdict["qualified"] and not extra else "FAIL",
            # Controller-facing magnitude; signed D preserved alongside.
            "metric_value": verdict["abs_metric_value"],
            "signed_metric_value": verdict["signed_metric_value"],
            "cost_sims": 1,
            "launch_id": entry["launch_id"],
            "measurement_valid": verdict["measurement_valid"]
                                 and not extra,
            "evidence_complete": result.get("evidence_complete") is True,
            "permissions_cleared": cleared,
            "permission_status": "CLEARED" if cleared else "BLOCKED",
            "defects": defects, "missing": [],
            "adapter": {"launch_n": entry["n"],
                        "launch_id": entry["launch_id"],
                        "request_fingerprint":
                            entry.get("request_fingerprint"),
                        "spent": self.spent,
                        "max_launches": self.max_launches,
                        "remaining": self.remaining,
                        "ledger_status": entry["status"],
                        "measurement_valid": verdict["measurement_valid"]
                                             and not extra,
                        "qualification": verdict},
            "result": result,
        }

    def acknowledge_interrupted(self, actual_launches=1, launch_id=None,
                                record=None):
        """Scoped reconciliation of ONE pending launch (already counted
        once). Scope is mandatory: launch_id=... or record={launch_id,
        reconciled: True, actual_launches, ...}; wrong/stale scope
        refuses and dispatch stays blocked. Extra actual launches are
        charged now; never credited."""
        self._sync_pending()
        pending = [e for e in self.ledger
                   if e.get("status") in _NONTERMINAL]
        if not pending:
            raise AdapterRefusal(["no interrupted launch pending"])
        if record is not None:
            if not isinstance(record, dict):
                raise AdapterRefusal(["reconciliation record must be a dict"])
            if record.get("reconciled") is not True \
                    and record.get("authorized") is not True:
                raise AdapterRefusal(
                    ["reconciliation record needs reconciled/authorized "
                     "literal True"])
            if launch_id is not None \
                    and record.get("launch_id") != launch_id:
                raise AdapterRefusal(
                    ["reconciliation record launch_id != launch_id scope"])
            launch_id = record.get("launch_id")
            if "actual_launches" in record:
                if actual_launches != 1 \
                        and record["actual_launches"] != actual_launches:
                    raise AdapterRefusal(
                        ["reconciliation actual_launches mismatch"])
                actual_launches = record["actual_launches"]
        if not launch_id:
            raise AdapterRefusal(
                ["scoped reconciliation required: pass launch_id or a "
                 "record naming the pending launch_id "
                 f"{[e.get('launch_id') for e in pending]}"])
        entry = next((e for e in pending
                      if e.get("launch_id") == launch_id), None)
        if entry is None:
            raise AdapterRefusal(
                [f"reconciliation scope {launch_id!r} is not a pending "
                 f"launch {[e.get('launch_id') for e in pending]}"])
        if isinstance(record, dict):
            if "name" in record and record["name"] != entry.get("name"):
                raise AdapterRefusal(["reconciliation record name "
                                      "mismatch for scoped launch"])
            if "request_fingerprint" in record and \
                    record["request_fingerprint"] != \
                    entry.get("request_fingerprint"):
                raise AdapterRefusal(["reconciliation record "
                                      "request_fingerprint mismatch"])
        if not isinstance(actual_launches, int) \
                or isinstance(actual_launches, bool) or actual_launches < 1:
            raise AdapterRefusal(["actual_launches must be int >= 1"])
        stale = self._stale_error()
        if stale:
            raise AdapterRefusal([stale])
        entry["status"] = "INTERRUPTED_RECONCILED"
        entry["actual_launches"] = actual_launches
        for i in range(actual_launches - 1):
            self.spent += 1
            self.ledger.append(
                {"n": self.spent, "name": "interrupted-extra",
                 "status": "INTERRUPTED_RECONCILED",
                 "launch_id": f"{launch_id}:extra{i + 1}"})
        self._sync_pending()
        self._persist()

    def as_experiment_fn(self, request):
        """Controller experiment_fn: strategy name (if any) is recorded,
        the pre-registered request is launched unchanged through the
        boundary (gate/budget/permission re-checked on every call)."""
        def experiment_fn(strategy=None):
            req = dict(request)
            if isinstance(strategy, dict) and strategy.get("name"):
                req = {**req, "strategy_name": strategy["name"]}
            return self.launch(req)
        return experiment_fn

    # -- qualification --------------------------------------------------------
    def qualify(self, request, result):
        """Pure (apart from the independent verifier call). Integrity
        failures => measurement_valid False; gate exceedance / verifier
        rejection on integrity-complete evidence => measurement_valid
        True, still NOT_QUALIFIED. Only integrity-complete + |D| within
        gate + independent verifier passed=True => QUALIFIED_SCREEN."""
        integrity = self.validate_request(request)
        if not isinstance(result, dict):
            integrity.append("result must be a dict")
            result = {}
        if result.get("rc") != 0:
            integrity.append(f"result rc={result.get('rc')!r} != 0")
        if result.get("evidence_complete") is not True:
            integrity.append("result evidence_complete must be literal True")
        integrity += _permission_errors(result, "result")
        integrity += _measurement_errors(
            result, "result",
            expect=(request.get("measurement")
                    if isinstance(request, dict) else None))
        integrity += _provenance_errors(result.get("provenance"),
                                        label="result provenance")

        def hashes(p):
            return sorted(i.get("sha256") for i in (p or {}).get("inputs", [])
                          if isinstance(i, dict)) \
                if isinstance(p, dict) else []
        if isinstance(request, dict) and result.get("provenance") \
                and hashes(result["provenance"]) != hashes(
                    request.get("provenance")):
            integrity.append("result provenance hashes != request provenance")
        metric = result.get("metric_value")
        finite = isinstance(metric, (int, float)) \
            and not isinstance(metric, bool) and math.isfinite(metric)
        if not finite:
            integrity.append(f"metric_value not finite number: {metric!r}")
        gate = request.get("gate") if isinstance(request, dict) else None
        max_abs = gate.get("max_abs") if isinstance(gate, dict) else None
        gate_ok = isinstance(max_abs, (int, float)) \
            and not isinstance(max_abs, bool) and math.isfinite(max_abs)

        # Producer-embedded verifier: recorded, never sufficient.
        producer = result.get("verifier")
        producer_passed = producer.get("passed") \
            if isinstance(producer, dict) \
            and isinstance(producer.get("passed"), bool) else None
        producer_level = "FIXTURE_BOOLEAN" if (
            isinstance(result.get("fixture_pass"), bool)
            or isinstance(producer, dict)
            or isinstance(result.get("passed"), bool)) else "none"

        # Independently selected verifier on the exact evidence, bound
        # by hash; it receives copies so it cannot mutate the evidence.
        evidence_hash = _hash_obj({"request": request, "result": result})
        independent, ind_passed, ind_method = None, None, None
        if self.independent_verifier is None:
            integrity.append(
                "no independently selected verifier supplied; producer "
                "module path/hash/Boolean is insufficient (fixture "
                "scope only, cannot QUALIFY)")
        else:
            try:
                out = self.independent_verifier(copy.deepcopy(request),
                                                copy.deepcopy(result))
            except BaseException as exc:
                integrity.append(f"independent verifier raised "
                                 f"{type(exc).__name__}: {exc}")
                out = None
            if out is not None:
                if not isinstance(out, dict) \
                        or not isinstance(out.get("passed"), bool) \
                        or not isinstance(out.get("method"), str) \
                        or not out["method"]:
                    integrity.append(
                        "independent verifier verdict must be a dict "
                        "with literal bool 'passed' and non-empty "
                        f"'method'; got {out!r}")
                elif "evidence_hash" in out \
                        and out["evidence_hash"] != evidence_hash:
                    integrity.append(
                        "independent verifier evidence_hash mismatch "
                        "(decision not bound to this evidence)")
                else:
                    ind_passed, ind_method = out["passed"], out["method"]
                    independent = {"passed": ind_passed,
                                   "method": ind_method,
                                   "evidence_hash": evidence_hash}
        if producer_passed is False and ind_passed is True:
            integrity.append("producer verifier rejected (passed=False) "
                             "but independent verifier passed: "
                             "conflicting verifier decisions")

        failure = []
        if finite and gate_ok and abs(metric) > max_abs:
            failure.append(f"|metric| {abs(metric)} > gate {max_abs} "
                           f"(signed D {metric})")
        if ind_passed is False:
            failure.append("independent verifier rejected (passed=False)")

        measurement_valid = not integrity
        qualified = measurement_valid and not failure \
            and ind_passed is True
        return {"status": "QUALIFIED_SCREEN" if qualified
                          else "NOT_QUALIFIED",
                "qualified": qualified, "adopted": False,
                "measurement_valid": measurement_valid,
                "verifier_level": "independent" if independent
                                  else producer_level,
                "verifier_method": ind_method,
                "independent_verifier": independent,
                "producer_verifier_level": producer_level,
                "evidence_hash": evidence_hash,
                "signed_metric_value": float(metric) if finite else None,
                "abs_metric_value": abs(float(metric)) if finite else None,
                "gate_max_abs": float(max_abs) if gate_ok else None,
                "errors": integrity + failure,
                "integrity_errors": integrity,
                "failure_reasons": failure}
