#!/usr/bin/env python3
"""5ay: prove/refute SRAM macro PDN hookup from a LibreLane PDN-step DEF.

OpenROAD PSM reports ~20k 'Unconnected shape' warnings on VDD/VSS
(VDD/VSS-grid-errors.rpt). This script decides whether the SRAM macros
are actually unpowered, or whether those shapes are macro-internal
Metal1 pin geometry in the LEF abstract (which PSM cannot see through,
because the abstract carries no internal vias):

 1. macro placements from the DEF COMPONENTS section;
 2. VDD/VSS Metal3->Metal4 vias (via3_4_*) from SPECIALNETS, counted
    per macro footprint and per edge tab (tabs at x_rel 0-3 / 298.3-301.3);
 3. PSM unconnected shapes classified inside vs outside macro footprints;
 4. SRAM LEF VDD/VSS pin shapes by layer (Metal1 count explains PSM).

Usage: check_sram_pdn.py <pdn_step_dir> [sram_lef]
Exit 0 iff every macro has >=1 VDD and >=1 VSS M3-M4 via on an edge tab
and the VDD/VSS grid extent reaches the pad ring outside the core.
PSM runs pre-placement, so unconnected logic/tap instances are reported
for classification, not gated on.
"""
import collections
import re
import sys
from pathlib import Path

MW, MH = 301.3, 515.81  # sram1024x8m8wm1 footprint, um (LEF SIZE)


def parse_def(path):
    macros, vias, net = [], collections.defaultdict(list), None
    in_comp = in_sn = False
    comp_re = re.compile(
        r"-\s+(\S+)\s+gf180mcu_ocd_ip_sram__sram1024x8m8wm1\s+\+\s+FIXED"
        r"\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)")
    via_re = re.compile(
        r"NEW Metal3 0 .*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(via3_4_\S+)")
    for line in open(path):
        if line.startswith("COMPONENTS"):
            in_comp = True
        elif line.startswith("END COMPONENTS"):
            in_comp = False
        elif line.startswith("SPECIALNETS"):
            in_sn = True
        elif line.startswith("END SPECIALNETS"):
            in_sn = False
        if in_comp:
            m = comp_re.search(line)
            if m:
                macros.append((m.group(1), int(m.group(2)) / 2000.0,
                               int(m.group(3)) / 2000.0))
        elif in_sn:
            m = re.match(r"\s+-\s+(VDD|VSS)\s+\(", line)
            if m:
                net = m.group(1)
            elif re.match(r"\s+-\s+\S", line):
                net = None
            if net:
                v = via_re.search(line)
                if v:
                    vias[net].append((int(v.group(1)) / 2000.0,
                                      int(v.group(2)) / 2000.0, v.group(3)))
    return macros, vias


def parse_psm(path):
    """Return (shape bboxes, unconnected-instance source classes)."""
    shapes, classes, kind = [], collections.Counter(), None
    for line in open(path):
        if line.startswith("violation type:"):
            kind = line.split(":", 1)[1].strip()
        m = re.search(r"srcs: (?:inst:)?([^\s]+)", line)
        if m and kind == "Unconnected instance":
            src = m.group(1)
            classes["SRAM" if ("u_lane" in src or "u_b" in src)
                    else "TAP/edge" if ("TAP" in src or "PHY_EDGE" in src)
                    else "IO" if ("IO_" in src or "u_pad" in src)
                    else "logic/other"] += 1
        m = re.search(r"bbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\)"
                      r" on Layer (\S+)", line)
        if m and kind == "Unconnected shape":
            shapes.append(tuple(float(m.group(i)) for i in range(1, 5))
                          + (m.group(5),))
    return shapes, classes


def grid_extent(path):
    """VDD/VSS special-net geometry extent (um) from the DEF."""
    net, pts = None, collections.defaultdict(list)
    for line in open(path):
        m = re.match(r"\s+-\s+(VDD|VSS)\s+\(", line)
        if m:
            net = m.group(1)
            continue
        if re.match(r"\s+-\s+\S", line):
            net = None
        if net:
            for x, y in re.findall(r"\(\s*(-?\d+)\s+(-?\d+)\s*\)", line):
                pts[net].append((int(x) / 2000.0, int(y) / 2000.0))
    return {n: (min(q[0] for q in p), min(q[1] for q in p),
                max(q[0] for q in p), max(q[1] for q in p))
            for n, p in pts.items()}


def parse_lef_pins(path):
    pins, cur, layer = {}, None, None
    for line in open(path):
        m = re.match(r"\s+PIN\s+(VDD|VSS)\b", line)
        if m:
            cur = m.group(1)
            pins[cur] = collections.Counter()
            continue
        if re.match(r"\s+END\s+(VDD|VSS)\b", line):
            cur = None
        if cur:
            m = re.search(r"LAYER\s+(\w+)\s*;", line)
            if m:
                layer = m.group(1)
            elif "RECT" in line and layer:
                pins[cur][layer] += 1
    return pins


def inside(x, y, macros):
    return [name for name, mx, my in macros
            if mx <= x <= mx + MW and my <= y <= my + MH]


def main():
    step = Path(sys.argv[1])
    macros, vias = parse_def(step / "chip_pads.def")
    print(f"SRAM macros: {len(macros)}")
    ok = len(macros) == 20
    for net in ("VDD", "VSS"):
        print(f"{net}: {len(vias[net])} Metal3->Metal4 vias total")
        per = []
        for name, mx, my in macros:
            in_fp = [(x - mx, y - my) for x, y, _ in vias[net]
                      if mx <= x <= mx + MW and my <= y <= my + MH]
            edge = [p for p in in_fp if p[0] <= 3.0 or p[0] >= MW - 3.0]
            per.append((len(in_fp), len(edge), name))
        counts = [p[0] for p in per]
        edges = [p[1] for p in per]
        print(f"  vias/macro footprint: min {min(counts)} max {max(counts)}"
              f"  on edge tabs: min {min(edges)} max {max(edges)}")
        for c, e, name in per:
            if e == 0:
                ok = False
                print(f"  FAIL no edge-tab via: {name} footprint={c}")
    for net in ("VDD", "VSS"):
        shapes, classes = parse_psm(step / f"{net}-grid-errors.rpt")
        layers = collections.Counter(s[4] for s in shapes)
        in_fp = sum(1 for s in shapes
                    if inside((s[0] + s[2]) / 2, (s[1] + s[3]) / 2, macros))
        print(f"PSM {net}: {len(shapes)} unconnected shapes {dict(layers)}"
              f" ({in_fp} inside SRAM footprints);"
              f" unconnected instances {dict(classes)}")
    # Core grid must reach the pad ring (pads occupy 0-350 / 2950-3300 um;
    # core is [380,380]-[2920,2920]). An extent inside the core means the
    # VDD/VSS island is not tied to the DVDD/DVSS pads.
    for net, (x0, y0, x1, y1) in sorted(grid_extent(step / "chip_pads.def").items()):
        reaches = x0 < 375 or y0 < 375 or x1 > 2925 or y1 > 2925  # straps cross pad inner edge 376/2924
        print(f"{net} grid extent x {x0:.1f}..{x1:.1f} y {y0:.1f}..{y1:.1f}"
              f" -> {'reaches pad ring' if reaches else 'CORE ISLAND, no pad tie'}")
        ok = ok and reaches
    # Extent alone is not a pad tie: 5ay ring was trimmed to a 22 um SW
    # corner stub. Require substantial SHAPE RING length (full ring
    # perimeter ~4*2540 um; gate at 4000 um total both nets).
    ring_len = 0.0
    for line in open(step / "chip_pads.def"):
        if "SHAPE RING" in line:
            pts = [(int(x) / 2000.0, int(y) / 2000.0)
                   for x, y in re.findall(r"\(\s*(-?\d+)\s+(-?\d+)\s*\)", line)]
            if len(pts) == 2:
                ring_len += abs(pts[1][0] - pts[0][0]) + abs(pts[1][1] - pts[0][1])
    print(f"SHAPE RING total length: {ring_len:.1f} um (gate >= 4000)")
    ok = ok and ring_len >= 4000
    # 5az pad straps: Metal2 finger straps crossing the pad inner
    # edge (376 / 2924) into the core ring. 4 core vdd + 4 vss
    # pads x 6 fingers = 24 straps per net expected.
    straps = collections.Counter()
    net = None
    for line in open(step / "chip_pads.def"):
        m = re.match(r"\s+-\s+(VDD|VSS)\s+\(", line)
        if m:
            net = m.group(1)
            continue
        if re.match(r"\s+-\s+\S", line):
            net = None
        if net and "NEW Metal2" in line and "SHAPE STRIPE" in line:
            pts = [(int(x) / 2000.0, int(y) / 2000.0)
                   for x, y in re.findall(r"\(\s*(-?\d+)\s+(-?\d+)\s*\)", line)]
            if len(pts) == 2:
                (ax, ay), (bx, by) = pts
                lo_x, hi_x = min(ax, bx), max(ax, bx)
                lo_y, hi_y = min(ay, by), max(ay, by)
                # width field is in the NEW clause; strap length:
                if (lo_y < 376 and hi_y > 386) or (lo_y < 2914 and hi_y > 2924) \
                        or (lo_x < 376 and hi_x >= 380) or (lo_x < 2914 and hi_x > 2924):  # west M2 truncated at core edge
                    straps[net] += 1
    for net in ("VDD", "VSS"):
        print(f"{net} pad finger straps crossing inner edge: "
              f"{straps[net]} (gate >= 24)")
        ok = ok and straps[net] >= 24
    if len(sys.argv) > 2:
        pins = parse_lef_pins(sys.argv[2])
        for net in ("VDD", "VSS"):
            print(f"LEF {net} pin RECTs by layer: {dict(pins.get(net, {}))}")
    print("VERDICT:", "PASS SRAM edge-tab vias + grid reaches pad ring"
          if ok else "FAIL see above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
