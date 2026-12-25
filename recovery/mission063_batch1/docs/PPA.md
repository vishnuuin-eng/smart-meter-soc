# PPA — reconciled staged copy (Mission063 Batch1, 2026-12-25)

> Original synth/PPA_SOC_FULL_DLMS.md (5y, 2026-12-18) below, unchanged;
> STALE as current PPA. Current locked points: die 3.3x3.3 mm, logic
> ~1.03 mm2, 16 KB imem + SPI overlay (fw soc_fw.bin 14,718 B on disk,
> ~10.2% reserve, 27 B margin to 10% gate per SM-RECOVERY-008),
> AFE keepout ~0.33 mm2 south with per-OTA >=18.7k um2 restatement,
> AFE nominal 0.396 mm2 sum-of-midpoints (fit unproven), 3ch AFE
> 4.77 mW tt (1.71 mW one channel incl shared BG), PGA Cfb47p =
> 23.5k um2 FuseTop floor cost, passive banks sparse areas in 062
> (pgacaps 118,015 um2) NOT compact PPA. No post-route STA/PPA yet
> (routing unconverged). Competitor PPA table: partial only.


---

## Original (unchanged, for reference)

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
