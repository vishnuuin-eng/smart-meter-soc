# Mission 161 — Corner-fill + spacing cleanup (from Mission 160)

Date: 2027-01-01. Scope (owner): corner-fill ECO for width necks +
spacing cleanup, preserve 47/47 nets, 0 shorts, antenna 0. No BG change,
no density fill, no push. Candidate only — production HOLD, 0 blocks
fully qualified, staged local.

## Plain verdict

**DRC 1179 → 319. Width violations 855 → 13, antenna 0 preserved,
47/47 nets terminal-clean, 0 short pairs preserved. Not DRC-clean;
LVS still mismatches (mapping/rail freezes, unchanged class).**
This is a layout-ECO/test result, not a chip pass; not signoff geometry.

## Mechanism found

Staircase jogs (0.6 µm pitch, offset segments) leave a diagonal neck at
each jog reflex corner: edge-pair offset 0.22 µm (M5, diag 0.31 < MT.1
0.44) / 0.16 µm (M3/M4, diag 0.23 < 0.28). Arbitrary-size corner squares
make it worse (measured: s=0.12 → DRC 2971, s=0.16 → 3216, s=0.44 →
10471 incl. offgrid) because each square creates two new necks.
The fix is **exact notch fill**: square side = min adjacent edge length
(= notch depth, 0.22 M5 / 0.16 M3-M4), which straightens the jog edge.

## Corner fill (corner161.py)

- Reflex vertices of top-cell M3/M4/M5 polygons; only near-square
  notches ≤0.30 µm (adjacent-edge ratio ≤1.5): 984 fills
  (638×0.22, 235×0.16, 97×0.18, 14 other), 3739 non-jog reflex skipped,
  6 no-net skipped, 0 guard-rejected.
- Guard: fill square keeps ≥ min spacing (M3/M4 0.28, M5 0.46 µm) to
  other-net top rects (geometry161.json) and to subcell block-metal
  bboxes on the same layer. No fill overlaps another net (probe-checked).
- Second pass adds 0 fills (idempotent).
- Corner-stage DRC: **334** (width MT.1 400→6, M4.1 351→5, M3.1 104→0;
  spacing unchanged M4.2a 185, MT.2a 14; antenna 0).

## Spacing cleanup (spacing161.py, notch 0.08 µm)

Channel markers only (inside-block untouched, pre-existing):
- MT.2a parallel gaps 0.40 < 0.46: shave 0.08 off first edge (7 cuts).
- M4.2a diagonal corner pairs: 0.08 µm square notch at corner tip
  (15 cuts), coordinates rounded to 0.01 grid (unrounded = 4 offgrid).
- Sweep: notch 0.06 → 361, **0.08 → 319**, 0.10 → 319, 0.12 → 330
  (via-enclosure), 0.20 → 342. Second iteration → 332, rejected.
- Result: M4.2a 185→175 (channel 15→5, inside-block 170 unchanged),
  MT.2a 14→7 (channel 7→0, inside-block 7 unchanged), width +2
  (MT.1 6→7, M4.1 5→6) from notch steps. Net −15.

## Final DRC (GF180 variant D, no fill) — 319

| Rule | 160 | 161 | Note |
|---|---|---|---|
| M4.2a spacing | 186 | 175 | 170 inside block (pre-existing), 5 channel |
| DCF.1a/b density | 109 | 109 | expected, no fill by scope |
| MT.1 width | 400 | 7 | exact notch fill |
| MT.2a spacing | 14 | 7 | all inside block |
| M4.1 width | 351 | 6 | exact notch fill |
| M3.1 width | 104 | 0 | |
| M3.2a / ANT | 0 / 0 | 0 / 0 | antenna preserved |
| V4.2a/V4.3b/V3.4a | 7 | 7 | 5 skipped via pads (160) |
| singles (M1.4…MT.4) | 8 | 8 | |
| **Total** | **1179** | **319** | density 109, antenna 0, geometry 210 |

Residual geometry is dominated by inside-block M4.2a spacing (170,
block-internal/stub-over-block, pre-existing since 158) — fixing it
needs block/stub changes, out of this scope (BG unchanged). Channel
residual: spacing 5, width 13, via-enclosure 7, singles 8.

## LVS / coupling

- Deep LVS: **netlists don't match** — same class as 160: assumed net
  mapping (VDAC=VREF, COMP inn=VCM, PB groupings, clock mapping,
  AVDD_AFE = LDO 2.493 V rail freeze unconfirmed, CLK v16 source owed)
  and/or top-port labelling. Connectivity unchanged (47/47, 0 shorts;
  fills same-net, notches remove ≤0.08 µm edge metal, no wire cut
  through: shave depth 0.08 on ≥0.44 µm trunks, notch 0.08 on
  ≥0.32 µm wires). Not an LVS pass. `extracted161.cir` retained.
- BG coupling: clock-net fills (130) are ≥2.44 µm from VCM and
  ≥3.64 µm from VREF rects (same layer), so the 158/160 first-order
  estimate (clock→VREF 24.70 fF, clock→VCM 4.26 fF, upper-bound, no
  shield credit) is materially unchanged. Not signoff PEX; no ripple
  claim. Mission 140 BG-internal 1.087 fF / 269.5 µVpp internal-only.

## Honest limits / next steps

1. DRC 319 remains: density 109 (fill after routing, owner sequence),
   inside-block spacing 177 (needs block/stub ECO decision), channel
   width 13 / spacing 5 / via-enclosure 7 / singles 8.
2. LVS mismatch stands until mapping/rail freezes resolve (owner
   choice: freeze mapping/rails + LVS audit).
3. AVSS east interface at x2448 (160) must enter pad map or AVDD jogs.
4. Signoff RC/PEX, EM/IR, post-layout PVT/MC/noise remain owed.
5. Staged local only; not pushed (155–159 pushed earlier at owner
   direction; 160–161 unpushed).

## Deliverables

- `analog161_corner.gds` — 160 assembly + 984 exact notch fills
- `analog161_routed.gds` — corner + spacing notch/shave, no fill
- `analog161_routed_nofill.png` — no-fill drawing from actual GDS
- `analog161_augmented.spice`, `route161.json`, `geometry161.json`,
  `corner161.json` (984 fills with net/layer/size)
- `corner161.py`, `spacing161.py`, `render161.py`, `run_verify161.sh`,
  `classify_drc161.py`, `probe161.py`
- `drc161_corner.log/.lyrdb`, `drc161.log/.lyrdb`,
  `drc161_classified.txt`, `lvs161.log`, `extracted161.cir`
- `probe161.py` asserts 47 nets, 47 clean, 0 short overlaps incl.
  corner fills vs other-net rects, no floating shields, deliverables.
