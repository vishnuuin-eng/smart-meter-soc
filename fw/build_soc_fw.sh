#!/bin/bash
# Build the gcc rv32imc smart-meter firmware (milestone 5g) and emit
# tb/soc_fw.hex ($readmemh word image for soc_full imem_rom, 16 KB).
# Run from project/meter/:  bash fw/build_soc_fw.sh
set -euo pipefail
cd "$(dirname "$0")/.."
CC=${CC:-riscv64-unknown-elf-gcc}
OBJCOPY=${OBJCOPY:-riscv64-unknown-elf-objcopy}
SIZE=${SIZE:-riscv64-unknown-elf-size}

# -Oz/-flto/-fno-jump-tables (5af): firmware outgrew 8 KB imem;
# these recover ~300 B. --undefined keeps lib.c memcpy/memset
# alive under LTO (compiler-generated calls have no explicit ref).
$CC -march=rv32imc_zicsr -mabi=ilp32 -Oz -flto -fno-jump-tables -ffunction-sections -fdata-sections -Wl,--gc-sections -Wl,--undefined=memcpy -Wl,--undefined=memset -ffreestanding -nostdlib -nostartfiles -DDLMS_CRYPTO_HW_AES -DPF_INIT_IN_OVERLAY -DPF_APPEND_IN_OVERLAY \
    -T fw/soc_fw.ld \
    fw/boot.S fw/main.c fw/dlms_model.c fw/dlms_hdlc.c fw/dlms_profile.c fw/profile_flash.c fw/spi_flash.c fw/dlms_crypto.c fw/sec_store.c fw/overlay.c fw/lib.c \
    -lgcc -o fw/soc_fw.elf
$SIZE fw/soc_fw.elf
$OBJCOPY -O binary fw/soc_fw.elf fw/soc_fw.bin

python3 - <<'EOF'
data = open("fw/soc_fw.bin", "rb").read()
assert len(data) <= 16384, f"firmware {len(data)} B exceeds 16 KB ROM"
data += b"\x13\x00\x00\x00" * ((16384 - len(data)) // 4)  # pad with nop words
with open("tb/soc_fw.hex", "w") as f:
    for i in range(0, 16384, 4):
        f.write(f"{int.from_bytes(data[i:i+4], 'little'):08x}\n")
print(f"soc_fw.hex: {len(data)} bytes image ({len(data)//4} words), "
      f"code+rodata+data-load = {len(open('fw/soc_fw.bin','rb').read())} B")
EOF
