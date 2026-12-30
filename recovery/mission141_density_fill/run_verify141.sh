#!/bin/bash
# Mission141 DRC+LVS on fill GDS variants. Usage: run_verify141.sh [BLOCK...]
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
LVS=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs
REC=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery
declare -A GDS=( [BG]=bg140_x2_fill141.gds [LDO]=ldo140_fill141.gds [PGA]=pga134_fill141.gds \
 [INT1]=int1_134_fill141.gds [INT2]=int2_134_fill141.gds [COMP]=comp134_fill141.gds \
 [POR]=por134_fill141.gds [BIAS]=bias134_fill141.gds [CLK]=clk134_fill141.gds )
declare -A TOP=( [BG]=BG140_X2 [LDO]=LDO140 [PGA]=PGA134 [INT1]=INT1_134 [INT2]=INT2_134 \
 [COMP]=COMP134 [POR]=POR134 [BIAS]=BIAS134 [CLK]=CLK134 )
declare -A AUG=( [BG]=$REC/mission140_bg_shield/bg140_x2_augmented.spice \
 [LDO]=$REC/mission140_ldo_fix/ldo140_augmented.spice \
 [PGA]=$REC/mission134b_pga_adc/pga/pga134_augmented.spice \
 [INT1]=$REC/mission134b_pga_adc/int1/int1_134_augmented.spice \
 [INT2]=$REC/mission134b_pga_adc/int2/int2_134_augmented.spice \
 [COMP]=$REC/mission134b_pga_adc/comp/comp134_augmented.spice \
 [POR]=$REC/mission134c_shared_floorplan/por/por134_augmented.spice \
 [BIAS]=$REC/mission134c_shared_floorplan/bias/bias134_augmented.spice \
 [CLK]=$REC/mission134c_shared_floorplan/clock/clk134_augmented.spice )
run_one() {
  local b=$1
  timeout 1800 "$SHIM" -b -r "$DRC" -rd input=$PWD/${GDS[$b]} -rd report=$PWD/drc141_$b.lyrdb \
    -rd topcell=${TOP[$b]} -rd variant=D </dev/null > drc141_$b.log 2>&1
  echo "DRC $b exit:$? $(grep -E 'DRC RESULT' drc141_$b.log | tail -1)"
  timeout 1800 "$SHIM" -b -r "$LVS" -rd input=$PWD/${GDS[$b]} -rd schematic=${AUG[$b]} \
    -rd topcell=${TOP[$b]} -rd report=$PWD/lvs141_$b.lvsdb -rd target_netlist=$PWD/extracted141_$b.cir \
    -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B -rd mim_cap=2 \
    -rd poly_res=3k -rd combine=true -rd top_lvl_pins=true -rd check_ports=true \
    </dev/null > lvs141_$b.log 2>&1
  echo "LVS $b exit:$? $(grep -iE 'netlists match|don.t match' lvs141_$b.log | head -1)"
}
export SHIM DRC LVS REC
export -f run_one
# associative arrays do not export; run sequentially in background subshells of this script
BLOCKS=${@:-BG LDO PGA INT1 INT2 COMP POR BIAS CLK}
for b in $BLOCKS; do run_one $b & done
wait
echo VERIFY141_DONE
