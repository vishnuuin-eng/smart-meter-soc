# CP005 stream A — EDA recovery (2026-12-20)
Resume CP004 fd7bddd + 5bg 058274c. No git push (parent), no spec change.

## Diagnosis (measured today, functional execution not presence)
- Magic: workspace build `~/workspace/tools/magic/bin/magic` **8.3.715
  FUNCTIONAL** (DRC+extract primitive, Total DRC errors 0) via
  `recovery/env_init.sh` PATH. System `/usr/bin/magic` 8.3.105 present
  but NOT qualified (segfaults on gf180mcuD techfile, 5bg) — never select.
  Workspace magic's one apt-layer runtime dep is libGLU.so.1
  (`ldd tclmagic.so` clean today; libglu1-mesa installed). A VM restart
  wiping apt breaks it again — this is the D-05 recurrence mechanism.
- KLayout binary: `/usr/bin/klayout` **0.28.16 (apt)** present but
  **FAIL/BLOCKED for foundry DRC**: deck crashes at first rule V1.1,
  `ERROR: 'edges': Heap lost: DeepShapeStore...` exit 1, stub .lyrdb
  (`klayout028_drc_attempt.log`). pip klayout **0.30.14** in pnr-venv
  is module-only (db/rdb import PASS) — geometry generation/checks
  only, it cannot run the Ruby DRC deck. No workspace KLayout binary.
- PDK: gf180mcuD rev 354ca965b3ea7bc881dc849e27f00d1e1d7a2376
  VERIFIED (ciel symlink + SOURCES + tech files, workspace-persistent).
- env_check.sh full: 10/11 PASS, only klayout-drc FAIL → FULL FAIL
  (honest; CP003 FULL PASS does not carry over, CP004 note stands).

## Restart-persistent validation (new)
`recovery/cp005_eda/qualify_env.sh` (+ `qualify_env.log`): sources
env_init (workspace PATH restore), functional-tests magic DRC+extract,
netgen LVS, klayout-db module, PDK identity, libGLU ldd; reports
PASS/FAIL/BLOCKED per tool; **never sudo/apt, never bypasses approval**.
Verdict today: `ENV_QUAL CP005: CONDITIONAL_PASS` — magic+netgen+PDK+
klayout-db qualified (Magic DRC/LVS/PEX may run); KLayout foundry DRC
BLOCKED. Exit 0 = qualified subset usable; KLayout block printed always.
Run after every VM restart before any analog/PnR campaign.

## BLOCKED item + exact restore (owner/parent approval required)
KLayout ≥0.30 foundry DRC. Exact command (existing gated script;
installs apt layer + KLayout 0.30.9 .deb from klayout.org, ends with
env_check full):
`bash recovery/cp002/eda/scripts/restore_apt_layer.sh --i-approve-apt --full`
Minimal tier (libGLU only, if magic breaks after restart):
`bash recovery/cp002/eda/scripts/restore_apt_layer.sh --i-approve-apt --minimal`
Not run here: no apt/root approval in this stream. D-05 stays OPEN
for KLayout DRC; Magic path is qualified today.

## PPA impact: none (tooling only).
