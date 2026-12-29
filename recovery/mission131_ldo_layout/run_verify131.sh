#!/bin/bash
cd "$(dirname "$0")"
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
echo "== DRC $(date +%T)"
timeout 1800 "$SHIM" -b -r "$DRC" -rd input=$PWD/ldo131.gds -rd report=$PWD/drc131.lyrdb -rd topcell=LDO131 -rd variant=D </dev/null > drc131.log 2>&1
echo "drc exit:$?"; grep -E "DRC RESULT|Total.*violation" drc131.log | head
echo "== LVS $(date +%T)"
timeout 1800 "$SHIM" -b -r "$LVS" -rd input=$PWD/ldo131.gds -rd schematic=$PWD/ldo131_augmented.spice -rd topcell=LDO131 -rd report=$PWD/lvs131.lvsdb -rd target_netlist=$PWD/extracted131.cir -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true </dev/null > lvs131.log 2>&1
echo "lvs exit:$?"; grep -iE "netlists match|don't match|ERROR" lvs131.log | head -20
echo VERIFY131_DONE
