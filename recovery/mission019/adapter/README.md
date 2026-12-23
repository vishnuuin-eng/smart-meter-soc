# Mission 019 — GF180 adapter (worker B, decisive rejection)

Fixes probe019 against Mission 018 (see `evidence_failing_first.log`):
NOT_QUALIFIED results passing the controller, contradictory permission
+ unknown gate launching, crash-restart relaunch. Full contract in the
`gf180_adapter.py` docstring. Wiring changes vs 018:

```python
adapter = GF180Adapter(
    launcher, max_launches=12,
    gate_checker=gate,        # must return True or "cleared" exactly;
                              # None/[]/unknown refuse. Omitting it
                              # refuses unless test_mode=True (explicit
                              # unrestricted-fake test mode only)
    independent_verifier=fn,  # callable(request, result) ->
                              # {"passed": bool, "method": str}; without
                              # it nothing QUALIFIES (fixture scope)
    state_path="adapter_state.json")  # atomic tmp+fsync+rename

obs = adapter.launch(request)   # FAIL + defects + cost_sims=1 whenever
                                # NOT_QUALIFIED; measurement_valid
                                # separates valid circuit failure
                                # (|D|>gate / verifier rejection on
                                # complete evidence) from broken
                                # measurement. metric_value=|D|,
                                # signed_metric_value=D.
adapter.acknowledge_interrupted(launch_id=obs_or_ledger_id)  # scoped
# or acknowledge_interrupted(record={"launch_id":..., "reconciled": True,
#                                    "actual_launches": 1})
```

Restart derives pending from any nonterminal (LAUNCHED /
INTERRUPTED_UNKNOWN) ledger entry regardless of the stored flag;
debit preserved, dispatch blocked until scoped reconciliation.
Duplicate `launch_id` and stale-writer state files refuse pre-spend.

Tests (0 sims): `test_gf180_adapter019.py` (16),
`test_integration019.py` (3, replaces flawed 018 integration test),
`probe019.py --fixed`. Evidence: `evidence_failing_first.log`,
`evidence_fixed_019.log`.
