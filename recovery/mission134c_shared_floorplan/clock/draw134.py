import klayout.db as db, pathlib, json
M=pathlib.Path(__file__).parent
ly=db.Layout(); ly.read(str(M/'clk134.gds')); c=ly.top_cell()
bb=c.bbox(); W,H=bb.width()/1000,bb.height()/1000
info=json.load(open(M/'info134.json'))
colors={(22,0):'#999',(21,0):'#b39ddb',(30,0):'#d32f2f',(32,0):'#66bb6a',
 (31,0):'#ffa726',(34,0):'#42a5f5',(36,0):'#26c6da',(42,0):'#ab47bc',
 (46,0):'#5e35b1',(81,0):'#3949ab'}
labels={'IN':'IN enb+cmdA+diode','U12':'U1 U2','U34':'U3 U4','TAP3':'TAP3 divA',
 'U56':'U5 U6','U78':'U7 U8','TAP7':'TAP7 cmdB','U910':'U9 U10',
 'TAP9':'TAP9 chbr','TAP10a':'TAP10 divB','TAP10b':'TAP10 chbr_b'}
S=2.2
out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*S:.0f}" height="{(H+34)*S:.0f}" viewBox="0 0 {W} {H+34}">',
 '<rect width="100%" height="100%" fill="white"/>',
 f'<text x="5" y="14" font-size="10" font-family="sans-serif">Mission134Cc CLK134 clockgen NO FILLS {W:.0f}x{H:.0f}um shielded digital edge, pb/nb spine shielded</text>',
 f'<text x="5" y="26" font-size="8" font-family="sans-serif">10 delay units U1-U10, tap buffers TAP3/7/9/10, MIM caps east col (bottom vss), guard ring</text>',
 f'<g transform="translate({-bb.left/1000},{H+30+bb.bottom/1000}) scale(1,-1)">']
for li in ly.layer_indexes():
 li_info=ly.get_info(li); key=(li_info.layer,li_info.datatype)
 if key not in colors: continue
 for s in c.shapes(li):
  if s.is_box():
   b=s.box; out.append(f'<rect x="{b.left/1000}" y="{b.bottom/1000}" width="{b.width()/1000}" height="{b.height()/1000}" fill="none" stroke="{colors[key]}" stroke-width="0.18"/>')
out.append('</g>')
for name,band in info['bands'].items():
 y=H+30-(band['y']+band['h_um']/2-bb.bottom/1000)
 out.append(f'<text x="4" y="{y:.1f}" font-size="7.5" font-family="sans-serif" fill="#111">{labels.get(name,name)}</text>')
for cap in info['caps']:
 x=cap['x']-bb.left/1000; y=H+30-(cap['y']+cap['h']/2-bb.bottom/1000)
 out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="5.5" font-family="sans-serif" fill="#111">{cap["name"]}</text>')
out.append('</svg>')
(M/'clk134_nofill.svg').write_text('\n'.join(out))
from PIL import Image,ImageDraw
S=3; img=Image.new('RGB',(int(W*S),int((H+34)*S)),'white'); d=ImageDraw.Draw(img)
d.text((8,6),f'M134c CLK134 NO FILLS {W:.0f}x{H:.0f}um',fill='black')
d.text((8,22),'U1-U10, TAP3/7/9/10, caps east, guard',fill='black')
for li in ly.layer_indexes():
 li_info=ly.get_info(li); key=(li_info.layer,li_info.datatype)
 if key not in colors: continue
 for s in c.shapes(li):
  b=s.bbox()
  d.rectangle([(b.left/1000-bb.left/1000)*S,34*S+(H-(b.top/1000-bb.bottom/1000))*S,
               (b.right/1000-bb.left/1000)*S,34*S+(H-(b.bottom/1000-bb.bottom/1000))*S],outline=colors[key])
for name,band in info['bands'].items():
 y=(34+H-(band['y']+band['h_um']/2-bb.bottom/1000))*S
 d.rectangle([2,y-8,170,y+8],fill='white',outline='black')
 d.text((5,y-6),labels.get(name,name),fill='black')
for cap in info['caps']:
 x=(cap['x']-bb.left/1000)*S; y=(34+H-(cap['y']+cap['h']/2-bb.bottom/1000))*S
 d.rectangle([x,y-7,x+52,y+7],fill='white',outline='black')
 d.text((x+2,y-5),cap['name'],fill='black')
img.save(M/'clk134_nofill.png'); print('drawn',W,H,img.size)
