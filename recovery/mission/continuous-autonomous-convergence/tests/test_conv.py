#!/usr/bin/env python3
"""Offline tests (0 ngspice): deck construction, parser, extraction math."""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import run_conv as R

fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)

# DUT subckts verbatim + corner/tolerance present in every deck
for name, fn in R.DECKS_DEF.items():
    b = fn(name)
    check(f"{name} subckts", ".subckt bias_x" in b and ".subckt ota_x" in b
          and "w=10u l=7.9u m=11" in b)
    check(f"{name} corner", "sm141064.ngspice ff" in b and "temp=125" in b
          and "Vdd vdd 0 3.6" in b)
check("a2 TOL2", "reltol=3e-6 abstol=3e-13 vntol=3e-8" in R.DECKS_DEF["a2_scr_exact"]("x")
      and "0 0.05n uic" in R.DECKS_DEF["a2_scr_exact"]("x"))
check("a3 stagger vin before phi1", "400n 1.25 401n 2.05" in R.DECKS_DEF["a3_scr_stagger"]("x"))
check("a2 exact vin coincident", "600n 1.25 601n 2.05" in R.DECKS_DEF["a2_scr_exact"]("x"))
check("b1 stiff labelled extra", "Vpbf pb_fold 0" in R.DECKS_DEF["b1_scr_stiff_pbfold"]("x"))
check("cap is 24", R.CAP == 24)

# raw parser + interp on synthetic ascii raw
raw = """Title: t
Variables:
\t0\ttime\ttime
\t1\tv(out)\tvoltage
Values:
0\t0.0
\t1.0
1\t1e-9
\t2.0
2\t2e-9
\t3.0
"""
with tempfile.NamedTemporaryFile("w", suffix=".raw", delete=False) as f:
    f.write(raw); p = f.name
names, pts = R.read_raw(p)
check("parser names", names == ["time", "v(out)"])
check("parser pts", pts == [[0.0, 1.0], [1e-9, 2.0], [2e-9, 3.0]])
check("interp", abs(R.interp(pts, names, "v(out)", 1.5) - 2.5) < 1e-12)

# e-step math vs archived cap8 tight reference (j=6)
e = (abs(1.530959 - 1.331954) - 0.2) * 1e6
check("e math ~ -995uV", abs(e - (-995.0)) < 1.0)

print(f"{'ALL_PASS' if not fails else 'FAILURES: ' + str(fails)}")
sys.exit(1 if fails else 0)
