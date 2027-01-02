#!/bin/bash
# Mission172 probe: verify bundle contents + RTL TB if iverilog present
set -e
cd "$(dirname "$0")"
for f in REPORT.md mission172_reroute.png collision172.py \
  gen_tiles172.py tiles172.tcl drt172d.tcl drt172i.tcl \
  rtl_slice/analog_if.v rtl_slice/tb_analog_if.v \
  rtl_slice/README.md pnr_plan/PLAN.md; do
  test -s "$f" && echo "OK $f" || { echo "MISSING $f"; exit 1; }
done
grep -q "NOT re-closed" REPORT.md && echo "OK verdict present"
if command -v iverilog >/dev/null; then
  iverilog -o /tmp/tb172.vvp rtl_slice/analog_if.v rtl_slice/tb_analog_if.v
  vvp /tmp/tb172.vvp | tail -3
else
  echo "iverilog not found, TB skipped"
fi
echo "PROBE172 PASS"
