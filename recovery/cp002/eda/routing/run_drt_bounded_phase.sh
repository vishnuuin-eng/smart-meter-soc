#!/bin/bash
# CP002-05 reproducible bounded DRT phases (no true checkpoint restoration
# in OpenROAD e1af4a192d: no -droute_start_iter; read_db+detailed_route
# restarts at 0th iteration on existing wires -- see checkpoint tests).
# Each phase is a separate bounded process persisting: input/output ODB,
# DEF, guide, per-iteration DRC reports, log, manifest.json (hashes, seed,
# threads, tool/PDK/config identity, violation trajectory). A VM restart
# loses at most the current phase; completed phases are never re-routed
# from pre-DRT state. NOTE: split-phase trajectory equivalence on the full
# chip is NOT proven -- compare phase-boundary DRC counts against the
# preserved 259@iter4 baseline like-for-like and report divergence.
# Usage: run_drt_bounded_phase.sh INPUT_ODB END_ITER OUT_DIR [TIMEOUT_S]
#   chip example (DO NOT launch without campaign approval; hours/phase):
#   .../40-.../chip_pads.odb 0 recovery/cp002/eda/routing/phase_iter0 7200
set -euo pipefail
IN_ODB="${1:?input odb}"; END_ITER="${2:?end iter}"; OUT="${3:?out dir}"; TMO="${4:-7200}"
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
. "$METER_ROOT/recovery/env_init.sh" >/dev/null
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"; IN_ODB="$(cd "$(dirname "$IN_ODB")" && pwd)/$(basename "$IN_ODB")"
PDKLIB="$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3"
cat > "$OUT/phase.tcl" <<EOF
read_lef $PDKLIB/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDKLIB/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef $PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef
read_lef $PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_db $IN_ODB
detailed_route -droute_end_iter $END_ITER -or_seed 42 -verbose 1 \\
  -output_drc $OUT/phase.drc -drc_report_iter_step 1
write_db $OUT/phase_out.odb
write_def $OUT/phase_out.def
puts "DRT_PHASE_DONE end_iter=$END_ITER"
exit
EOF
echo "phase end_iter=$END_ITER in=$IN_ODB out=$OUT timeout=${TMO}s threads=4 seed=42"
timeout "$TMO" openroad -no_init -no_splash -threads 4 -exit "$OUT/phase.tcl" \
  > "$OUT/phase.log" 2>&1
grep -q DRT_PHASE_DONE "$OUT/phase.log"
"$METER_SYS_PYTHON" - "$IN_ODB" "$OUT" "$END_ITER" "$METER_ROOT" <<'PY'
import hashlib,json,os,re,sys
inp,out,end,meter=sys.argv[1:5]
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20),b''): h.update(c)
    return h.hexdigest()
log=open(os.path.join(out,'phase.log'),errors='replace').read()
man={"input_odb":inp,"input_sha256":sha(inp),"end_iter":int(end),
 "seed_or_seed":42,"threads":4,"openroad":"e1af4a192d",
 "pdk":"gf180mcuD 354ca965b3ea7bc881dc849e27f00d1e1d7a2376",
 "config_yaml_sha256":sha(os.path.join(meter,'pnr/config.yaml')),
 "trajectory_drt0199":[int(x) for x in re.findall(r'DRT-0199\]\s+Number of violations = (\d+)',log)],
 "output_odb_sha256":sha(os.path.join(out,'phase_out.odb')),
 "note":"split-phase; reruns 0th iter on existing wires; netlist identity must be recorded by caller"}
json.dump(man,open(os.path.join(out,'manifest.json'),'w'),indent=1)
print(json.dumps(man,indent=1))
PY
