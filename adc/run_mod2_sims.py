#!/usr/bin/env python3
"""Verify sd_mod2.spice (2nd-order SC sigma-delta modulator top,
milestone 5n): two cascaded ota_fc_v3 SC integrators (a=b=0.5,
identical step-10 networks) + double-tail comparator + SR hold
latch + delayed-feedback DAC to BOTH integrators, clocks from
clkgen_no at fs=819.2kHz. Coefficients/timing verified
behaviourally for the SC-realizable loop (see MOD2_RESULTS.md) on GF180MCU: closed loop of bandgap-biased
ota_fc_v3 SC integrator + double-tail comparator + TG hold latch
+ delayed-feedback DAC, clocks from clkgen_no at fs=819.2kHz.

Tests:
  DC density at tt for Vin-Vcm = 0/+100/+200/-200/+320 mV
    (expected q=1 density 0.5*(1-offset/Vdac), Vdac=400mV --
    q=1 selects VdacP and the SC DAC sign makes the loop settle
    at avg DAC = -(Vin-Vcm)),
  +200mV at ss/ff corners,
  2kHz sine (200mV amp) at tt with 128-sample moving-average
    decimation, least-squares amplitude fit.
Also reports integrator output range and mean supply current
(PPA) over the steady window, and the latch-enable timing.

Run from this directory:  python3 run_mod1_sims.py [test_id ...]
Default: all tests. Generated tb_mod2_* decks + raws stay beside
the script.
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
MOS = {"tt": "typical", "ss": "ss", "ff": "ff"}
BJT = {"tt": "bjt_typical", "ss": "bjt_ss", "ff": "bjt_ff"}
RES = {"tt": "res_typical", "ss": "res_ss", "ff": "res_ff"}
T = 1.220703125e-6  # 819.2 kHz period
VCM = 1.65
VDAC = 0.4

VARS = ["v(bit)", "v(xmod.out)", "v(xmod.out1)", "v(xmod.pb2_tail)", "v(xmod.vcm)", "v(xmod.vdacp)",
        "v(xmod.pb_tail)", "v(en)", "v(xmod.clk1n)",
        "v(clk2)", "v(phi2)", "v(xmod.compoutp)", "i(vdd)"]


def parse_ascii_raw(path, nvars):
    toks = []
    with open(path) as f:
        txt = f.read()
    for line in txt.splitlines():
        if line.startswith("No. Variables:"):
            nvars = int(line.split(":")[1])
            break
    i = txt.index("Values:")
    for t in txt[i + 7:].split():
        for part in t.split(","):
            try:
                toks.append(float(part))
            except ValueError:
                pass
    is_complex = "complex" in txt.split("Values:")[0].split("Flags:")[-1]
    per = 1 + nvars * (2 if is_complex else 1)
    rows = []
    for k in range(0, len(toks) - per + 1, per):
        vals = toks[k + 1:k + per]
        if is_complex:
            row = [vals[0]] + [complex(vals[2 * j], vals[2 * j + 1])
                               for j in range(1, len(vals) // 2)]
        else:
            row = vals
        rows.append(row)
    return rows


def run_deck(name, body, timeout=1800):
    path = os.path.join(HERE, name)
    with open(path, "w") as f:
        f.write(body)
    r = subprocess.run(["ngspice", "-b", name], cwd=HERE,
                       capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr


def header(corner, title):
    return (f"{title} {corner}\n"
            f".include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {BJT[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {RES[corner]}\n"
            ".options temp=25\n"
            ".include bias_gen_lp.spice\n"
            ".include bandgap.spice\n"
            ".include bias_gen.spice\n"
            ".include ota_fc_v2.spice\n"
            ".include ota_fc_v3.spice\n"
            ".include comp_latch.spice\n"
            ".include clkgen_no.spice\n"
            ".include sd_mod2.spice\n"
            ".model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)\n"
            "Vdd vdd 0 PULSE(0 3.3 1u 20u 20u 3m 6m)\n"
            # digital timing (step 5v, rtl/adc_timing.v phase map:
            # slot=76.294ns, phi1 slots0-6, phi2 8-14, clk2 9-13, en 13)
            "Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 0.534057617u 1.220703125u)\n"
            "Vphi2 phi2 0 PULSE(0 3.3 0.610351562u 2n 2n 0.534057617u 1.220703125u)\n"
            "Vclk2 clk2 0 PULSE(0 3.3 0.686645508u 2n 2n 0.381469727u 1.220703125u)\n"
            "Ven en 0 PULSE(0 3.3 0.991821289u 2n 2n 0.076293945u 1.220703125u)\n"
            "Vrst rst 0 PULSE(0 3.3 100u 5n 5n 0.04u 3m)\n"
            "Xmod vin rst phi1 phi2 clk2 en bit vdd 0 sd_mod2\n")


def load_raw(raw):
    rows = parse_ascii_raw(os.path.join(HERE, raw), 1 + len(VARS))
    cols = {"t": [r[0] for r in rows]}
    for i, name in enumerate(VARS):
        cols[name] = [r[i + 1] for r in rows]
    return cols


def at_time(ts, vs, t):
    # nearest sample (raw is ~uniform 1-2ns; fine for mid-phase reads)
    lo, hi = 0, len(ts) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if ts[mid] < t:
            lo = mid + 1
        else:
            hi = mid
    return vs[lo]


def cycle_bits(cols, t0, t1):
    """Bit value sampled mid-phi1 of each cycle in [t0, t1]."""
    bits = []
    k = int(t0 / T)
    while True:
        t = k * T + 0.3e-6
        if t > t1:
            break
        if t >= t0:
            bits.append(1 if at_time(cols["t"], cols["v(bit)"], t) > 1.65 else 0)
        k += 1
    return bits


def window_stats(cols, t0, t1):
    sel = [(t, o, o1, i) for t, o, o1, i in zip(cols["t"], cols["v(xmod.out)"],
                                        cols["v(xmod.out1)"], cols["i(vdd)"]) if t0 <= t <= t1]
    outs = [s[1] for s in sel]
    outs1 = [s[2] for s in sel]
    isup = [-s[3] for s in sel]  # load current drawn from VDD
    mean_i = sum(isup) / len(isup)
    return min(outs), max(outs), mean_i, 3.3 * mean_i * 1e3, min(outs1), max(outs1)  # mW


def en_width(cols, t_lo=200e-6, t_hi=210e-6):
    ts, en = cols["t"], cols["v(en)"]
    rise = fall = None
    for i in range(1, len(ts)):
        if ts[i] < t_lo:
            continue
        if ts[i] > t_hi:
            break
        if rise is None and en[i - 1] < 1.65 <= en[i]:
            rise = ts[i]
        elif rise is not None and en[i - 1] > 1.65 >= en[i]:
            fall = ts[i]
            break
    if rise is None or fall is None:
        return None
    return (fall - rise) * 1e9


def dc_test(test_id, corner, offset_mv, tstop=350e-6):
    name = f"tb_mod2_{test_id}.spice"
    raw = f"mod2_{test_id}.raw"
    vin = VCM + offset_mv / 1000.0
    body = header(corner, f"mod2 DC {offset_mv:+d}mV") + f"""\
Vin vin 0 {vin}
.tran 1n {tstop*1e6:.0f}u
.control
run
set filetype=ascii
write {raw} {' '.join(VARS)}
.endc
.end
"""
    log = run_deck(name, body)
    if "Error" in log or "error" in log.lower():
        print(f"[{test_id}] ngspice log tail:\n", log[-1200:])
    cols = load_raw(raw)
    bits = cycle_bits(cols, 180e-6, 340e-6)
    dens = sum(bits) / len(bits)
    # q=1 selects VdacP (+VDAC); loop balance needs avg DAC = -u
    # (SC charge sign, see sd_mod1 header), so E[density] below.
    expect = 0.5 * (1 - (offset_mv / 1000.0) / VDAC)
    omin, omax, imean, pmw, o1min, o1max = window_stats(cols, 300e-6, tstop)
    ew = en_width(cols)
    # bias sanity at end of window
    pbt = at_time(cols["t"], cols["v(xmod.pb_tail)"], 340e-6)
    vcm = at_time(cols["t"], cols["v(xmod.vcm)"], 340e-6)
    vdacp = at_time(cols["t"], cols["v(xmod.vdacp)"], 340e-6)
    print(f"[{test_id}] corner={corner} offset={offset_mv:+d}mV "
          f"density={dens:.3f} (expect {expect:.3f}, n={len(bits)}) "
          f"out2=[{omin:.2f},{omax:.2f}]V out1=[{o1min:.2f},{o1max:.2f}]V Idd={imean*1e6:.0f}uA "
          f"P={pmw:.2f}mW pb_tail={pbt:.2f}V vcm={vcm:.3f}V "
          f"vdacp={vdacp:.3f}V en_width={ew if ew is None else round(ew)}ns")
    return {"id": test_id, "corner": corner, "offset_mv": offset_mv,
            "density": dens, "expect": expect, "n": len(bits),
            "out_min": omin, "out_max": omax, "out1_min": o1min, "out1_max": o1max, "idd_uA": imean * 1e6,
            "p_mW": pmw, "pb_tail": pbt, "vcm": vcm, "vdacp": vdacp,
            "en_width_ns": ew}


def sine_test():
    corner, amp, freq, tstart, tstop = "tt", 0.2, 2000.0, 120e-6, 1120e-6
    # PWL sine: idle at Vcm until tstart, then amp*sin (200 pts/cycle)
    pts = [(0.0, VCM), (tstart, VCM)]
    n = int((tstop - tstart) * freq * 200)
    for i in range(n + 1):
        t = tstart + i / (freq * 200)
        pts.append((t, VCM + amp * math.sin(2 * math.pi * freq * (t - tstart))))
    pwl = "PWL(" + " ".join(f"{t*1e6:.3f}u {v:.5f}" for t, v in pts) + ")"
    name = "tb_mod2_sine_tt.spice"
    raw = "mod2_sine_tt.raw"
    body = header(corner, "mod2 sine 2kHz 200mV") + f"""\
Vin vin 0 {pwl}
.tran 2n {tstop*1e6:.0f}u
.control
run
set filetype=ascii
write {raw} {' '.join(VARS)}
.endc
.end
"""
    log = run_deck(name, body)
    if "Error" in log or "error" in log.lower():
        print("[sine_tt] ngspice log tail:\n", log[-1200:])
    cols = load_raw(raw)
    bits = cycle_bits(cols, tstart, tstop)
    t0cyc = int(tstart / T)
    # 128-sample moving average, stepped every 32 cycles; window
    # must lie fully in the sine region (first window ends ~276us)
    xs, ys = [], []
    for s in range(0, len(bits) - 128, 32):
        w = bits[s:s + 128]
        tmid = (t0cyc + s + 64) * T
        xs.append(tmid)
        ys.append((2 * sum(w) / 128 - 1) * VDAC)
    # least squares y ~ a*sin(wt) + b*cos(wt) + c, t relative to sine start
    w = 2 * math.pi * freq
    rows = []
    for t, y in zip(xs, ys):
        tt = t - tstart
        rows.append(([math.sin(w * tt), math.cos(w * tt), 1.0], y))
    # normal equations 3x3
    import copy
    A = [[0.0] * 3 for _ in range(3)]
    B = [0.0] * 3
    for r, y in rows:
        for i in range(3):
            B[i] += r[i] * y
            for j in range(3):
                A[i][j] += r[i] * r[j]
    # Gaussian elimination
    M = [row[:] + [B[i]] for i, row in enumerate(A)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(3):
            if r != c:
                f = M[r][c] / M[c][c]
                for cc in range(c, 4):
                    M[r][cc] -= f * M[c][cc]
    coef = [M[i][3] / M[i][i] for i in range(3)]
    fit_amp = math.hypot(coef[0], coef[1])
    resid = []
    for r, y in rows:
        pred = sum(c * x for c, x in zip(coef, r))
        resid.append(y - pred)
    rms = math.sqrt(sum(r * r for r in resid) / len(resid))
    omin, omax, imean, pmw, o1min, o1max = window_stats(cols, 900e-6, tstop)
    print(f"[sine_tt] f=2kHz amp_in=200mV fitted={fit_amp*1000:.1f}mV "
          f"err={(fit_amp-amp)/amp*100:+.2f}% offset={coef[2]*1000:+.1f}mV "
          f"resid_rms={rms*1000:.1f}mV out2=[{omin:.2f},{omax:.2f}]V out1=[{o1min:.2f},{o1max:.2f}]V "
          f"Idd={imean*1e6:.0f}uA P={pmw:.2f}mW nwin={len(xs)}")
    return {"id": "sine_tt", "corner": corner, "fit_amp_mV": fit_amp * 1000,
            "amp_err_pct": (fit_amp - amp) / amp * 100,
            "offset_mV": coef[2] * 1000, "resid_rms_mV": rms * 1000,
            "out_min": omin, "out_max": omax, "idd_uA": imean * 1e6,
            "p_mW": pmw}


TESTS = {
    "dc_tt_0": lambda: dc_test("dc_tt_0", "tt", 0),
    "dc_tt_p100": lambda: dc_test("dc_tt_p100", "tt", 100),
    "dc_tt_p200": lambda: dc_test("dc_tt_p200", "tt", 200),
    "dc_tt_m200": lambda: dc_test("dc_tt_m200", "tt", -200),
    "dc_tt_p320": lambda: dc_test("dc_tt_p320", "tt", 320),
    "dc_ss_p200": lambda: dc_test("dc_ss_p200", "ss", 200),
    "dc_ff_p200": lambda: dc_test("dc_ff_p200", "ff", 200),
    "sine_tt": sine_test,
}

if __name__ == "__main__":
    ids = sys.argv[1:] or list(TESTS)
    results = []
    for tid in ids:
        print(f"=== {tid} ===", flush=True)
        results.append(TESTS[tid]())
    print("\nSUMMARY")
    for r in results:
        print(r)
