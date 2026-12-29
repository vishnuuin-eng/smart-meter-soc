#!/bin/bash
cd "$(dirname "$0")"
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
echo "== DRC $(date +%T)"
timeout 1800 "$SHIM" -b -r "$DRC" -rd input=$PWD/pga123.gds -rd report=$PWD/drc123.lyrdb -rd topcell=PGA123 -rd variant=D </dev/null > drc123.log 2>&1
echo "drc exit:$?"; grep -E "DRC RESULT|Total.*violation" drc123.log | head
echo "== LVS $(date +%T)"
timeout 1800 "$SHIM" -b -r "$LVS" -rd input=$PWD/pga123.gds -rd schematic=$PWD/pga123_augmented.spice -rd topcell=PGA123 -rd report=$PWD/lvs123.lvsdb -rd target_netlist=$PWD/extracted123.cir -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true </dev/null > lvs123.log 2>&1
echo "lvs exit:$?"; grep -iE "netlists match|don't match|ERROR" lvs123.log | head -20
echo VERIFY123_DONE
