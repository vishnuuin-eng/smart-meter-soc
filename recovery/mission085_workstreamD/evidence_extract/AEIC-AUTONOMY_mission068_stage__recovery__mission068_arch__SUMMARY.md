# Mission068R slice1 — Architecture / memory / firmware comparison

Owner questioning architecture; mux-CGA optimisation PAUSED. This slice compares
only; it does not change RTL/FW, push, or zip. Labels: **[M]** measured in this
slice, **[E]** estimate, **[U]** unverified/claimed.

**Bottom line:** the SRAM math is not close. Halving imem frees **1.243 mm² [M
arithmetic]** — 5–9× the parallel-AFE area delta for every Mission064 variant
except the un-compacted baseline, and still net-positive even if the AFE
keepout grows to 1.5 mm². The binding constraint on option B is not area, it
is firmware: **4 KB resident fits only if DLMS/HDLC and auth-verify live
outside resident**, and auth-verify outside resident cannot authenticate the
code that contains it. B with software overlay (extending the existing
mechanism) is the lower-risk form; B with a hardware XIP cache adds tag area,
new RTL verification, and a strictly harder fill-authentication problem.

## 1. Verified physical facts [M]

Parsed from `pnr/config.yaml` by `evidence/measure_068.py`
(output: `evidence/measure_068_output.txt`):

- Die 3300×3300 µm, core [380,380]–[2920,2920] = 2540×2540 = 6,451,600 µm².
- South AFE keepout obstruction [380,380]–[2030,580] = 1650×200 = 330,000 µm².
- SRAM macros `gf180mcu_ocd_ip_sram__sram1024x8m8wm1` (1024×8 = 1 KB each):
  **20 instances = 16 imem + 4 dmem** — claim confirmed. Imem is 4 byte-lanes
  × 4 banks (`rtl/soc_mem.v`); grid 5 columns (x=380,877,1374,1871 imem;
  2368 dmem) × 4 rows (y=580,1168,1756,2344).
- LEF `SIZE 301.300 BY 515.810` → **155,414 µm²/macro**. Totals: 20 macros
  3,108,271 µm² (claimed 3.109 mm² ✓), imem 16 KB 2,486,617, dmem 4 KB
  621,654. SRAM alone is **48% of core area**.
- Logic ~1.03–1.037 mm² **[U]** (`pnr/PNR_RESULTS.md`, not re-synthesised here).
  A core occupancy ≈ SRAM 3.108 + logic 1.037 + keepout 0.330 = 4.475 mm²
  = 69% of core, but the macro grid fragments the remainder into 196 µm
  inter-column / 75 µm inter-row channels — consistent with detailed routing
  never having closed (259 violations at preserved iteration 4).

## 2. Area trade: halving imem vs parallel AFE

Saving from 16 KB→8 KB imem = 8 macros = **1,243,308 µm² [M]**.
Parallel deltas vs mux est. 272,926 µm² (Mission064/066, geometry-only **[E]**):

| Parallel variant | AFE µm² [E] | Δ vs mux | Net core saving after SRAM |
|---|---:|---:|---:|
| Cap-share | 406,926 | +134,000 | **+1,109,308** |
| CT ΣΔ | 439,926 | +167,000 | **+1,076,308** |
| CCIA | 513,426 | +240,500 | **+1,002,808** |
| Baseline (un-compacted) | 1,273,599 | +1,000,673 | **+242,635** |

Even the known-fail baseline fits the SRAM saving. Keepout scenarios
(drawn AFE + guard/decap/routing allowance, vs current 330k keepout):
1.2 mm² → net +373,308; 1.35 mm² → +223,308; 1.5 mm² → +73,308 µm².
Break-even keepout ≈ 1.57 mm². **Area does not block B in any scenario
asked.** Caveats: (a) this is core occupancy at the same 3.3 mm die — die
shrink is pad-ring-limited **[U]**, not claimed; the freed area's real value
is AFE keepout + routing channels. (b) Floorplan choice matters: removing
2 banks leaves half-height columns; re-floorplanning 8 imem macros as
2 full columns frees ~994 µm of width, or removing the south rows lets the
AFE keepout grow north from y=580. PnR rerun needed to prove routing relief
**[U]**. (c) Parallel AFE power **[E]** 1.8–3.6 mW vs mux 1.2–2.0 mW
(Mission064); SRAM macro count halving saves some leakage/dynamic (macros
are always-enabled, `CEN=1'b0` in `soc_mem.v`) but no number is claimed **[U]**.
(d) Parallel removes the mux memory/crosstalk term that is currently FAILing
(alpha 2500–8600× gate, slot 15/108, Mission067) and the sequential-sampling
phase-compensation burden; per-channel noise/phase for parallel variants is
still unqualified **[E]**.

## 3. Firmware: measured state [M]

Rebuilt in a /tmp copy (repo untouched) with the pinned toolchain
**clang+lld 23.1.8** (`fw/build_soc_fw.sh` refuses other versions;
`-Oz -flto -fno-jump-tables rv32imc_zicsr`, `-DDLMS_CRYPTO_HW_AES
-DPF_INIT_IN_OVERLAY -DPF_APPEND_IN_OVERLAY`): `soc_fw.bin` **14,718 B,
byte-identical** (sha256 `03362eb7…`) to the checked-in binary. Sections:
`.text` 14,718 B @0x0 (code+rodata merged; symbol sizes sum 14,536 B, so
rodata/unnamed/alignment ≈182 B), `.data` 0, `.bss` 1,796 B, mailbox 132 B.
Linker ASSERT enforces ≤14,745 B (10% reserve); actual reserve 1,666 B.
Integrated authz/audit/keychange build 16,016 B FAILs reserve and GET-overlay
14,708 B passes isolated (Mission012/013, not rebuilt here). Existing
overlays: 13 images, 11,868 B total in flash, each ≤1,152 B payload.

Largest final LTO blobs (`evidence/fw_symbols_nm.txt`): `service_dlms`
2,746 B (HDLC feed inlined), `boot_init` 1,842, `metrology_window_isr`
1,542 (UART/RTC/relay drain + `dlms_on_window` + profile capture inlined),
`get_one` 1,328, `process_get` 836, `main` 296, `overlay_run` 202.
Per-TU pre-LTO sizes (same flags, no LTO — overstate final, useful for
partitioning): dlms_hdlc 7,366 total text (feed 2,726, get_one 1,408,
process_get 912), dlms_crypto ~2,620 (decipher 296, cipher 268, key_wrap
324/unwrap 302, gcm_ctr 218, gcm_tag 242, ghash 304, AES-HW 182),
sec_store ~2,310 (sec_init 750, provision 558), dlms_model 1,550
(on_window 930), profile_flash ~880, spi_flash ~680, main 2,230,
overlay loader 190, boot.S 192 (100 start + 92 trap).

Function pointers/vtables: `pf_ops_t` flash vtable (read/write/erase,
filled by `spi_flash_ops_init`), DLMS hooks (set/aare/blk) passed into
`dlms_hdlc`, `overlay_entry_t` entry pointer. No vector table — single
direct-mode `mtvec` → `trap_entry` → `metrology_window_isr`. No jump tables
(`-fno-jump-tables`). Any B partition must keep vtable targets resident or
make them overlay-aware; today `g_pf_ops.read` gating is the fail-closed
mechanism for overlays.

## 4. Is 4 KB resident feasible? Honestly: borderline, with a security hole

Must-stay resident budget, from measured blobs [M] + stated estimates [E]:

| Resident piece | Bytes | Basis |
|---|---:|---|
| boot.S _start + trap_entry | 192 | [M] object |
| Metrology ISR (incl. UART drain, on_window, profile capture) | 1,542 | [M] final blob; trimming profile-capture/mailbox to main loop might save ~200–350 [E] |
| Main loop / dispatcher | ~296 | [M] `main` blob |
| Minimal boot (SPI/JEDEC, clock/UART, state+sec trigger) | 400–700 | [E] subset of 1,842 B `boot_init`; rest overlays |
| Overlay loader + dispatch | ~202–390 | [M] `overlay_run` 202 + loader 190 pre-LTO |
| SPI flash driver (read/program/erase/wait) | ~494–680 | [M] final symbols / pre-LTO TU |
| lib + outlined + rodata | ~200–390 | [M] memcpy/memset 38, outlined ~150, rodata ~182 |
| **Subtotal, no HDLC, no auth-verify** | **≈3.3–3.9 KB** | fits 4 KB, likely **breaks a 10% reserve** (usable 3,686 B) |
| + DLMS auth verify (decipher/GCM/GHASH/AES-HW path) | +~1,300–1,500 | [M] symbol/TU sizes → **total ≈4.8–5.0 KB FAIL** |
| + HDLC framing/assoc resident | +~2,700 | [M] `service_dlms` → far FAIL |

So 4 KB resident works **only** with HDLC, GET/SET, crypto, sec_store,
profile and most of boot in flash overlays/cache — i.e. ~11–12.5 KB
non-resident. That is a partition of the whole call graph, not a tweak:
HDLC→crypto→sec_store and GET→profile_flash cross-calls must either
duplicate code across slots, trampoline through resident with reload per
call (state via dmem context, as today's payloads do), or use the cache.
The security consequence is structural: today's overlay/boot integrity is
CRC32-only with plaintext keys — already FAIL. In B, if auth-verify is
itself overlay/cache-resident, it cannot authenticate its own fill; a
resident verifier (HMAC/signature) does not fit the 4 KB budget above
alongside ISR+loader+flash driver. Closing security in B therefore needs
one of: hardware verify assist (e.g. boot-loader FSM extension), a larger
resident (6 KB resident + 2 KB overlay still saves 8 macros? No — that is
the same 8 KB total; resident/overlay split is free within it, but then
overlay window shrinks to 2 KB and slot count/cross-calls grow), or
accepting CRC-only. This must be an explicit owner decision, not a default.

## 5. Overlay vs XIP cache (both B forms)

**Existing mechanism [M]:** HW boot loader (`rtl/boot_loader.v`) loads the
resident image from SPI NOR A/B slots with CRC32 + seq fallback, CPU held in
reset; SW overlay loader (`fw/overlay.c`) CRC-checks a ≤1,152 B payload into
dmem top, fetch mux in `rtl/soc_full.v` executes pc 0x4000–0x4FFF from dmem,
interrupts trap to resident mtvec and return. **No cache or XIP controller
exists** in rtl/ or fw/ (grep) — cache is all-new RTL.

- **B-overlay** extends what exists: window 1,152 B→4 KB in the imem SRAM
  space (also frees dmem top: stack/data headroom +1,152 B), loader stays
  resident, deterministic load time (4 KB = 32.8 ms @1 MHz default SPI,
  6.6 ms @5 MHz max [E arithmetic]; `fw/spi_regs.h`), whole-slot CRC today,
  upgradeable to whole-slot MAC if a resident verifier ever fits. Costs:
  call-graph partition + trampolines, slot ABI/version binding still owed
  (overlay slots are single-copy, no A/B, no resident-version check [M]),
  load latency before first DLMS response (byte drain stays in resident
  ISR ring, 128 B, so no byte loss at 9600 baud if dispatch is prompt [E]).
- **B-cache** keeps the call graph transparent (whole image XIP), but:
  tags in flops cost 9k–196k µm² by line size (32 B lines: 73k–98k µm²
  [E], flop 43.9–59 µm²) plus controller/mux/decode **[U]**; coherence —
  flash writes (profile/state/sec/FW update) must invalidate, overlay-in-dmem
  execution must not alias; interrupt latency — a miss fill (32 B = 260 µs
  @1 MHz, 51 µs @5 MHz [E]) stalls fetch, so ISR must be pinned resident
  *and* fills abortable/preemptible or ISR entry is delayed by the fill,
  against a 115200-baud byte time of 86.8 µs; authentication — per-line
  fills cannot be whole-image CRC'd, needs per-line MAC/Merkle + resident
  verifier, strictly worse than overlay; rollback — A/B image + flush on
  update + seq binding all new. Verification burden (miss/hit/flush/stall/
  IRQ-during-fill/coherence) is a new RTL block qualification.

**Recommendation:** if owner chooses B, choose **B-overlay first**; cache
only if the overlay partition demonstrably fails (e.g. cross-call reload
latency breaks a DLMS deadline — none identified at 9600 baud; HDLC
inter-frame/response deadlines are not specified in-tree **[U]**, confirm
against the DLMS profile before committing).

## 6. What B does not fix / risks retained

CRC-only authenticity + plaintext keys (FAIL in A and B); POR/bias_valid,
flicker/20 mV, routing closure, drawn AFE layout/DRC/LVS/PEX for whichever
AFE — all unchanged. B adds: FW partition regression surface (every overlay
slot needs host+RTL test like today's 13), provisioning must write all
slots (missing image = fail-closed degradation, as today), and a PnR
re-floorplan. A retains: mux crosstalk FAIL as the binding AFE risk, with
272,926 µm² est. inside a 330k keepout that has no room for a drawn
parallel fallback.

## 7. Decision inputs for owner

1. A vs B is really: keep fighting mux crosstalk inside 330k, or spend
   1.243 mm² of SRAM to buy a parallel AFE + routing room and pay with a
   firmware partition. Area strongly favours B; firmware/security effort
   favours A.
2. If B: overlay (recommended) vs cache; resident/overlay split within
   8 KB (4+4 assumed here); security closure path (HW verify / bigger
   resident / accept CRC-only) — needed before partition, it sizes resident.
3. DLMS timing deadlines (response/inter-frame) from the target profile —
   not in-tree; needed to certify overlay load latency.

Files: `comparison_068.csv`, `evidence/measure_068.py` +
`measure_068_output.txt`, `evidence/fw_rebuild_log.txt`,
`evidence/fw_symbols_nm.txt`. No push/zip per task.
