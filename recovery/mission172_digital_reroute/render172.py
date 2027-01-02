#!/usr/bin/env python3
"""Mission172 drawing: die, analog envelope, tile blockages,
digital M4/M5 segments in south region (DEF given as arg)."""
import re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Rectangle
DEF = sys.argv[1] if len(sys.argv) > 1 else "../mission157_sram_hold/drt157x/chip_pads_routed.def"
OUT = sys.argv[2] if len(sys.argv) > 2 else "mission172_reroute.png"
segs = {"Metal4": [], "Metal5": []}
layer = None; prev = None; inn = False
seg = re.compile(r"\(\s*(-?\d+|\*)\s+(-?\d+|\*)\s*\)")
for line in open(DEF):
    if line.startswith("NETS "): inn = True; continue
    if inn and line.startswith("END NETS"): break
    if not inn: continue
    s = line.strip()
    if s.startswith("- "): layer = None; prev = None; continue
    if "ROUTED" in s or s.startswith("NEW"):
        m = re.search(r"(?:ROUTED|NEW)\s+(Metal\d)", s)
        if m: layer = m.group(1); prev = None
    if layer in segs:
        for xs, ys in seg.findall(s):
            if xs == "*" or ys == "*":
                if prev is None: continue
                x = prev[0] if xs == "*" else int(xs)/2000
                y = prev[1] if ys == "*" else int(ys)/2000
            else:
                x, y = int(xs)/2000, int(ys)/2000
            if prev and min(prev[1], y) < 1400:
                segs[layer].append([prev, (x, y)])
            prev = (x, y)
    if s.endswith(";"): layer = None; prev = None
fig, ax = plt.subplots(figsize=(11, 11))
ax.add_patch(Rectangle((0, 0), 3300, 3300, fill=False, ec="k", lw=2))
ax.add_patch(Rectangle((380, 380), 2540, 2540, fill=False, ec="gray", lw=1, ls="--"))
ax.add_patch(Rectangle((380, 380), 2726.1-380, 1190-380, fill=True, fc="#ffe9c9", ec="darkorange", lw=2))
ax.add_patch(Rectangle((1810, 380), 2726.1-1810, 810, fill=False, ec="red", lw=2))
ax.text(900, 1050, "ANALOG170\n(tile blockage M4/M5)", ha="center", fontsize=13, color="darkorange")
ax.text(2268, 750, "BG x2\nfull rect", ha="center", fontsize=13, color="red")
ax.text(1650, 2400, "SRAM + digital logic", ha="center", fontsize=13, color="gray")
for lay, col in [("Metal4", "tab:blue"), ("Metal5", "tab:purple")]:
    ax.add_collection(LineCollection(segs[lay], colors=col, linewidths=0.25, alpha=0.55, label=lay))
ax.set_xlim(0, 3300); ax.set_ylim(0, 3300); ax.set_aspect("equal")
ax.set_xlabel("die x (um)"); ax.set_ylabel("die y (um)")
ax.set_title(f"Mission172 digital M4/M5 south region\n{DEF}")
ax.legend(loc="upper right")
fig.tight_layout(); fig.savefig(OUT, dpi=150)
print("wrote", OUT, {k: len(v) for k, v in segs.items()})
