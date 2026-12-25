#!/bin/bash
# Mission069 candidate build: resident skeleton + payload,
# pinned clang/lld 23.1.8 (same pin as production fw).
set -euo pipefail
cd "$(dirname "$0")"
M=../../..
CC=${CC:-clang}; OBJCOPY=${OBJCOPY:-/usr/lib/llvm-23/bin/llvm-objcopy}
SIZE=${SIZE:-/usr/lib/llvm-23/bin/llvm-size}
"$CC" --version | head -1
case "$("$CC" --version | head -1)" in
  *"clang version 23.1.8"*) ;;
  *) echo "error: unqualified clang (pin 23.1.8)"; exit 1;;
esac
FLAGS="--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -flto -fno-jump-tables -ffunction-sections -fdata-sections -Wl,--gc-sections -Wl,--undefined=memcpy -Wl,--undefined=memset -ffreestanding -nostdlib -nostartfiles -fuse-ld=lld -Wl,--orphan-handling=warn"
$CC $FLAGS -T resident.ld $M/fw/boot.S resident_skeleton.c overlay2.c $M/fw/lib.c -o resident.elf
$SIZE resident.elf
$OBJCOPY -O binary resident.elf resident.bin
$CC $FLAGS -T overlay3k.ld payload_example.c -o payload1.elf
$SIZE payload1.elf
$OBJCOPY -O binary payload1.elf payload1.bin
ls -l resident.bin payload1.bin

# Mission070 bank0 regression: resident pushed past 4 KB by cold
# filler (main lands in bank1), hot set must stay <0x1000.
$CC $FLAGS -T resident.ld $M/fw/boot.S filler_cold.S resident_skeleton.c overlay2.c $M/fw/lib.c -o resident_big.elf
$SIZE resident_big.elf
$OBJCOPY -O binary resident_big.elf resident_big.bin
python3 check_bank0.py resident.elf
python3 check_bank0.py resident_big.elf --require-main-cold
ls -l resident_big.bin
# Negative: hot set exceeding bank0 MUST fail to link (ASSERT).
if $CC $FLAGS -T resident.ld $M/fw/boot.S filler_hot.S resident_skeleton.c overlay2.c $M/fw/lib.c -o resident_hotbad.elf 2>hotbad_link.log; then
  echo "error: hot-overflow link unexpectedly succeeded"; exit 1
else
  echo "hot-overflow link correctly rejected:"
  grep -i "HOT SET EXCEEDS BANK0\|bank0" hotbad_link.log | head -3 || cat hotbad_link.log
fi

# Mission071 owner gap2: call-graph guard on the linked ELF.
# ASSERTs/check_bank0.py only cover HOT-tagged code + a name list;
# an untagged ISR callee in bank1 links cleanly past both. The
# call-graph checker follows direct transfers from trap_entry and
# overlay2_call and fails on any reachable >=0x1000 target and on
# any indirect site not listed in bank0_indirect_allow.json.
python3 check_callgraph_bank0.py resident.elf --allow bank0_indirect_allow.json
python3 check_callgraph_bank0.py resident_big.elf --allow bank0_indirect_allow.json
# Negative 1: untagged ISR callee pushed into bank1 by cold filler.
# Old guards PASS this ELF; call-graph guard MUST reject it.
$CC $FLAGS -T resident.ld $M/fw/boot.S filler_cold.S untagged_isr_test.c overlay2.c $M/fw/lib.c -o resident_untagged_bad.elf
python3 check_bank0.py resident_untagged_bad.elf
if python3 check_callgraph_bank0.py resident_untagged_bad.elf --allow bank0_indirect_allow.json > untagged_cg.log 2>&1; then
  echo "error: untagged bank1 ISR callee NOT caught"; cat untagged_cg.log; exit 1
else
  echo "untagged bank1 ISR callee correctly rejected:"; grep FAIL untagged_cg.log
fi
# Negative 2: indirect call on ISR path, targets not listed.
$CC $FLAGS -T resident.ld $M/fw/boot.S indirect_isr_test.c overlay2.c $M/fw/lib.c -o resident_indirect_bad.elf
if python3 check_callgraph_bank0.py resident_indirect_bad.elf --allow bank0_indirect_allow.json > indirect_cg.log 2>&1; then
  echo "error: unlisted indirect ISR call NOT caught"; cat indirect_cg.log; exit 1
else
  echo "unlisted indirect ISR call correctly rejected:"; grep FAIL indirect_cg.log
fi

# Mission072 owner guard-logic probes (patched check_callgraph_bank0.py):
# 1 allowlist scope: 2nd indirect site in overlay2_call must fail;
# 2 jalr ra,0(ra) is a call through ra, not a return, must fail;
# 3 fall-through off end of trap_entry into bank1 must fail;
# positive control: normal ret + single allowlisted jr must pass.
PFLAGS="--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -nostdlib -nostartfiles -fuse-ld=lld -Wl,-Ttext=0 -Wl,--image-base=0"
for probe in allowlist_scope jalr_ra fallthrough; do
  $CC $PFLAGS probe_${probe}.S -o probe_${probe}.elf
  if python3 check_callgraph_bank0.py probe_${probe}.elf --allow bank0_indirect_allow.json > probe_${probe}.log 2>&1; then
    echo "error: guard probe ${probe} NOT caught"; cat probe_${probe}.log; exit 1
  else
    echo "guard probe ${probe} correctly rejected:"; grep FAIL probe_${probe}.log
  fi
done
$CC $PFLAGS probe_normal_pass.S -o probe_normal_pass.elf
python3 check_callgraph_bank0.py probe_normal_pass.elf --allow bank0_indirect_allow.json

# Mission072 .rodata audit + Mission073 owner gap: resident.ld
# used to merge *(.rodata .rodata.*) into .text, so the linked
# ELF had no .rodata section / R symbols and the audit was blind
# in the real layout (negative probe bypassed resident.ld).
# Now .rodata is its own section between .text.hot and .text
# with ASSERT(__rodata_end <= 0x1000); probes go through
# resident.ld.
python3 check_rodata_bank0.py resident.elf
python3 check_rodata_bank0.py resident_big.elf
# Positive: real constant visible as .rodata section + R symbol.
$CC $FLAGS -Wl,--undefined=probe_const_table -T resident.ld $M/fw/boot.S resident_skeleton.c overlay2.c $M/fw/lib.c probe_rodata_const.c -o resident_rodata.elf
python3 check_rodata_bank0.py resident_rodata.elf
# Negative through resident.ld: 3800 B .rodata crosses 0x1000,
# link MUST fail on the rodata ASSERT.
if $CC $FLAGS -Wl,--undefined=probe_rodata_big_start -T resident.ld $M/fw/boot.S resident_skeleton.c overlay2.c $M/fw/lib.c probe_rodata_big.S -o resident_rodata_bad.elf 2>probe_rodata.log; then
  echo "error: bank1 rodata link unexpectedly succeeded"; exit 1
else
  echo "bank1 rodata link correctly rejected:"
  grep -i "rodata in bank1" probe_rodata.log || cat probe_rodata.log
fi
# Audit unit probe (synthetic layout, checker logic only):
printf '.section .rodata,"a"\n.globl probe_const\nprobe_const: .word 0x12345678\n' > probe_rodata.S
$CC $PFLAGS -Wl,--section-start=.rodata=0x1000 probe_rodata.S -o probe_rodata_bad.elf
if python3 check_rodata_bank0.py probe_rodata_bad.elf > probe_rodata_audit.log 2>&1; then
  echo "error: bank1 rodata NOT caught by audit"; cat probe_rodata_audit.log; exit 1
else
  echo "bank1 rodata correctly rejected by audit:"; grep FAIL probe_rodata_audit.log
fi

# Mission074 owner .srodata gap: *(.rodata .rodata.*) does not
# match .srodata; orphan placement escaped ASSERT/size sums.
# resident.ld now *(.srodata .srodata.* .rodata .rodata.*) and
# build uses --orphan-handling=warn (see FLAGS).
$CC $FLAGS -Wl,--undefined=probe_sconst -T resident.ld $M/fw/boot.S resident_skeleton.c overlay2.c $M/fw/lib.c probe_srodata_const.c -o resident_srodata.elf
python3 check_rodata_bank0.py resident_srodata.elf
if $CC $FLAGS -Wl,--undefined=probe_srodata_big_start -T resident.ld $M/fw/boot.S resident_skeleton.c overlay2.c $M/fw/lib.c probe_srodata_big.S -o resident_srodata_bad.elf 2>probe_srodata.log; then
  echo "error: bank1 srodata link unexpectedly succeeded"; exit 1
else
  echo "bank1 srodata link correctly rejected:"
  grep -i "rodata in bank1" probe_srodata.log || cat probe_srodata.log
fi

# Mission075 owner reserve-padding gap: SIZEOF-sum ASSERTs miss
# alignment padding between sections. Probe section sum is
# 4052 B (<=4608, old ASSERT passes) but .data load alignment
# pushes __data_load+SIZEOF(.data) to 4612 (>4608). End-address
# ASSERT in resident.ld MUST reject it.
if $CC $FLAGS -Wl,--undefined=probe_pad_data -T resident.ld $M/fw/boot.S probe_reserve_padding.S resident_skeleton.c overlay2.c $M/fw/lib.c -o probe_reserve_padding.elf 2>probe_reserve_padding.log; then
  echo "error: reserve padding overrun NOT caught"; exit 1
else
  echo "reserve padding overrun correctly rejected:"
  grep -i "resident breaks 10% reserve" probe_reserve_padding.log || cat probe_reserve_padding.log
fi
