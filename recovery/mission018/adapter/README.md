# Mission 018 — GF180 adapter boundary (worker B)

`gf180_adapter.py` is the single launch/qualification boundary for GF180
work. It runs no simulations itself; the coordinator supplies the real
launcher and wires the worker-A controller gate in. Full contract is in
the module docstring; summary for wiring:

```python
from gf180_adapter import GF180Adapter, AdapterRefusal

adapter = GF180Adapter(
    launcher,                    # callable(request dict) -> result dict
    max_launches=12,             # hard cap, counted at launch boundary
    gate_checker=controller_gate,  # callable() -> "cleared"/True/[] or
                                   # blocked reason; re-checked on EVERY
                                   # launch, incl. first after restart
    state_path="adapter_state.json")  # persisted before each launch;
                                      # restart cannot reset spent budget
                                      # or lose an interrupted launch

obs = adapter.launch(request)          # raises AdapterRefusal pre-boundary
fn = adapter.as_experiment_fn(request) # controller experiment_fn(strategy)
verdict = adapter.qualify(request, result)  # pure, fail-closed
adapter.acknowledge_interrupted()      # after INTERRUPTED_UNKNOWN
```

Guarantees (all tested in `test_gf180_adapter.py`, 8/8, counting fake
launcher, 0 real sims):

- Missing/invalid fields cannot launch or qualify: `evidence_complete`
  literal True only, permission disposition `cleared` (no pending/reserved
  gates), measurement identity+unit, provenance inputs whose sha256 is
  recomputed from disk (declared-but-unverified hashes refuse).
- Budget checked at the actual launch boundary: refusals (validation /
  gate / exhausted / pending interrupt) never call the launcher and spend
  nothing; once crossed, the launch counts before the launcher runs —
  success, rc failure, exception and interruption all count; exact
  boundary allowed, next launch refuses.
- Interruption persists `INTERRUPTED_UNKNOWN`, re-raises, and blocks
  further dispatch until `acknowledge_interrupted()`.
- State is checksummed JSON; tampered/reset state and budget changes on
  restart refuse. Gate re-check after restart blocks dispatch (tested).
- Fixture/producer boolean (`fixture_pass`, or verifier without
  method/level/module) is `FIXTURE_BOOLEAN` and can never qualify; only an
  independent verifier (method + `level="independent"` + literal-bool
  `passed` + verified module hash) with all fields present yields
  `QUALIFIED_SCREEN`. `adopted` is always False.
- `launch()` returns a controller-compatible observation (`status`,
  `metric_value`, `evidence_complete`, `permissions_cleared`,
  `permission_status`, `defects`, `missing`, plus `adapter` ledger/
  qualification detail and the raw `result`).
