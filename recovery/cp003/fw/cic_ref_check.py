#!/usr/bin/env python3
"""CP003-04: random + directed bitstreams through tb/tb_cic_bits.v
compared sample-by-sample against an exact Python integer model of
the RTL register timing (integrators update every clk; comb uses
pre-update i3 at cnt==R-1) with sign-aware saturation:
scaled = comb>>4 truncated to 18b; +131072 clamps to 131071,
-131072 passes through. Modular (Hogenauer) wrap in 36b
integrators/combs is modelled with & (2^36-1) sign extension."""
import random, subprocess, sys, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
M36 = (1 << 36) - 1

def s36(v):
    v &= M36
    return v - (1 << 36) if v >> 35 else v

def model(bits, R=128):
    i1 = i2 = i3 = d1 = d2 = d3 = 0
    cnt = 0
    out = []
    for b in bits:
        x = 1 if b else -1
        if cnt == R - 1:
            comb = s36(s36(i3 - d1) - d2 - d3)
            trunc = (comb >> 4) & 0x3FFFF
            if trunc == 0x20000 and not (comb >> 22) & 1:
                val = 131071
            else:
                val = trunc - (1 << 18) if trunc >> 17 else trunc
            out.append(val)
            c1 = s36(i3 - d1)
            c2 = s36(c1 - d2)
            d3, d2, d1 = c2, c1, i3
            cnt = 0
        else:
            cnt += 1
        i1, i2, i3 = s36(i1 + x), s36(i2 + i1), s36(i3 + i2)
    return out

def run_case(name, bits):
    with open("/tmp/cp003_bits.txt", "w") as f:
        f.write("\n".join(str(b) for b in bits) + "\n")
    subprocess.run(["vvp", "/tmp/tb_cic_bits",
                    "+BITS=/tmp/cp003_bits.txt", "+OUT=/tmp/cp003_out.txt"],
                   check=True, capture_output=True, text=True, cwd=ROOT)
    got = [int(x) for x in open("/tmp/cp003_out.txt").read().split()]
    exp = model(bits)
    # tb may emit one trailing sample from the 4 extra clks; compare prefix
    n = min(len(got), len(exp))
    ok = got[:n] == exp[:n] and n >= len(exp) - 1
    print(f"{'ok' if ok else 'FAIL'}: {name}: {n} samples "
          f"first={got[:3]} last={got[-3:] if got else []} "
          f"min={min(got) if got else '-'} max={max(got) if got else '-'}")
    if not ok:
        for i, (g, e) in enumerate(zip(got, exp)):
            if g != e:
                print(f"  first mismatch sample {i}: got {g} expect {e}")
                break
    return ok

def main():
    env = dict(os.environ)
    subprocess.run(["iverilog", "-o", "/tmp/tb_cic_bits",
                    "rtl/cic_decimator.v", "tb/tb_cic_bits.v"],
                   check=True, cwd=ROOT)
    rng = random.Random(20261220)
    cases = [
        ("sustained -1 x4096", [0] * 4096),
        ("sustained +1 x4096", [1] * 4096),
        ("-1 then +1 then -1", [0] * 2048 + [1] * 2048 + [0] * 2048),
        ("alternating", [i & 1 for i in range(4096)]),
        ("near-FS pos 127/128", [0 if i % 128 == 0 else 1
                                 for i in range(4096)]),
        ("near-FS neg 1/128", [1 if i % 128 == 0 else 0
                               for i in range(4096)]),
        ("random p=0.5 262144", [rng.randrange(2) for _ in range(262144)]),
        ("random p=0.9 65536", [1 if rng.random() < 0.9 else 0
                                for _ in range(65536)]),
        ("random p=0.1 65536", [1 if rng.random() < 0.1 else 0
                                for _ in range(65536)]),
        ("random p=0.99 65536", [1 if rng.random() < 0.99 else 0
                                 for _ in range(65536)]),
        ("random p=0.01 65536", [1 if rng.random() < 0.01 else 0
                                 for _ in range(65536)]),
    ]
    ok = all([run_case(n, b) for n, b in cases])
    print("CIC REF CHECK PASS" if ok else "CIC REF CHECK FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
