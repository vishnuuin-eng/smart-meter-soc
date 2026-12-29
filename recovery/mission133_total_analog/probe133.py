#!/usr/bin/env python3
import json, itertools, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
d=json.load(open("floorplan133.json"))
real=[p for p in d["placements"] if not p["name"].startswith("RESERVE")]
assert len(real)==17, len(real)
for a,b in itertools.combinations(real,2):
    assert not (a["x"]<b["x"]+b["w"] and b["x"]<a["x"]+a["w"] and a["y"]<b["y"]+b["h"] and b["y"]<a["y"]+a["h"]), (a,b)
assert d["envelope_um"][0]<=2540 and d["fits_core_width"]
assert abs(d["drawn_um2"]-1890993)<10
assert d["fill_pct"]==74.9
print("PROBE133 PASS envelope",d["envelope_um"],"drawn",d["drawn_um2"],"fill",d["fill_pct"],"% overlaps 0")
