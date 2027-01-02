#!/bin/bash
# Mission172 digital reroute driver. SERIAL ONLY (4 cores, ~2.5GB peak
# per OpenROAD, VM 7GB - parallel children already contend).
# Usage: run172.sh <probe|grt|route|continue|antenna|sta> [variant]
# Env passthrough: M172_IN_ODB M172_OUT M172_LAYERS M172_GUARD_UM
#   M172_OBS_API M172_GRT_ADJ M172_FROM_GRT M172_SEED M172_WRITE_DEF
# Examples:
#   run172.sh probe stepped
#   run172.sh grt stepped
#   M172_GRT_ADJ="0 0.5 0.3 0 0" M172_OUT=.../stepped_grt_adj run172.sh grt stepped
#   M172_FROM_GRT=1 M172_IN_ODB=.../stepped_grt/chip_pads_grt.odb run172.sh route stepped
#   run172.sh antenna stepped   # repeat until antenna_after.rpt empty,
#                               # feeding previous routed ODB via M172_IN_ODB
#   M172_IN_ODB=.../chip_pads_routed.odb run172.sh sta stepped
set -euo pipefail
STAGE="${1:?stage required}"; VARIANT="${2:-stepped}"
M="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
PLAN="$M/recovery/mission172_digital_reroute/pnr_plan"
OR="$HOME/workspace/tools/pnr-venv/bin/openroad"
export M172_STAGE="$STAGE" M172_VARIANT="$VARIANT"
: "${M172_OUT:=$M/recovery/mission172_digital_reroute/${VARIANT}_${STAGE}}"
export M172_OUT
mkdir -p "$M172_OUT"
echo "== Mission172 $STAGE variant=$VARIANT out=$M172_OUT"
"$OR" -version
if [ "$STAGE" = "sta" ]; then
  : "${M172_IN_ODB:?set M172_IN_ODB to final routed ODB}"
  for c in tt ss ff; do
    echo "== STA $c"
    M172_ODB="$M172_IN_ODB" M172_CORNER="$c" \
      timeout 1800 "$OR" -exit -no_splash "$PLAN/sta172.tcl" \
      2>&1 | tee "$M172_OUT/sta172_$c.log"
    grep "^STA172" "$M172_OUT/sta172_$c.log"
  done
else
  timeout 7200 "$OR" -exit -no_splash "$PLAN/run172.tcl" \
    2>&1 | tee "$M172_OUT/${STAGE}172.log"
fi
echo "== done $STAGE; outputs:"; ls -lh "$M172_OUT"
