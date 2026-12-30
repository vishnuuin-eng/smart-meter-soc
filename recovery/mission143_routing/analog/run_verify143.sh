#!/bin/bash
# Mission143B assembly DRC + deep LVS (GF180 variant D, 5LM, mim B)
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
timeout 3600 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog143_routed.gds -rd report=$PWD/drc143.lyrdb \
  -rd topcell=ANALOG143 -rd variant=D </dev/null > drc143.log 2>&1
echo "DRC exit:$? $(grep -E 'DRC RESULT' drc143.log | tail -1)"
timeout 3600 "$SHIM" -b -r "$LVS" -rd input=$PWD/analog143_routed.gds -rd schematic=$PWD/analog143_augmented.spice \
  -rd topcell=ANALOG143 -rd report=$PWD/lvs143.lvsdb -rd target_netlist=$PWD/extracted143.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs143.log 2>&1
echo "LVS exit:$? $(grep -iE 'netlists match|don.t match' lvs143.log | head -1)"
echo VERIFY143_DONE
