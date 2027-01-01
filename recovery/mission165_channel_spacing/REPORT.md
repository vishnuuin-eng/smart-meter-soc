# Mission165 — Channel spacing reroute ECO (from Mission164 valid GDS)

Date: 2027-01-01. Owner scope: channel MT/M4/M3 spacing ECO, measured
variants, reject worsening. Preserve 47/47 nets, polygon 0 shorts,
antenna 0, ports 136. No closing, no BG change, no density fill, no
push, no rail decision. Candidate only — production HOLD, 0 blocks
fully qualified, staged local, not pushed.

## Plain verdict

**DRC 269 -> 148, channel spacing MT.2a 69 -> 4, M4.2a 46 -> 0,
M3.2a 15 -> 0, antenna 0 preserved, 47/47 nets, 0 shorts
(GDS-polygon verified), ports 136 = 136. Not DRC-clean (density 110
expected pre-fill, geometry 38), deep LVS still mismatches.**
Layout/test result, not a chip pass.

## Marker audit (root cause, not assumed)

137 spacing markers classified by owner polygon: 80 same-polygon
(concave step notches where 0.56 um via pads meet offset routes —
self-spacing across a 0.02–0.14 um step), 50 diff-polygon gaps,
7 block/other (inside BG/diode area). MT gaps mostly 0.02–0.14
(step notches), M4 gaps 0.20–0.27 (stacked-via pad fences facing
each other), M3 gaps all 0.08 (steps).

## ECO (marker-driven, top-cell M3/M4/M5 only, 5 nm snapped)

- Same-polygon notch: exact fill rect between the marker edges,
  guarded against intersecting any other top polygon (short guard).
- Diff-polygon gap: strip cut along marker edge; stage 1 single-side
  depth deficit+0.02 with via-centre guard; stage 2 split depth
  (deficit/2+0.01 each side, cut extent extended 0.2 um, via-box
  guard) — extension avoids width necks at cut ends.

| Variant | DRC | Verdict |
|---|---|---|
| Mission164 base | 269 | — |
| notch-fill only (unsnapped) | 218 | offgrid +22, fixed by 5 nm snap |
| notch-fill only (snapped) | 196 | MT 31, M4 31, M3 0 |
| notch + single-side cuts | 181 | MT 16, M4 27 |
| + iterate | 179 | plateau, M4 via-guard blocked |
| split cuts, no extent | 173 | M4.2a 10 but M4.1 6->17 necks |
| **split cuts + 0.2 extent + step fills** | **148** | adopted candidate |
| further iterate | 148 | no change, stop |

Rebuild sequence in run_verify165.sh (from Mission164 GDS+lyrdb):
stage1 both -> 179, stage2 SPLIT/EXT -> 148, stage3 no-op.
Final: 84 notch fills + 72 strip cuts total across stages.

## Final DRC 148

| Rule | 164 | 165 | Note |
|---|---|---|---|
| MT.2a | 76 (69 ch) | 11 (4 ch) | 7 inside-block (BG/diode), 4 channel jogs |
| M4.2a | 46 | **0** | |
| M3.2a | 15 | **0** | |
| MT.1/M4.1 width | 4/3 | 4/6 | jog necks, +3 |
| M4.3 | 0 | 2 | pad-cut side effect |
| antenna | 0 | **0** | preserved |
| DCF density | 110 | 110 | expected, no fill by scope |
| via/singles | 14 | 15 | |
| **Total** | **269** | **148** | density 110, antenna 0, geometry 38 |

## Connectivity / LVS

Polygon short check on actual GDS: 0 multi-net polygons (M5 396,
M4 517, M3 108 merged polygons), 0 via-box overlaps. 47/47 nets
preserved; fills same-polygon guarded, cuts cannot short, and
extracted top pins 136 = schematic ports 136 with zero merged-label
pins (same as Mission164, so no cut disconnected a labelled net).
Deep LVS: netlists don't match — same residual class as 164
(unnamed internal nets + device aggregation + assumed mapping/rail
freezes VDAC=VREF, VCM=BG vbuf, AVDD_AFE 2.493 V unconfirmed,
CLK v16 source, AVSS x2448 pad). Not an LVS pass.

## Honest limits / next steps

1. DRC 148: density 110 (fill after routing), MT.2a 11 (7 inside
   block/diode area needing block ECO, 4 channel staircase jogs at
   x1439/1449/1459 needing true reroute), width 10, via/singles 15.
2. Split pad cuts reduce via-pad enclosure on facing sides to
   ~0.01–0.02 um (V4.3b count unchanged at 1, but EM/reliability
   re-check owed); M3/M4 route width still at 0.28 um minimum.
3. LVS mismatch: internal-pin tie-off + island audit + aggregation.
4. Rail A (3.3 V) vs B (LDO 2.493 V + requal) still owner's.
5. Signoff RC/PEX, EM/IR, post-layout PVT/MC/noise owed.
6. Staged local only; not pushed (160-165 unpushed).

## Deliverables

- analog165_routed.gds (final), analog165_routed_nofill.png
- analog165_augmented.spice (136 ports, schematic unchanged from 164)
- audit165.py/.json, eco165.py, polygon_check165.py,
  classify_drc165.py, render165.py, run_drc165.sh, run_verify165.sh,
  probe165.py
- drc165.log/.lyrdb, drc165_classified.txt, lvs165.log,
  extracted165.cir; variant GDS/logs v1–v6, stage1/stage2
  (measured, rejected kept)
