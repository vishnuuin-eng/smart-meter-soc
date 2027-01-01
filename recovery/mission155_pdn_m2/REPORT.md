# Mission155 — PDN/Metal2 hotspot attack only
2026-12-31. Owner: PDN/M2 hotspot only from Mission154 115.
No logic/feature/BG/fill/push. Production HOLD, 0 fully qualified.
DRT NOT closed: best 1 violation (new best; Mission154 was 115).

## Audit of Mission154 exact 115
- 87/115 at x>=2900um (east core edge), 69 at x>=2908.
- ALL 75 VDD/VSS-involved violations at x>=2900.
- Root cause: east PDN ring bands sit INSIDE core
  (VDD x2909.84-2913.84, VSS x2915.84-2919.84, Metal4, core
  ends 2920) plus east pad M2 fingers; 654 logic cells started
  x>=2900 under/near ring, signal M2 pin access shorted PDN.
- Remaining 28 were signal-signal M2 shorts (NW/east/south).
- Only 1/115 at y>=2900: north keepout unjustified.

## Rejected variants (measured)
- FP_OBSTRUCTION east+north 20um: PSM warnings 529 -> 870
  (PSM-0038/39/43 38/200/291 -> 160/423/287), north pad
  fingers/IO-fill unconnected. Rejected.
- FP_OBSTRUCTION east only: PSM -> 690 (84/318/288). FP
  obstruction cuts rows/rails. Rejected.
- No-pack exploratory: GRT congestion 0, wirelength 4.443M,
  but 2,335 unrestricted cells in analog voids (Option1 guard
  violated). Rejected as main, confound noted.
- Hard placement blockage east: DPL check FAIL, 977 LOCKED tap
  cells inside blockage. Rejected.

## Adopted variant (single delta vs Mission153)
Soft placement blockage maxDensity 0.0, x2900-2920, y380-2920,
added in pack155b.tcl on Mission153 packed pre-GPL ODB.
Config identical to config153; rows/PDN untouched, so PSM
baseline class unchanged (38/200/291, pad-ring abstract).
East-strip logic cells after DPL: 654 -> 175 (soft, not zero).
Density 0.490 -> 0.500.

## Results vs Mission153/154
- GRT congestion 153 -> 189 (M2 112/M3 13/M4 62/M5 2),
  GRT wirelength 6.532M -> 6.703M um. Slightly worse.
- Antenna repair: 27 violations/3320 diodes -> 9 nets/9 pins,
  3483 diodes. Post-DRT check_antennas: 25 nets/30 pins
  (Mission154: 31/33), repair not rerun.
- STA tt post-CTS setup +53.83ns (153: +53.82), hold -0.255ns
  pre-resizer. Routed ODB placement-parasitic STA: setup
  +56.74ns, hold -0.316ns (154: +56.74/-0.232). RCX owed.
- DRT seed42 iters0-9: 5612,1354,1146,168,77,32,25,25,1,1.
  Iter3 168 vs Mission153 iter3 274. Best 1 vs 154 best 115.
- Final 1: Short, Metal2, east_logic x2391.35 y1602.44,
  u_core.u_soc.u_lcd.fb[3][15] vs net1513. Zero VDD/VSS,
  zero NE, zero spacing violations remain.
- Routed wirelength 5,715,851um (154: 5,454,696), vias
  345,159 (154: 336,409): +4.8% wire, +2.6% vias price.
- No GDS, not DRC-clean (1 short + antenna 25 nets).

## Next
One M2 short + antenna repair loop, then RCX/STA, analog
assembly routing, fill only after routing closes.
Staged local only, no push. Run dirs candidate/runs/RUN155B
and drt155 ODB/DEF local only, excluded from ZIP.
