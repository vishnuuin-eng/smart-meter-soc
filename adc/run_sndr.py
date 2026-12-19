"""SNDR/ENOB characterisation of the 2nd-order SC sigma-delta modulator
(milestone 5ar, 2026-12-19).

Behavioural model matched to the transistor loop timing (MOD2_RESULTS.md):
    x1[n] = x1[n-1]*(1-leak1) + a1*u[n] + b1*vdac[n]
    x2[n] = x2[n-1]*(1-leak2) + a2*x1[n-1] + b2*vdac[n]
    vdac[n] = -sign(x2[n-1] + c*x1[n-1])   (normalised to +-400 mV DAC)
a1=b1=0.5, a2=b2=0.25 as built.  fs=819.2 kHz, OSR=128, in-band
BW = fs/(2*OSR) = 3.2 kHz.

Methodology notes (all measured, see SNDR_RESULTS.md):
- Exact dyadic amplitudes (200 mV = 0.5 FS) and exact rational fin/fs
  lock the loop into idle-tone limit cycles with a flat in-band floor;
  use non-dyadic amplitudes (317/201/99 mV) and a prime FFT bin.
- Even then the result is BIMODAL over initial conditions / noise
  seeds: a good state (SNDR ~85 dB ideal) and a tone-locked state
  (~57-63 dB).  Report every seed, never a single FFT.
- Discard the first half (startup), FFT the coherent second half.

Non-idealities:
- kT/C input-referred sampled noise: Cs1=Cd1=0.5 pF ->
  sqrt(kT/C)=91 uV rms each, RSS 129 uV/sample.  Cs=Cd=2 pF -> 64 uV.
- Finite OTA gain leak: leak1=(1+(Cs+Cd)/Cf)/A, A=69 dB -> 7.1e-4;
  leak2=1.5/A -> 5.3e-4.
- Capacitor mismatch 0.2% on a1/b1/a2/b2.
OTA thermal noise, comparator hysteresis/metastability and transistor
switch charge injection are NOT modelled (Monte Carlo / layout steps).
"""
import numpy as np

FS = 819200.0
N = 131072          # total samples; FFT on second half (65536)
KBIN = 17           # fin = 17 * 12.5 Hz = 212.5 Hz in the FFT window
BW_HZ = 3200.0


def sndr_one(amp_mv, seed, noise_uv=0.0, a1=0.5, b1=0.5, a2=0.25, b2=0.25,
             leak1=0.0, leak2=0.0, c_ff=0.0, bw_hz=BW_HZ):
    rng = np.random.default_rng(seed)
    amp = amp_mv / 400.0
    # 34 cycles over N samples -> 17 coherent cycles in the FFT half
    u = amp * np.sin(2 * np.pi * (2 * KBIN) * np.arange(N) / N)
    if noise_uv:
        u = u + rng.normal(0.0, noise_uv / 400000.0, N)
    x1 = float(rng.uniform(-0.25, 0.25))
    x2 = float(rng.uniform(-0.125, 0.125))
    y = 1.0
    bits = np.empty(N)
    mx1 = mx2 = 0.0
    for n in range(N):
        vdac = -y
        x1n = x1 * (1 - leak1) + a1 * u[n] + b1 * vdac
        x2n = x2 * (1 - leak2) + a2 * x1 + b2 * vdac
        x1, x2 = x1n, x2n
        if n >= N // 2:
            mx1 = max(mx1, abs(x1)); mx2 = max(mx2, abs(x2))
        y = 1.0 if (x2 + c_ff * x1) > 0 else -1.0
        bits[n] = y
    b = bits[N // 2:]
    P = np.abs(np.fft.rfft(b)) ** 2
    bw_bin = int(round(bw_hz / (FS / len(b))))
    sig = P[KBIN]
    noise = P[1:bw_bin + 1].sum() - sig
    return 10 * np.log10(sig / noise), mx1 * 400, mx2 * 400


def sweep(label, **kw):
    print(label)
    for amp in (317, 201, 99):
        vals = [sndr_one(amp, seed, **kw)[0] for seed in range(1, 6)]
        med = float(np.median(vals))
        print(f"  amp {amp} mV: SNDR seeds "
              f"{[round(v, 1) for v in vals]} median {med:.1f} dB "
              f"ENOB {(med - 1.76) / 6.02:.2f}")


if __name__ == "__main__":
    sweep("ideal (no noise, exact coefficients)")
    sweep("kT/C Cs=Cd=0.5pF (129 uV/sample)", noise_uv=129)
    sweep("kT/C Cs=Cd=2pF (64 uV/sample)", noise_uv=64)
    sweep("kT/C 129uV + finite gain leak + 0.2% cap mismatch",
          noise_uv=129, leak1=7.1e-4, leak2=5.3e-4,
          a1=0.501, b1=0.499, a2=0.251, b2=0.249)
    sweep("variant: a2=0.5,b2=0.25, quantiser feedforward c=0.75, kT/C 129uV",
          noise_uv=129, a2=0.5, b2=0.25, c_ff=0.75)
    # metrology-band SNDR (harmonics to 500 Hz) for the as-built loop
    sweep("as-built kT/C 129uV, BW=500 Hz", noise_uv=129, bw_hz=500)
