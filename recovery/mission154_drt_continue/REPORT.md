# Mission154 — Continue DRT from Mission153 checkpoint (274)
2026-12-31. Owner: continue DRT from 274. No logic/floorplan/BG
change, no fill, no push, production HOLD, 0 fully qualified.
DRT NOT closed: best 115 violations (new best; Mission147 was 218).

## Resume method
- Resumed saved checkpoint, not zero: Mission153 RUN153 step42
  drt-run-0/chip_pads.odb (iter3 complete, 274 violations).
- Standalone OpenROAD, detailed_route per-iteration DRC reports.
  Fresh call resets ripup schedule: count rises before falling,
  labelled not hidden.
- Call 1 seed42 end_iter10: 330,330,328,226,155,141,129,120,
  119,118 (iters0-9), then iter10 aborted
  [ERROR DRT-1231] Pin _50309_/B does not have access point,
  no ODB written. Rerun end_iter9 reproduced trajectory exactly
  and retained 118 checkpoint ODB/DEF.
- Call 2 seed123 from 118 checkpoint: 171,171,171,116,115
  (iters0-4); first attempt interrupted by runtime restart in
  iter5 (no ODB), rerun end_iter4 reproduced and retained 115
  checkpoint (run2/chip_pads_routed.odb/.def, large, local only).
- Plateau stop met: call1 gains 120->119->118, call2 116->115.
  Iterations alone will not reach zero in reasonable bound.

## Final best state (call2, 115)
- Violations 115: Short 89, Metal Spacing 18, SpacingRange 8.
- Layer: Metal2 95 (83%), Metal3 3, Metal4 17, Metal5 0.
- Region (analyze154.py definitions): north_east 88,
  north_west_strip 16, east_logic 7, south_analog_strip 4,
  SRAM band 0.
- Top nets: VDD 45, VSS 30, droop yh[3][0] 11, droop
  addend[37] 11, cic_i i2[22] 7, droop addend[34] 7.
  Diagnosis: PDN-adjacent Metal2 pin-access/short hotspot,
  droop/CIC nets prominent; not SRAM.
- Wirelength 5,454,696um (M2 471,539 / M3 983,575 /
  M4 2,298,967 / M5 1,700,583 at call1 final; call2 total
  5,454,696), vias 336,409. Vs Mission153 iter3 5,454,660um /
  336,321 vias: essentially unchanged.
- Antenna: 31 net / 33 pin violations (check_antennas; repair
  not run in this slice, diode insertion changes netlist).
  Mission153 reported 27 violations after repair, units differ.
- STA tt on routed ODB, placement parasitics (wire-cap-zero
  warning, limited): setup WNS +56.74ns, hold WNS -0.232ns
  (SRAM WEN path). RCX + ss/ff STA still owed.
- No GDS: not DRC-clean, streamout not claimed.

## Next
DRT plateau ~115. Next lever owner choice: antenna repair +
reroute loop, NW/NE local placement or Tier2 logic, or accept
115-class and move to analog assembly routing. Then DRT zero ->
antenna -> RCX/STA -> fill after routing -> signoff.
Staged local only (151-154 unpushed; pushes through 150,
smart a78df6a, AEIC 057800a).
