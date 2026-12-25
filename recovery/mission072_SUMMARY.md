# Mission 072 — Call-graph guard logic holes (owner probes) + rodata audit
2026-12-25. CONDITIONAL_PASS evidence, production HOLD, candidate
only. Owner patched check_callgraph_bank0.py applied verbatim
(3 hunks) plus docstring rodata-limit update; probes integrated
as permanent regressions in build_candidate.sh.

## Holes closed (owner synthetic probes, now real-ELF regressions)
1. Allowlist scope: allowance was keyed by function name, so any
   new indirect call inside overlay2_call inherited it. Now the
   allowance applies only when overlay2_call has exactly ONE
   indirect site and it is a jr. Probe probe_allowlist_scope.S
   (jr a5 + jr a4): both sites FAIL, build rejects.
2. jalr ra: rd omitted in objdump form was treated as return.
   jalr ra,0(ra) writes ra = call through ra. Now return requires
   rd==zero explicitly. Probe probe_jalr_ra.S: FAIL
   "trap_entry 0x0: jalr ra indirect call/jump ... not listed".
3. Fall-through: body running off end of an asm label into next
   symbol was not followed. Now non-terminal last instruction
   queues next instruction address. Probe probe_fallthrough.S
   (trap_entry nop at 0xffe, cold target 0x1000): FAIL
   "reachable cold_fallthrough_target at 0x1000 (via trap_entry
   fall-through)". Note: first probe attempt with a gap (.org
   0xff0) was NOT caught because objdump gap-filler unimp at 0xffe
   is attributed to trap_entry by containing() and unimp is in
   the terminal list -- execution into a gap traps on unimp, so
   contiguous fall-through is the realistic boot.S hazard; probe
   made contiguous. Gap attribution retained as known limit.
Positive control probe_normal_pass.S (ret + single allowlisted
jr a5): PASS, 1 allowlisted indirect.

## Real ELF rerun (build_candidate.sh, pinned clang 23.1.8)
No legitimate flags from stricter rules. resident.elf (442 B) +
resident_big.elf (4,548 B, main 0x115a, hot_end 0x154):
CALLGRAPH PASS both, reached fault_spin/metrology_window_isr/
overlay2_call/trap_entry, 1 allowlisted indirect (overlay2_call
0x122 jr a5). Mission070/071 negatives still correctly rejected
(hot-overflow link, untagged callee 0x1156, indirect ISR jr).

## .rodata audit (new check_rodata_bank0.py)
Address audit: FAIL if any .rodata* section or R symbol
intersects bank1 resident region [0x1000,0x1400). Candidate
resident/resident_big ELFs have NO .rodata section at all: PASS.
Negative probe (.rodata at 0x1000): correctly rejected (section
+ symbol). Limit: address audit only; cannot prove a constant
is/isn't read during load -- bank1 placement treated unsafe.
Must rerun on partitioned production ELF; 5+3 stays open until
guard + rodata audit run there. OTP/key, analog FAILs,
standards/tender + independent security review gates blocking.

## Commits verified
Prior heads checked via GitHub list_commits before push:
smart-meter-soc 636f59e728643f8ca45e0a2359100eebb08b5bd2,
ai-analog-engineer-research ea9ded157998c9fd1ec9a81acb227278a61bf21a
(owner had not checked these; both match Mission071).
