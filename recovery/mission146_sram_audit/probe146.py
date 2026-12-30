#!/usr/bin/env python3
"""Standalone probe: verifies packaged Mission146 evidence only."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
d = json.loads((HERE / "sram146.json").read_text())
assert d["placement"]["col_gap_um"] == 12.0
assert d["placement"]["row_gap_um"] == 40.0
assert len(d["placement"]["macros"]) == 12
assert d["drc145"]["total"] == 504
assert d["drc145"]["by_region_centre"]["vertical_channels_12um"] == 0
assert d["drc145"]["by_region_centre"]["row_gap_40um"] == 0
assert d["macro"]["lef_symmetry_declared"] is False
assert (HERE / "sram146_nofill.png").stat().st_size > 10000
assert "0.03" in (HERE / "REPORT.md").read_text()
print("PROBE146 PASS")
