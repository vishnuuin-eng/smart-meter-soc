#!/bin/bash
# CP002-07 primitive qualification harness.
# Stage A (runs today, netgen only): golden-vs-golden positives must clean-
# match; electrically meaningful negatives must NOT clean-match. A clean
# match = "Circuits match uniquely" AND no "Property errors were found"
# (netgen exits 0 in all cases -- exit code alone proves nothing, CP002-04).
# Symmetry permutations are NOT required to fail: FET D/S swap and MIM
# plate swap (noshield) are electrically symmetric; negatives instead use
# gate/bulk/topology/value/short mutations that change the circuit.
# Stage B (magic layout DRC/LVS/PEX + KLayout DRC): runs only if magic
# actually executes; otherwise prints BLOCKED with exact missing dep and
# exits 2 (never a pass). Stage A failure exits 1.
set -uo pipefail
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
. "$METER_ROOT/recovery/env_init.sh" >/dev/null
HERE="$METER_ROOT/recovery/cp002/eda/primitives"
SETUP="$PDK_ROOT/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/prim_qual.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
cd "$TMP"; fail=0
# lvs FILE1 CELL FILE2 -> echoes CLEAN or NOTCLEAN
lvs() {
  timeout 30 netgen -batch lvs "$1 $2" "$3 $2" "$SETUP" "$TMP/lvs_out.log" >/dev/null 2>&1
  if grep -q "Circuits match uniquely" "$TMP/lvs_out.log" \
     && ! grep -q "Property errors were found" "$TMP/lvs_out.log"; then echo CLEAN
  else echo NOTCLEAN; fi
}
pos() { # name golden cell
  cp "$HERE/golden/$2" a.spice; cp "$HERE/golden/$2" b.spice
  r="$(lvs a.spice "$3" b.spice)"
  [ "$r" = CLEAN ] && echo "POS PASS $1" || { echo "POS FAIL $1 ($r)"; fail=1; }
}
neg() { # name golden cell sedexpr
  cp "$HERE/golden/$2" a.spice; sed "$4" "$HERE/golden/$2" > b.spice
  if cmp -s a.spice b.spice; then echo "NEG FAIL $1 (mutation no-op)"; fail=1; return; fi
  r="$(lvs a.spice "$3" b.spice)"
  [ "$r" = NOTCLEAN ] && echo "NEG PASS $1 (correctly rejected)" \
                      || { echo "NEG FAIL $1 (mutation clean-matched!)"; fail=1; }
}
pos nfet nfet_03v3_prim.spice nfet_prim
pos pfet pfet_03v3_prim.spice pfet_prim
pos cap cap_mim_prim.spice cap_prim
pos res ppolyf_u_prim.spice res_prim
pos res1k ppolyf_u_1k_prim.spice res1k_prim
pos pnp pnp_prim.spice pnp_prim
pos cap_array_conn cap_array_connected.spice cap_array_conn
neg nfet_wrong_w nfet_03v3_prim.spice nfet_prim 's/w=10u/w=20u/'
neg nfet_gate_drain_swap nfet_03v3_prim.spice nfet_prim 's/^Mn d g s b/Mn g d s b/'
neg nfet_bulk_wrong nfet_03v3_prim.spice nfet_prim 's/^Mn d g s b/Mn d g s d/'
neg pfet_wrong_l pfet_03v3_prim.spice pfet_prim 's/l=2u/l=1u/'
neg cap_wrong_size cap_mim_prim.spice cap_prim 's/c_width=31.6u/c_width=20u/'
neg cap_shorted cap_mim_prim.spice cap_prim 's/^Xc top bot/Xc top top/'
neg res_wrong_length ppolyf_u_prim.spice res_prim 's/r_length=114u/r_length=228u/'
neg res_sub_wrong ppolyf_u_prim.spice res_prim 's/^XR a b sub/XR a b a/'
neg pnp_emitter_base_swap pnp_prim.spice pnp_prim 's/^Xq c b e/Xq c e b/'
neg cap_array_cf_wrong cap_array_connected.spice cap_array_conn 's/c_width=44.79u/c_width=40u/'  # NOTE: 44.79->44.7 trim delta clean-matches (netgen property tolerance >0.2%); ratio must be verified from extracted C values, not LVS
[ "$fail" -ne 0 ] && { echo "STAGE A FAIL"; exit 1; }
echo "STAGE A PASS (netgen golden pos/neg; layout not yet qualified)"
# --- Stage B: layout ---
printf 'puts "MAGIC_PROBE_OK"\nquit -noprompt\n' > magic_probe.tcl
timeout 30 magic -dnull -noconsole -rcfile \
  "$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc" \
  magic_probe.tcl >magic_probe.log 2>&1 || true
if ! grep -q MAGIC_PROBE_OK magic_probe.log || grep -qi "couldn't load" magic_probe.log; then
  echo "STAGE B BLOCKED: magic cannot execute: $(grep -m1 -i "couldn't load" magic_probe.log || tail -1 magic_probe.log)"
  echo "Missing dep: libGLU.so.1 (apt libglu1-mesa) -- restore_apt_layer.sh, approval+lock gated."
  echo "KLayout DRC also BLOCKED: klayout binary absent (python klayout.db present, Ruby deck needs binary)."
  exit 2
fi
echo "STAGE B: magic executes -- running primitive generation (bounded)"
mkdir -p layout && cd layout
timeout 300 magic -dnull -noconsole -rcfile \
  "$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc" \
  "$HERE/magic/make_primitives.tcl" > make_primitives.log 2>&1
grep -E "PRIM .* (DRC_COUNT|DONE)|PRIMITIVES_DONE" make_primitives.log
grep -q PRIMITIVES_DONE make_primitives.log || { echo "STAGE B FAIL generation"; exit 1; }
if grep -E "DRC_COUNT [1-9]" make_primitives.log; then echo "STAGE B FAIL DRC"; exit 1; fi
echo "STAGE B generation+DRC done; LVS/PEX per-primitive review required (port promotion check)"
