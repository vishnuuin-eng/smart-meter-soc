# Mission 174 — corridor audit + reserve all traffic, then DRT

Owner choice 2027-01-02: "Corridor audit + reserve all traffic, then DRT".
No BG change, no push, staged local, production HOLD, 0 fully qualified.

## Plain verdict
**Corridor sized for all traffic; DRT still does NOT re-close.**
Audit found the real binding cuts, reserves R1–R9 are concrete, and
analog_if integration RTL is built and elaborates. But both reroute
variants failed to converge in bounded DRT: opening the analog interior
on M2/M3 tiles (A) and reserving corridors with interior closed (B)
both stall in DRT iter0 at the BG north-east escape with ~4.4–5.8k
violations at 30%. Antenna/RCX STA not rerun — meaningless until DRT
converges. Mission157 DRT0/antenna0/STA remain valid only for separate
digital geometry; Mission173 best 356 remains best integrated attempt.

## Corridor audit [M] (audit174.md/json, child A)
- South digital pads crossing/detouring: **4** (rtc_clk x1939.5, clk
  x2083.5, mclk x2227.5, rst_n x2371.5, all under BG). DEF pad pitch
  144 um does not match Mission171 100 um table; no VREG25 pad.
- Interface 91 = 48 south fence (32 BG trim + 16 ctrl) east-then-north
  + 43 north (24 trim + 9 ctrl + 10 data).
- Binding cut 1 (new traffic): **south fence height**. 48 lines need
  26.9 um on M3 alone; 16 um fence offers ~40.8 M3+M5 tracks net of
  PDN — short. Widen to 32 um (R1 y364–397) fits with shield margin,
  needs analog-side strip agreement or pad-top LEF check [U].
- Binding cut 2 (existing DRC): **BG east/NE tile-gap escape**.
  173 best-356: 332 inside analog, 318 inside BG, 251 at x>=2400,
  y>=800, M4 242, obstruction-source 305.
- East channel (194 um) + north crossing: raw tracks ample; occupancy
  is the problem — 1,879 logic cells east channel, 1,243 north
  channel, 2,225 void logic cells (all y>=944, north strip/notch).
- Guide nets: 594 cross y1190 over analog, 156 cross y800 east
  channel, 42 cross y800 inside analog, 173 inside BG rect.
- Reserves R1–R9 concrete rects/layers in audit174.md §6; R10 keep
  analog interior M2/M3 + M4/M5 tile closure.

## analog_if integration [M] (iface/, child B + yosys check)
- Candidate RTL built, production RTL untouched: chip_top_iface
  (91 analog ports 83out/8in), soc_full_iface (cfg decode at
  0x4000_0080+), analog_if byte-identical to Mission172.
- **Yosys hierarchy elaboration PASS** (pnr-venv yosys, SRAM blackbox;
  iface/yosys_iface_check.log exit 0). Structural check PASS 91 pins.
  TB not rerun (no iverilog/verilator); TB provided.
- Placement proposal: east channel column x2800–2896 (output flops
  y430–950, capture y950–1170), cfg at NE x2300–2896/y1230–1420.
  North strip unavailable (SRAM). Pins: north 43 @y1225 min pitch
  5.6 um, east 48 @x2786 pitch 14 um (pin_placement_91.csv).
- Not integrated into PnR netlist: no pad/port freeze, DEF pin
  placement at analog stubs + isolation still owed. Dither port
  absent in ANALOG170F; sense p/n undocumented; missing-source 10
  unconnected; por/bias status-only owner decision flagged.

## Reroute variants measured [M]
Base 173C stepped placement, full derate M2 0.85/M3 0.65, CTS/PDN in
flow, analog_if NOT in PnR netlist (91 nets still physically
unconnected — reserves hold their corridor).

| Var | Change | Density | GRT cong | GRT WL | DRT |
|---|---|---|---|---|---|
| A tiles | M2/M3 rect->tile blockage over circuit metal (M2 5,815 rects/452k um2, M3 2,755/412k; circuit 57.8k/107.6k) + reserves | ~0.50 | 4,428 | 4.499M um | iter0 30% **5,776**, killed (stall) |
| B reserve | R1–R9 routing obstructions + east/north channel placement blockage, interior closed | **0.53** min feasible (173: 0.49) | ~2,920 | 4.401M um | iter0 30% **4,390**, killed at bound |

- A lesson: opening M2/M3 interior does not fix DRT and violates R10
  coupling discipline; extra 8,570 tile rects slow DRT checker.
  Rejected.
- B lesson: reserving east+north channels costs density 0.49->0.53
  (1,879+1,243 cells displaced) and DRT iter0 is not better than 173
  (4,390@30% vs 173 iter0 final 4,084). Reserve alone, without logic
  shrink or pad move, does not close.
- Collision audit B GRT DEF: M2–M5 overlap vs analog170 metal
  **0.0 um2** (GRT DEF nets unrouted; guide-level, same method as 173).

## Honest limits / next
1. DRT re-close needs a structural lever, owner choice: south pad
   move (clk/mclk/rtc/rst out from under BG), logic shrink Tier-2,
   die 3.4 mm, or accept M2/M3 interior opening with coupling PEX.
   Corridor reserve R1–R9 should be kept in any of them.
2. Then integrate analog_if into PnR (DEF pins at stubs), DRT +
   antenna diode loops + RCX STA tt/ss/ff, hold re-close.
3. R1 strip agreement, PDN strap draw, sense p/n, VREG25 pad,
   missing sources, fill/density, signoff DRC/LVS/EM/IR/PEX owed.
