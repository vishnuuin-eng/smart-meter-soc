"""No-fill PNG+SVG from actual integrated GDS shapes (outline only)."""
import klayout.db as db, pathlib, shutil
M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.read(str(M/'bg121_x2.gds')); c = ly.cell('BG121_X2')
bb = c.bbox(); W, H = bb.width()/1000, bb.height()/1000
colors = {(22,0):'#888',(21,0):'#7b1fa2',(30,0):'#d32f2f',(32,0):'#2e7d32',
 (31,0):'#ef6c00',(34,0):'#1565c0',(36,0):'#00838f',(42,0):'#6a1b9a',
 (46,0):'#4527a0',(81,0):'#c2185b',(49,0):'#ad1457',(110,5):'#c62828',
 (62,0):'#795548',(75,0):'#00897b',(117,5):'#5e35b1'}
rects = []
for li in ly.layer_indexes():
    info = ly.get_info(li); key = (info.layer, info.datatype)
    if key not in colors: continue
    for s in c.begin_shapes_rec(li):
        b = s.shape().bbox().transformed(s.trans())
        rects.append((key, b.left/1000, b.bottom/1000,
                      b.right/1000, b.top/1000))
print('shapes', len(rects), W, H)
S = 1.6
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*S:.0f}" '
       f'height="{H*S+40:.0f}" viewBox="0 0 {W} {H+25}">',
 '<rect width="100%" height="100%" fill="white"/>',
 f'<text x="5" y="14" font-size="13" font-family="sans-serif">'
 f'Mission121 BG x2 integrated, NO FILLS (actual GDS, outline only) '
 f'{W:.1f}x{H:.1f}um  A|notch|B mirrored, M5 pink routing</text>',
 f'<g transform="translate({-bb.left/1000},{H+20+bb.bottom/1000}) scale(1,-1)">']
for key, x0, y0, x1, y1 in rects:
    out.append(f'<rect x="{x0:.2f}" y="{y0:.2f}" width="{x1-x0:.2f}" '
               f'height="{y1-y0:.2f}" fill="none" stroke="{colors[key]}" '
               f'stroke-width="0.35"/>')
# block labels
import json
info = json.loads((M/'info121.json').read_text())
for k, v in info['placement'].items():
    cx, cy = v['x']+v['w_um']/2, v['y']+v['h_um']/2
    out.append(f'<text x="{cx:.0f}" y="{cy:.0f}" font-size="16" '
               f'text-anchor="middle" font-family="sans-serif" '
               f'transform="translate(0,{2*cy:.0f}) scale(1,-1)">{k}</text>')
out.append('</g></svg>')
(M/'bg121_x2_nofill.svg').write_text('\n'.join(out))
from PIL import Image, ImageDraw
S = 2; img = Image.new('RGB', (int(W*S), int(H*S)), 'white')
d = ImageDraw.Draw(img)
for key, x0, y0, x1, y1 in rects:
    d.rectangle([(x0-bb.left/1000)*S, (H-(y1-bb.bottom/1000))*S,
                 (x1-bb.left/1000)*S, (H-(y0-bb.bottom/1000))*S],
                outline=colors[key])
for k, v in info['placement'].items():
    cx, cy = v['x']+v['w_um']/2, v['y']+v['h_um']/2
    d.text(((cx-bb.left/1000)*S-30, (H-(cy-bb.bottom/1000))*S), k,
           fill='black')
img.save(M/'bg121_x2_nofill.png')
shutil.copy(M/'bg121_x2_nofill.png',
            pathlib.Path.home()/'workspace/bg121_integrate_nofill.png')
shutil.copy(M/'bg121_x2_nofill.svg',
            pathlib.Path.home()/'workspace/bg121_integrate_nofill.svg')
print('drawing done', img.size)
