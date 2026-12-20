#!/bin/bash
# CP002-05 congested variant: does split-phase (end_iter0 -> write_db ->
# fresh read_db -> end_iter N) preserve the violation trajectory of a
# single uninterrupted run? Dense permuted inverter array, Metal2/3 only.
set -euo pipefail
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
. "$METER_ROOT/recovery/env_init.sh" >/dev/null
OUT="${1:-$(mktemp -d "${TMPDIR:-/tmp}/drt_cong.XXXXXX")}"
mkdir -p "$OUT"; cd "$OUT"; echo "OUT=$OUT"
PDKLIB="$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3"
"$METER_SYS_PYTHON" - <<'PY'
import random
random.seed(42); n=80
perm=list(range(n)); random.shuffle(perm)
L=[f"module cong(input [{n-1}:0] a, output [{n-1}:0] y);"]
for i in range(n):
    L.append(f" gf180mcu_as_sc_mcu7t3v3__inv_2 u{i} (.A(a[{perm[i]}]), .Y(y[{i}]));")
L.append("endmodule"); open("cong.v","w").write("\n".join(L)+"\n")
PY
cat > common.tcl <<EOF
read_lef $PDKLIB/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDKLIB/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_liberty $PDKLIB/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib
EOF
cat > setup.tcl <<'EOF'
source common.tcl
read_verilog cong.v
link_design cong
initialize_floorplan -die_area {0 0 120 120} -core_area {40 40 80 80} -site unithd
foreach L {Metal1 Metal2 Metal3 Metal4} { make_tracks $L -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56 }
make_tracks Metal5 -x_offset 0.45 -x_pitch 0.9 -y_offset 0.45 -y_pitch 0.9
place_pins -hor_layers Metal3 -ver_layers Metal2
global_placement -density 0.65
detailed_placement
set_routing_layers -signal Metal2-Metal4
global_route -guide_file cong.guide -allow_congestion
write_db pre_drt.odb
puts "SETUP_DONE"
exit
EOF
cat > single.tcl <<'EOF'
source common.tcl
read_db pre_drt.odb
detailed_route -droute_end_iter 2 -or_seed 42 -verbose 1 -output_drc single.drc -drc_report_iter_step 1
puts "SINGLE_DONE"
exit
EOF
cat > split1.tcl <<'EOF'
source common.tcl
read_db pre_drt.odb
detailed_route -droute_end_iter 0 -or_seed 42 -verbose 1 -output_drc split1.drc -drc_report_iter_step 1
write_db after_iter0.odb
puts "SPLIT1_DONE"
exit
EOF
cat > split2.tcl <<'EOF'
source common.tcl
read_db after_iter0.odb
detailed_route -droute_end_iter 2 -or_seed 42 -verbose 1 -output_drc split2.drc -drc_report_iter_step 1
puts "SPLIT2_DONE"
exit
EOF
for p in setup single split1 split2; do
  timeout 240 openroad -no_init -no_splash -threads 2 -exit $p.tcl > $p.log 2>&1; echo "$p exit=$?"
done
for p in single split1 split2; do echo "== $p =="; grep -E "DRT-0195|DRT-0199|_DONE" $p.log; done
ls -la
