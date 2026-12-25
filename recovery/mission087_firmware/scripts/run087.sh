#!/bin/bash
# M087 RTL slot-load runs. Usage: run087.sh <mode> <flashhex> <log>
set -uo pipefail
cd "$(dirname "$0")/.."          # mission087_firmware/
REC=..; M=../..
export PATH=/tmp/ivl/usr/bin:$PATH
IVL_B=/tmp/ivl/usr/lib/x86_64-linux-gnu/ivl
if [ ! -f build/tb_m087.vvp ]; then
  iverilog -B$IVL_B -g2005 -I tb -o build/tb_m087.vvp \
    tb/tb_m087.v $REC/mission069_rtlfw/rtl/soc_full8.v \
    $REC/mission069_rtlfw/rtl/soc_mem8.v \
    $REC/mission069_rtlfw/rtl/boot_verify.v \
    $REC/mission079_exec_verified/rtl/exec_window_guard.v \
    $M/rtl/soc_mem.v $M/rtl/cpu_rv32imc.v $M/rtl/soc_top.v \
    $M/rtl/metrology_v4.v $M/rtl/meter_post_serial.v \
    $M/rtl/cic_decimator.v $M/rtl/droop_comp.v $M/rtl/rtc.v \
    $M/rtl/uart.v $M/rtl/spi.v $M/rtl/lcd.v $M/rtl/relay.v \
    $M/rtl/aes128.v $M/rtl/trng.v $M/rtl/ro_entropy.v || exit 1
fi
timeout 1500 vvp -M$IVL_B build/tb_m087.vvp +FLASH="$2" +MODE="$1" > "$3" 2>&1; rc=$?; cat "$3"; exit $rc
