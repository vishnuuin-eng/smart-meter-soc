#!/usr/bin/env python3
"""Add M4 via pads (0.44x0.44) at every via3/via4 in analog159_routed.gds.
Segment/trunk metal alone fails via end-of-line enclosure (V3.4a/V4.3b)."""
import klayout.db as db, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ly = db.Layout(); ly.read(f"{HERE}/analog159_routed.gds")
top = ly.top_cell()
M4 = ly.layer(46, 0)
g0 = json.load(open(f"{HERE}/geometry159.json"))
pads = [(v[1], v[2]) for v in g0["vias"]]  # top-level vias only
# dedupe (stacked vias share xy)
pads = sorted(set((round(x, 3), round(y, 3)) for x, y in pads))
g1 = json.load(open(f"{HERE}/geometry159.json"))
rects0 = [r for r in g1["rects"] if r["layer"] == 0]
net_at0 = {}
for v in g1["vias"]:
    net_at0.setdefault((round(v[1], 3), round(v[2], 3)), v[0])
added = skipped = 0
for x, y in pads:
    net = net_at0.get((x, y))
    bad = any(r["net"] != net and
              min(x+0.22, r["x2"]) - max(x-0.22, r["x1"]) > 0 and
              min(y+0.22, r["y2"]) - max(y-0.22, r["y1"]) > 0 for r in rects0)
    if bad:
        skipped += 1; continue
    top.shapes(M4).insert(db.Box(round((x-0.22)*1000), round((y-0.22)*1000),
                                 round((x+0.22)*1000), round((y+0.22)*1000)))
    added += 1
ly.write(f"{HERE}/analog159_routed.gds")
print("M4 via pads added", added, "skipped(short)", skipped)
# shorts recheck: pads vs other-net M4 rects from geometry159.json
g = json.load(open(f"{HERE}/geometry159.json"))
rects = [r for r in g["rects"] if r["layer"] == 0]
vias = g["vias"]
net_at = {}
for v in vias:
    net_at.setdefault((round(v[1], 3), round(v[2], 3)), v[0])
shorts = 0
for x, y in pads:
    net = net_at.get((x, y))
    for r in rects:
        if r["net"] == net: continue
        ox = min(x+0.22, r["x2"]) - max(x-0.22, r["x1"])
        oy = min(y+0.22, r["y2"]) - max(y-0.22, r["y1"])
        if ox > 0 and oy > 0:
            shorts += 1
            print("PAD SHORT", net, r["net"], x, y)
print("pad short overlaps", shorts)
