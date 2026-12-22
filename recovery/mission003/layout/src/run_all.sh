#!/bin/bash
# MISSION003 slice C pipeline: generate -> Magic DRC/extract -> netgen LVS
# -> KLayout foundry-deck DRC (nominal) -> summary. No installs, no push.
set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
RES="$HERE/results"; MUT="$HERE/mutations"
export PDK_ROOT="$HOME/workspace/pdk"
MAGIC="$HOME/workspace/tools/magic/bin/magic"
NETGEN="$HOME/workspace/tools/pnr-venv/bin/netgen"
RC="$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"
SETUP="$PDK_ROOT/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl"
mkdir -p "$RES" "$MUT"
python3 "$HERE/src/gen_mirror.py" "$RES" || exit 1
python3 "$HERE/src/audit_old.py" "$RES/old_primitive_audit.json" > "$RES/old_primitive_audit.log" 2>&1
echo "old-primitive audit: $?"
run_variant() { # variant dir
  local v="$1" d="$2"
  cp "$RES/gen_$v.tcl" "$RES/schematic.spice" "$d/" 2>/dev/null
  # clean stale cells: reloading a saved top cell breaks gencell re-entry
  ( cd "$d" && rm -f -- *.mag *.ext *.gds *_lvs.spice *_pex.spice *_hier.spice )
  ( cd "$d" && timeout 300 "$MAGIC" -dnull -noconsole -rcfile "$RC" "gen_$v.tcl" > "$v.magic.log" 2>&1 )
  local cell="nmos_mirror_abba"; [ "$v" != nominal ] && cell="mut_$v"
  ( cd "$d" && timeout 120 "$NETGEN" -batch lvs "${cell}_lvs.spice ${cell}_flat" \
      "schematic.spice nmos_mirror_abba" "$SETUP" "$v.lvs.log" > /dev/null 2>&1 )
  local drc lvs
  drc=$(grep -c "Total DRC errors found: 0" "$d/$v.magic.log" || true)
  if grep -q "Circuits match uniquely" "$d/$v.lvs.log" 2>/dev/null \
     && ! grep -q "Property errors were found" "$d/$v.lvs.log"; then lvs=PASS; else lvs=FAIL; fi
  echo "$v magic_drc_clean_lines=$drc lvs=$lvs"
}
run_variant nominal "$RES"
for v in D006_missing_contact D007_missing_via D008_floating_dummy \
         D009_broken_guard D010_wrong_net D011_short; do
  mkdir -p "$MUT/$v"; run_variant "$v" "$MUT/$v"
done
# PEX in a fresh Magic session (ext2spice lvs mode suppresses caps in-session)
cat > "$RES/pex_extract.tcl" <<'TCL'
load nmos_mirror_abba_flat
select top cell
expand
extract all
ext2spice -o nmos_mirror_abba_pex.spice
quit -noprompt
TCL
( cd "$RES" && timeout 120 "$MAGIC" -dnull -noconsole -rcfile "$RC" pex_extract.tcl > pex_extract.log 2>&1 )
echo "pex_extract exit=$?"
# KLayout foundry DRC deck on nominal GDS (density rules expected on isolated cell)
cd "$RES" && timeout 600 klayout -b -r \
  "$PDK_ROOT/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc" \
  -rd input=nmos_mirror_abba.gds -rd report=nmos_mirror_abba.lyrdb \
  -rd topcell=nmos_mirror_abba_flat > nominal.klayout.log 2>&1
echo "klayout exit=$?"
klayout -b -r "$HERE/src/gds_readback.py" > "$RES/gds_readback.log" 2>&1; echo "gds_readback exit=$?"
python3 "$HERE/src/pex_sim.py" > "$RES/pex_sim_stdout.json" 2>&1; echo "pex_sim exit=$?"; cat "$RES/pex_sim_stdout.json"
python3 "$HERE/src/summarize.py" "$HERE" | tee "$RES/summary.txt"
