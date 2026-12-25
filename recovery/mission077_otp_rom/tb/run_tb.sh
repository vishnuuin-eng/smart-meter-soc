#!/bin/sh
# Mission077 prototype TB runner. Exits nonzero on any FAIL.
set -u
cd "$(dirname "$0")/.." || exit 1
OUT="${TMPDIR:-/tmp}/mission077_tb.vvp"
LOG="${TMPDIR:-/tmp}/mission077_tb.log"
iverilog -g2012 -Wall -o "$OUT" rtl/*.v tb/tb_otp_rom.v || exit 1
vvp "$OUT" > "$LOG" 2>&1
rc=$?
cat "$LOG"
[ "$rc" -ne 0 ] && exit "$rc"
grep -q '^FAIL' "$LOG" && exit 1
grep -q '^ALL PASS' "$LOG" || exit 1
exit 0
