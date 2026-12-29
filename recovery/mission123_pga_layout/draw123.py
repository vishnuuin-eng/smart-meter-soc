import klayout.db as db, pathlib
M=pathlib.Path(__file__).parent
ly=db.Layout(); ly.read(str(M/'pga123.gds')); c=ly.top_cell()
bb=c.bbox(); W,H=bb.width()/1000,bb.height()/1000
colors={(22,0):'#888',(21,0):'#7b1fa2',(30,0):'#d32f2f',(32,0):'#2e7d32',
 (31,0):'#ef6c00',(34,0):'#1565c0',(36,0):'#00838f',(42,0):'#6a1b9a',
 (46,0):'#4527a0',(81,0):'#283593',(49,0):'#ad1457',(110,5):'#c62828'}
S=1.4
out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*S:.0f}" height="{H*S+40:.0f}" viewBox="0 0 {W} {H+25}">',
 '<rect width="100%" height="100%" fill="white"/>',
 f'<text x="5" y="14" font-size="11" font-family="sans-serif">Mission123 PGA optimised drawn layout NO FILLS {W:.0f}x{H:.0f}um</text>',
 f'<g transform="translate({-bb.left/1000},{H+20+bb.bottom/1000}) scale(1,-1)">']
for li in ly.layer_indexes():
 info=ly.get_info(li); key=(info.layer,info.datatype)
 if key not in colors: continue
 for s in c.shapes(li):
  if s.is_box():
   b=s.box; out.append(f'<rect x="{b.left/1000}" y="{b.bottom/1000}" width="{b.width()/1000}" height="{b.height()/1000}" fill="none" stroke="{colors[key]}" stroke-width="0.25"/>')
out.append('</g></svg>')
(M/'pga123_nofill.svg').write_text('\n'.join(out))
from PIL import Image,ImageDraw
S=2; img=Image.new('RGB',(int(W*S),int(H*S)),'white'); d=ImageDraw.Draw(img)
for li in ly.layer_indexes():
 info=ly.get_info(li); key=(info.layer,info.datatype)
 if key not in colors: continue
 for s in c.shapes(li):
  b=s.bbox()
  d.rectangle([(b.left/1000-bb.left/1000)*S,(H-(b.top/1000-bb.bottom/1000))*S,
               (b.right/1000-bb.left/1000)*S,(H-(b.bottom/1000-bb.bottom/1000))*S],outline=colors[key])
img.save(M/'pga123_nofill.png'); print('drawn',W,H)
