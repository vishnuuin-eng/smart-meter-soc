# Mission033 layout — contact DRC iteration (OTA clean029 finger arrays)
KLayout 0.30.14 (~/workspace/tools/klayout030), GF180MCU foundry deck
~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc, variant=gf180mcuD,
workers=1 threads=1, full deck. No push/ZIP.

## Root cause (mission032)
CO.1 is exact-size: `contact.edges.without_length(0.22.um)` — every contact edge must be
exactly 0.22um. Mission032 snapped all coords to a 0.02um grid (deck grid is 0.005um,
geom.rb ongrid), e.g. contact x 0.39->0.40, 0.61->0.60 => 0.20um wide. Measured in its GDS:
483 contacts 220x220, 339x 200x220, 87x 220x200, 50x 240x200 (959 total).
CO.8: gate contact 0.15um from COMP < 0.17 required. DF.13/14_MV: no well/substrate taps.
Note: mission032 CHECKPOINT claims best 1334 violations; preserved drc032.log tail shows
4255 (CO.1 3836, CO.6 137, CO.8 137, DF.13_MV 103, DF.14_MV 34, density 8) — log/checkpoint
inconsistent, both cited here, neither re-run.

## Rules extracted (rule_decks/contact.rb, comp.rb, geom.rb, metal.rb, dualgate.rb)
CO.1 exact 0.22; CO.2a spacing>=0.25 (CO.2b>=0.28 in 4x4+ arrays); CO.3 poly overlap>=0.07;
CO.4 comp overlap>=0.07; CO.6 M1 overlap>=0.005, CO.6a EOL>=0.06, CO.6b adjacent>=0.06;
CO.7 comp-contact-to-poly>=0.15; CO.8 poly-contact-to-comp>=0.17; CO.10/11 no gate/field contact;
grid 0.005; DF.13_MV/DF.14_MV tap within 15um (dualgate=MV); DF.3a_MV comp space>=0.36;
DF.4c_MV nwell/PCOMP>=0.6, DF.4d_MV nwell/NCOMP>=0.16; DV.6 dualgate enclose comp>=0.24
(substrate tap exempt), DV.8 enclose poly>=0.4; M1 width/space>=0.23.

## Fix (gen_gds.py, integer-nm, 5nm-grid asserted, no snapping)
Contacts exact 220x220 (966 S/D+gate, verified by readback); S/D contact comp enclosure 0.39,
poly gap 0.39, M1 enclosure 0.14; gate contact lifted to 0.25 from COMP, poly enclosure 0.13,
M1 pad enclosure >=0.13. Round 2 adds per-array continuous tap strip (ntap in nwell / ptap,
comp y-3.2..-2.2, contacts every 4um, M1 strap; worst active-to-tap 12.2um < 15um).
Cost: row pitch 24um incl. tap strip; top ~333x149um, deck area 45,409um2 vs 332x108 before.

## DRC results (full foundry deck, honest)
Round 1 (exact contacts + CO.8 fix, no taps): FAILURE 148 =
 DF.13_MV 104, DF.14_MV 34, density 10 (DCF.1a 2, DCF.1b 1, PL.8 1, M1.4/M2.4/M3.4/M4.4/M5.4/MT.3 1 ea).
 All CO.* = 0. Log drc_r1.log / drc_r1.lyrdb, GDS ota_clean029_cells_r1.gds.
Round 2 (+ tap strips): FAILURE 10 = density only (same 10 as above).
 All geometry rules incl. CO.*, DF.*, DV.*, NP/PP, NW, PL, M1 = 0.
 Log drc_r2.log / drc_r2.lyrdb, GDS ota_clean029_cells_r2.gds (123KB, 1189 contacts).

## Verdict
CONDITIONAL_PASS for cell-array geometry: contact/tap DRC closed by construction.
Density FAIL retained honestly — DCF/PL.8/M*.4/MT.3 are die-level coverage/fill rules
(no M2-M5/MT drawn, no dummy fill); not fixable legitimately at cell-array level, needs
die floorplan + dummy fill. NOT full OTA layout, NOT LVS, no routing/interconnect between
arrays, dummy/ABBA labels not electrically distinguished. Production HOLD unchanged.
Next: interconnect + LVS vs clean029 netlist, compact row pitch, die-level fill plan.
