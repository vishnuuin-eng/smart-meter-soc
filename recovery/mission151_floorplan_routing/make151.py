#!/usr/bin/env python3
"""Mission151: config145 + Mission150 freed strips carved from analog obstruction.
BG x2 unchanged, Option1 voids comparable, no NE logic change."""
import json, re, pathlib
HERE = pathlib.Path(__file__).parent
SRC = HERE.parent / "mission145_option1" / "config145.yaml"
cfg = SRC.read_text()

# Die coords. PGA150 242.9x341.1 at core x 15.6/352.3/689.0,y0 (+380 die).
# Guarded strip east of each PGA: 16um from PGA east edge, 16um west of next
# channel/middle. BIAS150 104.9x105 at core(1037.1,442.6): strip above it
# (16um guard) merging into above-stack void. LDO strip 10.4um too thin: skipped.
VOIDS = [
    [380, 1110, 1417, 1190],      # Option1 above channels (M145)
    [1417, 1000, 1810, 1190],     # Option1 above stack (M145)
    [654.5, 380, 716.3, 721.1],   # PGA_V freed strip
    [991.2, 380, 1053.0, 721.1],  # PGA_I freed strip
    [1327.9, 380, 1401.1, 721.1], # PGA_N freed strip
    [1417.1, 943.6, 1522.0, 1000],# BIAS freed strip
]
# Analog obstruction = M145 rects A[380,380,1810,1000] B[380,1000,1417,1110]
# C[1810,380,2726.1,1190] minus new strips (rect decomposition of A).
ANALOG = [
    [380, 380, 654.5, 721.1], [716.3, 380, 991.2, 721.1],
    [1053.0, 380, 1327.9, 721.1], [1401.1, 380, 1810, 721.1],
    [380, 721.1, 1810, 943.6],
    [380, 943.6, 1417.1, 1000], [1522.0, 943.6, 1810, 1000],
    [380, 1000, 1417, 1110],
    [1810, 380, 2726.1, 1190.0],
]
EFUSE = [1780.0, 2530.0, 2244.46, 2895.82]

def fmt(r):
    return "[" + ", ".join(str(x) for x in r) + "]"

# FP_OBSTRUCTIONS block replace
# FP: PGA strips placement-blocked (routing/decap only); BIAS strip open.
fp = "FP_OBSTRUCTIONS:\n" + "".join(f"  - {fmt(r)}\n" for r in ANALOG + VOIDS[2:5] + [EFUSE])
cfg = re.sub(r"FP_OBSTRUCTIONS:\n(?:  - .*\n|  #.*\n)+", fp, cfg, count=1)

# PDN_OBSTRUCTIONS: Metal1/4/5 over analog+eFuse
# PGA strips: routing/decap only. PDN grid there is disconnected from ring
# (measured RUN151 attempt1: PSM VDD3081/VSS3032), so obstruct PDN over
# strips; hard placement blockage added by pack151.tcl. BIAS strip merges
# into top void, PDN connected north, kept open.
PGA_STRIPS = VOIDS[2:5]
pdn = "PDN_OBSTRUCTIONS:\n" + "".join(
    f'  - ["{m}", {", ".join(str(x) for x in r)}]\n'
    for m in ("Metal1", "Metal4", "Metal5") for r in ANALOG + PGA_STRIPS + [EFUSE])
cfg = re.sub(r"PDN_OBSTRUCTIONS:\n(?:  - .*\n)+", pdn, cfg, count=1)

# ROUTING_OBSTRUCTIONS: replace analog Metal2/Metal3 rects, keep SRAM/eFuse/ring
def repl_routing(m):
    block = m.group(0)
    keep = [ln for ln in block.splitlines()
            if not re.search(r'\["Metal[23]", (380|1810),', ln)]
    new = [f'  - ["{m}", {", ".join(str(x) for x in r)}]'
           for m in ("Metal2", "Metal3") for r in ANALOG]
    # insert new analog rects after header, keep SRAM etc after
    return "\n".join([keep[0]] + new + keep[1:]) + "\n"
cfg = re.sub(r"ROUTING_OBSTRUCTIONS:\n(?:  - .*\n|  #.*\n)+", repl_routing, cfg, count=1)

cfg = cfg.replace("Mission145", "Mission151").replace("config145", "config151")
(HERE / "config151.yaml").write_text(cfg)

# pack151.tcl from pack145 with new voids
pack = (HERE.parent / "mission145_option1" / "pack145.tcl").read_text()
voids_tcl = "set voids {" + " ".join("{" + " ".join(str(x) for x in v) + "}" for v in VOIDS[:2]+VOIDS[5:]) + "}"
pack = re.sub(r"set voids \{.*\}", voids_tcl, pack, count=1)
pack += """
# Mission151: PGA freed strips routing/decap only (no logic beside PGA
# inputs, PDN disconnected there): hard placement blockages.
foreach v {{654.5 380 716.3 721.1} {991.2 380 1053.0 721.1} {1327.9 380 1401.1 721.1}} {
    lassign $v x1 y1 x2 y2
    odb::dbBlockage_create $block [expr {int($x1*$units)}] [expr {int($y1*$units)}] [expr {int($x2*$units)}] [expr {int($y2*$units)}]
}
puts "PACK151 hard blockages over PGA strips added"
write_db $::env(OUT_ODB)
"""
pack = pack.replace("PACK145", "PACK151").replace("Mission145", "Mission151")
(HERE / "pack151.tcl").write_text(pack)

strip_area = sum((v[2]-v[0])*(v[3]-v[1]) for v in VOIDS[2:])
json.dump({"voids": VOIDS, "analog_obstructions": ANALOG,
           "new_strip_area_um2": strip_area,
           "pga150": [242.9, 341.1], "ldo150_rotated": [377.7, 311.7],
           "bias150": [104.9, 105.0], "bg_x2_unchanged": True},
          open(HERE / "floorplan151.json", "w"), indent=1)
print("new strip area um2", round(strip_area))
print("analog rects", len(ANALOG))
