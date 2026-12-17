#!/bin/sh
# GF180MCU PDK synthesis of soc_full (milestone 5d): CPU + bridge +
# soc_top metrology. Memories (imem_rom/dmem_ram) are (* blackbox *)
# macros — excluded from logic PPA, to be replaced by SRAM macros.
# Usage: sh synth_soc_full.sh  (from project/meter/synth/)
set -e
LIB=~/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__tt_025C_1v80.lib
FILES="../rtl/soc_full.v ../rtl/soc_mem.v ../rtl/cpu_rv32i.v ../rtl/soc_top.v ../rtl/metrology_v4.v ../rtl/meter_post_serial.v ../rtl/cic_decimator.v"
yosys -p "read_verilog -DSYNTH $FILES; hierarchy -top soc_full; synth -top soc_full; stat; write_verilog soc_full_generic.v" > soc_full_generic.log 2>&1
echo "generic: $(grep 'Number of cells' soc_full_generic.log | tail -1)"
yosys -p "read_verilog -DSYNTH $FILES; hierarchy -top soc_full; synth -top soc_full; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog soc_full_gf180.v" > soc_full_gf180.log 2>&1
echo "gf180: $(grep 'Chip area' soc_full_gf180.log) / $(grep 'Number of cells' soc_full_gf180.log | tail -1)"
