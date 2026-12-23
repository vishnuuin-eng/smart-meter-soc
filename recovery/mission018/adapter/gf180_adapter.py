#!/usr/bin/env python3
"""Mission018 worker B: GF180 adapter boundary (no simulations in this file).

The adapter is the single launch/qualification boundary between a caller
(coordinator + worker-A controller) and any GF180 launcher. It is
deliberately small and dict-based so the coordinator can wire it into the
controller without either side importing the other's internals.

API (coordinator wiring)
------------------------
    adapter = GF180Adapter(
        launcher,                 # callable(request: dict) -> result: dict
        max_launches=12,          # hard launch budget (default 12)
        gate_checker=None,        # optional callable() -> cleared/blocked,
                                  # re-checked at EVERY launch boundary,
                                  # incl. the first launch after a restart
        state_path=None)          # optional JSON path; budget/ledger/pending
                                  # state is persisted BEFORE each launch
                                  # and reloaded on construction, so a
                                  # restart cannot reset spent budget or
                                  # lose an interrupted launch

    errors = adapter.validate_request(request)   # pure; no launch, no spend
    obs    = adapter.launch(request)             # boundary-checked launch;
                                                 # controller-compatible obs
    verdict = adapter.qualify(request, result)   # pure; see below
    fn = adapter.as_experiment_fn(request)       # controller experiment_fn:
                                                 # fn(strategy) -> obs
    adapter.acknowledge_interrupted()            # reconcile after interrupt
    adapter.state_dict() / GF180Adapter.from_state(launcher, state, ...)

Request (all required; missing fields cannot launch or qualify)
----------------------------------------------------------------
    {"name": str,
     "measurement": {"id": str, "unit": "uV"},     # identity + units
     "evidence_complete": True,                    # literal True only
     "permission": {"disposition": "cleared"},     # or
     # "permission_disposition": "cleared",
     "provenance": {"inputs": [{"path": ..., "sha256": <64 hex>}, ...]},
     "gate": {"max_abs": 500.0}}                   # optional metric gate

Provenance is *verified*, not merely declared: every input path must exist
and its recomputed sha256 must match. Unverifiable provenance refuses.

Result (from launcher) / qualification
--------------------------------------
    {"rc": 0, "metric_value": float, "evidence_complete": True,
     "permission": {"disposition": "cleared"},
     "measurement": {"id": ..., "unit": ...},       # must match request
     "provenance": {"inputs": [...]},               # must verify + match
     "verifier": {"method": str, "level": "independent",
                  "passed": True,                   # literal bool
                  "module_path": ..., "module_sha256": <64 hex>}}

A fixture/producer boolean (``fixture_pass: True``, or a verifier dict
without method/level/module) is level FIXTURE_BOOLEAN: it is recorded but
can NEVER qualify. Only an independent verifier (non-empty method,
level="independent", literal-bool passed, module file hash verified)
plus every field above can yield status QUALIFIED_SCREEN. Adoption is
always False here; qualification != adoption/production approval.

Budget semantics (checked at the actual launch boundary)
---------------------------------------------------------
* Validation/gate/budget refusals happen before the boundary: the launcher
  is not called and nothing is spent.
* Once the boundary is crossed the launch is counted BEFORE the launcher
  runs: successful, failed (rc != 0 / ordinary exception), and interrupted
  (KeyboardInterrupt/SystemExit/other BaseException) calls all count.
  There are no free retries; a retry is a new, counted launch.
* Interruption: ledger entry is persisted as INTERRUPTED_UNKNOWN before
  re-raising; further launches refuse until acknowledge_interrupted().
* Exact-boundary launch (spent+1 == max_launches) is allowed; the next
  refuses without calling the launcher.
"""
import hashlib
import json
import math
import re
from pathlib import Path

_SHA = re.compile(r"^[0-9a-f]{64}$")


class AdapterRefusal(Exception):
    """Launch refused before the boundary (launcher not called, no spend)."""
    def __init__(self, reasons):
        self.reasons = list(reasons)
        super().__init__("; ".join(self.reasons))


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _permission_cleared(obj):
    if not isinstance(obj, dict):
        return False
    perm = obj.get("permission")
    if isinstance(perm, dict) and perm.get("disposition") == "cleared":
        cleared = True
    else:
        cleared = obj.get("permission_disposition") == "cleared"
    if not cleared:
        return False
    for field in ("pending_permissions", "reserved_gates", "owner_gates"):
        if obj.get(field):
            return False
    return True


def _provenance_errors(prov, label="provenance"):
    errs = []
    inputs = prov.get("inputs") if isinstance(prov, dict) else None
    if not isinstance(inputs, list) or not inputs:
        return [f"{label}: inputs must be a non-empty list"]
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

    outcomes: list consumed in order; each is a dict (returned), an
    Exception/BaseException instance (raised), or a callable(request).
    Exhausted outcomes return a default rc=0 result echoing the request's
    measurement/permission/evidence (still fixture-level: no verifier).
    """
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
                 state_path=None, _state=None):
        if not callable(launcher):
            raise ValueError("launcher must be callable")
        if not isinstance(max_launches, int) \
                or isinstance(max_launches, bool) or max_launches <= 0:
            raise ValueError("max_launches must be a positive int")
        self.launcher = launcher
        self.max_launches = max_launches
        self.gate_checker = gate_checker
        self.state_path = Path(state_path) if state_path else None
        self.spent = 0
        self.ledger = []
        self.pending_interrupted = False
        if _state is not None:
            self._restore(_state)
        elif self.state_path and self.state_path.is_file():
            self._restore(json.loads(self.state_path.read_text()))

    # -- state (restart safety) -------------------------------------------
    def state_dict(self):
        body = {"max_launches": self.max_launches, "spent": self.spent,
                "ledger": self.ledger,
                "pending_interrupted": self.pending_interrupted}
        body["checksum"] = hashlib.sha256(
            json.dumps(body, sort_keys=True).encode()).hexdigest()
        return body

    def _restore(self, state):
        body = {k: state.get(k) for k in
                ("max_launches", "spent", "ledger", "pending_interrupted")}
        expect = hashlib.sha256(
            json.dumps(body, sort_keys=True).encode()).hexdigest()
        if state.get("checksum") != expect:
            raise AdapterRefusal(["adapter state checksum mismatch "
                                  "(tampered/reset state refused)"])
        if body["max_launches"] != self.max_launches:
            raise AdapterRefusal(["adapter state max_launches "
                                  f"{body['max_launches']} != "
                                  f"{self.max_launches}"])
        if not isinstance(body["spent"], int) \
                or body["spent"] != len(body["ledger"] or []):
            raise AdapterRefusal(["adapter state spent != ledger length"])
        self.spent = body["spent"]
        self.ledger = list(body["ledger"])
        self.pending_interrupted = bool(body["pending_interrupted"])

    @classmethod
    def from_state(cls, launcher, state, gate_checker=None, state_path=None):
        return cls(launcher, max_launches=state["max_launches"],
                   gate_checker=gate_checker, state_path=state_path,
                   _state=state)

    def _persist(self):
        if self.state_path:
            self.state_path.write_text(
                json.dumps(self.state_dict(), indent=1) + "\n")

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
        errs += _measurement_errors(request, "request")
        if request.get("evidence_complete") is not True:
            errs.append("evidence_complete must be literal True "
                        f"(got {request.get('evidence_complete')!r})")
        if not _permission_cleared(request):
            errs.append("permission disposition must be 'cleared' with no "
                        "pending/reserved gates")
        errs += _provenance_errors(request.get("provenance"))
        return errs

    def _gate_errors(self):
        if self.gate_checker is None:
            return []
        try:
            out = self.gate_checker()
        except BaseException as exc:  # fail closed, incl. interruption
            return [f"gate_checker raised {type(exc).__name__}: {exc}"]
        if out is True or out == "cleared" or out == [] or out is None:
            return []
        return [f"gate not cleared at launch boundary: {out!r}"]

    # -- launch boundary ------------------------------------------------------
    def launch(self, request):
        """Boundary-checked launch -> controller-compatible observation.
        Raises AdapterRefusal before the boundary (no spend, launcher not
        called); re-raises BaseException interruptions after counting."""
        errs = self.validate_request(request)
        errs += self._gate_errors()          # re-checked every launch,
        if self.pending_interrupted:         # incl. first after restart
            errs.append("interrupted launch pending acknowledgement; "
                        "dispatch blocked")
        if self.spent + 1 > self.max_launches:
            errs.append(f"launch budget exhausted: spent {self.spent}/"
                        f"{self.max_launches}")
        if errs:
            raise AdapterRefusal(errs)
        # Cross the boundary: count + persist BEFORE calling the launcher.
        entry = {"n": self.spent + 1, "name": request["name"],
                 "status": "LAUNCHED"}
        self.spent += 1
        self.ledger.append(entry)
        self._persist()
        try:
            result = self.launcher(request)
        except BaseException as exc:
            if isinstance(exc, Exception):
                entry["status"] = "FAILED"
                entry["error"] = f"{type(exc).__name__}: {exc}"
                self._persist()
                return self._observation(request, None, entry,
                                         defects=[entry["error"]])
            entry["status"] = "INTERRUPTED_UNKNOWN"
            entry["error"] = type(exc).__name__
            self.pending_interrupted = True
            self._persist()
            raise
        if not isinstance(result, dict):
            entry["status"] = "FAILED"
            self._persist()
            return self._observation(request, None, entry,
                                     defects=["launcher result not a dict"])
        entry["status"] = "RECORDED" if result.get("rc") == 0 else "FAILED"
        entry["rc"] = result.get("rc")
        self._persist()
        defects = [] if result.get("rc") == 0 else [f"rc={result.get('rc')}"]
        return self._observation(request, result, entry, defects=defects)

    def _observation(self, request, result, entry, defects):
        result = result or {}
        verdict = self.qualify(request, result) if result else None
        metric = result.get("metric_value")
        obs = {
            "status": "OK" if result.get("rc") == 0 and not defects
                      else "FAIL",
            "metric_value": metric if isinstance(metric, (int, float))
                            and not isinstance(metric, bool)
                            and math.isfinite(metric) else None,
            "evidence_complete": result.get("evidence_complete")
                                 if result else False,
            "permissions_cleared": _permission_cleared(result)
                                   if result else False,
            "permission_status": "CLEARED" if result
                                 and _permission_cleared(result)
                                 else "BLOCKED",
            "defects": list(defects), "missing": [],
            "adapter": {"launch_n": entry["n"], "spent": self.spent,
                        "max_launches": self.max_launches,
                        "remaining": self.remaining,
                        "ledger_status": entry["status"],
                        "qualification": verdict},
            "result": result,
        }
        return obs

    def acknowledge_interrupted(self, actual_launches=1):
        """Reconcile an interrupted launch (already counted once). Extra
        actual launches, if any, are charged now; never credited."""
        if not self.pending_interrupted:
            raise AdapterRefusal(["no interrupted launch pending"])
        if not isinstance(actual_launches, int) \
                or isinstance(actual_launches, bool) or actual_launches < 1:
            raise AdapterRefusal(["actual_launches must be int >= 1"])
        for _ in range(actual_launches - 1):
            self.spent += 1
            self.ledger.append({"n": self.spent, "name": "interrupted-extra",
                                "status": "INTERRUPTED_RECONCILED"})
        for e in self.ledger:
            if e["status"] == "INTERRUPTED_UNKNOWN":
                e["status"] = "INTERRUPTED_RECONCILED"
        self.pending_interrupted = False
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
        """Pure. Missing fields cannot qualify; fixture boolean cannot
        qualify; only independent-verifier evidence can."""
        errs = self.validate_request(request)
        if not isinstance(result, dict):
            errs.append("result must be a dict")
            result = {}
        if result.get("rc") != 0:
            errs.append(f"result rc={result.get('rc')!r} != 0")
        if result.get("evidence_complete") is not True:
            errs.append("result evidence_complete must be literal True")
        if not _permission_cleared(result):
            errs.append("result permission disposition not cleared")
        errs += _measurement_errors(result, "result",
                                    expect=(request.get("measurement")
                                            if isinstance(request, dict)
                                            else None))
        errs += _provenance_errors(result.get("provenance"),
                                   label="result provenance")
        # Result provenance must be the request's verified inputs.
        def hashes(p):
            return sorted(i.get("sha256") for i in (p or {}).get("inputs", [])
                          if isinstance(i, dict))
        if isinstance(request, dict) and result.get("provenance") \
                and hashes(result["provenance"]) != hashes(
                    request.get("provenance")):
            errs.append("result provenance hashes != request provenance")
        metric = result.get("metric_value")
        if not isinstance(metric, (int, float)) \
                or isinstance(metric, bool) or not math.isfinite(metric):
            errs.append(f"metric_value not finite number: {metric!r}")
        gate = request.get("gate") if isinstance(request, dict) else None
        if isinstance(gate, dict) and isinstance(gate.get("max_abs"),
                                                 (int, float)) \
                and isinstance(metric, (int, float)) \
                and abs(metric) > gate["max_abs"]:
            errs.append(f"|metric| {abs(metric)} > gate {gate['max_abs']}")

        verifier = result.get("verifier")
        level, method, v_passed = "none", None, None
        if isinstance(verifier, dict) and verifier.get("level") == \
                "independent" and isinstance(verifier.get("method"), str) \
                and verifier["method"] \
                and isinstance(verifier.get("passed"), bool):
            level, method = "independent", verifier["method"]
            v_passed = verifier["passed"]
            mp, mh = verifier.get("module_path"), verifier.get("module_sha256")
            if not mp or not _SHA.match(str(mh or "")) \
                    or not Path(mp).is_file() or _sha256(mp) != mh:
                errs.append("independent verifier module_path/sha256 "
                            "missing or unverified")
                level = "independent_unverified"
        elif isinstance(result.get("fixture_pass"), bool) \
                or isinstance(verifier, dict) \
                or isinstance(result.get("passed"), bool):
            level = "FIXTURE_BOOLEAN"
            errs.append("fixture/producer boolean is not an independent "
                        "verifier (method/level/module required)")
        else:
            errs.append("no independent verifier (method/level/module "
                        "required); fixture boolean would not suffice")
        if v_passed is False:
            errs.append("independent verifier rejected (passed=False)")

        qualified = not errs and level == "independent" and v_passed is True
        return {"status": "QUALIFIED_SCREEN" if qualified
                          else "NOT_QUALIFIED",
                "qualified": qualified, "adopted": False,
                "verifier_level": level, "verifier_method": method,
                "errors": errs}
