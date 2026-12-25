#!/bin/sh
# Mission080 TB runner. Exits nonzero on any FAIL.
set -u
cd "$(dirname "$0")/../.." || exit 1
IVL="${IVERILOG:-iverilog}"
BASE=""
command -v "$IVL" >/dev/null 2>&1 || IVL="$HOME/workspace/tools/iverilog/bin/iverilog"
[ -d "$HOME/workspace/tools/iverilog/lib/x86_64-linux-gnu/ivl" ] && \
  BASE="-B$HOME/workspace/tools/iverilog/lib/x86_64-linux-gnu/ivl"
OUT="${TMPDIR:-/tmp}/mission080_tb.vvp"
LOG="${TMPDIR:-/tmp}/mission080_tb.log"
"$IVL" $BASE -g2012 -Wall -o "$OUT" \
  mission080_manifest_loader/rtl/sha256_stream.v \
  mission080_manifest_loader/rtl/manifest_gate.v \
  mission077_otp_rom/rtl/rom_verifier.v \
  mission077_otp_rom/rtl/sha256_1block.v \
  mission080_manifest_loader/tb/tb_manifest_gate.v || exit 1
PATH="$HOME/workspace/tools/iverilog/bin:$PATH" vvp "$OUT" > "$LOG" 2>&1
rc=$?
cat "$LOG"
[ "$rc" -ne 0 ] && exit "$rc"
grep -q '^FAIL' "$LOG" && exit 1
grep -q '^ALL PASS' "$LOG" || exit 1
exit 0
