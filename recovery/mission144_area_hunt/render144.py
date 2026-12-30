#!/usr/bin/env python3
from PIL import Image, ImageDraw
S=0.55; W=int(3300*S)+20; H=int(3300*S)+60
im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
def R(x,y,w,h,c,label=None):
    d.rectangle([10+x*S,50+(3300-y-h)*S,10+(x+w)*S,50+(3300-y)*S],outline=c,width=2)
    if label: d.text([12+x*S,52+(3300-y-h)*S],label,fill=c)
R(0,0,3300,3300,'black','die 3.3mm'); R(380,380,2540,2540,'gray','core')
# analog zones
R(380,380,1002,714,'crimson','AFE channels x3')
R(1417,380,393,586,'crimson','LDO/CLK/BIAS/POR')
R(1845,380,881,810,'crimson','BG x2')
# freed voids
R(1417,1000,393,190,'green','FREED above stack 0.075')
R(380,1110,1037,80,'green','FREED above channels 0.083')
R(2726,380,194,810,'orange','east strip already free 0.157')
# SRAM
for r in range(2):
 for c in range(6):
  R(380+c*313.3,1230+r*555.81,301.3,515.81,'royalblue','SRAM' if r==0 and c==0 else None)
R(1780,2530,464,366,'purple','eFuse reserve 0.170')
d.text([10,10],'Mission144 area hunt - no fills, outlines only. Green = freed by obstruction split.',fill='black')
d.text([10,28],'Density 0.560 -> ~0.513 est (split+fanout). DRT not rerun, not closed.',fill='black')
im.save('/home/hatch/workspace/area144_nofill.png'); im.save('area144_nofill.png')
print('saved')
