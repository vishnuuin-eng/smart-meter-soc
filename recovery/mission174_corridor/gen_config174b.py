#!/usr/bin/env python3
"""Mission174B: R10-respecting reserve-all-traffic variant.
Base 173C (M2/M3 rect + M4/M5 tile interior closure kept).
Adds audit174 reserves R1-R9 as routing obstructions and placement
blockage in east channel + north channel. No interior opening."""
import re
REC = "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
src = open(f"{REC}/mission173_placement_reroute/candidate/config173c.yaml").read().splitlines()

reserve = [
    # R1 BG fence east run widened corridor
    ("Metal3", 2050, 364, 2790, 397), ("Metal5", 2050, 364, 2790, 397),
    # R2+R3+R5 east riser bundle/PDN/clock slot: block all layers, spare R9 x2886-2916 open
    ("Metal2", 2746, 364, 2886, 1230), ("Metal3", 2746, 364, 2886, 1230),
    ("Metal4", 2746, 364, 2886, 1230), ("Metal5", 2746, 364, 2886, 1230),
    # R4 PDN south pair
    ("Metal4", 440, 364, 2790, 372), ("Metal5", 440, 364, 2790, 372),
    # R5 clock fence band
    ("Metal4", 1880, 374, 2878, 380),
    # R6 sense fanout
    ("Metal3", 440, 344, 1620, 384), ("Metal5", 440, 344, 1620, 384),
    # R8 PDN north pair (M4/M5 horizontal; M2 crossings allowed for R7)
    ("Metal4", 380, 1196, 2790, 1216), ("Metal5", 380, 1196, 2790, 1216),
]
extra = ["  # Mission174B corridor reserves R1-R9 (audit174)"]
for lay, a, b, c, d in reserve:
    extra.append(f'  - ["{lay}", {a}, {b}, {c}, {d}]  # M174B reserve')
idx = max(i for i, l in enumerate(src) if re.match(r'\s*- \["Metal[1-5]"', l))
out = src[:idx+1] + extra + src[idx+1:]

# placement blockage: east channel + north channel (append to FP_OBSTRUCTIONS)
fp_extra = ["  - [2726.1, 380, 2886, 1190]  # M174B east channel reserve",
            "  - [380, 1190, 2726.1, 1230]  # M174B north channel reserve"]
# FP_OBSTRUCTIONS list ends before PL_TARGET_DENSITY_PCT comment block; find last FP line
fp_idx = None
in_fp = False
for i, l in enumerate(out):
    if l.startswith("FP_OBSTRUCTIONS:"):
        in_fp = True; continue
    if in_fp:
        if re.match(r'\s*- \[', l):
            fp_idx = i
        elif l and not l.startswith(" "):
            break
out = out[:fp_idx+1] + fp_extra + out[fp_idx+1:]
header = ["# Mission174B: reserve all traffic, R10 interior closure kept.",
          "# Reserves R1-R9 routing obstructions + east/north channel",
          "# placement blockage. Base 173C. No BG change."]
out = header + out
open(f"{REC}/mission174_corridor/candidate/config174b.yaml", "w").write("\n".join(out) + "\n")
print("reserve", len(reserve), "fp blockage 2")
