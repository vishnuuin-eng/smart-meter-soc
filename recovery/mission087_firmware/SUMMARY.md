# Mission 087 — Real partitioned ELF slot-load in RTL sim

Verdict: **PASS (RTL execution of the real M086 candidate)**.
The M086 resident (4,456 B, SHA-256 `971890a0…0b17`, unchanged [M])
+ all 15 slots were packed with mission069 `pack_image2` (TB test
key) and executed on the `soc_full8` + `boot_verify` candidate RTL
(iverilog 12.0) with a SPI NOR model. Boot-to-WFI, 6 boot slot
loads, post-boot FRAME/ASSOC loads over real UART, IRQ-during-load
coincidence, and 4 fail-closed guards all behave as designed.
Isolated `mission087_firmware/` only: production `fw/` untouched
(`soc_fw.bin` 14,718 B, SHA-256 `03362eb7…d17e` re-verified [M]),
no push, production HOLD unchanged.
Labels: [M] measured in sim, [E] estimate, [U] unverified.

## Setup [M]
- iverilog was not installed and apt was locked by a system replay;
  extracted the cached `iverilog_12.0-2build2_amd64.deb` to
  `/tmp/ivl` and ran it with `-B/-M` (`scripts/run087.sh`). Same
  version as Mission 069.
- RTL: `mission069_rtlfw/rtl/{soc_full8,soc_mem8,boot_verify}.v` +
  `mission079_exec_verified/rtl/exec_window_guard.v` + production
  `rtl/{soc_mem,cpu_rv32imc,soc_top,metrology_v4,meter_post_serial,
  cic_decimator,droop_comp,rtc,uart,spi,lcd,relay,aes128,trng,
  ro_entropy}.v`, behavioural imem (no `GF180_SRAM_MACRO`).
- Flash image (`scripts/make_flash087.py`): resident A seq2 @0,
  B seq1 @0x20000, slots 1–15 @0xD0000+0x1000·n, rest erased.
  NOR model (`tb/tb_m087.v`): 03 read / 9F JEDEC EF4018 / 05 RDSR
  (WIP=0) / 06 WREN / 02 PP (AND) / 20 SE. Mailbox pre-filled with
  `0xDEAD0000+i` sentinels so FW writes are distinguishable.
- First TB flash model had an addr-shift bug (boot MAC retries,
  >1M cycles, no boot); fixed to m069-style shift register. TB bug,
  not RTL/FW. (Also: `soc_mem.v` `$readmemh tb/soc_test.hex`
  ERROR line is the production dmem preload, absent here, harmless.)

## Mode 0 — boot [M] `evidence/mode0_boot.log`
Resident MAC-verified and booted from slot A; overlay loads in
order **9 BOOT @255,724 → 5 PF @289,348 → 6 STATE @689,192 →
4 SEC @1,769,752 → 3 SET/LCD @1,927,243 → 9 BOOT/IRQ @1,984,010**
cycles; WFI at **2,016,174 cycles = 201.6 ms @10 MHz**, pc=0xa80,
no fault/halt, pc_max=0x1e52 (overlay window executed).
Mailbox: PF_STAT=1, PF_COUNT=0 (blank profile flash initialised,
2 PP + 1 SE), SEC_STAT=2 (unprovisioned, fail-closed),
SEC_TX_IC=0, SEC_RX_IC=0xFFFFFFFF, MS_STAT=1 (no state record),
TRNG_STAT sentinel (reseed correctly skipped, sec not ready),
metering mailbox sentinels untouched (no window yet), JEDEC ×1,
229 flash reads. Long STATE/PF execution is bounded SPI scans
(ms_scan erased-record check disassembled at pc 0x169e), not a hang.
Boot latency is dominated by assist MAC streaming + PF/STATE
flash scans; DLMS deadline impact still [U] (no deadline in-tree).

## Mode 1 — IRQ during load + ISR coincidence [M]
`evidence/mode1_irqload.log`. UART+relay IRQ forced during the
first overlay load (cycle 255,724) and held through IRQ enable at
end of boot_init (IRQs are off during boot loads by design, so the
pendings trap only once enabled — 5,315 re-traps while the TB
force is held, an artefact of the level force). Checks PASS:
UART and relay ISR branches ran (MB_UART_COUNT=0, MB_RELAY_STAT=0
written over sentinels), **window path did not run** (MB_MAGIC /
MB_SEQ sentinels intact — the M086 guard works in RTL), back to
WFI after release, and a subsequent single window IRQ was
discarded as first-window (returned to WFI, no FLAGS.valid spin,
magic still untouched) — i.e. the coincidence did **not** consume
the first-window discard, the exact M086 defect, now falsified
in RTL for the candidate. Production `fw/main.c` still has the
defect (not changed here; owner-visible from M086).

## Mode 2 — post-boot slot loads over real UART [M]
`evidence/mode2_uart.log`. SNRM at 9600 8N1 → FRAME slot 15 load
@2,110,184, UA response `7e a0 07 21 03 73 01 40 7e`. AARQ
no-auth (host_compare frame) → ASSOC slot 2 load @2,889,417 →
FRAME slot 15 reload @3,024,640, 36 B AARE TX
(`…61 17 a1 09 06 07 60 85 74 05 08 01 01 a2 03 02 01 01 a3 05
a1 03 02 01 0e…`, truncated in log at TB wait end), MB_UART_COUNT
=54 = 9+45 bytes, 54 UART traps, back to WFI, no fault. Note
assoc was accepted no-auth in sim despite SEC_STAT=2 — same as
host regression behaviour; whether that matches the intended
fail-closed assoc policy is a FW policy question, not changed
here [U — flag for owner review].

## Guards (mode 3) [M]
- `guard_corrupt_pf.log`: PF slot MAC corrupt → load rejected
  (118.5k cycles streaming to tag check), PF_STAT=3, remaining
  slots (STATE/SEC/SET/BOOT) still load, WFI @1,734,804, no fault.
- `guard_wrongabi_pf.log`: PF abi=2 → rejected in 710 cycles
  (header check), PF_STAT=3, WFI @1,617,014, no fault.
- `guard_fallback.log`: resident A MAC corrupt → B boots
  (boot_slot=1, first overlay @493,126 vs 255,724), identical
  mailbox to mode 0, WFI @2,253,576.
- `guard_bothbad.log`: both residents corrupt → boot_fail,
  cpu_fault=1, pc held 0, mailbox all sentinels, 0 loads
  @1,438,097. (TB prints FAIL because its generic check expects
  fault=0; the observed behaviour is the expected fail-closed.)

## Still unverified [U]
Slots not yet executed in RTL: GET/PROFILE/CRYPTO/SET-APDU/
BLK_*/STATE-save/PF-append paths (only BOOT/PF-init/STATE-load/
SEC-init/SET-LCD/FRAME/ASSOC ran); provisioned-sec boot + TRNG
reseed (RO zero-delay spin, needs raw_bit drive); metrology
window with real samples; GF180 SRAM macro timing
(`GF180_SRAM_MACRO` clash TB is separate); OTP key root /
anti-rollback (test key, integrity-only, unchanged FAIL);
DLMS deadline vs 201.6 ms boot / ~11–16 ms slot loads [E from
cycle counts]; assoc no-auth policy question above.

## Files
`tb/tb_m087.v` (+`aarq_frame.vh`), `scripts/make_flash087.py`,
`scripts/run087.sh`, `scripts/ivl_env.sh`, `evidence/*.log`
(7 runs), `build/flash_*.hex` + `tb_m087.vvp` (regenerable).
Reproduce: `bash scripts/run087.sh <0|1|2|3> build/flash_<v>.hex
evidence/<log>` (needs /tmp/ivl extraction, see run087.sh).
Wall time ~5–10 min/run here (CPU-shared); cycle counts above
are the portable numbers.
