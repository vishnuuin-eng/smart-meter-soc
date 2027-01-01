#!/usr/bin/env python3
"""Parse TritonRoute DRC report: count by type/layer/region. Usage: analyze147.py file.rpt"""
import re, sys, collections, json
path = sys.argv[1]
txt = open(path).read()
pat = re.compile(r"violation type: (.+)\n\s+srcs: (.+)\n\s+bbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\) on Layer (\S+)")
rows = pat.findall(txt)
by_type = collections.Counter(r[0] for r in rows)
by_layer = collections.Counter(r[6] for r in rows)
def region(x, y):
    # core 380..2920 both axes (die coords um); analog south y<1190, SRAM NW
    if y < 1190: return "south_analog_strip"
    if x < 2248 and 1190 <= y < 2300: return "sram_band_west"
    if y >= 2300 and x >= 1900: return "north_east"
    if y >= 2300: return "north_west_strip"
    return "east_logic"
by_region = collections.Counter(region((float(r[2])+float(r[4]))/2, (float(r[3])+float(r[5]))/2) for r in rows)
nets = collections.Counter()
for r in rows:
    for n in re.findall(r"net:(\S+)", r[1]): nets[n] += 1
print(json.dumps({"file": path, "total": len(rows), "by_type": dict(by_type),
                  "by_layer": dict(by_layer), "by_region": dict(by_region),
                  "top_nets": nets.most_common(10)}, indent=1))
