# Mission 070 — Resident bank0 gap fix + Mission069 corrections
2026-12-25. Owner found gap by RTL/linker reading; CONDITIONAL_PASS
evidence, production HOLD, no block closed. Candidate only.

## Gap (owner, confirmed)
soc_full8 faults fetch >=0x1000 during overlay load (assist owns
bank1), but resident.ld allowed resident to 0x1200 (4608B reserve)
with only .text.hot ordered low and only overlay2_call tagged.
ISR/poll/helper linked >=0x1000 could halt CPU mid-load. 5/5 TB
could not catch it: test resident 422B, IRQ forced during overlay
execution, not during load.

## Fix
- resident.ld: explicit .text.hot section first (start, trap,
  .text.hot*, memcpy/memset + 64-bit runtime helpers pinned by
  section name, .rodata.hot), cold .text after (fills bank0 rest,
  continues 0x1000-0x13FF). ASSERTs: __hot_end<=0x1000,
  trap_entry/overlay2_call/metrology_window_isr <0x1000, total
  <=4608 reserve retained. Hot overflow = link error.
- HOT/HOT_RODATA macros in overlay2.h; tagged overlay2_call,
  overlay2_loaded, skeleton metrology_window_isr. Production
  partition MUST tag ISR callees (dlms_on_window, dlms_clock,
  dlms_profile_maybe_capture, mailbox_sync, meter_rd64, helpers)
  -- listed in overlay2.h. Real hot-set size unproven until
  partition; estimate ISR blob 1542B + boot 192 + dispatch ~106
  + lib/helpers fits 4KB [E], not measured. If it does not fit,
  revisit 5+3 split; do not weaken ASSERT.
- check_bank0.py: llvm-nm symbol audit, run in build_candidate.sh.

## Tests [M]
- Normal resident 442B (was 422B pre-tagging), hot_end=0x154,
  main=0x154, BANK0 CHECK PASS.
- Big resident: cold filler 2050 nops, resident_big.bin 4548B
  (>4KB, within 4608 reserve), main=0x115a (bank1), hot_end=
  0x154, BANK0 CHECK PASS --require-main-cold.
- Negative: hot filler 2100 nops link correctly REJECTED:
  "HOT SET EXCEEDS BANK0..." ld.lld error.
- TB iverilog full SoC 6/6 PASS (evidence/tb_results_070.txt):
  modes 0-4 as 069 plus mode5 big: IRQ forced DURING overlay
  load (assist_busy && boot_done, pc<0x1000), ISR taken count=1,
  overlay entry 42, ctx 1ad23894, corrupt slot fail-closed,
  fetch gate fault+halt. IRQ still TB-forced on irq_uart (real
  UART RX path not exercised, retained limit).

## Mission069 corrections (owner)
- DRT: iter0 final = 10,588 (DRT-0199), not 8,351 (pre-recheck
  100% count); iter1 3,456 final; iter2 3,183 at 60% cap-killed.
  Corrected in mission069_SUMMARY.md + floorplan SUMMARY table.
- Noise 11.08->6.05 uVrms is OTA follower ss105 f1, NOT system
  SNDR; system improvement by same amount not shown. SNDR20 est
  75.3-83.0dB FAIL retained.
- PGA ~2.5x gain-error improvement (2.4x ff-40) holds; THD was
  NOT measured (estimate only in analog summary).
- Commits independently verified via GitHub list_commits:
  smart-meter-soc head 31da0c5, ai-analog-engineer-research
  head 481b336, both "Mission069 ... part 5/5" 2026-12-25.
  Sims rerun this mission: FW build + TB 6/6 (above); analog
  decks not rerun, numbers checked against logs/summaries only.

## Retained
Production partition + real hot-set measurement, OTP/key,
DLMS deadline, flicker/20mV, BG MC, DRT convergence, standards/
tender + independent security review gates G1-G10 blocking.
