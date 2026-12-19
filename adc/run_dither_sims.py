#!/usr/bin/env python3
"""Transistor verification of step 5as: 2 pF sampling caps +
HP-shaped PRBS dither in sd_mod2.spice (Cs1=Cd1=2p, Cf1=4p,
15 fF dither cap pair, dit/ditb from rtl/adc_dither.v LFSR
seed ACE1, updated once per fs cycle at phi1 start).

Tests: DC +200 mV tt/ss/ff and DC 0 tt with dither ON, DC
+200 mV tt dither OFF (dit=1, ditb=0 => net zero dither charge)
as control, 2 kHz sine tt dither ON. Reports density vs
expected, integrator ranges, vcm error at decision instant
(en rise), mean supply current/power.

Run: python3 run_dither_sims.py [test_id ...]
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NGSPICE = os.environ.get(
    "NGSPICE", "/home/hatch/workspace/tools/ngspice/bin/ngspice")
MOS = {"tt": "typical", "ss": "ss", "ff": "ff"}
BJT = {"tt": "bjt_typical", "ss": "bjt_ss", "ff": "bjt_ff"}
RES = {"tt": "res_typical", "ss": "res_ss", "ff": "res_ff"}
T = 1.220703125e-6
VCM, VDAC = 1.65, 0.4
VARS = ["v(bit)", "v(xmod.out)", "v(xmod.out1)", "v(xmod.vcm)",
        "v(xmod.vdacp)", "v(xmod.vdacn)", "i(vdd)"]


def lfsr_bits(n, seed=0xACE1):
    s, out = seed, []
    for _ in range(n):
        out.append((s >> 15) & 1)
        fb = ((s >> 15) ^ (s >> 13) ^ (s >> 12) ^ (s >> 10)) & 1
        s = ((s << 1) & 0xFFFF) | fb
    return out


def pwl(name, vals, tstop):
    """PWL source, vals[k] held during cycle k (2 ns edges)."""
    pts = []
    for k, v in enumerate(vals):
        t0 = k * T
        if t0 > tstop:
            break
        if k == 0:
            pts.append(f"0 {v*3.3:.2f}")
        else:
            pts.append(f"{t0*1e6:.4f}u {vals[k-1]*3.3:.2f} "
                       f"{(t0+2e-9)*1e6:.4f}u {v*3.3:.2f}")
    return f"{name} {name[1:].lower()} 0 PWL(" + " ".join(pts) + ")\n"


def header(corner, title, dither, tstop):
    n = int(tstop / T) + 2
    if dither:
        p = lfsr_bits(n)
        dit = p
        ditb = [1] + [1 - p[k - 1] for k in range(1, n)]
    else:
        dit, ditb = [1] * n, [0] * n
    return (f"{title} {corner}\n"
            f".include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {BJT[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {RES[corner]}\n"
            ".options temp=25\n"
            ".include bias_gen_lp.spice\n.include bandgap.spice\n"
            ".include bias_gen.spice\n.include ota_fc_v2.spice\n"
            ".include ota_fc_v3.spice\n.include comp_latch.spice\n"
            ".include clkgen_no.spice\n.include sd_mod2.spice\n"
            ".model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)\n"
            "Vdd vdd 0 PULSE(0 3.3 1u 20u 20u 3m 6m)\n"
            "Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 0.534057617u 1.220703125u)\n"
            "Vphi2 phi2 0 PULSE(0 3.3 0.610351562u 2n 2n 0.534057617u 1.220703125u)\n"
            "Vclk2 clk2 0 PULSE(0 3.3 0.686645508u 2n 2n 0.381469727u 1.220703125u)\n"
            "Ven en 0 PULSE(0 3.3 0.991821289u 2n 2n 0.076293945u 1.220703125u)\n"
            "Vrst rst 0 PULSE(0 3.3 100u 5n 5n 0.04u 3m)\n"
            + pwl("Vdit", dit, tstop) + pwl("Vditb", ditb, tstop)
            + "Xmod vin rst phi1 phi2 clk2 en bit vdd 0 dit ditb sd_mod2\n")


def parse_raw(path):
    with open(path) as f:
        txt = f.read()
    nvars = int([ln for ln in txt.splitlines()
                 if ln.startswith("No. Variables:")][0].split(":")[1])
    toks = []
    for t in txt[txt.index("Values:") + 7:].split():
        for part in t.split(","):
            try:
                toks.append(float(part))
            except ValueError:
                pass
    per = 1 + nvars
    rows = [toks[k + 1:k + per] for k in range(0, len(toks) - per + 1, per)]
    cols = {"t": [r[0] for r in rows]}
    for i, name in enumerate(VARS):
        cols[name] = [r[i + 1] for r in rows]
    return cols


def at_time(ts, vs, t):
    lo, hi = 0, len(ts) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if ts[mid] < t:
            lo = mid + 1
        else:
            hi = mid
    return vs[lo]


def run(name, body):
    with open(os.path.join(HERE, name), "w") as f:
        f.write(body)
    r = subprocess.run([NGSPICE, "-b", name], cwd=HERE,
                       capture_output=True, text=True, timeout=1800)
    log = r.stdout + r.stderr
    if "error" in log.lower():
        print(log[-1500:])
    return log


def dc_test(tid, corner, offset_mv, dither=True, tstop=320e-6):
    name, raw = f"tb_dither_{tid}.spice", f"dither_{tid}.raw"
    body = header(corner, f"dither DC {offset_mv:+d}mV", dither, tstop)
    body += (f"Vin vin 0 {VCM + offset_mv/1000.0}\n"
             f".tran 1n {tstop*1e6:.0f}u\n.control\nrun\n"
             f"set filetype=ascii\nwrite {raw} {' '.join(VARS)}\n.endc\n.end\n")
    run(name, body)
    cols = parse_raw(os.path.join(HERE, raw))
    tmax = cols["t"][-1]
    bits, k = [], int(180e-6 / T)
    while k * T + 0.3e-6 <= min(310e-6, tmax):
        bits.append(1 if at_time(cols["t"], cols["v(bit)"],
                                 k * T + 0.3e-6) > 1.65 else 0)
        k += 1
    dens = sum(bits) / len(bits)
    expect = 0.5 * (1 - (offset_mv / 1000.0) / VDAC)
    sel = [(o, o1, v, i) for t, o, o1, v, i in zip(
        cols["t"], cols["v(xmod.out)"], cols["v(xmod.out1)"],
        cols["v(xmod.vcm)"], cols["i(vdd)"]) if 270e-6 <= t <= tmax]
    imean = sum(-s[3] for s in sel) / len(sel)
    # vcm error at decision instant (en rise = phi2 + 381 ns)
    verr = []
    k = int(270e-6 / T)
    while k * T + 0.992e-6 <= tmax:
        verr.append(at_time(cols["t"], cols["v(xmod.vcm)"],
                            k * T + 0.992e-6) - VCM)
        k += 1
    print(f"[{tid}] {corner} DC {offset_mv:+d}mV dither={'on' if dither else 'off'} "
          f"density {dens:.3f} expect {expect:.3f} (n={len(bits)}) "
          f"out1 [{min(s[1] for s in sel):.2f},{max(s[1] for s in sel):.2f}]V "
          f"out [{min(s[0] for s in sel):.2f},{max(s[0] for s in sel):.2f}]V "
          f"vcm@dec err {min(verr)*1e3:+.1f}..{max(verr)*1e3:+.1f}mV "
          f"Idd {imean*1e6:.0f}uA P {3.3*imean*1e3:.2f}mW")
    return dens


def sine_test(tid="sine_tt", corner="tt", tstop=700e-6):
    name, raw = f"tb_dither_{tid}.spice", f"dither_{tid}.raw"
    body = header(corner, "dither sine 2kHz", True, tstop)
    body += (f"Vin vin 0 SIN({VCM} 0.2 2000)\n"
             f".tran 1n {tstop*1e6:.0f}u\n.control\nrun\n"
             f"set filetype=ascii\nwrite {raw} {' '.join(VARS)}\n.endc\n.end\n")
    run(name, body)
    cols = parse_raw(os.path.join(HERE, raw))
    bits, k = [], int(200e-6 / T)
    while k * T + 0.3e-6 <= tstop:
        bits.append(1.0 if at_time(cols["t"], cols["v(bit)"],
                                   k * T + 0.3e-6) > 1.65 else -1.0)
        k += 1
    # 128-sample moving average (sinc1) then LSQ sine fit at 2 kHz
    ma = [sum(bits[i:i + 128]) / 128 for i in range(len(bits) - 128)]
    # bits avg = -u/VDAC (density sign), so sample = -ma*VDAC
    ys = [-m * VDAC for m in ma]
    ss = cc = sy = cy = 0.0
    for i, y in enumerate(ys):
        t = (200e-6 + (i + 64) * T)
        s, c = math.sin(2 * math.pi * 2000 * t), math.cos(2 * math.pi * 2000 * t)
        ss += s * s; cc += c * c; sy += s * y; cy += c * y
    a, b = sy / ss, cy / cc
    amp = math.hypot(a, b)
    droop = math.sin(math.pi * 2000 / 6400) / (math.pi * 2000 / 6400)
    resid = math.sqrt(sum((y - (a * math.sin(2 * math.pi * 2000 *
                        (200e-6 + (i + 64) * T)) +
                        b * math.cos(2 * math.pi * 2000 *
                        (200e-6 + (i + 64) * T)))) ** 2
                        for i, y in enumerate(ys)) / len(ys))
    sel = [i for t, i in zip(cols["t"], cols["i(vdd)"]) if t >= 600e-6]
    imean = sum(-i for i in sel) / len(sel)
    print(f"[{tid}] sine 2kHz 200mV amp {amp/droop*1e3:.1f}mV "
          f"(droop-corr, err {(amp/droop/0.2-1)*100:+.2f}%) "
          f"resid {resid*1e3:.2f}mVrms Idd {imean*1e6:.0f}uA "
          f"P {3.3*imean*1e3:.2f}mW")


TESTS = {
    "dc_tt_p200": lambda: dc_test("dc_tt_p200", "tt", 200),
    "dc_tt_p200_off": lambda: dc_test("dc_tt_p200_off", "tt", 200, False),
    "dc_tt_0": lambda: dc_test("dc_tt_0", "tt", 0),
    "dc_ss_p200": lambda: dc_test("dc_ss_p200", "ss", 200),
    "dc_ff_p200": lambda: dc_test("dc_ff_p200", "ff", 200),
    "sine_tt": sine_test,
}

if __name__ == "__main__":
    ids = sys.argv[1:] or list(TESTS)
    for tid in ids:
        TESTS[tid]()
