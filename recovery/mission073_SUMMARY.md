# Mission 073 — .rodata audit blind spot + SRAM clash stale read
2026-12-25. CONDITIONAL_PASS evidence, production HOLD, candidate
only. Owner found both gaps by reading RTL/linker script.

## 1. .rodata merged into .text hid bank1 constants (owner)
resident.ld merged *(.rodata .rodata.*) into .text, so linked
ELF had no .rodata section and constants were not R symbols;
Mission072 audit reported "rodata sections: none" and its
negative probe bypassed resident.ld. Fix per owner:
- .rodata own section between .text.hot and .text,
  __rodata_start/__rodata_end, ASSERT(__rodata_end <= 0x1000,
  "rodata in bank1: ...").
- SIZEOF(.rodata) added to both resident size ASSERTs
  (5 KB and 4608 B reserve).
- Probes through resident.ld in build_candidate.sh: positive
  probe_rodata_const.c -> .rodata@0x154+0x10, R symbol
  probe_const_table@0x154, audit PASS; negative
  probe_rodata_big.S (3800 B .rodata) -> link FAILS
  "rodata in bank1: constants must stay below 0x1000...".
  Synthetic audit unit probe retained as checker-logic test.
- check_rodata_bank0.py docstring updated: ASSERT first line,
  audit second line (linker-script regression).
Resident sizes unchanged: resident.bin 442 B,
resident_big.bin 4,548 B (main 0x1160, hot_end 0x14e);
call-graph/bank0 guards still PASS, 070-072 negatives rejected.

## 2. Bank1 data read vs assist write: stale Q (owner)
soc_full8 bus_ready stalled only the clash cycle. If the assist
write steals the address-presentation cycle, macro port takes
the write address; next cycle wait=1, clash=0, ready=1 and CPU
samples stale Q (sync SRAM; async behavioural model hid it).
Reproduced first with new macro-timing TB (full soc_full8,
GF180_SRAM_MACRO, tb/sram_macro_model.v sync Q + stale-hold on
write, TB-forced assist writes to 0x1500):
  pre-fix:  read 0x1200 1cyc clash got=00000000 exp=c0ffee11
            read 0x1204 3cyc clash got=00000000 exp=12345678
  bank0 read during bank1 write: correct (per-bank ports).
Fix in soc_full8.v: imem_reread register set while clash_rd,
holds bus_ready=0 for one full re-presentation cycle after the
clash ends; Q then is the requested word. Post-fix TB PASS
(1cyc, 3cyc, bank0, wait-cycle clash cases). Cost: +1 cycle
only on clashed imem data reads; fetch path unchanged (bank0
confinement during load already enforced).
Regression: tb_soc_full8 behavioural modes 0-5 all PASS.

## Commits verified
Prior heads via GitHub list_commits before push (owner had not
checked): smart-meter-soc 849d53304bb1bac8f74151757117f3bb0e863cc1,
ai-analog-engineer-research dcb95d3c5c4433fd87de6e8e07e57d6dcdbfe6dc
— both match Mission072.

## Still open
5+3 stays open until call-graph guard + rodata ASSERT/audit run
on partitioned production ELF; OTP/key provisioning, analog
FAILs (flicker/20mV/PGA/BG), DRT convergence, licensed
IS 16444/15959 + tender traceability, independent security
review — all still blocking production.
