#!/usr/bin/env python3
"""Unit tests for trim_cal. Run: python3 -m pytest scripts/test_trim_cal.py
or plain: python3 scripts/test_trim_cal.py"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trim_cal import (Meas, algo_binary, algo_interp, crc4, decode, encode,
                      iref_err_pct, rscale)

def perfect(s):
    return Meas(s, sigma_m=0.0, q=1e-9, navg=1, rng=random.Random(0))

def test_code_map():
    assert rscale(0) == 0.80 and abs(rscale(100) - 1.30) < 1e-12
    assert abs(iref_err_pct(1.0, 40)) < 1e-9  # code40 = 1.00x

def test_perfect_measurement_recovers_nearest_code():
    for s in [0.832, 0.90, 1.0, 1.13, 1.262]:
        for fn in (algo_binary, lambda m: algo_interp(m, True)):
            c = fn(perfect(s))
            assert abs(iref_err_pct(s, c)) <= 0.26, (s, c)

def test_range_saturation_rails_and_is_detectable():
    # s beyond trim range: code rails, residual >0.35% => verify flags it
    for s, rail in [(0.75, 0), (1.40, 100)]:
        c = algo_interp(perfect(s), True)
        assert c == rail
        assert abs(iref_err_pct(s, c)) > 0.35

def test_crc4_detects_all_single_bit_flips():
    for c in range(101):
        w = encode(c, "crc4")[0]
        for b in range(11):
            assert decode([w ^ (1 << b)], "crc4") is None

def test_parity_detects_single_not_all_double():
    undetected = 0
    for c in range(101):
        w = encode(c, "parity")[0]
        for b in range(8):
            assert decode([w ^ (1 << b)], "parity") is None
        for b1 in range(8):
            for b2 in range(b1 + 1, 8):
                d = decode([w ^ (1 << b1) ^ (1 << b2)], "parity")
                if d is not None and d != c:
                    undetected += 1
    assert undetected > 0  # parity alone insufficient vs 2-bit faults

def test_dual_crc4_recovers_single_copy_corruption():
    for c in [0, 40, 100]:
        w = encode(c, "dual_crc4")
        assert decode([w[0] ^ 0x10, w[1]], "dual_crc4") == c
        assert decode([w[0] ^ 0x10, w[1] ^ 0x20], "dual_crc4") is None

def test_invalid_codes_rejected():
    for c in range(101, 128):
        assert decode(encode(c, "crc4"), "crc4") is None

if __name__ == "__main__":
    for name, fn in sorted(list(globals().items())):
        if name.startswith("test_"):
            fn(); print("PASS", name)
    print("all tests passed")
