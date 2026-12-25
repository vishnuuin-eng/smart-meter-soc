# Mission 074 — .srodata orphan gap (owner)

CONDITIONAL_PASS evidence, production HOLD. Prior heads verified
via GitHub list_commits: smart 955675b, AEIC ccfd7fc (Mission073).

- resident.ld .rodata rule now
  *(.srodata .srodata.* .rodata .rodata.*); .srodata.hot* also
  pinned in .text.hot. ASSERT(__rodata_end<=0x1000) and both size
  ASSERTs (SIZEOF(.rodata)) now cover .srodata.
- build_candidate.sh FLAGS += -Wl,--orphan-handling=warn.
  Observed orphan warnings only non-alloc metadata
  (.riscv.attributes/.comment/.symtab/.shstrtab/.strtab); no alloc
  orphan section in candidate links. Future alloc orphans will warn.
- check_rodata_bank0.py also matches .srodata* output sections.
- Probes through resident.ld: positive probe_srodata_const.c ->
  .rodata@0x154+0x4 audit PASS; negative probe_srodata_big.S
  3800 B .srodata.big -> link FAILS "rodata in bank1" ASSERT.
- Full build_candidate.sh rc=0: bank0/callgraph/rodata guards PASS,
  070-073 negatives still rejected.

Correction noted: Mission073 wait-cycle clash case is coverage,
not a reproduced pre-fix failure (pre-fix run had 1-cyc/3-cyc/bank0).

5+3 stays open until guards run on partitioned production ELF.
OTP/key decision (provisioning/anti-rollback) still owner-level,
worth making early. Analog FAILs, DRT, licensed IS 16444/15959 +
tender, independent security review still block production.
