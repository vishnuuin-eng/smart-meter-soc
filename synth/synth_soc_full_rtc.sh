#!/bin/sh
# GF180MCU PDK synthesis of soc_full with RTC (milestone 5q): cpu_rv32imc
# + metrology soc_top + rtc.v. Memories blackbox macros.
# Usage: sh synth_soc_full_rtc.sh  (from synth/)
set -e
LIB=~/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__tt_025C_1v80.lib
FILES="../rtl/soc_full.v ../rtl/soc_mem.v ../rtl/cpu_rv32imc.v ../rtl/soc_top.v ../rtl/metrology_v4.v ../rtl/meter_post_serial.v ../rtl/cic_decimator.v ../rtl/rtc.v"
yosys -p "read_verilog -DSYNTH $FILES; hierarchy -top soc_full; synth -top soc_full; stat; write_verilog soc_full_rtc_generic.v" > soc_full_rtc_generic.log 2>&1
echo "generic: $(grep 'Number of cells' soc_full_rtc_generic.log | tail -1)"
yosys -p "read_verilog -DSYNTH $FILES; hierarchy -top soc_full; synth -top soc_full; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog soc_full_rtc_gf180.v" > soc_full_rtc_gf180.log 2>&1
echo "gf180: $(grep 'Chip area' soc_full_rtc_gf180.log) / $(grep 'Number of cells' soc_full_rtc_gf180.log | tail -1)"
# RTC alone for its own PPA line
yosys -p "read_verilog -DSYNTH ../rtl/rtc.v; hierarchy -top rtc; synth -top rtc; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog rtc_gf180.v" > rtc_gf180.log 2>&1
echo "rtc alone gf180: $(grep 'Chip area' rtc_gf180.log) / $(grep 'Number of cells' rtc_gf180.log | tail -1)"
