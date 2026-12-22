# SM-RECOVERY-008 — Firmware / Metrology / Security Audit (OFFLINE ONLY)

Date: 2026-12-23. Scope: read-only audit of actual files under
`project/meter/{fw,rtl,tb}` plus `recovery/{parallel,cp004_fw,cp006_env_security,cp007_product}`
evidence. No ngspice/EDA run, no rebuild, no git push, no shared mission
state edited. All sizes below were measured in this audit from the files
on disk (`readelf`/`nm`/`size` on the existing ELF, byte counts, hashes);
test verdicts are from preserved evidence logs, labelled as such — nothing
was re-executed, so every "PASS" from a log is *evidence-present*, not
*freshly reproduced*.

Context supplied by parent (not re-derived here): FW 14,718 B / 16 KB imem,
reserve 1,666 B; authz+audit host build 838 B fits with 828 B left
(reserve 5.1%), exclusions crypto/DLMS glue/session/NOR/RTL; cap-2
target-MCU run separate and reserved.

## Verdict summary

| # | Item | Verdict | One-line basis |
|---|---|---|---|
| 1 | Resident FW size vs 16 KB imem | **PASS** | `fw/soc_fw.bin` = 14,718 B measured; reserve 1,666 B = 10.2% |
| 2 | 10% imem reserve gate (≤14,745 B) | **PASS** (margin 27 B) | Linker ASSERT enforces it (`fw/soc_fw.ld:54`); 14,718 ≤ 14,745 |
| 3 | Authz+audit (+838 B) vs 10% reserve gate | **FAIL** | 14,718+838 = 15,556 B → reserve 828 B (5.1%), 811 B over the gate, *before* exclusions |
| 4 | Authz+audit code present in fw/rtl/tb | **FAIL / NOT_RUN** | No authz/audit source found in tree; 838 B is host-build context only, exclusions unquantified |
| 5 | Memory map consistency (imem/dmem/MMIO) | **PASS** with stale comments | Linker, RTL decode and headers agree; 4 stale comments listed §3 |
| 6 | dmem budget / stack space | **PASS** (analytic) | 132+4+1,796+1,012+1,152 = 4,096 B exact; worst path 800/1,012 B |
| 7 | Stack high-water on worst path | **NOT_RUN** | Paint test covers window ISR only (436 B); DLMS-decipher/overlay worst paths unpainted |
| 8 | `tb/soc_fw.hex` padding | **FAIL** (minor, latent) | Non-word-aligned bin → padding words are `00130000`, last word `00000000`, not NOPs (§2) |
| 9 | Calibration persistence logic | **PASS** (host evidence) | CP004 state test 37 checks; cal/energy validity separated, rollback flagged |
| 10 | Calibration provisioning wired in production FW | **FAIL** | `ms_provision_cal` called only from tests; no factory pack tool for cal record |
| 11 | Calibration record authenticity | **FAIL** (known, documented) | CRC-16 + magic only; crafted-record test passes by design (`meter_state.h:22-27`) |
| 12 | Boot integrity (A/B + CRC32, fail-safe hold) | **PASS** (evidence) | `rtl/boot_loader.v`, `chip_top` BOOT_ENABLE=1, tb_boot_loader in Verilator set |
| 13 | Boot/overlay authenticity (signature) | **FAIL** (known, documented) | CRC32 only; overlay code runs privileged (`overlay.h:19-21`, `boot_loader.v:35-38`) |
| 14 | DLMS security (suite-0, IC persistence, fail-closed) | **PASS** (host evidence) | sec_store 32 checks, crypto 28, assoc 29 in CP004 host regressions |
| 15 | Key storage / key-change | **FAIL / NOT_RUN** | Keys plaintext in external NOR; key-change SET not wired; `sec_provision` gc'd out |
| 16 | No-flash legacy public mode | **FAIL** for production (by design for sim) | `main.c:485-486`: absent flash ⇒ legacy public client, no auth |
| 17 | POR / bias_valid gating of metering+relay | **BLOCKED / NOT_RUN** | No `bias_valid`/POR symbol anywhere in fw/rtl/tb; metering enabled unconditionally at boot |
| 18 | Metrology FW math (energy/PF/freq/creep) | **PASS** (host evidence) | CP004 metrology 19 checks + meter_cal 15 + cp003_energy 15 |
| 19 | Metrology RTL self-checking benches | **FAIL** (coverage) | tb_metrology/tb_v3/tb_v4/tb_robust/tb_post* are print-only, no PASS/FAIL checks |
| 20 | End-to-end ADC→energy accuracy on silicon-model chain | **NOT_RUN** | No bench ties AFE/ADC bitstream → CIC → metrology → DLMS energy vs a reference |
| 21 | Event log / tariff / prepaid relay policy | **NOT_RUN** (stubs) | TODOs in `dlms_model.c:191,261,262`, `main.c:197`; relay_command unused in production |
| 22 | Fresh regression of current tree | **NOT_RUN** | Newest evidence is CP004 (2026-12-20); Verilator set is 2026-12-19, pre-CP004 RTL |

## 1. Firmware size — measured

- `fw/soc_fw.bin` = **14,718 B**, sha256
  `03362eb72fa2e02f0d89aaafdc033c3d1b4ece633300530e0f3289202012d17e`.
  Reserve = 16,384 − 14,718 = **1,666 B (10.17%)**. Matches parent context exactly.
- `fw/soc_fw.elf` (25,892 B) sections via `readelf -S`: `.text` 0x397e =
  14,718 B @0x0; `.mailbox` 0x84 = 132 B @0x4000 (NOLOAD); `.data` 0 B
  @0x4084; `.bss` 0x704 = 1,796 B @0x4088–0x478C. Entry 0x0.
- `size` reports text 14,850 = 14,718 + 132 mailbox (GNU size folds the
  NOLOAD mailbox into text; same accounting noted in
  `recovery/parallel/M3_FIRMWARE_AUDIT.md`). Anyone quoting "14,850" as
  imem usage overstates by 132 B; anyone quoting 14,718 must remember
  `.data` load image is currently 0 B, so bin size = `.text` size only
  by that accident.
- Build is pinned and reproducible on paper: `fw/build_soc_fw.sh` requires
  clang/lld 23.1.8 (`ALLOW_TOOLCHAIN_DRIFT=1` to override), rv32imc_zicsr,
  `-Oz -flto -fno-jump-tables --gc-sections`, defines `DLMS_CRYPTO_HW_AES`,
  `PF_INIT_IN_OVERLAY`, `PF_APPEND_IN_OVERLAY`; sources are boot.S, main.c,
  dlms_model/hdlc/profile, profile_flash, spi_flash, dlms_crypto,
  sec_store, overlay, lib. `recovery/cp004_fw/evidence_final_build.log`
  shows exactly this toolchain producing 14,718 B / reserve 1,666 B, and
  ELF mtime (2026-12-20 12:08) is after main.c/meter_state.c mtimes, so
  the shipped ELF is not stale w.r.t. its sources. **Not re-built in this
  audit** (offline-only instruction); byte-identical rebuild is NOT_RUN.
- Linker guards (`fw/soc_fw.ld:50-55`): image ≤16,384; image ≤14,745
  (10% reserve, CP002-06); bss leaves ≥512 B stack. Current margin to the
  10% gate is only **27 B** — any resident addition >27 B breaks the gate
  at link time, which is the correct failure mode.

### Authz+audit arithmetic (parent context, checked)

14,718 + 838 = 15,556 B; reserve 828 B = 5.05% (parent's 5.1% ✓).
That **fails the standing 10% reserve gate by 811 B** and would not link
under the current ASSERT without either moving ≥811 B to overlay or
formally relaxing the gate (owner decision, not an engineering default).
The 838 B also excludes crypto/DLMS glue/session/NOR/RTL, so the true
resident cost is strictly larger and currently unquantified. A grep for
authz/audit across fw/rtl/tb and the recovery dirs above found **no such
source in the tree** — the host build exists outside this repo state, so
its BSS/stack cost, call-graph depth and overlay-vs-resident split are
all NOT_RUN. Cap-2 remains reserved and was not touched.

## 2. Latent defect: hex padding misalignment

`fw/build_soc_fw.sh:54` pads `soc_fw.bin` with `13 00 00 00` words, but
14,718 % 4 = 2, so padding starts mid-word. Measured in `tb/soc_fw.hex`
(4,096 lines): word 3680 onward reads `00130000` (not the NOP
`00000013`) and the final word is `00000000`; the build log itself prints
"soc_fw.hex: 16382 bytes image (4095 words)". Impact today: none executed
(padding is past `.text`/rodata, CPU never falls through there in tests),
but (a) the "pad with nop words" claim is false, (b) a runaway PC into
the pad region hits illegal instructions instead of NOP-sliding, and
(c) `fw/pack_boot_image.py` pads correctly to 14,720 B, so boot-slot
image length (14,720, reserve 1,664) and hex image disagree by 2 B —
exactly the kind of mismatch that later looks like a CRC/flash bug.
Fix is 2 lines (pad to word boundary first, assert final length 16,384).

## 3. Memory map

Consistent across `fw/soc_fw.ld`, `rtl/soc_full.v:12-21,176`,
`rtl/soc_mem.v`, and register headers:

- imem 0x0000–0x3FFF (16 KB, SRAM macros, boot-loaded; `soc_mem.v:10-11`
  16 macros ≈2.487 mm² imem + 4 macros ≈0.622 mm² dmem).
- dmem 0x4000–0x4FFF (4 KB): mailbox 0x4000–0x4083 (132 B, words 0–32,
  `main.c:28-66`), 4 B alignment gap, `.bss` 0x4088–0x478B (1,796 B),
  stack 0x478C–0x4B7F (**1,012 B**, grows down from `__stack_top`=0x4B80),
  overlay window 0x4B80–0x4FFF (1,152 B). Sum is exactly 4,096 B — zero
  slack; every BSS byte comes out of stack.
- MMIO 0x4000_0000 metrology, +0x100 RTC, +0x200 UART, +0x300 SPI,
  +0x400 LCD, +0x500 relay, +0x600 AES, +0x700 TRNG; unmapped reads
  return 0xDEADBEEF (`soc_full.v:303`) — ROM is not data-readable, which
  is why crypto/HDLC avoid const tables (documented in the sources).
- Overlay fetch: pc in 0x4000–0x4FFF fetches from dmem
  (`soc_full.v:131,181,316`); bus wins arbitration over fetch.
- SPI NOR flash map is consistent across `overlay.h:6-13`,
  `profile_flash.h:4-11`, `sec_store.h:7-13`, `meter_state.h:56`:
  boot A 0x000000 / B 0x020000 (128 KB reserved each), profile
  0x040000–0x0C0000, sec_store 0x0C0000–0x0C4000, 13 overlay slots
  0x0C4000–0x0C9800+ (2 KB each), meter-state 0x0CA000–0x0CC000,
  SEC overlay 0x0CC000, event/billing above 0x0CD000. Minimum part 1 MB,
  gated on JEDEC ID in `main.c:397-399` before anything formats flash.

Stale comments (documentation FAIL, no functional impact): `soc_full.v:27-28`
and `overlay.ld:1`/`pack_overlay.py` docstring still say overlay is top
1 KB @0x4C00 (now 1,152 B @0x4B80); `sec_store.h:14` says event logs above
0x0CC000 (now 0x0CD000, SEC overlay sits at 0x0CC000); `soc_fw.ld:44-47`
stack comment (~880 B) predates CP004 (actual 1,012 B). These will mislead
the next overlay/authz integration if not fixed with it.

Overlay payloads measured (16 B header + payload, all `OVL1`, all ≤1,152 B):
dlms 892, boot 990, flush 1,024, aare 648, blk_parse 930, blk_count 922,
blk_fetch 994, blk_last4 1,034, blk_encode 632, state_load 1,116,
state_save 602, state_prepare 1,114, sec 762. Tightest: state_load
(36 B spare) and state_prepare (38 B) — any authz/audit code placed in
state overlays has essentially no room; flush improved from 0 B spare
(M3 audit, 1 KB window) to 128 B by the window enlargement.

## 4. Stack

- Analytic budget (`recovery/cp004_fw/evidence_stack_budget.log`): worst
  path DLMS decipher (main+service+crypto+IRQ nest) 800 B vs 1,012 B
  space, margin 212 B (gate ≥128 B) — PASS. Overlay paths 416–752 B.
  Boot paths run IRQ-off (`main.c:360-363`, boot_init outlined).
- Empirical paint (`evidence_stack_paint.log`): high-water 436 B — but
  that bench only exercises boot + one metrology window, **not** the
  800 B decipher path or any overlay-under-IRQ path. So the worst-case
  number rests on static frame analysis (`stack_frames.py`/`stack_budget.py`
  in cp004_fw), not measurement. Trap entry itself is 64 B (`boot.S:36`).
- No stack canary/guard page exists; overflow would silently corrupt
  `.bss` top (g_profile at 0x447C is the largest BSS object) or, upward,
  the overlay window. Authz+audit frame depth is unknown (NOT_RUN).

## 5. Calibration persistence

Design (`fw/meter_state.h`, `fw/dlms_model.h:34-58`): gain Q14
(0.5–1.5 fence), phase ±35,000 µrad, creep threshold + energy registers/
remainders persisted as 96 B append-only records, 42/sector × 2 sectors
@0x0CA000, commit byte last, CRC-16, monotonic wrap-safe seq, torn/corrupt
seq never reused, rollback always flagged in status/mailbox/DLMS
diagnostic, save refuses on any log-read error, rollover refuses to erase
a sector holding a newer record. Cal validity is separate from energy
validity (CP004 FW-01): periodic save can never activate cal; setters
clear `cal_valid`; uncalibrated defaults are gain 1.0, phase 3,100 µrad,
creep disabled. Boot applies loaded gain/creep to RTL regs
(`main.c:432-434`); phase is applied in FW rotation. Save cadence ≤ every
60 windows (120 s) when dirty; no power-fail save trigger (documented,
`main.c:534-544`), so worst-case energy loss on power cut is ~120 s + one
torn record.

Evidence: `evidence_state_test.log` — 37 checks incl. power-cut-at-every-byte,
seq wrap, 130 saves/3 sector transitions, crafted-record behaviour.
Host-evidence PASS; on-target (overlay state_load/save/prepare through
real SPI NOR model) is only partially covered — tb_soc_fw runs with no
flash (MS_STAT=0xFF in paint log), so the full boot→load-cal→meter→save→
reboot loop on RTL is **NOT_RUN**.

Gaps: (1) `ms_provision_cal` has **no production caller** — grep shows
only tests; there is no `pack_cal_image.py` equivalent to
`pack_sec_image.py`, so factory cal provisioning path is undefined in
this tree (BLOCKED for production, however good the record logic is).
(2) Authenticity is CRC+magic only; the test suite explicitly confirms a
crafted record loads as calibrated. Anyone with flash write access owns
calibration. (3) Tamper threshold is programmed 0 at boot and never
restored from the record (`main.c:381-382`) — tamper detection config
does not persist. (4) Metering is enabled (`main.c:383`) *before* cal
load; first window is dropped for HPF settling (`main.c:164-168`), which
covers the ordering today, but only because interrupts stay off through
boot_init — fragile if boot ever enables IRQs earlier.

## 6. Security / boot status

Present and evidence-backed: HW AES-128 (`rtl/aes128.v`, write-only
key/data, zeroize, fixed-cycle), suite-0 AES-GCM + RFC3394 key wrap
(`fw/dlms_crypto.c`), association mechanisms 0/1/5 with HLS-GMAC
(`fw/dlms_hdlc.c`), sec_store with ping-pong provisioning, anti-rollback
erase of superseded record, TX reserve-ahead / RX persist-before-reply
invocation counters, fail-closed on unprovisioned/corrupt store
(`main.c:476-479`), TRNG RO entropy + health tests reseeding the StoC
DRBG via SEC overlay with seed fallback (`main.c:461-475`), A/B boot with
CRC32 + fallback + 3 retries + CPU held on failure, overlay CRC32 +
magic/length/entry validation with fail-closed degradation per path.
CP004 host regressions: dlms_host 59, assoc 29, crypto 28, sec_store 32,
overlay_dlms 27, overlay 10 checks — all PASS in preserved log.

Known FAILs (all documented in-tree, none hidden): CRC32/CRC16 integrity
only — no signature on boot image, overlay payloads, cal record or
provisioning record; overlay code executes privileged from writable
flash; suite-0 keys + DRBG seed plaintext in external NOR (physical
extraction = full compromise); key-change via DLMS SET not wired
(`sec_provision` gc'd out of resident FW, so rekeying needs factory
re-provisioning); glo-SET and SET-with-list dropped; no-flash boot falls
back to legacy public client (simulation convenience that must be
compiled/strapped out for production — currently it is a runtime JEDEC
check, so a dead/absent flash on a production board silently downgrades
security instead of failing closed); side-channel resistance of HW AES
explicitly not claimed (`AES_HW_RESULTS.md`); prepaid disconnect policy
and tamper event log are TODOs, relay is never commanded by production FW.

POR/bias: **no `bias_valid`, POR or brown-out gating exists in fw/rtl/tb**
(grep, this audit). `boot_init` enables metrology and relay_init
unconditionally once the CPU is released by the boot loader. Whatever
the analog startup overshoot disposition (Mission008/CHV26 context), the
digital side currently has no hook to hold metering/relay until bias is
valid — that interface is BLOCKED on an RTL/FW contract, and any
authz/audit or POR42 work must budget imem/BSS for it against the same
828 B post-authz reserve.

## 7. Metrology tests present

FW/host (evidence PASS, CP004): `cp004_metrology_test.c` 19 checks
(PF1/PF0.5 lag+lead with phase cal, 47.5/52.5 Hz Q correction <1%,
harmonics additive, 2.3 W low-current fractional accumulation, creep
suppresses active but **Q still accumulates — documented open item**,
gain 1.25 P/Q consistency, register saturation/no-wrap, int64 past
uint32 presentation); `meter_cal_test.c` 15; `cp003_energy_test.c` 15;
`meter_state_test.c` 28. RTL: `metrology_v4` (HPF DC-block, Q-delay
warm-up gating, q_count), `meter_post_serial`, CIC + droop in chip_top;
checked benches tb_soc_top, tb_soc_fw, tb_soc_cic, tb_droop_comp,
tb_adc_timing, tb_chip_top. **Print-only, no self-checks**:
tb_metrology, tb_mux, tb_post, tb_post_serial, tb_small, tb_v3, tb_v4,
tb_robust (robustness vectors rob4_*.hex exist: PF0.8, DC offset,
49.8 Hz, harmonics, PF0.1 lead/lag — but the bench doesn't assert).
Verilator regression (2026-12-19) predates CP004 metrology_v4 HPF fixes,
so current RTL has no fresh Verilator evidence. No test ties the analog
AFE/ADC model through CIC/droop/metrology/FW to a DLMS energy number
against an independent reference — end-to-end accuracy is NOT_RUN, and
IS 16444/15959 compliance is not established by anything in fw/tb.

## 8. Next discriminating experiments (in order)

1. **Authz+audit resident-cost truth test** (offline, host+link only):
   link authz+audit into the real `soc_fw.ld` with exclusions stubbed at
   measured sizes; report .text/.bss/stack-frame deltas. Discriminates
   "fits in 828 B reserve" vs "needs ≥811 B overlay relocation or gate
   relaxation" — do not relax the ASSERT to make it pass.
2. **Hex padding fix + rebuild identity check**: fix `build_soc_fw.sh`
   padding, rebuild with pinned clang 23.1.8, diff bin/hex vs preserved
   hashes above. Discriminates reproducible-build claim; expect bin
   unchanged, hex tail becomes true NOPs.
3. **Stack paint on worst paths**: extend `tb_stack_paint.v` to drive a
   glo-GET decipher + blk_last4 overlay + window IRQ nest; compare
   high-water vs 800 B analytic. Discriminates static frame analysis.
4. **On-target cal loop bench**: SPI NOR model preloaded with boot +
   overlay + provisioned cal record; boot, meter N windows, force save,
   reset, verify energy+cal restored and MS_STAT clean; repeat with
   torn newest record (expect flagged rollback). Discriminates the
   currently host-only persistence evidence.
5. **Factory cal provisioning definition**: decide caller for
   `ms_provision_cal` (overlay slot? pack tool?) and its authentication;
   until then cal provisioning is BLOCKED regardless of record logic.
6. **Production security strap test**: absent/corrupt flash must fail
   closed, not legacy-public; add a build-time `PRODUCTION` gate and a
   bench that proves it. Discriminates sim convenience vs shipped risk.
7. **bias_valid contract**: define RTL signal + FW hold-off (metering
   enable, relay command inhibit, first-window discard) and a bench with
   delayed bias_valid; budget its imem/BSS before authz integration.
8. **Checked metrology benches**: convert tb_v4/tb_robust to asserting
   benches over existing rob4_*.hex vectors (incl. creep-Q behaviour
   decision), rerun Icarus + Verilator on current RTL. Discriminates
   print-only "values looked right" from regression protection.
9. **End-to-end energy reference**: behavioural ADC bitstream → CIC →
   droop → metrology_v4 → FW dlms_on_window vs Python reference
   (`metrology_model.py`/`cp004_metrology_model.py`) at PF 1/0.5/0.1,
   47.5–52.5 Hz, with gain/phase cal applied. First real accuracy number
   for the digital chain; analog SNDR/flicker FAILs remain separate.

## 9. Method / limits

Read-only file audit; measured ELF/bin/hex/overlay bytes and hashes,
grepped fw/rtl/tb for authz, bias_valid/POR, provisioning callers and
TODOs, and read CP004/M3 evidence logs. Nothing was compiled, simulated
or re-run (per offline-only instruction, Mission008 parallel), so all
test PASSes are preserved-evidence verdicts dated 2026-12-19/20, and
cap-2, POR42, Phase B and foundry gates were not touched. The 838 B
authz+audit figure and its exclusions are parent-supplied context; no
corresponding source exists in this tree to audit.
