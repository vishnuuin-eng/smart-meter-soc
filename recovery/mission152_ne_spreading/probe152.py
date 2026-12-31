#!/usr/bin/env python3
import pathlib
H=pathlib.Path(__file__).parent
rep=(H/"REPORT.md").read_text()
for s in ("58.3%","46.4%","3104","7.772","218","NOT closed"):
    assert s in rep, s
assert (H/"ne152_density_nofill.png").stat().st_size>5000
print("probe152 PASS")
