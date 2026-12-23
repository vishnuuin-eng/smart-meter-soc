#!/usr/bin/env python3
"""Mission 019 recovery controller (Mission 018 + decisive adapter check).

Mission 019 change (minimal, in _validate_observation): an observation
carrying an ``adapter`` block must also carry literal-True
``evidence_complete`` and ``permissions_cleared`` and a nested
``adapter.qualification`` whose status is QUALIFIED_SCREEN or
NOT_QUALIFIED, consistent with ``measurement_valid`` (top-level and/or
nested) and with ``signed_metric_value`` (|signed| must equal the
controller-facing metric_value, so a large negative D cannot pass a
le-threshold gate). NOT_QUALIFIED / measurement_valid=False / nonempty
defects never pass, even with a passing metric and an always-True outer
verifier: a broken measurement (measurement_valid=False) quarantines
as DEFECT_INVALID_OBSERVATION, NOT_QUALIFIED with a passing metric is
DEFECT_INCONSISTENT_OBSERVATION, and only a valid measured failure
(measurement_valid=True, metric failing the gate) remains an eligible
failing measurement for diagnosis. Both quarantine statuses are
persistent Mission 018 stops: a fresh passing observation or a
checkpoint restart cannot override them. All other Mission 018
behaviour is unchanged (29 Mission 018 + 51 legacy Mission 017 tests
pass against this file).

Mission 018 corrected recovery controller.

Copied from the frozen Mission 017 controller
(``mission017/controller/recovery_controller.py``, sha256
4d40e397c91bf5312e836faeea0482df730b2e2ca1c4a54bf2d22c77c9cf9df9,
not modified), which was adapted from autonomy016 with the
failure-class patterns of autonomy014 and the strategy menu /
reserved keywords of autonomy015 inlined (superset) so this module
is self-contained and promotable without path-dependent imports.

Defect fixed in Mission 018 (resume probe, preserved in REPORT.md):
an unresolved quarantine stop -- DEFECT_LEDGER_DISCREPANCY (actual
cost 2 against reserve 1), ESCALATED_OWNER_GATE
(``requires_owner_approval``) or ESCALATED_BLOCKED -- did not
survive a repeated ``run(None)``, a ``run(new passing observation)``
or checkpoint ``resume()``.  The queued strategy dispatched and/or
the fresh passing metric verified, erasing the stop.  Unresolved
stops now persist (see contract below) until resolved through the
explicit validated resolution API.

Defects in 016 fixed in Mission 017 and preserved here:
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
- Persistent unresolved stops (Mission 018): every quarantine stop
  (all ``DEFECT_*`` statuses, ``ESCALATED_OWNER_GATE``,
  ``ESCALATED_BLOCKED``, ``ESCALATED_INTERRUPTED_UNKNOWN``) is
  recorded as a ``stop_record`` bound to the goal/threshold, spend,
  executed fingerprints and strategy at stop time.  While a stop is
  unresolved, ``run(None)``, ``run(new passing observation)`` and
  checkpoint ``resume()``/process restart all return the exact
  original status and reason with zero new experiment launches and
  zero verifier calls; spend, fingerprints and threshold are
  stable.  A fresh metric, a fresh verifier, a larger budget or a
  cleared gate checker never auto-clears a stop.  The stop is
  derived consistently from checkpoint + ledger + audit, so
  contradictory states (quarantine plus pass, unresolved ledger
  discrepancy plus pass, stop/threshold/charge tampering, even
  rehashed) are refused on resume.  Non-quarantine outcomes
  (ESCALATED_BUDGET/STALL/OSCILLATION, EXHAUSTED_STRATEGIES,
  ABSTAIN_NAN_OR_MISSING) keep their Mission 017 resume behaviour;
  a terminal pass is stable and is not re-verified.
- Explicit resolution only: ``approve_owner_gate(record)`` (owner
  approval, correct scope), ``reconcile_ledger(record)`` (actual
  charges and discrepancy history preserved, never rewritten),
  ``clear_blocked(record)`` (blocked-clearance evidence),
  ``resolve_defect(record)`` (other DEFECT_* stops),
  ``resolve_stop(record)`` (dispatcher) and the pre-existing
  ``acknowledge_interrupted(actual_cost_sims=...)``.  Every record
  must carry the exact ``stop_id``, status and scope of the active
  stop plus literal-True authorization flags; wrong, stale or
  scope-mismatched records are refused and the stop remains.
  Resolution is recorded in ``resolved_stops`` and the audit chain
  and checkpointed; only then may dispatch continue with the next
  distinct strategy (the stopped experiment is never repeated).

Preserved 016 behaviour: no-repeat-identical fingerprint refusal,
stall/oscillation escalation, NaN/missing abstention, auto strategy
menu by failure class, criterion never weakened.
"""
import copy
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

PASS_STATUSES = ("VERIFIED_PASS", "UNVERIFIED_PASS")

# Quarantine stops: unresolved until explicitly resolved through the
# validated resolution API.  These are exactly the statuses for
# which Mission 017 set ``quarantine`` in ``_finish``.
QUARANTINE_STOPS = ("ESCALATED_OWNER_GATE", "ESCALATED_BLOCKED",
                    "ESCALATED_INTERRUPTED_UNKNOWN",
                    "DEFECT_VERIFICATION_FAILED",
                    "DEFECT_VERIFIER_INVALID",
                    "DEFECT_LEDGER_DISCREPANCY",
                    "DEFECT_INVALID_OBSERVATION",
                    "DEFECT_INCONSISTENT_OBSERVATION",
                    "DEFECT_INVALID_STRATEGY")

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
        self.stop_record = None
        self.resolved_stops = []
        self.stop_sequence = 0
        self.last_reason = ""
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
        # Deep-copy: later annotation of e.g. a ledger discrepancy
        # must not mutate the audit record it was logged in.
        rec = {"seq": len(self._audit), "event": event,
               "data": copy.deepcopy(data), "prev": prev}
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
        body = {"controller": "MISSION018 RECOVERY",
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
                "stop_record": self.stop_record,
                "resolved_stops": self.resolved_stops,
                "stop_sequence": self.stop_sequence,
                "last_reason": self.last_reason,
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
        if not isinstance(body, dict):
            raise ValueError("checkpoint is not a dict: resume refused")
        expect = body.pop("snapshot_hash", None)
        try:
            digest = content_hash(body)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"checkpoint not finite/JSON-clean "
                             f"({exc}): resume refused")
        if digest != expect:
            raise ValueError("checkpoint snapshot_hash mismatch: "
                             "tampered/corrupted, resume refused")
        if body.get("controller") not in ("MISSION017 RECOVERY",
                                          "MISSION018 RECOVERY"):
            raise ValueError("checkpoint controller label "
                             f"{body.get('controller')!r} not "
                             "recognised: resume refused")
        try:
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
            ctl.ledger = body.get("ledger")
            ctl.ledger_discrepancies = body.get("ledger_discrepancies")
            ctl.quarantine = body.get("quarantine")
            ctl.stop_record = body.get("stop_record")
            ctl.resolved_stops = body.get("resolved_stops") or []
            ctl.stop_sequence = body.get("stop_sequence") or 0
            ctl.last_reason = body.get("last_reason") or ""
            ctl.verifier_state = body.get("verifier_state") or \
                ctl.verifier_state
            ctl._last_observation = body["last_observation"]
        except (KeyError, TypeError) as exc:
            raise ValueError(f"checkpoint missing/invalid field "
                             f"({exc}): resume refused")
        if ctl.ledger is None:
            ctl.ledger = []
        if ctl.ledger_discrepancies is None:
            ctl.ledger_discrepancies = []
        ctl._validate_resumed_state()
        ctl._record("resumed", {"experiments_executed":
                                ctl.experiments_executed})
        return ctl

    def _validate_resumed_state(self):
        """Strict checkpoint consistency (Mission 018).

        The unresolved stop, if any, must be derivable consistently
        from status + quarantine/stop_record + ledger + audit.
        Contradictory states are refused even when rehashed:
        quarantine/stop plus pass, unresolved ledger discrepancy
        plus pass/pending, stop status mismatch, goal/threshold
        mismatch against the stop scope, charge tampering against
        the preserved discrepancy record, an active stop that is
        also recorded resolved, verified pass without a verified
        verifier state.  A consistent Mission 017 checkpoint (no
        stop_record) resumes with its stop derived, not dropped.
        """
        def refuse(msg):
            raise ValueError(f"checkpoint inconsistent: {msg}; "
                             "resume refused")
        if not isinstance(self.cycles, list) \
                or not isinstance(self.metric_history, list) \
                or any(not _fin(v) for v in self.metric_history) \
                or not isinstance(self.executed_fingerprints, list) \
                or any(not isinstance(x, str)
                       for x in self.executed_fingerprints) \
                or not isinstance(self.ledger, list) \
                or any(not isinstance(e, dict) for e in self.ledger) \
                or not isinstance(self.ledger_discrepancies, list) \
                or any(not isinstance(d, dict)
                       for d in self.ledger_discrepancies) \
                or not isinstance(self._audit, list) \
                or not isinstance(self.resolved_stops, list) \
                or any(not isinstance(r, dict)
                       for r in self.resolved_stops) \
                or not _nonneg_int(self.sims_spent) \
                or not _nonneg_int(self.experiments_executed) \
                or not _nonneg_int(self.stop_sequence) \
                or not isinstance(self.last_reason, str) \
                or self.status not in TERMINAL + ("PENDING",) \
                or self.verifier_state not in (
                    "missing", "not_called", "verified", "rejected",
                    "invalid") \
                or (self.failure_class is not None
                    and self.failure_class not in _CLASSES) \
                or (self._last_observation is not None
                    and not isinstance(self._last_observation, dict)) \
                or (self.quarantine is not None
                    and not isinstance(self.quarantine, dict)) \
                or (self.stop_record is not None
                    and not isinstance(self.stop_record, dict)):
            refuse("field types/status/verifier_state invalid")
        if not self._audit_intact():
            refuse("audit chain broken")
        self._reconcile_ledger_or_refuse()
        resolved_ids = set()
        for rec in self.resolved_stops:
            if not isinstance(rec.get("stop_id"), str) \
                    or rec.get("status") not in QUARANTINE_STOPS:
                refuse("resolved_stops entry invalid")
            resolved_ids.add(rec["stop_id"])
        # Ledger discrepancy history must match the ledger entries.
        unresolved_disc = []
        for disc in self.ledger_discrepancies:
            entries = [e for e in self.ledger
                       if e.get("strategy") == disc.get("strategy")]
            if not entries:
                refuse("ledger discrepancy has no ledger entry")
            if "charged_sims" in disc and all(
                    e.get("charged_sims") != disc["charged_sims"]
                    for e in entries):
                refuse("ledger charge does not match preserved "
                       "discrepancy record")
            if "reserved_sims" in disc and all(
                    e.get("reserved_sims") != disc["reserved_sims"]
                    for e in entries):
                refuse("ledger reserve does not match preserved "
                       "discrepancy record")
            if not disc.get("reconciled"):
                unresolved_disc.append(disc)
        quarantined = [e for e in self.ledger
                       if e.get("state") == "QUARANTINED"]
        pending = self._pending_entry()
        # Derive the candidate stop without repairing anything.
        candidate = self._derive_active_stop(repair=False)
        if self.stop_record is not None:
            if self.stop_record.get("status") not in QUARANTINE_STOPS:
                refuse("stop_record status is not a quarantine stop")
            if self.quarantine is None \
                    or self.quarantine.get("status") != \
                    self.stop_record.get("status") \
                    or self.quarantine.get("reason") != \
                    self.stop_record.get("reason") \
                    or self.quarantine.get("stop_id") != \
                    self.stop_record.get("stop_id"):
                refuse("quarantine does not match stop_record")
            scope = self.stop_record.get("scope") or {}
            if scope.get("metric") != self.goal["metric"] \
                    or scope.get("direction") != self.goal["direction"] \
                    or scope.get("threshold") != self.goal["threshold"] \
                    or scope.get("status") != \
                    self.stop_record.get("status") \
                    or scope.get("sims_spent") != self.sims_spent \
                    or scope.get("fingerprints") != \
                    list(self.executed_fingerprints):
                refuse("stop scope does not match goal/spend/"
                       "fingerprints (threshold tampering?)")
            if self.stop_record.get("stop_id") in resolved_ids:
                refuse("active stop is also recorded resolved")
        if self.quarantine is not None:
            if self.quarantine.get("status") not in QUARANTINE_STOPS:
                refuse("quarantine status is not a quarantine stop")
            if self.status != self.quarantine.get("status"):
                refuse(f"quarantine {self.quarantine.get('status')} "
                       f"plus status {self.status}")
        if candidate is not None:
            if candidate["stop_id"] in resolved_ids:
                refuse("derived stop is also recorded resolved")
            interrupted_pending = (
                candidate["status"] ==
                "ESCALATED_INTERRUPTED_UNKNOWN" and pending is not None
                and self.quarantine is None
                and self.stop_record is None)
            if self.status != candidate["status"] \
                    and not interrupted_pending:
                refuse(f"derived stop {candidate['status']} plus "
                       f"status {self.status}")
            # Adopt the derived stop (legacy 017 checkpoints).
            self.stop_record = candidate
            if self.quarantine is None and not interrupted_pending:
                self.quarantine = copy.deepcopy(candidate)
            if not self.last_reason:
                self.last_reason = candidate["reason"]
        elif self.status in QUARANTINE_STOPS:
            refuse(f"status {self.status} with no derivable stop")
        if unresolved_disc or quarantined:
            if candidate is None or candidate["status"] != \
                    "DEFECT_LEDGER_DISCREPANCY":
                refuse("unresolved ledger discrepancy/quarantined "
                       "entry without a ledger stop")
        if self.status in PASS_STATUSES:
            if candidate is not None or self.quarantine is not None \
                    or unresolved_disc or quarantined \
                    or pending is not None:
                refuse("pass plus unresolved stop/ledger/pending")
            if self.status == "VERIFIED_PASS" \
                    and self.verifier_state != "verified":
                refuse("VERIFIED_PASS without verified verifier_state")
            if self.status == "UNVERIFIED_PASS" \
                    and self.verifier_state != "missing":
                refuse("UNVERIFIED_PASS without missing verifier_state")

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
        states = ("DISPATCHED", "INTERRUPTED_UNKNOWN", "RECORDED",
                  "FAILED_LAUNCH", "QUARANTINED",
                  "RECONCILED_INTERRUPTED", "RECONCILED_DISCREPANCY")
        for i, e in enumerate(self.ledger):
            if not _nonneg_int(e.get("charged_sims")) \
                    or not _nonneg_int(e.get("reserved_sims")) \
                    or e.get("seq") != i \
                    or e.get("state") not in states \
                    or not isinstance(e.get("strategy"), str) \
                    or not isinstance(e.get("fingerprint"), str):
                raise ValueError("checkpoint ledger has invalid "
                                 "entry/costs; resume refused")
            actual = e.get("actual_sims")
            if actual is not None and not _nonneg_int(actual):
                raise ValueError("checkpoint ledger has invalid "
                                 "actual cost; resume refused")
            variance = e.get("variance_sims")
            if variance is not None and (
                    not isinstance(variance, int)
                    or isinstance(variance, bool)
                    or (actual is not None
                        and variance != actual - e["reserved_sims"])):
                raise ValueError("checkpoint ledger variance does "
                                 "not reconcile; resume refused")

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
        active = self._derive_active_stop()
        if active is not None and active["status"] != \
                "ESCALATED_INTERRUPTED_UNKNOWN":
            raise ValueError(
                f"unresolved stop {active['status']} must be "
                "resolved before acknowledging an interrupted "
                "dispatch")
        if active is not None and self.stop_record is None:
            self.stop_record = copy.deepcopy(active)
            self.quarantine = copy.deepcopy(active)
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
                    "charged_sims": actual_cost_sims,
                    "detail": "interrupted dispatch actual cost "
                              "exceeded reserve on acknowledgement"}
            self.ledger_discrepancies.append(disc)
            self.status = "DEFECT_LEDGER_DISCREPANCY"
            self.stop_record = self._make_stop(
                "DEFECT_LEDGER_DISCREPANCY", disc["detail"],
                entry["strategy"])
            self.quarantine = copy.deepcopy(self.stop_record)
            self.last_reason = disc["detail"]
            self._record("interrupted_ack_discrepancy",
                         dict(disc, stop_id=self.stop_record["stop_id"]))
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
        if self.stop_record is not None and self.stop_record.get(
                "status") == "ESCALATED_INTERRUPTED_UNKNOWN":
            self.resolved_stops.append({
                "stop_id": self.stop_record["stop_id"],
                "status": "ESCALATED_INTERRUPTED_UNKNOWN",
                "reason": self.stop_record["reason"],
                "strategy": entry["strategy"],
                "resolution": {
                    "kind": "interrupted_acknowledgement",
                    "actual_cost_sims": actual_cost_sims},
                "sims_spent": self.sims_spent,
                "fingerprints": list(self.executed_fingerprints)})
        self.quarantine = None
        self.stop_record = None
        self.status = "PENDING"
        self.last_reason = ("interrupted dispatch reconciled; "
                            "experiment will not be repeated")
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
                    "requires_owner_approval", "adapter",
                    "measurement_valid", "signed_metric_value",
                    "cost_sims", "launch_id")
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
        # Mission 019: nested adapter qualification is decisive. An
        # adapter observation must carry literal-True evidence and
        # permissions (presence required, not only-if-present) and a
        # consistent qualification/measurement_valid pair.
        adapter_not_qualified = False
        if "adapter" in obs:
            adapter = obs["adapter"]
            if not isinstance(adapter, dict):
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "adapter block must be a dict")
            if obs.get("evidence_complete") is not True:
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "adapter observation requires evidence_complete "
                           "literal True")
            if obs.get("permissions_cleared") is not True:
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "adapter observation requires "
                           "permissions_cleared literal True")
            qual = adapter.get("qualification")
            if not isinstance(qual, dict) or qual.get("status") not in (
                    "QUALIFIED_SCREEN", "NOT_QUALIFIED"):
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "adapter.qualification.status must be "
                           "QUALIFIED_SCREEN or NOT_QUALIFIED: "
                           f"{qual!r}")
            if "qualified" in qual and qual["qualified"] is not (
                    qual["status"] == "QUALIFIED_SCREEN"):
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "adapter.qualification.qualified contradicts "
                           "its status")
            if qual["status"] == "QUALIFIED_SCREEN" and (
                    qual.get("errors") or qual.get("integrity_errors")
                    or qual.get("failure_reasons")):
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "QUALIFIED_SCREEN with qualification errors "
                           "is contradictory evidence")
            mv_values = [obs[k] for k in ("measurement_valid",)
                         if k in obs]
            mv_values += [adapter[k] for k in ("measurement_valid",)
                          if k in adapter]
            mv_values += [qual[k] for k in ("measurement_valid",)
                          if k in qual]
            if any(not isinstance(v, bool) for v in mv_values) \
                    or len(set(mv_values)) > 1:
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "measurement_valid must be one consistent "
                           f"literal bool, got {mv_values!r}")
            measurement_valid = mv_values[0] if mv_values else None
            if measurement_valid is False:
                return out("invalid", "DEFECT_INVALID_OBSERVATION",
                           "adapter measurement_valid is False (broken "
                           "measurement, NOT_QUALIFIED): never a pass, "
                           "quarantined")
            if qual["status"] == "NOT_QUALIFIED":
                if measurement_valid is not True:
                    return out("invalid", "DEFECT_INVALID_OBSERVATION",
                               "adapter NOT_QUALIFIED without "
                               "measurement_valid literal True: never "
                               "a pass, quarantined")
                adapter_not_qualified = True
            signed = obs.get("signed_metric_value")
            if signed is not None:
                if not _fin(signed) or not _fin(obs.get("metric_value")) \
                        or abs(abs(float(signed))
                               - float(obs["metric_value"])) > 1e-9:
                    return out("invalid", "DEFECT_INVALID_OBSERVATION",
                               "signed_metric_value inconsistent with "
                               "metric_value (metric must be |signed D|): "
                               f"signed={signed!r} "
                               f"metric={obs.get('metric_value')!r}")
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
            if adapter_not_qualified:
                return out("inconsistent",
                           "DEFECT_INCONSISTENT_OBSERVATION",
                           "adapter qualification NOT_QUALIFIED with "
                           f"passing metric {value}: decisive rejection, "
                           "never a pass even if the outer verifier "
                           "passes", value)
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

    # ------------------------------------------- persistent stops (018)
    def _stop_scope(self, status, reason, strategy):
        gates = [k for k in RESERVED_KEYWORDS
                  if k in (reason or "").lower()]
        return {"metric": self.goal["metric"],
                "direction": self.goal["direction"],
                "threshold": self.goal["threshold"],
                "strategy": strategy, "status": status,
                "gates": gates, "sims_spent": self.sims_spent,
                "fingerprints": list(self.executed_fingerprints)}

    def _make_stop(self, status, reason, strategy, stop_id=None):
        scope = self._stop_scope(status, reason, strategy)
        if stop_id is None:
            self.stop_sequence += 1
            body = {"seq": self.stop_sequence, "status": status,
                    "reason": reason, "strategy": strategy,
                    "scope": scope}
            stop_id = content_hash(body)
        return {"stop_id": stop_id, "status": status,
                "reason": reason, "strategy": strategy,
                "scope": scope, "sims_spent": self.sims_spent,
                "fingerprints": list(self.executed_fingerprints),
                "goal": dict(self.goal), "resolved": False}

    def _normalize_stop(self, raw):
        if not isinstance(raw, dict) \
                or raw.get("status") not in QUARANTINE_STOPS \
                or not isinstance(raw.get("reason"), str) \
                or not raw.get("reason") \
                or not (raw.get("strategy") is None
                        or isinstance(raw.get("strategy"), str)):
            return None
        stop = self._make_stop(raw["status"], raw["reason"],
                               raw.get("strategy"),
                               stop_id=raw.get("stop_id")
                               if isinstance(raw.get("stop_id"), str)
                               and raw.get("stop_id") else "derived")
        if stop["stop_id"] == "derived":
            body = {"seq": "derived", "status": stop["status"],
                    "reason": stop["reason"],
                    "strategy": stop["strategy"],
                    "scope": stop["scope"]}
            stop["stop_id"] = content_hash(body)
        if isinstance(raw.get("scope"), dict) and raw["scope"]:
            scope = copy.deepcopy(raw["scope"])
            for key, value in stop["scope"].items():
                scope.setdefault(key, value)
            stop["scope"] = scope
            stop["sims_spent"] = scope.get("sims_spent",
                                           stop["sims_spent"])
            stop["fingerprints"] = scope.get(
                "fingerprints", stop["fingerprints"])
            stop["goal"] = {"metric": scope.get("metric"),
                            "direction": scope.get("direction"),
                            "threshold": scope.get("threshold")}
        return stop

    def _audit_stop_candidate(self):
        last_idx, last = None, None
        for i, rec in enumerate(self._audit):
            if isinstance(rec, dict) and rec.get("event") == "finished" \
                    and isinstance(rec.get("data"), dict) \
                    and rec["data"].get("status") in QUARANTINE_STOPS:
                last_idx, last = i, rec["data"]
        if last is None:
            return None
        for rec in self._audit[last_idx + 1:]:
            if isinstance(rec, dict) and rec.get("event") in (
                    "stop_resolved", "interrupted_acknowledged"):
                return None
            if isinstance(rec, dict) and rec.get("event") == "finished":
                return None
        return self._normalize_stop(
            {"status": last["status"], "reason": last.get("reason"),
             "strategy": last.get("strategy"),
             "stop_id": last.get("stop_id")})

    def _derive_active_stop(self, repair=True):
        """Unresolved quarantine stop derived consistently from
        stop_record/quarantine, status, ledger discrepancies and
        audit history.  Pure derivation; ``repair`` is accepted for
        call-site clarity (repair happens in ``_stopped_report``,
        never during strict resume validation)."""
        resolved_ids = {r.get("stop_id") for r in self.resolved_stops
                        if isinstance(r, dict)}
        for raw in (self.stop_record, self.quarantine):
            stop = self._normalize_stop(raw)
            if stop is not None and stop["stop_id"] not in resolved_ids:
                return stop
        if self.status in QUARANTINE_STOPS:
            audit_stop = self._audit_stop_candidate()
            if audit_stop is not None \
                    and audit_stop["status"] == self.status \
                    and audit_stop["stop_id"] not in resolved_ids:
                return audit_stop
            reason = self.last_reason or f"unresolved stop {self.status}"
            strategy = self.ledger[-1].get("strategy") \
                if self.ledger else None
            stop = self._normalize_stop(
                {"status": self.status, "reason": reason,
                 "strategy": strategy})
            if stop is not None and stop["stop_id"] not in resolved_ids:
                return stop
        unresolved_disc = [d for d in self.ledger_discrepancies
                           if isinstance(d, dict)
                           and not d.get("reconciled")]
        quarantined = [e for e in self.ledger if isinstance(e, dict)
                       and e.get("state") == "QUARANTINED"]
        if unresolved_disc or quarantined:
            audit_stop = self._audit_stop_candidate()
            if audit_stop is not None and audit_stop["status"] == \
                    "DEFECT_LEDGER_DISCREPANCY" \
                    and audit_stop["stop_id"] not in resolved_ids:
                return audit_stop
            disc = unresolved_disc[0] if unresolved_disc else {}
            strategy = disc.get("strategy") or (
                quarantined[0].get("strategy") if quarantined else None)
            reason = disc.get("detail") or (
                "unresolved ledger discrepancy quarantined; "
                "no further dispatch")
            # Prefer the original finish reason when recorded.
            for rec in reversed(self._audit):
                if isinstance(rec, dict) \
                        and rec.get("event") == "finished" \
                        and isinstance(rec.get("data"), dict) \
                        and rec["data"].get("status") == \
                        "DEFECT_LEDGER_DISCREPANCY":
                    reason = rec["data"].get("reason") or reason
                    break
            stop = self._normalize_stop(
                {"status": "DEFECT_LEDGER_DISCREPANCY",
                 "reason": reason, "strategy": strategy})
            if stop is not None and stop["stop_id"] not in resolved_ids:
                return stop
        audit_stop = self._audit_stop_candidate()
        if audit_stop is not None \
                and audit_stop["stop_id"] not in resolved_ids:
            return audit_stop
        pending = self._pending_entry()
        if pending is not None:
            reason = (f"dispatch of {pending['strategy']!r} was "
                      "interrupted between dispatch and recording; "
                      "outcome unknown, experiment will not be "
                      "repeated and no further dispatch until "
                      "acknowledge_interrupted reconciles it")
            return self._normalize_stop(
                {"status": "ESCALATED_INTERRUPTED_UNKNOWN",
                 "reason": reason, "strategy": pending["strategy"]})
        return None

    def _stopped_report(self, stop):
        """Return the stable stopped report: zero launches, zero
        verifier/gate calls, stable spend/fingerprints/reason/
        threshold.  Reasserts the stop once if in-memory fields
        were tampered with; repeated calls do not mutate state."""
        scope = stop.get("scope") or {}
        if scope.get("metric") and scope.get("direction") in (
                "le", "ge") and _fin(scope.get("threshold")):
            self.goal = {"metric": scope["metric"],
                         "direction": scope["direction"],
                         "threshold": scope["threshold"]}
        # Ledger charges follow the preserved discrepancy record.
        for disc in self.ledger_discrepancies:
            if isinstance(disc, dict) \
                    and _nonneg_int(disc.get("charged_sims")):
                for entry in self.ledger:
                    if isinstance(entry, dict) and entry.get(
                            "strategy") == disc.get("strategy") \
                            and entry.get("state") in (
                                "QUARANTINED",
                                "RECONCILED_DISCREPANCY"):
                        entry["charged_sims"] = disc["charged_sims"]
        if self.ledger and all(
                isinstance(e, dict)
                and _nonneg_int(e.get("charged_sims"))
                and isinstance(e.get("fingerprint"), str)
                for e in self.ledger):
            self.sims_spent = sum(e["charged_sims"]
                                  for e in self.ledger)
            self.executed_fingerprints = [e["fingerprint"]
                                          for e in self.ledger]
            self.experiments_executed = len(self.ledger)
        if _nonneg_int(scope.get("sims_spent")) \
                and scope["sims_spent"] != self.sims_spent \
                and not self.ledger:
            self.sims_spent = scope["sims_spent"]
        already = (self.status == stop["status"]
                   and isinstance(self.stop_record, dict)
                   and self.stop_record.get("stop_id") ==
                   stop["stop_id"]
                   and isinstance(self.quarantine, dict)
                   and self.quarantine.get("stop_id") ==
                   stop["stop_id"])
        if not already:
            self.status = stop["status"]
            self.stop_record = copy.deepcopy(stop)
            self.quarantine = copy.deepcopy(stop)
            self.last_reason = stop["reason"]
            self._record("finished",
                         {"status": stop["status"],
                          "reason": stop["reason"],
                          "strategy": stop["strategy"],
                          "stop_id": stop["stop_id"],
                          "reasserted": True})
            if self.checkpoint_path:
                self.checkpoint()
        return self.report(stop["reason"])

    # ------------------------------------------ explicit resolution
    def _validate_resolution(self, record, expected_statuses, kinds,
                             flag, authorities):
        active = self._derive_active_stop()
        if active is None:
            raise ValueError("no unresolved stop to resolve; "
                             "clearance refused (stale?)")
        if active["status"] not in expected_statuses:
            raise ValueError(
                f"unresolved stop is {active['status']}, not "
                f"{'/'.join(expected_statuses)}; clearance refused")
        if not isinstance(record, dict):
            raise ValueError("resolution record must be a dict; "
                             "clearance refused")
        try:
            canonical_json(record)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"resolution record not finite/"
                             f"JSON-clean ({exc}); clearance refused")
        evidence = record.get("evidence")
        evidence_ok = (isinstance(evidence, str) and bool(evidence)) \
            or (isinstance(evidence, dict) and any(
                isinstance(evidence.get(k), str) and evidence.get(k)
                for k in ("summary", "detail", "evidence")))
        checks = [
            (record.get("kind") in kinds,
             f"kind must be {'/'.join(kinds)}"),
            (record.get("stop_id") == active["stop_id"],
             "stop_id does not match the active stop (wrong/stale)"),
            (record.get("status") == active["status"],
             "status does not match the active stop"),
            (record.get("authorized") is True,
             "authorized must be literal True"),
            (record.get(flag) is True, f"{flag} must be literal True"),
            (record.get("authority") in authorities,
             f"authority must be {'/'.join(authorities)}"),
            (isinstance(record.get("actor"), str)
             and bool(record.get("actor")),
             "actor must be a non-empty string"),
            (evidence_ok, "evidence must be non-empty"),
            (record.get("scope") == active["scope"],
             "scope does not exactly match the active stop scope "
             "(metric/direction/threshold/strategy/status/gates/"
             "spend/fingerprints)"),
        ]
        for ok, msg in checks:
            if not ok:
                raise ValueError(f"resolution refused: {msg}; "
                                 "stop remains unresolved")
        overrides = {"threshold": active["scope"]["threshold"],
                     "max_sims": self.max_sims,
                     "max_experiments": self.max_experiments,
                     "sims_spent": self.sims_spent,
                     "charged_sims": self.sims_spent}
        for key, expected in overrides.items():
            if key in record and record[key] != expected:
                raise ValueError(
                    f"resolution refused: record tries to change "
                    f"{key} to {record[key]!r} (expected {expected!r}); "
                    "stop remains unresolved")
        return active

    def _apply_resolution(self, active, record, summary):
        self.resolved_stops.append({
            "stop_id": active["stop_id"], "status": active["status"],
            "reason": active["reason"], "strategy": active["strategy"],
            "resolution": copy.deepcopy(record),
            "sims_spent": self.sims_spent,
            "fingerprints": list(self.executed_fingerprints)})
        self.stop_record = None
        self.quarantine = None
        self.status = "PENDING"
        self.last_reason = summary
        self._record("stop_resolved",
                     {"stop_id": active["stop_id"],
                      "status": active["status"],
                      "kind": record.get("kind")})
        if self.checkpoint_path:
            self.checkpoint()
        return self.report(summary)

    def approve_owner_gate(self, record):
        """Resolve ESCALATED_OWNER_GATE with an authorized owner
        approval record bound to the exact stop_id and scope.
        Record validation only: the calling system must authenticate
        the record's provenance (synthetic fixture in tests)."""
        active = self._validate_resolution(
            record, ("ESCALATED_OWNER_GATE",),
            ("owner_approval", "owner_gate_approval"), "approved",
            ("owner",))
        # The approval consumes the specific reserved context that
        # caused the stop (its keywords are exactly the approved
        # scope gates).  New reserved evidence in a later
        # observation/strategy still blocks; nothing is whitelisted.
        context_gates = self._reserved_in_texts([self.context])
        if context_gates and set(context_gates) <= set(
                active["scope"].get("gates") or []):
            self.context = ""
        return self._apply_resolution(
            active, record,
            "owner gate resolved by authorized owner approval for "
            "the exact stop scope; dispatch may continue with the "
            "next distinct strategy")

    def reconcile_ledger(self, record):
        """Resolve DEFECT_LEDGER_DISCREPANCY by acknowledging the
        actual charges.  Charges, actuals and discrepancy history
        are preserved (annotated reconciled), never rewritten."""
        active = self._validate_resolution(
            record, ("DEFECT_LEDGER_DISCREPANCY",),
            ("ledger_reconciliation",), "reconciled",
            ("ledger_reconciliation", "owner"))
        unresolved = [d for d in self.ledger_discrepancies
                      if not d.get("reconciled")]
        if record.get("acknowledged_charged_sims") != self.sims_spent \
                or record.get("acknowledged_discrepancies") != \
                len(unresolved) or not unresolved:
            raise ValueError(
                "resolution refused: ledger reconciliation must "
                f"acknowledge charged_sims={self.sims_spent} and "
                f"{len(unresolved)} unresolved discrepanc"
                f"{'y' if len(unresolved) == 1 else 'ies'} exactly; "
                "stop remains unresolved")
        for entry in self.ledger:
            if entry.get("state") == "QUARANTINED":
                entry["state"] = "RECONCILED_DISCREPANCY"
        for disc in unresolved:
            disc["reconciled"] = True
            disc["reconciled_stop_id"] = active["stop_id"]
        return self._apply_resolution(
            active, record,
            "ledger discrepancy reconciled with actual charges and "
            "history preserved; dispatch may continue with the "
            "next distinct strategy")

    def clear_blocked(self, record):
        """Resolve ESCALATED_BLOCKED with blocked-clearance
        evidence bound to the exact stop_id and scope."""
        active = self._validate_resolution(
            record, ("ESCALATED_BLOCKED",), ("blocked_clearance",),
            "blocked_cleared", ("owner", "independent_audit"))
        return self._apply_resolution(
            active, record,
            "blocked stop cleared by validated clearance evidence; "
            "dispatch may continue with the next distinct strategy")

    def resolve_defect(self, record):
        """Resolve a DEFECT_* stop other than the ledger
        discrepancy (which needs reconcile_ledger)."""
        expected = tuple(s for s in QUARANTINE_STOPS
                         if s.startswith("DEFECT_")
                         and s != "DEFECT_LEDGER_DISCREPANCY")
        active = self._validate_resolution(
            record, expected,
            ("defect_clearance", "defect_resolution"),
            "defect_cleared", ("owner", "independent_audit"))
        return self._apply_resolution(
            active, record,
            "defect stop cleared by validated defect clearance; "
            "dispatch may continue with the next distinct strategy")

    def resolve_stop(self, record):
        """Dispatcher over the explicit resolution API by record
        kind.  No other path clears an unresolved stop."""
        if not isinstance(record, dict):
            raise ValueError("resolution record must be a dict; "
                             "clearance refused")
        kind = record.get("kind")
        if kind in ("owner_approval", "owner_gate_approval"):
            return self.approve_owner_gate(record)
        if kind == "ledger_reconciliation":
            return self.reconcile_ledger(record)
        if kind == "blocked_clearance":
            return self.clear_blocked(record)
        if kind in ("defect_clearance", "defect_resolution"):
            return self.resolve_defect(record)
        if kind == "interrupted_acknowledgement":
            active = self._derive_active_stop()
            if active is None or active["status"] != \
                    "ESCALATED_INTERRUPTED_UNKNOWN" \
                    or record.get("stop_id") != active["stop_id"] \
                    or record.get("authorized") is not True \
                    or "actual_cost_sims" not in record:
                raise ValueError(
                    "resolution refused: interrupted acknowledgement "
                    "must match the active interrupted stop_id, be "
                    "authorized literal True and carry "
                    "actual_cost_sims; stop remains unresolved")
            return self.acknowledge_interrupted(
                actual_cost_sims=record["actual_cost_sims"])
        raise ValueError(f"resolution refused: unknown kind "
                         f"{kind!r}; stop remains unresolved")

    def _finish(self, status, reason, strategy=None):
        self.status = status
        self.last_reason = reason
        stop_id = None
        if status in QUARANTINE_STOPS:
            self.stop_record = self._make_stop(status, reason,
                                               strategy)
            self.quarantine = copy.deepcopy(self.stop_record)
            stop_id = self.stop_record["stop_id"]
        else:
            self.stop_record = None
            self.quarantine = None
        self._record("finished", {"status": status, "reason": reason,
                                  "strategy": strategy,
                                  "stop_id": stop_id})
        if self.checkpoint_path:
            self.checkpoint()
        return self.report(reason)

    def report(self, reason=""):
        pending = self._pending_entry()
        if not reason:
            reason = (self.stop_record or {}).get("reason") \
                or self.last_reason or ""
        return {"status": self.status, "reason": reason,
                "goal": dict(self.goal),
                "failure_class": self.failure_class,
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
                "quarantine": copy.deepcopy(self.quarantine),
                "stop_record": copy.deepcopy(self.stop_record),
                "unresolved_stop": copy.deepcopy(self.stop_record),
                "resolved_stops": copy.deepcopy(self.resolved_stops),
                "last_reason": self.last_reason,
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
        # Mission 018: an unresolved quarantine stop persists across
        # repeated run(None), run(new passing observation) and
        # resume/process restart.  It is checked before limits,
        # gate_checker, observation validation and the verifier, so
        # a fresh metric/verifier/budget/gate clearance can never
        # auto-clear it: zero new launches, zero verifier calls,
        # exact original status/reason, stable spend/fingerprints/
        # threshold.  Only the explicit resolution API clears it.
        stop = self._derive_active_stop()
        if stop is not None:
            return self._stopped_report(stop)
        if self.status in PASS_STATUSES:
            # Terminal pass is stable: not re-verified, no dispatch.
            return self.report(self.last_reason)
        self._validate_limits()
        if not callable(experiment_fn):
            raise ValueError("experiment_fn must be callable")
        self.status = "PENDING"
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
