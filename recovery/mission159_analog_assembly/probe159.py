#!/usr/bin/env python3
"""Mission159 standalone probe: verifies route159.json/geometry159.json claims.
Checks: 47 nets, clean count matches, 0 same-layer short overlaps among
top-level rects, no floating shield rects (every shield overlaps/touches
same-net non-shield metal on same layer or a via), deliverables present."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(f"{HERE}/route159.json"))
g = json.load(open(f"{HERE}/geometry159.json"))
nets = d["nets"]
assert len(nets) == 47, len(nets)
clean = sum(1 for v in nets.values() if not v["fails"])
assert clean == d["clean_nets"], (clean, d["clean_nets"])
assert d["short_pairs"] == {} and d["short_overlap_area_um2"] == 0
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
# floating shield check
shields = [r for r in rects if r.get("kind") == "shield"]
others = [r for r in rects if r["net"] == "AVSS" and r.get("kind") != "shield"]
vias = [(v[1], v[2]) for v in g["vias"] if v[0] == "AVSS"]
floating = 0
for sh in shields:
    conn = any(r["layer"] == sh["layer"] and
               min(sh["x2"], r["x2"]) - max(sh["x1"], r["x1"]) >= -0.01 and
               min(sh["y2"], r["y2"]) - max(sh["y1"], r["y1"]) >= -0.01
               for r in others)
    if not conn:
        conn = any(sh["x1"]-0.3 <= x <= sh["x2"]+0.3 and
                   sh["y1"]-0.3 <= y <= sh["y2"]+0.3 for x, y in vias)
    if not conn:
        floating += 1
assert floating == 0, f"floating shields {floating}"
for f in ("analog159_routed.gds", "analog159_augmented.spice",
          "analog159_routed_nofill.png", "REPORT.md"):
    p = f"{HERE}/{f}"
    assert os.path.getsize(p) > 1000, f
fails = {n: v["fails"] for n, v in nets.items() if v["fails"]}
print("PROBE159 PASS clean", clean, "/47 shorts 0 shields", len(shields),
      "floating 0 coupling", d["coupling"])
print("fail nets", fails)
