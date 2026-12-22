# Provenance reconcile — MISSION005 auth promotion

Chain: mission002 typed `authorization.py` (bypass B3: forged Decision +
callable substitution + restart replay) and keyword `agents.py` (B1/B2),
`aeic_loop/agents.py` dispatch-PASS (B4) → mission003 `execution_control`
(residuals B5–B11) → mission004/auth guarded copies + hardened
`execution_control.py` (38/38, originals explicitly NOT patched,
`mission004/auth/ORIGINALS.md`) → **mission005 promotes those guarded
copies into the live meter mission dirs** and installs the typed boundary
beside every live caller. `promote.py` is the deterministic, idempotent
record (second run: 0 changed); `pre_patch.json` holds pre-promotion
hashes/evidence, `results.json` post-promotion hashes.

Promoted (live, `recovery/mission/`, identical within each group):
- `agents.py` ×1, `authorization.py` ×3, `aeic_loop/agents.py` ×2 —
  mission004 guarded content, banner updated to MISSION005 PROMOTED.
  Dead `ALLOW_EXECUTION` code remains unreachable below the retired-deny
  in `authorization.py` (kept for diff-minimal provenance; never returned).
- `execution_control.py` ×5 (agents dir, auth dir + portable, aeic_loop +
  portable), byte-identical, = mission004 canonical + 3-line banner.
- Callers rewired: `kpi.py` consumes `next_proposal` (never bare `next`);
  `aeic_loop/loop.py` ×2 runs ngspice only via
  `ExecutionControl.dispatch` (ROUTINE_SIMULATION, constructor ceiling
  `SIM_BUDGET_CAP=4`, artifact = `circuit.py`, store
  `<outdir>/auth_store.sqlite`); legacy `dispatch` is proposal-only.
- Legacy tests updated to assert retired behaviour (not kept green on
  PASS/ALLOW); manifests refreshed, `__pycache__` entries dropped
  (hash churn), stale D004 `agents.py` manifest entry now verifies.

NOT synced (elsewhere, outside permitted mission dirs — coordinator debt):
- `repo/smart-meter-soc/recovery/mission/...` and AEIC repo
  `~/workspace/analog-ai-research/ai-analog-engineer-research/docs/mission/...`
  still carry pre-promotion hashes (`923bffb3…` agents, `3f6441ad…`
  authorization, `43d5b329…` loop agents), legacy `loop.py` asserting
  dispatch PASS before ngspice, and no `execution_control.py`.
  B1–B4 remain live there until synced; push is a reserved gate.
  AEIC checkout was dirty and smart-meter-soc is not a git checkout as
  inspected, so this slice did not patch either.
- mission003/auth `execution_control.py` remains as historical evidence
  (superseded; no live caller found by grep outside its own tests).
- No mission004 script outside `mission004/auth/` imports auth/agents
  (grep verified); the only live execution paths were kpi/loop/run_demo
  + legacy tests, all covered above. `run_demo.py` reaches ngspice only
  through `run_loop`, now typed.

Trust boundary unchanged from mission004 (`TRUST_BOUNDARY.md`): hash
chains tamper-evident, not authenticated; anchor head hash + owner
records externally before real reserved use. No live reserved tool
registered; reserved gates preserved.
