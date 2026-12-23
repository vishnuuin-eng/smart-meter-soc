# AEIC-AUTONOMY-016 physical workstream
Baseline autonomy015/physical. No push, no whole ZIP by this child.
**Verdict: CONDITIONAL. SYSTEM_READY=false, production not approved, 12 parents open / 0 retired.**

## Fresh DRC/LVS/PEX rerun (real, this workstream)
Tools: Magic 8.3.715 (~/workspace/tools/magic/bin/magic; bare fails libGLU.so.1,
usable with libglu1-mesa+libopengl0 debs extracted to /tmp/a016lib via
LD_LIBRARY_PATH, nothing installed), netgen 1.5.336 usable, PDK_ROOT
~/workspace/pdk/ciel/gf180mcu/versions/354ca965b3ea7bc881dc849e27f00d1e1d7a2376
(geometry/.magicrc = gf180mcuD.magicrc copy; first attempt without it gave
tech-load error + empty cell — discarded, rerun clean, log has no tech error).
- Cell ws_cascode_2row (.mag copied from autonomy015): Magic DRC hier 0 + flat 0
  (geometry/magic_rerun016.log, rerun016.tcl).
- Netgen LVS "Circuits match uniquely", 6 devices / 6 nets both sides,
  40 parallel merged each (geometry/netgen_lvs016.log).
- PEX: CAP_ONLY_FRESH — ext2spice capacitance, 13 explicit caps totalling
  271.336 fF (matches prior cap271fF), 0 explicit resistors: R-PEX NOT rerun,
  prior R-PEX +0.297% remains prior evidence only. No post-layout sim rerun.
- KLayout foundry DRC: TOOL_BLOCKED unchanged (pip 0.30.14, no app binary,
  klayout.drc None). Magic DRC0 != foundry signoff. Cell-level only.

## AFE ledger (ledger016.py) — core1.25x scenario only, NOT adopted
Headline unchanged **428.967k um2, Option C usable -8.217k FAIL** (no fit claim).
core1.25x: autonomy015 nominal all-corner PASS max|D| 424uV ff125,
+1,055 um2/OTA [E], MC NOT run, ff125 needs sigma<=25uV (MC FAIL expected).
Parity usable height headline 280.0 um at 1650 width.

| scenario [E] | delta k | total k | C 1650x275 margin k | C+290 | C+300 | parity h um |
|---|---:|---:|---:|---:|---:|---:|
| headline | 0 | 428.967 | -8.217 | +16.533 | +33.033 | 280.0 |
| core1.25 x3 gate floor | +3.165 | 432.132 | -11.382 | +13.368 | +29.868 | 281.9 |
| core1.25 x3 layout x3.25 | +10.286 | 439.253 | -18.503 | +6.247 | +22.747 | 286.2 |
| core1.25 x3 layout+routing | +12.858 | 441.825 | -21.075 | +3.675 | +20.175 | 287.8 |
| core1.25 x6 gate floor | +6.330 | 435.297 | -14.547 | +10.203 | +26.703 | 283.8 |
| core1.25 x6 layout x3.25 | +20.572 | 449.539 | -28.789 | -4.039 | +12.461 | 292.4 |
| core1.25 x6 layout+routing | +25.716 | 454.683 | -33.933 | -9.183 | +7.317 | 295.6 |

Every core1.25x scenario worsens Option C; x6 layout-scaled also fails
C+290 and fits only C+300. Keepout renegotiation remains owner-gated.

## Physical readiness
Cascode cell: DRC/LVS/cap-PEX fresh. Foundry DRC TOOL_BLOCKED; R-PEX not
rerun; EM/IR/DFM NOT_RUN; AFE assembly/OTA/PGA/bandgap/comparator/drivers
UNDRAWN; digital routing 259 violations iter4, RTL freeze unsigned
(unchanged, not rerun). Not physically ready; no fit/signoff claim.

## Regression
tests/test_physical016.py (5 tests); autonomy015 physical tests rerun.
Regenerate results: python3 audit016.py ; ledger: python3 ledger016.py
