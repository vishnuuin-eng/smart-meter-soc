#!/bin/bash
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
PY=~/workspace/tools/klayout030-venv/bin/python
# rebuild final from Mission164 in 3 measured stages
$PY eco165.py ../mission164_antenna_spacing/analog164_routed.gds ../mission164_antenna_spacing/drc164.lyrdb both stage1.gds
bash run_drc165.sh stage1
SPLIT=1 EXT=0.2 $PY eco165.py stage1.gds drc_stage1.lyrdb both stage2.gds
bash run_drc165.sh stage2
SPLIT=1 EXT=0.2 $PY eco165.py stage2.gds drc_stage2.lyrdb both analog165_routed.gds
"$PY" polygon_check165.py "$PWD/analog165_routed.gds"
timeout 900 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog165_routed.gds -rd report=$PWD/drc165.lyrdb \
  -rd topcell=ANALOG165 -rd variant=D </dev/null > drc165.log 2>&1
echo "DRC exit:$? $(grep -E 'DRC RESULT' drc165.log | tail -1)"
"$PY" classify_drc165.py
timeout 900 "$SHIM" -b -r "$LVS" -rd input=$PWD/analog165_routed.gds -rd schematic=$PWD/analog165_augmented.spice \
  -rd topcell=ANALOG165 -rd report=$PWD/lvs165.lvsdb -rd target_netlist=$PWD/extracted165.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs165.log 2>&1
echo "LVS exit:$? $(grep -iE 'netlists match|don.t match' lvs165.log | head -1)"
echo VERIFY165_DONE
