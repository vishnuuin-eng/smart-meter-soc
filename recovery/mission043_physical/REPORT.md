# Mission043 — physical slice: segmented F3 attempt, bulk=vss LVS, DRC/PEX (2026-12-24)

Verdict: **CONDITIONAL_PASS segmented physical proof; F3 fit DEFICIT proven
drawn and bounded.** Drawn segmented core-only GDS 153.7×100.05 =
**15,378 µm² (+440 vs F3 14,938 incl. aux, before any aux)**; with aux/CAP
halves as keepout markers **153.7×121.6 = 18,690 µm², deficit +3,752
(+25.1%)**. Foundry DRC fill **SUCCESS 0**, core 6 density-only. LVS vs
reconciled schematic (NCASC bulk=vss + documented dummies) **PASS**
KLayout + netgen. Magic PEX total **1,309 fF** (042 row layout: 745) —
segmented routing cap cost is large. Production HOLD, no zip/push (parent).
Tools: KLayout 0.30.14 gf180mcuD (klayout043.sh; Qt5 pip wheel + apt-download
debs in /tmp/syslibs, restored after /tmp wipe), Magic 8.3.715, netgen 1.5.336.
I sizes as 042 (tail24/L1, in8/L2, fold8/L6, ncasc6/L3, pmir6/L2, pcas8/L2
per side, Wunit10). 042 dirs untouched.

## 1) Segmented layout attempt (gen043.py, drawn GDS)

12 segments (2/cluster, ABBA halves; PCASC A/B separate arrays by bulk
nb/no), 5 shelves pitch19 (widths 133.6/136.3/136.3/105.1/136.0 µm),
per-shelf global M3 bus slots (w0.44/pitch0.75, ≤9 nets/shelf), dual-layer
M4/M5 east trunk street (18 positions pitch0.9 alternating, trunk/pad w0.6,
street x137.8–153.7), NWELL enclosure 1.0 µm/side (042: 2.0; DF.4e_LV
≥0.93, DRC-clean here). Aux/CAP halves (CHOP 20×17×2, TRIM 17×17×2,
BIAS 15×17×2, CAP 24×26×2) as keepout markers: CHOPa in shelf-3 spare,
rest in one aux shelf h26. **Aux/CAP are markers, not devices.**

| variant | bbox µm | area µm² | vs F3 14,938 |
|---|---|---:|---:|
| core_seg (core only) | 153.7×100.05 | 15,378 | **+440 (+2.9%)** |
| aux_seg (+aux/CAP markers) | 153.7×121.6 | 18,690 | **+3,752 (+25.1%)** |
| fill_seg (core+fill) | 153.7×100.05 | 15,378 | +440 |
| 042 row core (ref) | 128.7×134.5 | 17,310 | +2,372 core-only |

Segmented core is 1,932 µm² smaller than 042 row core but still exceeds
the whole F3 budget before aux. Three real bugs found by LVS and fixed
(evidence retained): v1 M4 pads shorted paired M4 trunk (14-net mega-net,
extracted_v1short.cir); v2 per-segment bus slots collided across shelf
segments (M3 shorts, extracted_v2busshort.cir); v3 PCASC_B segment omitted
from shelves. Routing channels are not free: trunk street 15.9 µm wide,
bus channel inside pitch19 only via w0.44/pitch0.75 buses.

## 2) Fit bounds incl. routing channels (fit043.py/.json, MaxRects optimistic)

| bound | H µm | 154×H | vs F3 |
|---|---:|---:|---:|
| A rectangle, no routing, core+aux+CAP | 110 | 16,940 | +2,002 |
| B dual-trunk street 13.5, core+aux+CAP | 115 | 17,710 | +2,772 |
| C single-trunk street 28.5 (042 style) | 133 | 20,482 | +5,544 |
| G footprint (nwell/nplus overhang) enc1.0 dual-trunk | 121 | 18,634 | +3,696 |
| G footprint enc2.0 (042 geometry) dual-trunk | 131 | 20,174 | +5,236 |
| E optimistic stack (dum1/seg, pitch17, CAP overlay) | 85 | 13,090 | −1,848 |
| F fine segmentation dual-trunk | 138 | 21,252 | +6,314 |
| **drawn aux_seg** | **121.6** | **18,690** | **+3,752** |

Drawn height matches footprint bound G-enc1 (121) within 0.6 µm — bound
validated. Only surplus is E, needing shared dummies + pitch17 + CAP
overlay simultaneously, all unproven. **F3 14,938 incl. aux is not
achievable with proven geometry; restate ≥~18.7k drawn incl. aux markers
(real aux devices/routing will exceed), or accept CAP overlay + pitch17
qualification programme.** Density: analytic 039-method at F3 poly26.1/
COMP44.9% (global PASS); drawn core COMP39.6/poly22.4%, window30 max
COMP62.4/poly49.3%, window50 57.3/42.6% (internal CMP guardband, no
window rule in deck; FOLD hotspot persists). Fill coverage COMP41.7
poly22.9 M1 31.1 M2 32.0 M3 33.3 M4 33.1 M5 32.3 MT33.5% — all >30
(DM1/DM2 region-difference fill; tile fill saturates M1~22/M2~25% at
DM.3 2 µm keepout in this dense core).

## 3) DRC / LVS (exact counts)

- DRC core_seg (gf180mcuD variant D, deep): **6 violations, all die-level
  density** (M1.4, M2.4, M3.4, M4.4, M5.4, MT.3). Zero geometry/via/
  contact/antenna/well. Segmented placement, enc1.0 nwell, M5/VIA4 street
  geometry-clean.
- DRC fill_seg: **SUCCESS, 0 violations.** Block-level only; window/
  uniformity + die integration NOT qualified; fill cap not in PEX.
- LVS reconciled (ota043_schem_reconciled.spice: NCASC bulk=vss, 24 dummy
  fingers documented S=D=G=bulk in 7 groups): **PASS "Netlists match"**
  core and fill, 18/18 device groups (lvs_parse.txt). Netgen 1.5.336
  (extracted vs reconciled, total-W schematic): **"Circuits match
  uniquely"**, property errors AS/AD/PS/PD only (absent in schematic).
  042 sanity pair also match-uniquely.
- LVS bulk=vss no-dummies: **FAIL exactly 7 dummy groups**, nets
  NB/NO/NT/VDD/VSS — **bulk discrepancy retired**; remaining delta is
  dummies only, as documented. Reconciled PASS proves interconnect vs
  revised schematic, not electrical adoption: bulk=vss D/MC/noise/CMRR
  rerun still mandatory (042 §4: gain −4.9 dB ss105, PM +1.5°, UGB −1.2%
  measured there).

## 4) PEX caps (Magic cap-only, cthresh0.1, 939 caps; analytic 041 coef)

Magic total **1,309 fF** vs 042 row layout 745 fF (+76%); analytic total
848 fF (042 analytic 585). Named nets fF (Magic): NT115.4 VSS108.3 NA72.6
NB69.9 VDD69.5 ND2B65.9 OUT57.8 ND1A57.7 G1 57.5 ND1B55.9 NO54.8 G2 54.5
PB_FOLD53.9 ND2A40.5 PB_TAIL38.5 ND2C37.8 NB_CASCN34.0 ND1C30.2.
Vs 042 Magic: NA53.2→72.6, OUT38.6→57.8, ND1C22.5→30.2, ND2C22.8→37.8,
NT59.3→115.4. Segmented buses (duplicated per segment, long east runs,
street crossings) cost real capacitance on nd/na/out nodes — post-layout
AC with 043 PEX NOT_RUN, expect worse PM/UGB than 042 post-layout
(ss105 PM37.4°/UGB8.15 MHz). No RC extraction; junction/gate in models.

## 5) NOT_RUN / limits

Aux/CAP as devices, post-layout AC/slew/D/MC/noise, RC PEX, EM/IR
(0.6 µm trunks incl. vdd/vss not widened — connectivity proof only),
guard rings, nd shielding, mirror-matching verification (shelves mix
PMOS/NMOS, no common-centroid across segments), window/CMP qualification,
die density integration. Retained schematic FAILs unchanged (20 mV/SC-pin
noise, ss settle, CMRR DC, PSRR@fchop — 042). Next: area restatement vs
CAP-overlay/pitch17 decision (owner); bulk=vss electrical rerun if adopted;
post-layout AC with 043 PEX before any segmented adoption — 042 row layout
remains electrically better (PEX 745 vs 1,309 fF) at larger core area.

## Files
fit043.py/.json, gen043.py, ota043_{core,aux,fill}_seg.gds (sha256
6bd536da…/8c2d19f6…/ba628db1…), info_*.json, drc_*.lyrdb,
lvs_*.lvsdb + lvs_parse.txt, ota043_schem_*.spice (incl. netgen total-W),
extracted_*.cir (+v1short/v2busshort evidence), netgen_setup.tcl,
pex043.py, pex_caps.json, magic_pex/, klayout043.sh, run_*.sh, logs/,
results.json.
