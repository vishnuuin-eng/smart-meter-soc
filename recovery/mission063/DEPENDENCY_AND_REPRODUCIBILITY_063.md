# Mission063 Batch1 — Dependency & reproducibility audit (2026-12-25)

Scope: Missions 060-062 + meter tree generally. VERIFIED = checked on
this machine in this batch. No installs, no push.

## Python
- System python3 3.12.3, numpy 1.26.4, scipy 1.11.4 (VERIFIED import).
- Missions 060-062 scripts import only stdlib (`json, subprocess, sys,
  os, math, collections, multiprocessing`) + local modules
  (`run060/run060b/run061`) + `klayout` (gen062, pnr-venv). No numpy/scipy
  needed for 060-062 reruns.
- NO `requirements.txt`/`pyproject.toml`/`setup.py`/`environment.yml`/
  lockfile anywhere in meter/ outside pnr/runs (VERIFIED find).
  `REQUIREMENTS_063.txt` in this batch is the first staged pin list;
  it records observed versions, not a tested fresh-venv install.
- Two pythons by design (`recovery/env_init.sh`): `/usr/bin/python3`
  (numpy/scipy) vs `~/workspace/tools/pnr-venv/bin/python`
  (LibreLane/klayout.db). Bare `python3` is ambiguous — reproducibility
  trap, already documented in env_init.sh.
- AEIC RD-011B qualification still needs Python 3.13 + NumPy 2.3.5 +
  SciPy 1.17.0 on owner's PC (separate, unchanged by this batch).

## EDA tools (observed)
| tool | version/path | note |
|---|---|---|
| ngspice | 42 (`~/workspace/tools/ngspice/bin`, also ngspice42 tree) | decks assume this; `run060.py` hardcodes it |
| KLayout | apt 0.28.16 on PATH; 0.30.14 in `~/workspace/tools/klayout-0.30.14-deb` via `mission055_layout/klayout055.sh` wrapper (LD_LIBRARY_PATH/RUBYLIB, /tmp/syslibs) | bare 0.30.14 binary fails without wrapper libs (VERIFIED); foundry DRC/LVS need 0.30.14 path |
| Magic | 8.3.105 (`--version`); 062 checkpoint cites 8.3.715 build | version discrepancy to reconcile before citing; RC-PEX recipe in mission062 CHECKPOINT |
| Yosys | 0.33 | |
| Verilator | 5.020 | |
| Icarus | 12.0 | wrapper in cp002/eda/bin adds -B IVL_BASE |
| riscv64 gcc | 13.2.0 | firmware |
| OpenROAD/LibreLane | via pnr-venv | not re-verified in this batch; `recovery/env_check.sh` is the functional gate (not run here) |

## PDK
- gf180mcuD at `~/workspace/pdk/gf180mcuD`, rev pinned in env_init.sh:
  `354ca965b3ea7bc881dc849e27f00d1e1d7a2376`, variant D, 5LM, MIM-B.
- DRC/LVS decks VERIFIED present:
  `libs.tech/klayout/tech/drc/gf180mcu.drc`,
  `libs.tech/klayout/tech/lvs/gf180mcu.lvs`.
- PDK itself is NOT in either repo (correctly); fresh clone cannot run
  analog decks without separately obtaining gf180mcuD at that rev.

## Hardcoded-path debt (VERIFIED counts in REPO_AUDIT_063.md §4)
1. `run_verify062.sh` — FIXED as staged copy in this batch (env vars).
2. `run060.py`, `mission061_bg/scripts/run061.py`, `postlayout062.py` —
   still absolute PDK/tool paths. Next slice: same env-var treatment.
3. 625 generated decks embed absolute `.include` paths. Treat decks as
   hashed evidence; regenerate from scripts after (2), do not hand-edit.
4. `env_init.sh`/`env_check.sh` embed `$HOME/workspace/...` layout —
   portable only within this workspace convention.

## Reproducibility verdict
- On THIS machine with env_init.sh sourced: 060-062 rerunnable in
  principle (tools+PDK present); not re-executed in this batch.
- Fresh clone elsewhere: NOT reproducible today (no requirements pin
  before this batch, absolute paths, PDK external, KLayout wrapper
  depends on /tmp/syslibs restore, apt layer does not survive VM
  restart per env_init.sh). Classification: NOT_QUALIFIED for
  fresh-clone reproduction; CONDITIONAL on this workspace.
- Pruned raw artefacts (.odb/.raw/.lyrdb/.lvsdb/.ext/.pyc) regenerate
  from kept scripts/decks/configs; verify against prune-manifest hashes.
  Detailed-routing .odb state is NOT restorable — summaries/metrics only.
