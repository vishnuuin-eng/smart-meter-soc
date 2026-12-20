#!/bin/bash
# CP002-05 bounded DRT checkpoint-restoration test (small design, timeouts).
# Question: does installed OpenROAD (e1af4a192d) support true DRT checkpoint
# restoration (resume at iteration N), or only write_db/read_db of routed
# wires + rerun from iter0? detailed_route help has -droute_end_iter but no
# -droute_start_iter / checkpoint input (verified). This test: route tiny
# 40-inverter chain with -droute_end_iter 0, write_db, then in a FRESH
# process read_db and detailed_route -droute_end_iter 2; inspect which
# iteration the second run starts at and whether violations/wires persist.
set -euo pipefail
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
. "$METER_ROOT/recovery/env_init.sh" >/dev/null
OUT="${1:-$(mktemp -d "${TMPDIR:-/tmp}/drt_ckpt.XXXXXX")}"
mkdir -p "$OUT"; cd "$OUT"; echo "OUT=$OUT"
PDKLIB="$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3"
# tiny netlist: 40-inverter chain (congestion-free; mechanism test only)
"$METER_SYS_PYTHON" - <<'PY'
n=40
lines=["module tiny(input a, output y);"," wire "+" ".join(f"n{i}," for i in range(n-1))[:-1]+";"]
lines.append(" gf180mcu_as_sc_mcu7t3v3__inv_2 u0 (.A(a), .Y(n0));")
for i in range(1,n-1):
    lines.append(f" gf180mcu_as_sc_mcu7t3v3__inv_2 u{i} (.A(n{i-1}), .Y(n{i}));")
lines.append(f" gf180mcu_as_sc_mcu7t3v3__inv_2 u{n-1} (.A(n{n-2}), .Y(y));")
lines.append("endmodule")
open("tiny.v","w").write("\n".join(lines)+"\n")
PY
cat > common.tcl <<EOF
read_lef $PDKLIB/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDKLIB/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_liberty $PDKLIB/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib
EOF
cat > phase1.tcl <<'EOF'
source common.tcl
read_verilog tiny.v
link_design tiny
initialize_floorplan -die_area {0 0 80 80} -core_area {10 10 70 70} -site unithd
make_tracks Metal1 -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56
make_tracks Metal2 -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56
make_tracks Metal3 -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56
make_tracks Metal4 -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56
make_tracks Metal5 -x_offset 0.45 -x_pitch 0.9 -y_offset 0.45 -y_pitch 0.9
place_pins -hor_layers Metal3 -ver_layers Metal2
global_placement -density 0.3
detailed_placement
global_route -guide_file tiny.guide
write_db pre_drt.odb
puts "PHASE1_PRE_DRT_DONE"
detailed_route -droute_end_iter 0 -or_seed 42 -verbose 1 -output_drc phase1.drc -drc_report_iter_step 1
write_db after_iter0.odb
write_def after_iter0.def
puts "PHASE1_ITER0_DONE"
exit
EOF
cat > phase2.tcl <<'EOF'
source common.tcl
read_db after_iter0.odb
puts "PHASE2_READ_DB_DONE"
detailed_route -droute_end_iter 2 -or_seed 42 -verbose 1 -output_drc phase2.drc -drc_report_iter_step 1
write_db after_phase2.odb
puts "PHASE2_DONE"
exit
EOF
timeout 180 openroad -no_init -no_splash -threads 2 -exit phase1.tcl > phase1.log 2>&1; echo "phase1_exit=$?"
timeout 180 openroad -no_init -no_splash -threads 2 -exit phase2.tcl > phase2.log 2>&1; echo "phase2_exit=$?"
echo "== phase1 DRT lines =="; grep -E "DRT-019|iteration|violations|PHASE1" phase1.log | head -n 30
echo "== phase2 DRT lines =="; grep -E "DRT-019|iteration|violations|PHASE2" phase2.log | head -n 30
ls -la
