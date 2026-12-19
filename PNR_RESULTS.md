# chip_top local PnR — milestone 5z (2026-12-18)

Route: LOCAL tools only (user decision 2026-12-18, GitHub Actions
rejected). Install: `pnr/install_tools.sh`; run: `pnr/run_pnr.sh`.
Toolchain on this VM: LibreLane 3.0.17, OpenROAD (lln-openroad
26.4.post5), pyosys-backed yosys shim, Magic 8.3.715 (built into
~/workspace/tools/magic; apt 8.3.105 cannot parse the GF180 tech
file), KLayout 0.30.9 (apt 0.28.16 crashes on the GF180 DRC deck),
netgen (lln-netgen). Full GF180 PDK via Ciel
(354ca965b3ea7bc881dc849e27f00d1e1d7a2376, all libraries, ~4.3 GB at
~/workspace/pdk). VM replacements wipe apt installs; the install
script reproduces them. Note: the stock apt mirror
mirror.cogentco.com hangs; script removes it.

Flow proven end-to-end first on a tiny adc_timing design: routing
DRC, XOR, Magic DRC, KLayout DRC, netgen LVS all clear.

## Design under PnR

`rtl/chip_top.v` (new): soc_full (USE_CIC=0) + adc_timing in the
mclk domain + 3x CIC decimators (V/I/I-neutral) + toggle
synchroniser CDC into the clk domain.

- Clocks: clk 10 MHz (firmware/RTL defaults preserved), mclk
  13.1072 MHz = 16 x 819.2 kHz ADC fs, rtc_clk 32.768 kHz.
  Unifying on 13.1072 MHz was rejected: it would retime the relay
  1 kHz tick by ~+31% and disturb UART/LCD/SPI defaults.
- Pins: 63 signal pins for the digital core (clocks/reset 4, UART 2,
  SPI 7, LCD 37, relay 4, ADC digital 8, cpu_fault 1). After
  analogue integration ~55 + analogue sense + power/ground. LCD is
  the pin-count lever for a 48-I/O slot.
- cic_decimator gained an `en` clock enable: without it, at
  clk=10 MHz each 819.2 kHz bit would be integrated ~12 times.
- tb_chip_top PASS (density 3/4, 1/4, 1/2 bitstreams ->
  +65536/-65536/0 counts, phi non-overlap, latch_en inside phi2).

## Memory macros

Chosen: gf180mcu_ocd_ip_sram__sram1024x8m8wm1 (301.30 x 515.81 um
= 0.1554 mm2 per 1 KB). imem 8 KB = 8 macros, dmem 4 KB = 4
macros; total macro area 1.865 mm2. GF foundry 512x8 tiling would
be ~5.03 mm2 (2.7x worse) — rejected on PPA.

- Synchronous macro interface: CPU fetch gained a wait cycle
  (fetch_wait), dmem loads one wait cycle via bus_ready; MMIO and
  stores zero-wait. +1 cycle per instruction fetch and per dmem
  load by construction; no new CPI measurement yet.
- OPEN BLOCKER: imem is SRAM, so firmware needs a boot load path
  (SPI boot loader + small boot ROM, mask ROM, eFuse...). No load
  port is wired yet; do not tape out until closed.

## Synthesis PPA (chip_top)

gf180mcu_as_sc_mcu7t3v3 (3.3 V library, matches analogue AFE and
OCD SRAM corners; pre-5z numbers used gf180mcu_fd_sc_mcu7t5v0 at
1.8 V liberty and are not directly interchangeable):
29,496 cells / 0.992 mm2 logic cell area (excl. SRAM macros).
Logic + macros = 2.857 mm2.

Bug found by PnR STA and fixed: soc_top gated the DSP clock with
`clk & ctrl_enable` (flop output) — glitchy gated clock, mid-PnR
hold slack about -48 ns. Now latch-based clock gating
(ctrl_en_latched updates while clk low).

## Floorplan / PnR

Die 2600 x 2600 um (6.76 mm2), core 2400 x 2400 um (5.76 mm2),
~50% utilisation before fill/PDN/CTS. PL_TARGET_DENSITY_PCT 55.
Macros in 4 columns (x = 150/600/1050/1500) x 3 rows
(y = 150/750/1350), orientation N. No pad ring yet.

Global routing: 14.30% total usage (Metal2 17.37%, Metal3 24.69%,
Metal4 10.15%, Metal5 5.71%), no congestion overflow, wirelength
4,421,331 um, 41,306 routed nets (first macro arrangement;
re-measure on final run).

Mid-PnR STA (nom tt 3.30 V, pre-detail-route): setup worst slack
+59.96 ns on the 100 ns clk period. Hold worst slack -1.84 ns was
an SDC artifact (async rtc_clk input with zero clk-domain input
delay into a synchroniser flop); chip_top.sdc now false-paths
rtc_clk/v_bit/i_bit/in_bit. Post-route ss/ff STA still to collect.

Power (mid-PnR, default activity, tt): 70.1 mW total, of which
macro internal 45.8 mW (65%) and clock network 16.9 mW (24%).
Default-activity estimate only — not measured silicon power, and
macro activity assumptions dominate; treat as an upper-bound
placeholder until activity-annotated analysis.

## Known open items (honest limits)

- SRAM macro power hookup NOT yet proven: PSM reports macro
  VDD/VSS unconnected (608,792 power-grid violations deferred by
  the checker). OCD macro power pins are small Metal3 tabs at the
  top-left corner plus Metal1/Metal2 perimeter rings in the LEF;
  the custom macro-grid straps (pnr/pdn_cfg.tcl, Metal4/Metal5
  strap pair at offset 6.8 um over the tabs) have not produced a
  via connection to the tabs. LVS from final GDS is the decisive
  check. Do not claim macro power connected until PSM/LVS say so.
- Detailed routing is slow on this VM (1.5 CPU): iteration 0 takes
  ~35 min and shows ~3k violations per macro row (Metal2 shorts /
  spacing dominate in the first run: 6,390 shorts, 3,781 spacing).
  Macro PDN strap pitch was relaxed 100 -> 1000 um (one strap pair
  per macro) and macro columns spread to widen channels.
- Digital core only: no pad ring, ESD, analogue layout,
  mixed-signal top, or board timing. I/O delays are placeholders.
- Boot-load path for SRAM imem unresolved (above).
- DLMS association/security/load-profile, spec verification and
  BIS path remain future work.

## Regressions (2026-12-18, final RTL state)

tb_chip_top, tb_soc_cic, tb_adc_timing (353 checks), tb_soc_full,
tb_cpu_c, tb_soc_irq, tb_soc_fw, tb_soc_dlms — all PASS.

## Update 2026-12-18 (milestone 5aa): DRT + macro-PDN root causes

Detailed routing iteration 0 had never completed (killed ~60%
twice; deterministic 2,995 violations at 30% and 6,046 at 60%,
~3k per macro row). Resumed this step from the step-43 state.
Root causes found from the LEF/DEF while it runs:

1. **DRT violations**: the OCD SRAM LEF OBS covers only the macro
   interior (x 3-298.3, y 3-512.81) on Metal1-3. The left/right
   edge strips (x 0-3, 298.3-301.3) containing the VDD/VSS
   Metal3 tabs are open to signal routing, so the router routes
   Metal2/3 through dense power-tab geometry (~750 violations
   per macro). Fix in `pnr/config.yaml`: ROUTING_OBSTRUCTIONS
   Metal2/Metal3 over each macro above the bottom pin strip
   (signal pins Metal2 y 0-3, accessed from the south);
   Metal4/5 over the macro stays open.
2. **Macro power unconnected (PSM 608,792)**: VDD/VSS Metal3
   tabs are on the macro left/right edges (x 0-3 and
   298.3-301.3, many tabs along y), but the 5z PDN straps landed
   at macro-relative x 6.0-7.6 / 9.3-10.9 (confirmed in step-21
   DEF), missing the tabs. Fix in `pnr/pdn_cfg.tcl`: width 0.8,
   spacing 1.0, offset 0.6, pitch 298.4 (strap pairs over both
   edge-tab columns).

Both fixes are UNPROVEN until the next full PnR run, which must
also re-synthesise with the 5aa boot loader (the resumed DRT is
on the pre-5aa netlist). PSM/LVS + DRT violation count are the
decisive checks. Next run should also consider: the boot loader
adds 0.038 mm2 logic; die/core unchanged.

### Correction (same day, measured): obstruction fix did NOT cure DRT

Full PnR rerun with boot loader + routing obstructions + PDN
strap fix (runs/RUN_2026-12-18_13-12-56; DRT resumed after a
service restart): GRT clean (15.33% total usage, no congestion,
wirelength 4.71M um), mid-PnR STA tt setup WS +59.98 ns / hold
WS +0.35 ns, power 69.0 mW default-activity. Macro PDN via
arrays now land on the edge tabs (73 VDD + 72 VSS via3_4 arrays
at macro 0 left edge alone, vs none before); PSM count stays
~612k because the abstract LEF has no Via2 between Metal3 tabs
and the Metal2 ring -- LVS from GDS remains decisive.
But DRT iteration 0 still shows 15,441 violations (Short
Metal2 6,542 / Metal3 1,762; Metal Spacing Metal2 3,936),
~3.2k per macro row -- the edge-strip obstruction hypothesis
above is REFUTED as the main cause. Optimisation iteration 1
was not reducing the count in its first 20%. Next step: read
the DRT DRC report (saved at DRT completion) for violation
locations/types before changing anything else; suspects include
PDN straps/via stacks over macros (PDN_OBSTRUCTIONS is unset,
so stdcell PDN is not cut over macros), macro halo/channel
placement, and macro pin-access geometry. DRT left running
detached; resume with librelane --last-run --from
OpenROAD.DetailedRouting if it died.

## Update 2026-12-18 (milestone 5ab): DRT failure diagnosis + fix rerun

User asked why detailed routing failed again. Diagnosis from the
13-12-56 run DEF/guides/LEF/logs (no DRC location report exists --
TritonRoute only writes it at completion, and DRT_OPT_ITERS=64 at
~35 min/iter on this VM would grind for days; the resumed run was
stopped in iteration 1 at 10,354 violations, down from 15,441):

Refuted: macro interior / edge strips. GRT guides on Metal2/3 do
not enter macro interiors (only pin-strip access); PDN special-net
geometry over macros is only the intended edge via arrays
(145/macro); Metal1 rails are cut correctly outside macros. The
5aa routing obstructions therefore could not cure it, and did not
(15,162 -> 15,441 violations).

Measured causes:
1. Local placement density. PL_TARGET_DENSITY_PCT 55 packed logic
   into 55-62% local-density 200 um tiles (east strip
   x1800-2400, y400-1400; north strip similar) while macro tiles
   sat near-empty. Metal2/3 guide demand in the east strip is
   60-80% of raw track length before pin-access, cell Metal2 OBS
   (5,064 dfsrtp flops each carry three internal Metal2 OBS bars
   + an SN Metal2 shape), PDN via-stack pads (6,522 stacks) and
   clock-NDR spacing are subtracted. Global GRT usage (15.33%,
   no overflow) hid this hotspot. GPL minimum feasible density
   is 34%, so spreading costs no die area.
2. Buffer inflation. repair_design with 20% slew/cap margins
   inserted 5,478 buffers in 897 nets for 450 slew violations;
   MAX_FANOUT_CONSTRAINT 9. Components 71,104 and nets 42,609
   vs 36,102 synth cells -- at 10 MHz with +59.98 ns setup slack
   this is pure PPA and routing cost.
3. CTS NDR 'half' doubles clock-wire spacing on Metal2-4
   (800 clock nets); unnecessary at 10 MHz beyond the root.
4. GRT_LAYER_ADJUSTMENTS all zero (PDK default), so guides
   crowded Metal2/3 while Metal4/5 sat at 10.8%/8.5% usage.

Fix bundle in config.yaml (no RTL change): density 55 -> 40,
design-repair slew/cap margins 20% -> 0, MAX_FANOUT 9 -> 20,
CTS_APPLY_NDR half -> root_only, GRT layer adjustments
[0, 0.5, 0.5, 0.3, 0.1], DRT_OPT_ITERS 64 -> 12 with a DRC
report saved every iteration (DRT_SAVE_DRC_REPORT_ITERS 1) so
any remaining violations come with locations/nets.

Also noted for PPA (not in this rerun): async-reset RTL maps
5,064 flops to dfsrtp_2 (81 um2, SN tied high by 5,064 tieh_4
cells, 0.044 mm2) vs dfxtp_2 at 59 um2; synchronous-reset
conversion is worth ~0.15 mm2 and removes the tie nets and the
flop Metal2 OBS bars from the routing problem. Tap cells
28,241 (0.124 mm2) at FP_TAPCELL_DIST 20 are another lever.

Rerun RUN_2026-12-18_14-53-06 with the fix bundle: GRT clean,
wirelength 5.29M um (+12% from spreading), nets 41,798,
components 70,030, mid-PnR STA tt setup +59.96 ns / hold
+0.29 ns, power 68.9 mW default-activity. DRT iteration 0:
9,477 violations (was 15,441, -39%): Metal2 short 3,449
(was 6,542), Metal2 spacing 3,004 (was 3,936), Metal3 short
463 (was 1,762, -74%), Metal4/5 short 139/42 (guides pushed
up). Buffer insertion only fell 5,478 -> 4,678: the 487 slew
violations are mostly real (1 ns max_transition, long control
nets), not margin artefacts. Diagnosis direction confirmed;
remaining violations still structural -- repair iterations
running (cap 12), DRC location report at DRT completion.
Next levers if it plateaus: density 40 -> 35, macro floorplan
rebalance (logic centre, macros split), synchronous-reset
flop conversion, larger die (PPA cost, last resort).

## Update 2026-12-18 (milestone 5ac): sync-reset + density 35 rerun

Synchronous-reset conversion (RESET_RESULTS.md): chip_top logic
1.035 -> 0.835 mm2 (-19.4%), dfsrtp flops 5,069 -> 639 (relay +
mclk domain + synchronisers keep async assert), tieh SN ties
gone, reset synchronisers added both domains, DSP clock gate
passes clk during reset. Full regression + new tb_reset_sync
PASS. Config density 40 -> 35 (GPL min feasible 29%,
utilisation 28.8%). Rerun RUN_2026-12-18_16-21-34: GRT clean,
antenna repaired to 0, mid-PnR STA tt +59.94/+0.27 ns, power
73.3 mW default-activity placeholder. DRT iteration 0: 8,338
violations (5ab 9,477; M2 short 3,796, M2 spacing 2,167, M3
short 382). Improvement real but Metal2 congestion structural;
repair iterations running (cap 12, ~31 min/iter on this VM).
Next: DRT convergence check; if plateau, floorplan rebalance /
tap-cell distance / larger die, then post-route STA/DRC/LVS,
pad ring/ESD.
Repair iteration 1: 8,338 -> 2,374 violations (-72%). VM restart
killed iteration 2 at 60% (2,172); resumed with
librelane --last-run --from OpenROAD.DetailedRouting (step 45,
pnr/run_5ac_resume.log) -- resume replays DRT from iteration 0.
Convergence to 0 not yet proven; that is the next step's check.

## Update 2026-12-18 late (milestone 5ad): DRT resumed again

The step-45 resume (run_5ac_resume.log) died at iteration 0, 10%
(VM restart; apt verilator/iverilog/riscv-gcc also wiped, venv
tools intact). Resumed detached 23:38 IST:
librelane --last-run --from OpenROAD.DetailedRouting
(pnr/run_5ad_drt_resume.log, openroad pid under librelane 2696).
Resume replays DRT from iteration 0, so expect ~31 min to
reproduce 8,338, ~30 min for iteration 1 (2,374), then the
iteration-2+ trend decides convergence vs plateau (~2,172 at
60% of iteration 2 last time -- slow tail). If it plateaus above
~1k, next levers: floorplan rebalance (logic centre, macros
split), tap-cell distance, larger die (PPA last resort).
Post-route STA ss/ff + DRC/LVS and EM/IR+DFM remain gated on
DRT convergence; SRAM macro PDN still unproven (PSM/LVS).

## Update 2026-12-19 (milestone 5ae): DRT resumed third time

The 5ad resume died at iteration 0, 30% (1,660 violations at
30%, log last written 23:46 IST, no process). Resumed detached
00:29 IST (pnr/run_5ae_drt_resume.log), replaying DRT from
iteration 0 on RUN_2026-12-18_16-21-34. Trend to beat:
iter0 8,338 -> iter1 2,374 -> iter2 ~2,172 at 60%. If this
resume also dies to a VM restart, consider checkpointing via
DRT_SAVE_DRC_REPORT_ITERS output or splitting the run; three
deaths have now each replayed ~30 min of iteration 0.

## Update 2026-12-19 (milestone 5af): DRT resume died again

The 5ae resume (run_5ae_drt_resume.log) ends at iteration 0,
20%, 0 violations at that point, no process -- third resume
killed by a VM restart, each replaying ~30 min of iteration
0. Not resumed in 5af: at ~31 min/iteration with the known
8,338 -> 2,374 -> ~2.1k tail it cannot converge inside one
run window. Options: longer continuous window, a floorplan/
density lever that cuts iteration-0 violations drastically,
or a capped-iteration DEF for post-route STA. Note the 5af
firmware-size decision (16 KB imem option) would enlarge the
die and ease placement density, which may change this
calculus -- decide that first. SRAM macro PDN still unproven.

## Update 2026-12-19 (milestone 5an): 3.3 mm pad-ring floorplan + 16 KB imem

Decision implemented (Vishnuu 2026-12-19: die 3.3x3.3 mm, 16 KB
imem, SPI overlay/XIP for rare SET/block/event paths; overnight
batch pushed 30f5e10 before this step).

RTL/memory map: imem 8->16 KB (4 banks x 4 lanes = 16 OCD macros,
2.487 mm2; total SRAM 20 macros / 3.109 mm2), pc[13:2], boot loader
length fields widened to 15 bits (16,384 needs bit 14), dmem moved
0x2000 -> 0x4000-0x4FFF (no alias), mailbox/linker/test programs
moved, all firmware hexes rebuilt with clang/lld (gcc still wiped):
whole firmware bin 16,059 B, 325 B spare in 16 KB; bss 1,944 B.
Icarus regression PASS: cpu_c, cpu_m, soc_full, soc_irq,
boot_loader, soc_rtc/uart/spi/lcd/relay, soc_fw, soc_dlms,
chip_top. Host dlms/assoc/profile-flash/sec-store tests PASS.

Floorplan (pnr/make_config.py generates config.yaml +
chip_pads.sdc; old 2.6 mm core config preserved as
config_2p6_core.yaml): LibreLane Chip flow (--flow chip),
DESIGN chip_pads, die 3300x3300, core [350,350]-[2950,2950],
PAD_CELL_LIBRARY gf180mcu_ocd_io, PAD_SOUTH/WEST/NORTH/EAST from
pad_plan.json (15/16/23/26). Two generator fixes measured en
route: corners removed from RTL (pad placer inserts them), and
(* keep *) on power/brk pads (no signal ports -> synthesis deleted
them, PadRing failed "No instance u_pad_avss"). PAD_PLACE_IO_
TERMINALS extended with asig_3p3/ASIG3V3 (PDK config only lists
asig_5p0). Pad ring placed: 683 pad cells incl. corners/fillers,
instance count 35,871 (35,168 stdcell, 20 macros). Post-CTS STA
tt setup +53.9 ns / hold +0.15..+0.32 ns @100 ns. Power est.
86.4 mW default-activity (macro 85.6%, placeholder as before).
PSM VDD/VSS connectivity still fails (macro PDN unproven, as 5z).

GRT congestion is the new blocker (was clean at 2.6 mm core):
run1 macro pitch 350x570: congestion 15,462, usage 21.5%,
wirelength 5.98M um, M2 resource 373k (5ac: 442k) vs demand
152k (5ac: 117k) -- pad ring + 8 extra macros cut M2/M3 resource
while AES/TRNG/pads raised demand. Run2 pitch 430x600 (129/84 um
channels): congestion 15,692 -- channel-width hypothesis REFUTED.
Run3: GRT_LAYER_ADJUSTMENTS [0,.5,.5,.3,.1] -> [0,.1,.1,0,0]
(the 5ab derating now binds; M4/M5 usage only 16/11%).
Run3 congestion 15,163 -- layer-adjustment hypothesis also
refuted. Standalone GRT with congestion report on the placed odb
localised it: ALL 4,319 congestion bboxes at the core edges
(W 1407, E 1053, S 910, N 887), 3,982 at capacity 0 -- GRT tiles
straddling the pad-ring boundary have no resource (pad OBS),
interior clean; ordinary logic nets, not pad nets. Run4 with
GRT_ALLOW_CONGESTION=true completed GRT (wirelength 6.05M um,
usage 18.6%); flow-end deferred error is only the known PSM
power-grid checker (4,116,867 violations, macro PDN unproven).
Detailed routing launched detached from run4 state
(--last-run --from OpenROAD.CheckAntennas --to
OpenROAD.DetailedRouting, pnr/run_5an_drt.log); DRT is the
decisive check on whether edge congestion is real.

Next: DRT convergence on the 3.3 mm floorplan once GRT passes,
post-route STA ss/ff + DRC/LVS, EM/IR+DFM, SPI overlay +
SET/block/event firmware, spec verification.

## Update 2026-12-19 (milestone 5ao): south AFE keepout in pad-ring PnR

Analog closure inserted 2026-12-19 (user approved): reserve the
~0.33 mm2 south-side analog keepout NOW so digital placement does
not need rework when AFE layout lands. AFE power reporting
corrected: 3 channels + shared bandgap = ~4.0-4.3 mW tt (1.71 mW
was one channel incl. bandgap).

Implemented in pnr/make_config.py (config.yaml regenerated):
- FP_OBSTRUCTIONS [380,380]-[2030,580] = 1650x200 um = 0.33 mm2
  hard keepout (no placement sites) under the south analog sense
  pads; Metal2/Metal3 ROUTING_OBSTRUCTIONS over the same box
  (Metal4/5 left for PDN/top crossing). Two measured placement
  traps: pads reach x/y=376 (350 um pad at offset 26), so a
  keepout starting at the 350 core edge fails PadRing PAD-0001
  on both south (u_pad_avss) and west (u_pad_dvdd_w) -- start 380.
- SRAM macros shifted north to clear it: y=580+560r (was
  380+600r; 129/44 um channels), block ends y=2776, north logic
  strip 174 um, east strip 549 um unchanged.

Run RUN_2026-12-19_06-06-18 (LibreLane Chip, local; VM restart
killed it at mid-PnR STA step 30, resumed --last-run from
OpenROAD.STAMidPNR to GlobalRouting, no replay):
- Pad ring placed, keepout honoured: 0 of 42,494 placed
  component origins inside the keepout box (DEF check).
- Placement density: target 35% auto-raised to 42% -- minimum
  feasible density is now 0.42 (cell area 1.191 mm2 / free area
  2.847 mm2) because keepout + 20 macros shrink free area.
  This is a DRT risk vs the 5ac density-35 lesson; watch iter0.
- Post-CTS STA tt: setup slack +53.69 ns, hold +0.29 ns @100 ns.
  Power 107.7 mW default-activity placeholder (5an 86.4 mW;
  macro-dominated, not activity-based -- do not quote as PPA).
- GRT completed with GRT_ALLOW_CONGESTION: wirelength 6.150M um
  (5an 6.05M), usage 19.46%, total congestion 17,533
  (M2 6,950 / M3 7,905 / M4 1,606 / M5 1,072; 5an ~15.2k).
  Edge zero-capacity tiles remain the diagnosed cause (5an);
  keepout + density 42% added ~15% congestion.
- Detailed routing launched detached from this run
  (--last-run --from OpenROAD.RepairAntennas --to
  OpenROAD.DetailedRouting, pnr/run_5ao_drt.log). The 5an DRT
  launch had died in CheckAntennas (VM restart) before routing.

PPA summary: die 3.3x3.3 mm, core 2.6x2.6 mm, logic ~0.966 mm2,
SRAM 3.109 mm2, AFE keepout 0.33 mm2 reserved, AFE power
~4.0-4.3 mW tt (3ch), setup +53.7 ns tt. Open: DRT convergence
at density 42%, SRAM macro PDN unproven (PSM), post-route STA
ss/ff + DRC/LVS, EM/IR+DFM, analog 3ch sim/SNDR/Monte Carlo/
layout+LVS/PEX, SPI overlay + SET/block/event, spec verification.

## 5ap DRT blocker (2026-12-19)

5ao DRT died at pin access (run ended). Resuming
RUN_2026-12-19_06-06-18 --from OpenROAD.DetailedRouting AND
--from OpenROAD.RepairAntennas both hard-fail [ERROR DRT-0218]
"Guide is not connected to design" on 5 nets:
u_core.u_soc.u_meter.u_met.i2_acc[46], .v2_acc[38],
u_core.u_soc.u_cpu.regs[7][13], _26524_, _15632_. Not a resume
artifact -- GRT guides themselves are disconnected for these
nets (GRT_ALLOW_CONGESTION / zero-capacity edge tiles / keepout
suspects). Next PnR step: inspect guides for these 5 nets,
rerun GRT with adjustments if needed; do not resume DRT again
unchanged. AFE power corrected to 4.77mW tt measured (5ap).

## Update 2026-12-19 (milestone 5aq): DRT-0218 diagnosed + fixed

Root cause measured from RUN_2026-12-19_06-06-18 guides/DEF: the
5 DRT-0218 "guide not connected" nets (i2_acc[46], v2_acc[38],
regs[7][13], _26524_, _15632_) each had EVERY pin within ~20 um
of a core edge (south row y~353, west column x~351, east
x~2936). Their guides were internally connected but extended
into the pad ring (e.g. _26524_ guide y 311-403, _15632_
x 311-370): GRT tiles straddling the pad-ring boundary have
zero capacity (pad OBS, the 5an congestion diagnosis), so with
GRT_ALLOW_CONGESTION guides there disconnect from DRT pin
access. Not a resume artifact, not the AFE keepout itself
(only _26524_ touches it), not macro channels.

Fix: CORE_AREA inset a further 30 um, [350,350]-[2950,2950] ->
[380,380]-[2920,2920] (pnr/make_config.py), so no placement
sits in a boundary tile. Cost: core 2.60 -> 2.54 mm square
(-4.6% area); placement density auto-raised to 47% minimum
feasible (was 42%).

Rerun RUN_2026-12-19_07-40-00 (LibreLane Chip, local):
- GRT congestion ZERO on all layers (was 17,533) -- the edge
  tiles were the entire congestion problem, confirming 5an.
- Wirelength 5.529M um (was 6.150M, -10%); M2 usage 29.3%,
  M3 23.2%, M4/M5 ~10.5%.
- DRT-0218 gone: detailed routing passed pin access + guide
  post-processing and entered optimisation iteration 0
  (pnr/run_5aq.log, still running at report time; convergence
  to 0 violations not yet proven, density 47% is the risk).
PPA: die 3.3x3.3 mm unchanged, logic ~0.966 mm2, SRAM
3.109 mm2, AFE keepout 0.33 mm2, AFE 4.77 mW tt (5ap).
Next: DRT convergence check, post-route STA ss/ff + DRC/LVS,
EM/IR+DFM, analog SNDR/Monte Carlo, SPI overlay.

## Update 2026-12-19 (milestone 5ar): DRT died again, resumed

The 5aq run (RUN_2026-12-19_07-40-00) detailed routing died after
iteration 0, 10%, 0 violations (log stale, no process -- VM restart
pattern again). Resumed detached 2026-12-19 13:47 IST from the same
run state (--last-run --from OpenROAD.DetailedRouting
--to OpenROAD.DetailedRouting, pnr/resume_5ar.sh,
pnr/run_5ar_drt.log; step 44 in the run dir). At report time:
iteration 0, 30%, 6,134 violations, process alive (density 47%
risk materialising; compare 5ac density-35 iter0 8,338 -> iter1
2,374 -- iteration trend, not iter0 count, decides convergence).
Next run: DRT convergence check first; if plateau >~1k, levers are
floorplan rebalance / macro split before any die growth (PPA).

## Update 2026-12-19 (milestone 5as): DRT died at iter0 60%, relaunched

The 5ar resume died at iteration 0, 40%, 6,134 violations.
Resumed detached (run_5as_drt.log); reached iteration 0, 60%,
11,910 violations (violations rise mid-iteration as the router
reaches the dense east strip -- compare 5ac iter0 8,338 final)
before a VM restart killed it. Relaunched detached again
(run_5as_drt2.log) from RUN_2026-12-19_07-40-00 step 44.
Convergence still unproven; density 47% remains the risk.
Note: rtl/adc_dither.v added to chip_top/chip_pads and
pnr/make_config.py this step (111 cells) -- not in the running
DRT netlist; include at next PnR rerun.

## Update 2026-12-19 (milestone 5at): DRT 11,910-violation diagnosis + fix bundle

User directive: address the DRT iter0 11,910 violations @60% /
47% density now. The relaunched 5as DRT (run_5as_drt2.log, old
floorplan, netlist without adc_dither) was stopped at iter0 60%
11,910 -- it could never be the final route, and the 5ac trend
(iter0 8,338 -> iter1 2,374 -> iter2 ~2,172 @60%) showed a slow
tail even at density 35.

Diagnosis measured from RUN_2026-12-19_07-40-00 DEF/guides/logs:
1. East-strip saturation. Macros occupied x380-2401, forcing
   16,919 of 34,074 logic cells into the 549 um east strip.
   East 254 um tiles hold 850-950 cells and 220-270k um of
   M2+M3 guide length -- at/above raw M2+M3 track capacity
   (~230k um/tile before cell OBS/PDN/pin-access) -- while
   M4/M5 usage sat at ~10.5%. Violations arrived in batches
   (6,134 @30%, 11,910 @60%) as the router reached dense strips.
2. Buffer inflation from an SDC/config mismatch. chip_pads.sdc
   set_max_fanout 9 silently overrode the 5ab
   MAX_FANOUT_CONSTRAINT=20: 964 fanout violations -> 6,350
   repair buffers in 1,030 nets, CTS leaf fanout 9 -> 949 clock
   buffers. GPL density 47% minimum-feasible became ~52%
   cell-area/free-area after repair+CTS insertion.
3. GRT layer derating too weak: standalone GRT on the placed odb
   with M2/M3 adjustment 0.1 -> 0.5 cuts M2 demand 174k -> 124k
   (-29%) and east M2+M3 guide length -10% for +1% wirelength /
   +6% vias; 0.7 gains -24% east but +18% vias (rejected).

Fix bundle in pnr/make_config.py (die 3.3x3.3, core
[380,380]-[2920,2920], AFE keepout, 16 KB imem all unchanged):
macro pitch 430x560 -> 497x588 (channels 129x44 -> 196x72 um,
east strip 549 -> 251 um, north 174 -> 60 um); SDC max_fanout
9 -> 20 (slew/cap repair at library max_transition unchanged);
GRT_LAYER_ADJUSTMENTS [0,0.1,0.1,0,0] -> [0,0.5,0.5,0,0];
adc_dither.v now in the PnR netlist.

Rerun RUN_2026-12-19_10-58-05 (LibreLane Chip, local):
- Repair buffers 6,350 -> 3,593 (-43%, fanout violations
  964 -> 460); clock buffers 949 -> 819. GPL density still 47%
  minimum-feasible (free area unchanged) but post-repair cell
  area drops ~0.042 mm2.
- GRT congestion ZERO; wirelength 5.529M -> 5.135M um (-7.1%);
  routed nets 42,661 -> 39,668; M2 demand 186,598 -> 121,995
  (-35%), M3 164,424 -> 129,883 (-21%), M4/M5 usage ~13.7%;
  vias 347,676 (+1%). Post-CTS STA tt setup +53.54 ns.
  PSM still fails: SRAM macro PDN unproven (unchanged).
- DRT iteration 0 same-checkpoint comparison: 30% 1,804
  (was 6,134, -71%), 60% 3,959 (was 11,910, -67%), 100% 7,956
  (10,357 incl. recheck; M2 short 4,593 / spacing 2,866 still
  dominant). Iteration 1 running detached in the same flow
  (pnr/run_5at.log); convergence to 0 NOT yet proven -- the
  iter1/iter2 trend is the next check. If it plateaus, next
  levers: M2/M3 derate 0.5 -> 0.6, tap-cell distance review,
  floorplan macro split; die growth last (PPA).
PPA: die 3.3x3.3 mm, logic ~0.966 mm2 + dither 0.006, SRAM
3.109 mm2, AFE keepout 0.33 mm2, AFE 4.77 mW tt -- unchanged;
wirelength and buffer count down is a straight PPA win.

## Update 2026-12-19 (milestone 5au): DRT died iter1, resumed; droop_comp queued for next rerun

The 5at flow (RUN_2026-12-19_10-58-05) detailed routing died
in iteration 1 at 40% with 8,820 violations (iter0 final
10,357 incl. recheck; VM restart pattern). Resumed detached
from the same run (--last-run --from OpenROAD.DetailedRouting,
pnr/resume_5au.sh); the first resume was killed by another
restart during pin access, the second (pnr/run_5au_drt2.log)
reached iteration 0 and was alive at report time.
Convergence to 0 still unproven; SRAM macro PDN still
unproven. rtl/droop_comp.v (5au, +0.060 mm2 logic) is in
pnr/make_config.py but NOT in this DRT netlist -- include at
the next PnR rerun once the iter1/iter2 trend is known.

## Update 2026-12-19 (milestone 5av): DRT died iter1 60%, relaunched

The 5au resume (run_5au_drt2.log) died in iteration 1 at 60%
with 6,905 violations (iter0 final 10,357; iter1 8,820 @30% ->
6,905 @60% -- improving but slow; VM restart pattern). Relaunched
detached from RUN_2026-12-19_10-58-05 (--from
OpenROAD.DetailedRouting, pnr/resume_5av.sh, pnr/run_5av_drt.log);
at report iteration 0, 80%, 5,668 violations, alive. Convergence
to 0 and SRAM macro PDN still unproven. droop_comp (5au) still
not in this netlist. Main 5av work was ADC Monte Carlo
(adc/MONTE_CARLO_RESULTS.md).

## Update 2026-12-19 (milestone 5aw): DRT died iter0 90%, relaunched

The 5av resume (run_5av_drt.log) died in iteration 0 at 90% with
5,668 violations (VM restart pattern, log stale). Relaunched
detached from RUN_2026-12-19_10-58-05 (--from
OpenROAD.DetailedRouting, pnr/resume_5aw.sh, pnr/run_5aw_drt.log),
openroad verified alive at relaunch. Convergence to 0 and SRAM
macro PDN still unproven. Main 5aw work was hierarchical
transistor-level Monte Carlo (adc/TRANSISTOR_MC_RESULTS.md).

## Update 2026-12-20 (milestone 5ay): SRAM PDN proven; core-to-pad tie missing

Analog closure A-D delivered at 5ax; SNDR decision (re-spec vs
chop+redesign) still pending Vishnuu, so this step took the next
queue item that needs no decision: SRAM macro PDN proof (PSM
"unproven" since 5z). New pnr/check_sram_pdn.py parses the PDN-step
DEF + PSM reports + SRAM LEF:

- SRAM hookup PROVEN: every one of 20 macros has 146 VDD + 144 VSS
  Metal3->Metal4 vias landing on its edge tabs (x_rel 0.6/299.0 VDD,
  2.4/300.8 VSS, aligned with LEF tab rects); OpenROAD ODB query:
  all 40 SRAM power iterms logically on VDD/VSS. The 5aa strap fix
  works. 40 PDN-0110 no-via warnings are VDD tab ends at macro
  top/bottom edges only.
- PSM failure root cause is NOT the macros: check_power_grid runs
  pre-placement and caps at 10,000 shapes + 10,000 instances per net
  (tap/edge cells, IO, all 20 SRAMs). The real defect it was hiding:
  core VDD/VSS grid extent was [380,2920] -- an island never tied to
  the DVDD/DVSS pads (pad ring inner edge 350, core 380).
- Why: PDN_CORE_RING defaulted false, and pdn_cfg.tcl's core-ring
  block built arg_list but never called add_pdn_ring (template bug),
  so enabling it was a no-op (verified: identical grid). Fixed the
  call; config now PDN_CORE_RING + CONNECT_TO_PADS true, ring
  offsets 20 (ring in the 350..380 gap). Fresh run
  RUN_2026-12-19_19-33-23 to GeneratePDN (also first netlist with
  droop_comp, config regenerated): grid extent now reaches
  355-359 um, BUT SHAPE RING total length is only 94.6 um -- pdngen
  trimmed the ring to a SW corner stub, and connect_to_pads found
  no pads (pad VDD pins are Metal5 iterms on net VDD, DVDD_RING is
  a separate net). Core-to-pad tie still NOT proven; checker gate
  now requires ring length >= 4000 um so extent alone cannot pass.
- Resume trap measured: --from GeneratePDN on a run whose grid
  already exists fails PDN-0179 channel repair even with ring off;
  PDN iterations need a fresh front-end run (~7 min to GeneratePDN).
- Next PDN iteration: add_pdn_ring -power_pads/-ground_pads naming
  the 8 u_pad_dvdd/dvss instances + -connect_to_pad_layers Metal5,
  or explicit Metal5 straps from grid stripes to pad VDD pins;
  verify with check_sram_pdn.py + PSM SRAM/tap classes dropping.
  DRT: old netlist (no droop_comp, island PDN) is obsolete -- do
  not resume it; full rerun after pad tie, then DRT convergence.
PPA unchanged: die 3.3x3.3 mm, logic ~1.03 mm2 (incl. droop 0.060),
SRAM 3.109 mm2, AFE keepout 0.33 mm2, AFE 4.77 mW tt.

## Update 2026-12-20 (milestone 5az): core-to-pad PDN tie proven

5ay left the core grid an island. Root causes measured this step:

- The 5ay ring (offset +20) sat at 355-360 um, INSIDE the pad
  footprint (pads placed at 26 um, 350 deep, inner edge 376), so
  pdngen trimmed it to the 94.6 um corner stub. Ring now inside
  the core: offset -10, width 4.0/spacing 2.0 (was 1.6/1.7).
  Measured centres: S/W VSS 382.24, VDD 388.24; N VDD 2908.48,
  VSS 2914.48; E VDD 2911.84, VSS 2917.84. SHAPE RING length
  15,056.8 um (gate 4,000). West ring segments survive only in
  macro-row gaps (SRAM column abuts core edge x=380).
- Supply architecture was wrong: dvdd/dvss pads feed only the IO
  supply (VDD pin is `noconn` in the dvdd extracted netlist);
  core VDD/VSS exits __vdd/__vss pads on Metal2 inner-edge
  fingers (6 fingers/pad, LEF). The only such pads were
  AVDD/AVSS, i.e. the whole core was fed by one analog pad, and
  the south analog VDD segment was not isolated at the west end.
  Fix (pnr/pad_plan.py): one core vdd/vss pair per side
  (u_pad_vdd_s/w/n/e, u_pad_vss_s/w/n/e) + brk_s0 west break;
  89 pads total (S18/W18/N25/E28, side cap 34 at 3.3 mm, die
  unchanged). brk5 breaks VDD/DVDD/DVSS, passes VSS (common
  ground, analog VDD segment isolated at both ends).
- Metal5 tab straps would short the interleaved DVDD/DVSS tabs
  in the pad-edge channels; pdngen -connect_to_pads finds no
  pads. Explicit straps in pnr/pdn_cfg.tcl (sm_pad_straps):
  each Metal2 finger extended to the ring, Metal3/4/5 patches,
  via stacks (Via2/3/4_HH grid 1.4 um) at finger zone + Via4 at
  ring band; 48 finger straps (24/net). West straps run on
  Metal5 over the SRAM column to the first vertical Metal4
  stripe (VDD x=703.76, VSS x=707.06); west Metal2/3/4 truncated
  at x=380 -- patch overlapping the macro channel x380-382.5
  made pdngen channel repair fail PDN-0179 (measured, standalone
  iteration on the tap-step ODB).
- Proof: full flow to OpenROAD.GeneratePDN
  (RUN_2026-12-19_20-10-49), pnr/check_sram_pdn.py PASS: SRAM
  edge-tab vias min 122 VDD / 144 VSS per macro (one west-column
  macro 122 vs 146, strap displacement, still >>1), grid extent
  368..2932 both nets (crosses pad inner edge), ring
  15,056.8 um, straps 24/net. PSM still reports connectivity
  errors pre-placement (VDD 5,364 / VSS 7,204 unconnected shapes,
  down from the 10,000 cap; remaining are SRAM/IO abstract-internal
  geometry PSM cannot see through) -- not claimed as PSM pass.
- Full PnR rerun launched detached (pnr/run_5az_full.log) for
  DRT convergence on the new netlist/PDN; old DRT obsolete.
PPA unchanged: die 3.3x3.3 mm, logic ~1.03 mm2, SRAM 3.109 mm2,
AFE keepout 0.33 mm2, AFE 4.77 mW tt. +9 pad slots, no die cost.
Next: DRT iter trend, post-route STA ss/ff + DRC/LVS, EM/IR+DFM,
SPI overlay + SET/block/event. SNDR decision still pending.
