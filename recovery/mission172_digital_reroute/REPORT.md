# Mission 172 — digital reroute + analog interface slice

Owner choice 2027-01-01: "Digital reroute + interface slice".
No BG change, no push, production HOLD, 0 fully qualified.
Staged local only.

## Plain verdict
**Interface RTL slice: done (candidate). Digital reroute:
NOT re-closed.** With current placement (4,562 cells in analog
notch pocket), every M4/M5 blockage variant measured fails
DRT convergence. DRT/antenna/RCX re-close not achieved;
Mission157 DRT0/antenna0/STA remain valid only for the
separate digital geometry that shorts analog M4/M5.
Next slice must be placement/floorplan relief (notch cells
out via global placement with analog blockage), then reroute.
Antenna/STA not rerun: meaningless until DRT converges.

## Interface RTL slice (candidate, not integrated)
`rtl_slice/analog_if.v` + TB + README. 91/136 analog ports
mapped (83 digital->analog registered safe-default incl.
56 BG trim + 25 BG ctrl + CLK_EN/CLK_M; 8 analog->digital
COMP x6 + POR_OUT + BO_VALID), 45 deliberately unconnected
(supply 3, sense 6, internal-only 26, missing-source 10).
Shadow regs + atomic commit, commit blocked while CLK_EN,
CLK_EN gated by POR+BO+trim-committed, COMP capture on
bit_valid, OUTP==OUTB sticky fault. Yosys GF180: 493 cells,
163 flops, 19,307 um2. TB 23/23 PASS, verilator lint clean.
Not in chip_top, not placed/routed. BG ctrl sequencing,
CLK_V16, POR_NT1, BG ib/ic, VDAC/VCM drive, sense p/n,
level/isolation still owed. Production RTL untouched.

## Reroute variants measured [M]
Start Mission157 drt157x ODB. Obstructions via
odb::dbObstruction_create (router-only, no GDS shape).

| Var | Blockage | GRT congestion | DRT |
|---|---|---|---|
| A | hard rects+stub bands M4/M5, M3 bands | ~33k | guide disconnected, abort |
| B | hard rects M4/M5 | ~17k | killed iter0 |
| C | tiles+BG rect | 23,693 | iter0 30% 9,090, killed |
| D | C + M2/M3 derating removed | 6,088 | iter0 30,971, iter1 cut slow, killed |
| E | incremental rip 1,051 nets | 0 guides | INVALID: ripped nets unrouted/opens, apparent DRT0 rejected by DEF audit |
| F | rip+GRT guides+DRT | 2,820 | iter0 27,551, killed |
| G | F+strip all keep guides | - | iter0 16,380, killed |
| H | move 2,218 notch cells north+legalize | 14,611 | overlap 659, legalize fail |
| I | 2um tiles, no BG rect, adj0 | 3,894 | iter0 60% 12,417, killed |

Tile blockage (gen_tiles172.py): analog170 M4/M5 circuit
metal expanded 0.4/0.6 um, 4 um raster run-merged:
M4 3,999 rects 508,736 um2, M5 2,705 rects 527,456 um2.
2 um variant: 9,712/7,105 rects, ~441k um2 each.
Key knob: baseline GRT derates M2 0.85/M3 0.65 pushing
nets to blocked M4/M5; removing derating cut congestion
23,693 -> 6,088. M4/M5 derating made it worse (18,130).

Collision checker collision172.py on Mission157 DEF:
M4 overlap 17,070 um2, M5 29,136 um2 (Mission171:
19,380/30,997; method differs, same order). On variant E
DEF (opens) M4/M5 overlap 0.0 - proof tile blockage
geometry is correct, routing capacity is the blocker.

Root cause: soft-notch pocket. 4,562 digital cells sit in
analog voids; M4/M5 blockage seals their escape, south
traffic detours through east corridor/north channel.
Naive cell move + legalize fails (overlap); proper fix is
global placement with hard analog placement blockage +
density/CTS/hold re-close, a floorplan slice.

## Drawing
mission172_reroute.png: die, analog envelope, BG rect,
digital M4/M5 south segments (Mission157 DEF, crossing
state). No rerouted DEF to draw - none converged.

## Honest limits / next
1. Placement/floorplan relief slice, then tile reroute,
   antenna loops, RCX STA tt/ss/ff (ss 125C margin only).
2. Physical interface hookup 91 nets + isolation.
3. PDN strap ring, sense/BG-fence escape, VREG25,
   eFuse crossing, fill/density, signoff DRC/LVS/EM/IR.
4. BG quiet: variant I removed BG rect for capacity;
   digital over BG gaps = coupling risk, VREF keepout
   needed in final blockage.
