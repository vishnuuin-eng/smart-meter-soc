# Mission114 BGR layout study + redesign (compact, matched)
2026-12-28 GF180MCU 3.3V, production HOLD, NO push, staged local.
Verdict: **BG core heart redrawn compact/symmetric, geometry DRC clean,
fill DRC PASS 0, LVS PASS vs augmented as-laid, Magic DRC 0, PEX caps
halved vs Mission113; full BG NOT laid out** (startup/chop/caps/seed/
clamp + DAC/buffer/SC-notch still not drawn, same scope as 113 for
apples-to-apples comparison). 0 fully qualified. Post-layout sim NOT
rerun — Mission113 collapse cause still confounded, no PASS claimed.
Drawing (no fills, actual GDS shapes): `bg114_core_nofill.svg/.png`.

## 1. Why Mission113 looked odd (diagnosis)
1. Single-column stack of 15 rows of wildly different widths
   (13–361 µm) in one 481 µm frame: most of the frame was empty.
2. 43-net M4 trunk field parked east of the rows (80×713 µm of pure
   routing), every net trunked full height whether local or not.
3. Dedicated M3 bus channel above every row, stacked serially.
4. PNP 4×3 with only 2 dummies — no dummy ring, edge units see a
   different etch/stress environment than interior units.
5. R2a (ppoly) and R2b (pplus) curvature resistors stacked in
   separate blocks: centroids far apart, so a thermal/process
   gradient hits the TC-ratio pair unequally — exactly what the
   curvature compensation cannot tolerate.
6. Matched arrays (SIN/SFD/SNC ABBA, PMIR CC) drawn as one long
   row: centroid at row centre but gradient span = full row width.
7. Resistor serpentines 19–20 µm segments: 23+8 rows, tall/narrow,
   many U-turns, block aspect ratio ~1:5.

## 2. Study (web/books/papers) → rules applied
Sources (web, accessed 2026-12-28):
- Hastings, *The Art of Analog Layout* (book): common-centroid rules
  — coincidence, symmetry about both axes, dispersion; dummy edge
  devices; resistor unit segments, same orientation, dummies.
- Razavi, *Design of Analog CMOS ICs* (book): matching, gradient
  cancellation, guard rings, sensitive-node routing.
- "Design Techniques for Low-Power and Low-Voltage Bandgaps",
  MDPI: larger WL for matching/offset, common-centroid BJT ratio
  array, branch current set by unit-PNP current density.
  https://www.mdpi.com/2673-4826/2/3/16
- "Sub 1V CMOS bandgap reference design techniques: a survey",
  Analog Integr. Circuits Signal Process. 62:141–157 (2010):
  common-centroid + compact layout, square resistor arrays in
  common-centroid fashion, poly resistors for compact matching.
  https://www.ssc.pe.titech.ac.jp/private/publications/2010/AIC/AIC(2010)62,141-157.pdf
- BJT matching/layout notes (8:1 array, 5×5 with dummy ring,
  thermal gradient −2 mV/°C, routing can undo placement):
  https://www.skillsurf.org/art_of_aicd/chapters/28-bipolar-diodes/
  https://learnsilicon.com/learning/questions/analog-layout/
  https://namratavlsi.github.io/analog-ic.html
- Open BGR layout example (SKY130, unit resistors, CC PNP, symmetry):
  https://github.com/AbhijeetPatnaik/VSD_BGR_design_2021
No paper/book needed from owner for this slice. Useful later:
Hastings ch. on resistor/BJT matching if owner has it; a GF180
foundry layout-guideline doc for pplus_u matching would help the
curvature pair specifically.

Rules applied in 114:
- Floorplan by signal flow, square-ish, passive heart (PNP+R) at
  bottom in quiet zone, NMOS/DEM packed beside it, servo bands
  above, cascode then mirror at top near vdd pins.
- Matched arrays split into mirrored halves about a central routing
  spine: gradient span halved, centroids on the spine axis, inner
  + outer dummy fingers on every sub-array.
- PNP: inner 4×3 active (Q1/Q3 symmetric pair, Q2×8, centroids
  coincident at (2.5,2.0) grid units, asserted in gen114) inside a
  full dummy ring (6×5 grid, 20 dummy units tied vss).
- Curvature resistors interleaved in ONE array: 12×ppoly (R2a) +
  4×pplus (R2b) unit segments 38.4 µm, palindromic sequence =>
  R2a/R2b centroids exactly coincident (row 9.5, asserted), dummy
  segments of both types at both ends, ntap columns both sides.
  R2b chain straps on M2, R2a on M1, so interleaved chains never
  merge; terminal leads on M3 out of the array.
- Routing spine: 26 M4 tracks for 43 nets via interval colouring
  (local nets trunk only between their buses; external nets to top
  pins), vs 43 full-height trunks in 113.
- Guard ring frame tied vss; split nwells per bulk group retained;
  DEM branches 1–3 grouped (rotation averages them), big b7/b8
  opposite; SNC bulk=vss as-laid retained (DNWELL decision owed).

## 3. Sizing (unchanged schematic bg111_r2s15, trim 1.21555V [M112])
Same device sizes/finger counts as Mission113 table, except:
- Split halves add inner dummies: PMIR dummy 4×18, SIN 4×14,
  SFD 4×10, SNC 4×14, SPLOAD spc1 dummies 4×10 (LVS augmented
  netlist updated accordingly, 76 devices).
- PNP dummy NE=20 (ring) vs 2 in 113.
- Resistors: R1 3×19.0 ppoly (L57), R2a 12×38.4 ppoly (L460.8),
  R2b 4×38.4 pplus (L153.6); dummy segs R1 2×19, R2a 2×38.4,
  R2b 2×38.4. Drawn lengths within 0.02% of schematic.
- OUTD (L1) packed into BIASN L1 row (was own row; L preserved).
Not drawn: startup detector/seed/clamp, servo chop switches, MIM
caps, seed resistors, trim DACs, buffer, SC notch.

## 4. PPA vs Mission113 [M]
| metric | 113 | 114 | delta |
|---|---|---|---|
| core bbox | 481×713 µm | 441×362 µm | aspect 1.48→1.22 |
| core area | 342,951 µm² | 159,746 µm² | −53% |
| x2 bbox area | 700,156 µm² | 326,740 µm² | −53% |
| M4 trunks | 43 full-height | 26 tracks, span-limited | |
| PEX caps (Magic C, cthresh 0.1f) | 634 caps, 4,512 fF | 495 caps, 2,204 fF | −51% |
| PEX VREF / PG / NT1 | 195 / 278 / 204 fF | see pex_caps.json | |
| COMP / POLY coverage | 8.75 / 5.74 % | 19.6 / 13.1 % | |
| max 100µm window COMP/POLY | 48.3 / 37.7 % | ~49 / ~38 % | no max-density viol. |
Power unchanged schematic 257 µA tt27 x2 [M112]; no post-layout
power (sim not rerun). Prior ~145k µm² total BG x2 estimate still
NOT supported: drawn core alone is 160k/core bbox incl. guard+spine;
integration sharing (one spine/guard for x2, DAC/buffer/notch/caps
in remaining side space) must be priced from a drawn x2, not assumed.

## 5. Verification (separate verdicts)
- KLayout foundry DRC (gf180mcuD, 5LM/11K, MIM B) core: **19
  violations, all density** (DCF.1a×11, DCF.1b, PL.8, M1.4–M5.4,
  MT.3), zero geometry/via/antenna. Log drc_core.log.
- Fill variant DRC: **PASS, 0 violations** full deck. Block-level
  only; fill-cap/die integration not qualified.
- Magic DRC: **0 errors**.
- LVS vs augmented as-laid (76 devices incl. dummies, SNC bulk=vss):
  **PASS "Netlists match"**. Extracted R2a L460.8/W2, R2b L153.6/W2,
  R1 L57/W2, PNP NE=1/8/1 + dummy NE=20 [M].
- LVS vs full schematic: FAIL by omission (not-drawn blocks) and
  SNC bulk discrepancy, retained from 113.
- PEX (Magic, C only): 495 caps, 2,204 fF total [M], per-net in
  pex_caps.json. No R extraction. Post-layout sim NOT_RUN in 114;
  113 collapse (vref 0.704V) cause still confounded by missing
  startup/caps/seed — halved PEX caps do not retire it.

## 6. Retained / next
1. Draw startup+chop+caps+seed/clamp into side space, then PEX sim
   (isolate 113 collapse) + post-layout PVT/MC ≤105°C.
2. SNC bulk decision (DNWELL vs schematic change+re-sim).
3. DAC/buffer/SC-notch layout; true x2 integration (shared spine/
   guard, net rename, vref averaging node) and re-price total area.
4. EM/IR on spine power tracks (0.6 µm M4 in spine; widen at pin
   level), antenna beyond deck, fill-cap impact.
5. Thermal placement vs LDO/power devices at chip floorplan level;
   keep BG in quiet corner, isotherm symmetry for PNP/R array.
Rerun: see README_RERUN.md. Probe: python3 probe114.py
