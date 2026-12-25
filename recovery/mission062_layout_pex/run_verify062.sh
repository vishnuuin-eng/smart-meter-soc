#!/bin/bash
cd "$(dirname "$0")"
KL=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission055_layout/klayout055.sh
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
for b in "$@"; do
  timeout 900 $KL -b -r $DRC -rd input=$PWD/${b}062.gds \
    -rd report=$PWD/drc_${b}.lyrdb -rd variant=D -rd run_mode=deep \
    </dev/null > logs/drc_${b}.log 2>&1
  echo "drc $b exit:$?"; grep -E "DRC RESULT|Total violations" logs/drc_${b}.log
  timeout 900 $KL -b -r $LVS -rd input=$PWD/${b}062.gds -rd schematic=$PWD/${b}062_schem.spice \
    -rd report=$PWD/lvs_${b}.lvsdb -rd target_netlist=$PWD/extracted_${b}.cir \
    -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B \
    -rd mim_cap=2 -rd poly_res=1k -rd combine=true -rd top_lvl_pins=true \
    -rd check_ports=true </dev/null > logs/lvs_${b}.log 2>&1
  echo "lvs $b exit:$?"; grep -i -E "netlists match|don't match|ERROR" logs/lvs_${b}.log | head -3
done
echo VERIFY062_DONE
