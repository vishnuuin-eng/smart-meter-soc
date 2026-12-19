#!/usr/bin/env python3
"""Milestone 5au: sinc3 droop compensation IIR verification.

Part 1: combined CIC+comp magnitude error vs frequency (Q12
coefficients as built in rtl/droop_comp.v), poles, group delay,
white-noise RMS gain.
Part 2: harmonic energy accuracy, same behavioural V/I channels
and harmonic set as run_dither.py part 2 (PF 0.8, harmonics to
49th/2.45 kHz, dither on), before vs after compensation.
Part 3: exact fixed-point model of the RTL (Q12, round-half-up
>>12, 21b internal clamp, 18b output saturation); writes
tb/droop_in.hex + tb/droop_expected.hex test vectors
(256 triples, packed {v,i,n} 18b each; expected has sat in
bit 54) for tb/tb_droop_comp.v.
"""
import math
import os

import numpy as np

B = [5993, 3979, -92]                   # Q12, sum(b) == sum(a)
A = [4096, 4491, 1293]                  # Q12, a0 = 4096
FS_OUT = 6400.0
FS = 819200.0
R = 128


def droop(f):
    f = np.asarray(f, float)
    out = np.ones_like(f)
    nz = f > 1e-9
    out[nz] = (np.sin(np.pi * f[nz] * R / FS) /
               (R * np.sin(np.pi * f[nz] / FS))) ** 3
    return np.abs(out)


def comp_response(f):
    z = np.exp(-2j * np.pi * np.asarray(f, float) / FS_OUT)
    num = sum(b * z ** k for k, b in enumerate(B))
    den = sum(a * z ** k for k, a in enumerate(A))
    return num / den


def part1():
    print("Part 1: combined sinc3+comp magnitude (Q12 coeff)")
    assert sum(B) == sum(A), "DC gain not exactly 1"
    f = np.linspace(0, 3200, 3201)
    tot = np.abs(comp_response(f)) * droop(f)
    for band in (500, 1500, 2450, 2500):
        m = f <= band
        print(f"  max |err| 0..{band} Hz: "
              f"{np.max(np.abs(tot[m]-1))*100:.4f}%")
    for ff in (50, 150, 250, 550, 1250, 2000, 2450, 2500, 3200):
        i = int(ff)
        print(f"  f={ff:5d} Hz sinc3={droop([ff])[0]:.4f} "
              f"comp={abs(comp_response([ff])[0]):.4f} "
              f"total={tot[i]:.5f}")
    poles = np.roots([a / 4096 for a in A])
    print(f"  poles |z| max {np.max(np.abs(poles)):.4f} (stable)")
    ph = np.unwrap(np.angle(comp_response(f)))
    gd = -np.gradient(ph, 2 * np.pi * f / FS_OUT)
    for ff in (50, 500, 2500):
        print(f"  group delay {ff} Hz: {gd[ff]:+.3f} samples "
              f"({gd[ff]/6.4:+.3f} ms, common to V/I/N)")
    # impulse response energy = white-noise power gain
    x = np.zeros(4096); x[0] = 1.0
    y = np.zeros(4096)
    for n in range(4096):
        y[n] = (sum(B[k] * (x[n-k] if n-k >= 0 else 0)
                    for k in range(len(B))) -
                sum(A[k] * (y[n-k] if n-k >= 0 else 0)
                    for k in range(1, len(A)))) / 4096
    print(f"  white-noise RMS gain {math.sqrt(np.sum(y**2)):.3f} "
          f"(noise near 3.2 kHz Nyquist amplified, in-band ~x1)")


def apply_comp(x):
    y = np.zeros_like(x)
    for n in range(len(x)):
        acc = sum(B[k] * (x[n-k] if n-k >= 0 else 0.0)
                  for k in range(len(B)))
        acc -= sum(A[k] * (y[n-k] if n-k >= 0 else 0.0)
                   for k in range(1, len(A)))
        y[n] = acc / 4096
    return y


def part2():
    print("Part 2: harmonic energy (run_dither part 2 setup, "
          "dither on)")
    from run_dither import HARMS, channel
    n = 819200
    t = np.arange(n) / FS
    phi = math.acos(0.8)
    U = np.zeros(n); I = np.zeros(n)
    for h, v, i, ph in HARMS:
        U += 201/400 * v * np.sin(2*np.pi*50*h*t + math.radians(ph))
        I += 201/400 * i * np.sin(2*np.pi*50*h*t +
                                  math.radians(ph) - phi)
    p_ideal = sum(0.5 * (201/400)**2 * v * i * 0.8
                  for _, v, i, _ in HARMS)
    v_rms = math.sqrt(0.5 * (201/400)**2 *
                      sum(v*v for _, v, _, _ in HARMS))
    i_rms = math.sqrt(0.5 * (201/400)**2 *
                      sum(i*i for _, _, i, _ in HARMS))
    droop_only = sum(v*i*float(droop([50*h])[0])**2
                     for h, v, i, _ in HARMS) / \
        sum(v*i for _, v, i, _ in HARMS)
    print(f"  droop-only P err would be "
          f"{100*(droop_only-1):+.4f}% (rest of the raw error "
          f"is flat modulator gain, removed by factory gain "
          f"calibration, not by this block)")
    for seed in (1, 2):
        vo = channel(U, seed, 6.0, 0xACE1)[640:]
        io = channel(I, seed + 100, 6.0, 0x1D3F)[640:]
        for label, v, i in (("raw ", vo, io),
                            ("comp", apply_comp(vo), apply_comp(io))):
            # drop comp settling (20 samples) for a fair window
            v, i = v[64:], i[64:]
            p = float(np.mean(v * i))
            print(f"  seed {seed} {label} P err "
                  f"{100*(p/p_ideal-1):+.4f}% Vrms err "
                  f"{100*(np.sqrt(np.mean(v**2))/v_rms-1):+.4f}% "
                  f"Irms err "
                  f"{100*(np.sqrt(np.mean(i**2))/i_rms-1):+.4f}%")


class DroopFixed:
    """Bit-exact model of rtl/droop_comp.v, one channel."""

    def __init__(self):
        self.xh = [0] * (len(B) - 1)
        self.yh = [0] * (len(A) - 1)

    def step(self, x):
        # yh in counts<<4 (4 fractional bits, as RTL)
        acc = (B[0]*(x << 4) +
               sum(B[k+1]*(self.xh[k] << 4)
                   for k in range(len(self.xh))) -
               sum(A[k+1]*self.yh[k]
                   for k in range(len(self.yh))))
        y = (acc + 2048) >> 12          # floor, as RTL >>>12
        y = max(-8388608, min(8388607, y))
        self.xh = [x] + self.xh[:-1]
        self.yh = [y] + self.yh[:-1]
        yr = (y + 8) >> 4
        out = max(-131072, min(131071, yr))
        return out, out != yr


def part3():
    print("Part 3: fixed-point vectors + DC/saturation checks")
    # DC exactness: constant input settles to the input value
    for dc in (65536, -40000, 131071, 1):
        m = DroopFixed()
        outs = [m.step(dc)[0] for _ in range(200)]
        print(f"  DC {dc}: settled {outs[-1]} "
              f"(last-10 spread {max(outs[-10:])-min(outs[-10:])})")
    rng = np.random.default_rng(20261219)
    n = 256
    # mixed stimulus: sines at 50/550/2450 Hz (droop-scaled as the
    # CIC would deliver) + a full-scale step segment for saturation
    t = np.arange(n) / FS_OUT
    sig = []
    for amp, f, ph in ((90000, 50, 0.0), (70000, 550, 1.0),
                       (50000, 2450, 2.0)):
        sig.append(np.round(amp * droop([f])[0] *
                            np.sin(2*np.pi*f*t + ph)).astype(int))
    sig[0][200:] = 131071
    sig[1][200:] = -131072
    sig[2] = rng.integers(-131072, 131072, n)
    models = [DroopFixed() for _ in range(3)]
    here = os.path.dirname(os.path.abspath(__file__))
    sat_count = 0
    with open(os.path.join(here, "..", "tb", "droop_in.hex"),
              "w") as fi, \
         open(os.path.join(here, "..", "tb",
                           "droop_expected.hex"), "w") as fe:
        for k in range(n):
            xs = [int(sig[c][k]) for c in range(3)]
            ys, sats = zip(*(models[c].step(xs[c]) for c in range(3)))
            sat = any(sats)
            sat_count += sat
            fi.write("%014x\n" % (((xs[0] & 0x3FFFF) << 36) |
                                  ((xs[1] & 0x3FFFF) << 18) |
                                  (xs[2] & 0x3FFFF)))
            fe.write("%014x\n" % (((1 if sat else 0) << 54) |
                                  ((ys[0] & 0x3FFFF) << 36) |
                                  ((ys[1] & 0x3FFFF) << 18) |
                                  (ys[2] & 0x3FFFF)))
    print(f"  wrote tb/droop_in.hex + tb/droop_expected.hex "
          f"({n} triples, {sat_count} saturated)")


if __name__ == "__main__":
    import sys
    parts = sys.argv[1:] or ["1", "2", "3"]
    if "1" in parts: part1()
    if "2" in parts: part2()
    if "3" in parts: part3()
