#!/usr/bin/env python3
"""Generate M4/M5 routing obstruction rects (die um) from analog170
circuit metal expanded by spacing margin, rasterised to tiles with
horizontal run merging. Output tiles172.tcl fragment."""
import klayout.db as db
REC = "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
ly = db.Layout(); ly.read(f"{REC}/mission170_fill_signoff/analog170_fill.gds")
ana = ly.cell("ANALOG170F")
TILE = 4000  # nm
out = []
for name, lay, expand in [("Metal4", 46, 400), ("Metal5", 81, 600)]:
    li = ly.find_layer(lay, 0)
    r = db.Region(); r.insert(ana.begin_shapes_rec(li)); r = r.merged()
    r = r.sized(expand).merged()
    r = r.transformed(db.Trans(380000, 380000))
    bb = r.bbox()
    rects = []
    y = (bb.bottom // TILE) * TILE
    while y < bb.top:
        strip = r & db.Region(db.Box(bb.left, y, bb.right, y + TILE))
        # x-intervals of strip polygons
        ivs = []
        for p in strip.each():
            b = p.bbox(); ivs.append((b.left, b.right))
        ivs.sort()
        merged = []
        for a, b in ivs:
            a = (a // TILE) * TILE; b = -(-b // TILE) * TILE
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        for a, b in merged:
            rects.append((a/1000, y/1000, b/1000, (y+TILE)/1000))
        y += TILE
    area = sum((c-a)*(d-b) for a, b, c, d in rects)
    print(name, "rects", len(rects), "area_um2", round(area))
    out.append(f"set tiles_{name} {{")
    for a, b, c, d in rects:
        out.append(f" {{{a:.3f} {b:.3f} {c:.3f} {d:.3f}}}")
    out.append("}")
open(f"{REC}/mission172_digital_reroute/tiles172.tcl", "w").write("\n".join(out) + "\n")
