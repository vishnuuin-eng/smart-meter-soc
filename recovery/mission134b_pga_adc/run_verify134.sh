#!/bin/bash
# usage: run_verify134.sh <dir> <gds> <topcell> <augmented.spice>
cd "$(dirname "$0")/$1" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
echo "== DRC $1 $(date +%T)"
timeout 1800 "$SHIM" -b -r "$DRC" -rd input=$PWD/$2 -rd report=$PWD/drc134.lyrdb -rd topcell=$3 -rd variant=D </dev/null > drc134.log 2>&1
echo "drc exit:$?"; grep -E "DRC RESULT|Total.*violation" drc134.log | head
echo "== LVS $1 $(date +%T)"
timeout 1800 "$SHIM" -b -r "$LVS" -rd input=$PWD/$2 -rd schematic=$PWD/$4 -rd topcell=$3 -rd report=$PWD/lvs134.lvsdb -rd target_netlist=$PWD/extracted134.cir -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true </dev/null > lvs134.log 2>&1
echo "lvs exit:$?"; grep -iE "netlists match|don't match|ERROR" lvs134.log | head -20
echo "VERIFY134_DONE $1"
