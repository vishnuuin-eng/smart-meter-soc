#!/bin/sh
# Mission081 loader+gate integration TB runner.
# Exits nonzero on any FAIL.
set -u
cd "$(dirname "$0")/../.." || exit 1
IVL="${IVERILOG:-iverilog}"
BASE=""
command -v "$IVL" >/dev/null 2>&1 || IVL="$HOME/workspace/tools/iverilog/bin/iverilog"
[ -d "$HOME/workspace/tools/iverilog/lib/x86_64-linux-gnu/ivl" ] && \
  BASE="-B$HOME/workspace/tools/iverilog/lib/x86_64-linux-gnu/ivl"
OUT="${TMPDIR:-/tmp}/mission081_tb.vvp"
LOG="${TMPDIR:-/tmp}/mission081_tb.log"
FLASH="${TMPDIR:-/tmp}/flash081.hex"
# Mission082: self-contained ZIP support. aes128.v lives in
# meter/rtl in-tree; bundles carry a byte-identical copy in
# mission080_manifest_loader/deps/. pack_image2.py is found
# via make_flash081.py relative path (included in bundle).
AES="../rtl/aes128.v"
[ -f "$AES" ] || AES="mission080_manifest_loader/deps/aes128.v"
python3 mission080_manifest_loader/tb/make_flash081.py "$FLASH" || exit 1
"$IVL" $BASE -g2012 -Wall -o "$OUT" \
  mission069_rtlfw/rtl/boot_verify.v \
  "$AES" \
  mission080_manifest_loader/rtl/sha256_stream.v \
  mission080_manifest_loader/rtl/manifest_gate.v \
  mission080_manifest_loader/rtl/manifest_loader_glue.v \
  mission077_otp_rom/rtl/rom_verifier.v \
  mission077_otp_rom/rtl/sha256_1block.v \
  mission080_manifest_loader/tb/tb_loader_gate.v || exit 1
PATH="$HOME/workspace/tools/iverilog/bin:$PATH" \
  vvp "$OUT" "+FLASH=$FLASH" > "$LOG" 2>&1
rc=$?
cat "$LOG"
[ "$rc" -ne 0 ] && exit "$rc"
grep -q '^FAIL' "$LOG" && exit 1
grep -q '^ALL PASS' "$LOG" || exit 1
exit 0
