# Mission069 slice A — RTL/FW 8 KB imem overlay candidate

Owner chose Parallel AFE + 8 KB imem overlay; production HOLD.
Candidate only, in this dir; production rtl/fw untouched.
Labels: **[M]** measured, **[E]** estimate, **[U]** unverified.

**Bottom line:** implemented and simulated a **5 KB resident +
3 KB overlay window** (8 SRAM macros) with a **hardware verify
assist** (`boot_verify`) that streams SPI flash → imem while
computing AES-128 CBC-MAC through the existing `aes128` core —
for both A/B boot and overlay loads. Resident firmware carries
no verifier (dispatch 106 B [M], smaller than today's CRC
loader ~190 B). This closes the Mission068 structural hole
(auth-verify cannot authenticate its own fill) *in mechanism*;
it does **not** close security: no OTP key block exists yet, so
with a known/tied key this is integrity-only, same class as
CRC. OTP + provisioning + anti-rollback remain FAIL/owner items.

## Design decision (Muse call): 5+3 + HW assist

Resident budget 3,478–4,024 B [E sum of M pieces,
`evidence/partition_budget.txt`]: boot.S 192 + ISR blob 1,542
[M068] + main/hooks/dispatch ~650 + boot subset 400–600 +
SPI driver 494–650 + lib/rodata 200–390 + verifier 0.
- **4+4 rejected:** 10% reserve usable 3,686 B — breaks reserve
  over most of the range, born-full like 16 K at 11 B spare.
- **6+2 rejected:** resident slack wasted; 2 KB window <
  `dlms_hdlc_feed` 2,726 B [M] and crypto+sec ~2,400 [E] →
  split slots, more reloads/cross-calls.
- **SW verifier rejected:** +1,300–1,500 B [M068] breaks even
  5 K reserve; boot authenticity is impossible in SW anyway
  (resident is loaded by the boot path). HW assist is required
  regardless; once present, overlay verify is free in resident
  bytes and fail-closed in hardware (fetch gate), not FW trust.
- 5+3 crosses bank1 at 0x1400 (bank0 0–0xFFF, bank1
  0x1000–0x1FFF, 4+4 macros): decode is a comparator, macro
  count unchanged. SRAM saving vs 16 K = 1.243 mm² [M068].

## RTL candidate (`rtl/`)

- `soc_mem8.v` — `imem8`: 8 macros (GF180_SRAM_MACRO generate,
  2 banks × 4 lanes) + behavioural model; per-bank macro
  address so bank0 fetch continues while assist writes bank1.
  dmem reuses production `dmem_ram` (pure data now; stack
  regains 1,152 B, no dmem fetch arbitration).
- `boot_verify.v` — one engine, boot + overlay modes. Header
  v2 32 B: magic/len/seq|abi|slot_id/entry_off/tag128.
  CBC-MAC (IV=0) over header-words block0 + payload zero-pad;
  length/magic/abi/slot in block0 = domain separation.
  Boot: A/B headers, higher-seq valid slot, MAC-stream to
  0x0000, CPU held until tag match, fallback other slot,
  retry ×3, then `boot_fail` CPU held. Overlay: MMIO trigger
  0x4000_0800, `overlay_valid` drops at start, rises only on
  tag + abi==booted-resident-abi + slot_id==requested match.
  AES key reloaded per block, zeroized after each block.
  Key from `otp_key` placeholder port.
- `soc_full8.v` — production `soc_full` derived: fetch gate
  (overlay window invalid or ≥0x2000 → illegal instruction →
  CPU fault+halt; during overlay load fetch ≥0x1000 faults,
  execution confined to bank0 ISR+poll), CPU has **no imem
  write path** (bus stores to imem space dropped), imem bus
  read for rodata tables (window reads gated by valid;
  sync-SRAM wait + same-bank write-clash stall), assist owns
  SPI pins + AES port while busy (CPU SPI/AES MMIO gated;
  resident ISR uses neither [checked fw/main.c]).
- Synth [M, yosys generic, `evidence/synth_compare.txt`]:
  boot_verify 1,342 flops / 11,040 cells vs production
  boot_loader 329 flops / 2,396 cells. Delta ~1,013 flops
  ≈ 44–60 kµm² [E at 43.9–59 µm²/flop] + mux logic ≈ 4–5%
  of the 1.243 mm² SRAM saving. Optimizable (header/tag
  storage duplication); not optimized in candidate.
- Latency [E arithmetic, sequential candidate]: ~846 cyc per
  16 B block (SPI 256 + AES ~590); 3 KB overlay load ~16 ms,
  5 KB boot ~27 ms @10 MHz (measured boot of 422 B image:
  24,681 cycles incl. headers/delay [M sim]). Double-buffer
  overlap → AES-bound ~11/18 ms, not implemented. DLMS
  response deadline still unspecified in-tree [U, from 068].

## FW candidate (`fw/`)

- `overlay2.h/.c` — ABI v2: slot plan (1 HDLC feed, 2 GET,
  3 SET/block, 4 crypto+sec, 5 boot/state/profile), resident
  service table (append-only per ABI), trampoline rule
  (cross-slot only via resident), fail-closed dispatch
  (106 B [M], `.text.hot` bank0).
- `resident.ld` — 5 KB, 10% reserve ASSERT (≤4,608 B),
  stack top 0x5000. `overlay3k.ld` — 3 KB window, no
  .data/.bss ASSERT. `pack_image2.py` — v2 packer, AES via
  openssl, FIPS-197 selftest PASS [M].
- `resident_skeleton.c` + `payload_example.c` — TB firmware
  (not the production partition): resident 422 B, payload
  76 B [M, pinned clang/lld 23.1.8,
  `evidence/build_candidate_log.txt`].
- Real partition not done: resident set is budgeted [E], slot
  contents sized from measured functions [M] but HDLC assoc
  helpers and crypto+sec may each need a second slot [E];
  realistic 5–7 slots. Cross-call/state refactor of
  dlms_hdlc/crypto/sec_store is the main remaining FW work.

## Tests (`tb/`, iverilog 12.0, full soc_full8 + flash model)

All 5 scenarios PASS [M] (`evidence/tb_results.txt`):
normal (A seq2 boot, overlay entry/ctx correct, IRQ during
overlay taken and returned, corrupt slot fail-closed −1,
fetch-gate fault+halt), fallback (A MAC corrupt → B boots),
bothbad (boot_fail, CPU held), wrongabi and wrongslot
(overlay rejected −1).

Bugs found by TB during bring-up (fixed): flash-model bit
counter wrap (TB), MAC block0/tag endian order (RTL), overlay
rodata not bus-readable (RTL — added imem bus read), macro
port contention during load (RTL — per-bank address + bank0
confinement gate). IRQ-during-overlay uses TB force on
irq_uart (labelled; real UART RX path not exercised).

## Retained FAILs / open

- **Security FAIL retained:** no OTP/eFuse key storage,
  provisioning, debug lockout, or anti-rollback counter;
  test key in TB/packer. Mechanism ready, key root missing —
  owner/foundry decision. Plaintext DLMS keys unchanged.
- Production FW partition (resident/slots) not implemented;
  budget is [E], slot fit [E] until partitioned and linked.
- PnR re-floorplan with 8 macros + parallel AFE not done [U];
  routing relief unproven. Macro-version timing (sync Q,
  write-cycle behaviour) simulated only via behavioural
  model + fetch_wait convention [U vs silicon macro].
- Overlay load latency vs DLMS deadlines [U]; AES/SPI sharing
  stalls main-loop DLMS during loads (ISR unaffected).
- boot_verify area optimizable; assist MMIO decode aliases
  0x4000_0800–0x4000_0FFF (candidate-grade).
- POR/bias_valid, flicker/20 mV, AFE layout, routing closure:
  unchanged, out of slice scope.

Files: rtl/{soc_mem8,boot_verify,soc_full8}.v,
fw/{overlay2.h,overlay2.c,resident.ld,overlay3k.ld,
pack_image2.py,resident_skeleton.c,payload_example.c,
build_candidate.sh,resident.{elf,bin},payload1.{elf,bin}},
tb/{tb_soc_full8.v,make_flash.py},
evidence/{partition_budget.txt,build_candidate_log.txt,
synth_compare.txt,tb_results.txt}. No push, no zip.

## Mission070 addendum — bank0 gap fixed
Owner-found: resident could outgrow bank0 while load faults
fetch >=0x1000. Fixed: .text.hot pinned + ASSERT __hot_end
<=0x1000, HOT tagging, check_bank0.py, big-resident (4548B,
main 0x115a) + IRQ-during-load TB mode5 PASS 6/6, hot-overflow
link rejected. See ../mission070_SUMMARY.md.
