#!/usr/bin/env python3
"""Mission163 spacing cleanup attempt: targeted notch/shave at channel
M4.2a/MT.2a markers from drc161.lyrdb, applied to analog163_routed.gds
(exact corner-fill candidate). Inside-block markers untouched (pre-existing
block-internal/stub geometry; BG/blocks unchanged by scope).
Parallel gap: shave (needed+0.02) off first edge into metal.
Diagonal corner pair: subtract square notch_sz at first edge midpoint tip.
Usage: spacing161.py [notch_um] [out.gds]"""
import klayout.db as db, json, os, sys, re, math
HERE = os.path.dirname(os.path.abspath(__file__))
notch = float(sys.argv[1]) if len(sys.argv) > 1 else 0.12
out = sys.argv[2] if len(sys.argv) > 2 else f"{HERE}/analog163_routed.gds"
route = json.load(open(f"{HERE}/route163.json")); placements = route["placements"]
def in_block(x, y):
    return any(bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3]
               for bb in placements.values())
RULES = {"M4.2a": (46, 0.28), "MT.2a": (81, 0.46)}
txt = open(f"{HERE}/drc163_corner.lyrdb").read()
items = re.findall(r"<item>(.*?)</item>", txt, re.S)
ly = db.Layout(); ly.read(f"{HERE}/analog163_corner.gds")
top = ly.top_cell()
cuts = {46: [], 81: []}
for it in items:
    cat = re.search(r"<category>'([^']+)'</category>", it)
    if not cat or cat.group(1) not in RULES:
        continue
    gds, minsp = RULES[cat.group(1)]
    v = re.findall(r"<value>(.*?)</value>", it, re.S)[0]
    nums = [float(z) for z in re.findall(r"-?[\d.]+", v.split(":",1)[1])]
    coords = [(nums[i], nums[i+1]) for i in range(0, len(nums)-1, 2)]
    if len(coords) < 4 or in_block(*coords[0]):
        continue
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = coords[:4]
    # gap between edge midpoints (approx for these marker classes)
    m1 = ((x1+x2)/2, (y1+y2)/2); m2 = ((x3+x4)/2, (y3+y4)/2)
    gap = math.hypot(m1[0]-m2[0], m1[1]-m2[1])
    horiz = abs(y1-y2) < 1e-6 and abs(y3-y4) < 1e-6
    vert = abs(x1-x2) < 1e-6 and abs(x3-x4) < 1e-6
    diag = abs(m1[0]-m2[0]) > 0.05 and abs(m1[1]-m2[1]) > 0.05
    if (horiz or vert) and not diag:
        depth = (minsp - gap) + 0.02
        if depth <= 0.02 or depth > 0.12:
            continue
        # shave first edge: rect along edge, depth toward away-from-other-edge
        if horiz:
            xa, xb = sorted((x1, x2))
            ya, yb = (y1, y1+depth) if y1 < m2[1] else (y1-depth, y1)
            # interior is opposite the other edge: if other edge above, metal below
            ya, yb = (y1-depth, y1) if m2[1] > y1 else (y1, y1+depth)
        else:
            ya, yb = sorted((y1, y2))
            xa, xb = (x1-depth, x1) if m2[0] > x1 else (x1, x1+depth)
        cuts[gds].append((xa, ya, xb, yb))
    else:
        # diagonal corner pair: square notch at first edge midpoint
        cuts[gds].append((m1[0]-notch/2, m1[1]-notch/2,
                          m1[0]+notch/2, m1[1]+notch/2))
for gds, rects in cuts.items():
    li = ly.layer(gds, 0)
    reg = db.Region(top.shapes(li))
    for xa, ya, xb, yb in [(round(a*100)/100, round(b*100)/100, round(c*100)/100, round(d*100)/100) for a,b,c,d in rects]:
        cut = db.Region(db.Box(round(xa*1000), round(ya*1000),
                               round(xb*1000), round(yb*1000)))
        reg = reg - cut
    reg.merge()
    top.shapes(li).clear()
    for poly in reg.each():
        top.shapes(li).insert(poly)
    print(f"gds{gds}: cuts {len(rects)}")
ly.write(out)
print("wrote", out, "notch", notch)
