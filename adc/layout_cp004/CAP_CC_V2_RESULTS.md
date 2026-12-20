# Cap CC Int1 v2 — DRC/LVS/PEX (step 5bg, 2026-12-20)

CP004 `cap_cc_int1.gds` was geometry-only (Magic/KLayout blocked).
Magic 8.3.715 is functional again via `recovery/env_init.sh` PATH
(system magic 8.3.105 segfaults on the gf180mcuD techfile — do not
use it). KLayout-binary DRC still FAILs in `env_check.sh` (apt layer,
approval-gated restore); KLayout DRC not run.

## v1 defect found by extraction (not DRC)
Magic DRC on v1: **0 errors**, but extraction reported **39 errors**
("Illegal overlap between mimcap and metal4") and the extracted
netlist showed every active TOP plate floating: east M5 jogs started
1.2 µm past the inset M5 plate edge (plate rel x 1.0–31.8, jog from
rel 33), west jog touched the plate at a line only, M4 jogs overlapped
the mimcap layer (rel 0.6–32.2), and top/bot port labels shared an XY
(cf_bot/cs_bot ports collapsed). Geometry self-checks in CP004 could
not see any of this. v1 GDS sha256 98d09fc4… is superseded, kept.

## v2 fix (`make_cap_cc_v2.py`, south-TOP routing as in CP003)
- TOP (M5): gap-track strap to the horizontal row-gap below the unit,
  jog to plate centre, stub north into the M5 plate.
- BOT (M4): jog at ymid limited to plate edge clear of mimcap
  (east rel 33–34, west rel 0–0.5).
- Top/bot straps end at different y; labels land on metal.
- Placement, centroids, dummy ring unchanged. Bbox 154×159 µm,
  0.0245 mm² (v1 0.0240). GDS sha256 8bf09c2e…

## Verification (logs in this directory)
- Magic DRC: **0 errors** (`drc_cap_cc_v2.log`).
- Extraction: no errors; active connectivity correct — Cf = 2 units
  cf_top/cf_bot, Cs/Cd = 1 unit each (`cap_cc_int1_v2_lvs.spice`).
  Note: cap_prim device terminals extract as BOT + m4# (top plate);
  the prim TOP label pad is not a device terminal.
- Netgen LVS vs `cap_cc_int1_v2_golden.spice` (Cf 2 units, Cs/Cd
  1 unit, 12 dummy units floating): **Circuits match uniquely**,
  no property errors (`cap_cc_int1_v2.lvs.log`).
- PEX (`cap_cc_int1_v2_pex.spice`, cthresh 0): fringe top–bot
  Cf 7.86 fF, Cs 2.54 fF, Cd 4.44 fF. With unit model 2017.3 fF:
  Cf/Cs = 2.00137, Cf/Cd = 1.99950, Cs/Cd = 0.99906 (−0.094%,
  strap-fringe asymmetry, cd strap longer). Nominal ratio only —
  NOT mismatch qualification (no cap mismatch model/silicon data).
  Parasitic caps touching ports: 11.9–24.6 fF.

## PPA / limits
Die 3.3×3.3 mm, logic ~1.03 mm², SRAM 3.109 mm², AFE keepout
0.33 mm², AFE 4.77 mW tt — all unchanged. Cap array 0.0245 mm² per
channel Int1 (×3 = 0.073 mm² of keepout).
Still open: dummy ring untied (floating dummy not signoff-acceptable;
M3-mesh tie proposed, not drawn), KLayout DRC, Int2 array unit cell,
bottom-plate orientation in integrator wiring, cap mismatch qual.
R-EN ~0.40–0.454% worst-case (CP004) / R-SNDR dual reporting
unchanged; no spec changed. Owner gates from CP004 (ADC amplitude
freeze, RTL freeze → routing campaign, EDA apt restore, product/
standards, root-of-trust) remain.
