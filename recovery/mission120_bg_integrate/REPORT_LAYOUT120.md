# Mission120 part A — BG x2 integrated layout GDS

2026-12-28 GF180MCU, production HOLD, NO push, staged local.
Blocks as given: BG115_CORE x2 (409.8x238.6), BG119_AUX x2
(266.0x202.4), BG119_DAC_CONST x2 (241.1x309.3), BG119_DAC_PTAT x2
(221.7x146.7), BG119_NOTCHBUF x1 shared (386.5x296.7). No block
device/geometry changed; integration routing + guard + 2 antenna
diodes only. Drawing (no fills, actual GDS):
`bg120_x2_nofill.png/.svg`, PNG at `~/workspace/bg120_integrate_nofill.png`.

## Result [M bbox from GDS]

| | Mission119 placement est. | Mission120 integrated |
|---|---|---|
| bbox um | 961.8 x 806.5 | **1025.9 x 813.0** |
| area um2 | 775,701 (0.776 mm2) | **834,046 (0.834 mm2)** |
| AR | 1.19 | 1.262 |
| block sum / fill | 632,124 / 81.5% | 632,125 / 75.8% |
| inter-block routing | NOT drawn (10 um gaps) | **drawn** (see below) |

+7.5% vs 119 estimate is the drawn routing cost: horizontal routing
channels 16 um (ch1, const/notch->core) + 20 um (ch2, core<->aux),
12 um block gaps, perimeter margins 8/12/16 um for power ring,
guard ring and edge pin escapes. Still 56% of the 1.50 mm2 AFE
trial keepout for BG alone; 117 floorplan still does not fit.

## Placement (mirrored A/B, notch centre)

```
top:    AUX_A   PTAT_A | PTAT_B(mir)  AUX_B(mir)
mid:      CORE_A       |       CORE_B(mir)
bottom: CONST_A  NOTCHBUF(shared)  CONST_B(mir)
```
A/B groups mirror about the vertical centreline (B blocks mirrored
instances), so nt1/nt2/pg/nb/vbc/gsin/snd/ssc routed lengths match
A vs B to <=0.1 um [M, info120.json]. Exception: vrefA 1417 um vs
vrefB 1325 um (delta 92 um) — notchbuf vrefA/vrefB pins are both
near its centre spine, so the A-side M3 segment to the notch pin is
longer; inherent to the given notch cell, not placement asymmetry.
Core centred under aux+ptat group; aux bottom spine faces core top
spine across ch2; const/notch top spines face ch1; ptat top spine
faces top edge.

## Routing drawn

- **M4 pin stubs** (3 um, pin-track width) from every used spine
  pin into its channel + via4. Pin positions read from GDS labels
  + M4 track geometry, not assumed.
- **M3 horizontal channel buses** w0.5 pitch1.05: ch2 carries
  nt1/nt2/pg/nb/vbc/gsin1/gsin2/snd1/snd2/ssc1/ssc2 per side
  (pg/vbc also to PTAT); ch1 carries vrefA/vrefB (const + notch +
  core + aux + ptat all tied per side); top margin carries shared
  ph1/ph2/ph3 (both cores) and sch/schb (aux ch/chb).
- **M5 verticals** w0.44 (MT.1 min; pitch 0.92-1.1 pin clusters
  keep >=0.48 space): pin-to-channel, edge escapes (trim s/sb south,
  t/tb north, notch clocks+vout/vbuf/vnotch south, ibp/ibn/icp1/
  icn2/st/stb north, ph/sch north), 94 top ports labelled on M5.
- **Buried core snd1/snd2/ssc1/ssc2**: these core115 spine tracks
  end mid-cell (columns reused by pg/vbc above) — no edge pin.
  Tapped on the M4 segment with via4/M5, jogged east (west for B)
  5-16 um to free x east of the spine cluster, staggered jog
  heights, then M5 north to ch2. Without M5 (4LM) these four nets
  per core cannot escape without modifying core115.
- **DAC gp/vr NOT routed**: internal const-DAC servo nodes, not
  pins (labels mid-spine). Routing them out would be wrong; they
  stay instance-internal in the augmented netlist.
- **Power**: M4 trunks w2.5 in ch1/ch2/top/bottom margins +
  M5 vertical trunks w1.8 in side margins and centre channel,
  via4-stitched; every block vdd/vss pin tapped (M5 w0.44 to its
  channel trunk). Trunk length vdd/vss ~6.76 mm each [M].
  No EM/IR signoff; pin taps are min-width (pitch-limited).
- **Guard/separation**: perimeter p+ guard ring (COMP/PPLUS/M1,
  contacts q6 um) tied vss via via stacks to vss trunks; centre
  A/B ptap strips in channel/core-row/top gaps tied vss; block
  guard frames retained; >=12 um block separation.
- **Antenna diodes** ckqb1/ckqb2 (2x2 diode_nd2ps_03v3 + LVPWELL
  ptap, M3 strap to net): first DRC ANT.16 ratio 583 on these two
  nets (ckq1/ckq2 already have diodes inside notchbuf).
- Net lengths [M, info120.json]: total M5 27.1 mm, M3 7.4 mm,
  M4 trunk 8.2 mm, M5 trunk 4.9 mm, stubs 0.5 mm. Longest signal
  nets vrefA/B ~1.4/1.3 mm, sch/schb ~1.15 mm, ph1-3 ~0.98 mm,
  pg/vbc ~0.54 mm, snd/ssc 0.26-0.31 mm, nt1/nt2 ~0.15 mm.
  Routing self-check (same-layer diff-net overlap/spacing, routing
  shapes only): **0 violations**.

## DRC (KLayout foundry deck, geometry vs density separated)

Primary run variant D (5LM, MIM-B, 11K — the stack M5 routing
needs), `drc120.log/.lyrdb`: **10,907 violations = 10,846 MIM-stack
geometry + 61 density + 0 routing geometry**.

- MIMTM.10 x10,686 + MIMTM.3 x160: M3/M4 MIM caps in aux/const/
  notchbuf are variant-B (4LM) devices; in 5LM the deck expects
  MIM between M4/M5 (via3 touching M4-over-fusetop is forbidden).
  Pre-existing block/stack incompatibility, not integration routing.
- Density only x61: DCF.1a x53, DCF.1b, PL.8, M1.4/M2.4/M3.4/M4.4/
  M5.4, MT.3 (no fill drawn; die-level step).
- **Integration routing geometry: 0** (initial run had V4.4a x201,
  V3.3b x58, MT.1 x32, MT.2a x2, ANT.16 x6 — all fixed: via
  enclosure extensions, transition pad shrink, jog corner pads,
  ckqb1/ckqb2 antenna diodes; final run clean on all of these).

Secondary run variant B (4LM, native block stack; M5 shapes
unchecked by deck), `drc120_varB.log`: 367 = MT.2a x232 + MT.4 x75
(M4-as-top-metal spacing/min-area on integration pads/stubs at
0.92 um spine pitch — legal as intermediate M4 in 5LM) + 60 density.
MIM rules clean in B, as in Mission119.

## LVS (combined augmented netlist, hierarchy)

`bg120_x2_augmented.spice`: BG120_X2 top (94 ports) instantiating
the five block augmented subckts verbatim; shared nets mapped per
side, block-internal labelled nets instance-unique (incl. DAC
gp/vr), + 2 antenna diodes. Deep LVS, combine, top_lvl_pins.

Variant D (5LM) `lvs120.log`: **overall DON'T MATCH, scope exact**:
BG120_X2 top, BG115_CORE and BG119_DAC_PTAT compare **match**;
BG119_AUX, BG119_DAC_CONST, BG119_NOTCHBUF **fail** — the three
MIM-cap blocks, whose caps do not extract as drawn under 5LM
MIM-B (same stack cause as MIMTM DRC). All inter-block routing
connectivity (incl. buried snd/ssc M5 escapes, power, guard,
antenna diodes) is inside the matching top/core/ptat comparison;
no routing short/open was reported.

Variant B (4LM) `lvs120_varB.log`: all four BG119 blocks match;
BG115_CORE fails with exactly `No equivalent pin SND1/SND2/SSC1/
SSC2` (M5 escapes ignored by 4LM extraction, buried pins
unconnected) and top could-not-compare. No fake pass claimed
for either stack.

## Retained / decisions owed

1. **Metal-stack conflict is now blocking, measured**: M3/M4 MIM
   caps (aux/dac-const/notchbuf) are variant-B/4LM only; M5
   integration routing (needed for buried snd/ssc + escapes) is
   variant-D/5LM, where deck expects MIM under M5. No single stack
   passes DRC+LVS with blocks as drawn. Owner decision: (a) 5LM +
   redraw MIM caps M4/M5 in aux/const/notch (block rework, cap
   matching/PEX redo), or (b) 4LM + modify core115 to bring
   snd/ssc to an edge (core rework) and route integration on
   M3/M4 only, or (c) keep this GDS as integration evidence only.
   This GDS does not silently pick a production stack.
2. Density fill not drawn (die-level step); density violations
   listed separately above, not geometry.
3. Bulk=vss as-laid vs schematic (aux seedd, DAC/notch cascodes,
   core SNC), DNWELL decision — unchanged from 115/119.
4. No PEX/post-layout sim of integrated BG, no EM/IR/antenna
   signoff beyond DRC antenna rule, no trim register/clockgen/
   bias loads drawn (94 ports escape to frame edge only).
5. vrefA/B routed-length delta 92 um (notch pin asymmetry);
   PEX cap delta to check if/when stack is picked.
6. AFE NOT closed, 0 fully qualified, production HOLD.

Rerun: klayout venv python gen120.py; draw120.py;
./run_verify120.sh; probe: python3 probe120.py
