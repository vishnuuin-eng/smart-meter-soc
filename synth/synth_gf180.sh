#!/bin/sh
# GF180MCU PDK synthesis of the metrology core (yosys + open PDK liberty).
# Usage: sh synth_gf180.sh   (from project/meter/synth/)
set -e
LIB=~/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__tt_025C_1v80.lib
for top in metrology_v4 meter_post_serial cic_decimator; do
  yosys -p "read_verilog ../rtl/$top.v; hierarchy -top $top; synth -top $top; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog ${top}_gf180.v" > ${top}.log 2>&1
  echo "$top: $(grep 'Chip area' ${top}.log) / $(grep 'Number of cells' ${top}.log | tail -1)"
done
