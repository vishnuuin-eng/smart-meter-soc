#!/usr/bin/env python3
"""Mission171 full-chip drawing: analog170 actual GDS tile (south, dummy
clipped in merged GDS; tile shows pre-clip fill), SRAM/pad GDS tiles,
digital stdcells as placement rects, routed wires M2-M5 from merged GDS
top shapes. Composite render, not signoff."""
import re, collections
import klayout.db as db
from PIL import Image, ImageDraw, ImageFont
HOME="/home/hatch"; REC=f"{HOME}/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M171=f"{REC}/mission171_die_integration"
DEF=f"{REC}/mission157_sram_hold/drt157x/chip_pads_routed.def"
PDK=f"{HOME}/workspace/pdk/gf180mcuD/libs.ref"
S=1.1; DIE=3300.0; MX,MY=90,130
W=int(DIE*S)+2*MX; H=int(DIE*S)+MY+260
img=Image.new("RGB",(W,H),(8,8,14)); dr=ImageDraw.Draw(img,"RGBA")
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FR="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(sz,b=True): return ImageFont.truetype(FB if b else FR,sz)
def X(x): return MX+x*S
def Y(y): return MY+(DIE-y)*S
LAYERS=[(22,0,(40,140,60,110)),(30,0,(220,60,60,150)),(34,0,(150,150,150,90)),
 (36,0,(40,90,255,170)),(42,0,(0,200,200,170)),(46,0,(255,210,0,150)),(81,0,(255,80,200,180)),
 (22,4,(40,140,60,50)),(30,4,(220,60,60,50)),(34,4,(150,150,150,40)),(36,4,(40,90,255,50)),
 (42,4,(0,200,200,50)),(46,4,(255,210,0,45)),(81,4,(255,80,200,50))]
def tile(gds,cell=None):
    ly=db.Layout(); ly.read(gds); c=ly.cell(cell) if cell else ly.top_cell()
    bb=c.bbox(); x0,y0=bb.left*ly.dbu,bb.bottom*ly.dbu
    tw,th=max(1,int(round((bb.right-bb.left)*ly.dbu*S))),max(1,int(round((bb.top-bb.bottom)*ly.dbu*S)))
    t=Image.new("RGBA",(tw,th),(0,0,0,0)); td=ImageDraw.Draw(t,"RGBA")
    for lay,dt,col in LAYERS:
        li=ly.find_layer(lay,dt)
        if li is None: continue
        it=db.RecursiveShapeIterator(ly,c,li)
        while not it.at_end():
            sh=it.shape()
            try: poly=sh.polygon.transformed(it.trans())
            except Exception: it.next(); continue
            pts=[((p.x*ly.dbu-x0)*S, th-(p.y*ly.dbu-y0)*S) for p in poly.each_point_hull()]
            if len(pts)>=3: td.polygon(pts,fill=col)
            it.next()
    return t,(x0,y0)
def paste(t,bbox,dx,dy,transpose=None):
    if transpose: t=t.transpose(transpose)
    img.paste(t,(int(round(X(dx))),int(round(Y(dy)-t.height))),t)
dr.rectangle([X(0),Y(DIE),X(DIE),Y(0)],outline=(255,255,255),width=3)
dr.rectangle([X(380),Y(2920),X(2920),Y(380)],outline=(120,120,140),width=2)
# DEF comps
sizes={}
for lef in [f"{PDK}/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef",
            f"{PDK}/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef",
            f"{PDK}/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef"]:
    name=None
    for line in open(lef,errors="ignore"):
        m=re.match(r'\s*MACRO\s+(\S+)',line)
        if m: name=m.group(1)
        m=re.match(r'\s*SIZE\s+([\d.]+)\s+BY\s+([\d.]+)',line)
        if m and name: sizes[name]=(float(m.group(1)),float(m.group(2)))
pat=re.compile(r'-\s+(\S+)\s+(\S+)\s+.*?\b(?:PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)')
comps=[]; incomp=False
for line in open(DEF,errors="ignore"):
    if line.startswith("COMPONENTS"): incomp=True; continue
    if incomp and line.startswith("END COMPONENTS"): break
    if incomp:
        m=pat.search(line)
        if m: comps.append((m.group(1),m.group(2),int(m.group(3))/2000,int(m.group(4))/2000,m.group(5)))
ROT={"W":Image.ROTATE_90,"E":Image.ROTATE_270,"S":Image.ROTATE_180,"FN":Image.FLIP_LEFT_RIGHT,"FS":Image.FLIP_TOP_BOTTOM}
tiles={}
nstd=0
for inst,cell,x,y,orient in comps:
    if "ocd_io" in cell or "sram1024" in cell: continue
    w,h=sizes.get(cell,(0.56,3.92))
    if orient in ("W","E","FW","FE"): w,h=h,w
    col=(70,80,120,255) if "fill" not in cell and "tap" not in cell and "endcap" not in cell else (45,50,70,255)
    dr.rectangle([X(x),Y(y+h),X(x+w),Y(y)],fill=col)
    nstd+=1
print("stdcell rects",nstd)
# routed wires from merged GDS top shapes
ly=db.Layout(); ly.read(f"{M171}/chip171_merged.gds"); top=ly.cell("CHIP171")
for lay,col in [(36,(40,90,255,120)),(42,(0,200,200,120)),(46,(255,210,0,110)),(81,(255,80,200,140))]:
    li=ly.find_layer(lay,0); n=0
    for s in top.each_shape(li):
        b=s.bbox(); dr.rectangle([X(b.left/1000),Y(b.top/1000),X(b.right/1000),Y(b.bottom/1000)],fill=col); n+=1
    print("wire shapes layer",lay,n)
# SRAM + pads tiles
for inst,cell,x,y,orient in comps:
    if "sram1024" in cell:
        if cell not in tiles: tiles[cell]=tile(f"{PDK}/gf180mcu_ocd_ip_sram/gds/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.gds",cell)
        t,bb=tiles[cell]; paste(t,bb,x,y)
    elif "ocd_io" in cell:
        if cell not in tiles: tiles[cell]=tile(f"{PDK}/gf180mcu_ocd_io/gds/gf180mcu_ocd_io.gds",cell)
        t,bb=tiles[cell]; paste(t,bb,x,y,ROT.get(orient))
# analog tile at core offset (bbox min y -15.6)
t,bb=tile(f"{REC}/mission170_fill_signoff/analog170_fill.gds","ANALOG170F")
paste(t,bb,380+bb[0],380+bb[1])
# obstruction outline + labels
dr.rectangle([X(380),Y(1190),X(2726),Y(380)],outline=(255,255,0),width=2)
dr.text((MX,18),"Mission171 full-chip merge: analog170 (Rail A) + digital157 routed + SRAM12 + pads",font=font(30),fill=(255,255,255))
dr.text((MX,58),"Yellow = digital analog-obstruction 2346x810um; analog stubs spill E/N/S (dummy clipped in merged GDS)",font=font(22,False),fill=(255,255,160))
dr.text((X(500),Y(700)),"ANALOG170\nAFE 3.3V",font=font(26),fill=(255,255,255))
dr.text((X(1500),Y(700)),"BG x2",font=font(26),fill=(255,255,255))
dr.text((X(700),Y(2100)),"SRAM 12x",font=font(26),fill=(255,255,255))
dr.text((X(2100),Y(2100)),"DIGITAL routed\nDRT0 ant0",font=font(26),fill=(255,255,255))
ly0=MY+int(DIE*S)+30
dr.text((MX,ly0),"Composite render: analog/SRAM/pad actual GDS, stdcells placement rects, routed wires M2-M5. Merged GDS chip171_merged.gds is the geometry deliverable.",font=font(20,False),fill=(200,200,200))
dr.text((MX,ly0+34),"Not signoff: interface nets unrouted, die fill/DRC/LVS/EM-IR open. Production HOLD.",font=font(20,False),fill=(255,180,180))
img.save(f"{M171}/fullchip171.png")
img.save(f"{HOME}/workspace/fullchip171.png")
print("saved",img.size)
