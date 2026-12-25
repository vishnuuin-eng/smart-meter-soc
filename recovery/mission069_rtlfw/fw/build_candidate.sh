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
