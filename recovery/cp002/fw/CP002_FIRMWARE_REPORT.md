# CP002-06 Firmware — toolchain pin + block-transfer overlay relocation

Date 2026-12-20. Workstream D of RECOVERY Checkpoint002, from
Checkpoint001 M3.1. **Result: PASS — 10% imem reserve restored with
margin, all host regressions pass, crypto/realtime resident.**
No git push (parent consolidates).

## Headline numbers

| | Before (5bf) | After (CP002-06) | Target |
|---|---|---|---|
| imem image | 16,182 B | **14,462 B** | ≤14,745 B |
| Reserve | 202 B (1.2%) | **1,922 B (11.7%)** | ≥1,639 B |
| Reduction | — | **1,720 B** | ≥1,437 B |
| .bss | 2,092 B | 2,180 B (+88) | — |
| Stack below overlay window | 852 B | 764 B | ASSERT ≥512 B ✓ |
| Die / SRAM / imem size | 3.3×3.3 / unchanged | unchanged | no increase ✓ |

Evidence: `evidence_baseline.log`, `evidence_final_build.log`,
`evidence_host_regressions.log`, `evidence_dlms_host_test.log`,
`evidence_latency_estimate.log` (this directory).

## 1. Toolchain pin / build-script fix

- Qualified toolchain: **Clang 23.1.8 + LLD 23.1.8** (Ubuntu
  llvm-23, `/usr/lib/llvm-23/bin`), present on the VM;
  `riscv64-unknown-elf-gcc` is **not installed** (checked).
- Before any edit, clang with the script's flags/defines
  reproduced the 5bf image **byte-identically** (16,182 B, sha256
  match) — that is the qualification evidence.
- `fw/build_soc_fw.sh`: default CC `riscv64-unknown-elf-gcc` →
  `clang --target=riscv32 -fuse-ld=lld`, OBJCOPY/SIZE →
  llvm-objcopy/llvm-size (with `/usr/lib/llvm-23/bin` fallback),
  `-lgcc` dropped (not needed; verified by the identical rebuild),
  exact-version check `23.1.8` with `ALLOW_TOOLCHAIN_DRIFT=1`
  override + re-qualify warning, reserve printed at build end.
  Sources, defines (`DLMS_CRYPTO_HW_AES`, `PF_INIT_IN_OVERLAY`,
  `PF_APPEND_IN_OVERLAY`), flags and hex generation otherwise
  preserved. `fw/build_overlay.sh` got the same version pin.
- gcc parity remains unfunded (+736 B overflow at 5bf, M3.1);
  standardising on clang is now the recorded decision in-script.
- `fw/soc_fw.ld`: added link-time ASSERT image ≤14,745 B so the
  reserve cannot silently regress (M3.1 recommendation).

## 2. Audit (main + largest sections/functions)

Baseline `.text` 16,182 B, `.bss` 2,092 B, mailbox 128 B, overlay
window 1,024 B, stack 852 B (M3.1, re-measured identical).
Largest: main 4,326 · metrology_window_isr 1,598 · get_one 1,256 ·
process_get 734 · blk_next_match 552 · blk_parse 548 ·
dlms_decipher 358 · datetime_bound 340 · encode_entry 320 ·
blk_datablock 318 · capture_col 264 · dlms_cipher 258 (nm -S,
`evidence_baseline.log`). Block cluster ≈2,600 B of distinct
symbols plus inlined wrappers — the M3.1 option-A lever, taken.
Crypto cluster (option B) deliberately **not** moved: CRC-only
privileged overlay is prototype-grade (see §5), and the ISR /
metrology / realtime paths stay resident.

After: main 4,374 (+48 hook install), ISR 1,598 unchanged,
get_one 1,294, process_get 836, resident block orchestration
blk_parse 328 + blk_datablock 312 + blk_hook 154 + blk_op 68 +
blk_esize 48. capture_col/encode_entry/datetime_bound/
blk_next_match/blk_scan_init no longer in imem (nm-verified).

## 3. Block-transfer overlay relocation (implemented)

The cluster does not fit one 1 KB window in any single phase
(measured prototypes: whole GET-normal 3,070 B, parse 1,174 B,
first-block 1,640 B), so it is split into phases, each a slot,
state in `dlms_hdlc_t.blk_*` + a 4-entry bss staging batch:

| Slot | Flash | Payload | Margin | Phase |
|---|---|---|---|---|
| BLK_PARSE | 0x0C6000 | 930 B | 94 | range_descriptor parse |
| BLK_COUNT | 0x0C6800 | 906 B | 118 | exact entry count + rescan |
| BLK_FETCH | 0x0C7000 | 980 B | 44 | scan-init / fetch ≤4 entries |
| BLK_LAST4 | 0x0C7800 | 1,018 B | **6** | plain with-list newest-4 scan |
| BLK_ENCODE | 0x0C8000 | 632 B | 392 | datablock header / entry encode |

Single source `fw/dlms_block.c` (moved verbatim: capture_col,
encode_entry, datetime_bound, put_axdr_len, blk_scan_init,
blk_next_match, static put_u32 copy) + phase wrappers; payloads
`fw/overlay_blk_*.c` include it, gc-sections keep one phase each
(existing AARE/FLUSH pattern). Resident `fw/dlms_hdlc.c` keeps
orchestration: descriptor defaults + entry-selector parse,
block-fill arithmetic, error mapping, blk_remaining/blk_next_no.
`main.c` blk_hook trampoline loads the slot per phase (kinds
6–12 in overlay_ctx). Host tests install `dlms_blk_hook_direct`.

Semantics preserved (dlms_host_test is the oracle, §4): normal vs
datablock choice, exact-count array header, wrong-number 19 /
no-transfer 16, new-GET abandons, selective range/entry, with-list
truncation (plain newest-4, selective oldest-first), flash + SRAM
sources, glo-GET sharing process_get (cap 128 path unchanged in
structure; not separately host-tested — pre-existing 5bf gap).
Two deliberate tightenings, documented in code: normal-response
encode is bounded by the counted total (a mid-response capture
cannot extend the array past its header), and overlay-unavailable
degradation (below).

Degradation (fail-closed, metering/other GET unaffected):
profile-buffer GET-normal and with-list answer temporary-failure
(2) if a needed image is missing/CRC-bad; GET-next/mid-block
phase failure drops the response and aborts the transfer.
Range-descriptor internal malformation with BLK_PARSE absent
answers temporary-failure instead of 250/4 (resident header checks
still answer 250 first).

Flash map: existing regions unmoved (boot, profile log
0x040000, sec_store 0x0C0000, overlay 0x0C4000–0x0C6000).
New slots occupy 0x0C6000–0x0C8800 (0x0C8800 reserved for the
future event-log overlay — event log must be born in overlay);
event/billing logs move above 0x0C9000 (comments updated in
overlay.h/profile_flash.h/sec_store.h). Factory provisioning must
now write **nine** images. Calibration persistence, sec_store,
profile-flash format and fault recovery are untouched.

Latency (estimate, not hardware-measured;
`evidence_latency_estimate.log`): one overlay load ≈7–13 ms
(SPI 1 MHz read + bitwise CRC32 at 16 MHz CPU). Typical datablock
+2 loads ≈18–26 ms; worst energy-only block (20 entries)
+10 loads ≈90–130 ms, vs 183 ms frame TX at 9600 baud and the
pre-existing seconds-scale first-block flash scan. ISR never
loads overlay. Measurement method for hardware is in the log.

Memory: bss +88 B (staging 64 + hook pointers 8 + ctx fields 16),
stack 852→764 B. Stack high-water is still unmeasured (M3.1
warning stands); linker ASSERT ≥512 B passes. No SRAM/imem
increase, no RTL change, PPA unchanged (die 3.3×3.3 mm, logic
~1.03 mm², AFE 4.77 mW tt). Dual reporting unchanged: R-EN
~0.40% worst vs proposed 0.5%, R-SNDR still FAIL as-built — no
spec changed by this workstream.

## 4. Regressions

All 8 host firmware suites PASS, zero build warnings
(`evidence_host_regressions.log`): dlms_host (58 checks, incl.
5 new CP002: energy-only 20-entry block streamed in order;
no-overlay temporary-failure plain/range/with-list),
dlms_assoc, dlms_crypto, meter_cal, overlay_dlms, overlay,
profile_flash, sec_store. Main + all 9 overlay payloads build
with the pinned toolchain; `tb/soc_fw.hex` regenerated
(14,462 B image). Pre-existing hex padding quirk preserved
(image not multiple of 4 → 4,095-word hex, same as baseline).

Not run: tb_soc_fw RTL sim — no iverilog/verilator on the VM
(checked; same blocker as 5bf/M0). Boot path in sim never enters
overlay (no flash), but main.c blk_hook install is new imem code:
rerun tb_soc_fw when a simulator is restored. glo-GET block
transfer not separately host-tested (pre-existing gap).

## 5. Overlay security

CRC32-only privileged overlay is **prototype-grade** — corruption
detection only, now across 9 images. Authenticated design
(Ed25519/ECDSA header v2, slot/model binding, anti-rollback via
sec_store, boot-image sequencing) and verification plan:
`AUTHENTICATED_OVERLAY_DESIGN.md`. No production provisioning
should be treated as trusted until it lands; verify-code size must
come from the reserve without breaking the 10% floor.

## 6. Every edit

New: `fw/dlms_block.h`, `fw/dlms_block.c`,
`fw/overlay_blk_parse.c`, `fw/overlay_blk_count.c`,
`fw/overlay_blk_fetch.c`, `fw/overlay_blk_last4.c`,
`fw/overlay_blk_encode.c`, generated `fw/overlay_blk_*.img`.
Edited: `fw/build_soc_fw.sh` (clang pin), `fw/build_overlay.sh`
(pin + 5 slots), `fw/soc_fw.ld` (reserve ASSERT),
`fw/dlms_hdlc.c` (cluster out, orchestration in),
`fw/dlms_hdlc.h` (blk_hook + staging), `fw/overlay.h` (slots/map),
`fw/overlay_dlms.h` (kinds 6–12, ctx fields, entry decls),
`fw/main.c` (blk_hook trampoline + install),
`fw/profile_flash.h`/`fw/sec_store.h` (event-log base comment),
`fw/dlms_host_test.c` (direct hook, build line, 5 checks),
`fw/dlms_assoc_test.c` (direct hook, build line),
regenerated `fw/soc_fw.elf/.bin`, `tb/soc_fw.hex`, existing
overlay `.img` rebuilt identical payloads (984/990/1024/648 B).
Nothing else touched; no git push.

## 7. Blocked / open

- tb_soc_fw rerun blocked on simulator restore (M0 apt layer).
- BLK_LAST4 margin 6 B: any growth needs a split (e.g. scan-init
  via resident pointer) — linker ASSERT will catch it.
- FLUSH slot still 1024/1024 B (pre-existing).
- Stack high-water unmeasured; instrument before bss growth.
- Authenticated overlay + boot authentication: design only,
  owner decisions listed in the design doc.
- Factory provisioning update for 9 images; event log born in
  overlay at 0x0C8800 when queued.
