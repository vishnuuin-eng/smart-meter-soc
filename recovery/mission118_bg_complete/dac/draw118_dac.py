"""No-fill PNG+SVG from actual GDS shapes, combined stacked cell
(const bottom, PTAT top). Outline only, no density fills."""
import klayout.db as db, pathlib, shutil
M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.read(str(M/'bg118_dac.gds'))
c = ly.cell('BG118_DAC_COMBINED')
bb = c.bbox(); W, H = bb.width()/1000, bb.height()/1000
colors = {(22,0):'#888888',(21,0):'#7b1fa2',(30,0):'#d32f2f',
 (32,0):'#2e7d32',(31,0):'#ef6c00',(34,0):'#1565c0',(36,0):'#00838f',
 (42,0):'#6a1b9a',(46,0):'#4527a0',(49,0):'#ad1457',(110,5):'#c62828',
 (62,0):'#00897b',(75,0):'#f9a825',(117,5):'#6d4c41',(117,10):'#000000'}
shapes = []  # (color, x0,y0,x1,y1) in um, combined coords
for li in ly.layer_indexes():
    info = ly.get_info(li); key = (info.layer, info.datatype)
    if key not in colors:
        continue
    for s in c.begin_shapes_rec(li):
        b = s.shape().bbox().transformed(s.trans())
        shapes.append((colors[key], b.left/1000, b.bottom/1000,
                       b.right/1000, b.top/1000))
print('shapes', len(shapes), 'bbox um', W, H)
# SVG
S = 1.6
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*S:.0f}" '
       f'height="{H*S+60:.0f}" viewBox="0 0 {W} {H+38}">',
 '<rect width="100%" height="100%" fill="white"/>',
 f'<text x="5" y="14" font-size="11" font-family="sans-serif">'
 f'Mission118 BG trim DACs NO FILLS (actual GDS, outline only) '
 f'combined {W:.0f}x{H:.0f}um</text>',
 f'<text x="5" y="28" font-size="10" font-family="sans-serif">'
 f'bottom BG118_DAC_CONST, top BG118_DAC_PTAT (10um gap)</text>',
 f'<g transform="translate({-bb.left/1000},{H+34+bb.bottom/1000}) '
 f'scale(1,-1)">']
for col, x0, y0, x1, y1 in shapes:
    out.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" '
               f'height="{y1-y0}" fill="none" stroke="{col}" '
               f'stroke-width="0.25"/>')
out.append('</g></svg>')
(M/'bg118_dac_nofill.svg').write_text('\n'.join(out))
# PNG
from PIL import Image, ImageDraw
S = 2
img = Image.new('RGB', (int(W*S), int(H*S)), 'white')
d = ImageDraw.Draw(img)
for col, x0, y0, x1, y1 in shapes:
    d.rectangle([(x0-bb.left/1000)*S, (H-(y1-bb.bottom/1000))*S,
                 (x1-bb.left/1000)*S, (H-(y0-bb.bottom/1000))*S],
                outline=col)
img.save(M/'bg118_dac_nofill.png')
shutil.copy(M/'bg118_dac_nofill.png',
            pathlib.Path.home()/'workspace'/'bg118_dac_nofill.png')
print('png/svg done')
