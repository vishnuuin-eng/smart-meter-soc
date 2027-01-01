# Mission164 — Antenna + inside-block spacing ECO (from Mission163 valid GDS)

Date: 2027-01-01. Owner scope: antenna diodes/jumpers + inside-block
spacing ECO, measured, reject worsening. Preserve 47/47 nets, polygon
0 shorts, ports 136. No closing, no BG change, no density fill, no
push, no rail decision. Candidate only — production HOLD, 0 blocks
fully qualified, staged local, not pushed.

## Plain verdict

**DRC 544 -> 269, antenna 35 -> 0, inside-block spacing 183 -> 7,
47/47 nets, 0 shorts (GDS-polygon verified), ports 136 = 136.
Not DRC-clean (density 110 expected pre-fill, geometry 159),
deep LVS still mismatches.** Layout/test result, not a chip pass.

## Antenna audit (35 markers = 3 nets, not 35 nets)

ANT.16_i_ANT.6 = Metal5 perimeter-area / gate area, limit 400.
Markers group by identical ratio: CHBR_B ratio 500 (17 gate markers,
gate 6 um2), RSTB ratio 701 (16 markers, gate 5), and a ratio-544
net (2 markers, gate 1) that proved to be the RSTB west island
(below). Diode area needed at MF=2: >=0.75 / >=1.88 um2.

ECO: 2 antenna diodes, diode_nd2ps_03v3 style (same device as BG
Dant_*), COMP 3x3 um = 9 um2 each, NPLUS + contacts + M1-M5 stack:
- Dant_CHBR_B at (500,-8), M5 stub north to south trunk y=-1.
- Dant_RSTB at (1052,733), M5 stub north/west to RSTB east end.
Schematic updated (+2 Dant lines in analog164_augmented.spice).
First diode draw added V4.4c x12 (M5 plate 1.0 um, via enclosure
0.02); plate enlarged to 1.3 um, V4.4c gone. Diodes-only variant:
DRC 510, antenna 0 (after bridge below).

## Two real opens found by antenna audit, bridged

1. RSTB west island: M5 trunk segments x139-366.7 and x366.8-479
   at y742.4 have a 0.1 um gap; INT2_V/COMP_V RSTB was undriven
   (the ratio-544 antenna net, diode area 0). Bridge rect
   x366.3-367.1, y742.1-742.7. A CHV_INT2_COMP diode drawn on the
   wrong-net hypothesis was removed before final.
2. CHBR_B CLK stub island: CLK stub x1432.1-1432.7 vs east trunk
   edge x1432.02 at y335, 0.08 um gap; CLK driver disconnected
   from PGA CHBR_B island (extracted PGA pin was unnamed $9).
   Bridge rect x1431.5-1432.7, y334.7-335.3. After bridge,
   extracted CHBR_B appears at all 3 PGA + CLK; unnamed top
   nets 20 -> 18.
Other multi-component nets (CLK_EN/CLK_M/COMP_CLK/PHI*/AVDD...)
were not audited/bridged here; several connect through block
internals. Internal-pin/LVS audit remains the next slice.

## Spacing ECO (measured variants, GF180 variant D)

Inside-block M4.2a (176) root cause: router M4 via pads (0.44 um
squares) over block pin fences, gap 0.25 um to neighbouring block
M4 trunk (min 0.28). Blocks standalone are spacing-clean
(INT1/PGA/COMP/INT2 cell DRC: density/singles only).

| Variant | DRC | Verdict |
|---|---|---|
| Mission163 base | 544 | — |
| diodes+bridges only | 510 | antenna 35->0 |
| top M3/M4 shrink 10 nm | 545 | rejected (no gain) |
| top M3/M4 shrink 20 nm | 482 | M4.2a 287->222, channel only |
| shrink20 + via-pad shrink30 + diodes/bridges | 272 | inside M4.2a 176->0 |
| pad shrink 40 nm | 302 | rejected (enclosure/width) |
| notch cuts 0.16/0.24/0.32 at markers | 936/1188/1144 | rejected (width necks) |
| MT-only notch 0.16 | 668 | rejected |
| **final: shrink20+pad30+diodes+2 bridges** | **269** | adopted candidate |

Shrink = top-cell M3/M4 polygons sized -20 nm (route width
0.32 -> 0.28 = M4.1/M3.1 minimum); isolated via-pad shapes
(bbox <=0.5 um, 123 on M4) sized -30 nm (pad 0.44 -> 0.38,
via enclosure 0.06). No sizing on M5 (width 0.44 = MT.1 min),
no morphological closing anywhere.

## Final DRC 269

| Rule | 163 | 164 | Note |
|---|---|---|---|
| ANT.16_i_ANT.6 | 35 | **0** | 2 diodes + bridges |
| M4.2a | 287 (176 in) | 46 (0 in) | channel residual |
| MT.2a | 79 (7 in) | 76 (7 in) | M5, notch rejected |
| M3.2a | 13 | 15 | shrink side-effect +2 |
| DCF density | 109 | 110 | expected, no fill by scope |
| width MT.1/M4.1 | 4/2 | 4/3 | |
| via/singles | 15 | 14 | |
| **Total** | **544** | **269** | density 110, antenna 0, geometry 159 |

## Connectivity / LVS

Polygon short check on actual GDS (incl. diode stubs/bridges):
0 multi-net polygons, 0 via-box overlaps. 47/47 nets preserved;
bridges only add same-net metal. Extracted top pins 136 =
schematic ports 136, zero merged-label pins. Deep LVS: netlists
don't match — residual unnamed internal nets 18 (was 20) +
device aggregation + assumed mapping/rail freezes (VDAC=VREF,
VCM=BG vbuf, AVDD_AFE 2.493 V unconfirmed, CLK v16 source,
AVSS x2448 pad). Antenna diodes are in schematic; top-level
diode devices do not appear as separate extracted D lines
(substrate-anode extraction), so LVS diode matching is unproven.
Not an LVS pass.

## Honest limits / next steps

1. DRC 269: density 110 (fill after routing), MT.2a 76 + M4.2a 46
   + M3.2a 15 channel spacing (reroute/jog ECO, notch falsified),
   width/via/singles 21.
2. M3/M4 route width now at 0.28 um minimum: EM/current and
   PEX resistance re-check owed before signoff; via-pad enclosure
   0.06 um.
3. Diode guard ring/ptap ring not drawn; substrate tie relies on
   block taps (AVSS). Latchup/ESD review owed. Diode capacitance
   on CHBR_B/RSTB clocks: timing/noise re-check owed.
4. LVS mismatch: internal-pin tie-off + island audit (CLK_EN/
   CLK_M/COMP_CLK/PHI components) + aggregation audit.
5. Rail A (3.3 V) vs B (LDO 2.493 V + requal) still owner's.
6. Signoff RC/PEX, EM/IR, post-layout PVT/MC/noise owed.
7. Staged local only; not pushed (160-164 unpushed).

## Deliverables

- analog164_routed.gds (final), analog164_routed_nofill.png
- analog164_augmented.spice (136 ports + 2 Dant diodes)
- eco164.py (PADSHRINK=30 eco164.py 20 1), notch164.py (rejected),
  polygon_check164.py, classify_drc164.py, render164.py,
  run_verify164.sh, probe164.py
- drc164.log/.lyrdb, drc164_classified.txt, lvs164.log,
  extracted164.cir; variant logs drc_diodes2/shrink10/shrink20/
  combo1/combo2/notch*/drc_cell_* (measured, rejected kept)
