#!/bin/bash
# Mission073 macro-timing clash TB: full soc_full8 with
# GF180_SRAM_MACRO + synchronous macro model.
set -euo pipefail
cd "$(dirname "$0")/.."          # mission069_rtlfw/
M=../..                          # project/meter/
CC=${CC:-clang}; OBJCOPY=${OBJCOPY:-/usr/lib/llvm-23/bin/llvm-objcopy}
$CC --target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -nostdlib \
    -nostartfiles -fuse-ld=lld -Wl,-Ttext=0 -Wl,--image-base=0 \
    tb/clash_prog.S -o tb/clash_prog.elf
$OBJCOPY -O binary tb/clash_prog.elf tb/clash_prog.bin
python3 - <<'PY'
import struct
d = open('tb/clash_prog.bin','rb').read()
d += b'\x13' * (-len(d) % 4)
d += b'\x13\x00\x00\x00' * ((256-len(d))//4)
open('tb/clash_prog.hex','w').write(
    '\n'.join('%08x' % struct.unpack('<I', d[i:i+4])[0]
              for i in range(0, 256, 4)) + '\n')
PY
iverilog -g2005 -DGF180_SRAM_MACRO -o tb/tb_imem_clash.vvp \
    tb/tb_imem_clash.v tb/sram_macro_model.v \
    rtl/soc_full8.v rtl/soc_mem8.v rtl/boot_verify.v \
    $M/rtl/soc_mem.v $M/rtl/cpu_rv32imc.v $M/rtl/soc_top.v \
    $M/rtl/metrology_v4.v $M/rtl/meter_post_serial.v \
    $M/rtl/cic_decimator.v $M/rtl/droop_comp.v $M/rtl/rtc.v \
    $M/rtl/uart.v $M/rtl/spi.v $M/rtl/lcd.v $M/rtl/relay.v \
    $M/rtl/aes128.v $M/rtl/trng.v $M/rtl/ro_entropy.v
vvp tb/tb_imem_clash.vvp
