# Mission 173 — global placement relief + reroute

Owner choice 2027-01-01: "Global placement relief + reroute".
No BG change, no push, staged local, production HOLD,
0 fully qualified.

## Plain verdict
**Placement relief works; DRT does NOT re-close.**
Best DRT trajectory 5,966 -> 1,888 -> 1,844 -> 714 -> 568 ->
479 -> 458 -> 437 -> 418 -> **356** (iter9, variant C).
Second DRT pass plateaued 636. Antenna/RCX STA not rerun:
meaningless until DRT converges. Mission157 DRT0/antenna0/STA
remain valid only for separate digital geometry.
Collision audit on GRT DEF: M2-M5 overlap vs analog170 metal
**0.0 um2** (tile blockage geometry correct; capacity is blocker).

## Variants measured [M]
All: LibreLane chip flow, GF180, M4/M5 tile blockage over
analog170 circuit metal (tiles172 4um, 6,704 rects),
CTS/PDN in flow, interface analog_if NOT integrated
(no pad/port freeze; 91 nets unconnected physically).

| Var | Placement blockage | Density | GRT cong | DRT iter0 | Verdict |
|---|---|---|---|---|---|
| A derate0 | hard full bbox+channel | 0.54 | 70 | 15,360 | killed, M2 shorts 7,796 |
| A partial M2.5/M3.3 | hard full | 0.54 | 74 | 11,179 | killed iter1, cut ~15% |
| B partial | stepped (notch open) | 0.49 | 99 | 10,809 | killed |
| C full derate M2.85/M3.65 | stepped | 0.49 | 834 | 5,966 | best 356 iter9, plateau |

Key lessons:
- Hard full analog placement blockage raises density
  0.49 -> 0.54 and DRT does not converge.
- GRT derating removal (Mission172 lesson) is wrong for DRT:
  M2 shorts dominate. Full derating 0.85/0.65 (153/157 proven)
  halves iter0 violations despite GRT congestion 834.
- Final DRC report (636): Short 581, Metal spacing 55;
  M4 414, M3 88, M5 70, M2 64; **601/636 inside analog bbox**
  = south escape corridor / tile-edge congestion, not NE.
  NE 21, NW 14 only. Placement relief fixed the notch trap;
  south-pad escape through analog voids is now bottleneck.

## Drawing
mission173_reroute.png: placed cells (38,277 PLACED in GRT DEF),
analog envelope + BG rect. No converged routed DEF to draw.

## Honest limits / next
1. South escape relief: reserve wider M4/M5 corridors through
   analog voids (analog-side keepout agreement), or move
   south pads / add east-west escape channel, or logic shrink
   Tier-2, or die 3.4mm owner cost decision.
2. Then DRT continuation seed change, antenna diode loops,
   RCX STA tt/ss/ff (ss 125C margin only), hold re-close
   (157 ss +32ps not carried over).
3. Physical interface hookup 91 nets + isolation, PDN strap
   ring, VREG25, eFuse, fill/density, signoff DRC/LVS/EM/IR.
4. BG quiet: tile blockage protects BG metal; digital in
   notch voids near BG = coupling risk, PEX owed.
