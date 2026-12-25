#!/bin/bash
# M085 Workstream B: actual 5 KB resident + 3 KB overlay
# partitioned production FW, isolated candidate only.
# Production fw/rtl untouched; no push.
set -uo pipefail
cd "$(dirname "$0")"
B=../..
FW=$B/fw
M069=$B/recovery/mission069_rtlfw/fw
mkdir -p build evidence
python3 scripts/gen_src.py >/dev/null && python3 scripts/gen_get2.py >/dev/null && python3 scripts/gen_sec.py >/dev/null && python3 scripts/gen_main.py >/dev/null && python3 scripts/gen_main_v2.py >/dev/null || { echo "source generation failed"; exit 1; }
CC=${CC:-clang}
SIZE=/usr/lib/llvm-23/bin/llvm-size
OBJCOPY=/usr/lib/llvm-23/bin/llvm-objcopy
"$CC" --version | head -1
case "$("$CC" --version | head -1)" in
  *"clang version 23.1.8"*) ;;
  *) echo "error: unqualified clang (pin 23.1.8)"; exit 1;;
esac
FLAGS="--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -flto -fno-jump-tables -ffunction-sections -fdata-sections -Wl,--gc-sections -Wl,--undefined=memcpy -Wl,--undefined=memset -ffreestanding -nostdlib -nostartfiles -fuse-ld=lld -Wl,--orphan-handling=warn -Wall -Wextra -I$FW -Isrc -DDLMS_CRYPTO_HW_AES"
fail=0
run() { echo "+ $*"; "$@"; rc=$?; echo "exit=$rc"; [ $rc -ne 0 ] && fail=1; return $rc; }

# --- resident (5 KB, 10% reserve ASSERT in resident085.ld) ---
run $CC $FLAGS -DPF_INIT_IN_OVERLAY -DPF_APPEND_IN_OVERLAY -T src/resident085.ld \
  $FW/boot.S src/main085.c src/hdlc_res085.c src/overlay2_085.c \
  $FW/dlms_model.c $FW/dlms_profile.c \
  $FW/lib.c \
  -Wl,-Map=build/resident.map -o build/resident.elf
if [ -f build/resident.elf ]; then
  $SIZE build/resident.elf
  $OBJCOPY -O binary build/resident.elf build/resident.bin
  ls -l build/resident.bin
  run python3 $M069/check_bank0.py build/resident.elf
  run python3 $M069/check_callgraph_bank0.py build/resident.elf \
      --allow $M069/bank0_indirect_allow.json
  run python3 $M069/check_rodata_bank0.py build/resident.elf
fi

# --- leaf slots (3 KB window each) ---
for slot in get profile assoc crypto set sec pf state blk_parse blk_count blk_fetch blk_last4 blk_encode frame boot; do
  run $CC $FLAGS -T src/overlay085.ld src/slot_${slot}085.c \
    -Wl,-Map=build/slot_${slot}.map -o build/slot_${slot}.elf
  if [ -f build/slot_${slot}.elf ]; then
    $SIZE build/slot_${slot}.elf
    $OBJCOPY -O binary build/slot_${slot}.elf build/slot_${slot}.bin
    ls -l build/slot_${slot}.bin
  fi
done
echo "BUILD085 overall fail=$fail"
exit $fail
