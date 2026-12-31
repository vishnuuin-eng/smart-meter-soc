import pathlib
H=pathlib.Path(__file__).parent
rep=(H/"REPORT.md").read_text()
for s in ("343,498","45.0%","153","274","218","NOT closed","261,468"):
    assert s in rep,s
assert (H/"ne153_result_nofill.png").stat().st_size>5000
print("probe153 PASS")
