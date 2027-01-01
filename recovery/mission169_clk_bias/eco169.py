#!/usr/bin/env python3
"""Mission169 CLK nb/pb disconnect ECO on Mission168 Rail-A GDS.
Cut CLK nb/pb M4 stubs at x1426-1428 (east segments stay on global
NB_CASCN/PB_BIAS), draw mirror generator in south strip x1044-1125
y316-327: pfet 6xW5/L2 gate PB_BIAS -> CLK_NB, nfet 6xW5.217/L6
gate PB_FOLD sinks CLK_PB. iref18 frozen (Mission168).
Routes: CLK_NB/CLK_PB M3 east + M4 jog over PHI1 M3 shield + M3
north tap onto CLK internal M4 pin routes. No BG change, no fill.
Usage: eco169.py [out.gds]"""
import klayout.db as db, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
out=sys.argv[1] if len(sys.argv)>1 else f"{HERE}/analog169_routed.gds"
ly=db.Layout(); ly.read(f"{HERE}/../mission168_rail_a/analog168_routed.gds")
top=ly.top_cell(); top.name="ANALOG169"
def B(x1,y1,x2,y2): return db.Box(round(x1*1000),round(y1*1000),round(x2*1000),round(y2*1000))
def box(layer,x1,y1,x2,y2,dt=0):
    top.shapes(ly.layer(layer,dt)).insert(B(x1,y1,x2,y2))
# layers: 21 NWELL 22 COMP 30 POLY 31 PPLUS 32 NPLUS 33 CONT 34 M1
# 35 VIA1 36 M2 38 VIA2 42 M3 40 VIA3 46 M4 41 VIA4 81 M5
def contacts(cx,ys):
    for cy in ys: box(33,cx-0.11,cy-0.11,cx+0.11,cy+0.11)
def via(layer,cx,cy,s=0.13): box(layer,cx-s,cy-s,cx+s,cy+s)
def stack(cx,cy,top_layer):
    """via stack M1->top_layer with pads each level (0.6 sq)."""
    pads={34:(None,35),36:(35,38),42:(38,40),46:(40,41),81:(41,None)}
    order=[34,36,42,46,81]
    for L in order:
        if L>34 or top_layer==34: box(L,cx-0.3,cy-0.3,cx+0.3,cy+0.3)
        if L==top_layer: break
        via(pads[L][1],cx,cy)

# ---- cut CLK nb/pb stubs (top M4 only) ----
li46=ly.find_layer(46,0); reg=db.Region(top.shapes(li46))
reg-=db.Region(B(1426.0,347.0,1428.0,347.6))   # NB stub
reg-=db.Region(B(1426.0,348.6,1428.0,349.2))   # PB stub
top.shapes(li46).clear(); top.shapes(li46).insert(reg)
print("cut NB/PB stubs x1426-1428")

# ---- pfet 6x W5 L2, COMP x1050-1071.8 y318-323, in NWELL ----
box(21,1048.2,316.4,1073.6,326.4)              # NWELL
box(22,1050,318,1071.8,323)                    # COMP
box(31,1049.0,317.0,1072.8,324.0)          # PPLUS
box(22,1050,325.7,1071.8,326.1)                # ntap COMP
box(32,1049.84,325.54,1071.96,326.26)          # ntap NPLUS
contacts(1053, [325.9]); contacts(1060,[325.9]); contacts(1067,[325.9])
box(34,1050,325.6,1071.8,326.2)                # ntap M1 bar
for k in range(7):
    cx=1050.7+3.4*k                            # S/D centre
    contacts(cx,[319.0,320.5,322.0])
    if k%2==0:                                 # source AVDD
        box(34,cx-0.45,318.6,cx+0.45,323.55)   # M1 bar
        via(35,cx,323.3); box(36,cx-0.45,323.0,cx+0.45,323.6)
        box(36,cx-0.3,323.3,cx+0.3,325.5)      # M2 stub to source rail
    else:                                      # drain CLK_NB
        box(34,cx-0.45,316.9,cx+0.45,323.4)
        via(35,cx,317.2)
for k in range(6):
    px=1051.4+3.4*k                            # poly finger
    box(30,px,317.4,px+2,323.6)
    contacts(px+1,[323.3])                     # gate contact north ext
    box(34,px+0.75,323.1,px+1.25,324.5)        # gate M1 stub
box(34,1048.6,323.9,1072.3,324.5)              # gate bar PB_BIAS
box(36,1050,324.9,1072.3,325.5)                # source rail M2 AVDD
box(36,1050,316.9,1072.3,317.5)                # drain rail M2 CLK_NB
via(35,1060,325.9); box(36,1059.55,325.5,1060.45,326.2)  # ntap->source rail

# ---- nfet 6x W5.215 L6, COMP x1078-1123.8 y318-323.215 ----
box(22,1078,318,1123.8,323.215)
box(32,1077.0,317.0,1124.8,324.215)         # NPLUS
box(22,1078,315.7,1123.8,316.1)                # ptap COMP
box(31,1077.84,315.3,1123.96,316.5)          # ptap PPLUS
for cx in (1085,1100,1115): contacts(cx,[315.9])
box(34,1078,315.55,1123.8,316.25)                # ptap M1 bar
for k in range(7):
    cx=1078.7+7.4*k
    contacts(cx,[319.0,320.6,322.2])
    if k%2==0:                                 # source AVSS
        box(34,cx-0.45,318.6,cx+0.45,323.55)
        via(35,cx,323.3); box(36,cx-0.45,323.0,cx+0.45,323.6)
        box(36,cx-0.3,323.3,cx+0.3,325.5)
    else:                                      # drain CLK_PB
        box(34,cx-0.45,316.9,cx+0.45,323.4)
        via(35,cx,317.2)
for k in range(6):
    px=1079.4+7.4*k
    box(30,px,317.4,px+6,323.815)
    contacts(px+3,[323.5])
    box(34,px+2.75,323.3,px+3.25,324.5)
box(34,1076.6,323.9,1124.3,324.5)              # gate bar PB_FOLD
box(36,1078,324.9,1124.8,325.5)                # source rail M2 AVSS
box(36,1078,316.9,1123.6,317.5)                # drain rail M2 CLK_PB
box(36,1124.2,315.6,1124.8,325.2)  # ptap east M2 riser
box(34,1119.55,315.55,1124.8,316.25)             # ptap bar east ext to riser via
via(35,1124.5,315.9)

# ---- terminal stacks + routes ----
stack(1048.9,324.2,46)                         # PB_BIAS gate stack
box(46,1034.44,323.9,1049.2,324.3)             # PB_BIAS M4 west to trunk
stack(1076.9,324.2,46)                         # PB_FOLD gate stack
box(46,1076.6,322.7,1077.2,324.5)              # stub south
box(46,1037.2,322.7,1077.2,323.1)              # PB_FOLD M4 west
box(46,1037.2,228.8,1037.6,323.1)              # PB_FOLD M4 south riser
box(42,1033.7,228.6,1037.6,229.0)              # M3 jog west
via(40,1034.0,228.8); box(46,1033.7,228.5,1034.3,229.1)  # tap PB_FOLD trunk
via(40,1037.4,228.8); box(46,1037.1,228.5,1037.7,229.1)
# AVDD: source rail stack + M5 east route to AVDD trunk
via(38,1060,325.2); box(42,1059.7,324.9,1060.3,325.5)
via(40,1060,325.2); box(46,1059.7,324.9,1060.3,325.5)
via(41,1060,325.2); box(81,1059.7,319.8,1060.3,325.5)
box(81,1059.7,319.8,1430.2,320.4)              # AVDD M5 east
box(81,1429.6,320.4,1430.2,325.4)              # north to AVDD M5 horiz
# AVSS: source rail east stack + M4 west + M3 jog to shield trunk
via(38,1124.5,325.2); box(42,1124.2,324.9,1124.8,327.0)
via(40,1124.5,326.7); box(46,1036.2,326.4,1124.8,327.0)
via(40,1036.0,326.7); box(46,1035.7,326.4,1036.3,327.0); box(42,1032.4,326.4,1036.3,327.0)
via(40,1032.7,326.7); box(46,1032.4,326.4,1033.0,327.0)
# CLK_NB M3 east + jog + north tap
via(38,1060,317.2); box(42,1059.7,316.9,1060.3,317.5)
box(42,1059.8,316.2,1060.2,317.5)
box(42,1059.8,316.2,1411.3,316.6)
box(42,1410.9,316.4,1411.3,329.15)
via(40,1411.1,328.9); box(46,1410.8,328.6,1411.4,330.9)
via(40,1411.1,330.6); box(42,1410.9,330.3,1411.3,347.5)
via(40,1411.1,347.3); box(46,1410.8,347.1,1411.4,347.5)
# CLK_PB M3 east + jog + north tap
via(38,1100,317.2); box(42,1099.7,316.9,1100.3,317.5)
via(40,1100,317.2); box(46,1099.8,316.9,1100.2,318.6)
box(46,1099.8,318.2,1413.3,318.6)
via(40,1413.1,318.4); box(42,1412.8,318.1,1413.4,318.7)
box(42,1412.9,318.4,1413.3,329.15)
via(40,1413.1,328.9); box(46,1412.8,328.6,1413.4,330.9)
via(40,1413.1,330.6); box(42,1412.9,330.3,1413.3,349.1)
via(40,1413.1,348.9); box(46,1412.8,348.7,1413.4,349.1)
ly.write(out); print("wrote",out)
