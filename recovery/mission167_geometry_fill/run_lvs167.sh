#!/bin/bash
# usage: run_lvs167.sh gds topcell tag
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
sed "s/ANALOG166/$2/g" ../mission166_lvs_audit/analog166_augmented.spice > analog167_augmented.spice
timeout 900 "$SHIM" -b -r "$LVS" -rd input=$1 -rd schematic=$PWD/analog167_augmented.spice \
  -rd topcell=$2 -rd report=$PWD/lvs$3.lvsdb -rd target_netlist=$PWD/extracted$3.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs$3.log 2>&1
echo "LVS$3 exit:$? $(grep -iE 'netlists match|don.t match' lvs$3.log | head -1)"
