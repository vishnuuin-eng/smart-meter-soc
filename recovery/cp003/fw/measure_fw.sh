#!/bin/bash
# CP003 size measurement with reserve ASSERT removed (scratch only;
# shipping build is fw/build_soc_fw.sh with the ASSERT intact).
set -euo pipefail
cd "$(dirname "$0")/../../.."
grep -v "ASSERT(SIZEOF(.text) + SIZEOF(.data) <= 14745" fw/soc_fw.ld \
  > /tmp/soc_fw_noassert.ld
clang --target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -flto \
  -fno-jump-tables -ffunction-sections -fdata-sections \
  -Wl,--gc-sections -Wl,--undefined=memcpy -Wl,--undefined=memset \
  -ffreestanding -nostdlib -nostartfiles -fuse-ld=lld \
  -DDLMS_CRYPTO_HW_AES -DPF_INIT_IN_OVERLAY -DPF_APPEND_IN_OVERLAY \
  -T /tmp/soc_fw_noassert.ld \
  fw/boot.S fw/main.c fw/dlms_model.c fw/dlms_hdlc.c fw/dlms_profile.c \
  fw/profile_flash.c fw/spi_flash.c fw/dlms_crypto.c fw/sec_store.c \
  fw/overlay.c fw/lib.c -o /tmp/soc_fw_measure.elf
/usr/lib/llvm-23/bin/llvm-size /tmp/soc_fw_measure.elf
/usr/lib/llvm-23/bin/llvm-objcopy -O binary /tmp/soc_fw_measure.elf \
  /tmp/soc_fw_measure.bin
echo "image_bytes=$(stat -c%s /tmp/soc_fw_measure.bin) budget<=14745 baseline=14462"
