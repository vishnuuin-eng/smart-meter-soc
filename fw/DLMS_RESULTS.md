# DLMS hardening (milestone 5y, 2026-12-18)

HDLC transport + xDLMS GET service over the UART comms port, plus
three measured bug fixes found on the way. PPA first: bitwise CRC
(no table), no const tables (ROM is not data-readable), no libgcc
64-bit division, parser in main loop (ISR only enqueues bytes).

## What was built

- `fw/dlms_hdlc.c/h`: IEC 62056-46 HDLC framing (0x7E flags, format
  type 0xA, 1-byte addresses — server 1 = wire 0x03, public client
  16 = wire 0x21 — HCS/FCS CRC-16/X-25, length-field parsing so
  0x7E may appear in the information field), SNRM/DISC -> UA,
  I-frames with LLC E6 E6 00, GET-request normal (C0 01) and
  with-list (C0 03, up to 8 descriptors) -> GET-response (C4 01/03)
  with A-XDR data or data-access-result errors (4 object-undefined,
  9 class-inconsistent, 3 read-write-denied, 250 selective access).
- Objects (class 3 Register, attr 1 logical_name / 2 value /
  3 scaler_unit): A+/A-/R+/R- energy 1.0.{1,2,3,4}.8.0.255 (uint32,
  1e-2 kWh; scaler +1, unit Wh=30/varh=32), Vrms 1.0.12.7.0.255
  (alias 32.7.0; mV, scaler -3, V=35), Irms 1.0.11.7.0.255 (alias
  31.7.0; mA, scaler -3, A=33), freq 1.0.14.7.0.255 (cHz, scaler
  -2, Hz=44), clock 0.0.1.0.0.255 class 8 (12-byte date-time from
  RTC). India OBIS for V/I per IS 15959 single-phase list.
- `fw/dlms_model.c`: Vrms/Irms/freq objects now computed each
  window (integer sqrt, no soft-float); main firmware feeds UART
  RX through a 128-byte ring to the parser and transmits responses
  from the main loop; UART default is now the comms port
  (9600 8N1) — optical-port mode-E negotiation is a product
  decision still open.
- Not yet: AARQ/AARE association, SET/ACTION, selective access,
  block transfer, AES-GCM security, load-profile/tariff objects.
  Those need association/security product decisions.

## Bug fixes (measured)

1. Energy scale was -29%: V_CODES_PER_VOLT placeholder 434 used RMS
   volts where peak belongs. Correct stimulus-derived constants
   (100000 codes pk = 230 Vrms, 45000 pk = 10 Arms):
   ENERGY_K_Q64 57960 -> 81843. One 1840 W window now accumulates
   0.1022 x 1e-2 kWh (was 0.0724).
2. v2_sum/i2_sum were truncated to uint32 in firmware (window sums
   are ~6.4e13). Now uint64 end to end.
3. SRAM mailbox indices 16-20 (added 5q-5u) overran the 64 B linker
   reservation and aliased `g_dlms` in .bss — RTC/UART/relay mailbox
   writes corrupted the energy registers. Reservation now 128 B.
4. CPU C.ADDI16SP immediate field order was scrambled in
   `rtl/cpu_rv32imc.v`: `addi sp,-64` executed as -288, `+64` as
   +32, so every trap leaked 256 B of stack (invisible at the old
   test's +-16). Fixed; cpu_c test now uses +-64. Also mstatus
   readback had MIE/MPIE at bits 4/8 instead of 3/7.
5. libgcc `__divdi3/__udivdi3` (~2.4 KB ROM, and `__divdi3` reads a
   ROM table the data bus cannot see) replaced by a shift-subtract
   64/32 divider: two divisions per 2 s window do not need library
   speed. ISR cost ~15k cycles at 10 MHz = 1.5 ms per 2 s window
   (0.08% duty).

## Memory map change

Firmware is 4,364 B text — it no longer fits the 4 KB ROM beside
the rest of the firmware (DLMS stack alone 1,508 B). imem ROM
grown 4 KB -> 8 KB (`rtl/soc_mem.v`, pc[12:2]); SRAM moved to
0x2000-0x2FFF (0x1000 window aliases the same SRAM so legacy asm
test programs still work); mailbox at 0x2000. Headroom 3,828 B for
association/load-profile. ROM macro area roughly doubles (estimate
+0.03-0.06 mm2 at GF180; memories are blackbox in synthesis, SRAM
macro step still pending). Association + security + load profile
will likely need 16-32 KB flash/ROM in the product — flag for the
tapeout memory decision.

## Verification

- `fw/dlms_host_test.c` (host gcc): 18 checks PASS — SNRM->UA and
  GET-energy frames byte-exact vs independently computed Python
  CRC vectors, Vrms/scaler-unit/clock/unknown-OBIS/wrong-class/
  GET-with-list, bad-FCS and wrong-address drops, resync after
  junk, energy/Vrms/Irms/freq object values (229,997 mV /
  9,999 mA / 5,000 cHz on the 230 V/10 A stimulus).
- `tb/tb_soc_dlms.v`: real main firmware over UART pins at
  9600 8N1 — UA byte-exact, GET Vrms response header/LLC/APDU/
  value byte-checked. PASS.
- `tb/tb_soc_fw.v`: P_CAL 23,044,595,042,805, p_acc exact with new
  constant, Vrms 230,020 mV, Irms 10,000 mA, freq 5,000 cHz, CPU
  back in WFI. PASS.
- Regressions PASS: cpu_c (21 cases, +-64 addi16sp), cpu_m,
  soc_full, soc_irq, soc_top, soc_cic, rtc/uart/spi/lcd/relay unit
  + SoC (test firmwares rebuilt for the new memory map),
  adc_timing.

## PPA

- Firmware text 4,364 B (was 3,348 B at 5u; +1,016 B for HDLC/GET
  + object computation, after removing libgcc division), bss 543 B.
- Logic synthesis GF180MCU: see synth/PPA_SOC_FULL_DLMS.md.
- Power: CPU wakes per UART byte (ISR enqueue, ~100 cycles) and
  per HDLC frame; WFI between. No new always-on logic.
