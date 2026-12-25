#!/bin/bash
# Mission063 Batch1 staged copy of mission062_layout_pex/run_verify062.sh
# Fix: no hardcoded ~/workspace paths. Override via env:
#   KLAYOUT_BIN  klayout launcher (default: ../mission055_layout/klayout055.sh
#                relative to this script, else `klayout` on PATH)
#   PDK_ROOT     gf180 PDK root (default: $HOME/workspace/pdk)
#   GF180_DRC / GF180_LVS  explicit deck paths (override PDK_ROOT layout)
# Usage: run_verify062.sh <bank>...   e.g. run_verify062.sh unit intcaps
# Run from a directory containing <bank>062.gds + <bank>062_schem.spice,
# or set VERIFY062_DIR to that directory.
set -u
cd "${VERIFY062_DIR:-$(dirname "$0")}" || exit 1
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -n "${KLAYOUT_BIN:-}" ]; then
  KL="$KLAYOUT_BIN"
elif [ -x "$SCRIPT_DIR/../mission055_layout/klayout055.sh" ]; then
  KL="$SCRIPT_DIR/../mission055_layout/klayout055.sh"
elif [ -x "../mission055_layout/klayout055.sh" ]; then
  KL="../mission055_layout/klayout055.sh"
else
  KL="$(command -v klayout || true)"
fi
PDK_ROOT="${PDK_ROOT:-$HOME/workspace/pdk}"
DRC="${GF180_DRC:-$PDK_ROOT/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc}"
LVS="${GF180_LVS:-$PDK_ROOT/gf180mcuD/libs.tech/klayout/tech/lvs/gf180mcu.lvs}"
for f in "$KL" "$DRC" "$LVS"; do
  if [ -z "$f" ] || [ ! -e "$f" ]; then
    echo "run_verify062: missing required file: '${f:-<unset>}'" >&2
    echo "Set KLAYOUT_BIN / PDK_ROOT / GF180_DRC / GF180_LVS and retry." >&2
    exit 2
  fi
done
mkdir -p logs
for b in "$@"; do
  timeout 900 "$KL" -b -r "$DRC" -rd input="$PWD/${b}062.gds" \
    -rd report="$PWD/drc_${b}.lyrdb" -rd variant=D -rd run_mode=deep \
    </dev/null > "logs/drc_${b}.log" 2>&1
  echo "drc $b exit:$?"; grep -E "DRC RESULT|Total violations" "logs/drc_${b}.log"
  timeout 900 "$KL" -b -r "$LVS" -rd input="$PWD/${b}062.gds" -rd schematic="$PWD/${b}062_schem.spice" \
    -rd report="$PWD/lvs_${b}.lvsdb" -rd target_netlist="$PWD/extracted_${b}.cir" \
    -rd run_mode=deep -rd metal_top=11K -rd metal_level=5LM -rd mim_option=B \
    -rd mim_cap=2 -rd poly_res=1k -rd combine=true -rd top_lvl_pins=true \
    -rd check_ports=true </dev/null > "logs/lvs_${b}.log" 2>&1
  echo "lvs $b exit:$?"; grep -i -E "netlists match|don't match|ERROR" "logs/lvs_${b}.log" | head -3
done
echo VERIFY062_DONE
