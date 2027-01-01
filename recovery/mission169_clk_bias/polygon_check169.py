#!/usr/bin/env python3
"""GDS-polygon short check (Mission162 lesson: rect JSON checker missed
closing-bridged shorts). For each top-cell layer M3/M4/M5, merge actual
GDS polygons; assign each merged polygon the set of nets whose geometry
rect centres fall inside it. A polygon containing >1 net = short.
Also via-box vs other-net rect check. Usage: polygon_check163.py [gds]
"""
import klayout.db as db, json, os, sys, collections, math
HERE=os.path.dirname(os.path.abspath(__file__))
M163=os.path.join(HERE,"..","mission163_rebuild_lvs")
gds=sys.argv[1] if len(sys.argv)>1 else f"{HERE}/analog169_routed.gds"
geom=json.load(open(f"{M163}/geometry163.json"))
# corner fills, if present, are same-net rects
cf=f"{M163}/corner163.json"
rects=[dict(r,net="AVDD" if r["net"]=="AVDD_AFE" else r["net"]) for r in geom["rects"]
       if not (r["net"]=="AVDD_AFE" and r["x1"]>1400 and r["y1"]<10)]
rects.append({"net":"AVDD","layer":0,"x1":1417.5,"y1":7.1,"x2":1428.7,"y2":7.6,"kind":"eco168east"})
rects.append({"net":"VREG25","layer":0,"x1":1405.9,"y1":7.1,"x2":1416.0,"y2":7.6,"kind":"eco168west"})
rects.append({"net":"AVDD","layer":0,"x1":1420,"y1":4.0,"x2":1421,"y2":7.6,"kind":"eco168strap"})
rects.append({"net":"VREG25","layer":0,"x1":1409.2,"y1":7.1,"x2":1410.8,"y2":7.9,"kind":"eco168vreg"})
if os.path.exists(cf):
    for f in json.load(open(cf))["fills"]:
        rects.append({"net":"AVDD" if f["net"]=="AVDD_AFE" else f["net"],"layer":f["layer"],"x1":f["x1"],"y1":f["y1"],
                      "x2":f["x2"],"y2":f["y2"],"kind":"corner_fill"})
for net,x1,y1,x2,y2 in [("CHBR_B",499.7,-8,500.3,-0.8),("RSTB",1051.7,733,1052.3,742.7),
                        ("RSTB",1039.5,742.1,1052.3,742.7),("RSTB",366.3,742.1,367.1,742.7),("CHBR_B",1431.5,334.7,1432.7,335.3)]:
    rects.append({"net":net,"layer":1,"x1":x1,"y1":y1,"x2":x2,"y2":y2,"kind":"eco164"})
for net,layer,x1,y1,x2,y2 in [
 ("CLK_NB",2,1059.8,316.2,1411.3,316.6),("CLK_NB",2,1410.9,316.4,1411.3,329.15),
 ("CLK_NB",0,1410.8,328.6,1411.4,330.9),("CLK_NB",2,1410.9,330.3,1411.3,347.5),
 ("CLK_PB",0,1099.8,318.2,1413.3,318.6),("CLK_PB",2,1412.9,318.4,1413.3,329.15),
 ("CLK_PB",0,1412.8,328.6,1413.4,330.9),("CLK_PB",2,1412.9,330.3,1413.3,349.1),
 ("PB_BIAS",0,1034.44,323.9,1049.2,324.3),("PB_FOLD",0,1037.2,322.7,1077.2,323.1),
 ("PB_FOLD",0,1037.2,228.8,1037.6,323.1),("AVDD",1,1059.7,319.8,1430.2,320.4),
 ("AVSS",0,1036.2,326.4,1124.8,327.0)]:
    rects.append({"net":net,"layer":layer,"x1":x1,"y1":y1,"x2":x2,"y2":y2,"kind":"eco169"})
ly=db.Layout(); ly.read(gds); top=ly.top_cell()
LAY={0:46,1:81,2:42}
shorts=[]
for gl,g in LAY.items():
    li=ly.find_layer(g,0)
    reg=db.Region(top.shapes(li)); reg.merge()
    polys=list(reg.each())
    # spatial index of polygons by bbox
    CELL=50.0; idx=collections.defaultdict(list)
    for i,p in enumerate(polys):
        bb=p.bbox()
        for gx in range(int(bb.left/1000//CELL),int(bb.right/1000//CELL)+1):
            for gy in range(int(bb.bottom/1000//CELL),int(bb.top/1000//CELL)+1):
                idx[(gx,gy)].append(i)
    poly_nets=[set() for _ in polys]
    for r in rects:
        if r["layer"]!=gl: continue
        cx,cy=(r["x1"]+r["x2"])/2,(r["y1"]+r["y2"])/2
        # sample centre + quarter points (thin rects: centre may sit in notch cut)
        pts=[(cx,cy),(r["x1"]+0.25*(r["x2"]-r["x1"]),cy),
             (r["x1"]+0.75*(r["x2"]-r["x1"]),cy),
             (cx,r["y1"]+0.25*(r["y2"]-r["y1"])),
             (cx,r["y1"]+0.75*(r["y2"]-r["y1"]))]
        for px,py in pts:
            for i in idx.get((int(px//CELL),int(py//CELL)),()):
                bb=polys[i].bbox()
                if bb.left<=px*1000<=bb.right and bb.bottom<=py*1000<=bb.top:
                    if polys[i].inside(db.Point(round(px*1000),round(py*1000))):
                        poly_nets[i].add(r["net"]); break
    for i,nets in enumerate(poly_nets):
        if len(nets)>1:
            bb=polys[i].bbox()
            shorts.append((gl,sorted(nets),bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000))
    print(f"layer geom{gl} gds{g}: merged polygons {len(polys)} multi-net {sum(1 for n in poly_nets if len(n)>1)}")
for s in shorts: print("POLYGON SHORT",s)
# via-box check
laymap={"via3":[2,0],"via4":[0,1]}; bad=[]
for net,x,y,k in geom["vias"]:
    for r in geom["rects"]:
        if r["net"]==net or r["layer"] not in laymap[k]: continue
        ox=min(x+.13,r["x2"])-max(x-.13,r["x1"]); oy=min(y+.13,r["y2"])-max(y-.13,r["y1"])
        if ox>0 and oy>0:
            ix1,ix2=max(x-.13,r["x1"]),min(x+.13,r["x2"])
            iy1,iy2=max(y-.13,r["y1"]),min(y+.13,r["y2"])
            if r["layer"]==0 and any(c[0]<=ix1 and c[1]<=iy1 and c[2]>=ix2 and c[3]>=iy2
                                     for c in geom["cuts_m4"]): continue
            bad.append((net,x,y,k,r["net"]))
print("via-box overlaps",bad)
print("polygon shorts",len(shorts))
assert not shorts and not bad
print("polygon_check169 PASS",gds)
