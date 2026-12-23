# TEST_MAPPING — Mission 020 regression map (offline, 0 sims)

Recount (2026-12-23, `def test_` count per file, cross-checked against
Mission 017/018/019 checkpoints): the named regression set is **140 tests =
Mission 019: 60 + Mission 018 controller: 29 + Mission 017 controller: 51**.
All paths relative to `recovery/`. Frozen files are never edited; reruns use
`PYTHONDONTWRITEBYTECODE=1` so no `__pycache__` is written into frozen
directories, and run from `recovery/` unless stated. Child C did not rerun
the 140 (it ran only its own `test_feasibility020.py`); this map is how the
Mission 020 coordinator reruns them. A rerun pass is fixture/offline scope
only — it qualifies no circuit and retires no blocker.

## The 140

### Mission 019 — 60 (controller 7 + adapter 19 + runner 14 + replay 13 + extractor 7)

| Count | Suite (where it lives) | Module under test | Rerun in 020 |
|---:|---|---|---|
| 7 | `mission019/controller/test_recovery_controller019.py` | `mission019/controller/recovery_controller.py` | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission019/controller python3 -m unittest test_recovery_controller019 -v` |
| 16 | `mission019/adapter/test_gf180_adapter019.py` | `mission019/adapter/gf180_adapter.py` (+ frozen 018 fixtures via `test_gf180_adapter` import) | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission019/adapter:mission018/adapter:mission019/controller python3 -m unittest test_gf180_adapter019 -v` |
| 3 | `mission019/adapter/test_integration019.py` | adapter + controller wiring | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission019/adapter:mission018/adapter:mission019/controller python3 -m unittest test_integration019 -v` |
| 14 | `mission019/runner/test_runner019.py` | `mission019/runner/gf180_runner019.py` (counting fake only; live refused) | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mission019/runner -p 'test_runner019.py' -v` (per `mission019/runner/README.md`) |
| 13 | `mission019/replay/test_replay019.py` | `mission019/replay/replay019.py` vs `mission019/replay/frozen_manifest.json` | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission019/replay python3 -m unittest test_replay019 -v` |
| 7 | `mission019/extractor/test_extractor.py` | `mission019/extractor/extractor.py` (synthetic traces only) | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission019/extractor python3 -m unittest test_extractor -v` |

Adapter subtotal 16 + 3 integration = **19**, as in the Mission 019
checkpoint. 7 + 19 + 14 + 13 + 7 = **60**.

### Mission 018 — 29 (controller suite; also the legacy suite vs newer controllers)

| Count | Suite | Rerun in 020 |
|---:|---|---|
| 29 | `mission018/controller/test_recovery_controller018.py` | Own module: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission018/controller python3 -m unittest test_recovery_controller018 -v`. Against a Mission 020 controller (the Mission 019 pattern): put the 020 controller dir **first** on `PYTHONPATH`, run from a neutral directory with `python3 -m unittest` (not direct file invocation, which would shadow the import with the frozen dir), and assert imported module path + sha256 in-process before trusting the result. |

### Mission 017 — 51 (legacy controller suite)

| Count | Suite | Rerun in 020 |
|---:|---|---|
| 51 | `mission017/controller/test_recovery_controller.py` | Own module: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission017/controller python3 -m unittest test_recovery_controller -v`. Against 018/019/020 controller: that controller's dir first on `PYTHONPATH`, neutral cwd, `python3 -m unittest`, imported path+hash asserted (Mission 018 clean-checkout and Mission 019 both did exactly this; direct file invocation silently tests the frozen 017 module instead). |

**Total: 60 + 29 + 51 = 140.** Note the 29/51 are counted once each even
though they can be run against multiple controller generations; running them
against both own and 020 modules is two executions of the same 80 cases, not
160 distinct tests.

## Additional existing suites NOT in the 140 (do not double-count)

These exist and should still rerun in 020, but they are outside the named
140 and must not be folded into that total:

| Count | Suite | Rerun |
|---:|---|---|
| 7 | `mission017/chopper/test_replay.py` (summary replay, autonomy016) | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission017/chopper python3 -m unittest test_replay -v` |
| 6 | `mission017/integration/test_integration017.py` | per `mission017/integration/REPORT.md`; records heads/capability evidence |
| 8 | `mission018/adapter/test_gf180_adapter.py` (also imported as fixtures by 019 adapter tests) | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission018/adapter:mission018/controller python3 -m unittest test_gf180_adapter -v` |
| 8 | `mission018/replay/test_replay018.py` | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission018/replay python3 -m unittest test_replay018 -v` |
| 3 | `mission018/integration/test_integration018.py` | per `mission018/integration/CLEAN_CHECKOUT.md` |
| 15 | `mission020/feasibility/test_feasibility020.py` (new in child C) | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=mission020/feasibility python3 -m unittest test_feasibility020 -v` |

## Prior probes (failing-first / scenario scripts, not unittest counts)

Probes demonstrate defects against a frozen predecessor (`--before` /
018-targeted, expected to show the defect) and the fix against the newer
module (assertions). In 020: rerun the fixed/assertion form against the 020
modules; rerun the before-form only to confirm the frozen defect evidence
still reproduces — a before-probe "passing" would itself be a finding.
Never edit a probe to make a before-form pass.

| Probe | Lives at | What it shows | Rerun in 020 |
|---|---|---|---|
| 017 controller probe | `mission017/controller/probe.py` | 6 cases: frozen autonomy016 controller false-passes; 017 corrected | `python3 mission017/controller/probe.py` (fixed) / `python3 mission017/controller/probe.py --before` (frozen 016, read-only subprocess) |
| 017 consistency guard | `mission017/chopper/consistency_test.py` | Physical-ledger correction note vs circuit MC evidence; fails if note missing/reverts | `PYTHONDONTWRITEBYTECODE=1 python3 mission017/chopper/consistency_test.py` |
| 017 clean-checkout integration | `mission017/integration/clean_checkout_integration_test.py` | Fresh-subprocess import checks; **writes** `integration_test_results.json` in its own dir — copy mission017 to `/tmp` first in 020 so frozen evidence is not overwritten | run the `/tmp` copy: `python3 clean_checkout_integration_test.py` |
| 018 resume probe | `mission018/controller/resume_probe.py` | 7 scenarios: stops persist across run/resume/restart; `--before` vs frozen 017 exits 1 (B dispatched) | `PYTHONPATH=mission018/controller PYTHONDONTWRITEBYTECODE=1 python3 mission018/controller/resume_probe.py` / `--before` form for frozen defect |
| 019 defect probe (observed, no assertions) | `mission019/probe/probe019.py` | Mission 019 defect scenarios vs Mission 018 modules (mutated +250 µV replay, contradictory permission, crash-restart, …) | `PYTHONPATH=mission018/replay:mission018/adapter:mission018/controller PYTHONDONTWRITEBYTECODE=1 python3 mission019/probe/probe019.py` |
| 019 fixed probe (assertions) | `mission019/probe/probe019_fixed.py` | Same scenarios vs Mission 019 modules loaded by path; exits 2 BLOCKED if a module is missing (no silent 018 fallback) | `PYTHONDONTWRITEBYTECODE=1 python3 mission019/probe/probe019_fixed.py`; in 020, point a **copy** at 020 modules — do not edit the frozen original |
| 019 adapter probe | `mission019/adapter/probe019.py` | 018 adapter/controller defects; `--fixed` asserts 019 fix | `python3 mission019/adapter/probe019.py --adapter-dir mission018/adapter --controller-dir mission018/controller` and `--fixed` with 019 dirs (see its docstring / `mission019/adapter/README.md`) |
| 019 replay mutation probe | `mission019/replay/probe_mutation019.py` | +250 µV consistent mutation PASSes/qualifies on frozen 018 replay (defect) | `PYTHONDONTWRITEBYTECODE=1 python3 mission019/replay/probe_mutation019.py` (expected: defect reproduced on 018; the 019 replay suite above asserts rejection) |

Evidence logs for the original probe runs live beside them
(`mission019/probe/probe019_018_evidence.log`,
`mission019/probe/probe019_fixed_evidence.log`,
`mission019/adapter/evidence_*.log`, `mission019/replay/evidence_failing_first.log`,
`mission018/controller/evidence/`, `mission019/controller/evidence_*.log`) —
read-only reference in 020; new rerun output goes to Mission 020 evidence,
never over these files.
