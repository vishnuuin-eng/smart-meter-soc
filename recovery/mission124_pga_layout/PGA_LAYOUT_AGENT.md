# PGA Layout Agent (reusable, GF180MCU 5LM)
Mission123, 2026-12-28. Production HOLD, no push. Reusable agent
spec that produced gen123.py from Mission122 (268,775um2) ->
Mission123 (114,867um2, -57.3%, DRC geometry 0, LVS match,
PEX ss105 gain +1.02%/asym 0.024%). Same schematic/devices/sizes;
no device size changed. Excluded as 122: clockgen093, bootstrap
drivers, bias current sources (iref ports), Cmid10p/Cl3p.

## Research applied (web, no paper needed from owner now)
- Hastings common-centroid rules: coincidence (same centroid),
  symmetry, dispersion; ABBA/interdigitation; dummies at array
  ends; identical surroundings/orientation/metal overhead.
  https://www.skillsurf.org/art_of_aicd/chapters/27-matching-layout/
- Device matching: compact arrays (gradient residual grows with
  array size squared), guard rings, symmetric/shielded routing,
  resistor identical straight segments, no turns in the resistor
  body (metal U-turns only), dummy ends.
  https://www.omarelsawy.com/notes/analog-design/layout/device-matching/
- Layout practice: MIM away from noisy/large-swing nodes where
  possible, bottom plate as shield (quiet net down), bias at the
  side with current-only routes, sensitive pair compact + shielded.
  https://www.ee.columbia.edu/~kinget/EE6350_S16/09_LNA_Yihan/Layout.html
Optional if owner has it: Hastings, "The Art of Analog Layout",
matching chapter (not required; web sources above were sufficient).

## Sizing table (unchanged from Mission111/122) [M]
PGA core: mp1/mp2 W480/L2 (48x10u fingers ea), mtail W480/L1,
mnf1/2 W160/L6, mnc1/2 W120/L3, mpref/mpout W120/L2,
mpc1/2 W160/L2, chop switches w1.5/L0.5, clamps W10/L0.5.
BUF core: bmp1/2 W80/L2, bmtail W240/L1, bmnf W80/L6,
bmnc W60/L3, bmpref/mpout W60/L2, bmpc W80/L2, switches w1.5.
Bias: mbpr W60/L2, mbbias/srcnb W10/L2, mbnr W20/L6, dnb W10/L8
(+BUF equivalents at half/quarter size). Full list:
pga123_augmented.spice (83 registry devices + dummies).
Resistors ppolyf_u: Rf L182.28/W4 (8x22.785 seg), R1 L22.225/W4,
Rnb/Rbnb L244/W1 (10x24.4 seg). Caps 5LM MIM-B 2fF/um2:
Cfb 3x75x100u=45pF, Cnb/Cbnb 100x50u=10pF ea.

## Matching groups
- ABBA pairs (IN, FOLD, NCASC, BFOLD, BNCASC, BIN): identical
  finger sequences to 122, stacked 2 levels (122 L row = level0,
  R row = level1 reversed), level1 shifted half finger pitch so
  M2 terminal verticals interleave. Both devices shift equally,
  centroid coincidence preserved; array footprint ~half width,
  gradient residual smaller (compact array). Dummies both ends
  of every row, same W/orientation.
- PMIR/BPMIR: mirror devices contiguous in one row, cascodes in
  second row, dummy ends, separate NWELL taps per bulk group.
- Resistors: 2-column fold, segment L/W unchanged, dummy ends
  each column; R1 at centre of Rf column B (centroid approx:
  Rf x-centroid between columns, R1 in east column - retained
  approx, ratio set by segment count/length, same unit segment).
- Switches/clamps: L/R rows side by side in one strip, dummies.
- Guard ring COMP/PPLUS/M1 around cell, vss tied to spine.

## Floorplan / aspect
Strips (shared bus channel per strip), bottom->top:
RES | SW(+DNB nested east) | FOLD | NCASC | TAIL(stacked) |
PMIR | BIAS | BSW | BPMIR | BFOLD(+BTAIL stacked) |
BNCBIN(BIN stacked) | IN (top, east cap column clear of its
channel). MOS/resistor width <=252um west, east M4 trunk spine
x256+, MIM east column x170-246 over strip empties.
Cell 287.6x399.4um AR0.72 (122: 494.8x543.2 AR0.91).
Coverage COMP21.3/POLY12.8/M4 32.3/M5 28.6% (122 COMP9.4%);
max100um window COMP55.1/POLY30.9/M4 79.9/M5 74.7%.

## Optimisation rules (agent procedure)
1. Never anchor rows to a central spine leaving side empties.
   Pack rows into strips; nest small bands (SWP, BIAS, DNB,
   BTAIL, BIN) into side empties / shared strips. One bus
   channel per strip; a net appearing in one strip costs one
   track once, not per band.
2. Stack ABBA pairs 2-level instead of splitting L/R.
3. Overlay MIM (M4/M5) over empties, not a cap band.
   HARD KEEPOUT: no VIA2 (or VIA3) landing under FUSETOP -
   GF180 LVS deck via2.not(fusetop) disconnects it (found
   Mission123: SWP/Rbnb floating). Cap terminals route direct
   on M5 east to spine trunks (top and bottom plate, separate
   M5 tracks, MT spacing 0.46). Plates must not cover a bus
   channel whose VIA2 landings sit under the plate: rearrange
   east-terminal strips west (stack/nest) or move plate.
   Cnb/Cbnb over RES below its channel (bottom vss shields
   resistors), drop VIA2 lands above plate.
4. Fold resistor arrays into 2 columns, dummy ends each column,
   series mid-net between columns (extraction merges to one
   resistor; augmented spice splits per column, combine=true).
5. Routing: east spine sized to actual trunk tracks (31 tracks
   x0.8um pitch, M3/M4 w0.44, min w/s 0.28/0.28), trunk track
   sharing by y-span interval colouring (extend span to cap
   direct-connection y or the via lands on another net's trunk
   segment - found Mission123 inn/pb_fold). Bus channel track
   sharing by x-interval colouring: local nets (one strip only:
   cla0/clb0/bcla0/bclb0/nb/no/bnb/bno/rf_mid/rnb_mid/
   rbnb_mid) share tracks with disjoint-interval nets
   (RES 12->9, SW 20->18, BIAS 12->10, BSW 18->16 tracks).
   Channel pitch 0.8um, overhead 2.9um (M2 vertical end to
   next-strip vertical gap >=0.5).
6. Terminal escape: contiguous same-net source/gate runs >=4
   fingers get M1 rails (source rail above s/d straps, gate
   rail at gate-M1 level), one vertical per run; drains of
   source-railed fingers escape on a bar below the source rail.
   Remaining M2 vertical x assigned by backtracking (DFS) with
   geometric spacing (same-net shapes too: DRC spacing is not
   net-aware), M1 connector bars, VIA spacing, FUSETOP keepout.
   Greedy assignment fails in stacked rows - use DFS.
7. Density: max-window checked in generator; min-density/fill
   (DCF/Mx.4/PL.8/MT.3) is die-level, retained.

## Verification gates (all must pass, in order)
1. Generator asserts: grid, track counts, DFS assignment found.
2. Foundry DRC variant D (5LM mim-B): geometry 0, density only.
3. LVS deep 5LM vs augmented spice: "Netlists match".
   Dummy resistor aggregate tuned to extraction (RRdum).
4. Magic PEX, lumped per-net caps to vss [E] into Mission111
   anchor decks ss105: gain err <=2%, asym <=0.5%, ripple/Idd
   reported vs anchor (anchor must replicate 111 exactly).
5. Drawing no-fills PNG+SVG from actual GDS; copy PNG to
   ~/workspace/pga123_nofill.png and verify file exists there.
6. ZIP verified on disk (unzip -t), probe rerun from extracted
   ZIP alone. No push without owner instruction.

## Alternatives rejected
- Central spine + L/R split (122): 268,775um2, side empties.
- Cap band (122): +118um height. Cap column east of spine:
  +75um width. Splitting Cfb into 6x75x50: more drop routing,
  same plate area, no height saving once keepout applied.
- Bus track sharing for trunk nets: impossible, every bus
  crosses spine x at distinct y; sharing only for local nets.
- M2 horizontal buses / M4 horizontal jogs: cross verticals /
  short trunks. M1 rails for alternating drains: short.
- Rotating/resizing MIM plates or resistor segments: device
  size change, not allowed; plate split count kept as 122.
- Vias under MIM plate: LVS-disconnected + reliability keepout.

## Retained limits
Density fill die-level; Cfb2 plate overlaps IN level0 east
fingers in plan (coupling inn/out to input pair east fingers,
PEX lumped captures part; G1 PEX cap 350fF vs G2 213fF);
R1 centroid x-offset (east column); lumped PEX only, no R
extraction, ss105 only, no post-layout MC/noise; clockgen/
drivers/Cmid/Cl not in layout; x3 channel tiling + inter-
channel routing not done; Rf recentre scale0.998 not applied.
Next: Int1/Int2/COMP bottom-up, then LDO/POR/clockgen,
floorplan from real block sizes (PGA now 114.9k um2/ch).

## Mission124 addendum: multiplier vs fingering (owner-directed research)

Sources (web, accessed 2026-12-29): IITM EE5325 analog layout lecture
(common-centroid/fingering), Hastings matching rules via layout notes
(coincidence, symmetry, dispersion, compactness), Omar Elsawy
common-centroid/device-matching notes, Electronic Design PGA switch
arrangement article (switch parasitics/Ron, unit-cell switch+resistor,
equal path lengths, thermal centreline).

Rules now mandatory in the agent:
1. **Fingering (nf)**: a wide device is split into unit fingers in ONE
   continuous active island, adjacent fingers sharing the S/D diffusion
   region between them when they have a common S/D net. Orientation per
   finger is chosen so the shared net is on the shared side (ABBA pair:
   A-B-B-A shares drain/source regions, drains inside where possible to
   halve drain junction capacitance). Gate resistance falls ~1/nf^2;
   gate poly heads top+bottom, contact at top head.
2. **Multiplier (m)**: matched/ratioed devices use identical unit
   fingers; ratio is set by multiplier count, never by changing unit
   W/L. Island break (extra gap) where no common S/D net, dummy, W
   change or bulk-group change: those are multiplier unit blocks
   (e.g. NCASC unit-pair blocks, switch unit cells, resistor units,
   MIM unit caps).
3. **Common-centroid**: ABBA dispersion (not AABBBBAA), coincident
   centroids, dummy fingers at both array ends tied to the well-tap
   strip, identical orientation/current direction/surroundings/metal
   overhead. Resistors: Rf/R1 3x3 common-centroid grid (R1 centre,
   8 Rf ring segments, dummy rows); Rnb/Rbnb ABBA unit columns.
   Caps: identical MIM unit plates in a bank, bottom plate to the
   driven/shield net (out/vss), top plate to the sensitive net.
4. **Escape capacity check**: vertical M2 escapes per strip must fit
   channel width at >=0.7um pitch; a 3-row input array (291 escapes
   in 138um) is infeasible and was rejected by measurement, 2 rows used.
5. **Nested-row clearance**: tap-strip terminal pads and NWELL/implant
   expansions of side-by-side rows must not overlap (BFOLD/BTAIL tap
   short found by LVS in Mission124, fixed by spacing).
6. Switches are laid out as symmetric L/R unit-cell halves with the
   clamp/diode nested at the centre, equalising path lengths.
