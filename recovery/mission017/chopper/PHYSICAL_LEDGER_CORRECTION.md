# Physical ledger correction (Mission 017, worker 2) — core1.25× MC status

**Correction: core1.25× MC WAS RUN** (autonomy016/circuit, paired seeds
101–111, ff125 + ff−40, 22 MC + 1 nominal = 23/24 sims, all rc=0).
Result: ff125 |mean|+3σ = 714.79 µV, max|D| = 572.86 µV — **FAIL** both
metrics vs 500 µV; ff−40 481.93 / 330.96 µV — screen pass, thin.
core1.25× is NOT qualified/adopted; area scenarios in the physical ledger
remain scenario-only and now carry a measured MC FAIL, not an expectation.

This note **supersedes** the stale "MC NOT run" text in
autonomy016/physical/README.md, autonomy016/physical/results.json,
autonomy016/physical/audit016.py and autonomy016/physical/ledger016.py
(those files are frozen autonomy016 evidence and are not edited here).
Any future physical/AFE ledger must cite the MC as run-and-FAILED at ff125.
Guard: `consistency_test.py` in this folder.
