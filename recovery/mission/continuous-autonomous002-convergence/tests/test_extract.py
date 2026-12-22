#!/usr/bin/env python3
"""Offline synthetic tests (0 ngspice): cycle0 exclusion, parity,
identical-transition asserts, K/Q math."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import extract as X

fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)

def mkrows(e_by_c):
    return [{"cycle": c, "parity": "even" if c % 2 == 0 else "odd",
             "direction": X.direction_of(c), "sign": X.sign_of(c),
             "e_long_uv": e, "tail_uv": 1.0, "D_uv": 2.0}
            for c, e in e_by_c.items()]

# cycle0 spread must be refused
try:
    X.spread_identical([mkrows({0: 1.0, 1: 2.0})], 0)
    check("cycle0 spread refused", False)
except AssertionError:
    check("cycle0 spread refused", True)

# aggregates exclude cycle0 even if present and extreme
base = mkrows({0: 1e6, 1: -700.0, 2: -500.0, 3: -705.0, 4: -505.0})
check("e_by_cycle excludes 0", set(X.e_by_cycle(base)) == {1, 2, 3, 4})
d = X.identical_cycle_diff(base, mkrows({0: -1e6, 1: -699.0, 2: -498.0, 3: -704.0, 4: -503.0}))
check("identical diff", d == {1: 1.0, 2: 2.0, 3: 1.0, 4: 2.0})
try:
    X.identical_cycle_diff(base, mkrows({1: 0.0, 2: 0.0}))
    check("mismatched cycles refused", False)
except AssertionError:
    check("mismatched cycles refused", True)

# K/Q: s=-1 odd, s=+1 even; construct e(v)=e0+s*1000*v exactly
def shifted(v):
    return mkrows({c: e + X.sign_of(c) * 1000.0 * v
                   for c, e in {1: -700.0, 2: -500.0, 3: -705.0, 4: -505.0}.items()})
r = X.kq(shifted(-0.5), shifted(0.0), shifted(0.5), 0.5, vos_fol_mv=0.1)
check("K row 1000", abs(r["K_row_uv_per_mv"] - 1000.0) < 1e-9)
check("K parity both 1000", abs(r["K_parity"]["rising"]["K_mean"] - 1000) < 1e-9
      and abs(r["K_parity"]["falling"]["K_mean"] - 1000) < 1e-9)
check("midpoint 0", r["midpoint_absmax_uv"] < 1e-9)
# q_c = e0 - s*1000*0.1: odd -700+100=-600, even -500-100=-600 -> Q=605 (c3)
check("Q math", abs(r["Q_uv"] - 605.0) < 1e-9)
check("limits unchanged", X.LIMITS == {"Q_uv": 500.0, "D_uv": 500.0, "tail_uv": 50.0})
check("drift parity", X.drift(base)["odd"]["steps_uv"] == [-5.0]
      and X.drift(base)["even"]["steps_uv"] == [-5.0])

print("ALL_PASS" if not fails else f"FAILURES {fails}")
sys.exit(1 if fails else 0)
