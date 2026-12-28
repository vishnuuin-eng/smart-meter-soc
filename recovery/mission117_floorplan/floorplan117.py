#!/usr/bin/env python3
"""Mission117 analog floorplan only. Units um, origin SW of analog region.
Block sizes are planning envelopes [E] except BG core 410x239 drawn [M115].
No layout/DRC/LVS claim."""
import json, itertools
from PIL import Image, ImageDraw, ImageFont

W,H=1560,900
# x,y,w,h,label,sub,color,group
B=[]
for i,(ch,y) in enumerate([("V",690),("I",500),("N",310)]):
    B+=[
     (20,y,230,170,f"PGA {ch}","OTA+chop+R+boot","#c0392b","channel"),
     (270,y,210,170,f"ADC Int1 {ch}","OTA+Cs2p","#2471a3","channel"),
     (500,y,190,170,f"Int2 {ch}","OTA+caps","#2e86c1","channel"),
     (710,y,110,170,f"COMP {ch}","preamp+bucket","#7d3c98","channel"),
     (840,y,90,170,f"IF {ch}","decap/route","#808b96","reserve"),
    ]
B+=[
 (20,20,280,250,"LDO","pass+div+comp\n2 ext caps","#b7950b","shared"),
 (320,20,170,250,"POR","bias_valid FSM","#935116","shared"),
 (510,20,200,250,"BIAS + Vcm","gen+refs","#117a65","shared"),
 (730,20,200,250,"CLOCKGEN","chop/sample\nshielded","#616a6b","shared"),
 (990,640,410,239,"BG core A","410x239 drawn M115","#1e8449","bg"),
 (990,381,410,239,"BG core B (mirrored)","410x239 drawn M115","#1e8449","bg"),
 (990,140,410,221,"BG DAC + SC notch + buffer","trim+avg+buf","#28b463","bg"),
 (990,20,410,100,"BG startup+chop+caps","to draw","#82e0aa","bg"),
 (1440,20,100,860,"DECAP /\nGUARD","L-strip\nreserve","#808b96","reserve"),
]
# overlap check
for a,b in itertools.combinations(B,2):
    ox=min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0]); oy=min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1])
    assert ox<=0 or oy<=0, (a[4],b[4],ox,oy)
rows=[{"block":b[4],"x":b[0],"y":b[1],"w_um":b[2],"h_um":b[3],
       "area_um2":b[2]*b[3],"aspect_w_h":round(b[2]/b[3],2),"group":b[7]} for b in B]
tot=sum(r["area_um2"] for r in rows)
print(f"region {W}x{H}={W*H} um2  blocks {tot} um2  fill {tot/(W*H)*100:.1f}%  free/route {W*H-tot}")
for r in rows: print(r)
json.dump({"region_um":[W,H],"region_area_um2":W*H,"block_area_um2":tot,
           "fill_pct":round(tot/(W*H)*100,1),"blocks":rows},
          open("floorplan117.json","w"),indent=1)

S=1.15; MX,MY=70,90
img=Image.new("RGB",(int(W*S)+2*MX,int(H*S)+MY+70),"white"); d=ImageDraw.Draw(img)
def F(sz,bold=False):
    p="/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"%("-Bold" if bold else "")
    return ImageFont.truetype(p,sz)
def XY(x,y): return (MX+x*S, MY+(H-y)*S)
d.text((MX,25),"Mission117 analog floorplan ONLY 1560 x 900 um = 1.404 mm2  (south strip of 3.3x3.3 die, digital/SRAM north)",fill="black",font=F(24,True))
d.text((MX,58),"Signal west(pads) -> east(digital) | BG east column, ref trunk west of BG | outlines only, no fills | BG core drawn [M], others envelope [E]",fill="#444",font=F(17))
# region + guard
x0,y0=XY(0,H); x1,y1=XY(W,0); d.rectangle([x0,y0,x1,y1],outline="black",width=3)
for (x,y,w,h,label,sub,col,grp) in B:
    a,b=XY(x,y+h); c,e=XY(x+w,y)
    d.rectangle([a,b,c,e],outline=col,width=3)
    lines=label.split("\n"); ty=b+8
    for ln in lines:
        tw=d.textlength(ln,font=F(19,True)); d.text(((a+c-tw)/2,ty),ln,fill=col,font=F(19,True)); ty+=23
    for ln in sub.split("\n"):
        tw=d.textlength(ln,font=F(14)); d.text(((a+c-tw)/2,ty),ln,fill="#333",font=F(14)); ty+=18
    dim=f"{w}x{h} AR{w/h:.2f}"; tw=d.textlength(dim,font=F(14,True))
    d.text(((a+c-tw)/2,e-24),dim,fill="black",font=F(14,True))
# flow arrows per channel
for y in (690,500,310):
    for xa,xb in [(250,270),(480,500),(690,710),(820,840)]:
        p,q=XY(xa,y+85),XY(xb,y+85); d.line([p,q],fill="black",width=3); d.polygon([q,(q[0]-8,q[1]-5),(q[0]-8,q[1]+5)],fill="black")
    p=XY(5,y+85); d.text((MX-62,p[1]-10),"IN",fill="black",font=F(16,True))
# ref trunk
p,q=XY(955,60),XY(955,840); d.line([p,q],fill="#1e8449",width=4)
d.text((p[0]-118,p[1]+6),"VREF trunk",fill="#1e8449",font=F(15,True))
d.text((MX,MY+H*S+18),"Free space = routing channels + guard rings + decap. NOT drawn layout, no DRC/LVS/PEX claim. Production HOLD.",fill="#c0392b",font=F(17,True))
img.save("floorplan117.png"); print("floorplan117.png",img.size)
# SVG (outline only)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
     '<rect width="100%" height="100%" fill="white"/>']
for (x,y,w,h,label,sub,col,grp) in B:
    svg.append(f'<rect x="{x}" y="{H-y-h}" width="{w}" height="{h}" fill="none" stroke="{col}" stroke-width="3"/>')
    svg.append(f'<text x="{x+w/2}" y="{H-y-h+28}" text-anchor="middle" font-family="sans-serif" font-size="19" font-weight="bold" fill="{col}">{label.replace(chr(10)," ")}</text>')
    svg.append(f'<text x="{x+w/2}" y="{H-y-12}" text-anchor="middle" font-family="sans-serif" font-size="15">{w}x{h} AR{w/h:.2f}</text>')
svg.append('</svg>'); open("floorplan117.svg","w").write("\n".join(svg))
