# M3.1 Firmware memory audit (2026-12-20, audit only — no design files changed)

## Measured state (fw/soc_fw.elf, 5bf, clang rv32imc -Oz -flto, HW-AES)

Host tools used: `/usr/bin/size|nm|objdump|readelf` (generic binutils
read the RISC-V ELF fine). No `riscv64-unknown-elf-*` tools and no
riscv gcc on the VM (`which` checked); clang 23.1.8 present.

| Region | Bytes | Notes |
|---|---|---|
| `.text` (code+rodata) | **16,182** | 0x3f36; imem 16,384 → **202 B spare (1.2%)** |
| `.data` | 0 | load image inside .text accounting already |
| `.mailbox` | 128 | dmem 0x4000–0x407F (NOLOAD) |
| `.bss` | 2,092 | 0x4080–0x48AB |
| Stack | **852** | 0x48AC–0x4BFF, top 0x4C00; linker ASSERT ≥512 B |
| Overlay window | 1,024 | dmem top 0x4C00–0x4FFF |
| dmem total | 4,096 | 128+2,092+852+1,024 — fully allocated, zero slack |

`size` reports text 16,310 (= .text 16,182 + mailbox 128), data 0,
bss 2,092. Symbol sizes sum to 16,000 of 16,182 .text bytes; the
182 B remainder is rodata/alignment/boot code without sized symbols.

## Largest functions (nm -S, bytes)

main 4,326 (27% of .text) · metrology_window_isr 1,598 ·
get_one 1,256 · process_get 734 · blk_next_match 552 · blk_parse 548 ·
dlms_decipher 358 · datetime_bound 340 · encode_entry 320 ·
blk_datablock 318 · ic_append 292 · capture_col 264 · dlms_cipher 258 ·
build2 238 · gcm_ctr 222 · gcm_tag 220 · desc_len 200 · ghash_mul 200 ·
overlay_run 200 · read_prov 182 · dlms_aes128_encrypt 174 ·
sec_rng 170 · read_header 154 · blk_scan_init 152 · isqrt64 152.
Top 5 = 8,466 B (52%); top 10 = 10,752 B (66%).

Largest bss: g_profile 1,040 (50% of bss) · g_hdlc 336 · g_sec 324 ·
g_rx_ring 128 · g_dlms 96 · g_ovl_ctx 64. Bss growth directly eats the
852 B stack; stack high-water mark is **not measured** anywhere —
instrument before adding bss (ASSERT only guarantees ≥512 B exists).

## Overlay slots (all 2 KB flash slots, 16 B header + ≤1,024 B payload)

| Slot | Flash | Payload | Free | Contents |
|---|---|---|---|---|
| DLMS | 0x0C4000 | 984 | 40 | SET + TRNG collect + LCD draw |
| BOOT | 0x0C4800 | 990 | 34 | pf_init |
| FLUSH | 0x0C5000 | **1,024** | **0** | pf_append — any growth needs a split |
| AARE | 0x0C5800 | 648 | 376 | build_aare |

Sectors 0x0C4000–0x0C6000 fully allocated; event/billing logs already
pushed above 0x0C6000. New overlay code needs new sectors (flash map
change) and factory provisioning of every image; overlay integrity is
CRC32 only, code runs privileged (documented production decision).
Degradation without images is fail-closed per path (SET temp-failure,
AARE dropped, pf_append deferred, pf_init not-ready) — metering/GET
never depend on overlay. That property must be preserved by any move.

## gcc overflow issue

gcc build overflows imem by **736 B** at 5bf (≈17,120 B, +5.8% vs
clang 16,182; was ~770 B at 5bc). riscv gcc is not installed, so this
is the last measured value, not re-verified today. `fw/build_soc_fw.sh`
still defaults `CC=riscv64-unknown-elf-gcc` — the measured/shipping
build is clang via override, which is a reproducibility trap: a clean
checkout following the script fails to link. Decision needed
(standardise on clang + pin version, or fund gcc parity ≈ +736 B).
Note clang version drift is also a size risk at 202 B spare; pin and
record the exact toolchain in the build log.

## Path to 10% reserve — need to free 1,436 B

Target: spare ≥1,638 B (10% of 16,384) ⇒ image ≤14,746 B ⇒ **free
≥1,436 B** from 16,182. Quantified options (sizes measured above;
trampoline/hook cost ≈70–200 B per moved cluster based on
set_hook 124 B / aare_hook 72 B / overlay_run 200 B already resident):

| # | Option | Gross B | Net est. | Risk / cost |
|---|---|---|---|---|
| A | Move block-transfer cluster (blk_next_match 552 + blk_parse 548 + blk_datablock 318 + blk_scan_init 152) to 2 new overlay slots | 1,570 | ~1,370–1,450 | Block GET is rare/slow already (seconds, 5bf); needs state via ctx, split across 1 KB windows, new flash sectors. Alone ≈ target, margin thin. |
| B | Move DLMS crypto cluster (decipher 358 + cipher 258 + gcm_ctr 222 + gcm_tag 220 + ghash_mul 200 + suite0_iv_aad 82) | 1,340 | ~1,150–1,250 | Security-sensitive code under CRC-only overlay — needs signature decision first; glo path latency per frame. Not recommended before integrity upgrade. |
| C | Split main (4,326): move init-only / LCD / relay / calibration UI paths to overlay | unknown, est. 800–1,500 | — | Requires source-level split audit; main is the single biggest lever but unquantified until profiled by basic-block/section. Do this measurement first. |
| D | Move datetime_bound 340 + encode_entry 320 + capture_col 264 + desc_len 200 | 1,124 | ~950–1,050 | encode/capture are on profile-GET path; selective-access latency. Insufficient alone. |
| E | A + D-partial or A + C-partial | — | ≥1,600 | Recommended combination: A plus smallest C slice, keeps crypto resident. |
| F | Compiler: already -Oz -flto -fno-jump-tables, outlining on (12 OUTLINED_FUNCTIONs). Try -Oz + machine-outliner tuning, `-fmerge-all-constants`, section alignment audit | est. 0–200 | — | Cheap to test, unlikely to close 1,436 alone. Measure, don't assume. |
| G | Grow imem 16→20 KB (+4 SRAM macros ≈ +0.62 mm², SRAM 3.109→3.73 mm²) | +4,096 spare | — | Die is 3.3×3.3 with DRT tail at density ~47%; +0.62 mm² breaks floorplan/PPA. Last resort, owner decision. 32 KB (+2.49 mm²) not viable. |
| H | Shrink overlay window / bss to grow stack | 0 imem | — | Does not help imem reserve; bss g_profile 1,040 could move to flash-backed ring but frees RAM, not ROM. |

**Recommendation:** C-measurement (split-main audit) → A (block cluster
to overlay) → re-measure; expect ≈1,400–1,600 B freed, meeting 10%
without touching crypto or die size. Event log (still queued) must be
born in overlay, not imem, or it consumes the reserve immediately.
Add a linker ASSERT for the 10% reserve once reached so regressions
fail at link time, and fix FLUSH slot zero-margin before pf_append
changes.
