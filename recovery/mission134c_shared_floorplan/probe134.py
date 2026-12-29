#!/usr/bin/env python3
"""Mission134C probe: compacted block sizes + floorplan assertions."""
import json, pathlib
M = pathlib.Path(__file__).parent
expect = {"por": (225.1, 141.8, 31919), "bias": (104.9, 143.0, 15001),
          "clock": (92.5, 392.9, 36343)}
for d, (w, h, a) in expect.items():
    info = json.load(open(M / d / "info134.json"))
    assert (info["w_um"], info["h_um"], info["area_um2"]) == (w, h, a), d
    assert "Netlists match" in (M / d / "lvs134.log").read_text(), d
    drc = (M / d / "drc134.log").read_text()
    for bad in ("'DF.", "'NP.", "'PP.", "'M1.2", "'CO.", "'PL.1", "'MIMTM"):
        assert bad not in drc, (d, bad)
    print(d, w, h, a, "LVS match, DRC geometry 0 (density only)")
r = json.load(open(M / "floorplan134.json"))
b, a, c = r["TARGET_B"], r["FITS_A"], r["TARGET_B_134C"]
assert b["overlaps"] == [] and a["overlaps"] == [] and c["overlaps"] == []
assert b["fill_pct"] > 82 and b["core_width_overhang_um"] == 66.18
assert a["fits_core_width"] and a["fill_pct"] == 78.3
assert c["fill_pct"] == 88.0
print("TARGET_B", b["envelope_um"], b["fill_pct"], "% fill, overhang",
      b["core_width_overhang_um"])
print("FITS_A", a["envelope_um"], a["fill_pct"], "% fill, fits core")
print("TARGET_B_134C", c["envelope_um"], c["fill_pct"], "% fill")
print("probe134 PASS")
