#!/usr/bin/env python3
"""Stdlib-only probe: verify Mission120 deliverables exist + headline."""
import json, pathlib
M = pathlib.Path(__file__).parent
need = ["bg120_x2.gds", "bg120_x2_augmented.spice", "gen120.py",
        "draw120.py", "info120.json", "bg120_x2_nofill.png",
        "bg120_x2_nofill.svg", "REPORT_LAYOUT120.md",
        "run_verify120.sh", "drc120.log", "lvs120.log"]
for f in need:
    p = M / f
    print(f, p.stat().st_size if p.exists() else "MISSING")
    assert p.exists() and p.stat().st_size > 0, f
info = json.loads((M / "info120.json").read_text())
print({k: info[k] for k in ("width_um", "height_um", "area_um2",
      "aspect_ratio", "block_sum_um2", "fill_pct")})
print("selfcheck violations:", len(info["selfcheck_violations"]))
print("top ports:", len(info["top_ports"]))
print("PROBE120_OK")
