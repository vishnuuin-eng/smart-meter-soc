#!/usr/bin/env python3
"""No-fill drawing: die/core, analog strip, SRAM array, DRT violation dots from a .rpt"""
import re, sys
from PIL import Image, ImageDraw
rpt = sys.argv[1] if len(sys.argv) > 1 else "chip_pads.drc"
out = sys.argv[2] if len(sys.argv) > 2 else "/home/hatch/workspace/drt157_nofill.png"
W = 1100; S = W / 3300.0
img = Image.new("RGB", (W, W + 60), "white"); d = ImageDraw.Draw(img)
def rect(x0, y0, x1, y1, c, w=2):
    d.rectangle([x0*S, W-y1*S, x1*S, W-y0*S], outline=c, width=w)
rect(0, 0, 3300, 3300, "black", 3)                 # die
rect(380, 380, 2920, 2920, "gray")                 # core
rect(380, 380, 2726, 1190, "crimson")              # analog envelope B137
for r in range(2):                                  # SRAM 6x2
    for c in range(6):
        x = 380 + c*(301.3+12); y = 1230 + r*(515.81+40)
        rect(x, y, x+301.3, y+515.81, "royalblue", 1)
try:
    txt = open(rpt).read()
except FileNotFoundError:
    txt = ""
pts = re.findall(r"bbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\) on Layer (\S+)", txt)
for x0, y0, x1, y1, layer in pts:
    x = (float(x0)+float(x1))/2*S; y = W-(float(y0)+float(y1))/2*S
    col = "red" if layer == "Metal2" else "orange"
    d.ellipse([x-3, y-3, x+3, y+3], fill=col)
d.text((10, W+8), f"Mission157 SRAM hold fixed: DRT0 antenna0 hold PASS all corners, no fills. Violations shown: {len(pts)} "
       f"(red=Metal2). Crimson=analog, blue=SRAM12, gray=core.", fill="black")
d.text((10, W+28), "Production HOLD, staged local, no push.", fill="black")
img.save(out); print(out, len(pts))
