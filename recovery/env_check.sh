#!/bin/bash
# EDA readiness gate (CP002-04). Reports, never installs.
# Every REQUIRED tool must actually EXECUTE a functional test and print its
# marker; presence/version strings alone never pass (magic exits 0 while
# failing to load libGLU, netgen exits 0 on missing setup -- both observed).
# Pipelines cannot hide failure: pipefail + marker grep + bad-pattern grep.
# Usage: bash recovery/env_check.sh [--core]
#   default: FULL gate (incl. magic + klayout-binary DRC) -- exit 1 on any fail
#   --core : explicitly labelled subset without magic/klayout-binary;
#            prints CORE ONLY, never a full PASS. For bounded digital work.
set -uo pipefail
MODE=full; [ "${1:-}" = "--core" ] && MODE=core
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
# shellcheck disable=SC1091
. "$METER_ROOT/recovery/env_init.sh" >/dev/null
TMP="$(mktemp -d "${TMPDIR:-/tmp}/env_check.XXXXXX")" || exit 1
trap 'rm -rf "$TMP"' EXIT
cd "$TMP" || exit 1
fail=0; core_fail=0
BAD="couldn't load|cannot open shared object|not found|MISSING|Segmentation|Traceback"
# chk NAME MARKER TIMEOUT CMD...  (cmd run in $TMP, output captured)
chk() {
  local name="$1" marker="$2" tmo="$3"; shift 3
  local log="$TMP/$name.log"
  if timeout "$tmo" "$@" >"$log" 2>&1 </dev/null \
     && grep -q "$marker" "$log" && ! grep -qiE "$BAD" "$log"; then
    printf "PASS %-22s %s\n" "$name" "$(grep -m1 "$marker" "$log" | head -c 100)"
  else
    printf "FAIL %-22s (exit/marker; log tail: %s)\n" "$name" "$(tail -1 "$log" 2>/dev/null | head -c 120)"
    fail=1
    case "$name" in magic|klayout-drc) ;; *) core_fail=1;; esac
  fi
}
opt() { # optional tool: reported, never counted, never hidden
  if command -v "$1" >/dev/null 2>&1; then echo "OPT  $1 present: $(command -v "$1")"
  else echo "OPT  $1 ABSENT (optional, not in gate)"; fi
}

# --- explicit pythons ---
chk sys-python "SYS_PY_OK" 15 "$METER_SYS_PYTHON" -c \
  "import sys,numpy,scipy;print('SYS_PY_OK',sys.version.split()[0],numpy.__version__,scipy.__version__)"
chk venv-python "VENV_PY_OK" 30 "$METER_VENV_PYTHON" -c \
  "import importlib.metadata as m,klayout.db;print('VENV_PY_OK librelane',m.version('librelane'),'klayout-db ok')"
# --- ngspice functional: RC divider op point must read ~0.5 V ---
printf '*s\nV1 in 0 1\nR1 in out 1k\nR2 out 0 1k\n.op\n.end\n' > rc.spice
chk ngspice "NGSPICE_OK" 30 bash -c \
  "set -o pipefail; ngspice -b rc.spice 2>/dev/null | grep -E 'out[[:space:]]+5.000000e-01' && echo NGSPICE_OK"
# --- OpenROAD functional: version + detailed_route help surface ---
printf 'puts "OR_TCL_OK"\nhelp detailed_route\nexit\n' > or.tcl
chk openroad "OR_TCL_OK" 30 bash -c \
  "set -o pipefail; openroad -version; openroad -no_init -no_splash -exit or.tcl | grep -q droute_end_iter && echo OR_TCL_OK"
# --- yosys shim functional: synthesize tiny module, check cell in output ---
printf 'module t(input a,b,output y); assign y=a&b; endmodule\n' > t.v
chk yosys "YOSYS_OK" 60 bash -c \
  "set -o pipefail; yosys -p 'read_verilog t.v; synth -top t; write_verilog t_out.v' >/dev/null && grep -q 'assign y' t_out.v && echo YOSYS_OK"
# --- netgen functional LVS: identical inv must match, no property errors ---
cat > inv_a.spice <<'EOF'
.subckt inv a y vdd vss
Mp y a vdd vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Mn y a vss vss nfet_03v3 w=1u l=0.5u m=1 par=1
.ends
EOF
cp inv_a.spice inv_b.spice
chk netgen-lvs "NETGEN_OK" 30 bash -c \
  "set -o pipefail; netgen -batch lvs 'inv_a.spice inv' 'inv_b.spice inv' \
   '$PDK_ROOT/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl' lvs.log >/dev/null 2>&1; \
   grep -q 'Circuits match uniquely' lvs.log && ! grep -q 'Property errors were found' lvs.log && echo NETGEN_OK"
# --- iverilog+vvp functional via cp002 wrapper (-B fix) ---
printf 'module t; initial begin $display("IVERILOG_OK %%0d",6*7); $finish; end endmodule\n' > iv.v
chk iverilog "IVERILOG_OK 42" 30 bash -c \
  "set -o pipefail; iverilog -o iv.vvp iv.v && vvp iv.vvp"
# --- C compiler functional ---
printf '#include <stdio.h>\nint main(void){printf("CC_OK\\n");return 0;}\n' > cc.c
chk cc "CC_OK" 30 bash -c "set -o pipefail; gcc -o cc cc.c && ./cc"
# --- PDK variant + revision VERIFIED (not printed): symlink target, SOURCES,
#     gf180mcuD tech files, and pnr/config.yaml agreement ---
cat > pdk_check.py <<'PY'
import os,sys
root,rev,meter=sys.argv[1:4]
link=os.readlink(os.path.join(root,"gf180mcuD"))
assert link==f"ciel/gf180mcu/versions/{rev}/gf180mcuD", f"symlink={link}"
src=open(os.path.join(root,"gf180mcuD","SOURCES")).read().strip()
assert src==f"open_pdks {rev}", f"SOURCES={src!r}"
for p in ["libs.tech/magic/gf180mcuD.tech","libs.tech/magic/gf180mcuD.magicrc",
          "libs.tech/netgen/gf180mcuD_setup.tcl","libs.tech/klayout/tech/drc/gf180mcu.drc",
          "libs.ref/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef",
          "libs.ref/gf180mcu_fd_pr","libs.ref/gf180mcu_ocd_io"]:
    assert os.path.exists(os.path.join(root,"gf180mcuD",p)), f"missing {p}"
cfg=open(os.path.join(meter,"pnr/config.yaml")).read()
assert "\nPDK: gf180mcuD" in cfg, "config.yaml PDK != gf180mcuD"
print(f"PDK_OK gf180mcuD rev={rev} symlink+SOURCES+tech+config verified")
PY
chk pdk-gf180mcuD "PDK_OK" 15 "$METER_SYS_PYTHON" pdk_check.py "$PDK_ROOT" "$GF180_PDK_REV" "$METER_ROOT"
# --- FULL-only: magic functional primitive + klayout binary DRC deck ---
if [ "$MODE" = full ]; then
  cat > magic_prim.tcl <<'EOF'
load primtest
box 0 0 200 200
paint metal1
label IN
port IN
box 400 0 600 200
paint metal1
label OUT
port OUT
drc check
puts "MAGIC_DRC_COUNT [drc count total]"
puts "MAGIC_FUNC_OK"
quit -noprompt
EOF
  chk magic "MAGIC_FUNC_OK" 60 bash -c \
    "set -o pipefail; magic -dnull -noconsole -rcfile '$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc' magic_prim.tcl"
  # KLayout 0.28 deck crash (DeepShapeStore) still writes a stub .lyrdb and
  # must NOT pass: require exit 0, no ERROR in log, and a real report.
  chk klayout-drc "KLAYOUT_DRC_OK" 180 bash -c \
    "set -o pipefail; command -v klayout >/dev/null && klayout -v && \
     timeout 120 klayout -b -r '$PDK_ROOT/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc' \
       -rd input='$METER_ROOT/adc/layout/cap_array.gds' -rd report='$TMP/klayout_drc.lyrdb' \
       -rd topcell=cap_array >'$TMP/klayout_drc.log' 2>&1 && \
     ! grep -qE 'ERROR|Heap lost' '$TMP/klayout_drc.log' && \
     test -s '$TMP/klayout_drc.lyrdb' && echo KLAYOUT_DRC_OK"
fi
opt verilator; opt ruby; opt xschem
if [ "$MODE" = core ]; then
  [ "$core_fail" -eq 0 ] && { echo "ENV CHECK CORE ONLY PASS (magic/klayout-drc NOT checked)"; exit 0; }
  echo "ENV CHECK CORE FAIL"; exit 1
fi
[ "$fail" -eq 0 ] && { echo "ENV CHECK FULL PASS"; exit 0; }
echo "ENV CHECK FULL FAIL -- restore apt layer: recovery/cp002/eda/scripts/restore_apt_layer.sh (approval-gated)"
exit 1
