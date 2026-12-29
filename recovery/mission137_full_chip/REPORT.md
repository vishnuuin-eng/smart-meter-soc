# Mission137 — Full-chip floorplan fit (analog + digital + SRAM + pads)

No push. Production HOLD. AFE not closed, 0 fully qualified.
Placement accounting only: NOT routed assembly GDS, no DRC/LVS/PEX,
no placement/GRT/DRT run in this mission. Analog bboxes are real
drawn sizes [M] M134/M136, SRAM/pad sizes from LEF [M], logic cell
area [U] (see below), route/density consequences [E].

## Plain verdict
**Full chip fits geometrically on the 3.3x3.3 mm die / 2.54x2.54 mm
core, with 0 overlaps — but logic routing density is the binding
risk, not area.** Concrete placement below puts logic at
**50.3% density** in its north+east region (45.3% if two conditional
spill areas are also given to logic), above the 42% minimum-feasible
density measured in the last pad-ring PnR run, where detailed
routing already had not converged. So: floorplan FEASIBLE,
routing UNPROVEN. Next decisive test is a LibreLane
placement+GRT run with this analog obstruction and 12 SRAM macros,
not more area arithmetic.

## Recommended placement B137 (owner BG-right direction, M136 sizes)
South analog strip, core-local um (core origin = die [380,380]):
- West: 3 identical V/I/N channels PGA->Int1->Int2|COMP south->north,
  zone 1002.1 x 713.6, sense pads south.
- Middle (35 um guard each side): LDO136 rotated 377.7x322.1 south
  (near AFE, M135 power argument), CLK rotated west-aligned,
  20 um shielded VREF channel, BIAS west | POR east.
- East: BG x2 881.1x810.0 (M136).
- **Analog envelope 2346.1 x 810.0 um = 1.900 mm2, drawn
  1,502,446 um2, fill 79.1%, east core slack 193.9 um.**
  A137 alternative (BG centre, LDO east): 2296.1x810 = 1.860 mm2,
  fill 80.8%, slack 243.9 um, but LDO far from AFE (M135: trunk
  +1.02 mm) and CLK far-east. B137 preferred iff LDO rail feeds
  AFE (still unconfirmed, M135); A137 is the fallback and is
  marginally easier on logic spill (44.5% vs 45.3% density).
- 40 um interface channel above analog (y810-850): COMP bitstream
  north, clock/bias/VREF trunks, SRAM south-row pin escape.
  Digital M2/M3 keepout over analog, M4/M5 crossing only (as 5ao).

North digital:
- **SRAM 12 macros** gf180mcu_ocd_ip_sram__sram1024x8m8wm1,
  301.3x515.81 um each [M LEF], total 1.865 mm2 (8 imem + 4 dmem,
  parallel-AFE + 8 KB overlay direction). Arrangement S2:
  6 cols x 2 rows, all orientation N (the proven orientation;
  signal pins on south edge [M LEF], power tabs north), 12 um
  column gaps, 40 um pin channel between rows. Bbox
  1867.8 x 1071.6 um, top at core y1921.6. South row imem bank0
  lanes0-3 + dmem lanes0-1, north row imem bank1 + dmem lanes2-3
  (dmem lanes split across rows — bus asymmetry flagged; CPU in
  east logic is adjacent to dmem columns, far imem lane0 bus
  ~1.9 mm [E], acceptable at 100 ns clock vs +53 ns setup slack
  measured pre-route in PNR_RESULTS, to re-verify post-route).
  Mirrored-row pin-channel variant (both rows' pins facing the
  middle channel) NOT assumed: macro symmetry/orientation legality
  is not in the LEF extract used here — confirm before use.
  Lane-column alternative (4 cols x 3 rows) computed worse:
  logic density ~53% [E], rejected.
- **Logic region** L-shape: east 652.2x1690 + north 1887.8x598.4
  = 2.232 mm2 gross, minus eFuse/OTP reserve 464.46x365.825
  (0.170 mm2 [E], M075 macro bbox; 5 V domain, unqualified)
  = **2.062 mm2 free**. CPU/metrology east beside SRAM, LCD
  north+east beside its pads, UART/SPI/relay routes west across
  the north strip (long, low speed).
- **Logic density sensitivity** (cell area [U]: synth 0.992,
  base 1.037 incl droop, one placed run 1.191 mm2 — PNR_RESULTS,
  not re-synthesised here; candidate overlay/manifest/trim logic
  delta not included):
  | logic mm2 | region only | + conditional spill |
  |---|---|---|
  | 0.992 | 48.1% | 43.3% |
  | 1.037 | **50.3%** | **45.3%** |
  | 1.191 | 57.8% | 52.0% |
  Conditional spill (0.229 mm2): east strip beside BG (174x810,
  digital switching next to quiet BG — guard/substrate check
  owed, slow LCD logic only) + above middle stack (392.9x224.4,
  trim/clock-driver interface logic). Even with spill and the
  smallest logic number, density stays above the 42% at which
  DRT was already struggling. This is the full-chip risk.

## Pads [M]
89 pads (S18/W18/N25/E28, pad_plan.json), cell 75x350 um,
brk5 5 um, corner 355x355 [M LEF]. Side widths S1210 / W1350 /
N1875 / E2100 um vs 2590 um available between corners at 3.3 mm:
**pad ring is not limiting** (east tightest, 490 um slack/fill;
minimum die by pads alone 2.81 mm, east side). Gaps found:
**no LDO Vin/Vout/external-cap pads in the pad plan**, no BG
trim/test or temperature-sensor pads; east ADC test pads
(phi/comp/bitstream, 8) are the obvious repurpose candidates,
and LDO south-middle pad escape (M135) must be checked against
the south analog pad field. LCD is 37 of 89 pads.

## Die-size sensitivity [E trend, approx free-area formula]
| die mm | core mm | analog B width | logic density (base) |
|---|---|---|---|
| 3.0 | 2.24 | FAIL (2346 > 2240) | — |
| 3.1 | 2.34 | FAIL by 6 um (A137 fits width) | ~74% no |
| 3.2 | 2.44 | fits | ~55% no |
| **3.3** | **2.54** | **fits, slack 194 um** | **45-50% concrete** |
| 3.4 | 2.64 | fits | ~36% trend |
| 3.5 | 2.74 | fits | ~30% trend |
3.3 mm is the smallest credible die with current block sizes;
3.4 mm buys routing comfort at +6% silicon area — owner cost
call, only if the placement/GRT test fails at 3.3. Cheaper
levers first: (1) BG reshape wide-short (height 810 sets the
analog strip; ~650 um tall BG frees ~0.27 mm2 north [E], needs
BG internal redraw), (2) logic area reduction / re-synthesis
audit (0.992 vs 1.191 spread is itself a finding), (3) spill
areas with guard proof, (4) mirrored SRAM rows if legal.

## Retained / owed
Assembly routing GDS + pin map + DRC/LVS/PEX; LibreLane
placement/CTS/GRT/DRT with analog obstruction (detailed routing
has never converged to zero — preserved log 259 violations
iter4); PDN/EM/IR (core-to-pad tie proven 5az for old floorplan,
must redo); thermal LDO->N-channel/BG; VREF crossing coupling;
CLK substrate coupling; LDO pad plan + rail freeze; eFuse 5 V
qualification; density fill; post-layout MC/noise; trim/
bootstrap/Cmid/Cl/Vcm reserves inside analog voids unproven;
PMU/temperature sensor not placed (after AFE); LCD bias and
crystal external. AFE not closed, 0 fully qualified,
production HOLD.

## Files
floorplan137.py (standalone, asserts 0 overlaps + core fit,
regenerates json+png), floorplan137.json, fullchip137_nofill.png
(no fills, pad ticks schematic — not exact pad order),
probe137.py. Staged local only (121-137 unpushed).
