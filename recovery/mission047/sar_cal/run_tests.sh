#!/bin/sh
# Mission047 SAR cal: python golden-model tests + Verilog TB + lint
set -e
cd "$(dirname "$0")"
python3 -m unittest test_sar_cal_hw -v
iverilog -g2012 -o /tmp/tb_sar_offset_cal.vvp sar_offset_cal.v tb_sar_offset_cal.v
vvp /tmp/tb_sar_offset_cal.vvp | tee /tmp/tb_sar_offset_cal.log
grep -q "TB PASS" /tmp/tb_sar_offset_cal.log
verilator --lint-only -Wno-SYMRSVDWORD sar_offset_cal.v && echo "LINT OK"
