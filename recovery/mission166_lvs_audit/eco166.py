#!/usr/bin/env python3
"""Mission166 ECO on Mission165 valid GDS: island tie-off.
- M5 stubjog gap bridges (0.02-0.30 um gaps, same-net)
- M4 NB_CASCN bridge, M3 VREF south bridge
- missing terminal via4 + M4 pad at stub starts / M4-stub x M5-trunk
- diode_mk (115/5) over Mission164 antenna diodes for extraction
No closing, no BG change, no fill. Usage: eco166.py [out.gds]"""
import klayout.db as db, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
out=sys.argv[1] if len(sys.argv)>1 else f"{HERE}/analog166_routed.gds"
ly=db.Layout(); ly.read(f"{HERE}/../mission165_channel_spacing/analog165_routed.gds")
top=ly.top_cell(); top.name="ANALOG166"
def box(layer,x1,y1,x2,y2,dt=0):
    li=ly.layer(layer,dt)
    top.shapes(li).insert(db.Box(round(x1*1000),round(y1*1000),round(x2*1000),round(y2*1000)))
# (net, layer, x1,y1,x2,y2) gap bridges, overlap both sides
bridges=[
 ("AVDD_LDO",81,1425.68,15.3,1426.12,16.2),
 ("AVDD_AFE_COMP_V",81,375.7,751.78,376.6,752.22),
 ("AVDD_AFE_INT2_V",81,359.3,734.98,360.2,735.42),
 ("AVSS_COMP_V",81,378.5,754.18,379.4,754.62),
 ("CLK_EN",81,1449.4,394.78,1450.3,395.22),
 ("CLK_M",81,1448.7,388.72,1449.1,389.28),
 ("COMP_CLK1N_COMP_V",81,395.3,770.98,396.2,771.42),
 ("COMP_CLK2_COMP_V",81,397.7,773.38,398.6,773.82),
 ("NB_CASCN_INT2_V",81,371.3,746.98,372.2,747.42),
 ("PB_TAIL_INT2_V",81,373.7,749.38,374.6,749.82),
 ("PHI1B_INT2_V",81,361.7,737.38,362.6,737.82),
 ("PHI2B_CLK",81,1439.05,358.72,1439.55,359.28),
 ("PHI2B_INT2_V",81,364.1,739.78,365.0,740.22),
 ("RSTB_CLK",81,1445.8,382.78,1446.7,383.22),
 ("NB_CASCN_CLK_LDO_M4",46,1429.24,14.7,1429.56,15.7),
]
for net,layer,x1,y1,x2,y2 in bridges: box(layer,x1,y1,x2,y2)
# terminal via4 points (net,x,y): M4 pad 0.38 + via4 0.26
vias=[]
for dx in (0,336.7,673.4):
    vias+=[(f"INT1_phi2_{dx}",256.16+dx,422.6),(f"INT1_phi2b_{dx}",258.8+dx,433.4)]
vias+=[("INT2_V_phi2",135.7,730.4),("INT2_I_phi2",472.4,730.4),("INT2_N_phi2",809.1,730.4),
 ("INT2_V_phi2b",138.34,740.0),("INT2_I_phi2b",475.04,740.0),("INT2_N_phi2b",811.74,740.0),
 ("CHV_vx1",129.76,718.4),("BIAS_vdd",1132.0,518.6),("POR_vdd",1419.2,540.8),("LDO_vdd",1425.9,4.2)]
for net,x,y in vias:
    box(46,x-0.19,y-0.19,x+0.19,y+0.19)   # M4 pad
    box(41,x-0.13,y-0.13,x+0.13,y+0.13)   # via4
# VREF south: old via stack at x1690.4 has no M4 pad (skipped, VCM jog);
# move stack east to x1690.85 with M4 pad + M5 extension, delete old vias
box(81,1690.4,-2.0,1690.98,-1.2)
box(46,1690.6,-1.79,1690.98,-1.41)
box(41,1690.66,-1.73,1690.92,-1.47)
box(40,1690.66,-1.73,1690.92,-1.47)
for g in (40,41):
    li=ly.find_layer(g,0)
    for sh in list(top.shapes(li)):
        bb=sh.bbox()
        if abs(bb.left-1690270)<10 and abs(bb.bottom+1730)<10:
            top.shapes(li).erase(sh); print("deleted dangling via layer",g)
# diode markers over antenna diodes (COMP 3x3 at (500,-8),(1052,733))
for cx,cy in [(500,-8),(1052,733)]:
    box(115,cx-1.5,cy-1.5,cx+1.5,cy+1.5,dt=5)
# LVPWELL + ptap anode tie to AVSS
box(204,496.5,-12.6,503.5,-5.8)          # CHBR_B lvpwell incl tap
box(22,496,-12.2,504,-11.4); box(31,495.84,-12.36,504.16,-11.24)  # ptap COMP/PPLUS
for dx in range(-3,4): box(33,500+dx-0.11,-11.91,500+dx+0.11,-11.69)
box(34,496,-12.1,504,-11.5)              # M1 tap bar
box(34,503.7,-11.8,504.1,1.6)            # M1 strap north to PGA ptap strip
box(204,1049.8,731.3,1055.8,734.7)       # RSTB lvpwell incl tap
box(22,1054.6,731.5,1055.4,734.5); box(31,1054.44,731.34,1055.56,734.66)
for dy in (-1,0,1): box(33,1054.89,733+dy-0.11,1055.11,733+dy+0.11)
box(34,1054.7,731.5,1055.3,734.5)        # M1 tap bar
box(34,1054.8,733,1055.2,754.4)
box(34,1054.6,754.0,1055.4,754.8)          # M1 strap north
box(35,1054.87,754.27,1055.13,754.53); box(36,1054.7,754.1,1055.3,754.7)
box(38,1054.87,754.27,1055.13,754.53); box(42,1054.7,754.1,1055.3,754.7)
box(40,1054.87,754.27,1055.13,754.53); box(46,1054.7,754.1,1055.3,754.7)
box(41,1054.87,754.27,1055.13,754.53); box(81,1051.5,754.1,1055.4,754.7)  # AVSS M5 ext
ly.write(out)
print(f"bridges {len(bridges)} terminal_vias {len(vias)} diode_mk 2 wrote {out}")
