#!/usr/bin/env python3
"""Probe: rerun floorplan135 and assert headline numbers."""
import json, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).parent
subprocess.run([sys.executable, str(HERE / "floorplan135.py")],
               check=True, capture_output=True)
r = json.load(open(HERE / "floorplan135.json"))
assert r["A134"]["envelope_um"] == [2475.4, 807.6]
assert r["B135"]["envelope_um"] == r["A134"]["envelope_um"]
assert r["B135"]["routes_um_E"]["LDO_to_PGA_V_far"] == 1180
assert r["A134"]["routes_um_E"]["LDO_to_PGA_V_far"] == 2195
assert r["B135_ISO"]["fits_core_width"] is True
assert r["C135_CLKE"]["fits_core_width"] is False
assert all(not v["overlaps"] for v in r.values())
print("PROBE135 PASS")
