# CP004 stream FW — FW-01/FW-02, stack/RAM gate, metrology

Resume CP003 69e7c65 (fw 14,736 B, reserve 1,648 B).
**Result: CONDITIONAL_PASS.** Both reopened defects fixed
failing-first, stack gate closed with 212 B margin in the
existing SRAM, resident image 14,718 B (reserve 1,666 B,
10.2%, linker ASSERT intact), HPF step-wrap + DC deadband
fixed in RTL. Conditions are the honest prototype limits
below (CRC-only overlay/record auth, no flash model in sim,
hardware NOR unverified, creep threshold unconfirmed).
No git push (parent consolidates). adc/, pnr/ untouched;
one RTL file touched (metrology_v4.v HPF, essential — the
defect is sample-path, firmware cannot see samples).

## Verdicts per item

| Item | Verdict |
|---|---|
| FW-01 false cal validity (D-15 reopened) | CONDITIONAL_PASS |
| FW-02 silent energy rollback | CONDITIONAL_PASS |
| Stack/RAM mandatory gate (was 784 vs 732) | PASS (static) / CONDITIONAL (sim coverage) |
| 10% imem reserve | PASS 14,718 ≤ 14,745 B |
| HPF step-wrap D-22 / deadband D-23 | PASS |
| Metrology physical qualification | PASS, creep-Q CONDITIONAL |
| Creep/no-load thresholds, standard limits | BLOCKED (unchanged, not invented) |
| Authenticated overlay/record (D-20) | BLOCKED (unchanged; surface now 13 images) |
| Power-fail save trigger (D-24) | BLOCKED (unchanged) |

## Failing-first evidence

`cp004_prefix_test.c` vs CP003 code: **7 defects reproduced**
(`evidence_prefix_defects.log`): uncalibrated save loads
cal_valid=1; invalid cal byte 0x5A loads cal_valid=1;
read-fail newest loads older with clean success; corrupt
newest same; seq wrap picks old record; save under read
failure erases newest sector; save with all reads failing
programs over the existing record (reload = defaults).
HPF tb vs CP003 RTL: **4 failures** (`evidence_hpf_prefix.log`):
+DC residual +15 codes, step −FS→+FS output −80 (sign flip),
+FS→−FS output +1. Stack baseline (`evidence_stack_paths_
baseline.log`): CP003's 784 B understated the gate — true
worst was DLMS decipher chain 1,056 B + IRQ 160 = **1,216 B
vs 732 B space (over by 484 B)**, and state-save chain was
832 B (ms_block_valid frame missed), not 784 B.

## FW-01 — cal validity separated from energy validity

Record v2 (`fw/meter_state.c/.h`): cal byte 0xA5 only in a
record written by `ms_provision_cal()` (explicit API + magic
argument) or a periodic save of a state loaded from such a
record. 0x00 = uncalibrated; any other byte, a v1 CP003
record, or out-of-range gain/phase/creep rejects the
**calibration portion only** — energy restores, gain/phase/
creep default, `cal_valid=false`, `MS_F_CAL_UNPROVEN` flagged.
Periodic `ms_save` can never activate cal: RAM cal claim with
no provisioned flash record is written uncalibrated, RAM claim
cleared, `MS_F_CAL_REFUSED`. Gain/phase setters clear
`cal_valid` (changed cal needs re-provisioning). Uncalibrated
records store defined defaults, not unprovisioned tweaks.
Diagnostic exposure: `o->ms_status`, mailbox word 32
(status | cal_valid<<8, 0xFF = no flash/overlay), DLMS
manufacturer diagnostic 1.0.96.5.0.255 (cal_valid |
ms_status<<8; not an IS 15959 claim, host-tested).
**Prototype auth limit, honest:** provisioning gate is an
explicit API + magic constant, CRC-16 integrity only — anyone
who can write flash or call the provision path can activate
cal (crafted-record test proves it). Production needs D-20
authenticated overlay extended to state records / OTP cal,
plus factory provisioning tooling (ms_provision_cal is the
write path; no resident caller by design).

## FW-02 — no silent rollback

`ms_load2/ms_save2` return `MS_*` status: outcome
OK/BLANK/ROLLBACK/NO_VALID/REFUSED + flags READERR/TORN/
CORRUPT/CAL_UNPROVEN/CAL_REFUSED — blank, corrupt, torn and
transport-error are distinct. Older-record recovery always
reports ROLLBACK (wrapper `ms_load` returns false), never
clean success. Save refuses to program/erase **anything** on
any log read error (flash bit-identical, hash-checked);
rollover refuses to erase the sector holding the newest
valid record; append goes after the newest seen record
(torn/corrupt slots preserved). Seq monotonic wrap-safe
((int32)(a−b)>0, wraps FFFFFFFF→1, torn/corrupt seqs never
reused; torn-seq poisoning 0xFFFFFF02 defeated by a physical
slot-position criterion). Two-phase save for the overlay
split: PREPARE (scan/decide, own slot 0x0C9800) then WRITE
(0x0C9000); either refusing leaves `state_dirty` set, status
in mailbox, retry next cadence.
Fault injection (`fw/cp004_state_test.c`, 37 checks, sanitizer):
power cut at **every** program byte 0..97 (flagged rollback
or clean, recovery save always works), read-fail newest/
blank-sector/all, erase fail, partial erase (residue flagged),
corrupt/torn/blank/transport distinct, seq wrap through real
saves, 130 saves / 3 sector transitions with cal preserved,
page-crossing slots (2,5,10,13,18,21,26,29,34,37 — 96 B
records crossing 256 B pages; `spi_flash.c` splits program
at page edges, commit byte separate final program, write
readback-verified — code-inspected + modelled, **hardware
unverified**). Partition separation asserted in test:
profile 0x040000–0x0C0000, sec 0x0C0000–0x0C4000, overlay
0x0C4000–0x0CA000, meter-state 0x0CA000–0x0CC000, SEC overlay
0x0CC000, event/billing above 0x0CD000 (reserved).
Wear (corrected vs CP003): save ≤120 s dirty → sector erase
every 2.8 h per sector → 32 yr @100k-cycle NOR, 3.2 yr
@10k-cycle (part endurance unverified; D-24 holdup trigger
remains the real fix for wear + 120 s loss bound).
Known safe-side cost: a permanently unreadable log sector
blocks persistence (refused, flagged) until factory
intervention — chosen over destructive guessing.

## Stack/RAM gate — PASS in existing SRAM

Baseline worst 1,216 B vs 732 B. Fixes, all SRAM-preserving:
boot_init outlined (main frame 352→64; boot chains IRQ-off),
HW-AES rk stack 176→16 B (decipher frame 288→128),
profile ring 64→48 entries (−256 B BSS; flash log 21,760
entries authoritative, ring = 24 h staging at 30 min),
drbg_rk 176→16 HW (−160 B BSS), overlay window 1024→1152 B
(+128 B, state logic), sec_persist + TRNG reseed + lcd_init
moved to overlay payloads (funds imem, below).
Final: BSS end 0x478C, stack_top 0x4B80, **space 1,012 B**,
no BSS/overlay overlap (linker ASSERT + symbols).

| Chain (disassembly frames, `stack_budget.py`) | Total | Margin |
|---|---|---|
| DLMS decipher + IRQ | 800 B | 212 B |
| DLMS blk_last4 overlay + IRQ | 752 B | 260 B |
| DLMS sec_persist overlay + IRQ | 608 B | 404 B |
| State prepare overlay + IRQ | 560 B | 452 B |
| State write overlay + IRQ | 448 B | 564 B |
| Profile flush overlay + IRQ | 416 B | 596 B |
| Boot state load (IRQ off) | 752 B | 260 B |
| Boot pf_init (IRQ off) | 592 B | 420 B |

Gate ≥128 B margin: **PASS, worst margin 212 B.** Measured
high-water (stack-paint tb_soc_fw variant): 436 B of 1,012 B
on boot+window-ISR path, SOC_FW PASS, MS_STAT=0xFF (no
flash in sim). Interrupt exercise: window IRQ in sim during
boot/main/WFI; overlay+IRQ and DLMS-crypto+IRQ are static-
chain proven only — **no flash model in tb_soc_fw**, labelled
gap. Latency: interrupts masked only for the state block
copy (µs) and WFI check; flash erase/program/scan poll with
IRQ on (prepare scan 84×96 B @1 MHz SPI ≈ 65 ms, erase
≤400 ms) — window sums latch in RTL, 2 s window, no lost
samples; UART RX FIFO 8 B + 128 B ring drains in ISR, a full
176 B frame arriving during a 400 ms erase can overrun the
ring → FCS fail → client retry (no corruption, documented
limitation). RAM expansion not needed; estimate if ever:
dmem +1 KB = 4× sram1024x8 macros = +0.622 mm² (+5.7% die),
sync-read timing unchanged, PDN/routing rework — labelled
estimate (`evidence_metrology_model.log`).

## Size ledger (pinned clang 23.1.8, ASSERT ≤14,745 B)

| Step | Image |
|---|---|
| CP003 baseline | 14,736 B |
| + ring 48, rk16, drbg_rk16 | 14,704 B |
| + boot outline, two-phase save, mailbox diag | 14,872 B (over) |
| + sec_persist to overlay | 14,828 B |
| + TRNG reseed to SEC overlay | 14,738 B |
| + DLMS diagnostic, ctx/lcd slimming | 14,712 B |
| + no-flash MS_STAT | **14,718 B, reserve 1,666 B** |

Overlay payloads (13 images, window 1152 B): DLMS 892,
BOOT 990, FLUSH 1024, AARE 648, STATE_LOAD 1116,
STATE_SAVE 602, STATE_PREPARE 1114, SEC 762, BLK_PARSE 930,
BLK_COUNT 922, BLK_FETCH 994, BLK_LAST4 1034, BLK_ENCODE
632. Provisioning must rewrite all 13 (new base 0x4B80).

## Metrology

HPF (`rtl/metrology_v4.v`, essential RTL): 28-bit difference
+ saturation (step −FS→+FS now +131071, was −80) and
magnitude-ceil leak (DC decays to exactly 0 both signs, was
+15 codes). Generic synth 9,281→9,635 cells (+354, 3 ch);
GF180 STA not run (PnR stream). Exact integer model: gain
1.000110 / phase +0.285° @50 Hz both channels (cancels in P),
150/250 Hz gain ≤1.000122, old spurious DC P 2.3e-4 W → 0.
Physical qualification (`fw/cp004_metrology_test.c`, 19
checks): PF1/PF0.5 lag+lead with phase cal, import/export
transitions exact, 47.5/52.5 Hz Q correction ≤0.4% (period
quantisation), harmonics additive, 2.3 W fractional
accumulation exact, gain 1.25 P/Q consistent, Vrms/Irms/freq
objects, fault-sum saturation + remainder invariant,
int64 register past uint32 presentation wrap (42.95 GWh).
36M-window accumulator regression preserved (cp003_energy).
Energy scale K_Q64 rel err 0.00024% (exact fraction).
Creep: flag suppresses P; **Q still accumulates under creep**
(0.0128 ckWh in test) — reactive no-load creep is an open
spec item, threshold unconfirmed, not invented. Neutral
channel: tamper comparison only, no gain/phase cal path
(documented, unchanged). Starting-current/creep thresholds
and all standard limits remain BLOCKED on licensed texts.

## Regressions

Host: **12 suites ALL PASS, 320 ok-checks**
(`evidence_host_regressions.log`): dlms_host 59 (incl.
diagnostic GET), assoc 29, crypto 28, meter_cal 15,
overlay_dlms 27, overlay 10, pf 21, sec 32, cp003_energy 15
(36M windows), meter_state 28, cp004_state 37,
cp004_metrology 19. Sanitizers on cal/energy/state/metrology.
RTL: tb_soc_fw PASS (new hex + HPF), tb_hpf_cp004 PASS,
stack-paint PASS. On-target flash integration still
unexercised (no flash in sim) — state load/save, prepare,
sec_persist/reseed overlay paths are host-tested only.

## Files changed

Resident: `fw/main.c`, `fw/dlms_model.c/.h`, `fw/dlms_hdlc.c`
(diagnostic), `fw/dlms_crypto.c` (rk size), `fw/sec_store.h`
(drbg_rk), `fw/dlms_profile.h` (ring 48), `fw/overlay.h`,
`fw/overlay_dlms.h/.c`, `fw/soc_fw.ld`, `fw/overlay.ld`,
`fw/pack_overlay.py`, `fw/build_overlay.sh`.
State: `fw/meter_state.c/.h` (v2), `fw/overlay_state_load.c`,
`fw/overlay_state_save.c`, new `fw/overlay_state_prepare.c`,
new `fw/overlay_sec.c`. RTL: `rtl/metrology_v4.v` (HPF only).
Tests: `fw/cp004_state_test.c`, `fw/cp004_metrology_test.c`
(new), `fw/meter_state_test.c`, `fw/dlms_host_test.c` oracles.
Regenerated: `fw/soc_fw.elf/.bin`, `tb/soc_fw.hex`, 13
`fw/overlay_*.img`. Evidence in `recovery/cp004_fw/`.
