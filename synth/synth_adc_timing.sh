#!/bin/sh
# GF180MCU PDK synthesis of adc_timing alone (milestone 5v).
# Usage: sh synth_adc_timing.sh  (from synth/)
set -e
LIB=~/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__tt_025C_1v80.lib
yosys -p "read_verilog -DSYNTH ../rtl/adc_timing.v; hierarchy -top adc_timing; synth -top adc_timing; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog adc_timing_gf180.v" > adc_timing_gf180.log 2>&1
echo "adc_timing gf180: $(grep 'Chip area' adc_timing_gf180.log) / $(grep 'Number of cells' adc_timing_gf180.log | tail -1)"
