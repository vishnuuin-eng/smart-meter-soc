#!/bin/bash
# CP005 stream A: restart-persistent EDA dependency validation.
# Detects missing/broken tools by FUNCTIONAL execution (never presence
# alone), restores only from workspace-persistent sources (env_init.sh
# PATH: workspace magic 8.3.715, pnr-venv, ngspice, iverilog -B wrapper,
# ciel PDK). NEVER runs sudo/apt and never bypasses approval: anything
# needing the apt layer is reported BLOCKED with the exact command.
# Usage: bash recovery/cp005_eda/qualify_env.sh [--klayout-deck]
#   --klayout-deck also attempts the foundry KLayout DRC deck (bounded
#   180 s) when the binary is >=0.30; on 0.28 it is known to crash
#   (DeepShapeStore) and is not re-run unless forced by this flag on
#   >=0.30. Exit 0 = magic+netgen+PDK qualified (KLayout DRC may still
#   be BLOCKED, printed explicitly); exit 1 = a qualified-gate tool FAIL.
set -uo pipefail
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
. "$METER_ROOT/recovery/env_init.sh" >/dev/null
TMP="$(mktemp -d "${TMPDIR:-/tmp}/cp005_qual.XXXXXX")" || exit 1
trap 'rm -rf "$TMP"' EXIT
cd "$TMP" || exit 1
gate_fail=0
say() { printf '%s\n' "$*"; }

# --- PDK identity (verified, not printed) ---
if [ "$(readlink "$PDK_ROOT/gf180mcuD" 2>/dev/null)" = \
     "ciel/gf180mcu/versions/$GF180_PDK_REV/gf180mcuD" ] && \
   [ "$(cat "$PDK_ROOT/gf180mcuD/SOURCES" 2>/dev/null)" = \
     "open_pdks $GF180_PDK_REV" ]; then
  say "PASS pdk-gf180mcuD rev=$GF180_PDK_REV symlink+SOURCES verified (workspace ciel, restart-persistent)"
else
  say "FAIL pdk-gf180mcuD symlink/SOURCES mismatch vs rev=$GF180_PDK_REV"
  gate_fail=1
fi

# --- Magic: workspace build is the qualified one; system 8.3.105 segfaults
#     on gf180mcuD techfile (CP004/5bg) and must never be selected. ---
MAGIC_BIN="$(command -v magic || true)"
say "INFO magic resolved=$MAGIC_BIN version=$(magic --version 2>/dev/null | head -1) system=$(/usr/bin/magic --version 2>/dev/null | head -1) (system NOT qualified)"
# apt-layer runtime dep of the workspace build: libGLU.so.1
if ldd "$HOME/workspace/tools/magic/lib/magic/tcl/tclmagic.so" 2>/dev/null | grep -q 'not found'; then
  say "BLOCKED magic-runtime libGLU.so.1 missing (apt layer wiped). Exact restore (approval-gated): bash recovery/cp002/eda/scripts/restore_apt_layer.sh --i-approve-apt --minimal"
  gate_fail=1
else
  say "PASS magic-runtime tclmagic.so ldd clean (libGLU present; note libGLU itself is apt-layer, re-check after every VM restart)"
fi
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
drc count
extract all
puts "MAGIC_FUNC_OK"
quit -noprompt
EOF
if timeout 60 magic -dnull -noconsole \
     -rcfile "$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc" \
     magic_prim.tcl >magic.log 2>&1 && grep -q MAGIC_FUNC_OK magic.log \
   && grep -q 'Total DRC errors found: 0' magic.log \
   && ! grep -qiE "couldn't load|cannot open shared object|Segmentation" magic.log; then
  say "PASS magic-functional DRC+extract primitive executed ($(grep -m1 "Total DRC errors" magic.log))"
else
  say "FAIL magic-functional (log tail: $(tail -1 magic.log))"
  gate_fail=1
fi

# --- Netgen LVS functional (identical inv must match uniquely) ---
printf '.subckt inv a y vdd vss\nMp y a vdd vdd pfet_03v3 w=2u l=0.5u m=1 par=1\nMn y a vss vss nfet_03v3 w=1u l=0.5u m=1 par=1\n.ends\n' > inv_a.spice
cp inv_a.spice inv_b.spice
if timeout 30 netgen -batch lvs 'inv_a.spice inv' 'inv_b.spice inv' \
     "$PDK_ROOT/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl" lvs.log \
     >/dev/null 2>&1 && grep -q 'Circuits match uniquely' lvs.log \
   && ! grep -q 'Property errors were found' lvs.log; then
  say "PASS netgen-lvs-functional ($(command -v netgen))"
else
  say "FAIL netgen-lvs-functional"
  gate_fail=1
fi

# --- KLayout: binary (apt) vs pip module (workspace venv, geometry only).
#     pip klayout has db/rdb but NO DRC application; it can never run the
#     foundry Ruby DRC deck. Binary 0.28.16 crashes on the deck
#     (DeepShapeStore, measured CP005 log klayout028_drc_attempt.log). ---
KL_BIN="$(command -v klayout || true)"
KL_VER="$(klayout -v 2>/dev/null | head -1)"
say "INFO klayout-binary resolved=${KL_BIN:-ABSENT} version=${KL_VER:-none} (apt layer, not restart-persistent)"
if "$METER_VENV_PYTHON" -c "import klayout.db,klayout.rdb,importlib.metadata as m;print(m.version('klayout'))" >klmod.log 2>&1; then
  say "PASS klayout-db-module pip klayout $(cat klmod.log) db+rdb import (workspace venv; geometry generation/checks ONLY, not foundry DRC)"
else
  say "FAIL klayout-db-module"
  gate_fail=1
fi
case "$KL_VER" in
  *" 0.3"*)
    if [ "${1:-}" = "--klayout-deck" ]; then
      if timeout 180 klayout -b -r "$PDK_ROOT/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc" \
           -rd input="$METER_ROOT/adc/layout/cap_array.gds" \
           -rd report="$TMP/kl.lyrdb" -rd topcell=cap_array >kldeck.log 2>&1 \
         && ! grep -qE 'ERROR|Heap lost' kldeck.log && [ -s "$TMP/kl.lyrdb" ]; then
        say "PASS klayout-drc-deck functional on $KL_VER"
      else
        say "FAIL klayout-drc-deck on $KL_VER (log tail: $(tail -1 kldeck.log))"
        gate_fail=1
      fi
    else
      say "INFO klayout-drc-deck $KL_VER present; rerun with --klayout-deck to qualify functionally"
    fi
    ;;
  *)
    say "BLOCKED klayout-drc-deck binary '${KL_VER:-absent}' <0.30 crashes on gf180mcu deck (DeepShapeStore). Exact restore (approval-gated, installs KLayout 0.30.9 .deb + apt layer): bash recovery/cp002/eda/scripts/restore_apt_layer.sh --i-approve-apt --full"
    ;;
esac

# --- Full existing gate for the record (core tools) ---
say "INFO running recovery/env_check.sh (full) for the record:"
bash "$METER_ROOT/recovery/env_check.sh" 2>&1 | sed 's/^/  env_check: /'
say "INFO env_check exit=${PIPESTATUS[0]} (FULL FAIL expected while klayout-drc BLOCKED; magic/core PASS lines above are the qualified subset)"

if [ "$gate_fail" -eq 0 ]; then
  say "ENV_QUAL CP005: CONDITIONAL_PASS magic+netgen+PDK+klayout-db qualified for DRC/LVS/PEX via Magic; KLayout foundry DRC BLOCKED (apt approval)"
  exit 0
fi
say "ENV_QUAL CP005: FAIL (see FAIL/BLOCKED lines above; no apt/sudo attempted)"
exit 1
