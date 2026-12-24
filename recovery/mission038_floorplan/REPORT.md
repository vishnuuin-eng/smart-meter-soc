# Mission038 — Floorplan empty-area iteration (FC-mid D3 base, floorplan only)

Owner: target empty ≤20%, 3 um channels, variable row heights, aux in gaps,
screenshots without fill. No DRC/LVS/sim, no dummy fill, production HOLD.
Schematic precision gates (ss tail triode etc.) unchanged — this is floorplan only.

Base D3 (037): 165.6x118 um, 19,541 um2, empty 35.2%, seg 12,658 um2
(h17 rows, 6 um channels, 4 um x-gap).

## What changed
- Variable row height: MOS segment h17 -> h12 (Wunit10 + S/D rails; to prove in
  detailed layout — 034 GDS row pitch was 24 um uncompacted, so h12 is an
  allowance, not measured). Segment widths unchanged: w=nf*(L+2.6)+3.4.
- Long arrays split: PCASC 4x m4/side, FOLD 4x m2/side, INP 2x m5/side,
  TAIL m3+m3, NCASC m3/side — segments fill gaps beside short rows.
- Aux area preserved, split into mirrored halves/quarters and placed in gaps:
  CHOP 340/side -> quarters, TRIM 289/side -> quarters, BIAS 255/side,
  CAP 1,248 -> 2 parallel mirrored halves 24x26 (symmetric, output route TBD).
- Mirrored half-layout: exact left-right symmetry about axis by construction.
  INP order a b | b a (ABBA). PCASC/FOLD segments distributed north/south —
  common-centroid is mirrored but vertical gradient risk remains; segment
  order must be checked in detailed layout. FOLD segments sit beside INP/CAP
  rows (NMOS beside PMOS rows = separate n-well islands, spacing sx).
- Search: zone-ordered skyline packing (PMOS north, INP/CHOP/CAP mid,
  NMOS/TRIM south), ~10k candidates per variant. Overlap-checked.

## Results
| Variant | W x H um | Area um2 | vs D3 | Empty | Spacing |
|---|---:|---:|---:|---:|---|
| D3 base (037) | 165.6x118 | 19,541 | — | 35.2% | h17, ch6, xgap4 |
| D3-tight bands only | 170.3x91 | 15,497 | -21% | 32.0% | ch3, xgap2, h13/14 |
| F1_strict3um | 154x87 | 13,398 | -31% | 23.6% | sx1.5, sy3.0 every row |
| **F2_target20 (pick, conditional)** | **154x82** | **12,628** | **-35%** | **19.0%** | sx1.5, sy2.0 |

Seg area F1/F2 = 10,231 um2 (h12 model; empty % not directly comparable to
D3's h17 seg area — area um2 is the honest comparator).

## Honest limit on ≤20%
3 um channel between every row alone is ~15% of height; with x-gaps and
raggedness, strict-3um floor is ~23.6% empty (F1). F2 reaches 19.0% only by
2 um vertical device spacing with 3 um routing channels routed OVER the
arrays in upper metal (standard analog practice, but nd1c/nd2c shielding and
coupling must be proven in detailed layout/PEX). If owner requires 3 um
clear between every row, F1 is the pick and ≤20% is not reachable at h12
without CAP overlay or smaller aux allowances. Band-only tightening (D3-tight)
fails at 32% — interlocking segments/aux in gaps is what closes the area.

Files: floorplan038.json (placed blocks both variants), floorplan038_search.py,
floorplan038_F1_strict3um.svg, floorplan038_F2_target20.svg (no dummy fill).
Next: owner pick F1 vs F2 routing assumption; schematic precision gates first,
then detailed layout of chosen floorplan, DRC/LVS/PEX/post-layout.
