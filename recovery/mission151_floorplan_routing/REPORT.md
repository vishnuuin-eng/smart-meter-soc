# Mission151 — Floorplan + routing rerun with Mission150 blocks
2026-12-30. Owner chose floorplan+routing rerun only. BG x2 unchanged,
no NE logic reduction, no fill, no push, production HOLD, 0 fully
qualified. DRT NOT closed; rerun does not beat Mission145/147.

## Integration
- PGA150 242.9x341.1um x3, LDO150 rotated 377.7x311.7, BIAS150
  104.9x105 placed at Mission137 B137 positions (BG-right).
- Freed strips carved from analog obstruction: PGA strips
  61.8/61.8/73.2um wide x341.1 (16um guards), BIAS strip
  104.9x56.4 merging into Option1 above-stack void. New strip
  area 73,045um2. Option1 top voids unchanged comparable.
- Attempt1 (logic in PGA strips): GPL density 0.510, GRT
  congestion 198, wirelength 4.969Mum — but PDN grid in strips
  disconnected from ring: PSM VDD 3081 / VSS 3032 (vs 300/226),
  other logic filled strips beside PGA inputs, slow retention
  499/663. REJECTED on PDN/noise, DRT stopped.
- Final: PGA strips routing/decap only (hard placement blockage,
  PDN obstructed, M2/M3 routing open), BIAS strip slow-interface
  void, slow pack 663/663 FIRM into top+BIAS voids, soft
  blockage 0.70. Audit: PGA strips 0 cells; slow retention
  663/664; other logic still entered soft voids 1497 cells
  (22,090um2, mostly top2) — restriction partial, as Mission145.

## Results [M] vs Mission145 / 147
- GPL uniform density 0.540 (145: 0.540). Freed area does not
  lower density once PGA strips are placement-blocked for PDN.
- PDN PSM VDD 300 / VSS 226 — exactly Mission143/145 pad-ring
  abstract class. AVDD/AVSS separate. PDN check PASS (class).
- GRT congestion 530 (M2 248/M3 81/M4 188/M5 13) vs 145: 371.
  Wirelength 6.886Mum vs 145: 6.764Mum. WORSE.
- STA tt post-GRT: setup worst +53.81ns, hold +0.278ns, WNS/TNS
  0/0 (GRT parasitics, RCX owed). Slew/fanout/cap violations
  remain (1279/27/3).
- Antenna: 924 nets/1618 pins pre-repair; 3816 diodes inserted,
  6 nets/6 pins remain. Worse than 145 (30 nets pre-DRT repair
  class) / 147 (30 nets/32 pins).
- DRT (DRT_OPT_ITERS=3, same bound as 145): stopped by bound —
  iter0 reached only 20% (0 violations in routed portion) after
  ~50min in the 20-30% segment (145: full 3 iters 98min, 504
  violations; 147 continuation 218). No DRT violation count
  claimed; not DRC-clean, no routed DEF/GDS.

## Verdict
Mission150 area is real at block level but does not convert to
routing relief in this floorplan: PGA strips cannot host logic
(PDN disconnected, PGA-input noise), and opening them to M2/M3
routing made GRT/antenna worse and DRT stall. BIAS strip alone
is too small to move density. Next lever remains small NE logic
reduction/spreading (88.5% of 147 violations NE, 81% Metal2),
or a strips-routing-closed variant to isolate BIAS-void effect.
Then DRT to zero -> antenna -> RCX/STA -> fill after routing.

Run dirs runs/RUN151* local only (large, excluded from ZIP,
regenerable from config151.yaml + make151.py + pack151.tcl).
