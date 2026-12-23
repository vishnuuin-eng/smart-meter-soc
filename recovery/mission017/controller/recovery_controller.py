#!/usr/bin/env python3
"""Mission 017 corrected recovery controller.

Adapted from autonomy016/aeic/recovery_controller.py (frozen fixture,
not modified), with the failure-class patterns of autonomy014
``recovery.classify`` and the strategy menu / reserved keywords of
autonomy015 ``recovery_planner`` inlined (superset) so this module is
self-contained and promotable without path-dependent imports.

Defects in 016 fixed here (Mission 017 probe, preserved in REPORT.md):
``bool("FAIL")`` verified a pass; actual cost 2 over a max_sims=1
budget and cost -1 (negative spent) both verified; a BLOCKED result
carrying a newly reserved POR42 defect verified because status and
owner gates were only checked on the initial observation.

Contract (fail-closed at every boundary):

- Verifier: only a literal ``True``/``False`` in a dict with a
  non-empty ``method`` string counts.  String/number/NaN/missing/
  non-dict/exception verdicts are DEFECT_VERIFIER_INVALID and stop
  the branch.  No verifier at all is distinguished
  (``verifier_state="missing"``) and yields at most UNVERIFIED_PASS;
  a literal ``False`` is a rejection (``verifier_state="rejected"``).
- Observation eligibility: a pass needs an eligible pass status
  (OK/PASS/PASSED/SUCCESS/COMPLETE/COMPLETED), a finite non-bool
  metric meeting the gate, empty defects/missing, complete evidence
  (``evidence_complete`` literal True when present) and cleared
  permissions (``permissions_cleared`` literal True when present, no
  pending/reserved gates, no owner approval required).  BLOCKED,
  ABSTAIN, ineligible/unknown status, FAIL-status-with-passing-metric
  and passing-metric-with-defects all stop the branch, never pass,
  and queued experiments are not dispatched.
- Owner gates are rechecked before every dispatch and after every
  observation: static reserved-keyword scan of context, strategy and
  observation, plus an optional dynamic ``gate_checker`` callable
  (return None/False/[] for clear, True/str/list-of-str for reserved;
  anything else, or an exception, fails closed to
  ESCALATED_OWNER_GATE).  A newly reserved result stops the branch
  whether its metric passes or fails.
- Costs/limits are nonnegative ints excluding bool.  Strategy cost
  must be declared (never assumed zero).  Budget is reserved and
  charged before launch and enforced at the boundary
  (spent + reserve > max_sims refuses dispatch, including the exact
  boundary which does dispatch).  Failed launches count and are
  charged the reserve.  Actual cost above the reserve, or of invalid
  type/value, is a ledger discrepancy: quarantined
  (DEFECT_LEDGER_DISCREPANCY), visible in the report, no further
  dispatch, charged truthfully (never negative, never capped).
  Actual cost below the reserve reconciles with recorded variance;
  a missing actual cost is charged at the reserve and labelled
  ``reserved_estimate_assumed``.
- Interruption: the dispatch (fingerprint, reserve, ledger entry) is
  recorded and checkpointed *before* ``experiment_fn`` is called.
  A BaseException (e.g. KeyboardInterrupt) marks the entry
  INTERRUPTED_UNKNOWN, checkpoints, and re-raises.  Resume/run then
  refuses further dispatch (ESCALATED_INTERRUPTED_UNKNOWN) and never
  repeats the interrupted experiment until
  ``acknowledge_interrupted(actual_cost_sims=...)`` reconciles it.
- Checkpoint/resume: atomic write, snapshot hash, hash-chained
  audit, and ledger reconciliation on resume (spent must equal the
  sum of ledger charges; launched must equal ledger entries;
  fingerprints must match) -- a rehashed-but-inconsistent checkpoint
  is still refused.

Preserved 016 behaviour: no-repeat-identical fingerprint refusal,
stall/oscillation escalation, NaN/missing abstention, auto strategy
menu by failure class, criterion never weakened.
"""
import hashlib
import json
import math
import os
import re

TERMINAL = ("VERIFIED_PASS", "UNVERIFIED_PASS", "ESCALATED_STALL",
            "ESCALATED_OSCILLATION", "ESCALATED_BUDGET",
            "ESCALATED_OWNER_GATE", "ESCALATED_BLOCKED",
            "ESCALATED_INTERRUPTED_UNKNOWN", "ABSTAIN_NAN_OR_MISSING",
            "EXHAUSTED_STRATEGIES", "DEFECT_VERIFICATION_FAILED",
            "DEFECT_VERIFIER_INVALID", "DEFECT_LEDGER_DISCREPANCY",
            "DEFECT_INVALID_OBSERVATION",
            "DEFECT_INCONSISTENT_OBSERVATION", "DEFECT_INVALID_STRATEGY")

# Superset of autonomy015 RESERVED_KEYWORDS plus the Mission 017
# reserved gates (keepout, sensor freeze, foundry, Phase B, ...).
RESERVED_KEYWORDS = ("por42", "phase b", "phaseb", "screen14",
                     "foundry", "keepout", "sensor freeze",
                     "sensor scaling freeze", "freeze", "tapeout",
                     "spec relaxation", "klayout install",
                     "klayout privileged", "production adoption",
                     "rd-012", "rd012", "owner approval",
                     "owner gate", "reserved gate", "a0 routing")

STRATEGY_MENU = {
    "convergence": ["stagger stimulus edge from clock edge",
                    "change measurement window / SCR extraction",
                    "tighten then relax tolerance fence in steps"],
    "timeout": ["reduce sweep points, keep corners",
                "split MC into paired-seed batches"],
    "deck_rejected": ["fix deck screening violation, re-screen",
                      "supply models via reviewed allowlist"],
    "no_measurements": ["fix .meas statements, known-answer check",
                        "add operating-point dump before transient"],
    "claim_defect": ["recompute from raw powers/samples",
                     "independent estimator cross-check"],
}

_PASS_STATUS = ("OK", "PASS", "PASSED", "SUCCESS", "COMPLETE",
                "COMPLETED")
_FAIL_STATUS = ("FAIL", "FAILED", "FAILURE")
_CLASSES = ("missing_input", "nan_input", "constraint_infeasible",
            "tool_missing", "timeout", "convergence", "deck_rejected",
            "no_measurements", "claim_defect", "budget_exceeded",
            "agent_exception", "unknown")
_PATTERNS = [
    ("convergence", re.compile(r"timestep|singular|convergence|gmin",
                               re.I)),
    ("tool_missing", re.compile(
        r"not executable|no such file|tool.*missing|blocked", re.I)),
    ("timeout", re.compile(r"timeout|exceeded.*bound|timed out", re.I)),
    ("nan_input", re.compile(r"\bnan\b|non-finite", re.I)),
    ("missing_input", re.compile(
        r"missing|abstain|unknown.*input|supply", re.I)),
    ("constraint_infeasible", re.compile(
        r"infeasible|conflict|exceeds.*budget|area conflict", re.I)),
    ("claim_defect", re.compile(
        r"defect|contradicts|ideal-element|estimator", re.I)),
    ("budget_exceeded", re.compile(
        r"bound reached|budget.*exceeded|max_.*reached", re.I)),
]


def _fin(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


def _nonneg_int(x):
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def _check_finite(obj, path="$"):
    if isinstance(obj, float) and not math.isfinite(obj):
        raise ValueError(f"non-finite number at {path}")
    if isinstance(obj, dict):
        for k, v in obj.items():
            _check_finite(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            _check_finite(v, f"{path}[{i}]")


def canonical_json(obj):
    _check_finite(obj)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False)


def content_hash(obj):
    return hashlib.sha256(canonical_json(obj).encode()).hexdigest()


def is_reserved(text):
    t = (text or "").lower() if isinstance(text, str) else ""
    return [k for k in RESERVED_KEYWORDS if k in t]


def classify(status, defects=(), missing=(), failure_class=None):
    if failure_class in _CLASSES:
        return failure_class
    text = " ".join([d for d in list(defects) + list(missing)
                     if isinstance(d, str)])
    for cls, pat in _PATTERNS:
        if pat.search(text):
            return cls
    if status == "ABSTAIN":
        return "missing_input"
    if status == "DEFECT":
        return "claim_defect"
    return "unknown"


def fingerprint(strategy):
    """Canonical identity of an experiment: name + params."""
    body = {"name": strategy.get("name"),
            "params": strategy.get("params") or {}}
    return hashlib.sha256(canonical_json(body).encode()).hexdigest()


def _distance(value, threshold, direction):
    return value - threshold if direction == "le" else threshold - value


def detect_stall(values, threshold, direction, window=3, epsilon=0.0):
    vals = [v for v in values if _fin(v)]
    if len(vals) < window + 1:
        return False
    dist = [_distance(v, threshold, direction) for v in vals]
    if dist[-1] <= 0:
        return False
    return (dist[-1 - window] - dist[-1]) < epsilon


def detect_oscillation(values, tol=1e-9):
    vals = [v for v in values if _fin(v)]
    if len(vals) < 5:
        return False
    deltas = [b - a for a, b in zip(vals, vals[1:]) if abs(b - a) > tol]
    alt = 0
    for d1, d2 in zip(deltas, deltas[1:]):
        alt = alt + 1 if (d1 > 0) != (d2 > 0) else 0
        if alt >= 3:
            return True
    for i, v in enumerate(vals):
        for j in range(i + 2, len(vals)):
            if abs(vals[j] - v) <= tol and \
                    max(abs(x - v) for x in vals[i:j + 1]) > tol:
                return True
    return False


class RecoveryController:
    def __init__(self, goal, strategies=None, max_experiments=6,
                 max_sims=48, stall_window=3, stall_epsilon=None,
                 context="", checkpoint_path=None, verifier=None,
                 gate_checker=None):
        if not isinstance(goal, dict) \
                or goal.get("direction") not in ("le", "ge") \
                or not _fin(goal.get("threshold")) \
                or not isinstance(goal.get("metric"), str) \
                or not goal.get("metric"):
            raise ValueError("goal needs metric, finite threshold, "
                             "direction 'le'|'ge'")
        if strategies is not None and (
                not isinstance(strategies, (list, tuple))
                or any(not isinstance(s, dict) for s in strategies)):
            raise ValueError("strategies must be a list of dicts")
        if verifier is not None and not callable(verifier):
            raise ValueError("verifier must be callable or None")
        if gate_checker is not None and not callable(gate_checker):
            raise ValueError("gate_checker must be callable or None")
        if not isinstance(context, str):
            raise ValueError("context must be a string")
        self.goal = dict(goal)
        self.strategies = [dict(s) for s in strategies] \
            if strategies is not None else None
        self.max_experiments = max_experiments
        self.max_sims = max_sims
        self.stall_window = stall_window
        self.stall_epsilon = stall_epsilon if stall_epsilon is not None \
            else 0.01 * abs(goal["threshold"]) or 1e-12
        self._validate_limits()
        self.context = context or ""
        self.checkpoint_path = checkpoint_path
        self.verifier = verifier
        self.gate_checker = gate_checker
        self.cycles = []
        self.executed_fingerprints = []
        self.metric_history = []
        self.sims_spent = 0
        self.experiments_executed = 0
        self.failure_class = None
        self.status = "PENDING"
        self.verifier_state = "missing" if verifier is None \
            else "not_called"
        self.ledger = []
        self.ledger_discrepancies = []
        self.quarantine = None
        self._audit = []
        self._last_observation = None

    def _validate_limits(self):
        if not _nonneg_int(self.max_sims):
            raise ValueError("max_sims must be a nonnegative int "
                             "(bool excluded)")
        if not _nonneg_int(self.max_experiments):
            raise ValueError("max_experiments must be a nonnegative "
                             "int (bool excluded)")
        if not _nonneg_int(self.stall_window) or self.stall_window < 1:
            raise ValueError("stall_window must be a positive int "
                             "(bool excluded)")
        if not _fin(self.stall_epsilon) or self.stall_epsilon < 0:
            raise ValueError("stall_epsilon must be finite and >= 0")

    # ------------------------------------------------------------- audit
    def _record(self, event, data):
        prev = self._audit[-1]["hash"] if self._audit else "GENESIS"
        rec = {"seq": len(self._audit), "event": event, "data": data,
               "prev": prev}
        rec["hash"] = content_hash(rec)
        self._audit.append(rec)

    def _audit_intact(self):
        prev = "GENESIS"
        for rec in self._audit:
            body = {k: v for k, v in rec.items() if k != "hash"}
            if rec["prev"] != prev or content_hash(body) != rec["hash"]:
                return False
            prev = rec["hash"]
        return True

    # -------------------------------------------------------- checkpoint
    def checkpoint(self, path=None):
        path = path or self.checkpoint_path
        if not path:
            raise ValueError("no checkpoint path")
        body = {"controller": "MISSION017 RECOVERY",
                "goal": self.goal, "strategies": self.strategies,
                "max_experiments": self.max_experiments,
                "max_sims": self.max_sims,
                "stall_window": self.stall_window,
                "stall_epsilon": self.stall_epsilon,
                "context": self.context, "cycles": self.cycles,
                "executed_fingerprints": self.executed_fingerprints,
                "metric_history": self.metric_history,
                "sims_spent": self.sims_spent,
                "experiments_executed": self.experiments_executed,
                "failure_class": self.failure_class,
                "status": self.status, "audit": self._audit,
                "ledger": self.ledger,
                "ledger_discrepancies": self.ledger_discrepancies,
                "quarantine": self.quarantine,
                "verifier_state": self.verifier_state,
                "last_observation": self._checkpointable(
                    self._last_observation)}
        body["snapshot_hash"] = content_hash(body)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            f.write(canonical_json(body))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        return path

    @classmethod
    def resume(cls, path, verifier=None, gate_checker=None):
        with open(path) as f:
            body = json.load(f)
        expect = body.pop("snapshot_hash", None)
        if content_hash(body) != expect:
            raise ValueError("checkpoint snapshot_hash mismatch: "
                             "tampered/corrupted, resume refused")
        ctl = cls(body["goal"], strategies=body["strategies"],
                  max_experiments=body["max_experiments"],
                  max_sims=body["max_sims"],
                  stall_window=body["stall_window"],
                  stall_epsilon=body["stall_epsilon"],
                  context=body["context"], checkpoint_path=path,
                  verifier=verifier, gate_checker=gate_checker)
        ctl.cycles = body["cycles"]
        ctl.executed_fingerprints = body["executed_fingerprints"]
        ctl.metric_history = body["metric_history"]
        ctl.sims_spent = body["sims_spent"]
        ctl.experiments_executed = body["experiments_executed"]
        ctl.failure_class = body["failure_class"]
        ctl.status = body["status"]
        ctl._audit = body["audit"]
        ctl.ledger = body.get("ledger") or []
        ctl.ledger_discrepancies = body.get("ledger_discrepancies") or []
        ctl.quarantine = body.get("quarantine")
        ctl.verifier_state = body.get("verifier_state") or \
            ctl.verifier_state
        ctl._last_observation = body["last_observation"]
        if not ctl._audit_intact():
            raise ValueError("checkpoint audit chain broken: "
                             "resume refused")
        ctl._reconcile_ledger_or_refuse()
        ctl._record("resumed", {"experiments_executed":
                                ctl.experiments_executed})
        return ctl

    def _reconcile_ledger_or_refuse(self):
        charged = sum(e.get("charged_sims", 0) for e in self.ledger)
        if charged != self.sims_spent:
            raise ValueError(
                f"checkpoint ledger does not reconcile: sims_spent "
                f"{self.sims_spent} != sum of ledger charges {charged}; "
                "resume refused")
        if len(self.ledger) != self.experiments_executed:
            raise ValueError(
                "checkpoint ledger entry count != experiments_executed; "
                "resume refused")
        fps = [e.get("fingerprint") for e in self.ledger]
        if fps != list(self.executed_fingerprints):
            raise ValueError(
                "checkpoint ledger fingerprints != executed "
                "fingerprints; resume refused")
        for e in self.ledger:
            if not _nonneg_int(e.get("charged_sims")) \
                    or not _nonneg_int(e.get("reserved_sims")):
                raise ValueError("checkpoint ledger has invalid "
                                 "costs; resume refused")

    def _pending_entry(self):
        for e in self.ledger:
            if e.get("state") in ("DISPATCHED", "INTERRUPTED_UNKNOWN"):
                return e
        return None

    def acknowledge_interrupted(self, actual_cost_sims):
        """Reconcile an interrupted dispatch with its true cost.
        The experiment is never repeated; dispatch may then continue
        with the next distinct strategy."""
        entry = self._pending_entry()
        if entry is None:
            raise ValueError("no interrupted dispatch to acknowledge")
        if not _nonneg_int(actual_cost_sims):
            raise ValueError("actual_cost_sims must be a nonnegative "
                             "int (bool excluded)")
        if actual_cost_sims > entry["reserved_sims"]:
            delta = actual_cost_sims - entry["charged_sims"]
            entry["charged_sims"] = actual_cost_sims
            self.sims_spent += delta
            entry["actual_sims"] = actual_cost_sims
            entry["state"] = "QUARANTINED"
            disc = {"strategy": entry["strategy"],
                    "reserved_sims": entry["reserved_sims"],
                    "actual_sims": actual_cost_sims,
                    "detail": "interrupted dispatch actual cost "
                              "exceeded reserve on acknowledgement"}
            self.ledger_discrepancies.append(disc)
            self.quarantine = {"status": "DEFECT_LEDGER_DISCREPANCY",
                               "reason": disc["detail"],
                               "strategy": entry["strategy"]}
            self.status = "DEFECT_LEDGER_DISCREPANCY"
            self._record("interrupted_ack_discrepancy", disc)
            if self.checkpoint_path:
                self.checkpoint()
            return self.report(disc["detail"])
        delta = actual_cost_sims - entry["charged_sims"]
        entry["charged_sims"] = actual_cost_sims
        entry["actual_sims"] = actual_cost_sims
        entry["variance_sims"] = actual_cost_sims \
            - entry["reserved_sims"]
        entry["cost_source"] = "acknowledged_after_interruption"
        entry["state"] = "RECONCILED_INTERRUPTED"
        self.sims_spent += delta
        self.quarantine = None
        self.status = "PENDING"
        self._record("interrupted_acknowledged",
                     {"strategy": entry["strategy"],
                      "actual_sims": actual_cost_sims})
        if self.checkpoint_path:
            self.checkpoint()
        return self.report("interrupted dispatch reconciled; "
                           "experiment will not be repeated")

    @staticmethod
    def _checkpointable(obs):
        """Observation as stored in a checkpoint: full copy when
        JSON-clean, else the known evidence fields only (a stray NaN
        in an extra field must not crash checkpointing)."""
        if obs is None:
            return None
        try:
            return json.loads(canonical_json(obs))
        except (ValueError, TypeError):
            keep = ("status", "metric_value", "defects", "missing",
                    "evidence_complete", "permissions_cleared",
                    "pending_permissions", "reserved_gates",
                    "owner_gates", "permission_status",
                    "requires_owner_approval")
            out = {}
            for k in keep:
                if k in obs:
                    try:
                        out[k] = json.loads(canonical_json(obs[k]))
                    except (ValueError, TypeError):
                        pass
            return out

    @staticmethod
    def _all_texts(obj):
        if isinstance(obj, str):
            return [obj]
        if isinstance(obj, dict):
            out = []
            for v in obj.values():
                out.extend(RecoveryController._all_texts(v))
            return out
        if isinstance(obj, (list, tuple)):
            out = []
            for v in obj:
                out.extend(RecoveryController._all_texts(v))
            return out
        return []

    # ------------------------------------------------------------ gates
    def _dynamic_gates(self):
        """(reserved_list, error_detail) from gate_checker, fail-closed."""
        if self.gate_checker is None:
            return [], None
        try:
            out = self.gate_checker()
        except Exception as exc:
            return [], (f"gate_checker exception "
                        f"{type(exc).__name__}: {exc} (fail-closed)")
        if out is None or out is False:
            return [], None
        if out is True:
            return ["owner gate (gate_checker)"], None
        if isinstance(out, str) and out:
            return [out], None
        if isinstance(out, (list, tuple)) and all(
                isinstance(x, str) and x for x in out):
            return list(out), None
        return [], f"gate_checker returned invalid {out!r} (fail-closed)"

    def _reserved_in_texts(self, texts):
        found = []
        for t in texts:
            if isinstance(t, str):
                for k in is_reserved(t):
                    if k not in found:
                        found.append(k)
        return found

    def _gate_block(self, texts):
        """Reason string if dispatch/acceptance is owner-gated."""
        reserved = self._reserved_in_texts([self.context] + list(texts))
        dynamic, error = self._dynamic_gates()
        if error:
            return error
        gates = reserved + dynamic
        if gates:
            return (f"reserved gate(s) {gates}: controller must not "
                    "route around owner approval")
        return None

    # ------------------------------------------------------ observation
    def _passes(self, value):
        return _fin(value) and _distance(
            value, self.goal["threshold"], self.goal["direction"]) <= 0

    def _validate_observation(self, obs):
        """Return dict(kind, status, detail, value).  kind in
        pass_candidate|failing|owner_gate|blocked|abstain|invalid|
        inconsistent.  Only pass_candidate may ever become a pass."""
        def out(kind, status, detail, value=None):
            return {"kind": kind, "status": status,
                    "detail": detail, "value": value}
        if not isinstance(obs, dict):
            return out("invalid", "DEFECT_INVALID_OBSERVATION",
                       f"observation is not a dict: {obs!r}")
        defects = obs.get("defects", [])
        missing = obs.get("missing", [])
        # Reserved scan first (fail-closed), even on malformed fields.
        texts = []
        for field in (defects, missing, obs.get("pending_permissions"),
                      obs.get("reserved_gates"), obs.get("owner_gates")):
            if isinstance(field, str):
                texts.append(field)
            elif isinstance(field, (list, tuple)):
                texts.extend(x for x in field if isinstance(x, str))
        reserved = self._reserved_in_texts(texts)
        if reserved:
            return out("owner_gate", "ESCALATED_OWNER_GATE",
                       f"newly reserved gate(s) {reserved} in "
                       "observation; branch stopped, queued "
                       "experiments not dispatched")
        for name, field in (("defects", defects), ("missing", missing)):
            if not isinstance(field, (list, tuple)) or any(
                    not isinstance(x, str) for x in field):
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           f"{name} must be a list of strings")
        # Permissions / evidence completeness.
        if "permissions_cleared" in obs:
            if obs["permissions_cleared"] is False:
                return out("owner_gate", "ESCALATED_OWNER_GATE",
                           "permissions_cleared is False")
            if obs["permissions_cleared"] is not True:
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "permissions_cleared must be literal True")
        if "requires_owner_approval" in obs:
            if obs["requires_owner_approval"] is True:
                return out("owner_gate", "ESCALATED_OWNER_GATE",
                           "requires_owner_approval is True")
            if obs["requires_owner_approval"] is not False:
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "requires_owner_approval must be literal "
                           "bool")
        for name in ("pending_permissions", "reserved_gates",
                     "owner_gates"):
            if name in obs:
                field = obs[name]
                if not isinstance(field, (list, tuple)):
                    return out("invalid", "DEFECT_INVALID_OBSERVATION",
                               f"{name} must be a list")
                if field:
                    return out("owner_gate", "ESCALATED_OWNER_GATE",
                               f"{name} not cleared: {list(field)}")
        if "permission_status" in obs:
            ps = obs["permission_status"]
            if ps in ("PENDING", "BLOCKED", "RESERVED", "REQUIRED"):
                return out("owner_gate", "ESCALATED_OWNER_GATE",
                           f"permission_status {ps}")
            if ps not in ("CLEARED", "APPROVED", "NOT_REQUIRED"):
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           f"permission_status {ps!r} not cleared/"
                           "recognised")
        if "evidence_complete" in obs \
                and obs["evidence_complete"] is not True:
            return out("invalid", "DEFECT_INVALID_OBSERVATION",
                       "evidence_complete is not literal True: "
                       "incomplete evidence is never a pass")
        status = obs.get("status")
        if status == "BLOCKED":
            return out("blocked", "ESCALATED_BLOCKED",
                       "observation status BLOCKED; branch stopped, "
                       "queued experiments not dispatched")
        if status in ("ABSTAIN", "ABSTAINED"):
            return out("abstain", "ABSTAIN_NAN_OR_MISSING",
                       "observation status ABSTAIN")
        if status not in _PASS_STATUS + _FAIL_STATUS:
            return out("invalid", "DEFECT_INVALID_OBSERVATION",
                       f"ineligible/missing observation status "
                       f"{status!r}")
        value = obs.get("metric_value")
        if not _fin(value):
            return out("abstain", "ABSTAIN_NAN_OR_MISSING",
                       f"metric {self.goal['metric']!r} is missing/"
                       f"non-finite/non-numeric ({value!r}): abstain, "
                       "never invent or pass on NaN")
        value = float(value)
        if self._passes(value):
            if status in _FAIL_STATUS:
                return out("inconsistent",
                           "DEFECT_INCONSISTENT_OBSERVATION",
                           f"status {status} but metric {value} meets "
                           "gate: inconsistent evidence quarantined",
                           value)
            if defects or missing:
                return out("inconsistent",
                           "DEFECT_INCONSISTENT_OBSERVATION",
                           f"passing metric with defects={list(defects)}"
                           f" missing={list(missing)}: incomplete/"
                           "inconsistent evidence is never a pass",
                           value)
            return out("pass_candidate", None, "eligible pass", value)
        return out("failing", None, "eligible failing measurement",
                   value)

    def _verify(self, observation):
        """passed True/False literal, None if verifier missing,
        'invalid' if verifier present but verdict not literal bool."""
        if self.verifier is None:
            self.verifier_state = "missing"
            return {"passed": None, "level": "none",
                    "verifier_state": "missing",
                    "detail": "no verifier supplied: a passing metric "
                              "is UNVERIFIED, not a qualified pass"}
        try:
            out = self.verifier(observation)
        except Exception as exc:
            self.verifier_state = "invalid"
            return {"passed": "invalid", "level": "independent",
                    "verifier_state": "invalid",
                    "detail": f"verifier exception "
                              f"{type(exc).__name__}: {exc}"}
        if not isinstance(out, dict) or "passed" not in out \
                or not isinstance(out["passed"], bool) \
                or not isinstance(out.get("method"), str) \
                or not out.get("method") \
                or ("detail" in out
                    and not isinstance(out["detail"], str)):
            self.verifier_state = "invalid"
            return {"passed": "invalid", "level": "independent",
                    "verifier_state": "invalid",
                    "detail": "verifier verdict must be a dict with "
                              "literal bool 'passed' and non-empty "
                              f"'method'; got {out!r}"}
        self.verifier_state = "verified" if out["passed"] else "rejected"
        return {"passed": out["passed"], "level": "independent",
                "verifier_state": self.verifier_state,
                "method": out["method"],
                "detail": out.get("detail", "")}

    def _finish(self, status, reason, strategy=None):
        self.status = status
        if status.startswith("DEFECT_") or status in (
                "ESCALATED_OWNER_GATE", "ESCALATED_BLOCKED",
                "ESCALATED_INTERRUPTED_UNKNOWN"):
            self.quarantine = {"status": status, "reason": reason,
                               "strategy": strategy}
        self._record("finished", {"status": status, "reason": reason})
        if self.checkpoint_path:
            self.checkpoint()
        return self.report(reason)

    def report(self, reason=""):
        pending = self._pending_entry()
        return {"status": self.status, "reason": reason,
                "goal": self.goal, "failure_class": self.failure_class,
                "experiments_executed": self.experiments_executed,
                "experiments_launched": self.experiments_executed,
                "sims_spent": self.sims_spent,
                "sims_reserved_pending":
                    pending["reserved_sims"] if pending else 0,
                "budget_exceeded": self.sims_spent > self.max_sims,
                "max_experiments": self.max_experiments,
                "max_sims": self.max_sims,
                "metric_history": list(self.metric_history),
                "cycles": self.cycles,
                "ledger": self.ledger,
                "ledger_discrepancies": self.ledger_discrepancies,
                "quarantine": self.quarantine,
                "verifier_state": self.verifier_state,
                "pending_dispatch": dict(pending) if pending else None,
                "audit_records": len(self._audit),
                "audit_chain_intact": self._audit_intact(),
                "criterion_weakened": False}

    # ---------------------------------------------------------- strategy
    def _strategy_error(self, strategy):
        if not isinstance(strategy, dict):
            return "strategy is not a dict"
        if not isinstance(strategy.get("name"), str) \
                or not strategy.get("name"):
            return "strategy needs a non-empty string name"
        params = strategy.get("params", {})
        if not isinstance(params, dict):
            return "strategy params must be a dict"
        try:
            canonical_json(params)
        except (ValueError, TypeError) as exc:
            return f"strategy params not finite/JSON-clean: {exc}"
        if "cost_sims" not in strategy:
            return ("strategy cost_sims not declared: cost is never "
                    "assumed zero")
        if not _nonneg_int(strategy["cost_sims"]):
            return ("strategy cost_sims must be a nonnegative int "
                    f"(bool excluded); got {strategy['cost_sims']!r}")
        return None

    def _strategy_fingerprint(self, strategy):
        try:
            return fingerprint(strategy)
        except Exception:
            return None

    # -------------------------------------------------------------- loop
    def run(self, initial_observation, experiment_fn):
        self._validate_limits()
        if not callable(experiment_fn):
            raise ValueError("experiment_fn must be callable")
        pending = self._pending_entry()
        if pending is not None:
            return self._finish(
                "ESCALATED_INTERRUPTED_UNKNOWN",
                f"dispatch of {pending['strategy']!r} was interrupted "
                "between dispatch and recording; outcome unknown, "
                "experiment will not be repeated and no further "
                "dispatch until acknowledge_interrupted reconciles it",
                strategy=pending["strategy"])
        obs = initial_observation if initial_observation is not None \
            else self._last_observation
        if obs is None:
            return self._finish("ABSTAIN_NAN_OR_MISSING",
                                "no observation supplied or checkpointed")
        block = self._gate_block(
            list(obs.get("defects") or [])
            if isinstance(obs, dict) else [])
        if block:
            return self._finish("ESCALATED_OWNER_GATE",
                                block + "; zero experiments run")
        verdict = self._validate_observation(obs)
        if verdict["kind"] not in ("pass_candidate", "failing"):
            return self._finish(verdict["status"], verdict["detail"])
        value = verdict["value"]
        if not self.metric_history:
            self.metric_history = [value]
        self._last_observation = obs
        self.failure_class = classify(
            obs.get("status", "FAIL"), obs.get("defects") or [],
            obs.get("missing") or [])
        self._record("observed", {"metric_value": value,
                                  "failure_class": self.failure_class})

        verification_failed = False
        if verdict["kind"] == "pass_candidate":
            ver = self._verify(obs)
            if ver["passed"] is True:
                return self._finish("VERIFIED_PASS",
                                    "initial metric passes and "
                                    "independent verification passes")
            if ver["passed"] is None:
                return self._finish("UNVERIFIED_PASS",
                                    "initial metric passes, unverified "
                                    "(no verifier supplied)")
            if ver["passed"] == "invalid":
                return self._finish("DEFECT_VERIFIER_INVALID",
                                    ver["detail"])
            verification_failed = True  # literal rejection: keep going

        strategies = self.strategies
        if strategies is None:
            menu = STRATEGY_MENU.get(self.failure_class, [])
            strategies = [{"name": s, "params": {}, "cost_sims": 4}
                          for s in menu]
            self.strategies = strategies
        seen = set(self.executed_fingerprints)
        queue, refused = [], []
        for s in strategies:
            fp = self._strategy_fingerprint(s)
            if fp is not None and fp in self.executed_fingerprints:
                continue  # already done in a previous (resumed) run
            if fp is not None and fp in seen:
                refused.append(s)
            else:
                if fp is not None:
                    seen.add(fp)
                queue.append(s)
        for s in refused:
            self.cycles.append({
                "observe": {"metric_value": self.metric_history[-1]},
                "diagnose": {"failure_class": self.failure_class},
                "hypothesize": {"strategy": s.get("name")},
                "experiment": {"refused_identical": True,
                               "strategy": s.get("name"),
                               "fingerprint": fingerprint(s),
                               "detail": "identical experiment already "
                                         "queued/executed: refused, "
                                         "not executed"},
                "verify": {"passed": None, "detail": "not executed"}})
            self._record("refused_identical", {"strategy": s.get("name")})

        while queue:
            if self.experiments_executed >= self.max_experiments:
                return self._finish(
                    "ESCALATED_BUDGET",
                    f"max_experiments {self.max_experiments} reached; "
                    "escalate with history, criterion unchanged")
            strategy = queue[0]
            error = self._strategy_error(strategy)
            if error:
                return self._finish("DEFECT_INVALID_STRATEGY", error,
                                    strategy=strategy.get("name"))
            # Owner-gate recheck immediately before dispatch.
            param_texts = self._all_texts(strategy.get("params") or {})
            block = self._gate_block(
                [strategy.get("name")] + param_texts
                + list(obs.get("defects") or []))
            if block:
                return self._finish("ESCALATED_OWNER_GATE",
                                    block + "; strategy not dispatched",
                                    strategy=strategy.get("name"))
            reserve = strategy["cost_sims"]
            if self.sims_spent + reserve > self.max_sims:
                return self._finish(
                    "ESCALATED_BUDGET",
                    f"next experiment reserve {reserve} sims would "
                    f"exceed max_sims {self.max_sims} (spent "
                    f"{self.sims_spent}); refused before launch, "
                    "do not overspend")
            queue.pop(0)
            fp = fingerprint(strategy)
            prev_value = self.metric_history[-1]
            hypothesis = {
                "strategy": strategy.get("name"),
                "params": strategy.get("params") or {},
                "failure_class": self.failure_class,
                "predicted_effect": f"{self.goal['metric']} moves "
                                    f"toward {self.goal['threshold']} "
                                    f"({self.goal['direction']})",
                "falsification": "metric does not improve by more "
                                 "than stall_epsilon, or gate not met "
                                 "after bounded distinct strategies"}
            entry = {"seq": len(self.ledger),
                     "strategy": strategy.get("name"),
                     "fingerprint": fp,
                     "reserved_sims": reserve,
                     "actual_sims": None,
                     "charged_sims": reserve,
                     "variance_sims": None,
                     "cost_source": "reserved_before_launch",
                     "state": "DISPATCHED", "detail": ""}
            self.ledger.append(entry)
            self.sims_spent += reserve
            self.experiments_executed += 1
            self.executed_fingerprints.append(fp)
            cycle = {
                "observe": {"metric_value": prev_value,
                            "status": obs.get("status")},
                "diagnose": {"failure_class": self.failure_class,
                             "defects": list(obs.get("defects") or [])},
                "hypothesize": hypothesis,
                "experiment": {"strategy": strategy.get("name"),
                               "fingerprint": fp,
                               "reserved_sims": reserve,
                               "cost_sims": reserve,
                               "exception": None,
                               "result_status": None},
                "verify": {"passed": None, "detail": "dispatched"}}
            self.cycles.append(cycle)
            self._record("dispatched", {"strategy": strategy.get("name"),
                                        "reserved_sims": reserve,
                                        "fingerprint": fp})
            if self.checkpoint_path:
                self.checkpoint()  # dispatch recorded before launch
            dispatch = dict(strategy)
            dispatch["params"] = dict(strategy.get("params") or {})
            try:
                result = experiment_fn(dispatch)
            except BaseException as exc:
                if isinstance(exc, Exception):
                    entry["state"] = "FAILED_LAUNCH"
                    entry["cost_source"] = \
                        "reserved_charged_failed_launch"
                    entry["detail"] = f"{type(exc).__name__}: {exc}"
                    cycle["experiment"]["exception"] = entry["detail"]
                    cycle["verify"] = {
                        "passed": False,
                        "detail": "experiment exception quarantined, "
                                  "launch counted and charged reserve: "
                                  + entry["detail"]}
                    self._record("experiment_exception",
                                 {"strategy": strategy.get("name"),
                                  "exception": entry["detail"]})
                    obs = {"status": "FAIL",
                           "metric_value": prev_value,
                           "defects": [f"agent exception: "
                                       f"{entry['detail']}"]}
                    self._last_observation = obs
                    if self.checkpoint_path:
                        self.checkpoint()
                    continue
                entry["state"] = "INTERRUPTED_UNKNOWN"
                entry["detail"] = (f"{type(exc).__name__} between "
                                   "dispatch and recording")
                cycle["verify"] = {"passed": None,
                                   "detail": entry["detail"]}
                self._record("interrupted_unknown",
                             {"strategy": strategy.get("name")})
                if self.checkpoint_path:
                    try:
                        self.checkpoint()
                    except Exception:
                        pass  # never mask the interruption
                raise

            # ---- reconcile ledger before any pass judgement ----
            if isinstance(result, dict) and "cost_sims" in result:
                actual = result["cost_sims"]
                if not _nonneg_int(actual) or actual > reserve:
                    charged = actual if _nonneg_int(actual) else reserve
                    self.sims_spent += charged - entry["charged_sims"]
                    entry["charged_sims"] = charged
                    entry["actual_sims"] = actual \
                        if _nonneg_int(actual) else None
                    entry["state"] = "QUARANTINED"
                    disc = {"strategy": strategy.get("name"),
                            "reserved_sims": reserve,
                            "actual_sims": repr(actual),
                            "charged_sims": charged,
                            "detail": "actual cost invalid or above "
                                      "reserve; ledger quarantined, "
                                      "no further dispatch"}
                    self.ledger_discrepancies.append(disc)
                    cycle["experiment"]["cost_sims"] = charged
                    cycle["experiment"]["result_status"] = \
                        result.get("status")
                    cycle["verify"] = {"passed": False,
                                       "detail": disc["detail"]}
                    self._record("ledger_discrepancy", disc)
                    return self._finish(
                        "DEFECT_LEDGER_DISCREPANCY",
                        f"experiment {strategy.get('name')!r} reported "
                        f"cost_sims={actual!r} against reserve "
                        f"{reserve} (max_sims {self.max_sims}): "
                        "discrepancy quarantined and visible, never "
                        "a pass, no further dispatch",
                        strategy=strategy.get("name"))
                self.sims_spent += actual - entry["charged_sims"]
                entry["charged_sims"] = actual
                entry["actual_sims"] = actual
                entry["variance_sims"] = actual - reserve
                entry["cost_source"] = "reported"
            else:
                entry["cost_source"] = "reserved_estimate_assumed"
                entry["variance_sims"] = 0
            entry["state"] = "RECORDED"
            cycle["experiment"]["cost_sims"] = entry["charged_sims"]
            cycle["experiment"]["result_status"] = \
                result.get("status") if isinstance(result, dict) else None
            self._record("experiment",
                         {"strategy": strategy.get("name"),
                          "charged_sims": entry["charged_sims"],
                          "result_status":
                              cycle["experiment"]["result_status"]})

            # ---- owner-gate recheck after observation ----
            result_texts = []
            if isinstance(result, dict):
                for field in (result.get("defects"),
                              result.get("missing")):
                    if isinstance(field, (list, tuple)):
                        result_texts.extend(
                            x for x in field if isinstance(x, str))
            block = self._gate_block(result_texts)
            verdict = self._validate_observation(result)
            if _fin(result.get("metric_value")) \
                    if isinstance(result, dict) else False:
                self.metric_history.append(float(result["metric_value"]))
            if block:
                cycle["verify"] = {"passed": False, "detail": block}
                return self._finish(
                    "ESCALATED_OWNER_GATE",
                    block + "; newly reserved after observation, "
                    "branch stopped and queued experiments not "
                    "dispatched", strategy=strategy.get("name"))
            if verdict["kind"] not in ("pass_candidate", "failing"):
                cycle["verify"] = {"passed": False,
                                   "detail": verdict["detail"]}
                return self._finish(verdict["status"],
                                    verdict["detail"],
                                    strategy=strategy.get("name"))
            new_value = verdict["value"]
            obs = result
            self._last_observation = result
            self.failure_class = classify(
                result.get("status", "FAIL"),
                result.get("defects") or [],
                result.get("missing") or [],
                failure_class=self.failure_class
                if result.get("status") in _FAIL_STATUS else None)
            if self.checkpoint_path:
                self.checkpoint()
            if verdict["kind"] == "pass_candidate":
                ver = self._verify(result)
                cycle["verify"] = ver
                if ver["passed"] is True:
                    return self._finish(
                        "VERIFIED_PASS",
                        "metric passes gate, evidence eligible, and "
                        "independent verification passes")
                if ver["passed"] is None:
                    return self._finish(
                        "UNVERIFIED_PASS",
                        "metric passes gate; no verifier supplied, "
                        "so this is explicitly unverified")
                if ver["passed"] == "invalid":
                    return self._finish("DEFECT_VERIFIER_INVALID",
                                        ver["detail"],
                                        strategy=strategy.get("name"))
                verification_failed = True
                cycle["verify"]["detail"] = (
                    "verifier rejected a passing metric (claim "
                    "defect): " + str(ver.get("detail", "")))
                continue
            cycle["verify"] = {
                "passed": False,
                "detail": f"gate not met: {new_value} vs "
                          f"{self.goal['threshold']} "
                          f"({self.goal['direction']}); hypothesis "
                          "not confirmed"}
            if detect_oscillation(self.metric_history,
                                  tol=self.stall_epsilon or 1e-9):
                return self._finish(
                    "ESCALATED_OSCILLATION",
                    f"metric history {self.metric_history} oscillates: "
                    "escalate instead of cycling strategies")
            if detect_stall(self.metric_history,
                            self.goal["threshold"],
                            self.goal["direction"],
                            window=self.stall_window,
                            epsilon=self.stall_epsilon):
                return self._finish(
                    "ESCALATED_STALL",
                    f"last {self.stall_window} experiments improved "
                    f"distance-to-threshold by < {self.stall_epsilon} "
                    f"{self.goal['metric']} units: stalled, escalate "
                    "with history")
        if verification_failed:
            return self._finish(
                "DEFECT_VERIFICATION_FAILED",
                "metric passed but independent verification rejected "
                "it on every attempt: claim defect quarantined, "
                "never counted as success")
        return self._finish(
            "EXHAUSTED_STRATEGIES",
            "all distinct strategies executed, gate not met: escalate "
            "with history; criterion not weakened")
