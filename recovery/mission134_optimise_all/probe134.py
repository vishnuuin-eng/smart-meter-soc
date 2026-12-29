#!/usr/bin/env python3
import json,pathlib
d=json.loads((pathlib.Path(__file__).parent/"floorplan134_final.json").read_text())
r=d["TARGET_B"]
assert not r["overlaps"] and r["fits_core_width"] and r["envelope_um2"]==1999133 and r["drawn_um2"]==1716773, r
print("PROBE134 PASS envelope",r["envelope_um"],"fill",r["fill_pct"])
