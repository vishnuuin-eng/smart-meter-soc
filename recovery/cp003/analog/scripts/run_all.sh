#!/bin/bash
# CP003-07 bounded analog layout run: primitives + connected cap array,
# fresh Magic DRC, netgen LVS vs CP002 golden, KLayout DRC, cap ratio.
set -uo pipefail
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
. "$METER_ROOT/recovery/env_init.sh" >/dev/null
HERE="$METER_ROOT/recovery/cp003/analog"
mkdir -p "$HERE/layout_test" "$HERE/logs"
cd "$HERE/layout_test" || exit 1
rm -f ./*.mag ./*.gds ./*.ext ./*.spice ./*.lyrdb ./*.log
RC="$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"
timeout 180 magic -dnull -noconsole -rcfile "$RC" \
  "$HERE/scripts/make_primitives_ported.tcl" \
  > "$HERE/logs/make_primitives_ported.log" 2>&1
grep -E "PRIM .* DONE|PRIMITIVES_PORTED_DONE" "$HERE/logs/make_primitives_ported.log"
timeout 180 magic -dnull -noconsole -rcfile "$RC" \
  "$HERE/scripts/make_cap_array_connected.tcl" \
  > "$HERE/logs/make_cap_array_connected.log" 2>&1
grep -E "CAP_ARRAY_CONN_DONE" "$HERE/logs/make_cap_array_connected.log"
timeout 180 magic -dnull -noconsole -rcfile "$RC" \
  "$HERE/scripts/verify_drc.tcl" > "$HERE/logs/verify_drc.log" 2>&1
grep -E "VERIFY_DRC|Total DRC errors" "$HERE/logs/verify_drc.log"
bash "$HERE/scripts/run_layout_lvs.sh" 2>&1 | tee "$HERE/logs/layout_lvs_klayout.log"
"$METER_SYS_PYTHON" "$HERE/scripts/cap_ratio.py" | tee "$HERE/logs/cap_ratio.log"
