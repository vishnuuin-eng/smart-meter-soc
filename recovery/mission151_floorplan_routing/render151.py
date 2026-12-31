#!/usr/bin/env python3
"""No-fill floorplan drawing: analog blocks (M150 sizes), SRAM, voids, eFuse."""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
HERE = pathlib.Path(__file__).parent
fp = json.load(open(HERE / "floorplan151.json"))
fig, ax = plt.subplots(figsize=(10, 10))
ax.add_patch(Rectangle((380, 380), 2540, 2540, fill=False, lw=2))
# analog obstructions
for r in fp["analog_obstructions"]:
    ax.add_patch(Rectangle((r[0], r[1]), r[2]-r[0], r[3]-r[1],
                           facecolor="#f4c7c3", edgecolor="#a33", lw=0.7))
# voids
for i, v in enumerate(fp["voids"]):
    ax.add_patch(Rectangle((v[0], v[1]), v[2]-v[0], v[3]-v[1],
                           facecolor="#bfe3bf", edgecolor="#2a7", lw=1.0, hatch="//"))
# SRAM 6x2
for row, y in enumerate((1230, 1785.81)):
    for col in range(6):
        x = 380 + col * 313.3
        ax.add_patch(Rectangle((x, y), 301.3, 515.81, facecolor="#c7d7f4", edgecolor="#35a", lw=0.8))
ax.add_patch(Rectangle((1780, 2530), 464.46, 365.82, fill=False, ls="--", edgecolor="#888", lw=1.5))
ax.text(2012, 2710, "eFuse\nreserve", ha="center", fontsize=8, color="#555")
# labels (die coords, core+380)
for name, x, y in [("PGA_V150", 517, 550), ("PGA_I150", 854, 550), ("PGA_N150", 1190, 550),
                   ("LDO150", 1606, 536), ("BIAS150", 1470, 875), ("BG x2\nunchanged", 2285, 785),
                   ("SRAM 12", 1314, 2050), ("NE logic\nhotspot", 2580, 2400)]:
    ax.text(x, y, name, ha="center", va="center", fontsize=9, weight="bold")
ax.text(900, 1150, "Option1 voids + slow cells", ha="center", fontsize=8)
ax.set_xlim(300, 3000); ax.set_ylim(300, 3000); ax.set_aspect("equal")
ax.set_xlabel("die x (um)"); ax.set_ylabel("die y (um)")
ax.set_title("Mission151 floorplan (no fill): M150 blocks, guarded freed strips (green hatch)")
fig.tight_layout()
out = HERE / "floorplan151_nofill.png"
fig.savefig(out, dpi=130)
print(out)
