# Mission113 BG x2 layout slice (one core drawn + x2 replication)
2026-12-28 GF180MCU 3.3V, production HOLD, NO push, staged local.
Verdict: **BG core heart drawn, geometry DRC clean, fill DRC PASS,
LVS PASS vs augmented as-laid netlist, Magic DRC 0 + PEX extracted;
post-layout sim COLLAPSED (retained FAIL); full BG NOT laid out**
(startup/chop/caps/seed/clamp + DAC/buffer/SC-notch not drawn).
0 fully qualified. Drawing (no fills, actual GDS shapes):
`bg113_core_nofill.svg/.png` in goal dir + this dir.

## 1. Sizing table (schematic bg111_r2s15, frozen trim 1.21555V [M112])
Unit finger = schematic finger (W x m); ratios integer except NMIR.
| block | device | W/L x m | fingers drawn | matching |
|---|---|---|---|---|
| PMIR b1/2/3/6 | pfet | 18/6 x4 ea | 16 CC-interleaved 123666321x2 | DEM rotates 1-3 |
| PMIR b9/b7/b8 | pfet | 18/6 x2/9/13 | 2/9/13 | +2 dummy ends |
| PCASC b1..b8 | pfet | 18/3 x4/4/4/4/2/9/13 | grouped, split nwell/branch (bulk=cx/x) | grouping tradeoff, DEM mitigates 1-3; dummy/group |
| DEM 3x3 | pfet | 2/0.5 x2 ea | grouped by bulk x1/x2/x3, split wells | dummy/group |
| PNP Q1:Q2:Q3 | pnp_05x05 PCell | 1:8:1 | 4x3 grid, centroids q1/q3=dum=q2=(1.5,1) | +2 dummy, base=coll=vss |
| R1 | ppolyf_u | L57 W2 | 3x19.0 serpentine | dummy seg both ends, nwell bulk=vdd |
| R2a curv | ppolyf_u | L460.92 W2 (schem 460.889) | 23x20.04 | dummy ends, bulk=vdd |
| R2b curv | pplus_u | L153.56 W2 (schem 153.544) | 8x19.195, ntap columns both ends (DF.13) | dummy ends, bulk=vdd; pplus matching critical, centroid != R2a centroid (stacked, retained) |
| NMIR | nfet | 6/2x2, 6.6/2x4, 6.6/2x8 | as drawn | W 6 vs 6.6 non-unit ratio retained from schematic |
| NCASC | nfet | 6.6/1 x4/x8 | | dummy ends |
| SIN | pfet | 14/5.6 x16 x2 | ABBA 32 | bulk=stt own nwell |
| SFD/SNC | nfet | 10/16x8x2, 14/16x4x2 | ABBA | SNC bulk=vss as-laid (schem ssc1/2, retained) |
| SPLOAD | pfet | 10/2 x4/x4/x16/x16 | split wells vdd/snb/sno | dummy/group |
| bias/tail/outd | mixed | mvb 6/2,6/1; mnb 6/1,6/2; stail 9.8/2x4; outd 10/1 | | |
Not drawn: startup detector/seed/clamp, servo chop switches, MIM caps
(Cvref 7p/Cpg 3p/Cnb/Cst), seed resistors, trim DACs, buffer, SC notch.
Pins/trunks brought out for all 43 nets. Guard ring (ptap, vss) frame.

## 2. Floorplan (signal flow) + area
Drawn order (bottom->top): PMIR -> PCASC -> DEM -> NMIR/NCASC ->
SIN -> SFD -> SNC -> SPLOAD -> bias/tail -> PNP CC -> R1 -> R2a ->
R2b; M3 row buses -> M4 east trunks (43 nets, vdd/vss 1.8um).
This is a single-column connectivity/matching proof, NOT a compacted
floorplan: bbox 481x713um = **342,951 um2/core [M]**.
Row-cell bbox sum = **58,872 um2/core [M]**; packed estimate with
guard/trunk/routing ~70k/core [E], x2 ~140k [E] before DAC/buffer/
notch/caps/startup. **Prior ~145k um2 total BG x2 estimate is NOT
supported**; revised total ~175-190k um2 [E] unless finger folding
(W9), shared channels, tighter resistor pitch. x2 GDS = two mirrored
core instances (982x713um bbox [M], floorplan only, no LVS claim;
per-core net rename + vref averaging node owed).
Power: 257uA tt27 x2 [M112 schematic]; no post-layout power (sim
collapsed, below).

## 3. Density [M]
Core coverage COMP 8.75 / POLY 5.74 / M1 2.79 / M2 0.93 / M3 6.19 /
M4 4.86 %; max 100x100um window COMP 48.3 / POLY 37.7 / M3 21.4 /
M4 28.2 % (no max-density violation from deck; min-density fails
without fill). Fill variant coverage COMP 28.1 / POLY 16.1 / M1 43.3 /
M2 44.9 / M3 42.1 / M4 39.0 / M5 37.6 / MT 37.6 %.

## 4. Verification (separate verdicts)
- KLayout foundry DRC (gf180mcuD, 5LM/11K, MIM B) core: **12
  violations, all density** (DCF.1a x4, DCF.1b, PL.8, M1.4-M5.4,
  MT.3), zero geometry/via/antenna. Log drc_core.log.
- Fill variant DRC: **PASS, 0 violations** full deck. Block-level
  only; window uniformity/fill-cap/die integration not qualified.
- Magic DRC: **0 errors**.
- LVS vs augmented as-laid (72 devices: drawn subset + dummies,
  SNC bulk=vss): **PASS "Netlists match"**, core and fill.
  Extracted R1 L57/W2, R2a L460.92/W2, R2b pplus L153.56/W2,
  PNP NE=1/8/1 (+2 dummy) [M].
- LVS vs schematic subset as-is (no dummies, SNC bulk=ssc): **FAIL**
  exactly dummy devices + SNC bulk classes (retained; DNWELL or
  schematic bulk change + re-sim is owner/design decision).
- LVS vs full bg111_r2s15: FAIL by omission (not-drawn blocks above).
- PEX (Magic, C only, cthresh 0.1f): 634 caps, 4512fF total [M];
  per-net (coupling counted both nets) VSS 1069, VDD 295, PG 278,
  VBC 264, SNA 251, NT1 204, NT2 201, VREF 195, E2 166 fF.
  Dominated by long M3 buses/M4 trunks of uncompacted layout;
  compaction must cut these before any noise/settling claim.
  No R extraction.
- Post-layout sim: **FAIL/COLLAPSED retained**. PEX core + ideal
  chop ties + behavioral seed, tt27 tran: vref 0.704V, Idd 4.0uA
  (degenerate). Schematic core alone same conditions (with real
  startup/caps/seed): vref 1.1904V, Idd 107.7uA [M] (no DAC
  standing, cf 1.2028V/121.5uA with DACs [M111]). Collapse cause
  not isolated: missing startup/seed/clamp/caps, SNC bulk, dummy
  loading, PEX caps are confounded. No post-layout PASS claimed.

## 5. Retained failures / next
1. Draw startup+chop+caps+seed/clamp, then PEX sim (isolate collapse).
2. SNC bulk decision (DNWELL vs schematic change+re-sim).
3. Compact floorplan (fold fingers, pack rows, shorten trunks);
   re-price area vs 145k estimate; R2a/R2b centroid coincidence.
4. DAC/buffer/SC-notch layout; x2 integration (net rename, averaging).
5. EM/IR, antenna beyond deck, fill-cap impact, post-layout PVT/MC.
Rerun: see README_RERUN.md. Probe: python3 probe113.py
