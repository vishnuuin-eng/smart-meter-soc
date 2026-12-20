#!/usr/bin/env python3
"""CP004 common-centroid Int1 cap array geometry (klayout.db, no Magic).

Unit = CP003 cap_prim cell copied verbatim (2 pF MIM, DRC0/LVS PASS in
CP003 as a primitive). Active 2x2: Cf = diagonal pair (2 units = 4 pF),
Cs/Cd = other diagonal (1 unit each = 2 pF); dummy ring 12 units tied
to dummy_vcm (both plates). Symmetric gap-track straps to south ports.

STATUS: geometry + self-checks only. Magic/KLayout-binary DRC, netgen
LVS and PEX are BLOCKED today (env_check FULL FAIL: libGLU/apt layer).
Ratio is nominal by unit count, NOT mismatch-qualified.
Run with venv python (klayout.db): ~/workspace/tools/pnr-venv/bin/python
"""
import klayout.db as db, os, json, itertools

ROOT = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter")
SRC = os.path.join(ROOT, "recovery/cp003/analog/layout_test/cap_prim.gds")
OUTDIR = os.path.join(ROOT, "adc/layout_cp004"); os.makedirs(OUTDIR, exist_ok=True)
ly = db.Layout(); ly.read(SRC)
unit = ly.cell("cap_prim")
top = ly.create_cell("cap_cc_int1_v2")
M4, M5, VIA4 = ly.layer(46,0), ly.layer(81,0), ly.layer(41,0)
M4P, M5P = ly.layer(46,10), ly.layer(81,10)
U = 1000  # dbu per um
PX, PY = 40.0, 38.0           # pitch um; unit bbox 34.0 x 32.8
UW, UH = 34.0, 32.8
# active map (col,row) -> cap name ; row0 = south
active = {(1,1):"cf", (2,2):"cf", (2,1):"cs", (1,2):"cd"}
rects = []  # (net, layer, x1,y1,x2,y2) um, for overlap/spacing self-check
def rect(net, layer, x1,y1,x2,y2):
    top.shapes(layer).insert(db.Box(int(x1*U),int(y1*U),int(x2*U),int(y2*U)))
    rects.append((net, layer, x1,y1,x2,y2))
def plate_rects(net_top, net_bot, c, r):
    x, y = c*PX, r*PY
    rects.append((net_bot, M4, x, y, x+UW, y+UH))                    # BOT plate M4
    rects.append((net_top, M5, x+1.0, y+1.0, x+31.8, y+31.8))       # TOP plate M5
for c in range(4):
    for r in range(4):
        top.insert(db.CellInstArray(unit.cell_index(), db.Trans(db.Point(int(c*PX*U), int(r*PY*U)))))
        name = active.get((c,r))
        if name: plate_rects(name+"_top", name+"_bot", c, r)
        else: plate_rects("dummy_vcm", "dummy_vcm", c, r)
# gap tracks: vertical gap g (west of col g, g=0..4; gap_left = g*PX-6)
# tracks rel gap_left: active A +1.2, active B +3.0, dummy +4.8 (w=1.2)
def vstrap(net, layer, gap, track, y1, y2):
    x = gap*PX - 6 + track
    rect(net, layer, x-0.6, y1, x+0.6, y2); return x
def hjog(net, layer, x1, x2, y):
    rect(net, layer, min(x1,x2), y-0.6, max(x1,x2), y+0.6)
# active straps: cf pair shares gap2 (middle) track A (same net);
# cs east gap3 track A; cd west gap1 track B (adjacent its plate).
# Dummy ring is placed for matching environment; dummy tie routing is
# NOT done here (floating dummy = signoff TODO, proposed M3 mesh +
# via stacks; same-layer M4/M5 mesh would short active straps).
plan = [("cf",(1,1),2,1.2,"east"), ("cf",(2,2),2,4.8,"west"),
        ("cs",(2,1),3,1.2,"east"), ("cd",(1,2),1,4.8,"west")]
port_y = -8.0
# v2 routing (2026-12-20 step 5bg): CP004 v1 east/west M5 jogs never
# reached the inset M5 top plate (east jog started 1.2um past plate
# edge; west jog touched at a line) and M4 jogs overlapped mimcap
# (39 extraction errors, TOP plates floating). CP003 connected TOP
# from the south. v2: TOP M5 strap in gap track to the horizontal
# row-gap below the unit, jog to plate centre, stub north into M5
# plate; BOT M4 jog at ymid limited to plate edge clear of mimcap
# (east rel 33..34, west rel 0..0.5; mimcap rel 0.6..32.2).
for name,(c,r),gap,track,side in plan:
    xtrack = gap*PX-6+track
    ymid = r*PY+UH/2
    # TOP (M5)
    yjog = r*PY - 2.6
    xstub = c*PX + 16.0
    vstrap(f"{name}_top", M5, gap, track, port_y-1.2, yjog)
    hjog(f"{name}_top", M5, xtrack, xstub, yjog)
    rect(f"{name}_top", M5, xstub-0.6, yjog, xstub+0.6, r*PY+6.0)
    # BOT (M4)
    if side=="east":
        hjog(f"{name}_bot", M4, c*PX+33.0, xtrack, ymid)
    else:
        hjog(f"{name}_bot", M4, xtrack, c*PX+0.5, ymid)
    vstrap(f"{name}_bot", M4, gap, track, port_y-4.2, ymid)
# join cf pair straps with south buses (top/bot at different y so
# port labels do not share an XY)
rect("cf_top", M5, 2*PX-6+1.2-0.6, port_y-1.2, 2*PX-6+4.8+0.6, port_y)
rect("cf_bot", M4, 2*PX-6+1.2-0.6, port_y-4.2, 2*PX-6+4.8+0.6, port_y-3.0)
labels = []
for name,(c,r),gap,track,side in plan:
    x = gap*PX-6+track
    top.shapes(M5P).insert(db.Text(f"{name}_top", db.Trans(db.Point(int(x*U), int((port_y-0.6)*U)))))
    top.shapes(M4P).insert(db.Text(f"{name}_bot", db.Trans(db.Point(int(x*U), int((port_y-3.6)*U)))))
    labels += [f"{name}_top", f"{name}_bot"]
top.shapes(M4P).insert(db.Text("dummy_ring_untied_TODO", db.Trans(db.Point(int(2*U), int(2*U)))))
labels.append("dummy_ring_untied_TODO")
out = os.path.join(OUTDIR, "cap_cc_int1_v2.gds"); ly.write(out)
# ---- self-checks ----
def overlap(a,b):
    return max(0,min(a[4],b[4])-max(a[2],b[2]))*max(0,min(a[5],b[5])-max(a[3],b[3]))
def dist(a,b):
    dx = max(b[2]-a[4], a[2]-b[4], 0); dy = max(b[3]-a[5], a[3]-b[5], 0)
    return (dx*dx+dy*dy)**0.5
shorts, min_sp = [], 1e9
for a,b in itertools.combinations(rects,2):
    if a[1]!=b[1] or a[0]==b[0]: continue
    if overlap(a,b) > 1e-9: shorts.append((a[0],b[0],round(overlap(a,b),3)))
    else: min_sp = min(min_sp, dist(a,b))
cent = {}
for name in ("cs","cd","cf"):
    pts = [(c*PX+UW/2, r*PY+UH/2) for (c,r),n in active.items() if n==name]
    cent[name] = [round(sum(p[i] for p in pts)/len(pts),3) for i in (0,1)]
bb = top.bbox()
res = {"gds": out, "bbox_um": [bb.left/U, bb.bottom/U, bb.right/U, bb.top/U],
       "area_mm2": round((bb.right-bb.left)*(bb.top-bb.bottom)/U/U/1e6,5),
       "units_active": 4, "units_dummy": 12, "centroids_um": cent,
       "array_centre_um": [1.5*PX+UW/2, 1.5*PY+UH/2],
       "same_layer_diff_net_overlaps": shorts,
       "min_diff_net_same_layer_spacing_um": round(min_sp,3),
       "ports": labels,
       "status": "v2 south-TOP routing; DRC/extract/LVS in CAP_CC_V2_RESULTS.md"}
print(json.dumps(res, indent=1))
assert not shorts, shorts
assert cent["cf"] == res["array_centre_um"]
