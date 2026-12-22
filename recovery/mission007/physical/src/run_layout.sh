#!/bin/bash
set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
RES="$HERE/results"; mkdir -p "$RES" "$HERE/logs"
export PDK_ROOT="$HOME/workspace/pdk"
MAGIC="$HOME/workspace/tools/magic/bin/magic"
NETGEN="$HOME/workspace/tools/pnr-venv/bin/netgen"
RC="$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"
SETUP="$PDK_ROOT/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl"
/usr/bin/python3 "$HERE/src/gen_ref_bias.py" "$RES" || exit 1
for cell in ws_cascode_gensplit pmirror_ratio rset_snake; do
  ( cd "$RES" && rm -f -- ${cell}.mag ${cell}_flat.mag ${cell}.ext ${cell}_flat.ext ${cell}_flat.res.ext ${cell}.gds ${cell}_lvs.spice ${cell}_pex.spice ${cell}_hier.spice )
  ( cd "$RES" && timeout 300 "$MAGIC" -dnull -noconsole -rcfile "$RC" "gen_${cell}.tcl" > "$HERE/logs/${cell}.magic.log" 2>&1 </dev/null )
  echo "$cell magic exit=$? drc0_lines=$(grep -c 'Total DRC errors found: 0' "$HERE/logs/${cell}.magic.log" || true)"
  grep -E "RESULT|Total DRC errors" "$HERE/logs/${cell}.magic.log" | tail -5
  ( cd "$RES" && timeout 120 "$NETGEN" -batch lvs "${cell}_lvs.spice ${cell}_flat" "schematic_${cell}.spice ${cell}" "$SETUP" "$HERE/logs/${cell}.lvs.log" > /dev/null 2>&1 )
  echo "$cell lvs: $(grep -E 'Circuits match|do not match|Property errors' "$HERE/logs/${cell}.lvs.log" | head -3)"
  # fresh-session PEX cap + R
  cat > "$RES/pex_${cell}.tcl" <<TCL
load ${cell}_flat
select top cell
expand
extract all
ext2spice -o ${cell}_cap_pex.spice
extresist threshold 0
extresist minresist 0
extresist all
ext2spice extresist on
ext2spice rthresh 0
ext2spice -o ${cell}_r_pex.spice
puts PEX_DONE
quit -noprompt
TCL
  ( cd "$RES" && timeout 300 "$MAGIC" -dnull -noconsole -rcfile "$RC" "pex_${cell}.tcl" > "$HERE/logs/${cell}.pex.log" 2>&1 </dev/null )
  echo "$cell pex exit=$? $(grep -c PEX_DONE "$HERE/logs/${cell}.pex.log" || true)"
done
ls -la "$RES"
