#!/usr/bin/env python3
"""Decimator integration (milestone 5p): feed sigma-delta bitstreams
into the sinc3 CIC RTL (rtl/cic_decimator.v, R=128, 819.2k -> 6.4kHz)
and verify end-to-end.

Sources of bitstreams:
  - behavioural SC-timing model of sd_mod2 (equations in
    MOD2_RESULTS.md), long runs: 50 Hz sine (the meter fundamental)
    and DC offsets incl. near-full-scale.
  - transistor-level mod2 raws from step 16 (mod2_sine_tt.raw 2 kHz,
    mod2_dc_tt_p200.raw), bits extracted mid-phi1 exactly as in
    run_mod2_sims.py cycle_bits().

Checks:
  - RTL outputs bit-exact vs a Python model of the RTL arithmetic
    (36-bit two's-complement Hogenauer integrators/combs, output
    scaling + saturation as coded in cic_decimator.v).
  - DC mean counts vs expected (-u/VDAC * FS_counts).
  - 50 Hz sine amplitude fit (sinc3 droop corrected) and 2 kHz
    transistor-sine amplitude fit.

Run from this directory: python3 run_cic_integration.py
Requires iverilog/vvp. Bit/sample files go to cic_int/ beside script.
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
METER = os.path.dirname(HERE)
OUT = os.path.join(HERE, "cic_int")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)

R = 128
FS_MOD = 819200.0
FS_OUT = FS_MOD / R          # 6400 Hz
VDAC_MV = 400.0
# Output scaling as coded in cic_decimator.v (post-fix): comb output
# arithmetic-shifted by SHIFT, saturated to signed 18-bit.
SHIFT = 4
FS_COUNTS = (R ** 3) >> SHIFT   # 131072 counts = 400 mV differential FS


def wrap36(x):
    x &= (1 << 36) - 1
    return x - (1 << 36) if x >= (1 << 35) else x


def cic_python(bits):
    """Bit-exact model of cic_decimator.v (current RTL scaling)."""
    i1 = i2 = i3 = d1 = d2 = d3 = 0
    cnt = 0
    outs = []
    for b in bits:
        x = 1 if b else -1
        if cnt == R - 1:
            cnt = 0
            comb = wrap36(wrap36(wrap36(i3 - d1) - d2) - d3)
            # comb uses OLD i3/d1/d2/d3 (nonblocking in RTL)
            d3 = wrap36(wrap36(i3 - d1) - d2)
            d2 = wrap36(i3 - d1)
            d1 = i3
            v = comb >> SHIFT          # arithmetic shift
            v = max(-131072, min(131071, v))   # saturation in RTL
            outs.append(v)
            sample_valid = True
        else:
            cnt += 1
            sample_valid = False
        ni1 = wrap36(i1 + x)
        ni2 = wrap36(i2 + i1)
        ni3 = wrap36(i3 + i2)
        i1, i2, i3 = ni1, ni2, ni3
    return outs


def behav_bits(kind, level, ncycles_bits):
    """SC-realizable 2nd-order loop (MOD2_RESULTS.md), normalised
    units (VDAC = 1.0). bit=1 selects +VDAC DAC (transistor polarity:
    loop settles at avg DAC = -u)."""
    x1 = x2 = 0.0
    vdac = 1.0
    bits = []
    for n in range(ncycles_bits):
        if kind == "sine":
            u = level * math.sin(2 * math.pi * 50.0 * n / FS_MOD)
        else:
            u = level
        # vdac[n] from x2[n-1] sign (1-cycle delayed feedback)
        vdac = -1.0 if x2 > 0 else 1.0
        bit = 1 if vdac > 0 else 0
        x1n = x1 + 0.5 * u + 0.5 * vdac
        x2n = x2 + 0.25 * x1 + 0.25 * vdac
        x1, x2 = x1n, x2n
        bits.append(bit)
    return bits


def write_bits(name, bits):
    p = os.path.join(OUT, name + ".bits")
    with open(p, "w") as f:
        f.write("\n".join(str(b) for b in bits) + "\n")
    return p


def run_rtl(bits_path, name):
    sim = os.path.join(OUT, "tb_cic_bits.vvp")
    if not os.path.exists(sim):
        r = subprocess.run(["iverilog", "-o", sim,
                            os.path.join(METER, "rtl/cic_decimator.v"),
                            os.path.join(METER, "tb/tb_cic_bits.v")],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("iverilog failed:\n" + r.stdout + r.stderr)
    outp = os.path.join(OUT, name + ".samples")
    r = subprocess.run(["vvp", sim, f"+BITS={bits_path}", f"+OUT={outp}"],
                       capture_output=True, text=True, timeout=1800)
    if "TB_CIC_BITS DONE" not in r.stdout:
        raise RuntimeError(f"vvp failed for {name}:\n{r.stdout}\n{r.stderr}")
    with open(outp) as f:
        return [int(x) for x in f.read().split()]


def check(name, bits, discard=4):
    bp = write_bits(name, bits)
    rtl = run_rtl(bp, name)
    py = cic_python(bits)
    exact = (rtl == py)
    print(f"[{name}] bits={len(bits)} rtl_out={len(rtl)} py_out={len(py)} "
          f"bit_exact={exact}")
    if not exact:
        bad = [i for i, (a, b) in enumerate(zip(rtl, py)) if a != b]
        print(f"  mismatches: n={len(bad)} first5={bad[:5]} "
              f"rtl={[rtl[i] for i in bad[:3]]} py={[py[i] for i in bad[:3]]}")
    return rtl, exact


def sinc3_droop(f):
    return (math.sin(math.pi * f * R / FS_MOD) /
            (R * math.sin(math.pi * f / FS_MOD))) ** 3


def fit_sine(samples, f, discard):
    ys = samples[discard:]
    # output sample k (after discard) corresponds to input bit index
    # (discard+k+1)*R approx centre of its window; group delay of
    # sinc3 = 3*(R-1)/2 input clocks. Use exact centre offset:
    gd = 1.5 * (R - 1) / FS_MOD
    rows = []
    for k, y in enumerate(ys):
        t = (discard + k) / FS_OUT + (R / FS_MOD) - gd
        rows.append((t, y))
    w = 2 * math.pi * f
    # least squares y ~ a*sin + b*cos + c (normal equations, 3x3)
    A = [[0.0] * 3 for _ in range(3)]
    B = [0.0] * 3
    for t, y in rows:
        r = [math.sin(w * t), math.cos(w * t), 1.0]
        for i in range(3):
            B[i] += r[i] * y
            for j in range(3):
                A[i][j] += r[i] * r[j]
    M = [row[:] + [B[i]] for i, row in enumerate(A)]
    for c in range(3):
        p = max(range(c, 3), key=lambda rr: abs(M[rr][c]))
        M[c], M[p] = M[p], M[c]
        fc = M[c][c]
        for cc in range(c, 4):
            M[c][cc] /= fc
        for rr in range(3):
            if rr != c and M[rr][c] != 0:
                fc = M[rr][c]
                for cc in range(c, 4):
                    M[rr][cc] -= fc * M[c][cc]
    coef = [M[i][3] for i in range(3)]
    amp = math.hypot(coef[0], coef[1])
    resid = []
    for t, y in rows:
        pred = coef[0] * math.sin(w * t) + coef[1] * math.cos(w * t) + coef[2]
        resid.append(y - pred)
    rms = math.sqrt(sum(x * x for x in resid) / len(resid))
    return amp, coef[2], rms, len(rows)


def main():
    results = {}
    all_exact = True

    # --- behavioural DC points (normalised u; mV = u*400) ---
    print("=== behavioural DC ===")
    for u in (0.0, 0.25, 0.5, -0.5, 0.8, -0.8):
        bits = behav_bits("dc", u, 128 * 60)
        rtl, exact = check(f"behav_dc_{u:+.2f}", bits)
        all_exact &= exact
        seg = rtl[4:]
        mean = sum(seg) / len(seg)
        expect = -u * FS_COUNTS
        rec_mv = -mean / FS_COUNTS * VDAC_MV
        print(f"  u={u:+.2f} ({u*400:+.0f}mV) mean={mean:.1f} counts "
              f"expect={expect:.1f} recovered={rec_mv:+.1f}mV "
              f"err={rec_mv - u*400:+.2f}mV min={min(seg)} max={max(seg)}")
        results[f"dc{u}"] = (mean, expect)

    # --- behavioural 50 Hz sine, amp 0.5 FS (=200 mV) ---
    print("=== behavioural 50 Hz sine ===")
    bits = behav_bits("sine", 0.5, 128 * 128 * 40)
    rtl, exact = check("behav_sine50", bits)
    all_exact &= exact
    amp, off, rms, n = fit_sine(rtl, 50.0, discard=4)
    droop = sinc3_droop(50.0)
    amp_mv = amp / FS_COUNTS * VDAC_MV / droop
    print(f"  50Hz sine amp_in=200mV fitted={amp_mv:.2f}mV "
          f"err={(amp_mv/200-1)*100:+.3f}% (droop x{droop:.5f} corrected) "
          f"offset={off/FS_COUNTS*VDAC_MV:+.2f}mV resid={rms:.1f}counts "
          f"n={n} min={min(rtl[4:])} max={max(rtl[4:])}")
    results["sine50"] = amp_mv

    # --- transistor-level bits (step-16 raws) ---
    print("=== transistor mod2 bitstreams ===")
    import run_mod2_sims as rm
    cols = rm.load_raw("mod2_sine_tt.raw")
    tbits = rm.cycle_bits(cols, 120e-6, 1120e-6)
    rtl, exact = check("tran_sine2k", tbits)
    all_exact &= exact
    amp, off, rms, n = fit_sine(rtl, 2000.0, discard=2)
    droop = sinc3_droop(2000.0)
    amp_mv = amp / FS_COUNTS * VDAC_MV / droop
    print(f"  tran 2kHz sine amp_in=200mV fitted={amp_mv:.1f}mV "
          f"err={(amp_mv/200-1)*100:+.2f}% (sinc3 droop x{droop:.4f} "
          f"corrected) offset={off/FS_COUNTS*VDAC_MV:+.1f}mV "
          f"resid={rms:.0f}counts n={n} rtl={rtl}")
    results["tran_sine2k"] = amp_mv

    cols = rm.load_raw("mod2_dc_tt_p200.raw")
    tbits = rm.cycle_bits(cols, 100e-6, 340e-6)
    rtl, exact = check("tran_dc_p200", tbits)
    all_exact &= exact
    # Only 197 bits survive from the 350us raw (loop active from
    # ~100us), i.e. ONE decimated output, and it is a partial-window
    # (sinc3 not settled) value: report as smoke only. The DC mean
    # itself was proven at transistor level in step 16 (density).
    rec_mv = -rtl[0] / FS_COUNTS * VDAC_MV if rtl else float("nan")
    print(f"  tran DC +200mV: bits={len(tbits)} outputs={rtl} "
          f"first-output recovered={rec_mv:+.1f}mV (expect ~+200 after "
          f"settling; single partial-window output, smoke only)")
    results["tran_dc200"] = rec_mv

    print("\nSUMMARY bit_exact_all=", all_exact)
    for k, v in results.items():
        print(" ", k, v)
    return 0 if all_exact else 1


if __name__ == "__main__":
    sys.exit(main())
