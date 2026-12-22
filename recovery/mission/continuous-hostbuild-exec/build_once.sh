#!/bin/bash
# Host-build cap1: THE single build invocation. Do not rerun.
# Production flags from fw/build_soc_fw.sh (clang 23.1.8) except -flto is
# omitted for the per-object compiles (LTO merges objects, per-object
# sizes would be meaningless); link uses --gc-sections + --undefined
# roots to mimic production retention. -fstack-usage in same invocation.
set +e
cd "$(dirname "$0")"
CC=clang
SIZE=/usr/lib/llvm-23/bin/llvm-size
CFLAGS="--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -fno-jump-tables -ffunction-sections -fdata-sections -ffreestanding -nostdlib -nostartfiles -fstack-usage -Wall -Wextra"
{
echo "toolchain: $($CC --version | head -1)"
echo "cflags: $CFLAGS"
status=0
for f in authz audit keychange; do
  echo "== compile $f.c =="
  $CC $CFLAGS -c $f.c -o $f.o
  rc=$?; echo "compile $f rc=$rc"; [ $rc -ne 0 ] && status=1
done
echo "== link (gc-sections, undefined roots, map) =="
ROOTS="authz_decide authz_channel_allowed authz_is_mutating authz_mutation_trace_ok audit_init audit_ready audit_reserve audit_commit audit_note_denied audit_denied_count audit_head_slot counter_fresh_check keychange_init keychange_begin keychange_commit"
UNDEF=""; for r in $ROOTS; do UNDEF="$UNDEF -Wl,--undefined=$r"; done
$CC --target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -ffreestanding -nostdlib -nostartfiles -fuse-ld=lld \
  -Wl,--gc-sections $UNDEF -Wl,--unresolved-symbols=ignore-all \
  -Wl,-Map=hostbuild.map -Wl,-e,authz_decide \
  authz.o audit.o keychange.o -o hostbuild.elf
rc=$?; echo "link rc=$rc"; [ $rc -ne 0 ] && status=1
for f in authz audit keychange; do echo "== llvm-size -A $f.o =="; $SIZE -A $f.o; echo "size $f rc=$?"; done
echo "== llvm-size -A hostbuild.elf =="; $SIZE -A hostbuild.elf; echo "size elf rc=$?"
echo "== stack usage (.su) =="; cat *.su 2>/dev/null; echo "su rc=$?"
echo "BUILD_STATUS=$status"
} > build.log 2>&1
cat build.log
grep -q "BUILD_STATUS=0" build.log
