#!/bin/sh
# GF180MCU synthesis of aes128 (milestone 5ai).
# 3.3 V library gf180mcu_as_sc_mcu7t3v3 tt (matches PnR, 5z).
# Usage: sh synth_aes.sh (from synth/); yosys from pnr venv shim.
set -e
export PATH="$HOME/workspace/tools/pnr-venv/bin:$PATH"
LIB=$HOME/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib
yosys -p "read_verilog ../rtl/aes128.v; hierarchy -top aes128; synth -top aes128; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog aes128_gf180.v" > aes128_gf180.log 2>&1
echo "aes128 gf180: $(grep 'Chip area' aes128_gf180.log) / $(grep 'Number of cells' aes128_gf180.log | tail -1)"
