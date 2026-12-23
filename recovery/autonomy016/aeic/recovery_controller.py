#!/usr/bin/env python3
"""AUTONOMY-016 recovery controller (strengthens C07).

015 `recovery_planner` produced a bounded multi-step *plan* but never
executed it. This controller closes the loop:

    observe -> diagnose -> hypothesize -> experiment -> verify

per cycle, with the discipline bought by prior mission failures:

- no repeat identical: every experiment is fingerprinted
  (strategy name + params, canonical hash); a duplicate fingerprint
  is REFUSED, never executed (T19/U18/UG19 lesson, 014 recovery).
- stall detection: last `stall_window` experiments improving the
  distance-to-threshold by < `stall_epsilon` in total escalates
  instead of burning budget.
- oscillation detection: alternating-sign metric deltas (or a value
  revisited after a real excursion) escalates; the strategies in the
  cycle are not retried.
- NaN / missing metric: ABSTAIN, zero further experiments; NaN is
  never a pass and never recorded as a number.
- verification: a passing metric is only VERIFIED_PASS if a caller
  supplied verifier (independent recompute / cross-check) also
  passes. Without one the result is UNVERIFIED_PASS, named as such.
  A verifier rejecting a passing metric is a claim defect, never a
  success.
- reserved gates (015 `recovery_planner.is_reserved`): escalate to
  the owner with zero experiments executed.
- bounds: max_experiments and max_sims; exhaustion escalates with
  history, the criterion is never weakened.
- checkpoint/resume: state (goal, strategies, history, executed
  fingerprints, spent sims, hash-chained audit) is written atomically
  with a snapshot hash (014 artifacts.content_hash, reused); a
  tampered checkpoint is refused on resume, and resume never repeats
  an executed experiment.

Diagnosis reuses 014 `recovery.classify` and, when no strategies are
supplied, 015 `recovery_planner.STRATEGY_MENU` for the failure class.
The controller does not invent experiments: `experiment_fn(strategy)`
is supplied by the caller (a deck runner, a sizing screen, ...); it
must return an observation dict {status, metric_value, defects?,
missing?, cost_sims?}.
"""
import hashlib
import json
import math
import os

from reuse016 import mod014, mod015

recovery014 = mod014("recovery")          # autonomy014/aeic/recovery.py
artifacts014 = mod014("artifacts")        # autonomy014/aeic/artifacts.py
planner015 = mod015("recovery_planner")   # autonomy015/aeic/...

TERMINAL = ("VERIFIED_PASS", "UNVERIFIED_PASS", "ESCALATED_STALL",
            "ESCALATED_OSCILLATION", "ESCALATED_BUDGET",
            "ESCALATED_OWNER_GATE", "ABSTAIN_NAN_OR_MISSING",
            "EXHAUSTED_STRATEGIES", "DEFECT_VERIFICATION_FAILED")


def _fin(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


def fingerprint(strategy):
    """Canonical identity of an experiment: name + params. Key order
    does not matter; any param change is a different experiment."""
    body = {"name": strategy.get("name"),
            "params": strategy.get("params") or {}}
    return hashlib.sha256(
        artifacts014.canonical_json(body).encode()).hexdigest()


def _distance(value, threshold, direction):
    """Signed distance to passing: <=0 means the gate is met."""
    return value - threshold if direction == "le" else threshold - value


def detect_stall(values, threshold, direction, window=3, epsilon=0.0):
    """True if the last `window` steps improved distance-to-threshold
    by less than epsilon in total (and the gate is not met)."""
    vals = [v for v in values if _fin(v)]
    if len(vals) < window + 1:
        return False
    dist = [_distance(v, threshold, direction) for v in vals]
    if dist[-1] <= 0:
        return False
    return (dist[-1 - window] - dist[-1]) < epsilon


def detect_oscillation(values, tol=1e-9):
    """True on >=3 consecutive alternating-sign deltas, or a value
    revisited within tol after an excursion larger than tol."""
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
                 context="", checkpoint_path=None, verifier=None):
        if goal.get("direction") not in ("le", "ge") or \
                not _fin(goal.get("threshold")) or not goal.get("metric"):
            raise ValueError("goal needs metric, finite threshold, "
                             "direction 'le'|'ge'")
        self.goal = dict(goal)
        self.strategies = [dict(s) for s in strategies] \
            if strategies is not None else None
        self.max_experiments = max_experiments
        self.max_sims = max_sims
        self.stall_window = stall_window
        # default stall epsilon: 1% of |threshold| (metric units)
        self.stall_epsilon = stall_epsilon if stall_epsilon is not None \
            else 0.01 * abs(goal["threshold"]) or 1e-12
        self.context = context or ""
        self.checkpoint_path = checkpoint_path
        self.verifier = verifier
        self.cycles = []
        self.executed_fingerprints = []
        self.metric_history = []
        self.sims_spent = 0
        self.experiments_executed = 0
        self.failure_class = None
        self.status = "PENDING"
        self._audit = []
        self._last_observation = None

    # ------------------------------------------------------------- audit
    def _record(self, event, data):
        prev = self._audit[-1]["hash"] if self._audit else "GENESIS"
        rec = {"seq": len(self._audit), "event": event, "data": data,
               "prev": prev}
        rec["hash"] = artifacts014.content_hash(rec)
        self._audit.append(rec)

    def _audit_intact(self):
        prev = "GENESIS"
        for rec in self._audit:
            body = {k: v for k, v in rec.items() if k != "hash"}
            if rec["prev"] != prev or \
                    artifacts014.content_hash(body) != rec["hash"]:
                return False
            prev = rec["hash"]
        return True

    # -------------------------------------------------------- checkpoint
    def checkpoint(self, path=None):
        path = path or self.checkpoint_path
        if not path:
            raise ValueError("no checkpoint path")
        body = {"controller": "AUTONOMY016 RECOVERY",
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
                "last_observation": self._last_observation}
        body["snapshot_hash"] = artifacts014.content_hash(body)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            f.write(artifacts014.canonical_json(body))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)  # atomic, same pattern as 014/015
        return path

    @classmethod
    def resume(cls, path, verifier=None):
        with open(path) as f:
            body = json.load(f)
        expect = body.pop("snapshot_hash", None)
        if artifacts014.content_hash(body) != expect:
            raise ValueError("checkpoint snapshot_hash mismatch: "
                             "tampered/corrupted, resume refused")
        ctl = cls(body["goal"], strategies=body["strategies"],
                  max_experiments=body["max_experiments"],
                  max_sims=body["max_sims"],
                  stall_window=body["stall_window"],
                  stall_epsilon=body["stall_epsilon"],
                  context=body["context"], checkpoint_path=path,
                  verifier=verifier)
        ctl.cycles = body["cycles"]
        ctl.executed_fingerprints = body["executed_fingerprints"]
        ctl.metric_history = body["metric_history"]
        ctl.sims_spent = body["sims_spent"]
        ctl.experiments_executed = body["experiments_executed"]
        ctl.failure_class = body["failure_class"]
        ctl.status = body["status"]
        ctl._audit = body["audit"]
        ctl._last_observation = body["last_observation"]
        if not ctl._audit_intact():
            raise ValueError("checkpoint audit chain broken: "
                             "resume refused")
        ctl._record("resumed", {"experiments_executed":
                                ctl.experiments_executed})
        return ctl

    # -------------------------------------------------------------- loop
    def _passes(self, value):
        return _fin(value) and _distance(
            value, self.goal["threshold"], self.goal["direction"]) <= 0

    def _verify(self, observation):
        if self.verifier is None:
            return {"passed": None, "level": "none",
                    "detail": "no verifier supplied: a passing metric "
                              "is UNVERIFIED, not a qualified pass"}
        try:
            out = self.verifier(observation) or {}
        except Exception as exc:  # verifier defect != pass
            return {"passed": False, "level": "independent",
                    "detail": f"verifier exception {type(exc).__name__}: "
                              f"{exc}"}
        return {"passed": bool(out.get("passed")),
                "level": "independent",
                "method": out.get("method", "caller_verifier"),
                "detail": out.get("detail", "")}

    def _finish(self, status, reason):
        self.status = status
        self._record("finished", {"status": status, "reason": reason})
        if self.checkpoint_path:
            self.checkpoint()
        return self.report(reason)

    def report(self, reason=""):
        return {"status": self.status, "reason": reason,
                "goal": self.goal, "failure_class": self.failure_class,
                "experiments_executed": self.experiments_executed,
                "sims_spent": self.sims_spent,
                "max_experiments": self.max_experiments,
                "max_sims": self.max_sims,
                "metric_history": list(self.metric_history),
                "cycles": self.cycles,
                "audit_records": len(self._audit),
                "audit_chain_intact": self._audit_intact(),
                "criterion_weakened": False}

    def run(self, initial_observation, experiment_fn):
        obs = initial_observation if initial_observation is not None \
            else self._last_observation
        if obs is None:
            return self._finish("ABSTAIN_NAN_OR_MISSING",
                                "no observation supplied or checkpointed")
        reserved = planner015.is_reserved(
            self.context + " " + " ".join(obs.get("defects") or []))
        if reserved:
            return self._finish(
                "ESCALATED_OWNER_GATE",
                f"reserved gate(s) {reserved}: controller must not "
                "route around owner approval; zero experiments run")
        value = obs.get("metric_value")
        if not _fin(value):
            return self._finish(
                "ABSTAIN_NAN_OR_MISSING",
                f"metric {self.goal['metric']!r} is missing/non-finite "
                f"({value!r}): abstain, never invent or pass on NaN")
        if not self.metric_history:
            self.metric_history = [float(value)]
        self._last_observation = obs
        self.failure_class = recovery014.classify(
            obs.get("status", "FAIL"), obs.get("defects") or [],
            obs.get("missing") or [])
        self._record("observed", {"metric_value": float(value),
                                  "failure_class": self.failure_class})

        if self._passes(value):
            ver = self._verify(obs)
            if ver["passed"]:
                return self._finish("VERIFIED_PASS",
                                    "initial metric passes and "
                                    "independent verification passes")
            if ver["passed"] is None:
                return self._finish("UNVERIFIED_PASS",
                                    "initial metric passes, unverified")
            # verifier rejects a passing metric: claim defect, keep going

        strategies = self.strategies
        if strategies is None:
            menu = planner015.STRATEGY_MENU.get(self.failure_class, [])
            strategies = [{"name": s, "params": {}, "cost_sims": 4}
                          for s in menu]
            self.strategies = strategies
        queue = [s for s in strategies
                 if fingerprint(s) not in self.executed_fingerprints]
        # duplicates of executed/queued strategies are recorded refused
        seen = set(self.executed_fingerprints)
        refused = []
        uniq_queue = []
        for s in strategies:
            fp = fingerprint(s)
            if fp in seen and fp in self.executed_fingerprints:
                continue  # already done in a previous (resumed) run
            if fp in seen:
                refused.append(s)
            else:
                seen.add(fp)
                uniq_queue.append(s)
        queue = uniq_queue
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
                "verify": {"passed": None,
                           "detail": "not executed"}})
            self._record("refused_identical", {"strategy": s.get("name")})

        verification_failed = False
        while queue:
            if self.experiments_executed >= self.max_experiments:
                return self._finish(
                    "ESCALATED_BUDGET",
                    f"max_experiments {self.max_experiments} reached; "
                    "escalate with history, criterion unchanged")
            strategy = queue.pop(0)
            est_cost = strategy.get("cost_sims", 0) or 0
            if self.sims_spent + est_cost > self.max_sims:
                return self._finish(
                    "ESCALATED_BUDGET",
                    f"next experiment est {est_cost} sims would exceed "
                    f"max_sims {self.max_sims} (spent "
                    f"{self.sims_spent}); escalate, do not overspend")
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
            try:
                result = experiment_fn(strategy) or {}
                exc_detail = None
            except Exception as exc:  # quarantined, never a pass
                result = {}
                exc_detail = f"{type(exc).__name__}: {exc}"
            self.experiments_executed += 1
            self.executed_fingerprints.append(fingerprint(strategy))
            cost = result.get("cost_sims", est_cost)
            self.sims_spent += cost if _fin(cost) else est_cost
            new_value = result.get("metric_value")
            cycle = {
                "observe": {"metric_value": prev_value,
                            "status": obs.get("status")},
                "diagnose": {"failure_class": self.failure_class,
                             "defects": list(obs.get("defects") or [])},
                "hypothesize": hypothesis,
                "experiment": {"strategy": strategy.get("name"),
                               "fingerprint": fingerprint(strategy),
                               "cost_sims": cost if _fin(cost)
                               else est_cost,
                               "exception": exc_detail,
                               "result_status": result.get("status")},
                "verify": {"passed": None, "detail": "pending"}}
            self.cycles.append(cycle)
            self._record("experiment",
                         {"strategy": strategy.get("name"),
                          "metric_value": new_value if _fin(new_value)
                          else None, "exception": exc_detail})
            if exc_detail is not None:
                cycle["verify"] = {"passed": False,
                                   "detail": "experiment exception "
                                             "quarantined: " + exc_detail}
                obs = {"status": "DEFECT", "metric_value": prev_value,
                       "defects": [f"agent exception: {exc_detail}"]}
                self._last_observation = obs
                if self.checkpoint_path:
                    self.checkpoint()
                continue
            if not _fin(new_value):
                cycle["verify"] = {"passed": False,
                                   "detail": "metric missing/non-"
                                             "finite: abstain"}
                return self._finish(
                    "ABSTAIN_NAN_OR_MISSING",
                    f"experiment {strategy.get('name')!r} returned "
                    f"metric {new_value!r}: NaN/missing is never a "
                    "pass; abstain and name it")
            new_value = float(new_value)
            self.metric_history.append(new_value)
            obs = result
            self._last_observation = result
            self.failure_class = recovery014.classify(
                result.get("status", "FAIL"),
                result.get("defects") or [], result.get("missing") or [],
                failure_class=self.failure_class
                if result.get("status") == "FAIL" else None)
            if self.checkpoint_path:
                self.checkpoint()
            if self._passes(new_value):
                ver = self._verify(result)
                cycle["verify"] = ver
                if ver["passed"]:
                    return self._finish(
                        "VERIFIED_PASS",
                        "metric passes gate and independent "
                        "verification passes")
                if ver["passed"] is None:
                    return self._finish(
                        "UNVERIFIED_PASS",
                        "metric passes gate; no verifier supplied, "
                        "so this is explicitly unverified")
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
        if self.experiments_executed >= self.max_experiments and queue:
            return self._finish("ESCALATED_BUDGET",
                                "experiment bound reached")
        return self._finish(
            "EXHAUSTED_STRATEGIES",
            "all distinct strategies executed, gate not met: escalate "
            "with history; criterion not weakened")
