#!/bin/bash
# CP006: read-only KLayout 0.30 verification. Never installs.
# On <0.30 reports BLOCKED and does NOT re-run the crashing deck.
# Exit 0 only if: version >=0.30, ldd clean, foundry deck completes
# on cap_array.gds (exit 0, no ERROR/Heap lost, non-empty .lyrdb),
# env_check FULL PASS, qualify_env --klayout-deck PASS.
set -uo pipefail
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
. "$METER_ROOT/recovery/env_init.sh" >/dev/null
VER="$(klayout -v 2>/dev/null | head -1)"
echo "klayout resolved=$(command -v klayout || echo ABSENT) version=${VER:-none}"
case "$VER" in
  *" 0.3"*) ;;
  *) echo "BLOCKED klayout-drc: '${VER:-absent}' <0.30 crashes on gf180mcu deck (DeepShapeStore). Approved restore: bash recovery/cp006_env_security/install_klayout030.sh --i-approve-apt"
     exit 1;;
esac
if ldd "$(command -v klayout)" 2>/dev/null | grep -q 'not found'; then
  echo "FAIL ldd: unresolved shared libraries"; exit 1
fi
echo "PASS ldd clean"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/kl030_verify.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
if timeout 180 klayout -b -r "$PDK_ROOT/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc" \
     -rd input="$METER_ROOT/adc/layout/cap_array.gds" \
     -rd report="$TMP/cap_array.lyrdb" -rd topcell=cap_array \
     >"$TMP/deck.log" 2>&1 \
   && ! grep -qE 'ERROR|Heap lost' "$TMP/deck.log" \
   && [ -s "$TMP/cap_array.lyrdb" ]; then
  echo "PASS klayout-drc-deck cap_array completed, report non-empty"
else
  echo "FAIL klayout-drc-deck (log tail: $(tail -1 "$TMP/deck.log" 2>/dev/null))"
  exit 1
fi
bash "$METER_ROOT/recovery/env_check.sh" || { echo "FAIL env_check full"; exit 1; }
bash "$METER_ROOT/recovery/cp005_eda/qualify_env.sh" --klayout-deck \
  || { echo "FAIL qualify_env --klayout-deck"; exit 1; }
echo "KLAYOUT030 VERIFY PASS ($VER) — D-05 KLayout scope may close; re-run analog DRC under 0.30 before citing evidence."
