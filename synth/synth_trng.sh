#!/bin/sh
# GF180MCU synthesis of trng + ro_entropy (milestone 5al).
# 3.3 V library gf180mcu_as_sc_mcu7t3v3 tt (matches PnR, 5z).
# Usage: sh synth_trng.sh (from synth/); yosys from pnr venv shim.
set -e
export PATH="$HOME/workspace/tools/pnr-venv/bin:$PATH"
LIB=$HOME/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib
yosys -p "read_verilog ../rtl/trng.v; hierarchy -top trng; synth -top trng; dfflibmap -liberty $LIB; abc -liberty $LIB; stat -liberty $LIB; write_verilog trng_gf180.v" > trng_gf180.log 2>&1
echo "trng gf180: $(grep 'Chip area' trng_gf180.log) / $(grep 'Number of cells' trng_gf180.log | tail -1)"
yosys -p "read_verilog ../rtl/ro_entropy.v; hierarchy -top ro_entropy; synth -top ro_entropy; abc -liberty $LIB; stat -liberty $LIB" > ro_entropy_gf180.log 2>&1
echo "ro_entropy log tail:"; tail -20 ro_entropy_gf180.log
