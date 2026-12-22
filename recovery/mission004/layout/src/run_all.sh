#!/bin/bash
# MISSION004 layout pipeline: generate -> Magic DRC/extract -> netgen LVS
# -> cap PEX (fresh session) -> GDS readback -> post-layout ngspice.
# No installs, no push. libGLU/libOpenGL extracted locally from apt cache
# debs into ../tools_lib (VM restart wiped apt layer; magic tclmagic.so
# needs them) -- LD_LIBRARY_PATH only, nothing installed system-wide.
set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
RES="$HERE/results"; MUT="$HERE/mutations"
export PDK_ROOT="$HOME/workspace/pdk"
export LD_LIBRARY_PATH="$HERE/tools_lib/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
MAGIC="$HOME/workspace/tools/magic/bin/magic"
NETGEN="$HOME/workspace/tools/pnr-venv/bin/netgen"
RC="$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"
SETUP="$PDK_ROOT/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl"
mkdir -p "$RES" "$MUT"
# extract runtime libs from apt cache if missing (local only)
if [ ! -e "$HERE/tools_lib/usr/lib/x86_64-linux-gnu/libGLU.so.1" ]; then
  mkdir -p "$HERE/tools_lib"
  dpkg-deb -x /var/cache/apt/archives/libglu1-mesa_9.0.2-1.1build1_amd64.deb "$HERE/tools_lib"
  dpkg-deb -x /var/cache/apt/archives/libopengl0_1.7.0-1build1_amd64.deb "$HERE/tools_lib"
fi
/usr/bin/python3 "$HERE/src/gen_cascode.py" "$RES" || exit 1
run_variant() { # variant dir
  local v="$1" d="$2"
  cp "$RES/gen_$v.tcl" "$RES/schematic.spice" "$d/" 2>/dev/null
  ( cd "$d" && rm -f -- *.mag *.ext *.gds *_lvs.spice *_pex.spice *_hier.spice )
  ( cd "$d" && timeout 300 "$MAGIC" -dnull -noconsole -rcfile "$RC" "gen_$v.tcl" > "$v.magic.log" 2>&1 </dev/null )
  local cell="ws_cascode_1to4"; [ "$v" != nominal ] && cell="mut_$v"
  ( cd "$d" && timeout 120 "$NETGEN" -batch lvs "${cell}_lvs.spice ${cell}_flat" \
      "schematic.spice ws_cascode_1to4" "$SETUP" "$v.lvs.log" > /dev/null 2>&1 )
  local drc lvs
  drc=$(grep -c "Total DRC errors found: 0" "$d/$v.magic.log" || true)
  if grep -q "Circuits match uniquely" "$d/$v.lvs.log" 2>/dev/null \
     && ! grep -q "Property errors were found" "$d/$v.lvs.log"; then lvs=PASS; else lvs=FAIL; fi
  echo "$v magic_drc_clean_lines=$drc lvs=$lvs"
}
run_variant nominal "$RES"
for v in X1_missing_via X2_wrong_net X3_short X4_floating_dummy X5_broken_guard; do
  mkdir -p "$MUT/$v"; run_variant "$v" "$MUT/$v"
done
# PEX in a fresh Magic session (ext2spice lvs mode suppresses caps in-session)
cat > "$RES/pex_extract.tcl" <<'TCL'
load ws_cascode_1to4_flat
select top cell
expand
extract all
ext2spice -o ws_cascode_1to4_pex.spice
quit -noprompt
TCL
( cd "$RES" && timeout 120 "$MAGIC" -dnull -noconsole -rcfile "$RC" pex_extract.tcl > pex_extract.log 2>&1 </dev/null )
echo "pex_extract exit=$?"
"$HOME/workspace/tools/pnr-venv/bin/python" "$HERE/src/gds_readback.py" > "$RES/gds_readback.log" 2>&1
echo "gds_readback exit=$?"; cat "$RES/gds_readback.log"
/usr/bin/python3 "$HERE/src/pex_sim.py" > "$RES/pex_sim_stdout.json" 2>&1
echo "pex_sim exit=$?"; cat "$RES/pex_sim_stdout.json"
/usr/bin/python3 "$HERE/src/summarize.py" "$HERE" | tee "$RES/summary.txt"
