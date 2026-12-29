# Mission133 — Total analog floorplan from real sizes, routing reservation, area decision

No push. Production HOLD. AFE not closed, 0 fully qualified.
This is placement + routing-channel/trunk reservation using REAL drawn
block bounding boxes [M]. It is NOT routed assembly GDS: no assembly
DRC/LVS/PEX claim. Port positions inside blocks are not yet exported
as a top-level pin map, so trunk routes below are reserved channels
and Manhattan length estimates [E], not drawn wires.

## Verdict in plain words
Total analog fits the 3.3 mm die core width as a south strip
**2536.6 x 994.7 um = 2.523 mm2 envelope**, drawn blocks
**1.891 mm2, fill 74.9%**, free 0.632 mm2 for routing channels,
guard rings, decap and not-yet-drawn reserves. The old 1.50 mm2
trial keepout is dead: envelope exceeds it by 1.023 mm2 (+68%).
Restate analog keepout to **2.54 mm2** (this strip) and prove the
north digital/SRAM region next, instead of shrinking analog by
spec relaxation. No spec was relaxed here.

## Real block ledger [M]
| Block | W x H um | Count | Area um2 | Source |
|---|---|---|---|---|
| BG x2 integrated 5LM | 1025.88x813.0 | 1 | 834,046 | M121 |
| PGA | 310.6x369.8 | 3 | 344,580 | M124 |
| Int1 | 240.8x186.3 | 3 | 134,583 | M128 |
| Int2 | 153.6x188.4 | 3 | 86,814 | M128 |
| COMP | 184.2x197.1 | 3 | 108,918 | M128 |
| LDO | 568.6x506.9 (placed rotated) | 1 | 288,223 | M131 |
| POR | 229.6x162.0 | 1 | 37,195 | M132 |
| Bias | 128.4x134.5 | 1 | 17,270 | M132 |
| Clockgen | 96.0x410.1 | 1 | 39,370 | M132 |
| **Drawn total** | | | **1,890,993** | |

BG alone is 44% of drawn analog; BG+PGAx3+ADCx3 = 1.509 mm2
already exceeded the 1.50 mm2 trial keepout before LDO/POR/bias/clock.

## Arrangement (see analog133_nofill.png, outlines only)
- West: 3 identical channel columns V/I/N, each 310.6 wide x 989.6
  tall. Signal south->north: PGA (input pads south) -> Int1 -> Int2
  -> COMP (output north to digital). Same orientation/environment
  per channel for matching; narrower ADC blocks centred, side space
  is per-channel reserve for bootstrap/clock drivers, Cmid/Cl,
  decap and vertical routing (those pieces are not drawn yet).
- Centre: BG x2 quiet column. Reserve strip 1025.9x160.6 on top
  for trim registers, BG clock drivers, decap and the north trunk
  channel [E reserve, not drawn].
- East: LDO rotated 90 deg at south-east supply/heat corner, away
  from BG core. POR+BIAS+CLK on top row; clockgen far east,
  shielded digital edge, NOT between quiet blocks (owner rule from
  M117 review). POR near BG vref/nt1 side.
- Channels: 16 um between channel columns and stacked channel
  blocks; 20 um guard/routing channels between major zones.
  Overlap check: 0 overlaps (probe133.py). Envelope width
  2536.6 <= core width 2540 um [380,380]-[2920,2920] on 3.3 mm die.

## Routing integration plan (reserved, not drawn)
- VREF: BG west edge -> channel Int/COMP vdac/vrefcm in the
  20 um zone channel + north channel; farthest COMP ~800 um [E].
  BG east -> LDO/POR short (<250 um [E]). Shield VREF with VSS
  tracks both sides; no clock crossing over BG core/PGA inputs.
- Clock: CLK far east -> west along north channel (reserve strip +
  above COMP row) then south in inter-channel channels to PGA/BG
  drivers; farthest PGA ~2226 um [E]. Shielded both sides, cross
  analog signal at right angles only. Clock skew/buffering over
  2.2 mm is owed (M132 iref centring/DLL already owed).
- Bias pb_*/nb_*: BIAS top-east -> north channel -> channels/BG;
  farthest ~2120 um [E]. Treat as sensitive: shield, decap at
  each channel entry (reserve side space), EM/IR check owed.
- Power: VDD/VSS perimeter trunks in zone channels + south edge;
  LDO regulated rail north then west. Currents: PGA ~1.14 mA x3
  total, BG 257 uA, LDO load 5 mA class + Iq 0.58 mA; trunk width
  and EM/IR signoff owed, not claimed here.
- Digital interface: COMP outp/outb north edge, POR/BIAS/CLK
  north/east edges -> short stubs to digital. Trim/clock control
  enters via BG reserve strip from north.
- Guard/isolation: double guard ring around BG column and each
  channel column in the 16-20 um channels, substrate taps in
  channels, density fill owed everywhere (all blocks retain
  density-only DRC violations).

## Chip-level area decision
- Analog strip 2.523 mm2 south. North region left in core:
  2540 x 1545.3 um = 3.925 mm2. SRAM 12 macros (8 imem+4 dmem)
  1.865 mm2 [M macro 301.30x515.81] + logic ~1.037 mm2 [U] =
  2.902 mm2, north fill 73.9%, core fill 84.1% overall.
  Area-feasible on paper; NOT proven: SRAM macro tiling in the
  north rectangle, logic placement density, and detailed routing
  convergence (never yet zero violations) must be run. That run
  is the next decisive test, not another analog shrink.
- Alternatives considered:
  1. No LDO rotation: width 2606 um > 2540 core. Rejected.
  2. BG x2 -> x1: saves ~0.42 mm2 drawn but SNDR20 margin was
     thin x1 (85.06-85.32 dB est, M109) vs x2 ~85.7 dB; rejected
     for now, flicker margin is the binding spec.
  3. LDO mega-resistor redesign (pseudo-resistor/high-sheet):
     LDO 288k um2 is resistor-dominated; potential save
     100-180k um2 [E] but needs schematic re-qualification
     (PSRR/inrush/latch). Best shrink lever if north fit fails.
  4. BG DAC/notch cap compaction: unknown saving, layout work.
  5. Die 3.3 -> 3.6 mm: core 2540->2840 um square if pad ring
     unchanged, +25% core area, silicon cost up. Last resort,
     owner call only.
- Recommendation: accept 2.54 mm2 analog keepout, run north
  SRAM+logic floorplan/placement against this strip; only if
  that fails, do LDO resistor redesign first, die bump last.

## Retained / owed
Assembly routing GDS, top pin map export, DRC/LVS/PEX of assembly,
density fill, guard-ring drawing, EM/IR, clock skew over 2.2 mm,
bootstrap/clock drivers + Cmid/Cl per channel (reserve only),
trim registers (reserve only), Vcm generation placement, thermal
gradient LDO->BG check, post-layout MC/noise, north digital fit.
AFE not closed, 0 fully qualified, production HOLD.

## Files
floorplan133.py (reruns standalone, asserts 0 overlaps + core fit),
floorplan133.json, analog133_nofill.png, probe133.py.
