#!/bin/bash
cd "$(dirname "$0")"
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
echo "== DRC $(date +%T)"
timeout 1800 "$SHIM" -b -r "$DRC" -rd input=$PWD/bg134_x2.gds -rd report=$PWD/drc134_bg.lyrdb -rd topcell=BG134_X2 -rd variant=D </dev/null > drc134_bg.log 2>&1
echo "drc exit:$?"; grep -E "DRC RESULT|Total.*violation" drc134_bg.log | head
echo "== LVS $(date +%T)"
timeout 1800 "$SHIM" -b -r "$LVS" -rd input=$PWD/bg134_x2.gds -rd schematic=$PWD/bg134_x2_augmented.spice -rd topcell=BG134_X2 -rd report=$PWD/lvs134_bg.lvsdb -rd target_netlist=$PWD/extracted134_bg.cir -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true </dev/null > lvs134_bg.log 2>&1
echo "lvs exit:$?"; grep -iE "netlists match|don't match|ERROR" lvs134_bg.log | head -20
echo VERIFY134_BG_DONE
