#!/bin/bash
# Mission118 DAC verify: DRC variant B (4LM, mim B) + LVS direct deck
# (metal_level=4LM mim_option=B poly_res=3k) matching drawn M3/M4 MIM
# and ppolyf_u_3k devices. Production HOLD.
cd "$(dirname "$0")"
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
for c in const ptat; do
  if [ "$c" = const ]; then CELL=BG118_DAC_CONST; else CELL=BG118_DAC_PTAT; fi
  echo "== DRC $c $(date +%T)"
  timeout 900 "$SHIM" -b -r "$DRC" -rd input=$PWD/bg118_dac.gds \
    -rd report=$PWD/drc_${c}.lyrdb -rd topcell=$CELL -rd variant=B \
    </dev/null > drc_${c}.log 2>&1
  echo "drc $c exit:$?"; grep -E "DRC RESULT" drc_${c}.log
  echo "== LVS $c $(date +%T)"
  timeout 900 "$SHIM" -b -r "$LVS" -rd input=$PWD/bg118_dac.gds \
    -rd schematic=$PWD/bg118_dac_${c}_augmented.spice \
    -rd topcell=$CELL -rd report=$PWD/lvs_${c}.lvsdb -rd target_netlist=$PWD/extracted_${c}.cir \
    -rd run_mode=deep -rd metal_top=11K -rd metal_level=4LM \
    -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k -rd combine=true \
    -rd top_lvl_pins=true -rd check_ports=true \
    </dev/null > lvs_${c}.log 2>&1
  echo "lvs $c exit:$?"; grep -iE "netlists match|don't match" lvs_${c}.log
done
echo VERIFY118_DAC_DONE
