#!/usr/bin/env python3
"""Mission168 Rail A ECO: AFE trunk -> AVDD 3.3V, LDO OUT disconnected to VREG25 port.
Cut LDO OUT M4 route, bridge south AVDD/AVDD_AFE M5 trunks, relabel. No BG change."""
import klayout.db as db, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
out=sys.argv[1] if len(sys.argv)>1 else f"{HERE}/analog168_routed.gds"
ly=db.Layout(); ly.read(f"{HERE}/../mission167_geometry_fill/analog167_routed.gds")
top=ly.top_cell(); top.name="ANALOG168"
def B(x1,y1,x2,y2): return db.Box(round(x1*1000),round(y1*1000),round(x2*1000),round(y2*1000))
# 1. cut LDO OUT M4 route (1405.92,4.8)-(1428.68,7.6) at x1416-1417.5
li46=ly.find_layer(46,0); reg=db.Region(top.shapes(li46))
reg-=db.Region(B(1416.0,4.7,1417.5,7.7))
top.shapes(li46).clear(); top.shapes(li46).insert(reg)
# 2. strap AFE M4 route (y4.8-7.6, east of cut) to AVDD M4 route (y4.0-4.4) at x1420
top.shapes(ly.layer(46,0)).insert(B(1420.0,4.0,1421.0,7.6))
# VREG25 port pad on LDO OUT stub west of cut: M5 pad + via4
top.shapes(ly.layer(46,0)).insert(B(1409.2,7.1,1410.8,7.9))
top.shapes(ly.layer(81,0)).insert(B(1409.0,6.4,1411.0,8.4))
top.shapes(ly.layer(41,0)).insert(B(1409.87,7.27,1410.13,7.53))
# 3. relabel AVDD_AFE -> AVDD (AFE trunk side); add VREG25 on LDO stub
for li in ly.layer_indices():
    info=ly.get_info(li)
    for t in list(top.shapes(li).each(db.Shapes.STexts)):
        if t.text.string=="AVDD_AFE":
            nt=db.Text("AVDD",t.text.trans); top.shapes(li).erase(t); top.shapes(li).insert(nt)
            print("relabeled AVDD_AFE->AVDD layer",info.layer)
li81t=ly.find_layer(81,10)
proto=[t for t in top.shapes(li81t).each(db.Shapes.STexts)][0]
nt=proto.text.dup(); nt.string="VREG25"; nt.trans=db.Trans(db.Point(1410000,7400))
top.shapes(li81t).insert(nt)
ly.write(out); print("wrote",out)
