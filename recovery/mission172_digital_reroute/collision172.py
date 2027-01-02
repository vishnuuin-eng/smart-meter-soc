#!/usr/bin/env python3
"""Mission172 merged collision check: digital DEF routed metal (NETS)
vs analog170 circuit metal (dt0) at die offset (380,380)um.
Usage: collision172.py <def> <out.json>
Widths assumed as Mission171 audit: M2-M4 0.28, M5 0.44 um.
Via landing squares width^2 on both layers approximated by segment
rects only (conservative-ish; vias inside blockage would need pin
access there)."""
import json, re, sys
import klayout.db as db

DEF, OUT = sys.argv[1], sys.argv[2]
REC = "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
WIDTH = {"Metal2": 0.28, "Metal3": 0.28, "Metal4": 0.28, "Metal5": 0.44}
LAY = {"Metal2": 36, "Metal3": 42, "Metal4": 46, "Metal5": 81}
UNITS = 2000.0

# analog circuit regions per layer, die coords (nm)
ly = db.Layout(); ly.read(f"{REC}/mission170_fill_signoff/analog170_fill.gds")
ana = ly.cell("ANALOG170F")
ana_reg = {}
for name, lay in LAY.items():
    li = ly.find_layer(lay, 0)
    r = db.Region(); r.insert(ana.begin_shapes_rec(li)); r = r.merged()
    ana_reg[name] = r.transformed(db.Trans(380000, 380000))

# parse DEF NETS routed segments
dig = {k: db.Region() for k in LAY}
nets_cross = {k: set() for k in LAY}
length_in = {k: 0.0 for k in LAY}
HARD = [(380,380,654.5,721.1),(380,721.1,1810,943.6),(380,943.6,1417.1,1000),
        (716.3,380,991.2,721.1),(1053,380,1327.9,721.1),(1401.1,380,1810,721.1),
        (1810,380,2726.1,1190),(1780,2530,2244.46,2895.82),
        (380,1190,2726.1,1225.2),(2726.1,364.4,2828.5,500)]
def in_hard(x, y):
    return any(a <= x <= c and b <= y <= d for a, b, c, d in HARD)

in_nets = False; cur = None; layer = None; prev = None
seg_re = re.compile(r"\(\s*(-?\d+|\*)\s+(-?\d+|\*)\s*\)")
for line in open(DEF):
    if line.startswith("NETS "): in_nets = True; continue
    if in_nets and line.startswith("END NETS"): break
    if not in_nets: continue
    s = line.strip()
    if s.startswith("- "):
        cur = s[2:].split()[0]; layer = None; prev = None; continue
    if "ROUTED" in s or s.startswith("NEW"):
        m = re.search(r"(?:ROUTED|NEW)\s+(Metal\d)", s)
        if m: layer = m.group(1); prev = None
    if layer in LAY:
        pts = seg_re.findall(s)
        for xs, ys in pts:
            if xs == "*" or ys == "*":
                if prev is None: continue
                x = prev[0] if xs == "*" else int(xs)/UNITS
                y = prev[1] if ys == "*" else int(ys)/UNITS
            else:
                x, y = int(xs)/UNITS, int(ys)/UNITS
            if prev is not None and (x, y) != prev:
                w = WIDTH[layer]/2
                x1, x2 = sorted([prev[0], x]); y1, y2 = sorted([prev[1], y])
                dig[layer].insert(db.Box(int((x1-w)*1000), int((y1-w)*1000),
                                         int((x2+w)*1000), int((y2+w)*1000)))
                mx, my = (prev[0]+x)/2, (prev[1]+y)/2
                if in_hard(mx, my):
                    nets_cross[layer].add(cur)
                    length_in[layer] += abs(x-prev[0]) + abs(y-prev[1])
            prev = (x, y)
    if s.endswith(";"): layer = None; prev = None

res = {}
for name in LAY:
    d = dig[name].merged()
    ov = (d & ana_reg[name]).area()/1e6
    res[name] = {"overlap_um2": round(ov, 1),
                 "nets_midpoint_in_blocked": len(nets_cross[name]),
                 "length_midpoint_in_blocked_um": round(length_in[name], 1)}
    print(name, res[name], flush=True)
json.dump({"def": DEF, "collision": res}, open(OUT, "w"), indent=1)
