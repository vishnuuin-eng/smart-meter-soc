# Legacy originals — NOT patched by this slice (coordinator promotion list)

Writes were confined to `mission004/auth/`; the bypasses B1–B4 remain live
in every original below until the coordinator replaces/retires them with
the guarded copies in `legacy/` (or deletes the execution paths) in both
repos and regenerates manifests. Hashes as inspected (reproduce B0):

| Guarded copy | Original(s), identical SHA-256 within each row |
|---|---|
| `legacy/agents.py` | `mission/continuous-autonomous-agents/agents.py` = AEIC `docs/mission/continuous-autonomous-agents/agents.py` (`923bffb3…868f5`) |
| `legacy/authorization.py` | `mission/continuous-autonomous002-auth/authorization.py`, `…/aeic_portable/authorization.py`, `mission/continuous-autonomous-agents/authorization.py`, and the same three under AEIC `docs/mission/` (`3f6441ad…bd3a52`) |
| `legacy/aeic_loop_agents.py` | `mission/continuous-autonomous002-aeic-loop/aeic_loop/agents.py`, `…/aeic_portable/aeic_loop/agents.py`, and both under AEIC `docs/mission/` (`43d5b329…cc176`) |

Reachable callers in originals: `continuous-autonomous-agents/kpi.py`
(`chief_next`), `aeic_loop/loop.py` (asserts `dispatch PASS`, then
`run_ngspice`), `run_demo.py`, and the legacy test suites asserting the old
PASS/`next` behaviour (must be updated on promotion, not kept green).
Also stale: `continuous-autonomous-agents/MANIFEST.sha256` — `agents.py`
FAILED (mission003 D004, still true as inspected); regenerate on promotion.
AEIC repo inspected at `~/workspace/analog-ai-research/ai-analog-engineer-research`.
