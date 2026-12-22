# aeic_portable — copy for the AEIC repo (NOT pushed)

Portable copy of the MISSION002-D AEIC loop package (typed 17-agent
registry, closed-loop demo, knowledge schema/failure DB/indexes, holdout
promotion gate, tests), staged inside the mission directory only.
The AEIC repo (`ai-analog-engineer-research`) was read-only for this
workstream: nothing here was copied into it or pushed. Promotion of this
copy into that repo is an owner/parent decision.

Run: `python3 run_demo.py && python3 tests/test_aeic_loop.py`
Generic Level-1 model only — not a PDK model, no DRC/LVS/PEX.
