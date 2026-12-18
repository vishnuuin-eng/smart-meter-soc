# GF180MCU PPA — soc_full + RTC + UART + SPI + LCD (milestone 5t, 2026-12-18)

Synthesis: yosys + gf180mcu_fd_sc_mcu7t5v0 tt liberty, memories blackbox
(same flow as 5f/5g/5q/5r/5s). Script: synth/synth_soc_full_lcd.sh.

## Totals

- soc_full (cpu_rv32imc + soc_top metrology + rtc + uart + spi + lcd):
  **30,994 cells / 0.847 mm²** cell area.
- Delta vs 5s (30,179 cells / 0.818 mm²): **+815 cells / +0.029 mm²**
  (lcd alone: 795 cells / 0.0272 mm²; remainder = cpu irq_ext widen
  6->7 bits + address decode widened to bus_addr[10:8] + synth variance).

## LCD design / PPA notes

- Role: meter display (IS 16444) — 6-8 seven-segment digits plus
  annunciators. 4 COM x 32 SEG = 128 segments; fw glass map puts one
  digit in 2 SEG columns x 4 COM (16 digits max, or 8 digits + 64
  annunciator segments via lcd_set_segment()).
- 1/4 duty, AC polarity flips every half frame (8 phases/frame):
  seg_out = pixel XOR polarity, com_out one-hot — zero net DC per
  segment over a frame (DC destroys LCD glass). Multi-level 1/3-bias
  waveforms are generated in the pad ring/analog mux from these logic
  signals; keeping the bias network out of the digital core is the
  PPA choice. Block = 128-bit framebuffer + phase counter, toggling
  at frame rate only (64 Hz default, DIV=19530 @10 MHz).
- No shadow framebuffer (128 FFs saved): firmware updates on the
  frame IRQ (mip[22]) or between value changes; tearing not visible
  at meter update rates. All-on glass test, blink (blank alternate
  2^N-frame periods) for tamper/prepaid-low alerts, frame counter.
- MMIO @0x4000_0400, irq mip[22] (cpu irq_ext 6->7 bits, both CPU
  files; soc_full decode widened bus_addr[9:8] -> [10:8]).
  fw/lcd_regs.h: lcd_init/lcd_clear/lcd_set_segment/lcd_put_digit/
  lcd_show_u32. main.c lcd_init() + 8-digit readout at 0, frame IRQ
  off (display runs CPU-free); firmware 3,248 B text (79% of 4 KB ROM).

## Bugs found en route (measured)

- Harvard .rodata trap: const digit-pattern tables in lcd_regs.h
  landed in .rodata, but the instruction ROM is not data-readable
  (loads <0x1000 return 0xDEADBEEF) — display decoded 989010 instead
  of 123456. An if-chain replacement was table-ised by gcc back into
  .rodata (lbu in disassembly, still wrong). Final: patterns packed
  as immediates (b..g 6 bits/digit in two uint32 constants, segment
  a derived). FB then exact: 00000f94/00000afd/00000d51/00000d1c.
  Rule for all future firmware: no const tables / string literals
  read as data unless copied to SRAM first.
- Frame-IRQ starvation at fast DIV: DIV=9 (80 clk/frame) re-pended
  before the ISR returned, main never resumed (irq count ran away).
  Test uses DIV=99 (800 clk/frame); real 64 Hz frame is ~156k clk,
  no issue. Frame period must exceed ISR latency — noted in test fw.

## Verification

- tb/tb_lcd.v: PASS (disabled blank, COM one-hot sequence, polarity
  flip, seg=fb^pol all 8 phases, frame_pend/irq + W1C, all-on,
  blink shift0 alternate lit/blank frames, disable freezes counter).
- tb/tb_soc_lcd.v: PASS — gcc firmware (fw/lcd_test_main.c) WFI-
  sleeps through 2 frame IRQs (mip[22]), draws 123456. via
  lcd_show_u32 + dp; TB captures a full AC frame off the pins,
  checks pol1 == ~pol0 (zero DC), pixels == FB readback, decodes
  digits back to 123456, SEG12..31 blank, CPU back in WFI.
- Regressions PASS: soc_fw (P_CAL=23,044,593,453,097; +2.1e-7 vs 5s
  from lcd_init shifting the metrology enable phase), soc_full,
  soc_irq, soc_rtc, soc_uart, soc_spi, cpu_c, cpu_m, soc_top,
  soc_cic, rtc/uart/spi/lcd units.
