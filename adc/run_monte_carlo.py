#!/usr/bin/env python3
"""Monte Carlo tone-risk retirement for the 2nd-order SC sigma-delta
modulator (milestone 5av, 2026-12-19).

Question left open at 5as: pattern-locking is bimodal (good state
SNDR500 ~93 dB, locked ~62 dB at 201 mV) and the as-built +/-6 mV
HP-shaped PRBS dither does not reliably break it in a model with only
kT/C noise. Does the real circuit's extra randomness (OTA noise,
comparator offset/hysteresis, cap mismatch, finite gain spread) break
the lock -- and if not, which PPA-cheap lever does: larger dither cap,
or intentional comparator hysteresis?

Vectorised over trials: M modulators stepped in lock-step, each with
its own drawn parameters / noise / LFSR dither. Same loop timing and
coefficients as run_sndr.py / run_dither.py (a1=b1=0.5, a2=b2=0.25,
fs=819.2 kHz, coherent 212.5 Hz tone, FFT on second half).

Per-trial draws (assumptions stated, sensitivity swept):
- Cap mismatch: sigma_C/C = 0.15% at 2 pF, 0.30% at 0.5 pF
  (area scaling), independent per cap; a1=Cs1/Cf1 etc.
- OTA gain: 69 dB nominal, sigma 3 dB lognormal -> integrator leak
  leak1=(1+(Cs+Cd)/Cf)/A, leak2=1.5/A.
- OTA input offset sigma 2 mV (v3 systematic ~0; random mismatch est),
  comparator offset sigma 5 mV referred to x2.
- Comparator hysteresis h = |N(0, sigma_h)|, threshold h*y_prev
  referred to x2; sigma_h swept (unintentional) / fixed (intentional).
- Input-referred white noise per sample: kT/C 64 uV (2 pF caps) RSS
  OTA sampled noise, swept 0/100/200/400 uV OTA component.
- Dither: HP-shaped PRBS as built, peak swept 6/12/24/48 mV
  (15/30/60/120 fF cap pair).
Initial conditions randomised (power-up state is not zero in silicon).

Report per config: lock fraction (SNDR500 < 75 dB), fraction meeting
spec SNDR500 >= 85 dB, median / p5 SNDR500, at 201/99/20 mV.
"""
import numpy as np

FS = 819200.0
N = 65536   # FFT half 32768, df 25 Hz
KBIN = 9    # 225 Hz coherent tone
M = 1024




def mc(amp_mv, seed=7, dither_mv=6.0, ota_noise_uv=100.0,
       sigma_h_mv=2.0, h_fixed_mv=None, m=M):
    rng = np.random.default_rng(seed)
    # per-trial parameters (normalised: FS = 400 mV = 1.0)
    def cap(nom_pf, sig):
        return nom_pf * (1 + rng.normal(0, sig, m))
    cs1, cd1, cf1 = cap(2, .0015), cap(2, .0015), cap(4, .0011)
    cs2, cd2, cf2 = cap(.5, .003), cap(.5, .003), cap(2, .0015)
    a1, b1 = cs1 / cf1, cd1 / cf1
    a2, b2 = cs2 / cf2, cd2 / cf2
    gain = 10 ** (rng.normal(69, 3, m) / 20)
    leak1 = (1 + (cs1 + cd1) / cf1) / gain
    leak2 = (1 + (cs2 + cd2) / cf2) / gain
    ota_off = rng.normal(0, 2, m) / 400.0
    comp_off = rng.normal(0, 5, m) / 400.0
    if h_fixed_mv is not None:
        hyst = np.full(m, h_fixed_mv / 400.0)
    else:
        hyst = np.abs(rng.normal(0, sigma_h_mv, m)) / 400.0
    noise_uv = np.hypot(64.0, ota_noise_uv)
    u0 = (amp_mv / 400.0) * np.sin(2 * np.pi * (2 * KBIN) *
                                   np.arange(N) / N)
    u = u0[:, None] + rng.normal(0, noise_uv / 400000.0, (N, m)) \
        + ota_off[None, :]
    if dither_mv:
        # iid PRBS stands in for the 65535-period LFSR (same HP shaping
        # p[n]-p[n-1]); lock statistics are sequence-ensemble properties
        p = rng.choice([-1.0, 1.0], size=(N, m))
        u = u + (dither_mv / 2 / 400.0) * np.diff(p, axis=0,
                                                  prepend=p[:1])
    x1 = rng.uniform(-0.25, 0.25, m)
    x2 = rng.uniform(-0.125, 0.125, m)
    y = np.ones(m)
    bits = np.empty((N // 2, m))
    for n in range(N):
        vdac = -y
        x1n = x1 * (1 - leak1) + a1 * u[n] + b1 * vdac
        x2n = x2 * (1 - leak2) + a2 * x1 + b2 * vdac
        x1, x2 = x1n, x2n
        y = np.where(x2 + comp_off - hyst * y > 0, 1.0, -1.0)
        if n >= N // 2:
            bits[n - N // 2] = y
    P = np.abs(np.fft.rfft(bits, axis=0)) ** 2
    out = {}
    for bw in (500.0, 2500.0):
        bb = int(round(bw / (FS / (N // 2))))
        sig = P[KBIN]
        noise = P[1:bb + 1].sum(axis=0) - sig
        out[bw] = 10 * np.log10(sig / noise)
    return out[500.0], out[2500.0]


def report(label, **kw):
    print(label, flush=True)
    for amp in (201, 99, 20):
        s500, s2500 = mc(amp, **kw)
        lock = np.mean(s500 < 75)
        spec = np.mean(s500 >= 85)
        print(f"  amp {amp:3d} mV lock {lock:5.1%} spec>=85dB {spec:5.1%} "
              f"SNDR500 med {np.median(s500):5.1f} p5 {np.percentile(s500,5):5.1f} "
              f"min {s500.min():5.1f}  SNDR2500 med {np.median(s2500):5.1f}")


if __name__ == "__main__":
    print(f"Monte Carlo M={M} trials/config, N={N}, randomised ICs, "
          "cap mismatch + gain/offset spread included throughout")
    report("A as-built: dither 6mV, OTA noise 100uV, sigma_h 2mV")
    report("B no OTA noise/hysteresis (5as-like + mismatch/ICs)",
           ota_noise_uv=0.0, sigma_h_mv=0.0)
    report("C OTA noise 200uV", ota_noise_uv=200.0)
    report("D OTA noise 400uV", ota_noise_uv=400.0)
    report("E sigma_h 10mV", sigma_h_mv=10.0)
    report("F dither 12mV (30fF)", dither_mv=12.0)
    report("G dither 24mV (60fF)", dither_mv=24.0)
    report("H dither 48mV (120fF)", dither_mv=48.0)
    report("I intentional hysteresis 10mV", h_fixed_mv=10.0)
    report("J intentional hysteresis 25mV", h_fixed_mv=25.0)
    report("K dither 24mV + hysteresis 10mV", dither_mv=24.0,
           h_fixed_mv=10.0)
    report("L no dither (control)", dither_mv=0.0)
