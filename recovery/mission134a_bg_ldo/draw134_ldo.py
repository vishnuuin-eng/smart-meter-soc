import klayout.db as db, pathlib, json
M=pathlib.Path(__file__).parent
ly=db.Layout(); ly.read(str(M/'ldo134.gds')); c=ly.top_cell()
bb=c.bbox(); W,H=bb.width()/1000,bb.height()/1000
info=json.load(open(M/'info134_ldo.json'))
colors={(22,0):'#999',(21,0):'#b39ddb',(30,0):'#d32f2f',(32,0):'#66bb6a',
 (31,0):'#ffa726',(34,0):'#42a5f5',(36,0):'#26c6da',(42,0):'#ab47bc',
 (46,0):'#5e35b1',(81,0):'#3949ab',(49,0):'#ec407a',(110,5):'#c62828'}
labels={}
S=2.2
out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*S:.0f}" height="{(H+30)*S:.0f}" viewBox="0 0 {W} {H+30}">',
 '<rect width="100%" height="100%" fill="white"/>',
 f'<text x="5" y="14" font-size="11" font-family="sans-serif">Mission134A LDO compacted 2-column layout NO FILLS {W:.0f}x{H:.0f}um</text>',
 f'<g transform="translate({-bb.left/1000},{H+25+bb.bottom/1000}) scale(1,-1)">']
for li in ly.layer_indexes():
 li_info=ly.get_info(li); key=(li_info.layer,li_info.datatype)
 if key not in colors: continue
 for s in c.shapes(li):
  if s.is_box():
   b=s.box; out.append(f'<rect x="{b.left/1000}" y="{b.bottom/1000}" width="{b.width()/1000}" height="{b.height()/1000}" fill="none" stroke="{colors[key]}" stroke-width="0.18"/>')
out.append('</g>')
out.append('</svg>')
(M/'ldo134_nofill.svg').write_text('\n'.join(out))
from PIL import Image,ImageDraw
S=3; img=Image.new('RGB',(int(W*S),int(H*S)),'white'); d=ImageDraw.Draw(img)
for li in ly.layer_indexes():
 li_info=ly.get_info(li); key=(li_info.layer,li_info.datatype)
 if key not in colors: continue
 for s in c.shapes(li):
  b=s.bbox()
  d.rectangle([(b.left/1000-bb.left/1000)*S,(H-(b.top/1000-bb.bottom/1000))*S,
               (b.right/1000-bb.left/1000)*S,(H-(b.bottom/1000-bb.bottom/1000))*S],outline=colors[key])
img.save(M/'ldo134_nofill.png'); print('drawn',W,H)
