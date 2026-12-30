import klayout.db as db
from PIL import Image, ImageDraw
BASE="/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission141_density_fill/"
panels=[('BG','bg140_x2_fill141.gds','BG140_X2'),('PGA','pga134_fill141.gds','PGA134'),('CLK','clk134_fill141.gds','CLK134')]
W,H=1800,640; img=Image.new('RGB',(W,H),'white'); dr=ImageDraw.Draw(img)
dr.text((20,8),'Mission141 cautious dummy fill - CANDIDATE only, regenerate after top-level routing. Red outline = routing reserve',fill='black')
for pi,(name,g,top) in enumerate(panels):
 ly=db.Layout(); ly.read(BASE+g); c=ly.cell(top); dbu=ly.dbu; bb=c.bbox()
 x0,y0=pi*600+20,50; pw,ph=560,540
 sx=pw/(bb.width()*dbu); sy=ph/(bb.height()*dbu); s=min(sx,sy)
 def rect(b,col):
  X=x0+(b.left-bb.left)*dbu*s; Y=y0+ph-(b.top-bb.bottom)*dbu*s
  dr.rectangle([X,Y,X+b.width()*dbu*s,Y+b.height()*dbu*s],fill=col)
 for (l,dt,col) in [(22,4,(127,176,105)),(34,4,(77,150,255)),(42,4,(255,159,69)),(81,4,(155,93,229)),(34,0,(34,34,34)),(36,0,(90,90,90)),(42,0,(140,140,140))]:
  li=ly.layer(l,dt)
  for sh in c.begin_shapes_rec(li):
   rect(sh.shape().bbox().transformed(sh.trans()),col)
 li=ly.layer(34,5)
 for sh in c.begin_shapes_rec(li):
  b=sh.shape().bbox().transformed(sh.trans())
  X=x0+(b.left-bb.left)*dbu*s; Y=y0+ph-(b.top-bb.bottom)*dbu*s
  dr.rectangle([X,Y,X+b.width()*dbu*s,Y+b.height()*dbu*s],outline='red',width=2)
 dr.text((x0,y0+ph+8),f'{name} fill141 (green COMP dummy, blue M1, orange M3, purple M5, dark circuit)',fill='black')
img.save(BASE+'fill141_drawing.png'); print('drawn')
