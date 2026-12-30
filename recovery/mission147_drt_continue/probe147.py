#!/usr/bin/env python3
import re, pathlib
here = pathlib.Path(__file__).parent
log = (here / "drt147.log").read_text()
counts = [int(x) for x in re.findall(r"Number of violations = (\d+)", log)]
assert counts[-1] == 218, counts
assert counts[0] == 554 and min(counts) == 218
drc = (here / "run1_final.drc").read_text()
assert drc.count("violation type:") == 218
assert "Total wire length = 5619348 um" in log
assert "Found 30 net violations" in log
print("PROBE147 PASS", counts)
