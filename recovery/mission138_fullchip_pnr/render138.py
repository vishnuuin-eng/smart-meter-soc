#!/usr/bin/env python3
"""Render Mission138 placed-cell density from GRT DEF + floorplan blocks."""
import re, os
from PIL import Image, ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__))
defpath=os.path.join(HERE,"trial/pnr/runs/RUN138_B137/37-openroad-globalrouting/chip_pads.def")
S=0.25  # px per um, die 3300 -> 825px
img=Image.new("RGB",(900,860),"white"); d=ImageDraw.Draw(img)
def R(x0,y0,x1,y1,**kw): d.rectangle([x0*S,825-y1*S,x1*S,825-y0*S],**kw)
R(0,0,3300,3300,outline="black",width=2)
R(380,380,2920,2920,outline="gray")
# density bins 50um from DEF component placements (units: DEF 1000/um assumed, verify via range)
bins={}
n=0; maxc=0
pat=re.compile(r'PLACED \( (-?\d+) (-?\d+) \)')
incomp=False
for line in open(defpath,errors="ignore"):
    if line.startswith("COMPONENTS"): incomp=True; continue
    if incomp and line.startswith("END COMPONENTS"): break
    if incomp:
        m=pat.search(line)
        if m:
            x,y=int(m.group(1))/2000,int(m.group(2))/2000
            if 0<=x<=3300 and 0<=y<=3300:
                k=(int(x//50),int(y//50)); bins[k]=bins.get(k,0)+1; n+=1
                maxc=max(maxc,bins[k])
for (bx,by),c in bins.items():
    v=int(255-200*min(1,c/120))
    R(bx*50,by*50,bx*50+50,by*50+50,fill=(v,v,255))
R(380,380,2726.1,1190,outline="red",width=3)
d.text((390*S,825-1180*S),"ANALOG B137 obstruction",fill="red")
for lane in range(4):
    for bank in range(2):
        x,y=380+313.3*lane,1230+555.81*bank; R(x,y,x+301.3,y+515.81,outline="darkgreen",width=2)
for cx,ry in [(1253.2,850),(1566.5,850),(1253.2,1405.81),(1566.5,1405.81)]:
    x,y=380+cx,380+ry; R(x,y,x+301.3,y+515.81,outline="darkgreen",width=2)
d.text((390*S,825-2280*S),"SRAM 12 macros",fill="darkgreen")
R(1780,2530,2244.46,2895.82,outline="orange",width=3)
d.text((1790*S,825-2880*S),"eFuse reserve",fill="darkorange")
d.text((10,835),f"Mission138 placed density (blue, 50um bins), {n} placed comps, GRT congestion 2",fill="black")
out=os.path.expanduser("~/workspace/fullchip138_placed.png")
img.save(out); img.save(os.path.join(HERE,"fullchip138_placed.png"))
print(out,"placed",n,"maxbin",maxc)
