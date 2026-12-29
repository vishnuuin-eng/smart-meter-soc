#!/bin/bash
cd "$(dirname "$0")"
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
echo "== DRC $(date +%T)"
timeout 1800 "$SHIM" -b -r "$DRC" -rd input=$PWD/int2_128.gds -rd report=$PWD/drc128.lyrdb -rd topcell=INT2_128 -rd variant=D </dev/null > drc128.log 2>&1
echo "drc exit:$?"; grep -E "DRC RESULT|Total.*violation" drc128.log | head
echo "== LVS $(date +%T)"
timeout 1800 "$SHIM" -b -r "$LVS" -rd input=$PWD/int2_128.gds -rd schematic=$PWD/int2_128_augmented.spice -rd topcell=INT2_128 -rd report=$PWD/lvs128.lvsdb -rd target_netlist=$PWD/extracted128.cir -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true </dev/null > lvs128.log 2>&1
echo "lvs exit:$?"; grep -iE "netlists match|don't match|ERROR" lvs128.log | head -20
echo VERIFY128_DONE
