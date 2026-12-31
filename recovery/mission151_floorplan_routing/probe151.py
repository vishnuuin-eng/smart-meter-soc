#!/usr/bin/env python3
import json, pathlib
H = pathlib.Path(__file__).parent
fp = json.load(open(H / "floorplan151.json"))
assert fp["bg_x2_unchanged"] is True
assert abs(fp["new_strip_area_um2"] - 73045) < 2, fp["new_strip_area_um2"]
rep = (H / "REPORT.md").read_text()
for s in ("0.540", "530", "6.886", "300", "226", "NOT closed"):
    assert s in rep, s
print("probe151 PASS")
