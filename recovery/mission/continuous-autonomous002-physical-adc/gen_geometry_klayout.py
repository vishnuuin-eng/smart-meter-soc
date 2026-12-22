#!/usr/bin/env python3
"""Emit primitive geometry to GDS via KLayout batch python (pya) and read
it back for audit. Run:  klayout -b -r gen_geometry_klayout.py
Generated geometry only -- NOT DRC/LVS/PEX/qualified (no rule deck run).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pya
from physical_adc import all_primitives, LAYERS, audit_primitive

here = os.path.dirname(os.path.abspath(__file__))
layout = pya.Layout()
layout.dbu = 0.001  # 1 nm
top = layout.create_cell("MISSION002C_PRIMITIVES")
layer_idx = {name: layout.layer(l, d) for name, (l, d) in LAYERS.items()}
xoff = 0.0
placement = {}
for p in all_primitives():
    cell = layout.create_cell(p.name.upper())
    for r in p.rects:
        cell.shapes(layer_idx[r.layer]).insert(pya.Box(
            int(round(r.x0 * 1000)), int(round(r.y0 * 1000)),
            int(round(r.x1 * 1000)), int(round(r.y1 * 1000))))
    bb = cell.bbox()
    top.insert(pya.CellInstArray(cell.cell_index(),
                                 pya.Trans(pya.Point(int(xoff * 1000) - bb.left, -bb.bottom))))
    placement[p.name] = {"xoff_um": xoff, "w_um": bb.width() * layout.dbu,
                         "h_um": bb.height() * layout.dbu}
    xoff += bb.width() * layout.dbu + 20.0
gds = os.path.join(here, "primitives.gds")
layout.write(gds)

# read back and audit
lay2 = pya.Layout()
lay2.read(gds)
report = {"gds": "primitives.gds", "dbu_um": lay2.dbu, "cells": {},
          "classification": {"generated_geometry": True, "drc": "NOT_RUN",
                             "lvs": "NOT_RUN", "pex": "NOT_RUN",
                             "qualified": False, "fit_claimed": False}}
for p in all_primitives():
    cell = lay2.cell(p.name.upper())
    nshapes = sum(1 for li in lay2.layer_indexes()
                  for _ in cell.shapes(li).each())
    bb = cell.bbox()
    report["cells"][p.name] = {
        "shapes_readback": nshapes, "rects_model": len(p.rects),
        "match": nshapes == len(p.rects),
        "bbox_um": [bb.left * lay2.dbu, bb.bottom * lay2.dbu,
                    bb.right * lay2.dbu, bb.top * lay2.dbu],
        "audit": audit_primitive(p)["checks"]}
with open(os.path.join(here, "geometry_readback.json"), "w") as fh:
    json.dump(report, fh, indent=2)
print(json.dumps({k: (v["shapes_readback"], v["match"])
                  for k, v in report["cells"].items()}))
assert all(v["match"] for v in report["cells"].values())
print("GEOMETRY_OK", gds)
