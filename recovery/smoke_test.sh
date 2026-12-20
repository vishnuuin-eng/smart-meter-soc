#!/bin/bash
# Baseline smoke (M0.3, hardened CP002-04). A failed step can never be hidden
# by a pipeline or a success print: set -euo pipefail, every step asserts its
# marker/value, SMOKE PASS prints only after ALL steps pass.
# Usage: bash recovery/smoke_test.sh [--core]
#   default FULL: env_check full gate + metrology + overlay + tb_soc_fw.
#   --core: env_check --core (magic/klayout-drc excluded) and the final line
#           says CORE ONLY -- it is not a full smoke pass.
set -euo pipefail
MODE=full; [ "${1:-}" = "--core" ] && MODE=core
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
cd "$METER_ROOT"
# shellcheck disable=SC1091
. recovery/env_init.sh >/dev/null
TMP="$(mktemp -d "${TMPDIR:-/tmp}/smoke.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

echo "[1] env readiness gate ($MODE)"
if [ "$MODE" = core ]; then bash recovery/env_check.sh --core; else bash recovery/env_check.sh; fi

echo "[2] metrology reference model (exact values asserted)"
"$METER_SYS_PYTHON" metrology_model.py > "$TMP/metrology.log"
grep -q "PF set 1.0: P=2300.00W" "$TMP/metrology.log"
grep -q "PF set 0.8: P=1840.00W" "$TMP/metrology.log"
grep -q "PF set 0.5: P=1150.00W" "$TMP/metrology.log"
cat "$TMP/metrology.log"

echo "[3] firmware host overlay test"
gcc -DOVERLAY_HOST_TEST -I fw fw/overlay_test.c fw/overlay.c fw/dlms_profile.c -o "$TMP/overlay_test"
"$TMP/overlay_test" | tee "$TMP/overlay.log"
grep -qiE "pass|ok" "$TMP/overlay.log"

echo "[4] firmware size within 16 KB imem"
size="$(wc -c < fw/soc_fw.bin)"; echo "fw/soc_fw.bin = $size B (spare $((16384-size)) B)"
[ "$size" -gt 0 ] && [ "$size" -le 16384 ]

echo "[5] tb_soc_fw on current firmware hex (iverilog wrapper, timeout 300s)"
# RTL list mirrors tb/run_verilator.sh (all rtl/*.v except chip_pads);
# tb_soc_fw.v header list is stale (missing lcd/relay/aes128/trng -- CP002-04).
RTL="$(ls rtl/*.v | grep -v chip_pads)"
timeout 120 iverilog -DSOC_TEST_HEX='"tb/soc_fw.hex"' -o "$TMP/sim_socfw" tb/tb_soc_fw.v $RTL
timeout 300 vvp "$TMP/sim_socfw" > "$TMP/tb_soc_fw.log" 2>&1
grep -q "SOC_FW TEST PASS" "$TMP/tb_soc_fw.log"
! grep -qE "^FAIL:|TEST FAIL" "$TMP/tb_soc_fw.log"
tail -5 "$TMP/tb_soc_fw.log"

if [ "$MODE" = core ]; then echo "SMOKE CORE ONLY PASS (magic/klayout-drc not exercised)"
else echo "SMOKE FULL PASS"; fi
