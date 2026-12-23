# Mission019 runner integration + probe019 (worker C)

Offline only. **0 GF180 sims.** Live execution is unavailable and refused
(`--live` and `GF180_RUNNER_LIVE`/`MISSION019_LIVE`/`LIVE_SIM` env vars are
hard refusals, exit 2, 0 fake calls). The only simulator invocation is the
adapter's `CountingFakeLauncher`. A runner pass is labelled
`OFFLINE_FAKE_CONTROL_PASS` with `qualified=false, adopted=false,
real_sims_spent=0` — a wiring control, never GF180 qualification.

## Actual GF180 runner entry point found

- `autonomy016/circuit/scripts/run016.py` — the paired-seed MC runner that
  produced the frozen evidence. It imports
  `autonomy015/circuit/scripts/run015.py` as `R` and calls `R.chop_run` →
  `R.run_deck` → subprocess ngspice directly. No controller, no adapter, no
  permission/gate boundary.
- Same direct-ngspice pattern: `mission016/mc/scripts/run_mc016.py`,
  `mission013/014/015/016 chopper/scripts/run0*.py`.
- `mission017/controller/run_real_path.py` — controller → autonomy014
  `ngspice_adapter.run_deck`, but an RC known-answer deck, not the GF180
  chopper, and no GF180 adapter boundary.
- **No pre-existing runner → controller → adapter → independent-checker
  entry exists for the GF180 chopper.** `gf180_runner019.py` is that wiring;
  it replaces only the simulator invocation with the counting fake.

## Wiring and interfaces

```
gf180_runner019.py (CLI / run_offline)
  -> mission019/replay/replay019.py            replay_frozen(permission=…,
                                                evidence_complete=True)
  -> mission019/controller/recovery_controller.py
                                                RecoveryController(goal,
                                                strategies, max_sims,
                                                verifier, checkpoint_path),
                                                .resume(path, …)
  -> mission019/adapter/gf180_adapter.py       GF180Adapter(launcher,
                                                max_launches, gate_checker,
                                                state_path,
                                                independent_verifier=…,
                                                test_mode=True),
                                                CountingFakeLauncher,
                                                AdapterRefusal
  -> independent checker (in gf180_runner019)  recomputes D from the four
                                                pair averages per row itself
```

Modules are imported by path. If a mission019 module is missing the runner
refuses `BLOCKED_MISSING_MODULES` with the exact missing path(s), 0 fake
calls — unless `--allow-fallback-018` / `allow_fallback_018=True` is passed
explicitly, in which case mission018 modules are used and the report says
`fallback_018: true`. No silent fallback. Constructor/replay kwargs are
passed by signature introspection, so the runner adapts to the assumed 019
interfaces above (verified against the landed 019 modules: no fallback).

Fail-closed at the runner layer: measurement identity exactly
`{id: D_pair_mean, unit: uV}`; permission single-source `cleared`
(pending/blocked/unknown/missing/contradictory/`requires_owner_approval`
refuse, 0 fake calls); gate blocked → controller owner-gate stop, 0 fake
calls, persists across resume even if the gate later clears; optimistic
summary claim → replay `REJECTED`, 0 fake calls; optimistic producer
summary in a result → checker rejects (charged, never pass); both corners
(ff125 and ff-40/ffm40), both metrics (`|mean|+3sigma <= 500uV` and
`max|D| <= 500uV`), seeds 101–111 each, recomputed from pair averages — the
controller metric is the worst of the four numbers; adapter
`NOT_QUALIFIED` can never become a runner/controller pass. An interruption
(KeyboardInterrupt) propagates after being counted/checkpointed; resume is
blocked with 0 new fake calls.

Exit codes (CLI): `0` offline fake control pass, `1` honest fail/not-pass
(e.g. hot corner retained), `2` refusal/blocked/rejected.

## Exact commands

```sh
cd ~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery

# Runner: offline fake control (exit 0), hot fail retained (exit 1),
# live refused (exit 2), gate/permission/identity refusals (exit 2)
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --scenario control
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --scenario hot_fail
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --scenario cold_fail
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --scenario optimistic_summary
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --live
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --gate blocked
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --permission pending
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --unit mV
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --summary-claim optimistic
# Restart persistence: same checkpoint/state paths, then --resume
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --gate blocked \
    --checkpoint /tmp/runner019_ckpt.json --adapter-state /tmp/runner019_adapter.json
PYTHONDONTWRITEBYTECODE=1 python3 mission019/runner/gf180_runner019.py --offline --resume \
    --checkpoint /tmp/runner019_ckpt.json --adapter-state /tmp/runner019_adapter.json

# Integration tests (14 tests)
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mission019/runner -p 'test_runner019.py' -v

# Probe against mission018 (observed defects, no assertions) via PYTHONPATH
PYTHONPATH=mission018/replay:mission018/adapter:mission018/controller \
    PYTHONDONTWRITEBYTECODE=1 python3 mission019/probe/probe019.py

# Same scenarios against mission019 with assertions
# (exit 2 BLOCKED with exact paths if a 019 module is missing)
PYTHONDONTWRITEBYTECODE=1 python3 mission019/probe/probe019_fixed.py
```

## Files and evidence

- `runner/gf180_runner019.py` — runner + independent checker.
- `runner/test_runner019.py` — 14 unittest integration tests;
  `runner/test_runner019_evidence.log` — last run (14/14 OK, 019 modules,
  no fallback).
- `probe/probe019.py` — defect scenarios vs mission018 (observed);
  `probe/probe019_018_evidence.log` — mutated +250uV replay
  PASS/qualified, pending+cleared / owner / unknown / NOT_QUALIFIED all
  `VERIFIED_PASS` with 1 fake call; explicit block and crash-restart
  already blocked in 018.
- `probe/probe019_fixed.py` — same scenarios vs mission019 with assertions;
  `probe/probe019_fixed_evidence.log` — 9/9 assertions PASS (mutated
  REJECTED, contradictory/owner/unknown refused 0 calls, NOT_QUALIFIED
  never VERIFIED_PASS, control still passes, crash restart blocked).

Note on the NOT_QUALIFIED probe case: it runs without an injected
independent verifier (as in 018, whose adapter had no injection point), so
the producer fixture boolean is the only evidence. With a genuine injected
independent verifier (the runner's pair-average checker) qualification
comes from that checker, not the fixture boolean.
