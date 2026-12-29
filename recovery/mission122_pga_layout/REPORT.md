# Mission122 PGA bottom-up layout 5LM — DRC/LVS/PEX
2026-12-28 GF180MCU, production HOLD, NO push, staged local.
AFE NOT closed, 0 fully qualified. Bottom-up block-by-block per owner:
BG done (113-121), PGA next. Drawing pga122_nofill.png/.svg (no fills,
actual GDS), also ~/workspace/pga122_nofill.png.

## Scope drawn
Mission111 chosen PGA (w1.5 chop switches, clockgen iref18uA):
pga_core + buf_core (folded-cascode chopped, ABBA common-centroid
input/fold/ncasc pairs split mirrored about routing spine, dummies),
both bias sets, R1/Rf real ppolyf_u W4 (Rf 8x22.785u seg interleaved
with R1 22.225u, dummy ends), Rnb/Rbnb 90k ppoly W1 10x24.4u,
Cfb 47pF as 3x75x100u 5LM MIM (MIMTM.8b max-area split) +
Cnb/Cbnb 10pF 100x50u MIM. Native 5LM (M4/M5 MIM-B).
Excluded separate blocks/ports: clockgen093 + bootstrap drivers
(chn/chp/chbr ports), bias current sources (pb_* iref ports),
Cmid10p/Cl3p load caps.

## PPA [M]
Cell 494.8x543.2um = 268,775um2/channel, AR0.91. x3 channels
806k um2 before clockgen/drivers/routing between channels.
Floorplan117 PGA envelope was 230x170=39.1k um2 — real drawn PGA
is 6.9x that; 117 floorplan does not fit (same lesson as BG118).
Drivers: input pair W480u/device, Cfb plate 22.5k um2, two cores.
Coverage COMP9.4/POLY5.4/M4 14.1/M5 12.1%; max100um window
COMP44.9/POLY23.5% (no max-density violation), M4/M5 85/83% in
cap band. Power schematic/PEX sim Idd 0.363-0.379mA ss105.
Spine 28 tracks, 47 nets, 83 registry devices (+dummies merged).

## Verification [M]
- Foundry DRC variant D (5LM mim-B): 24 violations, ALL density/fill
  (DCF.1a x16, DCF.1b, PL.8, M1.4-M5.4, MT.3), geometry 0.
- LVS deep 5LM vs pga122_augmented.spice: "Congratulations!
  Netlists match" (MOS multiset identical 77/77 after dummy merge;
  Rf L182.28/R1 L22.225/Rnb L244 extracted; Cfb A22500P).
  Bugs found/fixed en route: M4 trunks shorting through MIM bottom
  plates, NWELL overlap merging adjacent P-band bulks, CAPS channel
  bus overlapping BPMIR bus row, cap-drop pad touching trunk top,
  Rbnb array overlapping spine.
- PEX: Magic extract (642 caps, labelled-net total 6.59pF; largest
  NT370fF, ND2A300fF, ND1A256fF, G2 227fF, INN218fF, OUT213fF).
  Lumped per-net to vss [E] into Mission111 anchor decks ss105:
  anchor replicates 111 exactly (gain err +0.757%, asym 0.183%,
  ripple 20.6mVpp); PEX gain err +0.980% (gate <=2% PASS),
  asym 0.030% (<=0.5% PASS), ripple 18.1-18.8mVpp, offset
  +0.73uV in-ref, Idd 0.363-0.379mA. sim122.py, sim/results122.json.
  Limits: lumped caps only, no R extraction, ss105 only, no MC/noise
  post-layout, clockgen/drivers not in layout, density fill owed.

## Retained / next
Density fill die-level; clockgen+bootstrap driver layout (shared
per channel?); Cmid/Cl placement; x3 channel tiling + VREF/clock
routing; post-layout MC/fold noise; Rf recentre scale0.998 [E,111]
not applied (drawn scale1.0). Next bottom-up: Int1/Int2/COMP,
then LDO, POR/bias/clockgen, floorplan from real sizes.
Rerun: klayout venv gen122.py; draw122.py; ./run_verify122.sh;
magic_pex/run122.tcl; python3 sim122.py.
