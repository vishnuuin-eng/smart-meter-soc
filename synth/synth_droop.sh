#!/bin/sh
# GF180MCU synthesis of droop_comp (milestone 5au).
# 3.3 V library gf180mcu_as_sc_mcu7t3v3 tt (matches PnR, 5z).
set -e
cd "$(dirname "$0")"
LIB=$HOME/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib
$HOME/workspace/tools/pnr-venv/bin/yosys -p "read_verilog ../rtl/droop_comp.v; hierarchy -top droop_comp; synth -top droop_comp; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog droop_comp_gf180.v" > droop_comp_gf180.log 2>&1
grep -A3 "Chip area" droop_comp_gf180.log | head -5
