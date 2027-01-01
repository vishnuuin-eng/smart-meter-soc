#!/usr/bin/env python3
"""Mission164 ECO variants on Mission163 valid GDS (no closing).
Usage: eco164.py <shrink_nm> <diodes 0/1> <out.gds>
shrink: top-cell M3/M4 polygon sizing by -shrink_nm (spacing ECO).
diodes: 3 antenna diodes (CHBR_B, RSTB, CHV_INT2_COMP) nd2ps style:
 COMP+NPLUS+contacts+M1..M5 stack + M5 stub to target trunk."""
import klayout.db as db, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
M163=os.path.join(HERE,"..","mission163_rebuild_lvs")
shrink=int(sys.argv[1]); diodes=int(sys.argv[2]); out=sys.argv[3]
ly=db.Layout(); ly.read(f"{M163}/analog163_routed.gds"); top=ly.top_cell(); top.name="ANALOG164"
padshrink=int(os.environ.get('PADSHRINK','0'))
if shrink or padshrink:
    for gds in (46,42):  # M4, M3 top shapes only
        li=ly.layer(gds,0); reg=db.Region(top.shapes(li)); reg.merge()
        if padshrink:
            small=db.Region(); big=db.Region()
            for p in reg.each():
                bb=p.bbox()
                (small if bb.width()<=500 and bb.height()<=500 else big).insert(p)
            print(f"gds{gds} pad shapes {small.count()} route shapes {big.count()}")
            reg=big.sized(-shrink)+small.sized(-padshrink)
        else:
            reg=reg.sized(-shrink)
        reg.merge()
        top.shapes(li).clear()
        for p in reg.each(): top.shapes(li).insert(p)
        print(f"gds{gds} shrunk {shrink}nm pad {padshrink}nm polygons {reg.count()}")
def box(layer,x1,y1,x2,y2):
    li=ly.layer(layer,0)
    top.shapes(li).insert(db.Box(round(x1*1000),round(y1*1000),round(x2*1000),round(y2*1000)))
def diode(cx,cy,stub):
    # COMP 3x3, NPLUS 3.6x3.6
    box(22,cx-1.5,cy-1.5,cx+1.5,cy+1.5)
    box(32,cx-1.8,cy-1.8,cx+1.8,cy+1.8)
    for dx in (-0.99,-0.33,0.33,0.99):
        for dy in (-0.99,-0.33,0.33,0.99):
            box(33,cx+dx-0.11,cy+dy-0.11,cx+dx+0.11,cy+dy+0.11)
    box(34,cx-1.3,cy-1.3,cx+1.3,cy+1.3)          # M1
    for dx in (-0.5,0.5):
        for dy in (-0.5,0.5):
            box(35,cx+dx-0.13,cy+dy-0.13,cx+dx+0.13,cy+dy+0.13)  # via1
    box(36,cx-1.1,cy-1.1,cx+1.1,cy+1.1)          # M2
    for dx in (-0.5,0.5):
        for dy in (-0.5,0.5):
            box(38,cx+dx-0.13,cy+dy-0.13,cx+dx+0.13,cy+dy+0.13)  # via2
    box(42,cx-0.9,cy-0.9,cx+0.9,cy+0.9)          # M3
    for dx in (-0.4,0.4):
        for dy in (-0.4,0.4):
            box(40,cx+dx-0.13,cy+dy-0.13,cx+dx+0.13,cy+dy+0.13)  # via3
    box(46,cx-0.7,cy-0.7,cx+0.7,cy+0.7)          # M4
    for dx in (-0.35,0.35):
        for dy in (-0.35,0.35):
            box(41,cx+dx-0.13,cy+dy-0.13,cx+dx+0.13,cy+dy+0.13)  # via4
    box(81,cx-0.65,cy-0.65,cx+0.65,cy+0.65)          # M5 plate
    for (x1,y1,x2,y2) in stub: box(81,x1,y1,x2,y2)
if diodes:
    # CHBR_B south trunk y=-1.0: diode (500,-8), stub north
    diode(500,-8,[(499.7,-8,500.3,-0.8)])
    # RSTB east end (1039.8,742.4): diode (1052,733), stub north then west
    diode(1052,733,[(1051.7,733,1052.3,742.7),(1039.5,742.1,1052.3,742.7)])
    # RSTB west island bridge: 0.1um gap x366.7-366.8 at y742.4 (antenna audit)
    box(81,366.3,742.1,367.1,742.7)
    # CHBR_B CLK-stub gap x1432.02-1432.1 at y335: bridge
    box(81,1431.5,334.7,1432.7,335.3)
    print("diodes added: CHBR_B(500,-8) RSTB(1052,733) COMP 3x3=9um2 each + RSTB bridge x366.3-367.1")
ly.write(out); print("wrote",out)
