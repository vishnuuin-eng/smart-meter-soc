"""No-fill PNG+SVG from actual GDS shapes (outline only)."""
import klayout.db as db, pathlib, shutil
M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.read(str(M/'bg118_notchbuf.gds')); c = ly.top_cell()
bb = c.bbox(); W, H = bb.width()/1000, bb.height()/1000
colors = {(22,0):'#888888',(21,0):'#7b1fa2',(30,0):'#d32f2f',(32,0):'#2e7d32',
 (31,0):'#ef6c00',(34,0):'#1565c0',(36,0):'#00838f',(42,0):'#6a1b9a',
 (46,0):'#4527a0',(49,0):'#ad1457',(110,5):'#c62828',(62,0):'#795548',
 (75,0):'#00897b',(117,5):'#5e35b1',(117,10):'#3949ab',(115,5):'#00838f',
 (204,0):'#8e24aa'}
S = 2.2
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*S:.0f}" height="{H*S+40:.0f}" viewBox="0 0 {W} {H+25}">',
 '<rect width="100%" height="100%" fill="white"/>',
 f'<text x="5" y="14" font-size="11" font-family="sans-serif">Mission118 BG118_NOTCHBUF SC-notch + chopped buffer, NO FILLS (actual GDS shapes) {W:.0f}x{H:.0f}um</text>',
 f'<g transform="translate({-bb.left/1000},{H+20+bb.bottom/1000}) scale(1,-1)">']
for li in ly.layer_indexes():
    info = ly.get_info(li); key = (info.layer, info.datatype)
    if key not in colors: continue
    for s in c.shapes(li):
        if s.is_box():
            b = s.box
            out.append(f'<rect x="{b.left/1000}" y="{b.bottom/1000}" width="{b.width()/1000}" height="{b.height()/1000}" fill="none" stroke="{colors[key]}" stroke-width="0.25"/>')
        elif s.is_polygon():
            pts = ' '.join(f'{p.x/1000},{p.y/1000}' for p in s.polygon.each_point_hull())
            out.append(f'<polygon points="{pts}" fill="none" stroke="{colors[key]}" stroke-width="0.25"/>')
out.append('</g></svg>')
(M/'bg118_notchbuf_nofill.svg').write_text('\n'.join(out))
print('svg done', W, H)
from PIL import Image, ImageDraw
S = 3
img = Image.new('RGB', (int(W*S), int(H*S)), 'white'); d = ImageDraw.Draw(img)
for li in ly.layer_indexes():
    info = ly.get_info(li); key = (info.layer, info.datatype)
    if key not in colors: continue
    for s in c.shapes(li):
        b = s.bbox()
        d.rectangle([(b.left/1000-bb.left/1000)*S, (H-(b.top/1000-bb.bottom/1000))*S,
                     (b.right/1000-bb.left/1000)*S, (H-(b.bottom/1000-bb.bottom/1000))*S],
                    outline=colors[key])
img.save(M/'bg118_notchbuf_nofill.png')
shutil.copy(M/'bg118_notchbuf_nofill.png',
            pathlib.Path.home()/'workspace/bg118_notchbuf_nofill.png')
print('png done')
