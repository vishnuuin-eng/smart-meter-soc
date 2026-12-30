# Mission146 — SRAM (memory) module audit before optimisation

2026-12-30. Owner request: check memory modules first; after routing
completes we may get area, then optimise. No floorplan change, no DRT
rerun in this slice. No push, production HOLD, AFE not closed,
0 fully qualified.

Sources [M]: Mission145 RUN145 step-37 GRT DEF + after_grt.guide +
step-42 DRC report (504 violations, iter3), config145.yaml,
resolved.json, GF180 SRAM LEF. Mission143 PDN/drt_analysis and
Mission144 area hunt used as cross-checks. Estimates marked [E].
Machine-readable evidence: `sram146.json` (audit146.py regenerates
it + the no-fill drawing from the sources above).

## Plain verdict

**Owner intuition is right in sequence, but SRAM channels are not
where the area is.** The 12 macros are already tight, their channels
are working PDN/pin-escape corridors (not empty waste), and zero of
the 504 remaining DRT violations are in or near them. Truly
recoverable SRAM area after routing is about **0.03–0.07 mm2 [E]**,
not the full 0.137 mm2 of channel area, and taking it requires a
new floorplan + PDN + bus reroute — it cannot be harvested from a
finished route by deleting channels. Finish DRT first, then decide
with the routed wire/via occupancy in hand.

## Placement [M]

- 12 macros `gf180mcu_ocd_ip_sram__sram1024x8m8wm1`, 301.30x515.81 um
  each, total 1.865 mm2 (8 imem west 4 cols, 4 dmem east 2 cols;
  south row imem bank0 + dmem lanes0-1, north row imem bank1 +
  dmem lanes2-3).
- 6 cols x 2 rows, all orientation **N**, FIXED in DEF. Column pitch
  313.30 um (**12.0 um gaps**), row pitch 555.81 um (**40.0 um row
  gap**). Bbox x380–2247.8, y1230–2301.62 = 1867.8x1071.62 um =
  2.0016 mm2; bbox waste **0.1366 mm2** (vertical channels 0.0643 +
  row gap 0.0747, intersections counted once in waste).
- Margins: west macro edge sits on core edge x380 (0 um slack);
  east strip to core edge 672.2 um; south 40.0 um interface strip
  above analog top y1190; north strip 618.4 um to core edge.
- **Halo 10 um on every side** (FP + PDN, resolved.json). So the
  12 um vertical channels are entirely inside overlapping halos —
  no placement room there by construction. The 40 um row gap has a
  20 um centre strip outside halo, and it is **already reused**:
  279 logic-cell origins sit in the row gap (rows y1756–1776),
  9 of them at channel crossings. Row gap is not empty.

## Pins, obstructions, escape [M]

- LEF: **37 signal pins per macro, all on the south edge**, Metal2,
  y0–3 um, x-span 6.52–291.585 um (A[9:0], D[7:0], Q[7:0], WEN[7:0],
  CLK, CEN, GWEN). No signal pins on north/east/west edges.
  VDD/VSS are M1/M2/M3 tab/rail shapes spanning the macro bbox
  (248 / 375 LEF rects). LEF OBS covers the macro on Nwell/M1/M2/M3.
  **No SYMMETRY declared in LEF** — mirrored orientations are not
  declared legal.
- DEF blockages: 24 SRAM routing blockages = Metal2 + Metal3 over
  every macro from y+3 um (above the south pin strip) to macro top.
  Metal4/Metal5 are open over macros and are load-bearing (below).
- Escape geometry follows from south pins: south row escapes south
  into the 40 um interface strip; north row escapes south into the
  40 um row gap. Both rows' power tabs face north (south row into
  the row gap, north row into the north strip). The row gap is
  therefore simultaneously north-row pin escape + south-row power
  access + logic-cell reuse. It is a working corridor.

## PDN in the channels [M, DEF special nets]

- Every 12 um vertical channel carries a manual M4 VDD/VSS strap
  pair (1.6 um wide each, centres channel-centre ±1.65 um, outer
  edges ±2.45 um, 3.55 um clearance to each macro edge), continuous
  y1190–2330, with M5 bridges + Via4 at macro bottom/top straps and
  at pdngen horizontal straps. Measured in DEF: VDD M4 clipped
  length in channels 5,436 um, VSS 4,366 um; 73 VDD + 88 VSS vias
  inside vertical channels.
- Row gap carries the M5 strap pair (centres y1764.16/1767.46,
  ~17.6 um clearance to each macro row) plus M1 rail segments:
  VDD/VSS M5 clipped length ~3,117/3,114 um across the gap,
  174 VDD + 153 VSS vias in the gap.
- This PDN is what connected the SRAM islands in Mission143
  (PSM VDD 300 / VSS 226, pad-ring class; all 12 macros in main
  grid). Narrowing channels breaks these straps first, before any
  signal-routing effect.

## Bus routes (GRT guides) [M]

- 225 SRAM-connected nets, 444 signal-pin connections in DEF.
  Guide rects: M4 1,665 / M3 1,304 / M2 1,134 / M1 593 / M5 501.
- Over macro interiors, guides are almost all M4/M5 (950 + 300
  rects) — upper-metal overflight is how the bus crosses the SRAM
  block. M2/M3 guide rects touching macro bbox (484/449) are the
  south pin-strip escape, not interior routing (blockages above).
- Row gap guide traffic is heavy: 198 nets touch it on M2, 168 on
  M3, 169 on M4 (north-row escape). Vertical channels carry little
  signal guide traffic (M5 104 nets overflight; M2 only 2 nets) —
  they are PDN corridors, not signal corridors.
- Guides are global-route rectangles, not detailed wires; final
  wire/via occupancy per channel is only known after DRT completes.
  That is exactly the measurement to take before shrinking anything.

## DRT violations vs SRAM [M, Mission145 iter3, 504 total]

- Inside SRAM macros: **0**. Vertical channels: **0**. Row gap:
  **0**. South interface: **0**. Analog voids: **0**.
- North of SRAM: 436; east strip: 51 (regions overlap NE count);
  north-east corner x>=2500,y>=2500: **297**. By layer M2 454,
  M3 25, M4 24, M5 1; shorts 386, spacing 87, spacing-range 31.
- Distance to nearest SRAM macro: **498 of 504 are >160 um away**;
  only 6 within 160 um, none within 20 um. No violation source
  names an SRAM instance.
- Cross-check Mission143 iter1 (3,883): same geography — channels
  0, row gap 7, macro interior 3, 77% >160 um from SRAM. SRAM
  placement is refuted as a DRT cause in both runs.

## Optimisation options after routing [E]

Area freed = bbox shrink only; it becomes logic area only in a
re-floorplanned, re-placed, re-routed iteration. Density effect
quoted against Mission143 baseline (cell 1.272, free 2.274 mm2,
0.560) for comparability.

1. **Row gap 40 -> 24 um: +0.0299 mm2** (density ~0.553).
   North-row pin escape + M5 pair + 279 gap logic cells must be
   reworked; halo centre strip vanishes (24-20=4 um), so gap logic
   is displaced north/east. Risk medium. PDN strap redo required.
2. **Column gap 12 -> 8 um: +0.0214 mm2; 12 -> 4 um: +0.0429 mm2**
   (density ~0.555 / ~0.550). M4 pair span is 4.9 um edge-to-edge;
   at 8 um gap clearance falls to ~1.55 um/side, at 4 um the pair
   does not fit — PDN must move over macros or to fewer channels,
   re-opening the Mission143 island problem. Risk medium-high.
3. **Combo row24 + col8: +0.0510 mm2; row24 + col4: +0.0721 mm2**
   (density ~0.548 / ~0.543). This is the realistic ceiling of
   SRAM-only recovery — about one quarter of the +0.269 mm2 needed
   for 0.50 density. Not a standalone DRT fix.
4. **Channel reuse without shrink: ~0 mm2 new.** Row-gap centre is
   already logic-filled; vertical channels are halo + PDN. Putting
   logic rows in widened channels (Mission143 locality lever) is
   area-neutral redistribution, not recovery.
5. **Mirror north row (pins north): not legal as-is.** No LEF
   SYMMETRY; GDS orientation legality, well/tap and PDN all
   unproven. Even if legal, north pin escape consumes north-strip
   area, so net gain is only row-gap shrink minus escape reserve.
   Do not plan on it without foundry/PDK confirmation.
6. **Rotate macros 90 deg: worse.** 4x3 rotated bbox ~2099x984 um
   = 2.065 mm2 > current 2.002 mm2, pins on east/west edges.
   Rejected on arithmetic.
7. **Placement shift: no gain.** West is on the core edge; shifting
   east/north narrows the strips where 504 violations actually are;
   shifting south eats the analog guard/interface. Splitting
   columns for a logic pocket is area-neutral locality work.

## Recommended sequence

1. **Finish DRT iterations first** (504 and falling fast at iter3;
   violations are north/east M2 pin access, not SRAM).
2. On the routed result, measure actual detailed wire/via occupancy
   in row gap + channels and PDN via counts — the true spare
   capacity, replacing guide estimates.
3. Only then, if density relief is still needed, take SRAM combo
   (option 3) as one ingredient beside logic/analog levers, with
   PDN redesign budgeted. Do not shrink SRAM gaps expecting the
   north-east violations to move — geography says they will not.

Honest limits: guide-based bus numbers are pre-DRT; no routed DEF
exists yet for Mission145; halo/PDN clearances are config/DEF
measured, EM/IR on channel straps not re-run here; mirror legality
is "not declared", not "proven illegal". Production HOLD.
