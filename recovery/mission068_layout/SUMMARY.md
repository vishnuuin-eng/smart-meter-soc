# Mission068 slice C — layout shelf redesign, mux AFE (GF180MCU)

2026-12-25. Local only, production HOLD, no push/ZIP. Inputs: Mission067 drawn
mux+CGA+OTA, Mission066 block ledger (272,926 µm² est). Tools: KLayout 0.30.14
foundry DRC/LVS deep, Magic RC, ngspice-42. Labels kept separate:
**drawn/DRC/LVS** (west chain only) vs **geometry-only** (all other blocks).

## Shelf redesign (adopted partition)
Two 92 µm shelves cannot hold drawn OTA (139.2 µm tall) or switches (115.2 µm);
rotating OTA (139.2w×128.7h) still exceeds 92 µm; unequal shelves
148+8+40 leave a 66,000 µm² low shelf vs 138,926 µm² shared blocks. Adopted
**L-partition, signal-flow west→east**:
- **Tall-west zone x0–575, full 200 µm height**: mux switches → CGA caps → OTA,
  north M5 channel y176–198.6 (cinL/out/vcm/vdd + nd1/nd2 straps), south channel
  y2–24 (vss/inn/cinBr). OTA height fits with strap channel, no shelf claim.
- **East two-shelf zone x575–1650**: E_N y104–198 (h94, PQ/comp/state-caps/
  extra-caps/aux/resistors), 8 µm channel, E_S y2–96 (h94, Ref/BG/notch/LDO).
- **West void bins** (reclaimed whitespace): W_N_cap x166–430 y116–174
  (264×58, aux chop/trim part), W_N_sw x8–158 y145–174 (150×29, bias).

## Drawn compaction (scripts/gen068.py, same netlist/devices as 067)
Caps shifted west/down (CAP_X0 210→174, rows y58/90→50/82), OTA west
(OTA_DX 560→442). Chain bbox **560.7×191.1 µm** (x8–568.7) vs 067 678.7×191.1:
**−118 µm width, bbox area 107,150 vs 129,700 µm²**. Blocks: switches
150.2×115.2=17,303 µm², caps 18 pF (bbox 265×77 conservative), OTA
128.7×139.2=17,915 µm². Mux TG = tg_big assumption, NCASC bulk=vss, cap
common-centroid absent — all retained from 067. East blocks NOT drawn;
frame fill over east is placeholder.

## DRC / LVS (drawn only)
- **Frame 1650×200 + fill: foundry DRC SUCCESS, 0 violations** (deep).
- **Core no-fill: 13 violations, all die-level density** (DCF.1a×5, DCF.1b,
  PL.8, M1.4–M5.4, MT.3; 067 had 14) — zero geometry/via/well/MIM violations.
  Compaction introduced no new DRC class.
- **LVS core: "Netlists match"** vs as-laid augmented schematic (same as 067).

## Density windows (density068.json, frame incl. dummy fill)
165×200 columns: COMP 25.2–29.0%, POLY 42.3–57.2%. 165×100 half-windows:
COMP 24.2–30.2%, POLY 37.5–58.5%. Tall-west COMP 27.1%/POLY 48.0%, east
25.3%/56.5%, frame COMP 25.9%/POLY 53.6%, M1 63.9%, M3 61.3%.
**COMP ≤70% max (Mission039) OK in every window**; no POLY max in deck
(reported only). Core alone COMP 7.3%/POLY 3.4% of its bbox — fill/other
blocks mandatory. Geometry-estimate blocks' internal poly/COMP density is
**unknown and unchecked**; real east layout + fill exclusion will move these.

## Geometry packing (scripts/pack068.py, GEOMETRY ONLY)
Ledger: 066 total 272,926 + drawn switch excess 3,870 (17,303 vs 13,433
allowance) = 276,796 µm². Bins total 221,386 µm² for non-drawn blocks;
flexible rectangles h=bin height (extra caps h64), 4 µm gaps, aux split
W_N_cap/E_N (labelled), overlaps/OOB machine-checked incl. drawn+channels.
| scenario | total µm² | verdict | E_N used/spare µm | E_S spare |
|---|---:|---|---|---:|
| S1 066 areas, OTA upsize +20k | 276,796 | **FAIL** overflow 120.6 width; need 221,519 > bin area 221,386 before gaps — no assignment in these bins packs it | 1193.6/−120.6 | 19.6 |
| S2 ks1.10, upsize +2k | 258,796 | **PASS** overlaps 0, OOB 0 | 1002.1/70.9 (93.4%) | 19.6 (98.2% occ) |
| S4 ks1.10 +5k reserve | 261,796 | **PASS** overlaps 0 | 1034.0/39.0 | 19.6 |
| S3 extra caps at drawn density 1114 µm²/pF | 272,417 | **FAIL** this shelf assignment, overflow 141.9 width (area bound alone does not forbid; needs cap-pitch compaction or stacking over caps, neither assumed) | 1214.9/−141.9 | 19.6 |
| S5 extra caps hypothetical 648 µm²/pF pitch | 262,392 | PASS (pitch not drawn/DRC-checked) | 1058.3/14.7 | 19.6 |
W_N_cap occupancy 94.7%, W_N_sw 92.9% in all scenarios. S2 spare bin area
≈8,507 µm²; aux+state+comparator compact estimates (52,257 µm²) can grow
uniformly only **1.16×** before geometry breaks. **No full-AFE fit claim**:
fit is conditional on retiring the 20k OTA 3×-upsize allowance (ks1.10
adopted 066, but differential-CGA Gm2 growth unbudgeted beyond S4 5k),
extra caps at compact (not drawn-pitch) density, and compact aux/state/comp
estimates holding. Differential CGA redraw will change switch/cap areas.

## RC PEX / post-layout settling (Magic, 067 recipe, scripts/magic_rc068.py)
270 nets forced, well RC skipped: **224 X, 1,048 R** (median 24.7 ohm, max
16.1 kohm), **1,100 C, sum 3.18 pF** parasitic (067: 3.11 pF; sensitive-net
cap-to-supply slightly lower: CINL 82, CINBR 72, INN 56, OUT 46, VCM 34 fF;
VDD/VSS total higher). Static amp-phase spot sim (not a slot sim, as 067):
| corner | gain schem->RC | f3dB schem->RC | step err @295ns schem->RC |
|---|---|---|---|
| tt27 | 7.996->7.882 (-1.4%) | 855->745 kHz | +19.0->+23.7 mV (067 RC +23.9) |
| ss105 | 7.995->7.891 (-1.3%) | 648->591 kHz | +26.8->+31.2 mV (067 RC +31.3) |
Compaction is electrically neutral within noise of the spot sim;
**settling FAIL retained** (OTA UGB at beta=1/9 is the limiter, not layout).
Note: KLayout/Magic system libs (libgit2/ruby/libGLU) were absent at slice
start; restored as locally extracted debs in /tmp/syslibs (scripts document
this), no system install.

## Retained FAIL / NOT_QUALIFIED
CGA settling/injection/CMS + differential redesign (066/067, unchanged);
switch block +29% vs allowance; cap pitch density (1114 µm²/pF drawn vs
481 compact allowance) and ratio matching; aux/state/comp compact estimates
unproven drawn; east blocks undrawn so frame DRC-0 is fill-assisted;
geometry-block density unchecked; EM/IR, guard rings, well RC, flicker
fnoicor=1, 20 mV, crosstalk, POR42, sensor/referral freezes unchanged.
Production HOLD.

## Files
muxcgaota068_{core,frame}.gds, floorplan068.gds (marker layers, not DRC),
muxcgaota068_schem_augmented.spice, extracted068.cir, drc_{core,frame}.lyrdb,
lvs_core.lvsdb, info068.json, pack068_results.json, floorplan068.csv,
density068.json, layout068_core.svg (no fill), layout068_floorplan.svg
(no fill), scripts/{gen068,pack068,density068,svg068,magic_rc068,
postlayout068}.py + {klayout068,run_verify068}.sh, magic_rc/, decks/, logs/, raw/.
Next: (1) differential CGA area reserve into S4; (2) cap pitch compaction
drawn+DRC (S5 pitch proof); (3) draw aux/state/comp compact or re-ledger;
(4) switch trunk compaction; (5) east blocks drawn shelf by shelf.
