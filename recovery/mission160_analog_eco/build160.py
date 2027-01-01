#!/usr/bin/env python3
"""Mission160 build: 159 GDS + ECO rects/vias, AVSS east label moved to x2448,
optional morphological closing (notch fill) on top-cell M3/M4/M5 shapes.
Usage: build160.py [closing_um] [out.gds]"""
import klayout.db as db, json, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
M159=os.path.join(HERE,"..","mission159_analog_assembly")
closing=float(sys.argv[1]) if len(sys.argv)>1 else 0.0
out=sys.argv[2] if len(sys.argv)>2 else f"{HERE}/analog160_routed.gds"
eco=json.load(open(f"{HERE}/eco160.json"))
ly=db.Layout(); ly.read(f"{M159}/analog159_routed.gds")
top=ly.top_cell(); top.name="ANALOG160"
LAY=[ly.layer(46,0),ly.layer(81,0),ly.layer(42,0)]
VIA4=ly.layer(41,0); VIA3=ly.layer(40,0)
for r in eco["eco_rects"]:
    top.shapes(LAY[r["layer"]]).insert(db.Box(round(r["x1"]*1000),round(r["y1"]*1000),
                                              round(r["x2"]*1000),round(r["y2"]*1000)))
for net,x,y,kind in eco["eco_vias"]:
    top.shapes(VIA4 if kind=="via4" else VIA3).insert(
        db.Box(round((x-0.13)*1000),round((y-0.13)*1000),round((x+0.13)*1000),round((y+0.13)*1000)))
# move AVSS east interface label: delete AVSS texts near (2379.8,-14.8), add at (2448,-14.8)
M5TXT=ly.layer(81,10)
for sh in list(top.shapes(M5TXT)):
    if sh.is_text() and sh.text_string=="AVSS":
        p=sh.text_trans.disp
        if abs(p.x/1000-2379.8)<30 and abs(p.y/1000+14.8)<5:
            sh.delete()
top.shapes(M5TXT).insert(db.Text("AVSS",db.Trans(db.Vector(2448000,-14800))))
if closing>0:
    a=int(round(closing*1000))
    for lay in LAY:
        reg=db.Region(top.shapes(lay))
        reg2=reg.sized(a).sized(-a)
        reg2.merge()
        top.shapes(lay).clear()
        for poly in reg2.each():
            top.shapes(lay).insert(poly)
    print("closing applied",closing,"um")
ly.write(out)
print("wrote",out)
