# Mission156 — close last DRT violation + antenna + RCX/STA
2026-12-31. Owner: close last violation from Mission155 + antenna
repair + RCX/post-route STA corners. No logic/feature/BG/fill/push.
Production HOLD, 0 fully qualified, staged local only.
RESULT: DRT 0 violations AND antenna 0 net/0 pin violations in
final checkpoint drt156o (routed ODB/DEF local only, excluded ZIP).

## DRT 1 -> 0
- Plain continuation seed123 from Mission155 routed ODB:
  51,51,51,1,1,1,1 plateau, same Metal2 short
  u_core.u_soc.u_lcd.fb[3][15] vs net1513 at (2391.3,1602.4).
- Seed7 rerun from flow diode checkpoint: iter0/1 counts identical
  to Mission155 (5612, 3381@70%) — seed is not a lever. Killed.
- Large M2 obstruction (2388-2394.5,1599-1605.5): 6 obstruction
  shorts over fb pin access. Rejected.
- Small M2 routing obstruction ECO keepout
  {2390.9 1602.0 2391.7 1602.9} (router keepout only, not a
  physical layer/GDS shape; disclosed, retained in ODB/DEF):
  DRT 54,54,54,0. DRC report empty. Antenna still 25/30.
  Wirelength 5,715,863um, vias 345,161.

## Antenna 25 nets/30 pins -> 0/0
- repair_antennas (diode+jumper) on routed ODB: 57 diodes,
  antenna 0 pre-reroute, but DRT dies iter2
  [ERROR DRT-1231] Pin _38421_/B no access point (deterministic,
  both seeds). Jumper-only: no effect (25/30 remain).
  Incremental GRT: guides disconnected DRT-0218. -no_pin_access:
  segfault. Detailed placement first: moves cells, DRT-1231 on
  load_slew579/Y. Margin20/30 pre-DRT repair: 3969/5142 diodes,
  guide update prohibitively slow. All rejected, measured.
- Adopted: repair_antennas -diode_only iterations5 margin10 on
  DRT0 checkpoint: 57+6 diodes, antenna 0 pre-reroute;
  DRT 1053,178,127,1,0; antenna after reroute 3 nets/3 pins
  (_08903_, boot_wr_data[28], net1295).
- Second diode_only loop: +4 diodes (67 total this mission),
  antenna 0 pre-reroute; DRT 84,52,47,4,4,0;
  antenna after reroute 0 net / 0 pin. DRC report empty.
- Final wirelength 5,692,368um (155: 5,715,851, -0.4%),
  vias 345,108 (155: 345,159).

## RCX + post-route STA (extract_parasitics, propagated clock)
OpenRCX rules nom/max/min; libs tt_025C_3v30 / ss_125C_3v00 /
ff_n40C_3v60 (IO ss 2v97/ff 3v63). NOTE ss lib is 125C, above
owner 105C target — available ss corner only, margin evidence.
- tt: setup WNS +54.73ns TNS 0; hold WNS -0.757ns TNS -40.98
- ss: setup WNS +49.59ns TNS 0; hold WNS -1.557ns TNS -145.35
- ff: setup WNS +57.05ns TNS 0; hold WNS -0.431ns TNS -17.48
- Setup PASS all corners, huge margin (100ns clk).
- Hold FAIL all corners, worst SRAM path _57044_/Q ->
  u_imem.g_lane[3].u_b1/WEN[0] (same SRAM WEN class as 154/155
  placement-parasitic -0.232/-0.316ns; RCX worse). Next worst
  logic hold +0.32..+0.54ns clean. Hold repair (delay buffers on
  SRAM WEN/control) is next slice, not done here.
- No GDS, no fill, analog assembly routing still open,
  signoff DRC/LVS/EM/IR still owed. Digital DRT+antenna closed
  at OpenROAD detailed-route checker level only.
