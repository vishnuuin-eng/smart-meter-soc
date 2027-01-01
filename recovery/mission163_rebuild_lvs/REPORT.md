# Mission163 — Rebuild no-closing + via repair + polygon short check + port alignment + LVS

Date: 2027-01-01. Owner scope: rebuild assembly without morphological
closing, repair via-box shorts, GDS-polygon short check, port alignment,
rerun LVS. No BG change, no density fill, no push, no rail decision.
Candidate only — production HOLD, 0 blocks fully qualified, staged local.

## Plain verdict

**47/47 nets terminal-clean in actual GDS polygons, 0 shorts, extracted
top pins 136 = schematic ports 136, no merged-label nets. DRC 544
(not clean), deep LVS still mismatches.** Mission160/161 connectivity
and DRC 1179/319 remain withdrawn (closing shorted 32 nets, Mission162).
This is a layout/test result, not a chip pass.

## Rebuild (build163.py)

Mission159 GDS + Mission160 ECO rects/vias (CHI + AVSS terminals
preserved), NO closing. Via repairs:
- Deleted redundant endpoint via4 CLK_V16 (1434.2,341.0) on RST M4 stub
  and CHBR (1436,347) overlapping NB_CASCN stub 0.02 um; both nets stay
  connected via their stub-base vias.
- PHI1B stacked via (1015.4,737.6) on AVSS M4 route: AVSS M4 notched
  around via + east bypass jog (x1016.7-1017.7).
- RST stacked via (268.4,444.2) on PHI1 M4 route: PHI1 M4 notched +
  west bypass jog (x267.24-267.56).
- Added 4 missing terminal via4 found by extraction (labelled net not
  extracted as pin): CHV_INT1_INT2 (248.9,370.4) and PGA_V_INP_PAD
  (250.42,135.2) stub-start to block M4 pin trunk; PHI2 (1445,341.7)
  and PHI2B (1439.6,339.3) stubjog base to CLK M4 stub.
- M4 via pads 850 added, 1 skipped (VREF 1690.4,-1.6 pad would short).
- Labels: AVSS east x2448 (160), CHV/PGA_V_INP_PAD edge labels inward.
Base DRC 1424 (159: 1418; +6 spacing from added terminal vias/pads).

## Polygon short check (polygon_check163.py)

Merged actual GDS polygons per layer M3/M4/M5; polygon containing
geometry-rect centres of >1 net = short. Negative control: Mission161
GDS = 36 multi-net polygons (checker catches closing shorts).
Mission163 base, corner and final: **0 multi-net polygons, 0 via-box
overlaps** (515/398/106 merged polygons M4/M5/M3).

## Corner fill (corner163.py, polygon-verified)

Top shapes merged per layer first (merge only, no sizing), then exact
notch fill as Mission161: 1008 fills, spacing-guarded vs other-net
rects + block metal. Polygon check after fill: 0 shorts.
Spacing-notch attempt (161 recipe) measured DRC 538 -> 718 and was
rejected; final GDS = corner-fill GDS.

## Final DRC 544 (GF180 variant D, no fill)

| Rule | 163 | Note |
|---|---|---|
| M4.2a spacing | 287 | 176 inside block, 111 channel |
| DCF.1a/b density | 109 | expected, no fill by scope |
| MT.2a spacing | 79 | 7 inside, 72 channel |
| ANT.16/6 antenna | 35 | closing had hidden this; diodes owed |
| M3.2a spacing | 13 | |
| MT.1 / M4.1 width | 4 / 2 | corner fill worked without closing |
| via-enclosure | 5 | 1 skipped pad + singles |
| singles | 10 | |
| **Total** | **544** | density 109, antenna 35, geometry 400 |

Honest comparison: 161's 319 was connectivity-invalid. Valid sequence
is 159 DRC 1418 -> 163 DRC 544 with 47/47 nets and 0 shorts in GDS.

## Port alignment + LVS

Schematic top ports := layout label set: 131 -> **136 ports**
(+26 labelled internal nets VREF/VCM/PHI*/PB*/CH*/AVDD_AFE...,
-21 unlabelled block pins PGA chn/chp, COMP nb, LDO gc/gp/... now
internal nets). No net renamed; rail/mapping assumptions unchanged
(VDAC=VREF, VCM=BG vbuf, AVDD_AFE 2.493 V unconfirmed, CLK v16 source
owed — owner decisions, not taken here).
Deep LVS: **netlists don't match**, but extracted top pins **136 =
schematic ports 136, zero merged-label pins** (162 no-closing had
AVSS|PHI1B and CLK_V16|PHI1|RST merged; both gone). Residual mismatch
class: 20 unnamed internal nets in extracted top instances (unrouted
block pins: PGA chn/chp, COMP nb, LDO internal, INT2/COMP locals) +
device combine/aggregation differences. Not an LVS pass.

## Honest limits / next steps

1. DRC 544: density 109 (fill after routing), antenna 35 (diodes),
   spacing 366+13 (inside-block 183 needs block/stub ECO decision).
2. LVS mismatch: internal-pin termination/tie-off + aggregation audit.
3. Rail decision A (3.3 V) vs B (LDO 2.493 V + requal) still owner's.
4. AVSS east x2448 pad-map adoption, VDAC/VCM/CLK-v16 sources owed.
5. Signoff RC/PEX, EM/IR, post-layout PVT/MC/noise owed.
6. Staged local only; not pushed (155-159 pushed earlier; 160-163 not).

## Deliverables

- `analog163_base.gds` (159+ECO+via repair, no closing),
  `analog163_corner.gds`, `analog163_routed.gds` (= corner, final)
- `analog163_routed_nofill.png` no-fill drawing from actual GDS
- `analog163_augmented.spice` (136 aligned ports), `geometry163.json`,
  `route163.json`, `corner163.json`
- `build163.py`, `corner163.py`, `polygon_check163.py`,
  `make_spice163.py`, `spacing163.py` (rejected attempt),
  `classify_drc163.py`, `render163.py`, `run_verify163.sh`, `probe163.py`
- `drc163_base/corner/final` logs+lyrdb, `drc163_classified.txt`,
  `lvs163.log`, `extracted163.cir`
- probe163.py asserts 47/47, 0 polygon/via shorts in report+extraction,
  136=136 ports, deliverables present.
