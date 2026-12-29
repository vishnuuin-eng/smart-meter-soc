#!/usr/bin/env python3
"""Stdlib probe: Mission121 deliverables + headline numbers."""
import json, pathlib
M = pathlib.Path(__file__).parent
for f in ["bg121_x2.gds","bg121_x2_augmented.spice","info121.json",
          "REPORT.md","mission121_SUMMARY.md","drc121.log","lvs121.log",
          "aux/bg121_aux.gds","dac/bg121_dac.gds",
          "notchbuf/bg121_notchbuf.gds","bg121_x2_nofill.png"]:
    assert (M/f).stat().st_size > 0, f
info = json.loads((M/"info121.json").read_text())
assert info["area_um2"] == 834046 and info["selfcheck_violations"] == []
assert "Netlists match" in (M/"lvs121.log").read_text(errors="ignore")
assert "61 violation" in (M/"drc121.log").read_text(errors="ignore")
print("PROBE121 PASS area", info["area_um2"], "fill", info["fill_pct"])
