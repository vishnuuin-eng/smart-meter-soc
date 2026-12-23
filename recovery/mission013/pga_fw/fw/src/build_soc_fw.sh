#!/bin/bash
# Build the rv32imc smart-meter firmware and emit
# tb/soc_fw.hex ($readmemh word image for soc_full imem_rom, 16 KB).
# Run from project/meter/:  bash fw/build_soc_fw.sh
#
# Toolchain (CP002-06): the qualified/shipping compiler is
# Clang 23.1.8 + LLD 23.1.8 (Ubuntu llvm-23), NOT riscv gcc:
# the gcc build overflows imem by ~736 B (5bf/M3.1 audit) and
# riscv gcc is not installed on the build VM, so the old gcc
# default made a clean checkout fail to link. Clang 23.1.8
# reproduced the 5bf 16,182 B image byte-identically before
# the CP002-06 overlay relocation. The version is pinned
# because codegen drift is a size risk against the 10% imem
# reserve; set ALLOW_TOOLCHAIN_DRIFT=1 to build with another
# clang and re-qualify size/regressions before shipping.
set -euo pipefail
cd "$(dirname "$0")/.."
CC=${CC:-clang}
OBJCOPY=${OBJCOPY:-llvm-objcopy}
SIZE=${SIZE:-llvm-size}
command -v "$OBJCOPY" >/dev/null || OBJCOPY=/usr/lib/llvm-23/bin/llvm-objcopy
command -v "$SIZE" >/dev/null || SIZE=/usr/lib/llvm-23/bin/llvm-size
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

# -Oz/-flto/-fno-jump-tables (5af): firmware outgrew 8 KB imem;
# these recover ~300 B. --undefined keeps lib.c memcpy/memset
# alive under LTO (compiler-generated calls have no explicit ref).
# No -lgcc under clang/lld: lib.c + compiler-rt-free code paths
# cover the libcalls this firmware uses (verified CP002-06).
$CC --target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -flto -fno-jump-tables -ffunction-sections -fdata-sections -Wl,--gc-sections -Wl,--undefined=memcpy -Wl,--undefined=memset -ffreestanding -nostdlib -nostartfiles -fuse-ld=lld -DDLMS_CRYPTO_HW_AES -DPF_INIT_IN_OVERLAY -DPF_APPEND_IN_OVERLAY \
    -T fw/soc_fw.ld \
    fw/boot.S fw/main.c fw/dlms_model.c fw/dlms_hdlc.c fw/dlms_profile.c fw/profile_flash.c fw/spi_flash.c fw/dlms_crypto.c fw/sec_store.c fw/overlay.c fw/lib.c \
    -o fw/soc_fw.elf
$SIZE fw/soc_fw.elf
$OBJCOPY -O binary fw/soc_fw.elf fw/soc_fw.bin

# SM-RECOVERY-009: padding lives in fw/imem_image.py (unit-tested).
# The old inline version appended whole NOP words without aligning
# first, so the 14,718 B (2 mod 4) binary produced a 16,382 B image
# whose pad words were 0x00130000 .. 0x00000000, not NOPs.
python3 fw/make_imem_hex.py fw/soc_fw.bin tb/soc_fw.hex
