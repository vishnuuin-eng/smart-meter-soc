# Mission 086 P2 — Firmware 5+3 recovery (resident margin)

Verdict: **CONDITIONAL_PASS (link + host regression + static pack verify)**.
Resident **4,606 B → 4,456 B (−150 B)** [M]; 10%-reserve slack **2 B → 152 B**,
hard 5,120 B slack 514 → 664 B. No auth/metering/safety feature removed;
one metering ISR defect found and fixed in candidate (also present in
production, see below). Isolated candidate only: production `fw/` untouched
(`soc_fw.bin` 14,718 B, SHA-256 `03362eb7…d17e` unchanged [M]), no push,
production HOLD unchanged. Labels: [M] measured, [E] estimate, [U] unverified.

## Reproduction of Mission 085 baseline [M]
`src/` frozen copy of `mission085_workstreamB/src` (gen scripts not run —
they would overwrite candidate edits). `bash build086.sh` before edits:
exit 0, resident 4,606 B, SHA-256 `0684ebec…a30d` — byte-identical to
Mission 085 `resident.bin`; all 15 slot sizes identical; bank0/callgraph/
rodata guards PASS (`evidence/build086_baseline_log.txt`).

## Linker-map contributors, baseline resident 4,606 B [M]
Hot (bank0) 2,594 B + cold 2,012 B; padding only 2 B; rodata/data 0 B;
bss 2,104 B; stack headroom 1,856 B.
Hot: metrology_window_isr 1,474 (incl. inlined dlms_on_window/capture),
boot.S 182, energy_add 178, isqrt64 152, div64_32 150, mailbox_sync 116,
overlay2_call+loaded 110, dlms_clock 96, clamp_sum 46, memcpy/memset 38,
outlined 52. Cold: service_dlms 656 (feed+handle inlined), boot_init 554,
run_get085 318, main 172, run_profile085 166, is_profile_desc 76,
frame_apdu085 36, res_overlay_run 34. (`evidence/resident_symbols_baseline.txt`)

## Optimizations applied (individual variant deltas [M], non-additive)
| Change | ΔB | Safety argument |
|---|---:|---|
| `-mcmodel=medany` (resident+slots) | −42 | Fixed link addresses, PC-relative; no gp use in disasm; guards PASS. 7 slot bins byte-differ, all slot sizes unchanged. |
| `src/boot086.S` fork: drop .data copy loop | −40 | Resident .data==0 [M]; new ld ASSERT `SIZEOF(.data)==0` fail-closed (negative test: .data probe link fails [M]). Restore production loop before any .data. |
| boot086: `lui sp,5`, fault_spin fallthrough | −6 | ld ASSERT `__stack_top==0x5000` (negative test fails link [M]); trap save/restore identical. |
| handle085 single framed tail (goto) | −32 | Dispatch order/assoc gating unchanged; host 12/12. |
| frame_apdu085 always_inline | −30 | Same code, shared tail. |
| service_dlms TX pointer walk | −10 | Same bytes/order; n dead after loop. |
| reuse ms_mailbox helper ×2 | −8 | Identical mailbox expression. |
| remove duplicate creep_thresh ctx set | −8 | Set in ctx setup; BOOT/PF slots audited — neither writes `o.creep_thresh`, only STATE dereferences. |
| is_profile_desc zero-byte OR-fold | ~−4 | Predicate identical after correction (see regression catch). |
| ISR window guard (defect fix, below) | −6 | Restores stated intent. |

Total measured: **4,456 B**, hot_end 0x9d4 (2,516 B), cold 1,940 B,
main 0x9f2, bss/stack unchanged. Guards PASS: bank0, callgraph
(10 reachable, 1 allowlisted indirect), rodata. Resident+slots:
0 undefined symbols, every slot `overlay_entry` at 0x1400 [M]
(`evidence/entries_undef.txt`). Final resident SHA-256
`971890a0…0b17` (`evidence/hashes.txt`).

## Defect found: ISR fallthrough (candidate fixed, production NOT)
Old early-return masks: mip UART+relay (bits 20+23) without window/RTC,
and mip==0, fall through into metrology window processing — stale window
reprocessed (double energy/seq) or first-window discard consumed.
Truth-table verified over all 16 mip combinations [M]. Same code in
production `fw/main.c:126-164`. Candidate adds
`if ((mip & (1u<<16)) == 0) return;` before window path (−6 B).
**Production fix + RTL/host ISR test still owed — owner-visible, not
silently changed in production.**

## Regression [M]
- Host DLMS comparison (`tests/build_host.sh`): **12/12 byte-identical**,
  slot calls GET 5, ASSOC 1, SET 1, PROFILE 8, BLK_COUNT 1, BLK_FETCH 1,
  BLK_LAST4 1, BLK_ENCODE 2, FRAME 20 — identical to Mission 085.
  It caught a real bug in the first is_profile_desc OR-fold (d[5]==1
  wrongly folded as zero; steps 6–8 failed), fixed and re-passed.
- Negative linker tests PASS (fail-closed): .data probe and RAM-length
  change both break the link with the new ASSERT messages
  (`evidence/negative_tests.txt`).
- Static slot-load pack verify (`scripts/pack_verify086.py`): resident +
  15 slots packed with mission069 `pack_image2` (TB test key), headers/
  MAC/slot_id/ABI/entry_off/flash offsets (0xD0000+0x1000·n) verified,
  all payloads ≤3,072 B, min slot slack STATE 414 B [M]
  (`evidence/pack_verify_log.txt`).

## RISC-V slot-load execution: NOT run [U]
No qemu-riscv32, iverilog, verilator, or spike in this environment
(checked PATH//usr), so soc_full8 RTL slot-load and RISC-V execution of
the partitioned candidate remain unverified, as in Mission 085. Pack
verify above is format/MAC/ABI consistency only. Next: run
`mission069_rtlfw/tb/tb_soc_full8.v` with candidate resident+slots
packed at slot offsets (needs iverilog), incl. IRQ-during-load and
UART+relay ISR coincidence case.

## Rejected / not applied (measured [M] unless noted)
- Flags already optimal for rv32imc: -Os 5,120, -O2 >5,120, no-relax
  4,908, no-inline 4,930, thin LTO 4,700, no-outliner 4,666,
  sdata-limit=8 4,668; icf/merge-constants/short-enums/hidden/
  inline-threshold≤15: 0. Zcmp −292 / Zcb −80 rejected: no decode in
  `rtl/cpu_rv32imc.v`. `-mno-strict-align` −10 rejected: unaligned
  trap risk. 64-bit packed blk table rejected: pulls `__lshrdi3`.
- main WFI condition simplification −6 rejected: busy-loop (PPA) when
  flash absent. dlms_init→memset −6 rejected: forks cal defaults.
  mailbox magic-write removal −10 rejected: diagnostic semantics.
  Clock/mailbox loops, boot mailbox helper: 0 or worse.
- Dead `overlay2_loaded` (10 B, uncalled) retained: `check_bank0.py`
  requires the symbol; weakening the guard for 10 B rejected. Upstream
  guard treating missing-unused as pass would recover it.
- Structural dispatch-to-FRAME-slot state machine not attempted:
  FRAME reload per step adds ~11 ms/GET [E] and moves assoc gating
  into a slot; margin now exists without it.

## Remaining limits [U] (unchanged from 085 unless noted)
RISC-V/RTL slot-load execution, HW verify assist, SPI/MMIO slot paths,
HLS/glo/selective-access matrix, formal stack proof, DLMS deadline,
no-flash fail-closed disposition, OTP/anti-rollback/secure boot.
Reserve slack is now 152 B — healthy but still finite; any resident
growth >152 B breaks the 10% reserve (hard bound slack 664 B).

## Files
`build086.sh` (medany + boot086.S), `src/boot086.S` (new),
`src/{main085,hdlc_res085,overlay2_085}.c`, `src/resident085.ld`
(2 new ASSERTs), `scripts/pack_verify086.py`, `evidence/` logs,
symbols, hashes, negative tests. Slot sources unchanged from 085.
