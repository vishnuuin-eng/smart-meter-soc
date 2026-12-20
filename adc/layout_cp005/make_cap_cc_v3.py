#!/usr/bin/env python3
"""CP005 cap CC Int1 v3 = v2 active routing (unchanged) + dummy ring tied
to dummy_vcm. Tie scheme: M3 mesh (inner bands under dummy BOT plates,
via3 to M4 BOT; outer M3 ring) + per-dummy TOP stub outward to an
M4 pad with via4 (M5->M4) / via3 (M4->M3) stack to the outer ring.
Both dummy plates = dummy_vcm by design (shorted dummy caps).
Active placement/straps/ports identical to adc/layout_cp004 v2.
Run: ~/workspace/tools/pnr-venv/bin/python make_cap_cc_v3.py
Nominal ratio only -- NOT mismatch qualification."""
import klayout.db as db, os, json, itertools
ROOT = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter")
SRC = os.path.join(ROOT, "recovery/cp003/analog/layout_test/cap_prim.gds")
OUTDIR = os.path.join(ROOT, "adc/layout_cp005"); os.makedirs(OUTDIR, exist_ok=True)
ly = db.Layout(); ly.read(SRC)
unit = ly.cell("cap_prim")
top = ly.create_cell("cap_cc_int1_v3")
M3, V3, M4, M5, VIA4 = (ly.layer(42,0), ly.layer(40,0), ly.layer(46,0),
                        ly.layer(81,0), ly.layer(41,0))
M3P, M4P, M5P = ly.layer(42,10), ly.layer(46,10), ly.layer(81,10)
U = 1000; PX, PY = 40.0, 38.0; UW, UH = 34.0, 32.8
active = {(1,1):"cf", (2,2):"cf", (2,1):"cs", (1,2):"cd"}
rects = []
def rect(net, layer, x1,y1,x2,y2):
    top.shapes(layer).insert(db.Box(int(round(x1*U)),int(round(y1*U)),
                                    int(round(x2*U)),int(round(y2*U))))
    rects.append((net, layer, x1,y1,x2,y2))
def plate_rects(net_top, net_bot, c, r):
    x, y = c*PX, r*PY
    rects.append((net_bot, M4, x, y, x+UW, y+UH))
    rects.append((net_top, M5, x+1.0, y+1.0, x+31.8, y+31.8))
for c in range(4):
    for r in range(4):
        top.insert(db.CellInstArray(unit.cell_index(),
                   db.Trans(db.Point(int(c*PX*U), int(r*PY*U)))))
        name = active.get((c,r))
        if name: plate_rects(name+"_top", name+"_bot", c, r)
        else: plate_rects("dummy_vcm", "dummy_vcm", c, r)
def vstrap(net, layer, gap, track, y1, y2):
    x = gap*PX - 6 + track
    rect(net, layer, x-0.6, y1, x+0.6, y2); return x
def hjog(net, layer, x1, x2, y):
    rect(net, layer, min(x1,x2), y-0.6, max(x1,x2), y+0.6)
plan = [("cf",(1,1),2,1.2,"east"), ("cf",(2,2),2,4.8,"west"),
        ("cs",(2,1),3,1.2,"east"), ("cd",(1,2),1,4.8,"west")]
port_y = -8.0
for name,(c,r),gap,track,side in plan:   # v2 active routing verbatim
    xtrack = gap*PX-6+track; ymid = r*PY+UH/2; yjog = r*PY - 2.6
    xstub = c*PX + 16.0
    vstrap(f"{name}_top", M5, gap, track, port_y-1.2, yjog)
    hjog(f"{name}_top", M5, xtrack, xstub, yjog)
    rect(f"{name}_top", M5, xstub-0.6, yjog, xstub+0.6, r*PY+6.0)
    if side=="east": hjog(f"{name}_bot", M4, c*PX+33.0, xtrack, ymid)
    else: hjog(f"{name}_bot", M4, xtrack, c*PX+0.5, ymid)
    vstrap(f"{name}_bot", M4, gap, track, port_y-4.2, ymid)
rect("cf_top", M5, 2*PX-6+1.2-0.6, port_y-1.2, 2*PX-6+4.8+0.6, port_y)
rect("cf_bot", M4, 2*PX-6+1.2-0.6, port_y-4.2, 2*PX-6+4.8+0.6, port_y-3.0)
labels = []
for name,(c,r),gap,track,side in plan:
    x = gap*PX-6+track
    top.shapes(M5P).insert(db.Text(f"{name}_top", db.Trans(db.Point(int(x*U), int((port_y-0.6)*U)))))
    top.shapes(M4P).insert(db.Text(f"{name}_bot", db.Trans(db.Point(int(x*U), int((port_y-3.6)*U)))))
    labels += [f"{name}_top", f"{name}_bot"]

# ---- dummy tie (CP005) ----
D = "dummy_vcm"
# outer M3 ring only; BOT tabs outward (parent M4 overlapping plate
# edge clear of mimcap -- via3 under mimcap = extraction errors, and
# child BOT node does not merge without parent M4 overlap: measured
# t_via3under/t_botpad in this dir)
rect(D, M3, -12.5, -12.5, 161.5, -9.5)    # south outer bus
rect(D, M3, -12.5, 155.5, 161.5, 158.5)   # north outer bus
rect(D, M3, -12.5, -12.5, -9.5, 158.5)    # west outer
rect(D, M3, 158.5, -12.5, 161.5, 158.5)   # east outer
def vias(layer, cx, cy, n=3, pitch=0.76, size=0.26):
    for i in range(n):
        for j in range(n):
            x = cx + (i-(n-1)/2)*pitch; y = cy + (j-(n-1)/2)*pitch
            rect(D, layer, x-size/2, y-size/2, x+size/2, y+size/2)
def bot_tab(c, r, direction):
    x, y = c*PX, r*PY; cx, cy = x+17.0, y+UH/2
    if direction == "south":
        rect(D, M4, cx-2, y-3, cx+2, y+0.5)
        rect(D, M3, cx-1.5, -11, cx+1.5, y-1); vias(V3, cx, y-1.5)
    elif direction == "north":
        rect(D, M4, cx-2, y+UH-0.5, cx+2, y+UH+3)
        rect(D, M3, cx-1.5, y+UH+1, cx+1.5, 157); vias(V3, cx, y+UH+1.5)
    elif direction == "west":
        rect(D, M4, x-3, cy-2, x+0.5, cy+2)
        rect(D, M3, -11, cy-1.5, x-1, cy+1.5); vias(V3, x-1.5, cy)
    else:
        rect(D, M4, x+UW-1.4, cy-2, x+UW+2, cy+2)
        rect(D, M3, x+UW+1, cy-1.5, 160, cy+1.5); vias(V3, x+UW+1.5, cy)
for c in range(4):
    bot_tab(c, 0, "south"); bot_tab(c, 3, "north")
for r in (1,2):
    bot_tab(0, r, "west"); bot_tab(3, r, "east")
# TOP stubs outward to M4 pad + via4/via3 stack on outer ring
def top_tie(c, r, direction):
    x, y = c*PX, r*PY; cx, cy = x+16.0, y+UH/2
    if direction == "south":
        rect(D, M5, cx-0.6, -11, cx+0.6, y+6.0); px, py = cx, -11
    elif direction == "north":
        rect(D, M5, cx-0.6, y+26.0, cx+0.6, 157); px, py = cx, 157
    elif direction == "west":
        rect(D, M5, -11, cy-0.6, x+6.0, cy+0.6); px, py = -11, cy
    else:
        rect(D, M5, x+28.0, cy-0.6, 160, cy+0.6); px, py = 160, cy
    rect(D, M4, px-1.5, py-1.5, px+1.5, py+1.5)   # isolated M4 pad
    vias(VIA4, px, py); vias(V3, px+0.38, py+0.38)
for c in range(4):
    top_tie(c, 0, "south"); top_tie(c, 3, "north")
for r in (1,2):
    top_tie(0, r, "west"); top_tie(3, r, "east")
top.shapes(M3P).insert(db.Text("dummy_vcm", db.Trans(db.Point(int(160*U), int(-11*U)))))
labels.append("dummy_vcm")
out = os.path.join(OUTDIR, "cap_cc_int1_v3.gds"); ly.write(out)
def overlap(a,b):
    return max(0,min(a[4],b[4])-max(a[2],b[2]))*max(0,min(a[5],b[5])-max(a[3],b[3]))
shorts = [(a[0],b[0],round(overlap(a,b),3))
          for a,b in itertools.combinations(rects,2)
          if a[1]==b[1] and a[0]!=b[0] and overlap(a,b) > 1e-9]
bb = top.bbox()
res = {"gds": out, "bbox_um": [bb.left/U, bb.bottom/U, bb.right/U, bb.top/U],
       "area_mm2": round((bb.right-bb.left)*(bb.top-bb.bottom)/U/U/1e6,5),
       "units_active": 4, "units_dummy_tied": 12, "ports": labels,
       "same_layer_diff_net_overlaps": shorts}
print(json.dumps(res, indent=1))
assert not shorts, shorts
