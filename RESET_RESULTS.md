# Synchronous-reset conversion (milestone 5ac, 2026-12-18)

## Why

5ab DRT diagnosis measured async-reset RTL mapping 5,064 flops to
gf180mcu_as_sc_mcu7t3v3__dfsrtp_2 (81.2 um2, SN pin tied high by
5,064 tieh cells, three internal Metal2 OBS bars + SN Metal2 shape
per flop) vs dyn_dfxtp_2 at 43.9 um2 for a plain flop. That was a
named DRT congestion source and ~0.15 mm2 of PPA. This step is the
conversion, plus reset synchronisers (which the design previously
lacked: rst_n deasserted asynchronously into both clock domains).

## What changed

- clk-domain modules converted `always @(posedge clk or negedge
  rst_n)` -> `always @(posedge clk)` (reset branch unchanged):
  cpu_rv32i/im/imc, soc_full, soc_top, metrology_v4 (+ legacy
  v3/engine/mux), meter_post_serial (+ legacy meter_post), rtc,
  uart, spi, lcd, boot_loader, chip_top clk-domain toggle sync.
- Reset synchronisers (async assert, sync deassert, 2 flops):
  soc_full rst_sync -> rst_n_s for every clk-domain block;
  chip_top rst_sync_m -> rst_n_m (mclk domain) and rst_sync_c ->
  rst_n_c (clk toggle synchroniser).
- Exceptions keep async reset, deliberately:
  - relay: coil_set/coil_reset must be safe (0) before clk runs;
    a latching-relay coil glitch at power-on is a product hazard.
    Cost: relay is 0.0146 mm2 total, unchanged.
  - mclk domain (adc_timing, 3x cic_decimator, CDC hold regs):
    phi1/phi2/latch_en drive analogue switches and must be safe
    if mclk is stopped at power-on. Now async-assert /
    sync-deassert via rst_n_m (previously raw rst_n).
  - the synchroniser flops themselves (6 flops).
- soc_top DSP clock gate: enable is now `ctrl_enable | !rst_n`.
  ctrl_enable resets to 0, so with synchronous reset the gated
  DSP chain would otherwise never see a clock during reset and
  never reset at all. This was the one functional trap in the
  conversion; tb_reset_sync checks p_sum/q_count reset to 0.
- Requirement recorded in soc_full: rst_n held low until clk is
  stable and for >= 2 clk cycles (standard POR behaviour).

## PPA (GF180MCU as_sc_mcu7t3v3 tt, chip_top logic-only synth,
## synth/synth_boot.sh, same script before/after)

- Logic area: 1.0351 -> 0.8345 mm2 (-0.2005 mm2, -19.4%)
- dfsrtp_2 flops: 5,069 -> 639 (relay + mclk domain + synchronisers)
- dyn_dfxtp_2 flops: 374 -> 4,864; tieh SN ties eliminated
- boot_loader alone: 0.0380 -> 0.0364 mm2
- Die impact: logic + 12 SRAM macros (1.865 mm2) = 2.70 mm2 in the
  2.4x2.4 mm core (47% utilisation, was 50%); the saving is
  routing headroom first, die shrink later if DRT closes.

## Verification

- New tb/tb_reset_sync.v PASS (11 checks): relay coils 0 on async
  reset with no clk; ADC phi safe with mclk stopped (before and
  after release); DSP p_sum/q_count/gain/ctrl_enable reset via
  gated clock; rst_n_s async-asserts immediately mid-operation;
  CPU pc=0 after re-reset (boot hold).
- Full regression PASS: cpu_c, cpu_m, soc_top, soc_full, soc_irq,
  soc_cic, soc_fw, soc_dlms, soc_rtc, soc_uart, soc_spi, soc_lcd,
  soc_relay, rtc, uart, spi, lcd, relay, adc_timing, boot_loader
  (5 scenarios), chip_top.
- Phase shifts from 2-cycle later reset release (expected, same
  class as 5t/5u enable-phase shifts): soc_full P_SUM
  460,866,994,168 (was 460,867,252,858, -5.6e-7 rel); soc_fw
  P_CAL 23,044,587,298,692 (was 23,044,588,601,665).
- tb_soc_rtc WFI check initially failed: probe showed CPU still
  in trap-exit (pc=0xa4) at the +200-cycle check -- a borderline
  TB margin tipped by the reset phase shift, not an RTL bug
  (sleeping=1 by +600). TB wait raised 200 -> 600 with comment.

## PnR rerun

config.yaml: PL_TARGET_DENSITY_PCT 40 -> 35 on top of the smaller
logic (GPL min feasible density 34 -> 29%, utilisation 28.8%).
Rerun RUN_2026-12-18_16-21-34: GRT clean, antenna 171 -> 0 after
repair, mid-PnR STA tt setup +59.94 ns / hold +0.27 ns, power
73.3 mW default-activity placeholder (was 68.9; clock 32%,
macro 60% -- activity model, not a PPA claim).
DRT iteration 0: 8,338 violations (5ab: 9,477, -12%; 5aa: 15,441).
Metal2 short 3,796 (5ab 3,449 -- up), Metal2 spacing 2,167
(was 3,004), Metal3 short 382 (was 463). Honest read: sync-reset
+ density 35 bought area and some routing relief but Metal2
pin-access congestion is still structural; repair iterations
running (cap 12). Next levers if plateau: floorplan rebalance
(macros split / logic centre), tap-cell distance, larger die
(last resort), or accept repair-iteration convergence time.
Repair iteration 1 reached 2,374 violations (-72% from iter0);
a VM restart killed iteration 2 at 60% (2,172) and DRT was
resumed from OpenROAD.DetailedRouting (replays from iter0).
Pushed to GitHub vishnuuin-eng/smart-meter-soc commit 0f24003
(before the no-push-until-morning cadence change arrived).
