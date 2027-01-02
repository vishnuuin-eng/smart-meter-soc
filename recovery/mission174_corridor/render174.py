#!/usr/bin/env python3
"""Mission174 drawing: die, analog/BG, corridor reserves R1-R9,
south digital pads, SRAM array. No fill."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import sys
OUT = sys.argv[1] if len(sys.argv) > 1 else "mission174_corridor.png"
fig, ax = plt.subplots(figsize=(11, 11))
ax.add_patch(Rectangle((0, 0), 3300, 3300, fill=False, ec="k", lw=2))
ax.add_patch(Rectangle((380, 380), 2540, 2540, fill=False, ec="gray", ls="--"))
ax.add_patch(Rectangle((380, 380), 2726.1-380, 810, fc="#ffe9c9", ec="darkorange", lw=2))
ax.add_patch(Rectangle((1810, 380), 2726.1-1810, 810, fill=False, ec="red", lw=2))
ax.text(900, 800, "ANALOG\nAFE x3 + LDO/CLK/BIAS/POR", ha="center", fontsize=11)
ax.text(2268, 800, "BG x2\n(unchanged)\n318/356 viol\ninside BG (173)", ha="center", color="red", fontsize=11)
# SRAM 6x2 approx x380-2248 y1230-2302
for r in range(2):
    for c in range(6):
        ax.add_patch(Rectangle((380+c*313.3, 1230+r*555.8), 301.3, 515.8,
                               fc="#dbeafe", ec="steelblue", lw=0.7))
ax.text(1300, 1750, "SRAM 12 macros", ha="center", fontsize=11)
res = [
    ("R1 BG fence east 48", (2050, 364, 740, 33), "purple"),
    ("R2/R3/R5 east riser", (2746, 364, 140, 866), "purple"),
    ("R9 digital spare", (2886, 380, 30, 810), "green"),
    ("R4 PDN south", (440, 364, 2350, 8), "blue"),
    ("R6 sense fanout", (440, 344, 1180, 40), "teal"),
    ("R7/R8 north ch + PDN", (380, 1190, 2410, 40), "purple"),
]
for name, (x, y, w, h), col in res:
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=col, lw=2.2))
ax.text(2420, 300, "R1 BG fence 48 east", color="purple", ha="center")
ax.text(2816, 1300, "R2/R3/R5\neast riser", color="purple", ha="center", fontsize=9)
ax.text(2900, 1300, "R9", color="green", ha="center")
ax.text(1000, 300, "R6 sense + R4 PDN south", color="teal", ha="center")
ax.text(1500, 1260, "R7 interface north 43 + R8 PDN north", color="purple", ha="center")
for name, x in [("rtc", 1939.5), ("clk", 2083.5), ("mclk", 2227.5), ("rst_n", 2371.5)]:
    ax.plot([x], [200], marker="s", color="red")
    ax.text(x, 120, name, rotation=90, ha="center", fontsize=9, color="red")
ax.set_xlim(0, 3300); ax.set_ylim(0, 3300); ax.set_aspect("equal")
ax.set_title("Mission174 corridor reserve (all traffic) — die um, no fill\n"
             "173 DRT best 356: 332 inside analog, 318 inside BG")
ax.set_xlabel("x um"); ax.set_ylabel("y um")
fig.tight_layout(); fig.savefig(OUT, dpi=130)
print("wrote", OUT)
