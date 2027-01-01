#!/bin/bash
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
for v in "$@"; do
  timeout 900 "$SHIM" -b -r "$DRC" -rd input=$PWD/$v.gds -rd report=$PWD/drc_$v.lyrdb \
    -rd topcell=ANALOG165 -rd variant=D </dev/null > drc_$v.log 2>&1
  echo "$v exit:$? $(grep -E 'DRC RESULT' drc_$v.log | tail -1) items:$(grep -c '<item>' drc_$v.lyrdb)"
  python3 - "$v" <<'EOF'
import re,sys,collections
txt=open(f"drc_{sys.argv[1]}.lyrdb").read()
c=collections.Counter(re.findall(r"<category>'([^']+)'</category>",txt))
print(" ",dict(c.most_common()))
EOF
done
