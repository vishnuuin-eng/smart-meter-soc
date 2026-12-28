# Mission119 block 2/3 — DAC layout compaction (const + PTAT)

Production HOLD. No push. Mission118 files unmodified. Same schematics,
same device total W/L, same segment ordering/CC as 118 (augmented
netlist diff vs 118: only dummy-poly fields added, no device change).
Stack note retained from 118: MIM M3/M4 + ppolyf_u_3k verified at
4LM / mim_option=B / poly_res=3k; 5LM integration would need MIM redraw.

## Results (before -> after)

| cell | 118 W x H um | 118 area | 119 W x H um | 119 area | delta | AR 118->119 | DRC geom | LVS |
|---|---|---|---|---|---|---|---|---|
| CONST | 258.95x386.70 | 100,137 | 241.13x309.31 | 74,583 | -25.5% | 0.670->0.780 | 0 | PASS |
| PTAT | 240.80x179.13 | 43,135 | 221.74x146.68 | 32,525 | -24.6% | 1.344->1.512 | 0 | PASS |
| combined stacked | 258.95x575.83 | 149,111 | 241.13x465.99 | 112,364 | -24.6% | 0.450->0.517 | — | — |

DRC foundry deck variant=B: geometry clean both. Density-only, no
fills: const 9 (DCF.1a x3, DCF.1b, M1.4, M2.4, M3.4, M4.4, MT.3),
PTAT 8 (DCF.1a x3, M1.4, M2.4, M3.4, M4.4, MT.3). 118 was 13 / 7.
LVS foundry deck (4LM, 11K, mim B, poly_res=3k): both
"Congratulations! Netlists match."

## Where the area went in 118, what was compacted

1. Bus channels: 1.0 um pitch + 3.2 um pad + small-net padding per
   band (~145 um of const height). Now M3 bus pitch 0.75 (w0.44,
   space 0.31 > 0.28 rule), channel offset 1.0, top pad 1.4, with
   per-band min_channel enforcing NWELL/implant clearance and
   MIMTM.1 (M3 >=1.2 from MIM plate) at the cap band.
2. Spine: M4 trunk pitch 1.1 -> 0.92 (w0.44, space 0.48 > MT.2a
   0.46 for 11K top metal; short trunks extended to >=1.8 um for
   MT.4 min area). Spine offset row_right+6 -> +2.8, guard frame
   +6 -> +2.8, origin x0 8->7, y0 10->8.
3. Resistor serpentine pitch 2.8 -> 2.3 (PPLUS gap 0.5 > 0.4,
   SAB gap 0.74 > 0.42): Rref field 117.6 -> 96.6 um tall.
   Rref column gap 8 -> 2 (same-potential NWELL).
4. NWELL/implant shrink: NWELL side overlap 2.0->1.2 (rule 0.43),
   top Wmax+4 -> Wmax+1.7, bottom -4.2 -> -3.7; implant extension
   1.0 -> 0.5. Item gap 6 -> 3.9 (NWELL gap 1.5 > 1.4 diff-pot),
   NMOS-NMOS gap 2.5. Cascode group offset kept 5.2: 3.7 and 4.5
   were tried and measured to cause LVS well shorts (c7-vss,
   d2-d5, nbd-vss) — retained at 118 value, do not retry blindly.
5. Band merging / strip filling (no empty bands): output sink moved
   beside segment row A; compensation composite compacted
   (50x21 -> 44x14) beside segment row B; every remaining strip
   filled with tied-vss dummy poly field (pitch 2.3, density +
   matching environment, no device markers so nothing extracts —
   dummy resistor chains were tried first and fragmented in LVS
   extraction with floating nodes, measured and replaced).
   Row widths now const 168-203, PTAT 189-192 (uniform rectangle).
6. Tap terminals: M1 jog up from tap rail so M2 stubs start inside
   the band (below-band tap stubs collided with previous band
   channel stubs, M2.2a measured, now clean).

Alternatives considered and rejected with numbers: switch row moved
to cascode band (saves ~6 um H, costs +9 um W, area worse);
XCgp reshaped 125x32 with comp beside it (area worse, cap shape
change); Rref 4-column refold (292 um wide, area worse); stacked
amp/bias column beside Rref (stub-x density makes M2 stub shorts
unavoidable in this routing architecture, measured minsep 0);
two-column floorplan (width growth outweighs height saving at
these channel net counts). Chosen shape: single column of filled
bands, width set by ATT_SW row (202.65) / RREF row (203.05),
height set by Rref field + 7 signal bands. AR 0.78 const is the
area optimum found; forcing AR~1.2 via two columns increased area.

## Layout-agent plan — CONST DAC

Sizing (total W/L, unchanged): seg unit 12/4, counts k0..k7 =
1,1,1,1,2,4,8,16 fingers (k0-k2 single W1.5/3/6); cascode L1 same
widths grouped by segment, own NWELL bulk=dk, order
[1,3,5,7,6,4,2,0]; att/dump ABBAABBA 4x18/6 + cascode 4x18/3;
switches L1 W2/2/2/2/4/4/8/8 pairs; stand 6x14.705/6 + casc 2x9/3;
out 2x9/6 + 2x9/3; amp pair ABBA 2x10/2, mirror 10/2 x2;
Rref ppolyf_u L4514 W1 = 80x56.425, 2colx40; Rbias 3k L720 =
36x20; Rz 3k L33 (99k); XCgp MIM 160x25 (8pF); XCmil 12.5x2 (50fF,
118 reshape retained).
Matching/CC/dummy/guard: segment S=[7,6,7,5,7,6,7,4,7,6,7,5,7,6,7,
2,0,3,1,reverse] folded two rows, k4-k7 coincident 2D centroid
(asserted), dummies both row ends; att/dump A/B centroids coincident;
amp pair ABBA; resistor dummy segment both ends of each column,
ntap columns both sides, bulk vdd; dummy poly fields in strips;
guard ring frame tied vss around cell.
Signal flow (bottom->top): RREF_RBIAS_DUM (104.8) -> AMP_REF (21.4)
-> STAND_BIAS (22.7) -> XCGP (30.8) -> OUT_SEG_A (23.7) ->
SEG_B_COMP (24.7) -> SEG_CASC (29.0) -> ATT_SW (42.2). Servo loop
(Rref/amp/gp cap) low, segment array mid, cascode+switch/att top
so s/sb trunks are short at top edge.
Routing: M2 stubs (w0.4, x-sep >=0.72 checked), M3 buses pitch
0.75, M4 spine 29 tracks pitch 0.92 at right, pins at trunk tops.
Sensitive gp/vr/gpd/gpc cross bus channels on M2/M3 (retained).
Density (merged layer/bbox): COMP 15.4%, POLY 18.1%, NWELL 33.0%,
M1 7.9%, M2 3.9%, M3 13.2%, M4 6.8%. No max-density violation;
min-density DRC listed above (fills are integration step).

## Layout-agent plan — PTAT DAC

Sizing: seg unit 16.4/20, counts k0..k5 = 1,1,1,1,2,4 (k0-k2
W2.05/4.1/8.2); cascode L1 grouped order [1,3,5,4,2,0]; att/dump
ABBA as const; switches W2/2/2/4/4/8; stand 13.13/40 single finger
+ dummies (dummy cost is L40 pitch, retained), casc 13.13/2;
out 9/6 + 9/3; nbc bias 1.7/2, 1.7/1, 3/1, 3/2.
Matching/CC/dummy/guard: S=[5,4,5,2,0,3,1,5,4,5] folded, k4/k5
centroid coincident (asserted), dummies row ends; ABBA att/dump;
dummy poly strips; guard ring vss.
Signal flow: SEG_A (23.8) -> SEG_B (23.8) -> CASC_SW (42.1) ->
ATT (25.3) -> STAND_OUT (21.5). Segment array low, cascode/switch
mid (t/tb spans short), att + standing/output top at vref edge.
Routing: same architecture, spine 22 tracks pitch 0.92.
Density: COMP 34.1%, POLY 28.1%, NWELL 33.6%, M1 8.4%, M2 4.8%,
M3 10.4%, M4 2.3%.

## PEX (analytic estimate, honest limit)

No foundry PEX deck in open GF180MCU PDK (LVS deck has no parasitic
option — checked). Routing lengths exact from generator; caps with
assumed coefficients M2 0.18 / M3 0.16 / M4 0.14 fF/um incl fringe
(pex119.py, pex119.json). Total routing cap: const 3,574 fF,
PTAT 2,137 fF. Sensitive nets const: gp 113, vr 113, gpd 96,
gpc 126, vref 108, gn 132, nbc 165 fF. PTAT: pg 116, vbc 68,
gn 51, nbc 59, na/nb ~81 fF. Estimate only, not signoff; coupling
(not just grounded cap) not modelled.

## Post-layout sim (tt27, analytic caps, sim119.py)

Const, vref=1.216 forced, s7 on, vdd ramp, tran to 3 ms:
schematic gp 2.511612 / vr 1.216100 / gpc 1.700346;
with PEX caps gp 2.511612 / vr 1.216100 / gpc 1.700345 — DC
operating point unchanged (caps), i(vref) still settling at 3 ms
both (159.9 vs 189.5 nA, Rz/XCgp tau ~0.8 ms tail; DC op
schematic i(vref)=172.9 nA, i(vdd)=-10.39 uA).
PTAT, pg=2.36 vbc=1.70 t5 on, op: i(vref) -38.6 nA sch vs
-47.2 nA pex (solver/gmin spread, caps do not affect DC),
i(vdd) -3.657 vs -3.646 uA, nbc 1.543084 both.
No PVT/MC post-layout, no antenna/EM/IR — retained.

## Retained limits

NMOS cascode bulk=vss as-laid (118 convention); XCmil reshape;
4LM stack note above; density fills not drawn; routing is
bus/spine style not hand analog routing; cascode centroids spread
by well group; Rref centroid not adjacent to amp pair (vr via
spine); trim register/level shifters not drawn; production HOLD.

## Files / rerun

gen119_dac.py, bg119_dac.gds (BG119_DAC_CONST/PTAT/COMBINED),
info119_dac.json, bg119_dac_{const,ptat}_augmented.spice,
run_verify119_dac.sh (DRC+LVS logs/lyrdb/lvsdb/extracted),
pex119.py/json, sim119.py + sim decks/logs, draw119_dac.py,
bg119_dac_nofill.png/.svg (also ~/workspace/bg119_dac_nofill.png).
```
~/workspace/tools/klayout030-venv/bin/python gen119_dac.py
bash run_verify119_dac.sh
~/workspace/tools/klayout030-venv/bin/python pex119.py
python3 sim119.py
~/workspace/tools/klayout030-venv/bin/python draw119_dac.py
```
