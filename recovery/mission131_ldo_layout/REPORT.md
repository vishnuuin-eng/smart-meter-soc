# Mission131 LDO layout optimised (place near) + LVS fix
No push, production HOLD, AFE not closed, 0 fully qualified.
Owner: "Optimise the layout, place them near" (Mission130 was
423.6x919.8um single tall column, east side empty above caps).

## Placement change [M]
Same devices/sizes/fingering as Mission130/108 candidate, no
schematic change. Two-column pack:
- West column: RES divider/attenuator-upper, RES3 mega Rgpd/Rcpu,
  RES2B small resistors (Rz/Rgc/Rsense/Rg) below mega.
- East column beside it: MOS strips ERRIN..COMP (x offset +322),
  RES2A attenuator-lower RA2/RB2 below comparator, near na/nb users.
- MIM caps moved from east strip into east-column empties beside
  error/pass/precharge rows and beside RES2A (near gpass/gpre users).
- BUF inv row and COMP inv2 row repositioned to avoid overlap.
Result: 568.6x506.9um = 288,223um2, AR1.12 near-square,
-26.0% vs Mission130 389,627um2. Still 4.1x Mission117 LDO
envelope (70k): mega/attenuator ppoly resistors dominate;
further shrink needs schematic change (MOS pseudo-resistor /
high-sheet / narrower W), owner call, not done here.

## LVS fix [M]
Mission130 LVS mismatch root-caused via lvsdb cross-reference:
7 resistors flagged parameter-W (augmented L/value nominal vs
extracted end-effect L, e.g. R1 2839.81 vs 2839.83um), plus mega
resistors extract combined (single 3.3Mohm) vs augmented split
A/B, plus caps aggregated A/P vs per-unit. Fixed augmented:
mega as single combined, caps per-unit W/L, resistor L/value
aligned to extracted. Topology was already identical.

## Verification [M]
- Foundry DRC variant D: geometry 0, 18 density/fill only
  (DCF.1a x11, DCF.1b, M1-M5.4, MT.3, PL.8) — same as Mission130.
- LVS deep 5LM: "Congratulations! Netlists match."
- PEX-est sim [E lumped caps, same as 130]: anchor exact vs
  Mission108 (tt27 PSRRmin 35.82, ss105 34.46, ff-40 43.15dB,
  vout 2.4921-2.4928V); pexest 35.43/34.04/42.14dB, vout unchanged.
  No signoff RC/MC/noise post-layout; Magic PEX not rerun.

Retained: density fill, bulk body/gp dynamic wells, inrush
58.9mA board limit, brownout/latch MC post-layout, mega-resistor
area decision. Next bottom-up: POR/bias/clockgen, then floorplan
from real sizes.
