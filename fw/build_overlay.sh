#!/bin/bash
# Build the overlay payload images (5be/5bf) and pack them.
# Run from project/meter/:  bash fw/build_overlay.sh
# Outputs: fw/overlay_dlms.img  (flash 0x0C4000, SET+TRNG+LCD),
#          fw/overlay_boot.img  (flash 0x0C4800, pf_init),
#          fw/overlay_flush.img (flash 0x0C5000, pf_append),
#          fw/overlay_aare.img   (flash 0x0C5800, build_aare).
# Factory provisioning writes both images into the overlay sector;
# without them the firmware degrades per fw/overlay_dlms.h.
# Needs clang+lld (riscv32 target); gcc rv32 also works with
# CC/OBJCOPY overrides but is not the measured build.
set -euo pipefail
cd "$(dirname "$0")/.."
CC=${CC:-clang}
OBJCOPY=${OBJCOPY:-llvm-objcopy}
command -v "$OBJCOPY" >/dev/null || OBJCOPY=/usr/lib/llvm-23/bin/llvm-objcopy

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
for slot in flush aare; do
    sed "s/overlay_dlms_entry/overlay_${slot}_entry/" fw/overlay.ld \
        > /tmp/overlay_${slot}.ld
    $CC $FLAGS -T /tmp/overlay_${slot}.ld fw/overlay_${slot}.c \
        -o /tmp/overlay_${slot}.elf
    $OBJCOPY -O binary /tmp/overlay_${slot}.elf /tmp/overlay_${slot}.bin
    python3 fw/pack_overlay.py /tmp/overlay_${slot}.bin \
        fw/overlay_${slot}.img
done
echo "overlay images: fw/overlay_dlms.img @0x0C4000," \
     "fw/overlay_boot.img @0x0C4800," \
     "fw/overlay_flush.img @0x0C5000, fw/overlay_aare.img @0x0C5800"
