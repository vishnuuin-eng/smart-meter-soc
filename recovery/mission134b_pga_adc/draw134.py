"""Mission134B no-fill drawing: PGA134 + ADC134 tile."""
import klayout.db as db, pathlib
from PIL import Image, ImageDraw
M = pathlib.Path(__file__).parent
colors = {(22,0):(153,153,153),(21,0):(179,157,219),(30,0):(211,47,47),
 (32,0):(102,187,106),(31,0):(255,167,38),(34,0):(66,165,245),
 (36,0):(38,198,218),(42,0):(171,71,188),(46,0):(94,53,177),
 (81,0):(57,73,171),(49,0):(236,64,122)}
panels = [('PGA134 297.5x340.5um 101,294um2', M/'pga/pga134.gds'),
          ('ADC134 TILE Int1|Int2|COMP shared guard 517.7x187.3um', M/'tile/adc134_tile.gds')]
S = 2.0; W = int((300+520)*S)+30; H = int(345*S)+70
img = Image.new('RGB',(W,H),'white'); d = ImageDraw.Draw(img)
d.text((10,8),'Mission134B PGA + ADC channel tile NO FILLS (GF180MCU 5LM)',fill=(0,0,0))
xoff = 10
for title, gds in panels:
    ly = db.Layout(); ly.read(str(gds)); c = ly.top_cell(); bb = c.bbox()
    d.text((xoff,28),title,fill=(0,0,0))
    for li in ly.layer_indexes():
        info = ly.get_info(li); key = (info.layer,info.datatype)
        if key not in colors: continue
        for s in c.shapes(li):
            if s.is_box():
                b = s.box
                x0 = xoff+(b.left-bb.left)/1000*S; x1 = xoff+(b.right-bb.left)/1000*S
                y1 = 50+(bb.top-b.bottom)/1000*S; y0 = 50+(bb.top-b.top)/1000*S
                d.rectangle([x0,y0,x1,y1],outline=colors[key])
    xoff += int(bb.width()/1000*S)+20
out = pathlib.Path.home()/'workspace/pga_adc134_nofill.png'
img.save(out); print(out, img.size)
