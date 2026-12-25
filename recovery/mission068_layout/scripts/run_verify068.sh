#!/bin/bash
cd "$(dirname "$0")/.."
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
for b in core frame; do
  echo "== DRC $b $(date +%T)"
  timeout 900 ./scripts/klayout068.sh -b -r $DRC -rd input=$PWD/muxcgaota068_${b}.gds \
    -rd report=$PWD/drc_${b}.lyrdb -rd variant=D -rd run_mode=deep \
    </dev/null > logs/drc_${b}.log 2>&1
  echo "drc $b exit:$?"; grep -E "DRC RESULT|violations" logs/drc_${b}.log | head -5
done
echo "== LVS core $(date +%T)"
timeout 900 ./scripts/klayout068.sh -b -r $LVS -rd input=$PWD/muxcgaota068_core.gds \
  -rd schematic=$PWD/muxcgaota068_schem_augmented.spice \
  -rd report=$PWD/lvs_core.lvsdb -rd target_netlist=$PWD/extracted068.cir \
  -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B \
  -rd mim_cap=2 -rd poly_res=1k -rd combine=true -rd top_lvl_pins=true \
  -rd check_ports=true </dev/null > logs/lvs_core.log 2>&1
echo "lvs exit:$?"; grep -i -E "netlists match|don't match|ERROR" logs/lvs_core.log | head -5
echo VERIFY068_DONE
