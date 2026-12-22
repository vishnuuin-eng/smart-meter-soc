#!/usr/bin/env python3
"""GDS readback via KLayout batch python: klayout -b -r src/gds_readback.py
Exact layer/datatype shape counts + bbox of the flat mirror cell."""
import json, os
import pya
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
gds = os.path.join(HERE, "results", "nmos_mirror_abba.gds")
lay = pya.Layout(); lay.read(gds)
out = {"gds": "results/nmos_mirror_abba.gds", "dbu_um": lay.dbu, "cells": {}}
for cell in lay.each_cell():
    layers = {}
    for li in lay.layer_indexes():
        n = sum(1 for _ in cell.shapes(li).each())
        if n:
            info = lay.get_info(li)
            layers[f"{info.layer}/{info.datatype}"] = n
    bb = cell.bbox()
    out["cells"][cell.name] = dict(
        shapes_by_layer=layers,
        bbox_um=[bb.left*lay.dbu, bb.bottom*lay.dbu,
                 bb.right*lay.dbu, bb.top*lay.dbu])
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(HERE, "results", "gds_readback.json"), "w"), indent=1)
