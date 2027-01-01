#!/bin/bash
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
PY=~/workspace/tools/klayout030-venv/bin/python
$PY eco166.py "$PWD/analog166_routed.gds"
"$PY" polygon_check166.py "$PWD/analog166_routed.gds"
timeout 900 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog166_routed.gds -rd report=$PWD/drc166.lyrdb \
  -rd topcell=ANALOG166 -rd variant=D </dev/null > drc166.log 2>&1
echo "DRC exit:$? $(grep -E 'DRC RESULT' drc166.log | tail -1) items:$(grep -c '<item>' drc166.lyrdb)"
"$PY" classify_drc166.py
timeout 900 "$SHIM" -b -r "$LVS" -rd input=$PWD/analog166_routed.gds -rd schematic=$PWD/analog166_augmented.spice \
  -rd topcell=ANALOG166 -rd report=$PWD/lvs166.lvsdb -rd target_netlist=$PWD/extracted166.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs166.log 2>&1
echo "LVS1 exit:$? $(grep -iE 'netlists match|don.t match' lvs166.log | head -1)"
python3 make_spice166.py
timeout 900 "$SHIM" -b -r "$LVS" -rd input=$PWD/analog166_routed.gds -rd schematic=$PWD/analog166_augmented.spice \
  -rd topcell=ANALOG166 -rd report=$PWD/lvs166.lvsdb -rd target_netlist=$PWD/extracted166.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs166.log 2>&1
echo "LVS exit:$? $(grep -iE 'netlists match|don.t match' lvs166.log | head -1)"
python3 audit166.py analog166_augmented.spice extracted166.cir ANALOG166
echo VERIFY166_DONE
