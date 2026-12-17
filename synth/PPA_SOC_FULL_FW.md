# PPA — soc_full with gcc firmware boot (milestone 5g, 2026-12-17)

Step: first gcc-compiled rv32imc firmware booted on cpu_rv32imc.
fw/boot.S (_start: sp=SRAM top, .data copy, .bss zero, mtvec) +
fw/main.c (DLMS window ISR on mip[16], WFI main loop, SRAM mailbox
@0x1000) + fw/dlms_model.c (fixed-point energy) + fw/lib.c.
Built with riscv64-unknown-elf-gcc -march=rv32imc_zicsr -mabi=ilp32
-Os -nostdlib, linked by fw/soc_fw.ld (ROM 0x0-0xFFF, SRAM
0x1000-0x1FFF, 64 B mailbox reserved at SRAM base).

## Firmware footprint (ROM PPA)
- .text (code+rodata+libgcc __divdi3): 2,572 B of the 4 KB imem ROM
  (62.5%); .data load image 0 B; .bss 153 B (incl. 64 B mailbox hole).
- No soft-float: energy accumulation converted from double to
  fixed point (dlms_model.c: (sum>>8)*57960 accumulated in
  1e-2 kWh * 2^56 units, remainder carried across windows). The old
  double formula also missed the 1/N sample normalisation — fixed.
  This removes ~2-4 KB of soft-float libgcc from ROM and slow
  float paths from the ISR; remaining libgcc use is __divdi3
  (q_sum/q_count normalisation) only.
- ISR cost at window rate (2 s): negligible vs the 38.4 kHz DSP
  burst; main loop sleeps in WFI (cpu_sleeping=1) between windows.

## Verification (tb/tb_soc_fw.v, WINDOW=12800)
- SOC_FW TEST PASS: firmware boots, window 1 dropped (HPF settling),
  window 2 processed: P_CAL=23,044,588,601,665 (>0, PF0.8 lag),
  Q_COUNT=12800 (steady state), p_acc == (P_CAL>>8)*57960 exactly,
  active_import == p_acc>>56, export/tamper 0, CPU back in WFI.
- Regressions PASS: tb_soc_top, tb_soc_full, tb_soc_irq, tb_cpu_c,
  tb_cpu_m (all bit-identical behaviour).
- Hardware fix in soc_top: STATUS write now clears done/first only;
  FLAGS.valid is cleared by the next window_done (firmware clears
  STATUS before spinning on valid — previously the clear killed
  valid and the skeleton ISR flow could hang).

## Logic PPA (GF180MCU mcu7t5v0 tt 1.80 V, yosys synth_soc_full_imc.sh)
- soc_full: 27,085 cells / 0.730 mm2 cell area (5f: 27,025 / 0.730 —
  +60 cells from the soc_top STATUS/FLAGS fix; firmware is ROM
  macro content, no logic change).
- Generic yosys: 35,355 cells.
- Metrology needs only 38.4 kHz active clock; CPU bursts at window
  rate then WFI-sleeps. Power estimate still pending post-PnR STA
  (no OpenROAD in VM); die ~1.1-1.3 mm2 at 55-65% utilisation with
  4 KB ROM + 4 KB SRAM macros (est).

## Limits / next
- No STA/PnR yet (no OpenROAD in VM). Placeholder AFE calibration
  constants in dlms_model.c (off ~sqrt(2) in V) until the analog
  AFE design lands. DLMS transport (HDLC/UART), RTC, LCD, relay,
  load profile, tariffs still TODO in fw/main.c.
- Next: OTA design + ngspice AC sim; SC integrator/comparator/
  bandgap; RTC/UART/SPI/LCD/relay peripherals; PnR when a flow
  is available.
