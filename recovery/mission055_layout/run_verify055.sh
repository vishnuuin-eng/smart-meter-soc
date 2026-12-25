#!/bin/bash
cd "$(dirname "$0")"
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
for b in ota comp bias bg; do
  timeout 600 ./klayout055.sh -b -r $DRC -rd input=$PWD/${b}055.gds \
    -rd report=$PWD/drc_${b}.lyrdb -rd variant=D -rd run_mode=deep \
    </dev/null > logs/drc_${b}.log 2>&1
  echo "drc $b exit:$?"; grep -E "DRC RESULT" logs/drc_${b}.log
  timeout 600 ./klayout055.sh -b -r $LVS -rd input=$PWD/${b}055.gds -rd schematic=$PWD/${b}055_schem_augmented.spice \
    -rd report=$PWD/lvs_${b}.lvsdb -rd target_netlist=$PWD/extracted_${b}.cir \
    -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B \
    -rd mim_cap=2 -rd poly_res=1k -rd combine=true -rd top_lvl_pins=true \
    -rd check_ports=true </dev/null > logs/lvs_${b}.log 2>&1
  echo "lvs $b exit:$?"; grep -i -E "netlists match|don't match" logs/lvs_${b}.log | head -2
done
echo VERIFY_DONE
