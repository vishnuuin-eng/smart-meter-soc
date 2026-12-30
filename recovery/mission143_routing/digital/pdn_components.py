#!/usr/bin/env python3
"""Connectivity components of a power net: sboxes + via layer boxes +
placed-instance pin geometries + bterm pin geometries. Overlap on same
layer (touching counts) unions shapes. Reports component census and
which components contain terminals / pads / SRAM / rails / straps."""
import odb, sys, collections

path, netname = sys.argv[1], sys.argv[2]
db = odb.dbDatabase.create(); odb.read_db(db, path)
block, tech = db.getChip().getBlock(), db.getTech()
dbu = tech.getDbUnitsPerMicron()
net = block.findNet(netname)
shapes = []  # (layer, x1,y1,x2,y2, tag)
for sw in net.getSWires():
    for b in sw.getWires():
        l = b.getTechLayer()
        if l:
            shapes.append((l.getName(), b.xMin(), b.yMin(), b.xMax(), b.yMax(), "sbox"))
        else:
            shapes.append(("VIA", b.xMin(), b.yMin(), b.xMax(), b.yMax(), "via"))
for bt in net.getBTerms():
    for bp in bt.getBPins():
        for g in bp.getBoxes():
            l = g.getTechLayer()
            if l:
                shapes.append((l.getName(), g.xMin(), g.yMin(), g.xMax(), g.yMax(), "bterm"))
nplaced = 0
for it in net.getITerms():
    inst = it.getInst()
    if inst.getPlacementStatus() == "UNPLACED":
        continue
    nplaced += 1
    master = inst.getMaster().getName()
    if "sram" in master:
        tag = "sram"
    elif "ocd_io" in master:
        tag = "pad:" + inst.getName()
    else:
        continue  # skeleton only: sram + pads + sboxes/vias/bterms
    for l, g in it.getGeometries():
        if l:
            shapes.append((l.getName(), g.xMin(), g.yMin(), g.xMax(), g.yMax(), tag))
print(netname, "shapes", len(shapes), "placed iterms", nplaced,
      collections.Counter(s[5].split(":")[0] for s in shapes))
parent = list(range(len(shapes)))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[ra] = rb
# spatial hash per layer, cell 20um
CELL = 20 * dbu
grid = collections.defaultdict(list)
for i, (layer, x1, y1, x2, y2, tag) in enumerate(shapes):
    layers = ("Metal1", "Metal2", "Metal3", "Metal4", "Metal5") if layer == "VIA" else (layer,)
    for lay in layers:
        for gx in range(x1 // CELL, x2 // CELL + 1):
            for gy in range(y1 // CELL, y2 // CELL + 1):
                grid[(lay, gx, gy)].append(i)
seen = set()
for (layer, gx, gy), idxs in grid.items():
    for a in range(len(idxs)):
        i = idxs[a]; si = shapes[i]
        for b in range(a + 1, len(idxs)):
            j = idxs[b]
            if (i, j) in seen:
                continue
            seen.add((i, j)); sj = shapes[j]
            if si[1] <= sj[3] and sj[1] <= si[3] and si[2] <= sj[4] and sj[2] <= si[4]:
                union(i, j)
comps = collections.defaultdict(list)
for i, s in enumerate(shapes):
    comps[find(i)].append(s)
print("components", len(comps))
for root, ss in sorted(comps.items(), key=lambda kv: -len(kv[1]))[:15]:
    tags = collections.Counter(s[5].split(":")[0] for s in ss)
    layers = collections.Counter(s[0] for s in ss)
    xs = [s[1] / dbu for s in ss]; ys = [s[2] / dbu for s in ss]
    xe = [s[3] / dbu for s in ss]; ye = [s[4] / dbu for s in ss]
    pads = sorted({s[5] for s in ss if s[5].startswith("pad:")})[:8]
    print(f" comp size={len(ss)} tags={dict(tags)} layers={dict(layers)} "
          f"bbox=({min(xs):.0f},{min(ys):.0f})-({max(xe):.0f},{max(ye):.0f}) pads={pads}")
# sbox-only components (grid skeleton)
