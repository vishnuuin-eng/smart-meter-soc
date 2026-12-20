#!/bin/bash
# Build the overlay payload images (5be/5bf, CP002-06) and pack them.
# Run from project/meter/:  bash fw/build_overlay.sh
# Outputs: fw/overlay_dlms.img  (flash 0x0C4000, SET+TRNG+LCD),
#          fw/overlay_boot.img  (flash 0x0C4800, pf_init),
#          fw/overlay_flush.img (flash 0x0C5000, pf_append),
#          fw/overlay_aare.img   (flash 0x0C5800, build_aare),
#          fw/overlay_blk_parse.img  (0x0C6000, range parse),
#          fw/overlay_blk_count.img  (0x0C6800, entry count),
#          fw/overlay_blk_fetch.img  (0x0C7000, scan/fetch batch),
#          fw/overlay_blk_last4.img  (0x0C7800, newest-4 scan),
#          fw/overlay_blk_encode.img (0x0C8000, datablock/encode),
#          fw/overlay_state_load.img (0x0C8800, meter-state load),
#          fw/overlay_state_save.img (0x0C9000, meter-state save).
# Factory provisioning writes all 13 images (CP004)
# Factory provisioning writes all images into the overlay
# sectors; without them the firmware degrades per
# fw/overlay_dlms.h (block GET temporary-failure, CP002-06).
# Qualified toolchain: clang+lld 23.1.8 pinned as in
# fw/build_soc_fw.sh (ALLOW_TOOLCHAIN_DRIFT=1 overrides).
set -euo pipefail
cd "$(dirname "$0")/.."
CC=${CC:-clang}
OBJCOPY=${OBJCOPY:-llvm-objcopy}
command -v "$OBJCOPY" >/dev/null || OBJCOPY=/usr/lib/llvm-23/bin/llvm-objcopy
command -v "$CC" >/dev/null || { echo "error: $CC not found (qualified: clang 23.1.8)"; exit 1; }
CLANG_VERSION=$("$CC" --version | head -1)
echo "toolchain: $CLANG_VERSION"
case "$CLANG_VERSION" in
  *"clang version 23.1.8"*) ;;
  *) if [ "${ALLOW_TOOLCHAIN_DRIFT:-0}" != "1" ]; then
       echo "error: unqualified clang version (pin: 23.1.8);"
       echo "set ALLOW_TOOLCHAIN_DRIFT=1 to build anyway and re-qualify."
       exit 1
     fi
     echo "warning: building with unqualified toolchain (drift allowed)" ;;
esac

FLAGS="--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -flto
  -fno-jump-tables -ffunction-sections -fdata-sections
  -ffreestanding -nostdlib -nostartfiles -fuse-ld=lld
  -Wl,--gc-sections -Wall -Wextra"

$CC $FLAGS -T fw/overlay.ld fw/overlay_dlms.c -o /tmp/overlay_dlms.elf
$OBJCOPY -O binary /tmp/overlay_dlms.elf /tmp/overlay_dlms.bin
python3 fw/pack_overlay.py /tmp/overlay_dlms.bin fw/overlay_dlms.img

# BOOT slot entry symbol differs; derive its linker script.
sed 's/overlay_dlms_entry/overlay_boot_entry/' fw/overlay.ld \
    > /tmp/overlay_boot.ld
$CC $FLAGS -T /tmp/overlay_boot.ld fw/overlay_boot.c \
    -o /tmp/overlay_boot.elf
$OBJCOPY -O binary /tmp/overlay_boot.elf /tmp/overlay_boot.bin
python3 fw/pack_overlay.py /tmp/overlay_boot.bin fw/overlay_boot.img
for slot in flush aare state_load state_save state_prepare sec; do
    sed "s/overlay_dlms_entry/overlay_${slot}_entry/" fw/overlay.ld \
        > /tmp/overlay_${slot}.ld
    $CC $FLAGS -T /tmp/overlay_${slot}.ld fw/overlay_${slot}.c \
        -o /tmp/overlay_${slot}.elf
    $OBJCOPY -O binary /tmp/overlay_${slot}.elf /tmp/overlay_${slot}.bin
    python3 fw/pack_overlay.py /tmp/overlay_${slot}.bin \
        fw/overlay_${slot}.img
done
# CP002-06 block-transfer phase slots (entry symbol per slot).
for slot in blk_parse blk_count blk_fetch blk_last4 blk_encode; do
    sed "s/overlay_dlms_entry/overlay_${slot}_entry/" fw/overlay.ld \
        > /tmp/overlay_${slot}.ld
    $CC $FLAGS -T /tmp/overlay_${slot}.ld fw/overlay_${slot}.c \
        -o /tmp/overlay_${slot}.elf
    $OBJCOPY -O binary /tmp/overlay_${slot}.elf \
        /tmp/overlay_${slot}.bin
    python3 fw/pack_overlay.py /tmp/overlay_${slot}.bin \
        fw/overlay_${slot}.img
done
echo "overlay images: fw/overlay_dlms.img @0x0C4000," \
     "fw/overlay_boot.img @0x0C4800," \
     "fw/overlay_flush.img @0x0C5000, fw/overlay_aare.img @0x0C5800," \
     "fw/overlay_blk_parse.img @0x0C6000," \
     "fw/overlay_blk_count.img @0x0C6800," \
     "fw/overlay_blk_fetch.img @0x0C7000," \
     "fw/overlay_blk_last4.img @0x0C7800," \
     "fw/overlay_blk_encode.img @0x0C8000," \
     "fw/overlay_state_load.img @0x0C8800," \
     "fw/overlay_state_save.img @0x0C9000," \
     "fw/overlay_state_prepare.img @0x0C9800," \
     "fw/overlay_sec.img @0x0CC000"
