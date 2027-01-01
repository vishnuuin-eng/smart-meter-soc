#!/usr/bin/env python3
"""Mission163 rebuild: Mission159 GDS + Mission160 ECO rects/vias, NO
morphological closing (Mission162: closing shorted 32 nets), via-box
short repairs, M4 via pads, label-on-metal fixes.
Repairs (Mission162 sites):
 - delete redundant endpoint via4 CLK_V16 (1434.2,341.0) on RST M4 stub
   (net already connected via via4 at 336.9) and CHBR (1436,347) via4
   overlapping NB_CASCN stub by 0.02um (connected via 337.7).
 - PHI1B stacked via (1015.4,737.6) on AVSS M4 route: notch AVSS M4
   around via + east bypass jog.
 - RST stacked via (268.4,444.2) on PHI1 M4 route: notch PHI1 M4
   around via + west bypass jog.
"""
import klayout.db as db, json, os
HERE=os.path.dirname(os.path.abspath(__file__))
REC=os.path.join(HERE,"..")
g159=json.load(open(f"{REC}/mission159_analog_assembly/geometry159.json"))
eco=json.load(open(f"{REC}/mission160_analog_eco/eco160.json"))
route=json.load(open(f"{REC}/mission159_analog_assembly/route159.json"))

DELETE_VIAS={("CLK_V16",1434.2,341.0,"via4"),("CHBR",1436.0,347.0,"via4")}
# bypass rects: net, geom layer (0=M4), x1,y1,x2,y2
BYPASS=[("AVSS",0,1016.7,732.8,1017.7,739.3),
        ("AVSS",0,1014.8,738.3,1017.7,739.3),
        ("PHI1",0,267.24,442.6,267.56,445.8),
        ("PHI1",0,267.24,442.6,268.56,442.92),
        ("PHI1",0,267.24,445.48,268.56,445.8)]
# notch cuts on top M4: x1,y1,x2,y2 (remove other-net metal around via)
CUTS=[(1014.6,736.8,1016.2,738.4),(268.0,443.4,268.8,445.0)]

rects=list(g159["rects"])
for r in eco["eco_rects"]: rects.append(dict(r,kind="eco160"))
for net,lay,x1,y1,x2,y2 in BYPASS:
    rects.append({"net":net,"layer":lay,"x1":x1,"y1":y1,"x2":x2,"y2":y2,"kind":"via_repair163"})
vias=[v for v in g159["vias"]
      if (v[0],round(v[1],1),round(v[2],1),v[3]) not in DELETE_VIAS]
assert len(g159["vias"])-len(vias)==2
vias=vias+[list(v) for v in eco["eco_vias"]]
# missing terminal vias found by extraction (labelled net not extracted):
# CHV/PGA_V stub-start viapad5 had no via4 to block M4 pin trunk;
# PHI2/PHI2B stubjog base had no via4 to CLK M4 stub.
ADD_VIAS=[["CHV_INT1_INT2",248.9,370.4,"via4"],
          ["PGA_V_INP_PAD",250.42,135.2,"via4"],
          ["PHI2",1445.0,341.7,"via4"],
          ["PHI2B",1439.6,339.3,"via4"]]
vias=vias+ADD_VIAS

# --- checks: bypass overlap vs other-net same-layer rects (cuts exempt)
def ov(a,b): return min(a[2],b[2])-max(a[0],b[0]), min(a[3],b[3])-max(a[1],b[1])
for net,lay,x1,y1,x2,y2 in BYPASS:
    for r in rects:
        if r["net"]==net or r["layer"]!=lay: continue
        ox,oy=ov((x1,y1,x2,y2),(r["x1"],r["y1"],r["x2"],r["y2"]))
        assert ox<=0 or oy<=0, ("bypass overlap",net,r,ox,oy)
# via-box vs other-net rects on connected layers, minus cuts
laymap={"via3":[2,0],"via4":[0,1]}
bad=[]
for net,x,y,k in vias:
    for r in rects:
        if r["net"]==net or r["layer"] not in laymap[k]: continue
        ox,oy=ov((x-.13,y-.13,x+.13,y+.13),(r["x1"],r["y1"],r["x2"],r["y2"]))
        if ox>0 and oy>0:
            # exempt if overlap fully inside a notch cut (M4 only)
            ix1,ix2=max(x-.13,r["x1"]),min(x+.13,r["x2"])
            iy1,iy2=max(y-.13,r["y1"]),min(y+.13,r["y2"])
            if r["layer"]==0 and any(c[0]<=ix1 and c[1]<=iy1 and c[2]>=ix2 and c[3]>=iy2 for c in CUTS):
                continue
            bad.append((net,x,y,k,r["net"],r["layer"]))
print("via-box overlaps after repair:",bad)
assert not bad

ly=db.Layout(); ly.read(f"{REC}/mission159_analog_assembly/analog159_routed.gds")
top=ly.top_cell(); top.name="ANALOG163"
LAY=[ly.layer(46,0),ly.layer(81,0),ly.layer(42,0)]
VIA4=ly.layer(41,0); VIA3=ly.layer(40,0)
def box(x1,y1,x2,y2): return db.Box(round(x1*1000),round(y1*1000),round(x2*1000),round(y2*1000))
for r in eco["eco_rects"]:
    top.shapes(LAY[r["layer"]]).insert(box(r["x1"],r["y1"],r["x2"],r["y2"]))
for net,x,y,kind in eco["eco_vias"]+ADD_VIAS:
    top.shapes(VIA4 if kind=="via4" else VIA3).insert(box(x-.13,y-.13,x+.13,y+.13))
# delete redundant endpoint vias
for net,x,y,kind in DELETE_VIAS:
    li=VIA4 if kind=="via4" else VIA3; n=0
    for sh in list(top.shapes(li)):
        bb=sh.bbox()
        if abs((bb.left+bb.right)/2000-x)<0.01 and abs((bb.bottom+bb.top)/2000-y)<0.01:
            sh.delete(); n+=1
    print("deleted via",net,x,y,n); assert n>=1
# notch cuts + bypass on M4
reg=db.Region(top.shapes(LAY[0]))
for c in CUTS: reg=reg-db.Region(box(*c))
reg.merge(); top.shapes(LAY[0]).clear()
for p in reg.each(): top.shapes(LAY[0]).insert(p)
for net,lay,x1,y1,x2,y2 in BYPASS:
    top.shapes(LAY[lay]).insert(box(x1,y1,x2,y2))
# M4 via pads 0.44, skip if pad would short other-net M4 (cuts exempt)
rects0=[r for r in rects if r["layer"]==0]
pads=sorted(set((round(v[1],3),round(v[2],3)) for v in vias))
net_at={}
for v in vias: net_at.setdefault((round(v[1],3),round(v[2],3)),v[0])
added=skipped=0; skipped_list=[]
for x,y in pads:
    net=net_at[(x,y)]; bad=False
    for r in rects0:
        if r["net"]==net: continue
        ox,oy=ov((x-.22,y-.22,x+.22,y+.22),(r["x1"],r["y1"],r["x2"],r["y2"]))
        if ox>0 and oy>0:
            ix1,ix2=max(x-.22,r["x1"]),min(x+.22,r["x2"])
            iy1,iy2=max(y-.22,r["y1"]),min(y+.22,r["y2"])
            if any(c[0]<=ix1 and c[1]<=iy1 and c[2]>=ix2 and c[3]>=iy2 for c in CUTS):
                continue
            bad=True; break
    if bad: skipped+=1; skipped_list.append((net,x,y)); continue
    top.shapes(LAY[0]).insert(box(x-.22,y-.22,x+.22,y+.22)); added+=1
print("M4 via pads added",added,"skipped(short)",skipped,skipped_list)
# labels: AVSS east move (160), CHV/PGA_V_INP_PAD edge labels inward
M5TXT=ly.layer(81,10)
moves=[("AVSS",2379.8,-14.8,2448.0,-14.8),
       ("CHV_INT1_INT2",284.6,370.4,283.6,370.4),
       ("PGA_V_INP_PAD",278.6,135.2,277.6,135.2),
       ("PGA_V_INP_PAD",73.4,-14.8,73.7,-14.8)]
for name,ox,oy,nx,ny in moves:
    n=0
    for sh in list(top.shapes(M5TXT)):
        if sh.is_text() and sh.text_string==name:
            p=sh.text_trans.disp
            if abs(p.x/1000-ox)<2 and abs(p.y/1000-oy)<2:
                sh.delete(); n+=1
    top.shapes(M5TXT).insert(db.Text(name,db.Trans(db.Vector(round(nx*1000),round(ny*1000)))))
    print("label move",name,ox,oy,"->",nx,ny,"deleted",n)
ly.write(f"{HERE}/analog163_base.gds")
json.dump({"rects":rects,"vias":vias,"cuts_m4":CUTS,
           "deleted_vias":[list(v) for v in sorted(DELETE_VIAS)],
           "viapads_added":added,"viapads_skipped":skipped_list},
          open(f"{HERE}/geometry163.json","w"))
route["nets"]=47; route["clean_nets"]=47
json.dump(route,open(f"{HERE}/route163.json","w"))
print("wrote analog163_base.gds rects",len(rects),"vias",len(vias))
