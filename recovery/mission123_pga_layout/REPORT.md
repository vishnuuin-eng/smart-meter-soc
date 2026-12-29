# Mission123 PGA layout agent + optimised compact layout 5LM
2026-12-28 GF180MCU, production HOLD, NO push, staged local.
AFE NOT closed, 0 fully qualified. Owner: Mission122 PGA layout
looked bad, wants PGA layout agent + perfect optimised layout.
Agent spec: PGA_LAYOUT_AGENT.md. Drawing pga123_nofill.png/.svg
(no fills, actual GDS), also ~/workspace/pga123_nofill.png
(verified on disk).

## Research applied (web; no paper needed from owner now)
Hastings common-centroid coincidence/symmetry/dispersion, ABBA,
dummies, identical surroundings/orientation/metal overhead
(skillsurf.org/art_of_aicd/chapters/27-matching-layout);
compact arrays (gradient residual ~ array size squared), guard
rings, symmetric/shielded routing, resistor identical straight
segments no body turns (omarelsawy.com/notes/analog-design/
layout/device-matching); MIM away from noisy/large-swing,
bottom-plate shield, bias at side current-only routes
(ee.columbia.edu/~kinget/EE6350_S16/09_LNA_Yihan/Layout.html).
Optional: Hastings "The Art of Analog Layout" matching chapter
if owner has it - not required, web sources sufficed.

## What changed vs 122 (same schematic/devices/sizes/matching)
- ABBA pairs stacked 2-level (same finger sequences, level1
  half-pitch shift, centroid preserved) vs split L/R of spine.
- Small bands nested into shared strips: SWN+SWP+DNB,
  BIASP+BIASN, BSWN+BSWP, BFOLD+BTAIL, BNCASC+BIN(stacked),
  TAIL stacked. 17 bands -> 12 strips, one channel per strip.
- Resistors folded 2 columns (Rf/R1, Rnb, Rbnb), segment
  L/W unchanged, dummy ends each column, R1 centre of column B.
- MIM overlaid over empties: Cfb 3x75x100 east column x170
  over SW/FOLD/NCASC/TAIL/PMIR/BIAS/BUF empties, terminals
  direct on M5 east to spine trunks; Cnb/Cbnb over RES below
  its channel (vss bottom shields resistors). No cap band.
  Key find: no VIA2/VIA3 landing under FUSETOP (GF180 LVS
  via2.not(fusetop) disconnects it) - east-terminal strips
  rearranged west so no landing sits under a plate.
- East spine sized to actual tracks: 31 tracks x0.8um pitch
  (122: 28 tracks in 42um spine), bus channel x-interval
  track sharing for local nets (RES12->9, SW20->18,
  BIAS12->10, BSW18->16), tighter channel overhead.
- Source/gate M1 rails for contiguous same-net runs >=4
  fingers, DFS backtracking M2 vertical assignment with
  geometric spacing + FUSETOP keepout.
Excluded as 122: clockgen093, bootstrap drivers, bias current
sources, Cmid10p/Cl3p. Native 5LM M4/M5 MIM-B.

## PPA [M] before -> after
Area 494.8x543.2=268,775 -> 287.6x399.4=114,867um2/ch
(-57.3%; target >=30%, stretch 40% - exceeded). x3 channels
806k -> 345k um2 before clockgen/drivers/inter-channel routing.
Coverage COMP9.4->21.3, POLY5.4->12.8, M4 14.1->32.3,
M5 12.1->28.6%; max100um window COMP55.1/POLY30.9/M4 79.9/
M5 74.7% (no max-density violation). Spine 31 tracks, 50 nets,
83 registry devices (+dummies). Power PEX sim Idd
0.364-0.381mA ss105 (122: 0.363-0.379mA).

## Verification [M]
- Foundry DRC variant D (5LM mim-B): 13 violations, ALL
  density/fill (DCF.1a x6, DCF.1b, M1.4, M2.4, M3.4, M5.4,
  MT.3, PL.8), geometry 0. (122: 24 density, geometry 0;
  M4 density now passes from cap overlay.)
- LVS deep 5LM vs pga123_augmented.spice: "Congratulations!
  Netlists match" (Rf L182.28/R1 L22.225/Rnb/Rbnb L244,
  Cfb A22500P merged, Cnb/Cbnb A5000P). Bugs found/fixed:
  VIA2 under FUSETOP disconnecting SWP/Rbnb, inn trunk span
  not reaching cap connections (landed on pb_fold segment),
  dummy drain landings under plate edge, NWELL level spacing,
  M2 vertical same-x collisions in stacked rows.
- PEX: Magic extract (572 caps, labelled-net total 9.47pF;
  largest OUT497fF, NT467fF, G1 350fF, NB_CASCN 295fF,
  ND1A 286fF, INN 244fF). Lumped per-net to vss [E] into
  Mission111 anchor decks ss105: anchor replicates 111
  exactly (gain err +0.757%, asym 0.183%, ripple 20.6mVpp);
  PEX gain err +1.022% (gate <=2% PASS), asym 0.024%
  (<=0.5% PASS), ripple 18.8-21.1mVpp, offset +2.6uV in-ref,
  Idd 0.364-0.381mA. sim123.py, sim/results123.json.
  (122 PEX: +0.980%/0.030%/18.1-18.8mVpp - comparable,
  ripple slightly worse at -57% area.)
  Limits: lumped caps only, no R extraction, ss105 only,
  no MC/noise post-layout, clockgen/drivers not in layout,
  density fill owed, Cfb2 plate overlaps IN level0 east
  fingers in plan (G1/G2 PEX cap asymmetry 350/213fF),
  R1 centroid x-offset east column (approx retained).

## Retained / next
Density fill die-level; clockgen+bootstrap driver layout;
Cmid/Cl placement; x3 channel tiling + VREF/clock routing;
post-layout MC/fold noise; Rf recentre scale0.998 [E,111]
not applied (drawn scale1.0). Next bottom-up: Int1/Int2/COMP,
then LDO, POR/bias/clockgen, floorplan from real sizes
(PGA 114.9k um2/ch vs floorplan117 envelope 39.1k - still
2.9x, floorplan must be redone from real block sizes).
Rerun: klayout venv gen123.py; draw123.py; ./run_verify123.sh;
magic_pex/run123.tcl; python3 sim123.py; python3 probe123.py.
