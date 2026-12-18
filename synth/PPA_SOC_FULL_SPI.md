# GF180MCU PPA — soc_full + RTC + UART + SPI (milestone 5s, 2026-12-18)

Synthesis: yosys + gf180mcu_fd_sc_mcu7t5v0 tt liberty, memories blackbox
(same flow as 5f/5g/5q/5r). Script: synth/synth_soc_full_spi.sh.

## Totals

- soc_full (cpu_rv32imc + soc_top metrology + rtc + uart + spi):
  **30,179 cells / 0.818 mm²** cell area.
- Delta vs 5r (29,002 cells / 0.788 mm²): **+1,177 cells / +0.030 mm²**
  (spi alone: 755 cells / 0.0253 mm²; remainder = cpu irq_ext widen
  5->6 bits + address decode + synthesis variance).
- Per-module: cpu_rv32imc 0.3492, metrology_v4 0.2760,
  meter_post_serial 0.0755, uart 0.0335, soc_top glue 0.0316,
  spi 0.0252, rtc 0.0223, soc_full glue 0.0045 mm².

## SPI design / PPA notes

- Role: external NOR flash / FRAM for the 15-min load profile,
  event/tamper log and DLMS billing data (35-90 days, IS 15959).
  CS0 = storage, CS1..3 spare (comms module, tamper sensor).
- All four modes (CPOL/CPHA), MSB/LSB first (bit-reverse is wiring,
  engine stays MSB-first), 8-bit frames only — flash/FRAM command
  sets are byte-oriented, wider frames would cost shift area for
  nothing. SCK = fclk/(2*(DIV+1)), DIV 8-bit: 5 MHz max at the
  10 MHz board clock, ~19.5 kHz min. Firmware default 1 MHz mode 0.
- CS is firmware-asserted (cs_sel + cs_assert), not auto-per-byte:
  a page-program transaction (cmd + 24-bit addr + 256 B) must hold
  CS across the whole burst.
- 8-byte TX/RX FIFOs (register-based, 128 FF of the block, same
  style as uart.v); sticky RX/TX overrun (W1C); loopback self-test.
  Divider/shift registers toggle only while a byte is in flight;
  idle SPI draws no dynamic power.
- MISO sampled directly, no synchroniser: the slave is synchronous
  to the SCK this block generates, a 2-flop sync would only eat
  setup margin at DIV=0.
- MMIO @0x4000_0300, irq mip[21] (cpu irq_ext 5->6 bits, both CPU
  files). fw/spi_regs.h: spi_config/spi_cs/spi_xfer, pipelined
  spi_write/spi_read bursts, spi_flash_jedec_id() boot check.
  main.c spi_init() (polled, no mie[21] yet); firmware 2,944 B.

## Verification

- tb/tb_spi.v: PASS (loopback all 4 modes, external slave JEDEC
  exchange mode 0 MSB, mode 3 + LSB-first capture, SCK period
  DIV=4 measured 100 ns = 2*(DIV+1) cycles, CS select/release,
  8-byte FIFO burst order, RX overrun on 9th byte + W1C, TX
  overrun on 9th push + W1C, RX/ERR/TX-empty IRQ sources).
  One TB slave-model bug found+fixed en route (CPHA=1 MISO bit
  skip in the model, not the DUT).
- tb/tb_soc_spi.v: PASS — gcc firmware (fw/spi_test_main.c) vs
  flash-slave model: JEDEC EF4018, burst write MOSI stream exact
  (02 001000 + A0..AF), burst read 0x50..0x5F (sum 1400), no
  overruns, loopback byte 0x5A via mip[21] IRQ + WFI, 4 CS
  transactions, CPU back in WFI.
- Regressions PASS: soc_fw (P_CAL=23,044,591,173,767, identical to
  5r — spi_init did not shift the enable phase), soc_full, soc_irq,
  soc_rtc, soc_uart, cpu_c (21), cpu_m (24), soc_top, soc_cic,
  rtc + uart units.
