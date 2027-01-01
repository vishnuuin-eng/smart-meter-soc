#!/usr/bin/env python3
"""Mission158 standalone probe: verifies route158.json/geometry158.json claims."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(f"{HERE}/route158.json"))
g = json.load(open(f"{HERE}/geometry158.json"))
nets = d["nets"]
assert len(nets) == 47, len(nets)
clean = sum(1 for v in nets.values() if not v["fails"])
assert clean == d["clean_nets"] == 41, clean
assert d["short_pairs"] == {} and d["short_overlap_area_um2"] == 0
# exact same-layer overlap recheck on rect geometry
rects = g["rects"]
shorts = 0
for i, a in enumerate(rects):
    for b in rects[i+1:]:
        if a["layer"] != b["layer"] or a["net"] == b["net"]:
            continue
        if (min(a["x2"], b["x2"]) - max(a["x1"], b["x1"]) > 0 and
                min(a["y2"], b["y2"]) - max(a["y1"], b["y1"]) > 0):
            shorts += 1
assert shorts == 0, shorts
for f in ("analog158_routed.gds", "analog158_augmented.spice",
          "analog158_routed_nofill.png", "REPORT.md"):
    p = f"{HERE}/{f}"
    assert os.path.getsize(p) > 1000, f
fails = {n: v["fails"] for n, v in nets.items() if v["fails"]}
print("PROBE158 PASS clean", clean, "/47 shorts 0 shields", d["shields"],
      "coupling", d["coupling"])
print("fail nets", fails)
