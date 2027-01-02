#!/usr/bin/env python3
"""Mission174 config: 173C base + M2/M3 tile blockage (actual analog
circuit metal, tiles174.json) replacing M2/M3 analog rect blockage +
corridor reserve obstructions for all-traffic (BG fence, PDN strap,
sense fanout, VREF/VCM keepout)."""
import json, re
REC = "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
src = open(f"{REC}/mission173_placement_reroute/candidate/config173c.yaml").read().splitlines()
tiles = json.load(open(f"{REC}/mission174_corridor/tiles174.json"))

# analog rect obstructions to drop: Metal2/Metal3 lines with ymax<=1190 and xmax<=2726.1
# (SRAM obstructions have ymax>1190, kept)
out, dropped = [], 0
for line in src:
    m = re.match(r'\s*- \["(Metal[23])",\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)\]', line)
    if m and float(m.group(5)) <= 1190.0 and float(m.group(4)) <= 2726.1:
        dropped += 1
        continue
    out.append(line)
print("dropped M2/M3 analog rect obs:", dropped)

reserve = [
    # BG south fence east run: 48 lines, M3/M5 horizontal band
    ("Metal3", 1900, 360, 2740, 388), ("Metal5", 1900, 360, 2740, 388),
    # East riser: BG fence northbound + PDN east strap, all layers
    ("Metal2", 2736, 380, 2796, 1230), ("Metal3", 2736, 380, 2796, 1230),
    ("Metal4", 2736, 380, 2796, 1230), ("Metal5", 2736, 380, 2796, 1230),
    # PDN south strap pair M4 8um + M5 5um + spacing
    ("Metal4", 380, 380, 2736, 394), ("Metal5", 380, 380, 2736, 394),
    # PDN north strap pair
    ("Metal4", 380, 1190, 2796, 1206), ("Metal5", 380, 1190, 2796, 1206),
    # Sense fanout south fence
    ("Metal3", 380, 360, 1300, 380), ("Metal5", 380, 360, 1300, 380),
    # VREF/VCM stub keepout (die x~2341-2343, y371)
    ("Metal2", 2300, 356, 2390, 420), ("Metal3", 2300, 356, 2390, 420),
    ("Metal4", 2300, 356, 2390, 420), ("Metal5", 2300, 356, 2390, 420),
]
extra = ["  # Mission174 corridor reserves (all-traffic)"]
for lay, a, b, c, d in reserve:
    extra.append(f'  - ["{lay}", {a}, {b}, {c}, {d}]  # M174 reserve')
for lay in ["Metal2", "Metal3"]:
    extra.append(f"  # Mission174 {lay} tiles over analog170 circuit metal+0.3um, 4um raster")
    for a, b, c, d in tiles[lay]["rects"]:
        extra.append(f'  - ["{lay}", {a:.1f}, {b:.1f}, {c:.1f}, {d:.1f}]')

# insert extra at end of ROUTING_OBSTRUCTIONS list: after last obstruction line
idx = max(i for i, l in enumerate(out) if re.match(r'\s*- \["Metal[1-5]"', l))
out = out[:idx+1] + extra + out[idx+1:]
header = ["# Mission174: corridor audit+reserve all traffic, then DRT.",
          "# Base 173C stepped placement/full derate. M2/M3 analog rect",
          "# blockage -> tile blockage over actual circuit metal (frees",
          "# voids); reserves: BG fence east+east riser, PDN south/north",
          "# strap, sense fanout, VREF/VCM keepout. No BG change."]
out = header + out
open(f"{REC}/mission174_corridor/candidate/config174.yaml", "w").write("\n".join(out) + "\n")
print("reserve rects", len(reserve), "M2 tiles", len(tiles["Metal2"]["rects"]),
      "M3 tiles", len(tiles["Metal3"]["rects"]))
