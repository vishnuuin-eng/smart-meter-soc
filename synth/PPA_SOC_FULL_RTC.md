# GF180MCU PPA — soc_full + RTC (milestone 5q, 2026-12-18)

Synthesis: yosys + gf180mcu_fd_sc_mcu7t5v0 tt liberty, memories blackbox
(same flow as 5f/5g). Script: synth/synth_soc_full_rtc.sh.

## Totals

- soc_full (cpu_rv32imc + soc_top metrology + rtc): **27,894 cells /
  0.751 mm²** cell area.
- Delta vs 5g (27,085 cells / 0.730 mm²): **+809 cells / +0.021 mm²**
  for the complete calendar RTC (rtc alone: 792 cells / 0.0221 mm²).
- Per-module: cpu_rv32imc 0.3434, metrology_v4 0.2760, meter_post_serial
  0.0755, soc_top glue 0.0316, rtc 0.0223, soc_full glue 0.0020 mm².

## RTC power notes (design intent, pre-layout)

- Calendar counters update only on the 32.768 kHz tick (tick-gated);
  prescaler (internal mode) is a 16-bit counter at sysclk — in the real
  chip both sit in the always-on battery domain clocked from the crystal,
  so RTC standing power is crystal-oscillator class (~1 µA), not sysclk.
- External-crystal mode: 2-flop synchroniser + edge detect; no prescaler
  toggling at sysclk.
- TRIM calibration: phase accumulator, ±127 steps × 30.5 ppm = ±3877 ppm
  range (covers untrimmed 32.768 kHz crystal tolerance ±20-100 ppm with
  wide margin; factory trim at test).

## Verification

- tb/tb_rtc.v: 18 checks PASS (leap/non-leap/year rollovers, alarm,
  sec_pend W1C, TRIM +32 → 32736-tick second, ext-crystal mode).
- tb/tb_soc_rtc.v: gcc firmware sets 2026-02-28 23:59:58, alarm ISR
  snapshots 2026-03-01 00:00:01 to SRAM mailbox — PASS.
- Regressions PASS: tb_soc_fw (P_CAL bit-identical 23,044,588,601,665),
  tb_soc_full, tb_soc_irq, tb_cpu_c (21 cases), tb_cpu_m (24 cases),
  tb_soc_top, tb_soc_cic. Firmware text 2,760 B (was 2,572 B) in 4 KB ROM.
