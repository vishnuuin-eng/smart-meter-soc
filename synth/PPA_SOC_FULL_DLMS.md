# PPA — soc_full after DLMS step (milestone 5y, 2026-12-18)

GF180MCU synthesis (yosys + dfflibmap + abc, gf180mcu_fd_sc_mcu7t5v0
tt 25C 1.80V liberty; memories blackbox macros). Script:
synth/synth_soc_full_dlms.sh; logs soc_full_dlms_gf180.log,
soc_full_dlms_generic.log. RTL changes since 5u: 8 KB ROM decode
(pc[12:2], SRAM alias window) + C.ADDI16SP immediate fix +
mstatus readback bit fix. DLMS itself is firmware.

| Block | Cells | Area (mm2) |
|---|---|---|
| soc_full (5y, DLMS fw) | 31,469 | 0.862 |
| soc_full (5u, +relay) | 31,511 | 0.860 |

Logic PPA unchanged (-42 cells, +0.002 mm2 — synthesis noise from
the decode/CPU fixes). The real area delta is the ROM macro:
4 KB -> 8 KB, roughly +0.03-0.06 mm2 estimated at GF180 (macro
not in synthesis; SRAM/ROM macro step still pending). Firmware
text 4,364 B of 8 KB (53%); bss 543 B of 4 KB SRAM.

Power: no new always-on logic. CPU wakes per UART byte (ISR
enqueue) and per HDLC frame (parser + TX from main loop), WFI
otherwise; metrology window ISR ~15k cycles at 10 MHz (1.5 ms
per 2 s window, 0.08% duty) including software 64/32 divisions.
No dynamic power estimate yet (no STA/PnR).
