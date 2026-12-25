# Mission 071 — Call-graph bank0 guard (owner gap2)
2026-12-25. CONDITIONAL_PASS evidence, production HOLD, candidate
only. 5+3 split unchanged; owner sizing (~1.84 KB boot+ISR blob+
dispatch before helpers, good margin under 4 KB) accepted -- a
missed callee was the bigger risk than size, now guarded.

## Gap (owner, confirmed)
Mission070 ASSERTs + check_bank0.py cover HOT-tagged code, named
symbols and a fixed helper list. An ISR callee forgotten in tagging
falls into cold .text, can land >=0x1000, __hot_end does not move,
check_bank0.py still passes, CPU faults mid-overlay-load. The 070
negative test only proved tagged overflow fails.

## Fix: check_callgraph_bank0.py (linked ELF, not tags)
- Roots trap_entry + overlay2_call; follows every direct control
  transfer in llvm-objdump output (jal/j/branches, auipc/lui+jalr
  resolved to constant targets) transitively by function.
- FAIL on any reachable instruction/direct target >=0x1000,
  tagged or not, naming caller -> callee address.
- FAIL on any reachable indirect jalr/jr (register value not a
  resolved constant; returns excluded) unless listed in
  bank0_indirect_allow.json with justification/target set.
  Sole listed site: overlay2_call tail jr to HW-verified overlay
  entry, executed only after load completes, entry range checked
  in C (0x1400..0x1FFF) -- not reachable during a load.
- Wired into build_candidate.sh for resident.elf + resident_big.elf.
- Limits: code only (.rodata during load still needs HOT_RODATA);
  allowlisted indirect targets are not traversed -- their target
  set is the allowlist justification's responsibility.

## Tests [M] (build log evidence/build_candidate_log_071.txt)
- resident.elf (442 B) + resident_big.elf (4,548 B, main 0x115a,
  hot_end 0x154): CALLGRAPH PASS, reached fault_spin,
  metrology_window_isr, overlay2_call, trap_entry, 1 allowlisted
  indirect. Prior 070 checks unchanged PASS.
- Negative 1 untagged_isr_test.c + cold filler: untagged_callee
  at 0x1156, __hot_end 0x14e. Old guard: BANK0 CHECK PASS (hole
  reproduced). New guard: FAIL "metrology_window_isr 0xb6 ->
  untagged_callee 0x1156 >= 0x1000", build rejects.
- Negative 2 indirect_isr_test.c: ISR calls via volatile function
  pointer (target actually bank0). New guard: FAIL "indirect
  call/jump on load-time path, targets not listed", build rejects.

## Retained
Production FW partition + real hot-set measurement (guard must run
on the partitioned production ELF before 5+3 is settled), .rodata
load-time audit, OTP/key, DLMS deadline, analog FAILs (flicker/
20 mV, BG MC, DRT), IS 16444/15959 + tender traceability and
independent security review gates G1-G10 blocking production.
