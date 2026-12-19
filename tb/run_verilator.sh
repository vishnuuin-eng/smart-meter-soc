#!/bin/bash
# Verilator regression (milestone 5am, user directive 2026-12-18):
# second-simulator check alongside Icarus. Run from project/meter/.
#   1. --lint-only -Wall on chip_top (waivers below, each justified)
#   2. --binary --timing simulation of every tb/tb_*.v, PASS/FAIL grep
# Waivers (lint): UNOPTFLAT = ring oscillators are intentional
# combinational loops (ro_entropy.v); BLKSEQ = blocking assigns
# inside the expand_c function (cpu_rv32imc.v), not sequential logic;
# DECLFILENAME = multi-module files (soc_mem.v, ro_entropy.v);
# PINCONNECTEMPTY = deliberate unconnected status/IRQ outputs at
# chip_top; UNUSEDSIGNAL/WIDTHEXPAND = reviewed 5am, benign
# (unused bus_wdata bits, zero-extension). WIDTHTRUNC stays FATAL:
# it caught the rtc/spi/uart CTRL padding slips fixed in 5am.
set -u
cd "$(dirname "$0")/.."
RTL=$(ls rtl/*.v | grep -v chip_pads | tr "\n" " ")
mkdir -p tb/verilator
fail=0

echo "== lint chip_top =="
verilator --lint-only -Wall --top-module chip_top \
  -Wno-UNOPTFLAT -Wno-BLKSEQ -Wno-DECLFILENAME -Wno-PINCONNECTEMPTY \
  -Wno-UNUSEDSIGNAL -Wno-WIDTHEXPAND \
  $RTL > tb/verilator/lint_chip_top.log 2>&1 \
  && echo "LINT PASS" || { echo "LINT FAIL"; cat tb/verilator/lint_chip_top.log; fail=1; }

declare -A HEX=(
  [tb_soc_fw]=tb/soc_fw.hex [tb_soc_dlms]=tb/soc_fw.hex
  [tb_soc_irq]=tb/soc_irq_test.hex [tb_soc_lcd]=tb/soc_lcd.hex
  [tb_soc_relay]=tb/soc_relay.hex [tb_soc_rtc]=tb/soc_rtc.hex
  [tb_soc_spi]=tb/soc_spi.hex [tb_soc_uart]=tb/soc_uart.hex
  [tb_reset_sync]=tb/soc_test.hex
)
for tbfile in tb/tb_*.v; do
  name=$(basename "$tbfile" .v)
  top=$(grep -m1 '^module' "$tbfile" | sed -E 's/module ([A-Za-z0-9_]+).*/\1/')
  def=""
  [ -n "${HEX[$name]:-}" ] && def="-DSOC_TEST_HEX='\"${HEX[$name]}\"'"
  obj="tb/verilator/obj_$name"
  if ! eval "verilator --binary --timing -j 2 --top-module $top -Wno-fatal \
        --Mdir $obj $def $tbfile $RTL" > "tb/verilator/build_$name.log" 2>&1; then
    echo "$name BUILD-FAIL (see tb/verilator/build_$name.log)"; fail=1; continue
  fi
  plus=""
  case $name in tb_robust|tb_v4) plus="+FILE=tb/samples.hex";; esac
  out=$(timeout 300 "./$obj/V$top" $plus 2>&1)
  echo "$out" > "tb/verilator/run_$name.log"
  case $name in
    # print-only legacy benches (values eyeballed in 5am results) and
    # tb_cic_bits (driven with plusargs by adc/run_cic_integration.py)
    tb_metrology|tb_mux|tb_post|tb_post_serial|tb_small|tb_v3|tb_v4|tb_robust|tb_cic_bits)
      echo "$name PRINT-ONLY/SKIP"; continue;;
  esac
  if echo "$out" | grep -qE "\bPASS\b" && ! echo "$out" | grep -qE "\bFAIL\b|ERROR"; then
    echo "$name PASS"
  else
    echo "$name FAIL/TIMEOUT (see tb/verilator/run_$name.log)"; fail=1
  fi
done
echo "== verilator regression: $([ $fail -eq 0 ] && echo ALL PASS || echo FAILURES) =="
exit $fail
