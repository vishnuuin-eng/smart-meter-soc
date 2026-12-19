#!/usr/bin/env python3
"""Behavioural verification of step 5as (2 pF caps + HP-shaped
PRBS dither, SNDR re-specified to 500 Hz metrology band).

Model as run_sndr.py (as-built timing/coefficients, finite-gain
leak), kT/C now 64 uV/sample RSS (Cs1=Cd1=2 pF). Dither is the
rtl/adc_dither.v LFSR sequence, input-referred
d[n] = 3 mV * (p[n]-p[n-1])  (peak +/-6 mV, 15 fF cap pair).

Part 1: SNDR in 500 Hz / 2.5 kHz, 16 noise seeds per amplitude,
dither off vs on. The loop is BIMODAL (pattern-locked state
SNDR500 ~62 dB at 201 mV vs good state ~93 dB); report lock
fraction (SNDR500 < 75 dB), median and min -- never one FFT.
Part 2: harmonic energy accuracy to 2.5 kHz (49th): V/I
channels with harmonics, sinc3 CIC R=128, active power over
0.9 s vs ideal, dither off/on (independent LFSR seeds).
Sinc3 droop is NOT compensated in the current metrology path;
its power factor per harmonic is printed.
"""
import math

import numpy as np

FS = 819200.0
N = 131072
KBIN = 17
LEAK1, LEAK2 = 7.1e-4, 5.3e-4
KT_UV = 64.0


def lfsr_pm(n, seed=0xACE1):
    s, out = seed, np.empty(n)
    for k in range(n):
        out[k] = 1.0 if (s >> 15) & 1 else -1.0
        fb = ((s >> 15) ^ (s >> 13) ^ (s >> 12) ^ (s >> 10)) & 1
        s = ((s << 1) & 0xFFFF) | fb
    return out


def sndr_one(amp_mv, seed, dither_mv=0.0):
    rng = np.random.default_rng(seed)
    u = (amp_mv / 400.0) * np.sin(2 * np.pi * (2 * KBIN) *
                                  np.arange(N) / N)
    u = u + rng.normal(0.0, KT_UV / 400000.0, N)
    if dither_mv:
        p = lfsr_pm(N, seed=0xACE1 ^ (seed * 0x1111 & 0xFFFF) or 1)
        u = u + (dither_mv / 2 / 400.0) * np.diff(p, prepend=p[0])
    x1 = x2 = 0.0
    y = 1.0
    bits = np.empty(N)
    for n in range(N):
        vdac = -y
        x1n = x1 * (1 - LEAK1) + 0.5 * u[n] + 0.5 * vdac
        x2n = x2 * (1 - LEAK2) + 0.25 * x1 + 0.25 * vdac
        x1, x2 = x1n, x2n
        y = 1.0 if x2 > 0 else -1.0
        bits[n] = y
    P = np.abs(np.fft.rfft(bits[N // 2:])) ** 2
    out = []
    for bw in (500.0, 2500.0):
        bb = int(round(bw / (FS / (N // 2))))
        out.append(10 * np.log10(P[KBIN] / (P[1:bb + 1].sum() - P[KBIN])))
    return out


def part1():
    print("Part 1: SNDR lock fraction (16 seeds, IC=0, kT/C 64uV)")
    for dith in (0.0, 6.0):
        for amp in (317, 201, 99, 20):
            v = [sndr_one(amp, s, dith) for s in range(1, 17)]
            s500 = [x[0] for x in v]
            s2500 = [x[1] for x in v]
            lock = sum(1 for x in s500 if x < 75)
            print(f"  dither {dith:.0f}mV amp {amp}mV lock {lock}/16 "
                  f"SNDR500 med {np.median(s500):.1f} min {min(s500):.1f} "
                  f"SNDR2500 med {np.median(s2500):.1f} min {min(s2500):.1f}")


HARMS = [(1, 1.0, 1.0, 0), (3, 0.05, 0.20, 30), (5, 0.03, 0.12, -40),
         (7, 0.02, 0.08, 10), (11, 0.01, 0.05, 0), (25, 0.005, 0.02, 60),
         (49, 0.002, 0.01, 0)]


def channel(u, seed, dither_mv, lfsr_seed):
    rng = np.random.default_rng(seed)
    uu = u + rng.normal(0.0, KT_UV / 400000.0, len(u))
    if dither_mv:
        p = lfsr_pm(len(u), seed=lfsr_seed)
        uu = uu + (dither_mv / 2 / 400.0) * np.diff(p, prepend=p[0])
    x1 = x2 = 0.0
    y = 1.0
    i1 = i2 = i3 = d1 = d2 = d3 = 0.0
    out = []
    for n in range(len(uu)):
        vdac = -y
        x1n = x1 * (1 - LEAK1) + 0.5 * uu[n] + 0.5 * vdac
        x2n = x2 * (1 - LEAK2) + 0.25 * x1 + 0.25 * vdac
        x1, x2 = x1n, x2n
        y = 1.0 if x2 > 0 else -1.0
        i1 += y; i2 += i1; i3 += i2
        if (n + 1) % 128 == 0:
            c1 = i3 - d1; c2 = c1 - d2; c3 = c2 - d3
            d3, d2, d1 = c2, c1, i3
            out.append(c3 / 2097152.0)
    return np.array(out)


def part2():
    print("Part 2: harmonic energy accuracy (49th/2.45kHz, PF 0.8)")
    n = 819200
    t = np.arange(n) / FS
    phi = math.acos(0.8)
    U = np.zeros(n); I = np.zeros(n)
    for h, v, i, ph in HARMS:
        U += 201 / 400 * v * np.sin(2 * np.pi * 50 * h * t +
                                    math.radians(ph))
        I += 201 / 400 * i * np.sin(2 * np.pi * 50 * h * t +
                                    math.radians(ph) - phi)
    p_ideal = sum(0.5 * (201 / 400) ** 2 * v * i * 0.8
                  for _, v, i, _ in HARMS)
    v_rms = math.sqrt(0.5 * (201 / 400) ** 2 *
                      sum(v * v for _, v, _, _ in HARMS))
    i_rms = math.sqrt(0.5 * (201 / 400) ** 2 *
                      sum(i * i for _, _, i, _ in HARMS))
    print(f"  Pideal {p_ideal:.6f} (harmonic share "
          f"{100*(p_ideal/(0.5*(201/400)**2*0.8)-1):.2f}%)")
    for dith in (0.0, 6.0):
        for seed in range(1, 5):
            vo = channel(U, seed, dith, 0xACE1)
            io = channel(I, seed + 100, dith, 0x1D3F)
            vo, io = vo[640:], io[640:]
            p = float(np.mean(vo * io))
            print(f"  dither {dith:.0f}mV seed {seed} P err "
                  f"{100*(p/p_ideal-1):+.4f}% Vrms err "
                  f"{100*(np.sqrt(np.mean(vo**2))/v_rms-1):+.4f}% "
                  f"Irms err {100*(np.sqrt(np.mean(io**2))/i_rms-1):+.4f}%")
    for h, *_ in HARMS:
        f = 50.0 * h
        H = (math.sin(math.pi * f / 6400) /
             (128 * math.sin(math.pi * f / FS))) ** 3
        print(f"  h{h} f={f:.0f}Hz sinc3 |H|={H:.4f} power factor {H*H:.4f}")


if __name__ == "__main__":
    part1()
    part2()
