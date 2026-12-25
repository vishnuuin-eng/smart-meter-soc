#!/bin/bash
cd "$(dirname "$0")"
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
KL=~/workspace/tools/klayout030
for b in aux pga driver int ref ldo; do
  for suf in "" "_fill"; do
    timeout 600 $KL -b -r $DRC -rd input=$PWD/${b}058${suf}.gds \
      -rd report=$PWD/drc_${b}${suf}.lyrdb -rd variant=D -rd run_mode=deep \
      </dev/null > logs/drc_${b}${suf}.log 2>&1
    echo "drc $b$suf exit:$?"; grep -E "DRC RESULT" logs/drc_${b}${suf}.log
    grep -E "violation\(s\)" logs/drc_${b}${suf}.log | head -n 30
  done
  timeout 600 $KL -b -r $LVS -rd input=$PWD/${b}058.gds -rd schematic=$PWD/${b}058_schem_augmented.spice \
    -rd report=$PWD/lvs_${b}.lvsdb -rd target_netlist=$PWD/extracted_${b}.cir \
    -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B \
    -rd mim_cap=2 -rd poly_res=1k -rd combine=true -rd top_lvl_pins=true \
    -rd check_ports=true </dev/null > logs/lvs_${b}.log 2>&1
  echo "lvs $b exit:$?"; grep -i -E "netlists match|don't match" logs/lvs_${b}.log | head -2
done
echo VERIFY_DONE
