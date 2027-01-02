#!/bin/sh
# Mission174 probe: verify deliverables present and key numbers in report.
set -e
cd "$(dirname "$0")"
for f in REPORT.md audit174.md audit174.json audit174.py \
         iface/iface_integration.md iface/pin_placement_91.csv \
         iface/rtl/chip_top_iface.v iface/rtl/analog_if.v \
         gen_config174.py gen_config174b.py render174.py \
         mission174_corridor.png collision174b_grt.json; do
  test -s "$f" || { echo "MISSING $f"; exit 1; }
done
grep -q "318 inside BG" REPORT.md
grep -q "5,776" REPORT.md
grep -q "4,390" REPORT.md
grep -q "elaboration PASS" REPORT.md
python3 -c "import json; d=json.load(open('collision174b_grt.json')); assert all(v['overlap_um2']==0.0 for v in d['collision'].values())"
python3 -c "import csv; rows=list(csv.DictReader(open('iface/pin_placement_91.csv'))); assert len(rows)==91, len(rows)"
echo "probe174 PASS"
