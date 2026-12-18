# GF180MCU PPA — soc_full + RTC + UART (milestone 5r, 2026-12-18)

Synthesis: yosys + gf180mcu_fd_sc_mcu7t5v0 tt liberty, memories blackbox
(same flow as 5f/5g/5q). Script: synth/synth_soc_full_uart.sh.

## Totals

- soc_full (cpu_rv32imc + soc_top metrology + rtc + uart): **29,002
  cells / 0.788 mm²** cell area.
- Delta vs 5q (27,894 cells / 0.751 mm²): **+1,108 cells / +0.037 mm²**
  (uart alone: 1,017 cells / 0.0334 mm²; remainder = cpu irq_ext widen
  4->5 bits + address decode + synthesis variance).
- Per-module: cpu_rv32imc 0.3460, metrology_v4 0.2761,
  meter_post_serial 0.0755, uart 0.0334, soc_top glue 0.0318,
  rtc 0.0220, soc_full glue 0.0029 mm².

## UART design / PPA notes

- One UART, two meter roles by configuration: optical port
  IEC 62056-21 mode C (300 baud wake-up, 7E1) and comms-module port
  (8N1 up to 115200 for DLMS HDLC). A second UART instance later costs
  another ~0.033 mm² if both ports must run concurrently.
- Fractional-N baud generator (16-bit phase accumulator, 16x tick):
  exact average baud at any sysclk. Measured 9600 baud start bit
  10,410 ns vs 10,413 ns ideal at 10 MHz sysclk (<0.03%); a plain
  divider would give +3.5% error at 115200 baud / 10 MHz.
- 8-byte TX/RX FIFOs (register-based, 128 FF of the block), RX
  majority-of-3 mid-bit sampling, false-start rejection, sticky
  overrun/parity/framing/break flags, loopback self-test bit.
- NCO + counters toggle only while CTRL.en=1; disabled UART draws no
  dynamic power. At 300 baud optical idle the tick rate is 4.8 kHz.
- Bus fix (5r): CPU now exports a true bus_req strobe (S_MEM
  load/store only). The old gate (bus_be != 0) was always true —
  harmless for soc_top/rtc, fatal for the UART RX FIFO pop.

## Verification

- tb/tb_uart.v: 23 checks PASS (loopback 8N1 + IRQ, external 7E1,
  parity/framing/break stickies + W1C, false-start rejection, RX FIFO
  overrun on 9th byte with order preserved, TX frame decode, 9600
  baud accuracy).
- tb/tb_soc_uart.v: gcc firmware (fw/uart_test_main.c) WFI-sleeps,
  mip[20] ISR echoes "DLMS" -> "dlms" on the pins, mailbox count=4 —
  PASS.
- Regressions PASS: soc_fw, soc_full, soc_irq, soc_rtc, cpu_c (21),
  cpu_m (24), soc_top, soc_cic, rtc unit.
- P_CAL note: with the new main firmware (uart_init added) tb_soc_fw
  P_CAL = 23,044,591,173,767 vs 23,044,588,601,665 before (+1.1e-7).
  Proven firmware-codegen phase shift, not an RTL change: the previous
  firmware binary on the new RTL reproduces 23,044,588,601,665 exactly.
  Firmware text 2,900 B (was 2,760 B) in 4 KB ROM.
