# Verilator regression (milestone 5am, 2026-12-19)

User directive 2026-12-18: add Verilator simulation to the RTL
regression (lint already ran as LibreLane step 1; simulation did
not) to catch critical issues Icarus may miss. Done:
`tb/run_verilator.sh` (run from project/meter/) does

1. `verilator --lint-only -Wall` on chip_top, waivers justified
   in the script header; WIDTHTRUNC stays fatal.
2. `verilator --binary --timing` simulation of every tb/tb_*.v.

Tools reinstalled from the local apt cache after the VM restart
wiped them (Verilator 5.020, Icarus 12.0, Yosys 0.33).

## Result: ALL PASS

Lint PASS; 24 testbenches PASS under Verilator (adc_timing,
aes128, boot_loader, chip_top, cpu_c, cpu_m, lcd, relay,
reset_sync, rtc, soc_cic, soc_dlms, soc_full, soc_fw, soc_irq,
soc_lcd, soc_relay, soc_rtc, soc_spi, soc_top, soc_uart, spi,
trng, uart). 9 legacy benches are print-only (metrology, mux,
post, post_serial, small, v3, v4, robust -- values match the
recorded Icarus numbers, e.g. v3 P=50576819661200) or
plusarg-driven (cic_bits, via adc/run_cic_integration.py).
Logs: tb/verilator/regression.log + per-bench run logs.
soc_fw under Verilator: P_CAL=23,044,587,298,692, Vrms 230,020 mV,
Irms 10,000 mA, 5,000 cHz (P_CAL within 6e-8 of the Icarus-era
value; enable-phase sample offset, checks are self-consistent).

## Bugs caught (the point of the exercise)

1. tb_trng could never pass under a timing simulator -- it had
   only ever run as CXXRTL. Two bench bugs: (a) feed()+rd() held
   raw_bit constant across each 2-cycle bus read, duplicating
   every sample so von Neumann pairs were all 00/11 and
   discarded; (b) `task check(input cond)` is 1-bit, so
   `check(st & 4)` truncated to 0. Fixed with a background
   mode-selected feeder (prng/stuck/alternating) and a 32-bit
   cond. tb_trng now PASS under both Verilator and Icarus.
   RTL trng.v itself was correct (status showed startup_done +
   data_ready throughout).
2. tb_soc_top used `bit` as a task argument name -- a
   SystemVerilog keyword Verilator rejects. Renamed bitn.
3. Lint WIDTHTRUNC: CTRL readback padding slips in rtc.v
   (34-bit replicate into 32), spi.v (30), uart.v (31) -- bit
   positions were correct, padding now exact. meter_post_serial
   p_scaled_f now explicit acc_next[77:14]. metrology_v4 dptr
   6->5 bits (QDELAY=32, one flop saved). soc_mem dmem sim
   array 2048->1024 words (4 KB). All re-verified under Icarus
   (rtc/spi/uart/post_serial/trng PASS).

## PPA

No functional RTL change: logic stays ~0.966 mm2 (5al), die
2.6x2.6 mm pending the die+imem decision, STA tt +59.94/+0.27 ns
pre-route (5ac). Firmware unchanged 16,011 B text.

## Limits / next

- Print-only benches still have no self-checks; converting
  robust/v4 to checked benches is queued behind the die decision.
- Gate-level simulation still not run (needs converged DRT).
- Next: die + imem decision (Vishnuu), pad-ring PnR, DRT
  convergence, post-route STA/DRC/LVS, EM/IR+DFM.
Synced locally to repo/smart-meter-soc/ only -- NO push
(awaiting morning approval).
