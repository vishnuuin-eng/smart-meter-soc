#!/bin/sh
# GF180MCU PDK synthesis of soc_top (milestone 5c). Usage: sh synth_soc.sh
# (from project/meter/synth/). Mirrors synth_gf180.sh; soc_top needs all
# rtl files read together with hierarchy -top soc_top.
set -e
LIB=~/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__tt_025C_1v80.lib
FILES="../rtl/soc_top.v ../rtl/metrology_v4.v ../rtl/meter_post_serial.v ../rtl/cic_decimator.v"
yosys -p "read_verilog $FILES; hierarchy -top soc_top; synth -top soc_top; stat; write_verilog soc_top_generic.v" > soc_top_generic.log 2>&1
echo "generic: $(grep 'Number of cells' soc_top_generic.log | tail -1)"
yosys -p "read_verilog $FILES; hierarchy -top soc_top; synth -top soc_top; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog soc_top_gf180.v" > soc_top_gf180.log 2>&1
echo "gf180: $(grep 'Chip area' soc_top_gf180.log) / $(grep 'Number of cells' soc_top_gf180.log | tail -1)"
