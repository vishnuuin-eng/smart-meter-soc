# Mission 158 — Analog assembly routing (2027-01-01)

Owner scope: fix Mission 143's 16 terminal-fail nets / shorts using current
blocks/floorplan, router spacing + rip-up, assembly DRC/LVS/PEX-coupling BG.
No BG change, no fill, no push, no feature change. All honoured: BG140 x2
unchanged, no density fill, staged local only, netlist/feature set unchanged
(47 top-level nets, same assumed mapping as Mission 143).

## Result

| Metric | Mission 143 | Mission 158 |
|---|---|---|
| Nets terminal-clean | 31/47 | **41/47** |
| Fail nets / fail terminals | 16 / — | **6 / 10** |
| Short pairs (exact rect checker) | 84 (557 overlap cells) | **0** |
| Total routed length | 25,732 µm | 61,580 µm |
| Shields (AVSS, VREF/VCM) | forced spines | 27 segments, generated after VREF/VCM, clocks routed around them |
| Assembly DRC | not claimed (logs predated GDS) | run: **630 violations, not clean** (below) |
| Assembly LVS (deep) | not claimed | run: **netlists don't match** (opens below) |

Blocks/floorplan: BG140 x2 (unchanged), PGA150 x3, LDO150, BIAS150,
INT1/INT2/COMP134 x3, POR134, CLK134; B137 BG-right placements,
envelope 2346x810 µm core-local. BG trim/clock bundle (89 ports) stubbed
south/north as interface top ports, not routed to digital.

## Router changes vs 143

- Exact rectangle clearance blocking for every stub/fanout/shield/segment
  (143 spines/shields/manual escapes bypassed occupancy = short mechanism).
- 3 routing layers M3/M4/M5 (digital PnR already obstructs M2/M3 over
  analog), layer clearances M3/M4 0.30, M5/MetalTop 0.46 µm; widths
  sensitive 0.8, signal/clock/bias/iface 0.44, sense 0.8, supply 1.0 µm.
- Fanout redesign: COMP/INT2 north pins and LDO/CLK rotated pins escape via
  staggered M5 jogs (0.66 µm stub fence cannot be crossed at clearance);
  PGA/INT1/BIAS/POR east escapes spread over trunk height, +20 µm extension.
- BG supply escape: vss west on M5 guard, vdd north along guard (west stub
  would cross vss guard and short); vout/vbuf/vnotch south.
- Single-source A* terminal->tree with coarse-BFS heuristic, 3 rip-up
  passes (failed nets first), best kept. Clock keepout 1.5 µm from
  VREF/VCM rects plus early AVSS shields.
- M4 via pads 0.44x0.44 post-added (798, 5 skipped where pad would short)
  for via end-of-line enclosure.

## Remaining opens (6 nets, 10 terminals)

- NB_CASCN: CLK nb fanout terminal (1429.4, 37.4) east channel.
- PHI1: INT1_V/I phi1 east terminals (284.6/621.4, 402.2).
- CLK_V16: north interface point (1163.8, 845.4).
- CHV_INT1_INT2 / CHI_INT1_INT2: INT2_V/I vx1 fanout slots (342.2/679.0, 718.2).
- AVSS: 4 shield-midpoint terminals (669.4,554.2), (311.8,523.8),
  (309.4,523.8), (284.6,507.0) — shield segments drawn but unconnected
  (floating shield stubs, must connect or remove before signoff).

East INT1 clock terminals and north fanout slots are the capacity limit at
0.8 µm grid / exact clearance; each rip-up pass moves which clock net fails.

## DRC (GF180 variant D, 5LM, MIM B; analog158_routed.gds)

630 violations, NOT clean: density DCF.1a 108 + DCF.1b 1 (expected, no fill
by owner scope), antenna ANT.16 10, geometry 511 — M4.2a spacing 253
(via pads/track spacing), MT.1 width 182, MT.2a spacing 60, M3.2a 2,
M4.1 2, V4.3b 4 (skipped pads), singles M1.4/M2.4/M3.4/M4.4/M5.4/MT.3/
PL.8/V4.2a. No DRC pass claimed.

## LVS (deep, top_lvl_pins, check_ports)

Netlists don't match — expected from the 10 open terminals above plus
assumed net mapping (below). No LVS pass claimed. Extracted netlist in
extracted158.cir, database lvs158.lvsdb.

## BG coupling (first-order geometry estimate, not signoff PEX)

Clock -> VREF 25.1 fF, min same-layer gap 1.6 µm; clock -> VCM 9.7 fF,
min gap 2.52 µm. Estimator: diff-layer overlap 0.043 fF/µm² + same-layer
fringe; it overcounts crossings and does not credit shields, so treat as
upper-bound geometry exposure, not ripple. Compare Mission 140 BG internal
coupling 1.087 fF / ripple 269.5 µVpp (lumped-cap PEX, BG internal only).
Assembly-level clock-to-VREF exposure is NOT retired: signoff RC/PEX with
shields connected is still owed before any BG ripple claim at assembly level.

## Assumed net mapping (unchanged from 143, disclosed)

VDAC=VREF; COMP inn=VCM, BG vbuf=VCM; COMP pb_t1/pb_t2 + PGA bpb_tail =
PB_TAIL; PGA bpb_fold = PB_FOLD; CLK pb + PGA bpb_bias = PB_BIAS;
CLK nb = NB_CASCN; clock mapping CLK cmdA/cmdB/divA/divB/chbr -> INT/COMP/
PGA assumed. AVDD_AFE = LDO 2.493 V out -> AFE VDD, rail freeze
UNCONFIRMED (AFE decks ran 3.3 V). CLK v16 source confirmation owed.

## Status / next

Candidate only. Production HOLD, AFE not fully qualified, 0 blocks fully
qualified. Analog assembly routing improved (31->41/47, shorts 84->0) but
NOT closed: 6 nets open, DRC/LVS not clean, floating shields, coupling
exposure unretired. Next owner choices: (a) negotiated-congestion /
finer-grid router iteration for the 6 open nets, (b) accept candidate and
move to fill+signoff only after opens close, (c) push 155-158.
No push/fill/BG/feature change made.
