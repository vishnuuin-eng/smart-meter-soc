#!/bin/bash
# usage: run_drc167.sh gds topcell tag
cd "$(dirname "$0")" || exit 1
SHIM=~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission115_bg_layout/shim/klayout
DRC=~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
timeout 900 "$SHIM" -b -r "$DRC" -rd input=$1 -rd report=$PWD/drc$3.lyrdb -rd topcell=$2 -rd variant=D </dev/null > drc$3.log 2>&1
echo "DRC$3 exit:$? items:$(grep -c '<item>' drc$3.lyrdb)"
python3 - "$3" <<'PY'
import re,sys
from collections import Counter
txt=open(f"drc{sys.argv[1]}.lyrdb").read()
items=re.findall(r"<item>(.*?)</item>",txt,re.S); c=Counter()
for it in items:
    m=re.search(r"<category>([^<]+)</category>",it); c[m.group(1).strip("'")]+=1
print(dict(c))
for it in items:
    m=re.search(r"<category>([^<]+)</category>",it); cat=m.group(1).strip("'")
    if not cat.startswith(('DCF','PL.8','M1.4','M2.4','M3.4','M4.4','M5.4','MT.3')):
        v=re.search(r"<value>([^<]+)</value>",it); print(cat, v.group(1)[:160] if v else '')
PY
