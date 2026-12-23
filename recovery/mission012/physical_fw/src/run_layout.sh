#!/bin/bash
# MISSION012 chopper cell: gen -> Magic DRC/extract -> netgen LVS -> PEX
# (fresh session) -> KLayout foundry deck attempt -> ngspice Ron (PEX deck).
# Flow/tools identical to mission003 layout. No installs, no push.
set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
RES="$HERE/evidence/layout"; mkdir -p "$RES"
export PDK_ROOT="$HOME/workspace/pdk"
MAGIC="$HOME/workspace/tools/magic/bin/magic"
NETGEN="$HOME/workspace/tools/pnr-venv/bin/netgen"
NGSPICE="$HOME/workspace/tools/ngspice/bin/ngspice"
KLAYOUT="/usr/bin/klayout"
RC="$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"
SETUP="$PDK_ROOT/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl"
python3 "$HERE/src/gen_chopper.py" "$RES" || exit 1
( cd "$RES" && rm -f -- *.mag *.ext *.gds *_lvs.spice *_pex.spice *_hier.spice )
( cd "$RES" && timeout 300 "$MAGIC" -dnull -noconsole -rcfile "$RC" gen_chop.tcl > chop.magic.log 2>&1 )
echo "magic exit=$?"
grep -E "Total DRC errors|RESULT" "$RES/chop.magic.log" || true
( cd "$RES" && timeout 120 "$NETGEN" -batch lvs "chop_sw_array_lvs.spice chop_sw_array_flat" \
    "schematic.spice chop_sw_array" "$SETUP" chop.lvs.log > /dev/null 2>&1 )
echo "netgen exit=$?"
grep -E "Circuits match|Property errors|match uniquely|Netlists do not match" "$RES/chop.lvs.log" || true
# PEX fresh session (ext2spice lvs mode suppresses caps in-session)
cat > "$RES/pex_extract.tcl" <<'TCL'
load chop_sw_array_flat
select top cell
expand
extract all
ext2spice -o chop_sw_array_pex.spice
quit -noprompt
TCL
( cd "$RES" && timeout 120 "$MAGIC" -dnull -noconsole -rcfile "$RC" pex_extract.tcl > pex_extract.log 2>&1 )
echo "pex exit=$?"; grep -c '^C' "$RES/chop_sw_array_pex.spice" || true
# KLayout foundry DRC attempt (previously BLOCKED: deck crash, not a pass)
( cd "$RES" && timeout 300 "$KLAYOUT" -b -r \
  "$PDK_ROOT/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc" \
  -rd input=chop_sw_array.gds -rd report=chop_sw_array.lyrdb \
  -rd topcell=chop_sw_array_flat > chop.klayout.log 2>&1 )
echo "klayout exit=$?"; tail -5 "$RES/chop.klayout.log"
# ngspice Ron on PEX netlist: PHI=3.3 PHIB=0, INP=1.65, OUTP swept via Vsrc;
# Ron = dV/dI near Vout=Vinp (straight path A). tt models via design.ngspice.
python3 - "$RES" "$PDK_ROOT" <<'PYEOF'
import re, sys
from pathlib import Path
res, pdk = Path(sys.argv[1]), sys.argv[2]
pex = (res/"chop_sw_array_pex.spice").read_text()
# strip .subckt/.ends wrapper lines if present, keep devices+caps
lines = [l for l in pex.splitlines()
         if not l.lower().startswith((".subckt", ".ends", ".end"))]
deck = f"""* MISSION012 chop Ron, PEX netlist, tt
.include {pdk}/gf180mcuD/libs.tech/ngspice/design.ngspice\n.lib {pdk}/gf180mcuD/libs.tech/ngspice/sm141064.ngspice typical
""" + "\n".join(lines) + """
Vphi PHI 0 3.3
Vphib PHIB 0 0
Vin INP 0 1.65
Vinn INN 0 1.65
Vout OUTP 0 1.65
Voutn OUTN 0 1.65
Vvss VSS 0 0
.control
dc Vout 1.60 1.70 0.01
print i(Vout)
.endc
.end
"""
(res/"ron_pex.spice").write_text(deck)
print("ron deck written")
PYEOF
( cd "$RES" && timeout 120 "$NGSPICE" -b ron_pex.spice > ron_pex.log 2>&1 )
echo "ngspice exit=$?"; grep -A15 -i 'Index' "$RES/ron_pex.log" | head -20
ls -l "$RES"
