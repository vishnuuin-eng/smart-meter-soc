#!/usr/bin/env python3
"""Probe: rerun floorplan137 and check headline numbers."""
import json, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).parent
subprocess.run([sys.executable, str(HERE/"floorplan137.py")], check=True,
               capture_output=True, text=True)
o = json.loads((HERE/"floorplan137.json").read_text())
b, a = o["B137"], o["A137"]
assert b["overlaps"] == [] and a["overlaps"] == []
assert b["analog_envelope_um"] == [2346.1, 810.0], b["analog_envelope_um"]
assert a["analog_envelope_um"] == [2296.1, 810.0]
assert b["logic_density"]["base_1.037"]["logic_region_only_pct"] == 50.3
assert b["logic_density"]["base_1.037"]["with_conditional_spill_pct"] == 45.3
assert sum(p["count"] for p in o["pads"].values()) == 89
assert o["pads"]["E"]["slack_um"] == 490
assert (HERE/"fullchip137_nofill.png").stat().st_size > 10000
print("PROBE137 PASS B analog", b["analog_envelope_mm2"], "mm2 density",
      b["logic_density"]["base_1.037"], "pads89 east slack490")
