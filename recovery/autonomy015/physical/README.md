# AEIC-ANALOG-AUTONOMY-015 child C — physical + independent qualification
Heads context: smart 5acd17f, AEIC 9b44be7. No push/ZIP by this child.
**Verdict: CONDITIONAL. SYSTEM_READY=false, production not approved, 12 parents open / 0 retired.**

## Capability audit (probed 2026-12-23, results.json)
- Magic 8.3.715 at ~/workspace/tools/magic/bin/magic (not on PATH): FAILS bare
  (libGLU.so.1 missing); USABLE with libglu1-mesa+libopengl0 debs extracted from
  apt cache to /tmp/a015lib via LD_LIBRARY_PATH (nothing installed, regenerable).
- Netgen 1.5.336 at ~/workspace/tools/pnr-venv/bin/netgen: USABLE.
- KLayout: **correction** — pnr-venv has klayout pip 0.30.14 (not 0.28.16),
  GDS read via klayout.db works, but no app binary and no klayout.drc module,
  so gf180mcuD Ruby DRC deck cannot execute. Foundry DRC remains TOOL_BLOCKED.
  Geometry read != DRC. Owner-gated install still required for foundry signoff.

## Fresh DRC/LVS rerun (real, this child)
Cell ws_cascode_2row (.mag copied from autonomy014 geometry):
Magic DRC hier 0 + flat 0 errors (geometry/magic_rerun.log, rerun_drc.tcl),
extract+ext2spice, netgen LVS "Circuits match uniquely" 46->6 devices, 6 nets
(geometry/netgen_lvs015.log). Cell-level only; Magic DRC0 != foundry signoff.
KLayout.db geometry check on autonomy014 GDS (sha256 cd297200..., 477688 B):
top ws_cascode_2row_flat bbox 108.2x32.6 um, 14 layers (model 108.2x32.9;
delta recorded). AFE assembly/OTA/bandgap/comparator/drivers undrawn.

## AFE ledger update (ledger015.py)
Headline unchanged **428.967k um2, Option C usable -8.217k FAIL** (no fit claim).
core2x NOT adopted (014 prereg FAIL, corner transfer unmeasured) — scenario only:
gate delta +4,218 um2/OTA [014] x3 = +12.654k gate floor [E] -> 441.621k,
C margin -20.871k; x3.25 layout-scaled [E, 014 PGA basis] +41.126k -> 470.092k,
C margin -49.342k, even C+300 usable -8.092k FAIL; +routing sensitivity 480.374k.
Parity usable height: headline 280.0 um, core2x-scaled 304.9 um at 1650 width.
Adopting core2x without keepout renegotiation (owner) makes fit strictly worse.

## Independent qualification (qualify.py)
Deny-by-default claims-vs-artifacts checker. Honest claim set ACCEPT;
seeded SYSTEM_READY / closed P05,P09 / fit / foundry PASS / routing 0 /
production approved all REJECT with reasons (run: python3 qualify.py).

## Regression
015 tests: tests/test_physical015.py (6 tests). 014 physical_system tests
rerun: 5/5 OK. Routing 259 iter4, freeze unsigned — unchanged, not rerun.
