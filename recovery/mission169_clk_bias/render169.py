#!/usr/bin/env python3
"""Mission165 no-fill PNG: analog assembly GDS geometry + top-level routing.
Core-local coords; die offset (380,380) noted. Run with klayout venv python."""
import klayout.db as db, os, json
from PIL import Image, ImageDraw, ImageFont
HERE=os.path.dirname(os.path.abspath(__file__))
S=1.6; MX,MY=90,150
X0,X1,Y0,Y1=-40,2560,-45,880
W=int((X1-X0)*S)+2*MX; H=int((Y1-Y0)*S)+MY+260
img=Image.new("RGB",(W,H),(8,8,14)); dr=ImageDraw.Draw(img,"RGBA")
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(sz,b=True): return ImageFont.truetype(FB if b else FR,sz)
def X(x): return MX+(x-X0)*S
def Y(y): return MY+(Y1-y)*S
LAYERS=[(12,0,(70,40,110,110)),(204,0,(60,60,90,90)),(21,0,(0,90,90,100)),
 (22,0,(30,163,60,95)),(31,0,(200,120,30,130)),(32,0,(230,200,40,130)),
 (30,0,(230,40,40,160)),(62,0,(255,140,0,190)),(49,0,(150,150,150,80)),
 (33,0,(220,220,220,150)),(34,0,(40,90,255,170)),(35,0,(140,180,255,190)),
 (36,0,(0,200,200,170)),(38,0,(163,255,255,190)),(42,0,(40,220,90,170)),
 (40,0,(180,255,190,190)),(46,0,(255,210,0,150)),(41,0,(255,240,163,210)),
 (81,0,(255,60,200,200)),(75,0,(255,120,60,210)),(53,0,(255,80,80,190)),
 (22,4,(30,163,60,60)),(30,4,(230,40,40,60)),(34,4,(40,90,255,60)),(36,4,(0,200,200,60)),(42,4,(40,220,90,60)),(46,4,(255,210,0,60)),(81,4,(255,60,200,60))]
ly=db.Layout(); ly.read(f"{HERE}/analog169_routed.gds"); top=ly.top_cell()
stats={}
for layer,dt,col in LAYERS:
    li=ly.find_layer(layer,dt)
    if li is None: continue
    it=db.RecursiveShapeIterator(ly,top,li); n=0
    while not it.at_end():
        sh=it.shape()
        try: poly=sh.polygon.transformed(it.trans())
        except Exception: it.next(); continue
        pts=[(X(p.x/1000),Y(p.y/1000)) for p in poly.each_point_hull()]
        if len(pts)>=3: dr.polygon(pts,fill=col); n+=1
        it.next()
    stats[layer]=n
print("polygons",stats)
aux=json.load(open(f"{HERE}/../mission163_rebuild_lvs/route163.json"))
for name,bb in aux["placements"].items():
    dr.rectangle([X(bb[0]),Y(bb[3]),X(bb[2]),Y(bb[1])],outline=(255,255,120,220),width=2)
    dr.text((X((bb[0]+bb[2])/2),Y((bb[1]+bb[3])/2)),name,font=font(26),
            fill=(255,255,120),anchor="mm",stroke_width=3,stroke_fill=(0,0,0))
dr.rectangle([X(0),Y(810),X(2346.1),Y(0)],outline=(255,255,255),width=3)
dr.text((X(1170),Y(838)),"interface channel y810-850 (to digital/SRAM)",font=font(28),
        fill=(170,220,255),anchor="mm")
dr.text((MX,26),"Mission169 CLK nb/pb disconnect: mirror generator iref18, Rail A (no fill)",font=font(46),fill=(255,255,255))
dr.text((MX,84),"B137 BG-right, core-local um (die = +380,+380), envelope 2346x810  •  M3 green / M4 yellow / M5 magenta routing over block GDS",
        font=font(30,False),fill=(200,200,220))
ly0=MY+int((Y1-Y0)*S)+24
notes=["Actual block GDS polygons (BG140/BG140x2+PGA150/LDO150/BIAS150+INT-COMP-POR-CLK134) + routed M3/M4/M5 top-level nets, VSS shields, escape stubs.",
"BG trim/clock bundle stubbed south/north as interface (not routed to digital). South y<0 = core-to-pad perimeter channel. ECO at LDO east fanout x1409-1421,y4-8: OUT cut, AFE M4 strapped to AVDD M4, VREG25 pad.",
"47/47 nets, 0 shorts polygon-verified; antenna 0, deep LVS MATCH vs assumed mapping. Candidate only: production HOLD, not fully qualified."]
for i,n in enumerate(notes):
    dr.text((MX,ly0+i*40),n,font=font(26,False),fill=(190,190,205))
out=f"{HERE}/analog169_routed_nofill.png"; img.save(out)
print("saved",out,img.size,os.path.getsize(out))
