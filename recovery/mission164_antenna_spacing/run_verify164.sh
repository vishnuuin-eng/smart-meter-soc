#!/bin/bash
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
PY=~/workspace/tools/klayout030-venv/bin/python
PADSHRINK=30 "$PY" eco164.py 20 1 analog164_routed.gds
"$PY" polygon_check164.py "$PWD/analog164_routed.gds"
timeout 900 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog164_routed.gds -rd report=$PWD/drc164.lyrdb \
  -rd topcell=ANALOG164 -rd variant=D </dev/null > drc164.log 2>&1
echo "DRC exit:$? $(grep -E 'DRC RESULT' drc164.log | tail -1)"
"$PY" classify_drc164.py
timeout 900 "$SHIM" -b -r "$LVS" -rd input=$PWD/analog164_routed.gds -rd schematic=$PWD/analog164_augmented.spice \
  -rd topcell=ANALOG164 -rd report=$PWD/lvs164.lvsdb -rd target_netlist=$PWD/extracted164.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs164.log 2>&1
echo "LVS exit:$? $(grep -iE 'netlists match|don.t match' lvs164.log | head -1)"
echo VERIFY164_DONE
