# Mission042-B — physical F3 fit + post-layout, I_merge_GH core (2026-12-24)

Verdict: **CONDITIONAL_PASS for I core-array physical proof** (GDS generated,
foundry DRC 0 with fill, LVS PASS vs as-laid netlist, Magic PEX, post-layout
AC: ss105 PM 37.4°/UGB 8.15 MHz, preferred gates still PASS). **F3 fit NOT
proven**: best actual-geometry segmented rectangle packing incl. aux+CAP
in-plane is 154×112 = 17,248 µm², **deficit +2,310 µm² (+15.5%) vs F3
14,938**; generated core-only GDS is 17,310 µm² (+15.9% vs F3 incl. aux).
Production HOLD, no zip/push (parent). KLayout 0.30.14 gf180mcuD decks
(klayout042.sh = 041 wrapper), Magic (~/workspace/tools/magic), ngspice-42.
I sizes Wunit10: tail24/L1 total, in8/L2, fold8/L6, ncasc6/L3, pmir6/L2,
pcas8/L2 per side. 041 dirs untouched.

## 1) F3 fit — actual geometry (fit042.py, fit042.json)

Gen041 finger geometry: pitch L+2.6, aw(nf incl. dummies)=(nf−1)(L+2.6)+L+2
(+6.6 split-nwell gap), array h16.2 PMOS (nwell −4.2..+12) / 14.2 NMOS
(tap..poly), proven row pitch 19 (041/042 DRC geometry-clean). Aux
allowances 037/038, NOT laid out: CHOP680+TRIM578+BIAS510+CAP1248=3,016 µm².

| cluster | core f | L | aw µm (incl 2 dum) | array rect µm² | band19 µm² |
|---|---:|---:|---:|---:|---:|
| TAIL | 24 | 1 | 93.0 | 1,507 | 1,767 |
| INP | 16 | 2 | 82.2 | 1,332 | 1,562 |
| FOLD (2 rows) | 16 | 6 | 85.4×2 | 2,425 | 3,245 |
| NCASC | 12 | 3 | 77.8 | 1,105 | 1,478 |
| PMIR | 12 | 2 | 63.8 | 1,034 | 1,212 |
| PCASC (split) | 16 | 2 | 88.8 | 1,439 | 1,687 |
| **core total** | 96 | | | **8,841** | **10,952** |

(040 core: array 9,734 / band19 11,940 µm² — I core band −988 µm², −8.3%.)
F3 h12 floorplan model recomputed for I: core seg 6,902 + aux 3,016 = 9,918;
at F3 empty 31.5% → 14,479 µm² — model says fits, but h12 vs actual
16.2/19 pitch understates height by 35–58%; do not cite as fit.

Segmented placement (MaxRects rectangle packing, W=154, sx1.5, segments
h19 incl. 2 dummies/segment, aux as split-half rects 037; **ignores mirror
symmetry, PMOS/NMOS zoning/nwell spacing, trunk streets, guard rings, nd
shielding — optimistic**):
- 12 segments (2/cluster): core band 11,643; +aux arithmetic 14,659
  (−279 vs F3) **but rectangles don't tile**: packed core-only 154×95=
  14,630 (−308 spare), core+aux−CAP also 154×95 (aux halves fit ragged
  gaps), **core+aux+CAP in-plane 154×112=17,248, deficit +2,310 (+15.5%)**.
  CAP halves (24×26) are the blocker: +17 µm height.
- Finer segmentation (19 seg, F3-like): core band 13,129 (+dummy overhead),
  packed 154×119=18,326, deficit +3,388 (+22.7%). More segments = worse.
- Optimistic stack (shared dummy 1/seg avg, NMOS pitch17 unproven, CAP
  overlay over arrays unproven, no mirror/trunk): packed 154×91=14,014,
  surplus −924. This is the only rectangle-fit found and it needs all three
  unproven assumptions simultaneously.
- Array-rect lower bound (zero spacing/routing): 8,841+3,016=11,857 — floor
  only, not achievable.

Generated GDS (gen042.py, gen041 patterns, 7 rows: NCASC/FOLD×2/INP/TAIL/
PMIR/PCASC, pitch19, east M4 trunks): **bbox 128.7×134.5 = 17,310 µm² core
only** (041 040-core: 142.5×153.5=21,874; I is −4,564, −20.9%). Still
+2,372 (+15.9%) vs F3 incl. aux, before chop/trim/bias/CAP. Row-band sum
10,952; rest trunk column (~28.5 µm) + ragged widths + bus channels.
**Conclusion: F3 14,938 µm² incl. aux is not achievable with proven
geometry unless CAP overlays (MIM over arrays, coupling/DRC unproven) AND
segmented mirrored placement with routing-over-arrays is actually drawn
and DRC/LVS/PEX-proven. Restate budget ≥~17.3k core + aux, or ~17.2k
segmented incl. aux+CAP rectangle bound (real layout will exceed it).**

## 2) DRC / LVS / PEX evidence (rerun for I, exact counts)

- DRC core (ota042_core_lv.gds, gf180mcuD deep): **7 violations, all
  die-level density** (DCF.1a, M1.4, M2.4, M3.4, M4.4, M5.4, MT.3 ×1).
  Zero geometry/via/contact/antenna/well violations. Same class as 041.
- DRC fill (ota042_fill_lv.gds, 034 dummy scheme; DM1 6×6 tiles pitch7
  offset-searched — 4×4 tiles cap M1 at 28.4% <30, DM1.3 spacing is 2 µm):
  **SUCCESS, 0 violations.** Coverage COMP39.57 poly20.71 M1 31.02
  M2 30.92 M3 33.74 M4 34.93 M5/MT 36.97%. Block-level only; window/
  uniformity + die integration NOT qualified; fill cap not in PEX.
- LVS (gf180mcu.lvs direct, 11K/5LM, deep, combine, top-lvl pins;
  run_lvs.py unusable here, docopt missing — same deck/switches):
  vs augmented as-laid (I core + 14 dummies + NCASC bulk=vss): **PASS
  "Netlists match", 18/18 device groups**, core and fill GDS.
  vs I core as simulated (no dummies, NCASC bulk=nd1c/nd2c): **FAIL,
  exactly 2 classes** — 7 dummy groups absent from schematic; NCASC bulk
  vss vs nd1c/nd2c. 9/11 core devices match (lvs_parse.txt).
  Augmented PASS proves interconnect only, **not manufacturability** of
  the as-simulated schematic.
- PEX cap-only (Magic, magic_pex/ota042_magic_pex.spice): 110 fingers
  (82 pfet+28 nfet), 835 caps, 745 fF total. Named nets fF: NT59.3 NA53.2
  NB43.7 PB_FOLD40.0 OUT38.6 ND1B34.5 ND2B33.7 PB_TAIL32.9 NO31.2
  NB_CASCN27.5 ND1A22.9 ND2C22.8 ND1C22.5 G2 21.4 G1 20.6 ND2A18.8
  (VDD51.1 VSS104.6). Vs 040 PEX: NA78.4→53.2, NB65.7→43.7, NO47.8→31.2,
  OUT49.0→38.6 (pcas shrink), ND1C20.4→22.5, NT56.5→59.3, PB_TAIL
  26.6→32.9 (tail/ncasc growth). Analytic estimate (pex042.py, 041
  coefficients) total 585 fF, per-net within ~20% (NA51.7, ND1C18.2).
  No RC extraction; junction/gate in device AS/AD/models.

## 3) Post-layout AC (I decks verbatim + Magic caps to vss, conservative)

Base rerun reproduces Mission041-I schematic exactly (validates harness).
Gain dB / UGB MHz / PM° (hard ≥60/≥5/≥28, pref ≥80/≥8/≥35):
| corner | base | +PEX | +PEX bulk=vss | +PEX nd-only |
|---|---|---|---|---|
| tt27 | 118.1/10.44/47.1 | 118.0/10.04/45.4 | 110.6/9.95/47.5 | 118.1/10.17/45.7 |
| ss105 | 112.2/8.46/38.9 | **112.2/8.15/37.4** | 107.3/8.05/38.9 | 112.2/8.26/37.8 |
| ff−40 | 114.3/12.54/48.9 | 114.2/12.05/47.0 | 110.2/12.00/50.1 | 114.2/12.21/47.2 |
| ff105 | 104.8/9.40/47.8 | 104.8/9.02/45.8 | 107.3/9.03/48.9 | 104.8/9.14/46.0 |

PEX cost ss105: PM −1.5°, UGB −3.7% — **preferred PM≥35 and UGB≥8 both
still PASS post-layout** (040 post-layout was PM35.1/UGB6.39 pref FAIL).
nd-node caps (nd*+na/no/out) account for 1.1° of the 1.5° PM loss.
Slew/settle post-layout: **NOT_RUN** (tran deck >5 min under parallel
load, killed; AC 16/16 decks complete). I schematic slew 1% ss105 83.5 ns
(041); 041 PEX slew cost was ~+5–25% 1% settle — labelled expectation,
not evidence. Post-layout D/MC/noise/PSRR/CMRR/startup: NOT_RUN.

## 4) NCASC bulk decision (quantified)

Layout bulk=vss (substrate) vs schematic bulk=nd1c/nd2c — owner decision:
1. **Schematic change bulk=vss** (recommended): area +0, LVS clean vs
   revised schematic (dummies remain augmented-only). Electrical cost
   measured above: gain −4.9 dB ss105 (112.2→107.3, still ≫80 pref),
   PM +1.5° (37.4→38.9), UGB −1.2% (8.15→8.05, still ≥8 pref, margin
   thin). D/MC/noise/CMRR under bulk=vss NOT_RUN — mandatory rerun
   before adoption.
2. DNWELL triple-well, bulk=nd1c/nd2c as simulated: A/B fingers are
   ABBA-interleaved, so separate pwells force splitting NCASC into
   A-half/B-half arrays (lose common-centroid), each 6+2f aw44.2,
   DNWELL diff-potential spacing 5.42 µm (DN.2b) + enclosure ≥0.93 µm
   (DF.4e_LV): width ~77.8→~96 µm, band area +~350 µm², plus DNWELL
   junction cap on nd1c/nd2c (unquantified), new DRC/LVS/matching risk.
3. Keep mismatch: LVS FAIL, not manufacturable as documented. Reject.

## 5) Density (039 method, fit042.py)

Rules: COMP+dummy 25–70% global, poly ≥14% (no max), metal >30% each.
I at F3 area, 039 core-only model: poly21.3% COMP36.7% — PASS global
(039 FC-mid: 24.3/39.0; 040 core-only same model: 24.0/39.0).
Dummy-inclusive: poly24.6 COMP42.0% — still PASS. Block-local (band19):
FOLD COMP54.7/poly41.5% hottest, NCASC52.7, INP51.4 — all <70 at band
level; inside an h12 F3 segment FOLD COMP is 73.1% (039, inherent L6
pitch, unchanged). Actual GDS core coverage COMP32.64 poly18.63%
(both above mins pre-fill); fill GDS COMP39.57 poly20.71, metals >30
all — DRC density deck confirms 0. Density does not block I; area does.

## 6) NOT_RUN / limits

Chop/trim/bias/CAP/aux NOT laid out (pins only); segmented mirrored
placement NOT drawn (rectangle bound only); RC PEX, EM/IR (0.6 µm trunks
connectivity-proof), antenna beyond deck, window density/CMP, fill-cap
impact, post-layout slew/D/MC/noise: NOT_RUN. PCASC A/B grouping (not
ABBA, as 041); INP/FOLD/NCASC/PMIR ABBA ok. Retained I FAILs unchanged
(20 mV/SC-pin noise, ss 0.1% settle-to-2.05 V static, CMRR DC full-range
58.3, PSRR@fchop) — layout does not fix.

## Files
fit042.py/.json, gen042.py, ota042_{core,fill}_lv.gds (sha256 2cfc02b2…/
25206e7e…), info_*.json, drc_*.lyrdb, lvs_*.lvsdb + lvs_parse.txt,
ota042_schem_{augmented,Icore}.spice, extracted_*.cir, pex042.py,
pex_caps.json, magic_pex/, postlayout042.py, postlayout_results.json,
decks/ (AC), logs/, klayout042.sh, results.json. Raw AC output in raw/
(regenerable). Next: NCASC bulk decision + bulk=vss D/MC rerun if picked;
CAP overlay vs area restatement decision; segmented mirrored layout
attempt only if CAP-overlay accepted; post-layout slew/D/noise.
