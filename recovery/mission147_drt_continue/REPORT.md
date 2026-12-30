# Mission147 — Continue DRT iterations from Mission145 checkpoint
2026-12-30. Owner approved "Continue DRT iterations now". No floorplan/logic/
BG/SRAM change. No push, production HOLD, AFE not closed, 0 fully qualified.
DRT NOT closed: plateau at 218 violations.

## Resume method
- Resumed from saved checkpoint, not zero: Mission145 step42
  drt-run-0/chip_pads.odb (iter3 complete, 504 violations; antenna-repair
  drt-run-1 had been interrupted empty).
- Standalone OpenROAD (pnr-venv) loading GF180 LEFs + checkpoint ODB,
  detailed_route -droute_end_iter 10 -or_seed 42, per-iteration DRC
  reports checkpointed (chip_pads.drc-1..10.rpt). Note: a fresh
  detailed_route call resets the ripup schedule, so early iterations
  re-rip and count rises before falling — labelled, not hidden.

## Iteration trajectory [M]
Mission145: iter0 7218 (4462 at 100% marker), iter1 1894, iter2 1777,
iter3 504.
Mission147 call 1 (seed 42): 554, 554, 552, 399, 296, 281, 260, 243,
221, 220, 218 (iters 0-10). Final iterations plateau: 221->220->218.
Mission147 call 2 (seed 123, from call-1 routed ODB, stopped at plateau):
258, 258, 258, 215, 215, 212, ~209 at iter6 partial. Gains ~3/iter.
Stop criterion met: two continuation calls plateau near 210-220;
iterations alone will not reach zero in a reasonable bound.

## Final routed state (call 1 checkpoint, best complete)
- Violations 218: Short 138, Metal Spacing 56, SpacingRange 22, NS Metal 2.
- Layer: Metal2 177 (81%), Metal3 23, Metal4 18, Metal5 0.
- Region: north-east 193 (88.5%), north-west strip 19, east logic 5,
  south analog strip 1, SRAM channels/voids 0.
- Top involved nets: VDD 90, VSS 45, metrology vdelay nets ~10-23 each.
  Diagnosis: NE dense-logic Metal2 pin-access/short hotspot, PDN-adjacent;
  not SRAM, not analog voids (consistent Mission145/146 geography).
- Wirelength 5,619,348 um (M2 494,610 / M3 1,016,745 / M4 2,311,651 /
  M5 1,796,340), vias 361,851. Vs Mission145 GRT wirelength 6.764M um.
- Antenna: 30 net / 32 pin violations (unchanged from Mission145;
  antenna repair not run in this slice — diode insertion changes netlist,
  owner/next-slice decision).
- PDN/PSM unchanged (no placement change): VDD 300 / VSS 226 pad-ring
  abstract class from Mission143/145; AVDD/AVSS separated.
- STA tt on routed ODB, placement parasitics (wire-cap-zero warning,
  limited): setup WNS +56.74 ns, hold WNS -0.284 ns (one SRAM WEN path).
  Post-route RC extraction + ss/ff STA still owed.
- Routed DEF/ODB produced locally (chip_pads_routed.def/.odb, large,
  excluded from ZIP; DEF has soft-blockage syntax the standalone parser
  rejects — ODB is the reliable checkpoint). No GDS: not DRC-clean,
  streamout not claimed.

## Next lever (quantified, owner choice)
Iterations plateau ~210-220. Remaining options from Mission144:
1. Small logic reduction (5-10% -> density ~0.52-0.54 with Option1 voids)
   targeting NE metrology/CPU density — most direct for NE M2 hotspot.
2. BG wide-short redraw (+0.106mm2 south) — indirect for NE.
3. Antenna repair + reroute loop once density lever chosen.
Then: DRT to zero -> antenna -> RCX/STA ss/ff -> fill regeneration
(routing-first) -> signoff DRC/LVS/PEX/EM/IR.

Staged local only (139-147 unpushed; pushes through 138,
smart 2087732, AEIC f1a1a7b).
