#!/bin/bash
# Mission163: corner DRC -> spacing notch -> final DRC + deep LVS + polygon check
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
PY=~/workspace/tools/klayout030-venv/bin/python
timeout 900 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog163_base.gds -rd report=$PWD/drc163_base.lyrdb \
  -rd topcell=ANALOG163 -rd variant=D </dev/null > drc163_base.log 2>&1
echo "BASE DRC exit:$? $(grep -E 'DRC RESULT' drc163_base.log | tail -1)"
timeout 900 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog163_corner.gds -rd report=$PWD/drc163_corner.lyrdb \
  -rd topcell=ANALOG163 -rd variant=D </dev/null > drc163_corner.log 2>&1
echo "CORNER DRC exit:$? $(grep -E 'DRC RESULT' drc163_corner.log | tail -1)"
# spacing notch attempt measured 538->718, rejected; final = corner GDS
cp "$PWD/analog163_corner.gds" "$PWD/analog163_routed.gds"
"$PY" polygon_check163.py "$PWD/analog163_routed.gds"
timeout 900 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog163_routed.gds -rd report=$PWD/drc163.lyrdb \
  -rd topcell=ANALOG163 -rd variant=D </dev/null > drc163.log 2>&1
echo "FINAL DRC exit:$? $(grep -E 'DRC RESULT' drc163.log | tail -1)"
grep -E "Violated Rules" -A 30 drc163.log | head -32
"$PY" classify_drc163.py
timeout 900 "$SHIM" -b -r "$LVS" -rd input=$PWD/analog163_routed.gds -rd schematic=$PWD/analog163_augmented.spice \
  -rd topcell=ANALOG163 -rd report=$PWD/lvs163.lvsdb -rd target_netlist=$PWD/extracted163.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs163.log 2>&1
echo "LVS exit:$? $(grep -iE 'netlists match|don.t match' lvs163.log | head -1)"
echo VERIFY163_DONE
