#!/bin/sh
# GF180MCU synthesis of boot_loader + chip_top delta (milestone 5aa).
# 3.3 V library gf180mcu_as_sc_mcu7t3v3 tt (matches PnR, 5z).
# Usage: sh synth_boot.sh (from synth/); yosys from pnr venv shim.
set -e
export PATH="$HOME/workspace/tools/pnr-venv/bin:$PATH"
LIB=$HOME/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib
yosys -p "read_verilog ../rtl/boot_loader.v; hierarchy -top boot_loader; synth -top boot_loader; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog boot_loader_gf180.v" > boot_loader_gf180.log 2>&1
echo "boot_loader gf180: $(grep 'Chip area' boot_loader_gf180.log) / $(grep 'Number of cells' boot_loader_gf180.log | tail -1)"
FILES="../rtl/chip_top.v ../rtl/adc_timing.v ../rtl/soc_full.v ../rtl/soc_mem.v ../rtl/boot_loader.v ../rtl/cpu_rv32imc.v ../rtl/soc_top.v ../rtl/metrology_v4.v ../rtl/meter_post_serial.v ../rtl/cic_decimator.v ../rtl/rtc.v ../rtl/uart.v ../rtl/spi.v ../rtl/lcd.v ../rtl/relay.v"
# GF180_SRAM_MACRO needs the macro blackbox; use SYNTH (memories tied
# off) -- logic-only area, comparable to the 5z 29,496-cell synth
# minus macro instances. Boot delta = chip_top now vs 5z number is
# NOT apples-to-apples (different memory treatment); boot_loader
# alone above is the clean delta.
yosys -p "read_verilog -DSYNTH $FILES; hierarchy -top chip_top; synth -top chip_top; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB" > chip_top_boot_gf180.log 2>&1
echo "chip_top logic-only gf180: $(grep 'Chip area' chip_top_boot_gf180.log) / $(grep 'Number of cells' chip_top_boot_gf180.log | tail -1)"
