#!/usr/bin/env python3
"""Mission145 no-fill drawing: split analog obstruction, voids, slow cells."""
import re
from PIL import Image, ImageDraw
S = 0.42  # px per um
W = int(3300 * S) + 20
img = Image.new("RGB", (W, W + 60), "white")
d = ImageDraw.Draw(img)
def R(x1, y1, x2, y2, outline, width=2):
    d.rectangle([10 + x1 * S, 10 + (3300 - y2) * S, 10 + x2 * S, 10 + (3300 - y1) * S],
                outline=outline, width=width)
R(0, 0, 3300, 3300, "black", 3)
R(380, 380, 2920, 2920, "gray", 1)
# analog zones (split obstruction)
for z in [(380, 380, 1810, 1000), (380, 1000, 1417, 1110), (1810, 380, 2726.1, 1190)]:
    R(*z, "crimson", 3)
# voids
for z in [(380, 1110, 1417, 1190), (1417, 1000, 1810, 1190)]:
    R(*z, "green", 3)
# eFuse reserve
R(1780, 2530, 2244.46, 2895.82, "purple", 2)
# SRAM 6x2
for c in range(6):
    for r in range(2):
        x = 380 + c * 313.3; y = 1230 + r * 555.81
        R(x, y, x + 301.3, y + 515.81, "royalblue", 2)
# slow/interface cells from DPL DEF
sel = ('u_core.u_soc.u_rtc.', 'u_core.u_soc.u_uart.', 'u_core.u_soc.u_spi.', 'u_core.u_soc.u_relay.')
p = 'runs/RUN145/32-openroad-detailedplacement/chip_pads.def'
pos = {}; comp = False; nets = False; drivers = set(); cur = None
for line in open(p):
    if line.startswith('COMPONENTS'): comp = True; continue
    if comp and line.startswith('END COMPONENTS'): comp = False; continue
    if line.startswith('NETS'): nets = True; continue
    if nets and line.startswith('END NETS'): break
    if comp:
        m = re.match(r'\s*- (\S+) (\S+).* (?:PLACED|FIXED) \( (\d+) (\d+) \)', line)
        if m: pos[m.group(1)] = (int(m.group(3)) / 2000, int(m.group(4)) / 2000)
    if nets:
        m = re.match(r'\s*- (\S+)', line)
        if m: cur = m.group(1)
        if cur and any(cur.startswith(s) for s in sel):
            for inst, pin in re.findall(r'\( (\S+) (\S+) \)', line):
                if pin in ('Q', 'QN', 'Y', 'Z', 'ZN', 'CO', 'S'): drivers.add(inst)
n = 0
for k in drivers:
    if k in pos:
        x, y = pos[k]
        d.ellipse([10 + x * S - 2, 10 + (3300 - y) * S - 2, 10 + x * S + 2, 10 + (3300 - y) * S + 2], fill="darkgreen")
        n += 1
d.text((10, W + 5), "Mission145 Option1 no-fill: red analog zones, green voids, blue SRAM12,", fill="black")
d.text((10, W + 25), f"purple eFuse, dark-green slow/interface cells ({n} drivers, RTC/UART/SPI/relay)", fill="black")
img.save("/home/hatch/workspace/option145_nofill.png")
print("slow drivers drawn", n)
