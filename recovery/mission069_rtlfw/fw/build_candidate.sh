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
FLAGS="--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -flto -fno-jump-tables -ffunction-sections -fdata-sections -Wl,--gc-sections -Wl,--undefined=memcpy -Wl,--undefined=memset -ffreestanding -nostdlib -nostartfiles -fuse-ld=lld"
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
