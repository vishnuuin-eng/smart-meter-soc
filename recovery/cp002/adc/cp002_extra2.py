#!/usr/bin/env python3
"""CP002 extra2: DC-leakage-corrected windowed SNDR (mean removal) +
Kaiser FIR decimation estimator, synthetic-validated, on modulator bits.
Motivation: cp002_extra.log Hann sigma med 52 dB is DC-bin leakage through
window sidelobes into bins1-2, not in-band noise. Standalone (no import of
cp002_extra, which is not __main__-guarded)."""
import json, time
import numpy as np
from scipy.signal import fftconvolve, firwin
import cp002_adc as C

t0 = time.time(); OUT = {}

def window_sndr(bits, kbin, band, window, halfwidth, demean=False):
    x = bits - bits.mean(axis=0, keepdims=True) if demean else bits
    w = window(len(x)) if window is not None else np.ones(len(x))
    pw = np.abs(np.fft.rfft(x*w[:, None], axis=0))**2
    sig_bins = list(range(kbin-halfwidth, kbin+halfwidth+1))
    noise_bins = [k for k in range(1, band+1) if k not in sig_bins]
    sigp = pw[sig_bins].sum(axis=0)
    noisep = pw[noise_bins].sum(axis=0)*band/len(noise_bins)
    corr = -10*np.log10((w.sum()**2)/(len(w)*(w**2).sum()))
    return 10*np.log10(sigp/noisep) + corr

# Kaiser FIR LPF cutoff 550 Hz at fs, decimate 128 -> 6.4 kHz, FFT256 k9 band20
FIR = firwin(8193, 550.0, fs=C.FS_HZ, window=('kaiser', 8.6))
def fir_dec_sndr(bits):
    conv = fftconvolve(bits, FIR[:, None], mode='same', axes=0)
    dec = conv[64:64+32768:128]
    return C.sndr_of(dec, 9, 20)[0]

print("== synthetic: shaped noise + DC offset, estimator check (M=32) ==")
r = np.random.default_rng(7); N = 32768; t = np.arange(N)
sig = 0.5*np.sin(2*np.pi*9*t/N)
synth = {}
for dc in [0.0, 0.003, 0.00025]:
    wht = r.standard_normal((N+2, 32))
    x = sig[:, None] + dc + 0.5*np.diff(wht, n=2, axis=0)
    ks = np.arange(1, 21)
    true = 10*np.log10(0.125/((0.25*(2*np.sin(np.pi*ks/N))**4).sum()/(N/2)))
    synth[f'hp2_dc{dc}'] = dict(true_db=round(float(true), 1),
        rect=round(float(np.median(C.sndr_of(x, 9, 20)[0])), 1),
        hann=round(float(np.median(window_sndr(x, 9, 20, np.hanning, 2))), 1),
        hann_demean=round(float(np.median(window_sndr(x, 9, 20, np.hanning, 2, True))), 1),
        blackman_demean=round(float(np.median(window_sndr(x, 9, 20, np.blackman, 3, True))), 1),
        fir_dec=round(float(np.median(fir_dec_sndr(x))), 1))
print(json.dumps(synth, indent=1)); OUT['synthetic_dc'] = synth

print("\n== modulator bits, corrected estimators (M=32, same paired draws) ==")
sig32 = 1.23*C.P['z_off'][:32]
for label, off, kw in [('zero', 0.0, {}), ('+10uV', 0.010, {}),
                       ('+100uV', 0.100, {}), ('sigma', sig32, {}),
                       ('sigma_chop_resid0.1', sig32, dict(chop_div=16, resid_frac=0.001)),
                       ('sigma_chop_ideal', sig32, dict(chop_div=16))]:
    rr = C.run(off, M=32, **kw)
    C.stats('estcheck', f"{label} rect", rr)
    res = {}
    for name, fn in [('hann_demean', lambda b: window_sndr(b, 9, 20, np.hanning, 2, True)),
                     ('blackman_demean', lambda b: window_sndr(b, 9, 20, np.blackman, 3, True)),
                     ('fir_dec', fir_dec_sndr)]:
        sw = fn(rr['bits'])
        res[name] = dict(spec85_pct=round(100*float(np.mean(sw >= 85)), 1),
                         med=round(float(np.median(sw)), 1),
                         p5=round(float(np.percentile(sw, 5)), 1),
                         low75_pct=round(100*float(np.mean(sw < 75)), 1))
        print(f"   {label} {name}: spec {res[name]['spec85_pct']}% med {res[name]['med']} "
              f"p5 {res[name]['p5']} low {res[name]['low75_pct']}%")
    OUT[label] = res

OUT['rows_extra2'] = C.ROWS; OUT['runtime_s'] = round(time.time()-t0, 1)
with open('cp002_extra2_results.json', 'w') as f:
    json.dump(OUT, f, indent=1)
print(f"wrote cp002_extra2_results.json runtime {OUT['runtime_s']}s")
