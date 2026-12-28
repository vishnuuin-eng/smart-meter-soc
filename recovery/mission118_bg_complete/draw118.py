#!/usr/bin/env python3
"""No-fill drawings: actual GDS shapes (outline) + block floorplan outline."""
import json, pathlib, shutil
import klayout.db as db
from PIL import Image, ImageDraw, ImageFont

M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.read(str(M / "bg118_complete_x2_placement.gds"))
top = ly.cell("BG118_COMPLETE_X2_PLACEMENT")
bb = top.bbox(); W, H = bb.width()/1000, bb.height()/1000
colors = {(22,0):'#888888',(21,0):'#7b1fa2',(30,0):'#d32f2f',(32,0):'#2e7d32',
 (31,0):'#ef6c00',(34,0):'#1565c0',(36,0):'#00838f',(42,0):'#6a1b9a',
 (46,0):'#4527a0',(49,0):'#ad1457',(110,5):'#c62828',(75,0):'#00897b',
 (117,5):'#5e35b1'}
S = 2
img = Image.new('RGB', (int(W*S), int(H*S)+30), 'white'); d = ImageDraw.Draw(img)
d.text((6, 6), f"Mission118 complete BG x2 placement, NO FILLS (actual GDS shapes) {W:.0f}x{H:.0f}um",
       fill='black')
for li in ly.layer_indexes():
    info = ly.get_info(li); key = (info.layer, info.datatype)
    if key not in colors: continue
    it = top.begin_shapes_rec(li)
    while not it.at_end():
        b = it.shape().bbox().transformed(it.trans())
        d.rectangle([(b.left/1000-bb.left/1000)*S,
                     30+(H-(b.top/1000-bb.bottom/1000))*S,
                     (b.right/1000-bb.left/1000)*S,
                     30+(H-(b.bottom/1000-bb.bottom/1000))*S],
                    outline=colors[key])
        it.next()
img.save(M / "bg118_complete_nofill.png")
shutil.copy(M / "bg118_complete_nofill.png",
            pathlib.Path.home() / "workspace/bg118_complete_nofill.png")

# floorplan outline (rectangles only, no fills, labels + AR)
info = json.loads((M / "info118_integration.json").read_text())
S = 1.6
img = Image.new('RGB', (int(W*S)+20, int(H*S)+50), 'white'); d = ImageDraw.Draw(img)
d.text((8, 8), "Mission118 BG complete x2 floorplan from REAL drawn sizes (outline only, no fills)",
       fill='black')
d.text((8, 24), f"placement {W:.0f}x{H:.0f}um = {W*H/1e6:.3f}mm2, block sum {info['block_sum_um2']/1e6:.3f}mm2, fill {info['fill_pct']}%",
       fill='black')
for b in info["blocks"]:
    x0, y1 = 10+b["x"]*S, 44+(H-b["y"])*S
    x1, y0 = 10+(b["x"]+b["w_um"])*S, 44+(H-b["y"]-b["h_um"])*S
    d.rectangle([x0, y0, x1, y1], outline='black', width=2)
    d.text((x0+6, y0+6), b["label"], fill='black')
    d.text((x0+6, y0+22), f"{b['w_um']:.0f}x{b['h_um']:.0f} AR{b['aspect_w_h']:.2f}", fill='#444444')
    d.text((x0+6, y0+38), f"{b['area_um2']/1000:.0f}k um2", fill='#444444')
img.save(M / "bg118_floorplan_outline.png")
shutil.copy(M / "bg118_floorplan_outline.png",
            pathlib.Path.home() / "workspace/bg118_floorplan_outline.png")
print("drawings done", W, H)
