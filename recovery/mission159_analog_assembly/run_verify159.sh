#!/bin/bash
# Mission159 assembly DRC + deep LVS (GF180 variant D, 5LM, mim B)
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
timeout 3600 "$SHIM" -b -r "$DRC" -rd input=$PWD/analog159_routed.gds -rd report=$PWD/drc159.lyrdb \
  -rd topcell=ANALOG159 -rd variant=D </dev/null > drc159.log 2>&1
echo "DRC exit:$? $(grep -E 'DRC RESULT' drc159.log | tail -1)"
grep -E "Violated Rules" -A 40 drc159.log | head -45
timeout 3600 "$SHIM" -b -r "$LVS" -rd input=$PWD/analog159_routed.gds -rd schematic=$PWD/analog159_augmented.spice \
  -rd topcell=ANALOG159 -rd report=$PWD/lvs159.lvsdb -rd target_netlist=$PWD/extracted159.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
  -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs159.log 2>&1
echo "LVS exit:$? $(grep -iE 'netlists match|don.t match' lvs159.log | head -1)"
echo VERIFY159_DONE
