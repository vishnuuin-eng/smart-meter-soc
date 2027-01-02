#!/usr/bin/env python3
"""Mission172 post-route crossing check: NETS segment length per layer
inside analog boxes, from a routed DEF. Read-only, streaming.
Usage: check_crossing172.py <routed.def>
Baseline Mission157 (171 audit): hard rects M3 213 / M4 356232 /
M5 408178 um, 810 nets; bbox raster M4 7.49% M5 11.89%.
Pass target: M4/M5 = 0 inside hard rects (stepped) and, for full
variant, 0 inside bbox; north channel reported separately.
Special nets (PDN/AVDD/AVSS stubs) are NOT counted here.
"""
import re, sys, collections

DEF = sys.argv[1]
U = 2000.0
BOXES = {
    "hard_stepped": [(380,380,1810,721.1),(380,721.1,1810,943.6),
                     (380,943.6,1417.1,1000),(1522,943.6,1810,1000),
                     (380,1000,1417,1110),(1810,380,2726.1,1190)],
    "bbox": [(380,380,2726.1,1190)],
    "notch": [(380,1110,1417,1190),(1417,1000,1810,1190),
              (1417.1,943.6,1522,1000)],
    "north_channel_1190_1225": [(380,1190,2726.1,1225.2)],
    "east_corridor": [(2726.1,380,2920,1225.2)],
}
# DEF routed segment:  + ROUTED Metal4 ( x y ) ( x y ) ... ;  also NEW
SEG = re.compile(r"(?:\+ ROUTED|NEW)\s+(Metal\d)(?:\s+\d+)?(?:\s+\+ SHAPE \w+)?\s+((?:\(\s*(?:-?\d+|\*)\s+(?:-?\d+|\*)\s*\)\s*)+)")
PT = re.compile(r"\(\s*(-?\d+|\*)\s+(-?\d+|\*)\s*\)")

def inside_len(p1, p2, box):
    (x1,y1),(x2,y2) = p1,p2
    if y1 == y2 and box[1] <= y1 <= box[3]:
        lo,hi = sorted((x1,x2)); return max(0.0, min(hi,box[2])-max(lo,box[0]))
    if x1 == x2 and box[0] <= x1 <= box[2]:
        lo,hi = sorted((y1,y2)); return max(0.0, min(hi,box[3])-max(lo,box[1]))
    return 0.0

tot = {b: collections.Counter() for b in BOXES}
nets_cross = {b: set() for b in BOXES}
in_nets = False; cur_net = None
with open(DEF) as f:
    for line in f:
        if line.startswith("NETS "): in_nets = True; continue
        if in_nets and line.startswith("END NETS"): break
        if not in_nets: continue
        if line.lstrip().startswith("- "):
            cur_net = line.split()[1]
        for m in SEG.finditer(line):
            layer = m.group(1); pts = []; px = py = None
            for a, b in PT.findall(m.group(2)):  # DEF * = repeat coord
                px = px if a == "*" else int(a)/U
                py = py if b == "*" else int(b)/U
                if px is not None and py is not None: pts.append((px, py))
            for p1,p2 in zip(pts, pts[1:]):
                for bname, boxes in BOXES.items():
                    # boxes within each set are disjoint: sum is exact
                    L = sum(inside_len(p1,p2,b) for b in boxes)
                    if L > 0:
                        tot[bname][layer] += L
                        if layer in ("Metal4","Metal5"): nets_cross[bname].add(cur_net)
for bname in BOXES:
    c = tot[bname]
    print(f"{bname}: " + " ".join(f"{l}={c.get(l,0):.0f}um" for l in
          ["Metal1","Metal2","Metal3","Metal4","Metal5"]) +
          f"  M4/M5 nets={len(nets_cross[bname])}")
