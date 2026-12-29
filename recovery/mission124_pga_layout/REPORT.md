# Mission124 PGA layout: multiplier/fingering research + redesign

Owner direction (2026-12-29): Mission123 layout rejected ("not at all
good"); research PGA/layouts on the web, use multiplier, fingering and
all concepts, come up with a good layout. No push.

## Research applied (web, accessed 2026-12-29)
- IITM EE5325 analog layout lecture: multi-finger devices, common-centroid.
- Hastings matching rules: coincidence, symmetry, dispersion, compactness;
  ABBAABBA dispersion beats AABBBBAA; many small CC sub-arrays beat one big.
- Device-matching notes: identical unit size, ratio by multiplier count,
  even multipliers, dummy boundary cells, identical orientation/surroundings.
- Electronic Design PGA switch arrangement: switch parasitics/Ron can ruin
  a PGA; unit-cell switch layout, equal path lengths, thermal centreline,
  shield input coupling.
- No paper/book needed from owner for this slice. Hastings resistor/BJT
  chapter remains optional for later blocks.

## What was wrong in Mission123 and what changed
Mission123 drew every finger as a separate COMP island (multiplier copies
with own active), an east trunk spine blob, a cap plate over the input
pair, and unlabelled strips. Mission124:
- **True fingering**: continuous active island per array, adjacent fingers
  share the S/D diffusion region between them when they have a common S/D
  net; per-finger orientation puts the shared net on the shared side
  (ABBA pair shares regions, drains inside). Contact columns + M1 straps
  on shared regions, gate poly heads top+bottom, dummy fingers at both
  ends tied to the well-tap strip.
- **Multiplier unit blocks**: island break where no common S/D net / dummy
  / W change / bulk-group change (NCASC unit-pair blocks, switch unit
  cells, resistor units, MIM unit caps). Ratio by count, unit size fixed.
- **Common-centroid**: IN/FOLD/PMIR/BIN/BFOLD ABBA pair rows (2 rows,
  half-pitch offset); Rf/R1 3x3 CC grid (R1 centre, 8 Rf ring segments,
  dummy rows); Rnb/Rbnb ABBA unit columns (unit L12.2/W1, 20 units each);
  Cfb 3x unit MIM plates east of the MOS field (not over the input pair),
  bottom plate to driven `out` (shield), top to sensitive `inn`;
  Cnb/Cbnb 4x unit plates over the resistor grid, bottom `vss`.
- **Signal flow bottom->top**: RES -> IN -> CHOP SW -> FOLD -> NCASC+TAIL
  -> PMIR -> BIAS -> BUF SW -> BUF NCASC/PMIR -> BUF FOLD/IN/TAIL.
  Switches as symmetric L/R halves with clamp/diode nested at centre.
- **Escape capacity measured**: a 3-row input array needs 291 M2 escapes
  in a 138um channel (infeasible at 0.7um pitch); 2 rows used.
- LVS found and fixed a real tap-strip short at the BFOLD/BTAIL boundary
  (tap terminal pad overlapping the neighbouring tap strip) and a
  terminal-rename collision that dropped BFOLD fold terminals.

## PPA (measured, drawn GDS)
- Cell 310.6 x 369.8 um = **114,860 um2/channel** (Mission123: 114,867;
  same area, more square aspect 0.84 vs 0.72). x3 channels = 344,580 um2
  before clockgen/bootstrap drivers/routing between channels.
- Same devices/sizes as Mission111/123 (w1.5 switches, iref18uA anchor);
  excluded: clockgen, bootstrap drivers, bias current sources, Cmid/Cl.
- Coverage COMP 21.2 / POLY 12.9 / M4 31.7 / M5 28.7 %.

## Verification
- Foundry DRC (KLayout GF180 5LM): **geometry 0**; 15 density/fill
  violations retained (DCF/M*.4/MT.3/PL.8), same class as Mission123.
- LVS deep 5LM: **Netlists match** (augmented netlist incl. dummies).
- Magic PEX (lumped caps per labelled net [E], 563 caps, 9.03pF labelled):
  ss105 gain **+1.001% PASS**, asym **0.023% PASS**, ripple 18.8-20.4mVpp,
  Idd 0.364-0.381mA. Anchor replicates Mission111 (+0.757% gain err).
  Rf recentre still owed (gain +1% class, unchanged from schematic).

## Retained limits (honest)
- Density fill not drawn; lumped-cap PEX at ss105 only; no post-layout
  MC/noise; clockgen/drivers/Cmid/Cl excluded; east spine + bus channels
  still dominate the drawing visually; cap bank plates are empty outlines
  in the no-fill view (MIM plates). Area did not improve vs 123 - the win
  is craft (shared diffusion, CC, unit blocks), not area.
- Production HOLD, AFE not fully qualified, no push (owner instruction).

## Files
gen124.py, draw124.py, sim124.py, probe124.py, run_verify124.sh,
magic_pex/run124.tcl, pga124.gds, pga124_augmented.spice, info124.json,
pga124_nofill.png/.svg, drc124.log/.lyrdb, lvs124.log, extracted124.cir,
pex_caps124.json, sim/results124.json, PGA_LAYOUT_AGENT.md (updated with
multiplier/fingering rules). Rerun: gen124.py; run_verify124.sh;
LD_LIBRARY_PATH=~/workspace/tools/klayout-libs magic run124.tcl;
sim124.py; probe124.py.
