# Mission145 — Option1 only: split analog obstruction + slow/interface cells in voids
2026-12-29/30. Owner-selected Option1 only. No push, production HOLD,
AFE not closed, 0 fully qualified. DRT NOT closed.

## What was done
- config145.yaml = Mission143b baseline + Mission144 analog obstruction
  split (FP/PDN/M2/M3): voids above channels x380-1417 y1110-1190
  (16um guard over channel top) + above stack x1417-1810 y1000-1190
  (35um guard over LDO/CLK/BIAS/POR stack). MAX_FANOUT reverted to 20
  (143b baseline; Mission144's fanout40 removed — Option1 only).
  No BG redraw, SRAM squeeze, logic cut, A137, core reclaim, die change.
- Separate supplies retained: PDN obstructions over analog zones,
  AVDD/AVSS separation from Mission143 pdn_cfg143.tcl unchanged.
- Region restriction mechanism (tool-flow, labelled): EXCLUSIVE
  dbRegion fence was measured IGNORED by GPL (2306 cells in voids,
  only 366 slow; DPL legalizer then failed, 551 overlaps). Hard
  placement blockage + FIRM packed cells: legalizer failed (138 viol).
  Final mechanism: shelf-pack slow/interface cells legally on real
  rows inside voids (pack145.tcl, avoiding 1132 tap cells, site-grid
  aligned, FIRM) + soft placement blockage maxDensity 0.70 over voids.
- Slow/interface set: RTC+UART+SPI+relay drivers (selected by output-net
  hierarchy; synthesis flattened instance names). 663 cells packed,
  0 failed, cell area 0.041mm2 (26% of 0.158mm2 void). Droop/adc_timing
  excluded after attempt with 1168 cells (0.071mm2) failed legalizer
  convergence / GRT congestion blowup — labelled deviation, droop is
  metrology-rate logic, not slow interface.
- Void composition after DPL [M]: 3371 cells = 663 slow + 1132 tap +
  1576 other. Restriction is PARTIAL: soft blockage still admits fast
  cells. Not "only slow cells in voids" — honest limit.

## Results [M] vs Mission143b baseline / Mission144 unrestricted
- GPL min feasible density: 0.540 (143b 0.560; 144 split+fanout40 0.530).
  Soft blockage reduces free-area accounting, so density metric is
  not directly comparable to 144.
- PDN: PSM entries VDD 300 / VSS 226, same pad-ring abstract class as
  Mission143. LibreLane count metric 49347 is the known string-length
  artifact. AVDD/AVSS separate, no core grid in analog zones.
- GRT: congestion total 371 (M2 197/M3 47/M4 117/M5 10), wirelength
  6.764M um, 41795 nets. WORSE than 143b (0, 4.551M) and 144
  unrestricted split (274, 4.700M). FIRM slow cells south + soft
  blockage hurt locality/wirelength.
- STA post-GRT (step41, tt fresh): setup WNS/TNS 0, hold WNS/TNS 0.
  ff/ss hold metrics in state are carried/stale (-0.263/-1.008ns from
  pre-CTS), not rerun — do not cite as post-route ff/ss closure.
- Bounded DRT (DRT_OPT_ITERS=3, same as 143b): iter0 4462
  (143b 4292), iter1 1894 (143b 2042), iter2 1777 (143b 2032),
  iter3 504. Iter2 is -12.6% vs baseline, but iter0 worse and
  GRT/wirelength much worse. NOT DRC-clean, NOT closed.
- Post-antenna-repair DRT rerun inside step42 was stopped after
  iter3 checkpoint (time); final routed DEF/GDS not produced.

## Verdict
Option1 as implemented does not cleanly win: density 0.560->0.540 and
DRT iter2 2032->1777, at cost of GRT congestion 0->371 and wirelength
+49%. Region restriction in this OpenROAD build is partial at best.
Next lever remains owner choice from Mission144 list (logic cut,
BG wide-short, or combo); do not repeat fence/blockage variants
without a GPL fence-region-capable flow.

Run dir runs/RUN145 local only (large, excluded from ZIP, regenerable
from config145.yaml + pack145.tcl + stage logs in ZIP).
