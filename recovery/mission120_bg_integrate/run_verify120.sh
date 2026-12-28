#!/bin/bash
# Mission120 verify: DRC variant D (5LM mim-B 11K) + LVS 5LM
cd "$(dirname "$0")"
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
echo "== DRC $(date +%T)"
timeout 1800 "$SHIM" -b -r "$DRC" -rd input=$PWD/bg120_x2.gds \
  -rd report=$PWD/drc120.lyrdb -rd topcell=BG120_X2 -rd variant=D \
  </dev/null > drc120.log 2>&1
echo "drc exit:$?"; grep -E "DRC RESULT|Total.*violation" drc120.log | head
echo "== LVS $(date +%T)"
timeout 1800 "$SHIM" -b -r "$LVS" -rd input=$PWD/bg120_x2.gds \
  -rd schematic=$PWD/bg120_x2_augmented.spice \
  -rd topcell=BG120_X2 -rd report=$PWD/lvs120.lvsdb \
  -rd target_netlist=$PWD/extracted120.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM \
  -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k -rd combine=true \
  -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs120.log 2>&1
echo "lvs exit:$?"; grep -iE "netlists match|don't match|ERROR" lvs120.log | head -n 20
echo VERIFY120_DONE
echo "== DRC variant B (4LM native block stack, M5 unchecked) $(date +%T)"
timeout 1800 "$SHIM" -b -r "$DRC" -rd input=$PWD/bg120_x2.gds \
  -rd report=$PWD/drc120_varB.lyrdb -rd topcell=BG120_X2 -rd variant=B \
  </dev/null > drc120_varB.log 2>&1
echo "drcB exit:$?"; grep -E "DRC RESULT" drc120_varB.log
echo "== LVS variant B 4LM (M5 routing ignored by extraction) $(date +%T)"
timeout 1800 "$SHIM" -b -r "$LVS" -rd input=$PWD/bg120_x2.gds \
  -rd schematic=$PWD/bg120_x2_augmented.spice \
  -rd topcell=BG120_X2 -rd report=$PWD/lvs120_varB.lvsdb \
  -rd target_netlist=$PWD/extracted120_varB.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=4LM \
  -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k -rd combine=true \
  -rd top_lvl_pins=true -rd check_ports=true \
  </dev/null > lvs120_varB.log 2>&1
echo "lvsB exit:$?"; grep -iE "netlists match|don't match" lvs120_varB.log
echo VERIFY120_ALL_DONE
