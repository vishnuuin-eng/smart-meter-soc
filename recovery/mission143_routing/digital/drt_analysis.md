# Mission143 DRT violation geography / root-cause analysis

2026-12-29. Read-only analysis; running RUN143_DRT0 openroad process not
touched, nothing pushed. Production HOLD unchanged, no DRC-clean claim.

Sources: `REPORT.md`, `pnr/run143_drt6.log`, `pnr/run143_drt1.log`
(identical iter0/iter1 numbers to DRT6 — same post-GRT state),
`pnr/runs/RUN143_DRT6/42-openroad-detailedrouting/drt-run-0/chip_pads.drc-1.rpt`
(3,883 violations with coordinates = end of DRT iter1),
`pnr/config143.yaml`, step-37 GRT DEF + `after_grt.guide`, GPL/DPL logs.
RUN143_DRT1/DRT0 `drt-run-0/` dirs are empty (no report yet; DRT0 still
running at analysis time), so all geography below is iter1, not iter0.
Iter0 geography may differ in detail; the iter0 report from DRT0 should
be checked against this when it lands.

## Plain verdict

The violations are **not** in the SRAM channels and **not** at the analog
north edge — the two places REPORT.md guessed from tile bands. They are
diffuse Metal2 pin-access/local-routing conflicts across the only places
standard cells can go: the north strip and the east strip (an L around
the SRAM block + analog envelope), plus one sharp, fixable cluster at
the NE core edge where signal M4 tracks are squeezed into the gap
between the manually extended east PDN ring bands. Root cause of the
diffuse part is arithmetic: 1.27 mm² of logic in 2.27 mm² of free area
is a minimum feasible density of 0.560 everywhere, with no whitespace
anywhere to absorb M2 track conflicts at 0.56 µm pitch (= min width +
min spacing, zero slack). GRT "congestion 0" does not contradict this:
GRT capacity is modelled on 8.4 µm gcells and does not see pin-access
track conflicts; GPL routability congestion top-0.5% was 1.04–1.12.

More DRT iterations will not fix it: iter1→iter2 removed only ~5%
(3,883 → 3,680 at 60% of iter2). Extrapolating, iter6 lands near
~3.2k, not zero.

## Breakdown by type / layer (measured)

Iter0 (log table, total 11,513 incl. recheck; headline 8,837 excludes
the 2,676 recheck entries):

| Type | M1 | Via1 | M2 | Via2 | M3 | Via3 | M4 | M5 |
|---|---|---|---|---|---|---|---|---|
| Short | 0 | 27 | **4,917** | 0 | 515 | 1 | 81 | 13 |
| Metal Spacing | 31 | 0 | **3,110** | 0 | 59 | 0 | 29 | 3 |
| Recheck | 48 | 0 | 1,767 | 0 | 778 | 0 | 78 | 5 |
| Cut Spacing / NS / SpacingRange | 0 | 17 | 16 | 2 | 4 | 2 | 10 | 0 |

Iter1 (drc-1.rpt, 3,883 — parsed, matches log table exactly):

| Type × layer | Count | % |
|---|---|---|
| Short, Metal2 | 2,385 | 61.4 |
| Metal Spacing, Metal2 | 1,258 | 32.4 |
| Short, Metal3 | 91 | 2.3 |
| Short, Metal4 | 49 | 1.3 |
| Metal Spacing, Metal4 | 26 | 0.7 |
| NS Metal M2 / SpacingRange / Recheck / Cut | 24/22/8/3 | 1.5 |

By layer: **Metal2 3,686 (94.9%)**, Metal3 108, Metal4 80, Metal1 6,
vias 3. Median violation bbox is 0.28×0.28 µm on M2 (one min-width
track sliver) — these are adjacent-track conflicts, not wide-geometry
errors. Source classes: net+net 67%, single-net (self/pin-shape) 13%,
inst+net (cell pin shape vs routed net) 9%, VDD/VSS-involved 9%
(345 entries; VDD 201, VSS 144), clock nets 91 entries (2.3%).
2,233 unique source strings, worst pair only 14 entries; 1,731 distinct
10 µm cells — diffuse, not a few hotspots. Only 22 violations sit in
1 µm cells with ≥10 entries.

Context numbers: GRT usage M2 35.1% / M3 40.9% / M4 10.4% / M5 10.1%,
congestion 0; guide rectangles M1 128k / M2 170k / M3 82k / M4 20k /
M5 4k; DRT wirelength M2 0.94M / M3 1.14M / M4 0.87M / M5 0.53M µm;
vias Via1 143,789 / Via2 140,243 / Via3 24,525 / Via4 6,878. Every net
must enter/exit pins on M2 (`RT_MIN_LAYER: Metal2`), so M2 carries all
pin access plus through-traffic while M4/M5 are ~90% empty at GRT level.

## Geography (iter1, 3,883; mutually exclusive regions, measured)

| Region | Count | % |
|---|---|---|
| North of SRAM, y>2302, x≤2248 (excl. eFuse) | 1,892 | 48.7 |
| East strip, x>2248, SRAM band y1230–2302 | 1,014 | 26.1 |
| NE, x>2248, y>2302 | 734 | 18.9 |
| SE strip, x>2726, y<1230 | 180 | 4.6 |
| Analog north-edge sliver, y1190–1230 | 47 | 1.2 |
| SRAM 40 µm row gap | 7 | 0.2 |
| SRAM macro interior | 3 | 0.1 |
| Analog envelope interior | 3 (M4) | 0.1 |
| eFuse reserve interior | 0 | 0 |
| **SRAM 12 µm vertical channels (exact, ±5, ±10 µm)** | **0** | **0** |
| Outside core / pad ring | 3 | 0.1 |

Distance to nearest SRAM macro: inside 3, <20 µm 26, 20–80 µm 310,
>160 µm 2,975 (77%). Widening SRAM channels would waste area and fix
nothing — explicitly not a lever. Same for the analog north edge
(47 entries, 1.2%) and eFuse interior (0).

Heatmap, 254 µm bins over core [380,380]–[2920,2920], rows top→bottom
(eFuse hole visible at y2666, x1904–2158 bin = 0; SRAM/analog block
visible as zeros SW):

```
y2666  154 154  84 115 134  61   0  54  77 308
y2412  214 173  77 139 107 131  26  77 128  44
y2158   43  63  24  45  39  40  43  56  54  43
y1904    0   0   0   0   0   0   0  92 128  37
y1650    2   1   2   0   0   0   4 129 197  89
y1396    0   0   0   0   0   0   0  44  45  54
y1142   3   0   2   3   1   2   6  45  45  89
y888     0   0   0   0   0   0   0   0   0  66
y634     1   0   0   0   0   0   0   0   0  56
y380     0   0   0   0   0   0   0   0   0  30
```

Standard-cell origins (step-37 DEF, 36,034 logic cells) show the same
L: north 14,936 + NE 5,869 + east strip 11,109 + SE 2,471 + analog-N
sliver 1,150 + SRAM band 499. Local density is uniform ~0.55 in every
free bin (GPL target 0.35 was auto-raised to the 0.560 minimum
feasible; cell area 1,271,580 µm² / free area 2,274,085 µm²). There is
no low-density region to spread into — the L is full.

### The one sharp cluster: NE core edge (fixable)

333 violations (8.6%) have x>2900, i.e. within 20 µm of the east core
edge; 286 of them at y>2700. This includes 71 of the 80 Metal4
violations. Mechanism, measured from the report + `pdn_cfg143.tcl`:
the manual east PDN ring extension puts M4 bands VDD x2909.84–2913.84
and VSS x2915.84–2919.84, y2700–2914.48. The 2 µm gap between bands
admits exactly one M4 signal track at x≈2915.5 whose wire edge touches
the VSS band (violation bboxes x2915.78–2915.84, long vertical slivers
vs net:VSS, e.g. net1523/net1524/cic_v nets), plus M2 pin-access
conflicts for the edge column of cells (511 logic cells with origin
x>2900) and east LCD pad nets funnelling through the same column.
North edge by contrast: only 13 violations within 20 µm of y2920.

## Root causes, ranked

1. **Density arithmetic (diffuse ~90%).** Logic 1.27 mm², free area
   2.27 mm², min feasible density 0.560 vs target 0.35. At 0.56 µm
   M2 pitch = width+spacing, any pin jog/via enclosure steals a
   neighbour track. DPL legalization displacement was small (avg
   1.8 µm) — placement is legal, just full. Repair buffers add to it:
   `repair_design` inserted 3,517 buffers (3,268 buff_2 in DEF) for
   slew/fanout at a 100 ns clock period where slack is enormous.
2. **M2 through-traffic.** `GRT_LAYER_ADJUSTMENTS [0,0.5,0.5,0,0]`
   already halves M2/M3 GRT capacity, yet guides are still 170k M2 vs
   20k M4 / 4k M5 rects and M4/M5 usage is ~10%. Long nets that could
   ride M4/M5 (incl. over SRAM/analog, already allowed) still spend
   M2/M3 length in the crowded L. (M4/M5 obstruction variant DRT8
   proved the converse: blocking M4/M5 over analog/eFuse → GRT
   congestion 1,097. Upper layers are load-bearing.)
3. **East-edge PDN trap (sharp 8.6%).** Manual M4 ring bands inside
   the placement/routing area at x2909.84–2919.84, y2700+, with a
   one-track gap that DRT keeps trying to use; edge cell column +
   east pad nets compete for the same M2 tracks.
4. **L-shaped floorplan locality.** SRAM NW + analog S forces
   east–west traffic over/around the SRAM block into the east strip
   and north strip; eFuse reserve (464×366 µm = 0.170 mm²) punches a
   hole in the north strip. Neither shows violations inside — the cost
   is detour length and pin-access crowding around them, secondary to
   (1).
5. **Not causes (measured):** SRAM 12 µm channels (0), analog north
   edge (47), pad ring (3 outside core), clock routing (91 entries),
   antenna jumpers (29), cut/via spacing (3). DRT iteration count is
   not a cause either — convergence has stalled at ~5%/iter.

## Ranked levers with expected effect

Effects are estimates unless marked measured; each should be A/B'd with
an iter0-only DRT (~20 min) against the 8,837 / table-11,513 baseline
before committing to a full run.

1. **East-edge trap fix (cheap, do first).** M4 (and M2/M3) routing
   obstruction over x2908–2920, y2690–2920 (ring bands + gap), or move
   the manual east bands east of x2920 into the pad-ring area if pad
   fingers allow; plus a placement blockage trimming the NE edge
   column (x>2880, y>2700). Expected: removes most of the 286-entry
   NE cluster and ~71 M4 violations, minus reroute spill west —
   net −150 to −300 at iter1 scale (measured cluster size; net effect
   estimated). Also add the symmetric M4 obstruction over the north
   ring bands y2906–2920 as cheap insurance (only 13 entries now).
2. **Push long nets up: GRT layer adjustments.** Try
   `[0, 0.75, 0.5, 0, 0]` and `[0, 0.85, 0.65, 0, 0]` (M2/M3 capacity
   cut harder; M4/M5 untouched), keep `RT_MIN_LAYER Metal2` for pin
   access. M4/M5 have ~90% GRT headroom (measured). Expected: M2
   through-traffic drops, pin stubs keep M2; plausibly −20–40% M2
   violations (estimate — the single most informative A/B). Watch via
   count, antenna repairs, and M4 collisions with PDN straps / the
   east trap (do lever 1 first or together). Clock min layer M4 is a
   minor add-on (≤91 entries involved).
3. **Cut repair-buffer inflation.** At 100 ns period, relax
   `MAX_FANOUT_CONSTRAINT` 20→40 and slew/cap repair margins, or
   disable buffer insertion in repair_design/resizer hold repair
   beyond what's needed at ss. 3,517 inserted buffers ≈ 3% of cell
   area plus their pin access (measured count; area share estimated).
   Expected: density 0.560→~0.545 and fewer M2 stubs; small but free.
   Verify ss slew/hold after — STA ss/ff post-route is still owed.
4. **Free real area (the only lever that changes the arithmetic).**
   Density targets need free area: 0.50 → +0.27 mm², 0.45 → +0.55 mm²,
   0.40 → +0.90 mm² (measured arithmetic from GPL areas). Options:
   (a) reclaim part of the 30 µm core inset on east+north only
   (+0.15 mm² → density 0.524; full perimeter +0.31 mm² → 0.492, but
   the inset exists because of DRT-0218 guide disconnects at pad-ring
   tiles — retest, don't assume); (b) shrink/move the eFuse reserve
   if the real macro is smaller than 464×366 µm (up to +0.17 mm²);
   (c) logic area reduction in synthesis (6,118 dfxtp flops, wide
   metrology/CIC datapaths — owner-level); (d) bigger die / smaller
   analog envelope (owner-level; note A134 drawn analog 2475×808 µm
   is already wider than the 2346×810 µm obstruction, so (d) likely
   goes the wrong way). Expected: density 0.56→0.50 is the regime
   where M2 pin access usually stops being the binding constraint —
   necessary, probably not sufficient alone.
5. **Locality redistribution (no area change).** Widen inter-SRAM
   channels to hold stdcell rows (shift SRAM east, east strip
   narrows by the same area) and/or split SRAM columns so logic sits
   between macro columns instead of only in the L; block placement in
   the 40 µm analog-N sliver (1,150 cells, 47 violations) and push
   those cells north. Expected: shorter average nets, less east-strip
   funnel; −5–15% (estimate), at floorplan rework cost. Do after
   1–3 A/Bs show how much is locality vs density.
6. **DRT settings (weak).** More opt iters: measured −5%/iter and
   falling — iter6 ≈ 3.2k, never zero; not a fix. Keep
   `DRT_SAVE_DRC_REPORT_ITERS: 1` so every A/B yields geography.
   Cell padding (`CELL_PAD`) is counterproductive here: +2 sites on
   ~16-site average cells raises effective density ~12% with no free
   area to pay for it.

Suggested experiment order (each iter0-only, ~20 min, same post-GRT
state where possible): (i) lever 1 obstruction only; (ii) lever 2
adjustments [0,0.75,0.5,0,0]; (iii) 1+2 combined; then decide on
area (lever 4) with measured deltas. Success criterion to continue:
iter0 headline well under ~4k; if 1+2 only reach ~6–7k, density/area
is confirmed binding and floorplan/die decisions are owed before more
routing runs.

## Caveats

- Geography is iter1 (3,883); iter0 (8,837) geography is not yet on
  disk (DRT0 running, DRT1 report dir empty). Tile-band progression
  in the log (jumps at 20–30/50–60/70–80/90–100%) is TritonRoute tile
  order, not geography — do not reuse REPORT.md's channel/east-strip
  guess; east strip is confirmed, channels are refuted.
- Region counts use violation bbox centres; macro/channel geometry
  from config143.yaml. Cell counts use DEF origins (tap/filler
  excluded by parse; 36,034 logic cells).
- Expected effects in levers 2 and 5 are estimates, not measured;
  only cluster sizes, densities, usages and iteration deltas are
  measured.
