#!/usr/bin/env python3
"""Mission019 worker C: offline GF180 chopper runner integration.

ZERO simulations.  Live execution is unavailable and refused here
(no --live path; --live and live env vars are hard refusals).  The only
"simulator invocation" is the adapter's CountingFakeLauncher.

Actual GF180 runner entry points found in the repo (searched
recovery/autonomy016, mission013-016 chopper scripts, mission017
run_real_path):
  * autonomy016/circuit/scripts/run016.py -- the paired-seed MC runner
    that produced the frozen evidence.  It imports
    autonomy015/circuit/scripts/run015.py as R and calls R.chop_run,
    which calls R.run_deck, which subprocess-runs ngspice directly.
    No controller, no adapter, no permission/gate boundary.
  * mission016/mc/scripts/run_mc016.py and
    mission013/014/015/016 chopper/scripts/run0*.py -- same pattern:
    each script's own run_ngspice()/subprocess ngspice call.
  * mission017/controller/run_real_path.py -- controller ->
    autonomy014 ngspice_adapter.run_deck, but for an RC known-answer
    deck, not the GF180 chopper, and with no GF180 adapter boundary.
There is NO existing entry point wiring
runner -> controller -> GF180 adapter -> independent checker for the
chopper.  This module is that wiring, offline: it wraps the frozen
evidence/replay and the autonomy016 entry point's identity/provenance,
and replaces ONLY the simulator invocation with a counting fake.

Wiring: gf180_runner019 (this file, CLI + run_offline)
  -> mission019/replay/replay019.py        (frozen replay, initial obs)
  -> mission019/controller/recovery_controller.py (RecoveryController)
  -> mission019/adapter/gf180_adapter.py   (GF180Adapter boundary)
  -> CountingFakeLauncher                  (simulator replacement)
  -> independent checker (this file)       (recomputes D from the four
     pair averages per row itself; producer summary/flags never trusted)
Modules are imported by path.  If a mission019 module is missing the
runner refuses (BLOCKED, exact paths, 0 fake calls) unless the caller
explicitly passes allow_fallback_018=True / --allow-fallback-018, in
which case the mission018 modules are used and the report says so
(fallback_018: true).  There is no silent fallback.

Fail-closed properties enforced at the runner layer (so they hold even
if a lower layer regresses):
  * live mode refused before anything loads or launches;
  * measurement identity must be exactly {id: D_pair_mean, unit: uV};
  * permission must be single-source "cleared": pending / blocked /
    unknown / missing / contradictory (disposition vs
    permission_disposition vs permission_status) /
    requires_owner_approval all refuse with 0 fake calls;
  * gate blocked -> controller owner-gate stop, 0 fake calls, stop
    persists across checkpoint resume;
  * optimistic summary claim -> replay REJECTED, 0 fake calls;
    optimistic producer summary in a fake result -> independent
    checker rejects (charged launch, never a pass);
  * both corner limits, both metrics: ff125 AND ff-40 (ffm40) each
    |mean|+3sigma <= 500 uV AND max|D| <= 500 uV, recomputed from
    pair averages; the controller metric is the worst of the four
    numbers, so no single-corner or single-metric bypass exists;
  * adapter NOT_QUALIFIED (e.g. fixture boolean) can never become a
    runner/controller pass;
  * a runner "pass" is labelled OFFLINE_FAKE_CONTROL_PASS with
    qualified=False, adopted=False, real_sims_spent=0.  It is a wiring
    control, never GF180 qualification.
"""
import argparse
import copy
import hashlib
import importlib.util
import inspect
import json
import math
import os
import statistics as st
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent          # mission019/runner
REC = HERE.parents[1]                            # recovery/
GATE_UV = 500.0
SEEDS = list(range(101, 112))
CORNERS = ("ff125", "ffm40")                     # ffm40 == ff-40
EXPECTED_MEASUREMENT = {"id": "D_pair_mean", "unit": "uV"}
LIVE_ENV = ("GF180_RUNNER_LIVE", "MISSION019_LIVE", "LIVE_SIM")
ENTRY_POINT = {
    "actual_gf180_runner": "autonomy016/circuit/scripts/run016.py",
    "simulator_invocation": "autonomy015/circuit/scripts/run015.py "
                            "run_deck() -> subprocess ngspice "
                            "(via R.chop_run)",
    "other_chopper_runners": [
        "mission016/mc/scripts/run_mc016.py",
        "mission013/chopper/scripts/run013.py",
        "mission014/chopper/scripts/run014.py",
        "mission015/chopper/scripts/run015.py",
        "mission016/chopper/scripts/run016.py"],
    "controller_real_path": "mission017/controller/run_real_path.py "
                            "(RC known-answer, not GF180 chopper)",
    "existing_controller_adapter_gf180_entry": None,
    "note": "no pre-existing runner->controller->adapter->checker "
            "entry for the GF180 chopper; this file is that wiring, "
            "offline, simulator replaced by CountingFakeLauncher",
}
MODULE_PATHS_019 = {
    "replay": REC / "mission019/replay/replay019.py",
    "adapter": REC / "mission019/adapter/gf180_adapter.py",
    "controller": REC / "mission019/controller/recovery_controller.py",
}
MODULE_PATHS_018 = {
    "replay": REC / "mission018/replay/replay018.py",
    "adapter": REC / "mission018/adapter/gf180_adapter.py",
    "controller": REC / "mission018/controller/recovery_controller.py",
}


class RunnerRefusal(Exception):
    def __init__(self, status, reasons):
        self.status = status
        self.reasons = list(reasons)
        super().__init__(f"{status}: {'; '.join(self.reasons)}")


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _load_by_path(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_modules(allow_fallback_018=False):
    """Returns (mods, identity, fallback_018).  Raises RunnerRefusal
    BLOCKED with exact missing paths if 019 modules are absent and
    fallback was not explicitly allowed."""
    missing = [str(p.relative_to(REC)) for p in MODULE_PATHS_019.values()
               if not p.is_file()]
    if missing and not allow_fallback_018:
        raise RunnerRefusal("BLOCKED_MISSING_MODULES",
                            [f"missing mission019 module: {m}"
                             for m in missing])
    paths = MODULE_PATHS_018 if missing else MODULE_PATHS_019
    mods = {key: _load_by_path(f"runner019_{key}", path)
            for key, path in paths.items()}
    identity = {key: {"path": str(path.relative_to(REC)),
                      "sha256": _sha256(path)}
                for key, path in paths.items()}
    return mods, identity, bool(missing)


# ---------------------------------------------------------- independent checker
def _permission_errors(obj, label):
    """Single-source cleared permission only.  Contradictory, owner,
    unknown, pending, blocked or missing permission is an error."""
    errs = []
    if not isinstance(obj, dict):
        return [f"{label}: not a dict"]
    dispositions = []
    perm = obj.get("permission")
    if isinstance(perm, dict) and "disposition" in perm:
        dispositions.append(perm["disposition"])
    elif isinstance(perm, str):
        dispositions.append(perm)
    if "permission_disposition" in obj:
        dispositions.append(obj["permission_disposition"])
    if "permission_status" in obj:
        ps = obj["permission_status"]
        dispositions.append(
            {"CLEARED": "cleared", "APPROVED": "cleared"}.get(ps, ps))
    if not dispositions:
        errs.append(f"{label}: permission missing (cannot pass)")
    elif any(d != "cleared" for d in dispositions):
        errs.append(f"{label}: permission disposition(s) "
                    f"{dispositions!r} not single-source cleared "
                    f"(contradictory/pending/unknown/owner refused)")
    if obj.get("requires_owner_approval") is True:
        errs.append(f"{label}: requires_owner_approval is True")
    for field in ("pending_permissions", "reserved_gates", "owner_gates"):
        if obj.get(field):
            errs.append(f"{label}: {field} not cleared: "
                        f"{obj[field]!r}")
    if "permissions_cleared" in obj \
            and obj["permissions_cleared"] is not True:
        errs.append(f"{label}: permissions_cleared is not literal True")
    return errs


def _corner_stats(vals):
    m, s = st.mean(vals), st.stdev(vals)
    return {"n": len(vals), "mean_uv": round(m, 2),
            "sigma_sample_uv": round(s, 2),
            "absmean_plus_3sigma_uv": round(abs(m) + 3 * s, 2),
            "max_abs_uv": round(max(abs(v) for v in vals), 2),
            "both_metrics_le_500": bool(abs(m) + 3 * s <= GATE_UV
                                        and max(abs(v) for v in vals)
                                        <= GATE_UV)}


def check_result(request, result):
    """Independent checker: recomputes D from the four pair averages
    per row itself (never the producer summary/flags/metric), checks
    measurement identity, permission, evidence and BOTH corner limits
    (ff125 and ff-40, |mean|+3sigma and max|D|, each <= 500 uV)."""
    errors = []
    if not isinstance(result, dict):
        return {"passed": False, "errors": ["result is not a dict"],
                "per_corner": {}, "worst_metric_uv": None,
                "method": "runner019 independent D recompute from "
                          "pair averages"}
    if result.get("rc") != 0:
        errors.append(f"result rc={result.get('rc')!r} != 0")
    if result.get("evidence_complete") is not True:
        errors.append("result evidence_complete is not literal True")
    errors += _permission_errors(result, "result")
    meas = result.get("measurement")
    if meas != EXPECTED_MEASUREMENT:
        errors.append(f"result measurement identity {meas!r} != "
                      f"expected {EXPECTED_MEASUREMENT!r} "
                      f"(identity/unit mismatch refused)")
    if isinstance(request, dict) \
            and request.get("measurement") != EXPECTED_MEASUREMENT:
        errors.append(f"request measurement identity "
                      f"{request.get('measurement')!r} != expected "
                      f"{EXPECTED_MEASUREMENT!r}")
    rows = result.get("pair_rows") or result.get("rows") or []
    per_corner_vals = {c: {} for c in CORNERS}
    if not isinstance(rows, list) or not rows:
        errors.append("result pair_rows missing/empty (no pair "
                      "averages to recompute D from)")
        rows = []
    for r in rows:
        if not isinstance(r, dict):
            errors.append(f"pair row not a dict: {r!r}")
            continue
        corner = {"ff-40": "ffm40", "ffm40": "ffm40",
                  "ff125": "ff125"}.get(r.get("corner"))
        seed, pa = r.get("seed"), r.get("pair_avg_uv")
        if corner is None or seed not in SEEDS:
            errors.append(f"pair row identity corner={r.get('corner')!r} "
                          f"seed={seed!r} not in ff125/ff-40 x "
                          f"101..111")
            continue
        if not (isinstance(pa, list) and len(pa) == 4 and all(
                isinstance(x, (int, float)) and not isinstance(x, bool)
                and math.isfinite(x) for x in pa)):
            errors.append(f"{corner} seed{seed}: pair_avg_uv is not 4 "
                          f"finite numbers")
            continue
        if seed in per_corner_vals[corner]:
            errors.append(f"{corner} seed{seed}: duplicate row")
            continue
        per_corner_vals[corner][seed] = sum(pa) / 4.0
    per_corner, worst = {}, None
    for corner in CORNERS:
        vals_by_seed = per_corner_vals[corner]
        if sorted(vals_by_seed) != SEEDS:
            errors.append(f"{corner}: seeds {sorted(vals_by_seed)} != "
                          f"101..111 (omitted seed/corner cannot pass)")
            continue
        stats = _corner_stats([vals_by_seed[s] for s in SEEDS])
        per_corner[corner] = stats
        if not stats["both_metrics_le_500"]:
            errors.append(
                f"{corner} FAIL retained: |mean|+3sigma="
                f"{stats['absmean_plus_3sigma_uv']}uV max|D|="
                f"{stats['max_abs_uv']}uV, both must be <=500uV")
    if len(per_corner) == len(CORNERS):
        worst = max(max(s["absmean_plus_3sigma_uv"], s["max_abs_uv"])
                    for s in per_corner.values())
    # Producer summary: checked against recomputation, never trusted.
    summary = result.get("producer_summary") or result.get("summary")
    if isinstance(summary, dict):
        recomputed = "PASS" if per_corner and all(
            s["both_metrics_le_500"] for s in per_corner.values()) \
            else "FAIL"
        if "verdict" in summary and summary["verdict"] != recomputed:
            errors.append(f"producer summary verdict "
                          f"{summary['verdict']!r} != recomputed "
                          f"{recomputed!r} (optimistic summary rejected)")
        for corner, claimed in (summary.get("per_corner") or {}).items():
            corner = {"ff-40": "ffm40"}.get(corner, corner)
            if corner in per_corner and isinstance(claimed, dict):
                for k, v in claimed.items():
                    if k in per_corner[corner] and isinstance(
                            v, (int, float)) and abs(
                            v - per_corner[corner][k]) > 0.02:
                        errors.append(
                            f"producer summary {corner}.{k}={v} != "
                            f"recomputed {per_corner[corner][k]} "
                            f"(optimistic summary rejected)")
    return {"passed": not errors, "errors": errors,
            "per_corner": per_corner, "worst_metric_uv": worst,
            "method": "runner019 independent D recompute from 4 pair "
                      "averages/row; both corners, both metrics "
                      "<=500uV; producer summary not trusted"}


# --------------------------------------------------------------- fake scenario
def _rows(d_by_corner):
    rows = []
    for corner, ds in d_by_corner.items():
        for seed, d in zip(SEEDS, ds):
            rows.append({"corner": corner, "seed": seed,
                         "pair_avg_uv": [d - 3.0, d - 1.0, d + 1.0,
                                         d + 3.0]})
    return rows


CONTROL_D = {
    "ff125": [-180, -160, -140, -120, -110, -100, -90, -80, -70, -60,
              -50],
    "ffm40": [60, 80, 90, 100, 110, 120, 130, 140, 150, 160, 180],
}
HOT_FAIL_D = {  # synthetic fake, labelled as such; hot corner fails both
    "ff125": [-629, -572, -540, -500, -470, -440, -420, -400, -380,
              -350, -300],
    "ffm40": CONTROL_D["ffm40"],
}
COLD_FAIL_D = {
    "ff125": CONTROL_D["ff125"],
    "ffm40": [300, 350, 380, 400, 420, 440, 470, 500, 540, 572, 629],
}
SCENARIOS = ("control", "hot_fail", "cold_fail", "optimistic_summary",
             "wrong_unit_result", "not_qualified_fixture")


def _provenance():
    inputs = []
    for rel in ("autonomy016/circuit/scripts/run016.py",
                "autonomy015/circuit/scripts/run015.py",
                "autonomy016/circuit/ledger.json",
                "autonomy016/circuit/results.json"):
        p = REC / rel
        inputs.append({"path": str(p), "sha256": _sha256(p)})
    return {"inputs": inputs}


def build_request(config):
    meas = config["measurement"] if "measurement" in config \
        else EXPECTED_MEASUREMENT
    req = {"name": "runner019_diag",
           "measurement": dict(meas) if isinstance(meas, dict) else meas,
           "evidence_complete": config.get("evidence_complete", True),
           "permission": copy.deepcopy(
               config.get("permission", {"disposition": "cleared"})),
           "provenance": _provenance(),
           "gate": {"max_abs": GATE_UV}}
    for key in ("permission_disposition", "permission_status",
                "requires_owner_approval", "pending_permissions",
                "reserved_gates", "owner_gates"):
        if key in config:
            req[key] = config[key]
    req.update(config.get("request_overrides") or {})
    return req


def build_fake_result(config, request, adapter_mod):
    scenario = config.get("scenario", "control")
    d = {"control": CONTROL_D, "hot_fail": HOT_FAIL_D,
         "cold_fail": COLD_FAIL_D,
         "optimistic_summary": HOT_FAIL_D,
         "wrong_unit_result": CONTROL_D,
         "not_qualified_fixture": CONTROL_D}[scenario]
    rows = _rows(d)
    checker = check_result(request, {"rc": 0, "evidence_complete": True,
                                     "permission":
                                     {"disposition": "cleared"},
                                     "measurement":
                                     dict(EXPECTED_MEASUREMENT),
                                     "pair_rows": rows})
    adapter_file = Path(adapter_mod.__file__).resolve()
    res = {"rc": 0,
           "metric_value": checker["worst_metric_uv"],
           "evidence_complete": True,
           "permission": {"disposition": "cleared"},
           "measurement": dict(EXPECTED_MEASUREMENT),
           "provenance": request["provenance"],
           "pair_rows": rows,
           "producer_summary": {
               "verdict": "PASS" if checker["passed"] else "FAIL",
               "per_corner": {
                   c: {"absmean_plus_3sigma_uv":
                       s["absmean_plus_3sigma_uv"],
                       "max_abs_uv": s["max_abs_uv"]}
                   for c, s in checker["per_corner"].items()}},
           "verifier": {"method": "runner019 independent checker",
                        "level": "independent", "passed": True,
                        "module_path": str(Path(__file__).resolve()),
                        "module_sha256": _sha256(Path(__file__))},
           "synthetic_fake": True}
    if scenario == "optimistic_summary":
        res["producer_summary"] = {
            "verdict": "PASS",
            "per_corner": {"ff125": {"absmean_plus_3sigma_uv": 480.0,
                                     "max_abs_uv": 490.0},
                           "ffm40": {"absmean_plus_3sigma_uv": 481.94,
                                     "max_abs_uv": 330.96}}}
        res["metric_value"] = 490.0
    elif scenario == "wrong_unit_result":
        res["measurement"] = {"id": "D_pair_mean", "unit": "mV"}
    elif scenario == "not_qualified_fixture":
        del res["verifier"]
        res["fixture_pass"] = True
    res.update(config.get("result_overrides") or {})
    return res


# ------------------------------------------------------------------- replay
def run_replay(replay_mod, config, request):
    permission = request.get("permission")
    evidence = config.get("evidence_complete", True)
    claim = config.get("summary_claim")
    if claim == "optimistic":
        claim = {"verdict": "PASS",
                 "per_corner": {"ff125":
                                {"absmean_plus_3sigma_uv": 480.0,
                                 "max_abs_uv": 490.0}}}
    elif claim == "honest":
        claim = {"verdict": "FAIL"}
    fn = getattr(replay_mod, "replay_frozen", None)
    if fn is not None:
        params = inspect.signature(fn).parameters
        kw = {}
        if "permission" in params:
            kw["permission"] = permission
        if "evidence_complete" in params:
            kw["evidence_complete"] = evidence
        if claim is not None and "summary_claim" in params:
            kw["summary_claim"] = claim
        return fn(**kw)
    led, res, decks, logs = replay_mod.load_frozen()
    return replay_mod.replay(led, res, decks, logs,
                             summary_claim=claim, permission=permission,
                             evidence_complete=evidence)


# --------------------------------------------------------------------- runner
def run_offline(config=None):
    """Offline end-to-end: replay -> controller -> adapter -> counting
    fake -> independent checker.  Returns report dict; refusals are
    reported, not raised (except programming errors)."""
    config = dict(config or {})
    report = {"runner": "gf180_runner019", "mode": "offline",
              "entry_point": ENTRY_POINT, "real_sims_spent": 0,
              "fake_calls": 0, "qualified": False, "adopted": False,
              "fallback_018": False}
    # 1. Live refusal, before anything loads or launches.
    live_env = [k for k in LIVE_ENV
                if str(os.environ.get(k, "")).lower()
                in ("1", "true", "yes")]
    if config.get("live") or live_env:
        report.update({"verdict": "REFUSED_LIVE",
                       "errors": ["live execution refused: offline "
                                  "only, counting fake only"
                                  + (f" (env {live_env})"
                                     if live_env else "")]})
        return report
    if config.get("scenario", "control") not in SCENARIOS:
        report.update({"verdict": "REFUSED_SCENARIO",
                       "errors": [f"unknown scenario "
                                  f"{config.get('scenario')!r}; "
                                  f"known: {SCENARIOS}"]})
        return report
    # 2. Modules by path (019; explicit 018 fallback only).
    try:
        mods, identity, fallback = load_modules(
            allow_fallback_018=bool(config.get("allow_fallback_018")))
    except RunnerRefusal as exc:
        report.update({"verdict": exc.status, "errors": exc.reasons})
        return report
    report["modules"] = identity
    report["fallback_018"] = fallback
    replay_mod, adapter_mod, controller_mod = (mods["replay"],
                                               mods["adapter"],
                                               mods["controller"])
    request = build_request(config)
    # 3. Runner-layer identity/permission pre-validation (0 fake calls).
    pre = []
    if request.get("measurement") != EXPECTED_MEASUREMENT:
        pre.append(f"measurement identity "
                   f"{request.get('measurement')!r} != expected "
                   f"{EXPECTED_MEASUREMENT!r} (refused before launch)")
    pre += _permission_errors(request, "request")
    if request.get("evidence_complete") is not True:
        pre.append("evidence_complete is not literal True")
    if pre:
        report.update({"verdict": "REFUSED_PREVALIDATION",
                       "errors": pre})
        return report
    # 4. Frozen replay: initial observation + summary-claim check.
    replay_rep = run_replay(replay_mod, config, request)
    report["replay"] = {k: replay_rep.get(k) for k in
                        ("level", "verdict", "qualified", "per_corner",
                         "errors")}
    if replay_rep.get("verdict") == "REJECTED":
        report.update({"verdict": "REFUSED_REPLAY_REJECTED",
                       "errors": replay_rep.get("errors") or []})
        return report
    hot = (replay_rep.get("per_corner") or {}).get("ff125") or {}
    initial_metric = hot.get("absmean_plus_3sigma_uv", 714.79)
    initial = {"status": "FAIL", "metric_value": initial_metric,
               "defects": [f"ff125 metric {initial_metric}uV exceeds "
                           f"500uV gate (frozen replay FAIL retained)"],
               "evidence_complete": True, "permissions_cleared": True,
               "permission_status": "CLEARED"}
    # 5. Adapter + counting fake (simulator invocation replacement).
    gate_blocked = config.get("gate", "cleared") != "cleared"
    fake_result = build_fake_result(config, request, adapter_mod)
    outcomes = config.get("fake_outcomes") or [copy.deepcopy(fake_result),
                                               copy.deepcopy(fake_result)]
    fake = adapter_mod.CountingFakeLauncher(outcomes)

    def adapter_gate():
        return "explicit block" if gate_blocked else "cleared"

    def controller_gate():
        # Controller semantics (018/019): list/str = blocked, None clear.
        return ["explicit block"] if gate_blocked else None

    def independent_verifier(req=None, result=None, *args, **kwargs):
        # Adapter-injected independent verifier (019 interface): the
        # runner's own checker, not a producer boolean.
        if isinstance(req, dict) and result is None \
                and "pair_rows" in req:
            req, result = request, req
        verdict = check_result(req or request, result or {})
        return {"passed": verdict["passed"], "method": verdict["method"],
                "level": "independent", "errors": verdict["errors"]}

    tmpdir = None
    checkpoint = config.get("checkpoint_path")
    adapter_state = config.get("adapter_state_path")
    if not checkpoint or not adapter_state:
        tmpdir = tempfile.mkdtemp(prefix="runner019_")
        checkpoint = checkpoint or str(Path(tmpdir) / "ckpt.json")
        adapter_state = adapter_state or str(
            Path(tmpdir) / "adapter_state.json")
    report["checkpoint_path"] = checkpoint
    report["adapter_state_path"] = adapter_state

    adapter_cls = adapter_mod.GF180Adapter
    aparams = inspect.signature(adapter_cls.__init__).parameters
    akw = {}
    if "max_launches" in aparams:
        akw["max_launches"] = int(config.get("max_launches", 12))
    if "gate_checker" in aparams:
        akw["gate_checker"] = adapter_gate
    if "state_path" in aparams:
        akw["state_path"] = adapter_state
    if "independent_verifier" in aparams:
        akw["independent_verifier"] = independent_verifier
    if "test_mode" in aparams:
        akw["test_mode"] = True
    try:
        adapter = adapter_cls(fake, **akw)
    except Exception as exc:
        report.update({"verdict": "REFUSED_ADAPTER_STATE",
                       "errors": [f"{type(exc).__name__}: {exc}"],
                       "fake_calls": fake.calls})
        return report

    # 6. Controller + independent verifier.
    checker_box = {}

    def verifier(obs):
        result = obs.get("result") if isinstance(obs, dict) else None
        verdict = check_result(request, result or {})
        qual = (obs.get("adapter") or {}).get("qualification") \
            if isinstance(obs, dict) else None
        passed = verdict["passed"]
        detail = "; ".join(verdict["errors"])
        if isinstance(qual, dict) \
                and qual.get("status") == "NOT_QUALIFIED":
            passed = False
            detail = (detail + "; adapter NOT_QUALIFIED cannot pass") \
                .strip("; ")
        checker_box["last"] = verdict
        return {"passed": bool(passed), "method": verdict["method"],
                "detail": detail}

    goal = {"metric": "worst_corner_both_metrics_uv", "direction": "le",
            "threshold": GATE_UV}
    strategies = [{"name": n, "params": {}, "cost_sims": 1}
                  for n in ("diag_A", "diag_B")]
    refusal_exc = getattr(adapter_mod, "AdapterRefusal", Exception)

    def experiment(strategy):
        try:
            if hasattr(adapter, "as_experiment_fn"):
                obs = adapter.as_experiment_fn(request)(strategy)
            else:
                obs = adapter.launch(request)
        except refusal_exc as exc:
            # Refused before the launch boundary: no launch, no charge.
            return {"status": "BLOCKED", "metric_value": initial_metric,
                    "cost_sims": 0,
                    "defects": [f"adapter refusal: {exc}"],
                    "evidence_complete": True,
                    "permissions_cleared": False,
                    "permission_status": "BLOCKED"}
        result = obs.get("result") or {}
        verdict = check_result(request, result)
        checker_box["last"] = verdict
        defects = list(verdict["errors"])
        qual = (obs.get("adapter") or {}).get("qualification")
        if isinstance(qual, dict) \
                and qual.get("status") == "NOT_QUALIFIED":
            defects.append("adapter qualification NOT_QUALIFIED "
                           "(fixture/producer evidence cannot pass)")
        metric = verdict["worst_metric_uv"]
        return {"status": "OK" if result.get("rc") == 0
                and metric is not None else "FAIL",
                "metric_value": metric if metric is not None
                else initial_metric,
                "cost_sims": 1, "defects": defects, "missing": [],
                "evidence_complete": True,
                "permissions_cleared": not _permission_errors(
                    result, "result"),
                "permission_status": "CLEARED"
                if not _permission_errors(result, "result")
                else "BLOCKED",
                "result": result, "checker": verdict,
                "adapter": obs.get("adapter")}

    ctl_cls = controller_mod.RecoveryController
    if config.get("resume") and Path(checkpoint).is_file():
        rparams = inspect.signature(ctl_cls.resume).parameters
        rkw = {}
        if "verifier" in rparams:
            rkw["verifier"] = verifier
        if "gate_checker" in rparams:
            rkw["gate_checker"] = controller_gate
        try:
            ctl = ctl_cls.resume(checkpoint, **rkw)
        except Exception as exc:
            report.update({"verdict": "REFUSED_RESUME",
                           "errors": [f"{type(exc).__name__}: {exc}"],
                           "fake_calls": fake.calls})
            return report
        rep = ctl.run(None, experiment)
    else:
        cparams = inspect.signature(ctl_cls.__init__).parameters
        ckw = {"strategies": strategies, "max_sims": 4,
               "verifier": verifier, "checkpoint_path": checkpoint,
               "gate_checker": controller_gate}
        ckw = {k: v for k, v in ckw.items() if k in cparams}
        ctl = ctl_cls(goal, **ckw)
        rep = ctl.run(initial, experiment)

    report.update({
        "controller_status": rep.get("status"),
        "controller_reason": rep.get("reason"),
        "sims_spent_controller_ledger": rep.get("sims_spent"),
        "fake_calls": fake.calls,
        "adapter_spent": getattr(adapter, "spent", None),
        "checker": checker_box.get("last"),
        "goal": goal,
    })
    if rep.get("status") == "VERIFIED_PASS" \
            and checker_box.get("last", {}).get("passed"):
        report["verdict"] = "OFFLINE_FAKE_CONTROL_PASS"
        report["errors"] = []
    elif rep.get("status") in ("VERIFIED_PASS", "UNVERIFIED_PASS"):
        # Defence in depth: a controller pass the checker did not
        # confirm is never reported as a runner pass.
        report["verdict"] = "REJECTED_UNCONFIRMED_PASS"
        report["errors"] = ["controller pass not confirmed by "
                            "independent checker; rejected at runner"]
    else:
        report["verdict"] = rep.get("status")
        report["errors"] = (checker_box.get("last") or {}).get(
            "errors", [])
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Mission019 offline GF180 runner (counting fake "
                    "only; live refused)")
    ap.add_argument("--offline", action="store_true",
                    help="offline mode (the only mode)")
    ap.add_argument("--live", action="store_true",
                    help="refused: live execution unavailable")
    ap.add_argument("--scenario", default="control", choices=SCENARIOS)
    ap.add_argument("--permission", default="cleared",
                    help="cleared|pending|blocked|unknown|missing")
    ap.add_argument("--gate", default="cleared",
                    choices=("cleared", "blocked"))
    ap.add_argument("--unit", default="uV")
    ap.add_argument("--measurement-id", default="D_pair_mean")
    ap.add_argument("--summary-claim", default=None,
                    choices=("honest", "optimistic"))
    ap.add_argument("--checkpoint", default=None)
    ap.add_argument("--adapter-state", default=None)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--allow-fallback-018", action="store_true",
                    help="explicitly use mission018 modules if "
                         "mission019 modules are missing (reported)")
    ap.add_argument("--max-launches", type=int, default=12)
    args = ap.parse_args(argv)
    config = {"live": args.live, "scenario": args.scenario,
              "gate": args.gate,
              "measurement": {"id": args.measurement_id,
                              "unit": args.unit},
              "summary_claim": args.summary_claim,
              "checkpoint_path": args.checkpoint,
              "adapter_state_path": args.adapter_state,
              "resume": args.resume,
              "allow_fallback_018": args.allow_fallback_018,
              "max_launches": args.max_launches}
    if args.permission == "missing":
        config["permission"] = {}
    else:
        config["permission"] = {"disposition": args.permission}
    report = run_offline(config)
    print(json.dumps(report, indent=1, default=str))
    if report["verdict"] == "OFFLINE_FAKE_CONTROL_PASS":
        return 0
    if str(report["verdict"]).startswith(("REFUSED", "BLOCKED",
                                          "REJECTED", "ESCALATED")):
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
