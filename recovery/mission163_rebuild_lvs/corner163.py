#!/usr/bin/env python3
"""Mission163 corner-fill ECO on Mission163-base analog assembly.

Staircase jogs (0.6um pitch, offset segments) create diagonal width necks
at reflex (concave) polygon corners: MT.1/M4.1/M3.1 = 855 of 1179 DRC.
Fill a square into the empty quadrant at each reflex vertex of top-cell
M3/M4/M5 shapes, size adaptive: largest s (<=smax) whose square keeps
>= min-spacing to (a) other-net top rects (geometry163.json) and
(b) subcell (block-internal) metal bboxes on the same GDS layer.
No fill may create a short or a new spacing violation vs those guards.
Same-net / own-polygon proximity is merged away.

Usage: corner163.py [smax_um] [out.gds] [passes]
smax scaled per layer: M5=smax, M3/M4=smax*0.72 (0.32/0.44 width ratio).
"""
import klayout.db as db, json, os, sys, collections, math
HERE = os.path.dirname(os.path.abspath(__file__))
M160 = HERE
smax = float(sys.argv[1]) if len(sys.argv) > 1 else 0.44
out = sys.argv[2] if len(sys.argv) > 2 else f"{HERE}/analog163_corner.gds"
passes = int(sys.argv[3]) if len(sys.argv) > 3 else 1

# geom layer -> (gds layer, min spacing um, size scale)
LAYERS = {0: (46, 0.28, 0.72),   # M4
          1: (81, 0.46, 1.00),   # M5 / metaltop 11K
          2: (42, 0.28, 0.72)}   # M3
geom = json.load(open(f"{HERE}/geometry163.json"))
rects_by_layer = collections.defaultdict(list)
for r in geom["rects"]:
    rects_by_layer[r["layer"]].append(r)

ly = db.Layout(); ly.read(f"{HERE}/analog163_base.gds")
top = ly.top_cell(); top.name = "ANALOG163"
# merge top shapes per layer first (no sizing/closing): staircase rect
# junctions become polygon reflex corners. Polygon-check verified 0
# multi-net merged polygons on base before this step.
for _gds in (46,81,42):
    _li=ly.layer(_gds,0); _reg=db.Region(top.shapes(_li)); _reg.merge()
    top.shapes(_li).clear()
    for _p in _reg.each(): top.shapes(_li).insert(_p)

# --- spatial index of guard boxes: (x1,y1,x2,y2,net or None for block metal)
CELL = 20.0
def build_index(boxes):
    idx = collections.defaultdict(list)
    for b in boxes:
        for gx in range(int(math.floor(b[0]/CELL)), int(math.floor(b[2]/CELL))+1):
            for gy in range(int(math.floor(b[1]/CELL)), int(math.floor(b[3]/CELL))+1):
                idx[(gx, gy)].append(b)
    return idx
def query(idx, x1, y1, x2, y2):
    seen = set(); res = []
    for gx in range(int(math.floor(x1/CELL)), int(math.floor(x2/CELL))+1):
        for gy in range(int(math.floor(y1/CELL)), int(math.floor(y2/CELL))+1):
            for b in idx.get((gx, gy), ()):
                if id(b) not in seen:
                    seen.add(id(b)); res.append(b)
    return res
def box_dist(a, b):
    dx = max(b[0]-a[2], a[0]-b[2], 0.0)
    dy = max(b[1]-a[3], a[1]-b[3], 0.0)
    return math.hypot(dx, dy)

# block-internal metal bboxes per gds layer (exclude top cell shapes)
block_boxes = {}
for gl, (gds, sp, sc) in LAYERS.items():
    li = ly.find_layer(gds, 0)
    boxes = []
    if li is not None:
        it = db.RecursiveShapeIterator(ly, top, li)
        while not it.at_end():
            if it.cell() is not None and it.cell().cell_index() != top.cell_index():
                bb = it.shape().bbox().transformed(it.trans())
                boxes.append((bb.left/1000, bb.bottom/1000, bb.right/1000, bb.top/1000, None))
            it.next()
    block_boxes[gl] = build_index(boxes)
    print(f"layer geom{gl} gds{gds}: block-metal guard boxes {len(boxes)}")

net_index = {gl: build_index([(r["x1"], r["y1"], r["x2"], r["y2"], r["net"])
                              for r in rects_by_layer[gl]]) for gl in LAYERS}

def net_at(gl, x, y):
    for b in query(net_index[gl], x-0.01, y-0.01, x+0.01, y+0.01):
        if b[0]-0.01 <= x <= b[2]+0.01 and b[1]-0.01 <= y <= b[3]+0.01:
            return b[4]
    return None

def point_in_poly(pts, x, y):
    inside = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
        if (y1 > y) != (y2 > y):
            if x < (x2-x1)*(y-y1)/(y2-y1) + x1:
                inside = not inside
    return inside

stats = collections.Counter()
fill_rects = []  # (geom layer, net, x1,y1,x2,y2, s)
for p in range(passes):
    new_fills = []
    for gl, (gds, spacing, scale) in LAYERS.items():
        li = ly.layer(gds, 0)
        smax_l = round(smax * scale * 50) / 50  # 0.02 grid
        polys = []
        for sh in top.shapes(li):
            if sh.is_polygon() or sh.is_box() or sh.is_path():
                polys.append([(pt.x/1000, pt.y/1000) for pt in sh.polygon.each_point_hull()])
        for pts in polys:
            n = len(pts)
            if n < 4:
                continue
            # signed area for orientation
            area2 = sum(pts[i][0]*pts[(i+1) % n][1] - pts[(i+1) % n][0]*pts[i][1]
                        for i in range(n))
            orient = 1 if area2 > 0 else -1
            for i in range(n):
                px, py = pts[i-1]; vx, vy = pts[i]; nx, ny = pts[(i+1) % n]
                v1 = (vx-px, vy-py); v2 = (nx-vx, ny-vy)
                cross = v1[0]*v2[1] - v1[1]*v2[0]
                if cross == 0 or (cross > 0) == (orient > 0):
                    continue  # convex or collinear
                stats["reflex"] += 1
                # empty quadrant: diagonal sample not inside polygon
                quad = None
                for dx in (1, -1):
                    for dy in (1, -1):
                        if not point_in_poly(pts, vx+dx*0.01, vy+dy*0.01):
                            quad = (dx, dy); break
                    if quad: break
                if not quad:
                    stats["no_quad"] += 1; continue
                dx, dy = quad
                # net from interior sample opposite-ish (any inside quadrant)
                net = None
                for qx in (1, -1):
                    for qy in (1, -1):
                        if point_in_poly(pts, vx+qx*0.05, vy+qy*0.05):
                            net = net_at(gl, vx+qx*0.05, vy+qy*0.05)
                            if net: break
                    if net: break
                if net is None:
                    stats["no_net"] += 1; continue
                # exact notch fill: s = min adjacent edge length (jog neck
                # offset 0.22 M5 / 0.16 M3-M4); arbitrary sizes create new
                # necks. Only near-square notches <=0.30um.
                len1 = math.hypot(*v1); len2 = math.hypot(*v2)
                s_exact = min(len1, len2)
                if s_exact > 0.30 or max(len1, len2) > 1.5 * s_exact + 1e-9:
                    stats["not_jog_notch"] += 1; continue
                chosen = 0.0
                s = round(s_exact * 100) / 100
                while s >= s_exact - 0.001:
                    x1, x2 = sorted((vx, vx+dx*s)); y1, y2 = sorted((vy, vy+dy*s))
                    sq = (x1, y1, x2, y2)
                    ok = True
                    for b in query(net_index[gl], x1-spacing, y1-spacing, x2+spacing, y2+spacing):
                        if b[4] != net and box_dist(sq, b) < spacing - 1e-9:
                            ok = False; break
                    if ok:
                        for b in query(block_boxes[gl], x1-spacing, y1-spacing, x2+spacing, y2+spacing):
                            if box_dist(sq, b) < spacing - 1e-9:
                                ok = False; break
                    if ok:
                        chosen = s; break
                    s -= 0.04  # unreachable in exact mode (guard fail = skip)
                if chosen == 0.0:
                    stats["guard_rejected"] += 1; continue
                x1, x2 = sorted((vx, vx+dx*chosen)); y1, y2 = sorted((vy, vy+dy*chosen))
                new_fills.append((gl, net, x1, y1, x2, y2, round(chosen, 3)))
                stats["filled"] += 1
                stats[f"filled_s{round(chosen,2)}"] += 1
    # insert + merge per layer
    for gl, net, x1, y1, x2, y2, s in new_fills:
        li = ly.layer(LAYERS[gl][0], 0)
        top.shapes(li).insert(db.Box(round(x1*1000), round(y1*1000),
                                     round(x2*1000), round(y2*1000)))
    fill_rects.extend(new_fills)
    for gl, (gds, sp, sc) in LAYERS.items():
        li = ly.layer(gds, 0)
        reg = db.Region(top.shapes(li)); reg.merge()
        top.shapes(li).clear()
        for poly in reg.each():
            top.shapes(li).insert(poly)
    print(f"pass {p}: fills {len(new_fills)}")
    if not new_fills:
        break

ly.write(out)
json.dump({"smax": smax, "passes": passes, "stats": dict(stats),
           "fills": [{"layer": gl, "net": net, "x1": x1, "y1": y1,
                      "x2": x2, "y2": y2, "s": s}
                     for gl, net, x1, y1, x2, y2, s in fill_rects]},
          open(f"{HERE}/corner163.json", "w"), indent=1)
print("stats", dict(stats))
print("wrote", out)
