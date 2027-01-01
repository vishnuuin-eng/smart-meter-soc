#!/bin/bash
# Mission158 assembly DRC + deep LVS (GF180 variant D, 5LM, mim B)
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
timeout 3600 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog158_routed.gds -rd report=$PWD/drc158.lyrdb \
  -rd topcell=ANALOG158 -rd variant=D </dev/null > drc158.log 2>&1
echo "DRC exit:$? $(grep -E 'DRC RESULT' drc158.log | tail -1)"
grep -E "Violated Rules" -A 40 drc158.log | head -45
timeout 3600 "$SHIM" -b -r "$LVS" -rd input=$PWD/analog158_routed.gds -rd schematic=$PWD/analog158_augmented.spice \
  -rd topcell=ANALOG158 -rd report=$PWD/lvs158.lvsdb -rd target_netlist=$PWD/extracted158.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs158.log 2>&1
echo "LVS exit:$? $(grep -iE 'netlists match|don.t match' lvs158.log | head -1)"
echo VERIFY158_DONE
