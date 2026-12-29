# Mission128c COMP layout bottom-up (GF180 5LM)

Owner direction: COMP layout bottom-up, PGA Mission124 methods,
compact fingering/multipliers/CC/dummies, DRC/LVS/PEX sim, PNG
no-fill, honest report, no push. Production HOLD.

## Schematic found
Mission093 candidate **cmfb_half+b1p, Ccomp 15 pF adopted**:
`preamp091 rbias=600k maintm=6 auxm=2 qm=1 ccomp=15p` (dual-pair
CMFB preamp, R loads 165k, tail main m6 + aux m2) + `comp091`
two-stage latch + 1 pF buckets cp/cn. Schematic evidence (093):
kick MC max CM 0.176 mV (64 seeds), offset sigma 0.584-0.610 mV
(~0.71 mV with R-mismatch scenario), CMFB CM error <=9.3 mV.
No later comparator schematic supersedes it (107/112 cite 093).

## Layout (gen128.py, Mission124 machinery)
Signal flow bottom->top: RES -> PRE -> CMFB -> LATCH1 -> LATCH2
-> DIV, east M4 spine (18 tracks), guard ring.
- **True fingering**: all W10-unit MOS fingered to W5 fingers
  (total W unchanged), shared-diffusion islands, ABBA dispersion,
  dummy fingers both ends tied to tap strip, gate heads both ends.
- **Common-centroid**: preamp input pair 2-row cross-quad
  (16xW5 each), CMFB quad cross-quad split across PRE/CMFB strips,
  tail/aux 3:1 centroid seq (T T T A T T A T T A T T A T T T),
  latch input/NB-NA/PA-PB/precharge/load/mirror/ct ABBA.
- **Rload pair**: ppolyf_u W1, unit seg L23.57 x20/resistor
  (471.4 sq = 164.99k), ABBA columns A B B A, dummy rows.
- **Divider/rbias**: ppolyf_u_3k W1 unit seg L6.67 (20.01k/unit);
  divider CC columns Rd1 Rd1 Rd2 Rd1 Rd1 (800.4k/200.1k, centroid
  col 2 both), Rb 3 cols x10u = 600.3k, dummy rows. 3k flavor is
  a layout choice (schematic ideal R); TC/corner effect measured
  in as-laid sim below.
- **Caps**: Ccomp 15p = 3x5p MIM units (2 over Rload grid, 1 over
  DIV), buckets 1p each over DIV east; bottom plate vss (shield),
  top plate vo / cp / cn. Terminals drop to strip channel routing
  (direct M5 spine bars shorted cp/cn/vo/vss - found by LVS, fixed).
- **Bulk discrepancy [retained]**: lnb/lna bulk=vss as-laid
  (schematic nt2) and lt2 bulk=vss (schematic nsw2); no DNWELL
  isolation in this cell, same convention as Int2 NCASC. LVS
  initially caught nt2|vss substrate short. DNWELL owed if
  source-bulk tie is required; sim below quantifies as-laid.
- Excluded: clockgen, pb_t1/pb_t2 bias sources, vrefcm generator,
  Int2 driver. nb exposed as port (schematic pin).

## PPA (measured, drawn GDS)
- Cell **184.2 x 197.1 um = 36,306 um2/channel**; x3 = 108,918 um2
  before inter-channel routing/clockgen. Inside Mission093
  estimate 35-41k um2/ch.
- Coverage COMP 14.3 / POLY 10.9 / M1 11.8 / M2 5.4 / M3 8.3 /
  M4 27.3 / M5 23.5 %.
- Idd as-laid+PEX 26.8 uA tt27 / 22.5 uA ss105 (anchor 28.2/27.6;
  ss drop is 3k rbias TC/corner, CMFB still holds CM).

## Verification
- Foundry DRC (KLayout GF180 5LM): **geometry 0**; 10 density/fill
  violations retained (DCF.1a x2, DCF.1b, M1.4-M5.4, MT.3, PL.8),
  same class as Mission124 PGA (15). Density fill not drawn.
- LVS deep 5LM: **Netlists match** (augmented netlist incl.
  dummies, poly_res=3k, mim_option=B).
- Magic PEX: 528 caps, lumped per labelled net to vss [E]
  (CP 190f, CN 181f, INP 99f, INN 102f, VO 256f labelled).
- Sim (sim128.py, ngspice, floating 2pF source, Vid 5mV):
  | variant | kick CM tt/ss mV | diff tt/ss mV | delay tt/ss ns | CM tt/ss V | Idd tt/ss uA |
  |---|---|---|---|---|---|
  | anchor (093 replicate) | 0.167/0.163 | 0.101/0.083 | 44.1/82.7 | 1.647/1.649 | 28.2/27.6 |
  | bulk=vss only | 0.164/0.165 | 0.107/0.089 | 9.2/28.1 | same | same |
  | anchor+PEX caps | 0.138/0.136 | 0.087/0.072 | 51.7/95.5 | same | same |
  | **as-laid+PEX** | **0.136/0.132** | **0.092/0.077** | **13.0/36.4** | **1.647/1.646** | **26.8/22.5** |
  Vid=1mV tt as-laid+PEX: CM kick 0.144 mV, delay 22.6 ns,
  correct. All decisions correct. Kick CM stays below the
  schematic MC max 0.176 mV at tt/ss105 (nominal, no mismatch).
  Preamp gain (OP diff/Vid) as-laid 29.5 tt / 25.7 ss105
  (anchor 29.2/24.7). Bulk=vss latch is faster in deck
  (source-bulk junction loading removed [E mechanism]) - not a
  reason to drop DNWELL without offset/MC evidence.

## Retained limits (honest)
- Density fill not drawn (10 DRC); lumped-cap PEX only, tt/ss105
  nominal - no post-layout mismatch MC (offset sigma 0.6 mV class
  remains schematic evidence; Rload W1 matching unproven),
  no noise, no ff-40, no large-overdrive recovery re-check.
- Bulk=vss vs schematic nt2/nsw2 (DNWELL owed); 3k divider/rbias
  TC shifts Idd ss105 -19% vs anchor (CM held, gain held).
- East spine + channel routing still dominate visually; cap
  plates are outlines in no-fill view; bucket placement x-asymmetric
  (cp/cn PEX cap 190f vs 181f).
- vrefcm/pb_t bias/clockgen excluded; production HOLD, AFE not
  fully qualified, no push (owner instruction).

## Files
gen128.py, draw128.py, sim128.py, probe128.py, run_verify128.sh,
magic_pex/run128.tcl, comp128.gds, comp128_augmented.spice,
info128.json, comp128_nofill.png/.svg, drc128.log/.lyrdb,
lvs128.log, extracted128.cir, pex_caps128.json,
sim/results128.json. PNG also at ~/workspace/comp128_nofill.png.
Rerun: klayout030-venv python gen128.py; run_verify128.sh;
magic_pex magic run128.tcl; python3 sim128.py; probe128.py.
