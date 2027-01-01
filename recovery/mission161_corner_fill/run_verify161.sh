#!/bin/bash
# Mission161: corner-fill DRC -> spacing notch -> final DRC + deep LVS
# (GF180 variant D, 5LM, mim B). Prereq: corner161.py already run
# (analog161_corner.gds). No density fill by scope.
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
PY=~/workspace/tools/klayout030-venv/bin/python
timeout 600 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog161_corner.gds -rd report=$PWD/drc161_corner.lyrdb \
  -rd topcell=ANALOG161 -rd variant=D </dev/null > drc161_corner.log 2>&1
echo "CORNER DRC exit:$? $(grep -E 'DRC RESULT' drc161_corner.log | tail -1)"
"$PY" spacing161.py 0.08 "$PWD/analog161_routed.gds"
timeout 600 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog161_routed.gds -rd report=$PWD/drc161.lyrdb \
  -rd topcell=ANALOG161 -rd variant=D </dev/null > drc161.log 2>&1
echo "FINAL DRC exit:$? $(grep -E 'DRC RESULT' drc161.log | tail -1)"
grep -E "Violated Rules" -A 30 drc161.log | head -32
timeout 600 "$SHIM" -b -r "$LVS" -rd input=$PWD/analog161_routed.gds -rd schematic=$PWD/analog161_augmented.spice \
  -rd topcell=ANALOG161 -rd report=$PWD/lvs161.lvsdb -rd target_netlist=$PWD/extracted161.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs161.log 2>&1
echo "LVS exit:$? $(grep -iE 'netlists match|don.t match' lvs161.log | head -1)"
echo VERIFY161_DONE
