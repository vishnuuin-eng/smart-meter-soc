#!/usr/bin/env python3
"""Mission167 geometry ECO on Mission166 GDS. No closing/BG/fill.
Usage: eco167.py [out.gds]"""
import klayout.db as db, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
out=sys.argv[1] if len(sys.argv)>1 else f"{HERE}/analog167_routed.gds"
ly=db.Layout(); ly.read(f"{HERE}/../mission166_lvs_audit/analog166_routed.gds")
top=ly.top_cell(); top.name="ANALOG167"
def B(x1,y1,x2,y2): return db.Box(round(x1*1000),round(y1*1000),round(x2*1000),round(y2*1000))
def add(layer,x1,y1,x2,y2):
    top.shapes(ly.layer(layer,0)).insert(B(x1,y1,x2,y2))
# delete redundant via4 (exact bbox) - V4.2a pairs
del_vias=[(1432.27,334.87,1432.53,335.13),(1430.67,36.87,1430.93,37.13),(1435.87,337.27,1436.13,337.53),(954.07,416.47,954.33,416.73)]
li=ly.find_layer(41,0); n=0
for sh in list(top.shapes(li)):
    bb=sh.bbox()
    for (x1,y1,x2,y2) in del_vias:
        if (bb.left,bb.bottom,bb.right,bb.top)==(round(x1*1000),round(y1*1000),round(x2*1000),round(y2*1000)):
            top.shapes(li).erase(sh); n+=1
print("deleted vias",n)
add(41,954.07,416.56,954.33,416.82)  # via4 recentred in widened pad
# M4.3 min-area pads enlarge (CLK_EN east, CLK_M west)
add(46,1450.24,394.65,1451.0,395.35)
add(46,1448.0,388.55,1448.745,389.45)
# MT.4 min-area interface square extend south
add(81,163.72,-15.6,164.28,-14.52)
# MT width necks / corner merges
add(81,721.5,721.8,722.5,722.4)
add(81,385.5,721.8,386.5,722.4)
add(81,1439.05,358.5,1439.55,359.28)   # PHI2B bridge widen south
add(81,1438.78,358.5,1439.3,359.3)     # PHI2B bridge align west edge
add(81,1459.1,425.3,1459.7,425.88)     # MT.2a self-notch corner merge
# M4 width necks: via-pad widening
add(46,657.6,763.7,658.2,764.3)
add(46,953.9,416.48,954.5,416.9)
add(46,1437.4,338.2,1437.96,338.8)
add(46,1430.35,36.7,1431.05,37.7)
add(46,1433.46,328.86,1433.905,329.1)  # reflex fill align west edge
add(46,1433.74,328.5,1435.54,328.86)   # thicken thin M4 bar south
# cut M4 bottom step at x954 (straighten pad bottom to 416.48)
li46=ly.find_layer(46,0); reg46=db.Region(top.shapes(li46))
reg46-=db.Region(B(953.9,416.35,954.5,416.48))
top.shapes(li46).clear(); top.shapes(li46).insert(reg46)
# BIAS150 cell-local MT.2a: two nets 0.1um apart; shave lower bar top
# 68.3->67.94 for 0.46 spacing (fill would short AVSS|NB_CASCN, LVS-caught)
bias=ly.cell("BIAS150"); li81b=ly.find_layer(81,0)
regb=db.Region(bias.shapes(li81b)); regb-=db.Region(B(54.9,67.94,65.1,68.35))
bias.shapes(li81b).clear(); bias.shapes(li81b).insert(regb)
# BG south top-stub shave (top cell only, BG cell untouched): align stub
# edges to BG pin edges below y=0
li81=ly.find_layer(81,0)
reg=db.Region(top.shapes(li81))
for (x1,y1,x2,y2) in [(1962.9,-0.5,1963.09,2.0),(1963.53,-0.5,1963.75,2.0),(1961.69,-0.5,1961.95,2.0)]:
    reg-=db.Region(B(x1,y1,x2,y2))
top.shapes(li81).clear()
top.shapes(li81).insert(reg)
ly.write(out); print("wrote",out)
