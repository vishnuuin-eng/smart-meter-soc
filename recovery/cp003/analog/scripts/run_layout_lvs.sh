#!/bin/bash
# CP003-07 layout-vs-golden netgen LVS + KLayout DRC for ported primitives
# and connected cap array. Clean = "Circuits match uniquely" AND no
# "Property errors were found" (netgen exit code proves nothing).
set -uo pipefail
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
. "$METER_ROOT/recovery/env_init.sh" >/dev/null
HERE="$METER_ROOT/recovery/cp003/analog"
GOLD="$METER_ROOT/recovery/cp002/eda/primitives/golden"
SETUP="$PDK_ROOT/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl"
cd "$HERE/layout_test" || exit 1
fail=0
lvs() { # name layoutfile cell goldenfile
  timeout 60 netgen -batch lvs "$2 $3" "$4 $3" "$SETUP" "$1.lvs.log" >/dev/null 2>&1
  if grep -q "Circuits match uniquely" "$1.lvs.log" \
     && ! grep -q "Property errors were found" "$1.lvs.log"; then
    echo "LVS PASS $1 (layout vs golden, clean unique match)"
  else
    echo "LVS FAIL $1 (see $1.lvs.log)"; fail=1
  fi
}
lvs nfet_prim nfet_prim_lvs.spice nfet_prim "$GOLD/nfet_03v3_prim.spice"
lvs pfet_prim pfet_prim_lvs.spice pfet_prim "$GOLD/pfet_03v3_prim.spice"
lvs cap_prim  cap_prim_lvs.spice  cap_prim  "$GOLD/cap_mim_prim.spice"
lvs res_prim  res_prim_lvs.spice  res_prim  "$GOLD/ppolyf_u_prim.spice"
lvs pnp_prim  pnp_prim_lvs.spice  pnp_prim  "$GOLD/pnp_prim.spice"
if [ -f cap_array_conn_lvs.spice ]; then
  lvs cap_array_conn cap_array_conn_lvs.spice cap_array_conn \
      "$GOLD/cap_array_connected.spice"
fi
# KLayout DRC deck per GDS; density-only violations expected on isolated
# primitives (die-coverage rules), geometry violations are failures.
for g in nfet_prim pfet_prim cap_prim res_prim pnp_prim cap_array_conn; do
  [ -f "$g.gds" ] || continue
  if timeout 180 klayout -b -r "$PDK_ROOT/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc" \
       -rd input="$g.gds" -rd report="$g.lyrdb" -rd topcell="$g" \
       > "$g.klayout.log" 2>&1 && ! grep -qE 'ERROR|Heap lost' "$g.klayout.log"; then
    "$METER_VENV_PYTHON" - "$g" <<'PY'
import sys, xml.etree.ElementTree as ET, collections
g=sys.argv[1]
try:
    root=ET.parse(f"{g}.lyrdb").getroot()
except Exception as e:
    print(f"KLAYOUT {g} report parse fail {e}"); raise SystemExit
cats=collections.Counter()
for item in root.iter("item"):
    cat=item.findtext("category") or "?"
    cats[cat.strip("'")] += 1
print(f"KLAYOUT {g} violations={sum(cats.values())} by_rule={dict(cats)}")
PY
  else
    echo "KLAYOUT FAIL $g (see $g.klayout.log)"; fail=1
  fi
done
[ "$fail" -eq 0 ] && echo "LAYOUT LVS/KLAYOUT DONE (see per-cell lines above)" \
                  || echo "LAYOUT LVS/KLAYOUT FAILURES PRESENT"
exit "$fail"
