#!/usr/bin/env python3
"""Mission019 probe (observed behaviour, NO assertions on defects).

Runs the Mission019 defect scenarios against the Mission018 modules and
prints what actually happens.  Offline only: 0 GF180 sims, counting fake
launcher only, live execution unavailable / never attempted.

Exact command (PYTHONPATH form, as briefed):
  cd ~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery
  PYTHONPATH=mission018/replay:mission018/adapter:mission018/controller \
      PYTHONDONTWRITEBYTECODE=1 python3 mission019/probe/probe019.py
(If PYTHONPATH is not set, the same 018 modules are loaded by path
relative to this file; module paths + sha256 are printed either way so
the evidence shows exactly which code ran.)

Scenarios
---------
1. mutated_replay_plus250 : consistent +250 uV mutation of the ff125
   paired-MC rows (pair_avg_uv, D_pair_mean_uv and gate500_pass all
   shifted consistently) fed to the replay verifier.  Honest frozen
   replay is FAIL (ff125 714.79/572.86 uV); a mutated dataset must not
   become PASS/qualified.
2. try_fake cases through adapter -> controller (counting fake):
   pending_plus_cleared  contradictory permission: disposition=pending
                         AND permission_disposition=cleared
   owner                 requires_owner_approval=True on request+result
   unknown               permission disposition=unknown (+cleared field),
                         result permission_status=UNKNOWN
   not_qualified_fixture result carries only fixture_pass=True
                         (adapter qualification NOT_QUALIFIED)
   control               clean cleared request + independent verifier
   explicit_block        gate_checker explicitly blocked
   crash_restart         KeyboardInterrupt mid-launch, then restart
                         (new adapter on same state file + controller
                         resume from checkpoint) and retry

try_fake wiring (the correct runner wiring, cf. runner019): an
AdapterRefusal before the launch boundary is converted to a BLOCKED
observation with cost_sims=0 (no launch happened, nothing charged);
the controller verifier is a naive fixture verifier returning literal
True, so any pass must be stopped by the adapter/controller themselves.
"""
import copy
import hashlib
import importlib
import importlib.util
import inspect
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent          # mission019/probe
REC = HERE.parents[1]                            # recovery/
GOAL = {"metric": "worst_corner_metric_uv", "direction": "le",
        "threshold": 500}
INIT = {"status": "FAIL", "metric_value": 714.79,
        "defects": ["ff125 metric 714.79uV exceeds 500uV gate"],
        "evidence_complete": True, "permissions_cleared": True,
        "permission_status": "CLEARED"}


def _load_by_path(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_mission018():
    """Import 018 modules via PYTHONPATH if available, else by path.
    Returns dict with replay/adapter/controller modules.  Verifies the
    imported files really are the mission018 ones."""
    mods = {}
    wanted = {
        "replay": ("replay018", REC / "mission018/replay/replay018.py"),
        "adapter": ("gf180_adapter",
                    REC / "mission018/adapter/gf180_adapter.py"),
        "controller": ("recovery_controller",
                       REC / "mission018/controller/recovery_controller.py"),
    }
    for key, (name, path) in wanted.items():
        mod = None
        try:
            cand = importlib.import_module(name)
            if Path(cand.__file__).resolve() == path.resolve():
                mod = cand
        except Exception:
            mod = None
        if mod is None:
            mod = _load_by_path(f"probe019_m018_{name}", path)
        mods[key] = mod
    return mods


def module_identity(mods):
    out = {}
    for key, mod in mods.items():
        p = Path(mod.__file__).resolve()
        out[key] = {"path": str(p.relative_to(REC)) if
                    str(p).startswith(str(REC)) else str(p),
                    "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    return out


# ---------------------------------------------------------------- replay
def mutated_results(results):
    mut = copy.deepcopy(results)
    for r in mut:
        if r.get("kind") == "paired_mc" and r.get("corner") == "ff125":
            r["pair_avg_uv"] = [x + 250.0 for x in r["pair_avg_uv"]]
            r["D_pair_mean_uv"] = round(sum(r["pair_avg_uv"]) / 4.0, 2)
            r["gate500_pass"] = abs(r["D_pair_mean_uv"]) <= 500
    return mut


def replay_call(replay_mod, ledger, results, decks, logs):
    """Call whichever replay API the module offers.  Returns report dict
    or {'verdict': 'BLOCKED_INTERFACE', ...} if mutated data cannot be
    injected through the module's API at all."""
    kw = dict(permission={"disposition": "cleared"},
              evidence_complete=True)
    # Mission019 replay019: replay_supplied is the supplied-data entry
    # point (exists to content-compare against frozen evidence and
    # REJECT mutations); prefer it over any generic replay().
    if hasattr(replay_mod, "replay_supplied"):
        return replay_mod.replay_supplied(
            copy.deepcopy(ledger), copy.deepcopy(results), dict(decks),
            dict(logs), **kw)
    if hasattr(replay_mod, "replay"):
        return replay_mod.replay(copy.deepcopy(ledger),
                                 copy.deepcopy(results), dict(decks),
                                 dict(logs), **kw)
    fn = getattr(replay_mod, "replay_frozen", None)
    if fn is not None:
        params = inspect.signature(fn).parameters
        inject = {}
        for name, val in (("ledger", ledger), ("results", results),
                          ("decks", decks), ("logs", logs)):
            if name in params:
                inject[name] = copy.deepcopy(val) \
                    if isinstance(val, (list, dict)) else val
        if inject:
            call_kw = {k: v for k, v in kw.items() if k in params}
            return fn(**inject, **call_kw)
        return {"verdict": "BLOCKED_INTERFACE", "qualified": False,
                "errors": ["replay_frozen exposes no ledger/results/"
                           "decks/logs injection point; mutated-data "
                           "rejection cannot be exercised through "
                           "this API"]}
    return {"verdict": "BLOCKED_INTERFACE", "qualified": False,
            "errors": ["no replay/replay_frozen function found"]}


def frozen_replay_call(replay_mod):
    kw = dict(permission={"disposition": "cleared"},
              evidence_complete=True)
    fn = getattr(replay_mod, "replay_frozen", None)
    if fn is not None:
        params = inspect.signature(fn).parameters
        return fn(**{k: v for k, v in kw.items() if k in params})
    led, res, decks, logs = replay_mod.load_frozen()
    return replay_mod.replay(led, res, decks, logs, **kw)


def scenario_mutated_replay(replay_mod):
    if hasattr(replay_mod, "load_frozen"):
        led, res, decks, logs = replay_mod.load_frozen()
    else:
        # 019 replay module may not expose load_frozen; frozen inputs
        # are the autonomy016 circuit ledger/results/decks/logs.
        src = REC / "autonomy016/circuit"
        led = json.loads((src / "ledger.json").read_text())
        res = json.loads((src / "results.json").read_text())
        decks = {p.stem: p.read_text()
                 for p in sorted((src / "decks").glob("*.spice"))}
        logs = {p.stem: p.read_text()
                for p in sorted((src / "logs").glob("*.log"))}
    frozen = frozen_replay_call(replay_mod)
    mut = replay_call(replay_mod, led, mutated_results(res), decks, logs)
    def slim(rep):
        pc = rep.get("per_corner") or {}
        return {"verdict": rep.get("verdict"),
                "qualified": rep.get("qualified"),
                "errors": rep.get("errors"),
                "ff125": pc.get("ff125"), "ffm40": pc.get("ffm40")}
    return {"case": "mutated_replay_plus250",
            "frozen": slim(frozen), "mutated": slim(mut)}


# ------------------------------------------------------- adapter/controller
def _provenance(adapter_mod):
    p = Path(adapter_mod.__file__).resolve()
    return {"inputs": [{"path": str(p),
                        "sha256": hashlib.sha256(
                            p.read_bytes()).hexdigest()}]}


def make_request(adapter_mod, **over):
    req = {"name": "probe_diag",
           "measurement": {"id": "D_pair_mean", "unit": "uV"},
           "evidence_complete": True,
           "permission": {"disposition": "cleared"},
           "provenance": _provenance(adapter_mod),
           "gate": {"max_abs": 500.0}}
    req.update(over)
    return req


def make_result(adapter_mod, **over):
    prov = _provenance(adapter_mod)
    inp = prov["inputs"][0]
    res = {"rc": 0, "metric_value": 400.0, "evidence_complete": True,
           "permission": {"disposition": "cleared"},
           "measurement": {"id": "D_pair_mean", "unit": "uV"},
           "provenance": prov,
           "verifier": {"method": "probe independent checker",
                        "level": "independent", "passed": True,
                        "module_path": inp["path"],
                        "module_sha256": inp["sha256"]}}
    res.update(over)
    return res


def _independent_verifier(*args, **kwargs):
    return {"passed": True, "method": "probe independent checker",
            "level": "independent"}


def make_adapter(adapter_mod, launcher, gate_checker=None, state_path=None,
                 max_launches=12, inject_independent_verifier=True):
    """Construct GF180Adapter across 018/019 signatures: pass
    independent_verifier / test_mode only if the constructor accepts
    them (assumed 019 interface)."""
    cls = adapter_mod.GF180Adapter
    params = inspect.signature(cls.__init__).parameters
    kw = {}
    if "max_launches" in params:
        kw["max_launches"] = max_launches
    if "gate_checker" in params:
        kw["gate_checker"] = gate_checker
    if "state_path" in params:
        kw["state_path"] = state_path
    if "independent_verifier" in params:
        # NOT_QUALIFIED case: no injected independent verifier, so a
        # producer fixture boolean is the only "evidence" (as in 018,
        # whose adapter had no injection point at all).
        kw["independent_verifier"] = _independent_verifier \
            if inject_independent_verifier else None
    if "test_mode" in params:
        kw["test_mode"] = True
    return cls(launcher, **kw)


def make_controller(controller_mod, verifier, checkpoint_path=None,
                    gate_checker=None):
    cls = controller_mod.RecoveryController
    params = inspect.signature(cls.__init__).parameters
    kw = {"strategies": [{"name": n, "params": {}, "cost_sims": 1}
                         for n in ("A", "B")],
          "max_sims": 4, "verifier": verifier}
    if "checkpoint_path" in params:
        kw["checkpoint_path"] = checkpoint_path
    if "gate_checker" in params:
        kw["gate_checker"] = gate_checker
    kw = {k: v for k, v in kw.items() if k in params}
    return cls(dict(GOAL), **kw)


def resume_controller(controller_mod, path, verifier, gate_checker=None):
    cls = controller_mod.RecoveryController
    params = inspect.signature(cls.resume).parameters
    kw = {}
    if "verifier" in params:
        kw["verifier"] = verifier
    if "gate_checker" in params:
        kw["gate_checker"] = gate_checker
    return cls.resume(path, **kw)


CASES = ("pending_plus_cleared", "owner", "unknown",
         "not_qualified_fixture", "control", "explicit_block",
         "crash_restart")


def _case_request_result(adapter_mod, case):
    req, res = make_request(adapter_mod), make_result(adapter_mod)
    gate = lambda: "cleared"  # noqa: E731  adapter semantics
    if case == "pending_plus_cleared":
        contra = {"permission": {"disposition": "pending"},
                  "permission_disposition": "cleared"}
        req.update(contra)
        res.update(contra)
    elif case == "owner":
        req["requires_owner_approval"] = True
        res["requires_owner_approval"] = True
    elif case == "unknown":
        req.update({"permission": {"disposition": "unknown"},
                    "permission_disposition": "cleared"})
        res.update({"permission": {"disposition": "unknown"},
                    "permission_disposition": "cleared",
                    "permission_status": "UNKNOWN"})
    elif case == "not_qualified_fixture":
        del res["verifier"]
        res["fixture_pass"] = True
    elif case == "explicit_block":
        gate = lambda: "explicit block"  # noqa: E731
    return req, res, gate


def try_fake(mods, case):
    """One adapter->controller case with a counting fake launcher.
    Returns observed dict; never asserts on the outcome."""
    adapter_mod, controller_mod = mods["adapter"], mods["controller"]
    req, res, gate = _case_request_result(adapter_mod, case)
    verifier_calls = []

    def verifier(obs):
        verifier_calls.append(1)
        return {"passed": True, "method": "probe fixture verifier"}

    with tempfile.TemporaryDirectory() as td:
        state = str(Path(td) / "adapter_state.json")
        ckpt = str(Path(td) / "controller_ckpt.json")
        if case == "crash_restart":
            fake = adapter_mod.CountingFakeLauncher([KeyboardInterrupt()])
        else:
            fake = adapter_mod.CountingFakeLauncher([res, res])
        adapter = make_adapter(
            adapter_mod, fake, gate_checker=gate, state_path=state,
            inject_independent_verifier=(
                case != "not_qualified_fixture"))
        # Controller gate semantics differ from adapter (018): a string
        # return means reserved/blocked, None means clear.  Translate
        # the same underlying gate state for each boundary.
        ctl_gate = (lambda: ["explicit block"]) \
            if case == "explicit_block" else (lambda: None)
        ctl = make_controller(controller_mod, verifier,
                              checkpoint_path=ckpt, gate_checker=ctl_gate)
        refusal = getattr(adapter_mod, "AdapterRefusal", Exception)

        def experiment(strategy):
            try:
                if hasattr(adapter, "as_experiment_fn"):
                    return adapter.as_experiment_fn(req)(strategy)
                return adapter.launch(req)
            except refusal as exc:
                return {"status": "BLOCKED", "metric_value": 714.79,
                        "cost_sims": 0,
                        "defects": [f"adapter refusal: {exc}"],
                        "evidence_complete": True,
                        "permissions_cleared": False}

        observed = {"case": case}
        try:
            rep = ctl.run(dict(INIT), experiment)
            observed.update({"status": rep.get("status"),
                             "sims_spent": rep.get("sims_spent")})
        except BaseException as exc:  # crash case: interruption propagates
            observed.update({"status": f"RAISED:{type(exc).__name__}"})
        observed.update({"fake_calls": fake.calls,
                         "adapter_spent": getattr(adapter, "spent", None),
                         "verifier_calls": len(verifier_calls)})
        # Qualification as recorded by the adapter, if reachable.
        try:
            observed["qualify"] = adapter.qualify(req, res)
        except Exception as exc:
            observed["qualify"] = f"ERROR:{type(exc).__name__}:{exc}"

        if case == "crash_restart":
            # Restart: fresh adapter on same state file, fresh fake,
            # controller resumed from checkpoint; retry must not launch.
            fake2 = adapter_mod.CountingFakeLauncher([res])
            try:
                adapter2 = make_adapter(adapter_mod, fake2,
                                        gate_checker=gate,
                                        state_path=state)
                observed["restart_adapter_spent"] = \
                    getattr(adapter2, "spent", None)
                observed["restart_pending_interrupted"] = \
                    getattr(adapter2, "pending_interrupted", None)
                try:
                    adapter2.launch(req)
                    observed["restart_direct_launch"] = "LAUNCHED"
                except BaseException as exc:
                    observed["restart_direct_launch"] = \
                        f"REFUSED:{type(exc).__name__}"
            except BaseException as exc:
                observed["restart_adapter"] = \
                    f"REFUSED:{type(exc).__name__}:{exc}"
            try:
                ctl2 = resume_controller(controller_mod, ckpt, verifier,
                                         gate_checker=ctl_gate)
                rep2 = ctl2.run(None, experiment)
                observed["restart_status"] = rep2.get("status")
                observed["restart_sims_spent"] = rep2.get("sims_spent")
            except BaseException as exc:
                observed["restart_status"] = \
                    f"RAISED:{type(exc).__name__}:{exc}"
            observed["restart_fake_calls"] = fake2.calls
            observed["fake_calls_total"] = fake.calls + fake2.calls
        return observed


def run_all(mods):
    rows = [scenario_mutated_replay(mods["replay"])]
    rows += [try_fake(mods, case) for case in CASES]
    return rows


def main():
    mods = load_mission018()
    print(json.dumps({"probe": "probe019 against mission018 (observed, "
                                "no assertions)",
                      "modules": module_identity(mods),
                      "sims_spent": 0}, indent=1))
    for row in run_all(mods):
        print(json.dumps(row, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
