#!/usr/bin/env python3
"""CP002 extra3: circular-FIR decimation estimator (extra2 FIR had zero-pad
edge transient corrupting 64/256 outputs -> constant 43 dB, invalid).
FFT-domain circular convolution with Kaiser FIR (8193 taps, fc550Hz),
decimate 128, FFT256. Synthetic-validated incl. alias-band attenuation."""
import json, time
import numpy as np
from scipy.signal import firwin, freqz
import cp002_adc as C

t0 = time.time(); OUT = {}
FIR = firwin(8193, 550.0, fs=C.FS_HZ, window=('kaiser', 8.6))
w, h = freqz(FIR, worN=16385, fs=C.FS_HZ)
for f in [225, 500, 1000, 3200, 5900, 6400, 6900, 12800, 100000]:
    i = np.argmin(np.abs(w-f))
    print(f"FIR |H({f}Hz)| = {20*np.log10(abs(h[i])+1e-300):.1f} dB")

def fir_circ_sndr(bits):
    H = np.fft.rfft(FIR, n=len(bits))
    y = np.fft.irfft(np.fft.rfft(bits, axis=0)*H[:, None], n=len(bits), axis=0)
    dec = y[::128]
    return C.sndr_of(dec, 9, 20)[0]

print("== synthetic circular-FIR estimator (M=32) ==")
r = np.random.default_rng(7); N = 32768; t = np.arange(N)
sig = 0.5*np.sin(2*np.pi*9*t/N); synth = {}
for name, x, true in [
    ('white0.01', sig[:, None]+0.01*r.standard_normal((N, 32)), 60.1),
    ('hp2_s0.5', sig[:, None]+0.5*np.diff(r.standard_normal((N+2, 32)), n=2, axis=0), 129.2),
    ('hp1_s0.5', sig[:, None]+0.5*np.diff(r.standard_normal((N+1, 32)), axis=0), 78.9)]:
    synth[name] = dict(true_db=true,
        rect=round(float(np.median(C.sndr_of(x, 9, 20)[0])), 1),
        fir_circ=round(float(np.median(fir_circ_sndr(x))), 1))
print(json.dumps(synth, indent=1)); OUT['synthetic_fir_circ'] = synth

print("\n== modulator bits circular-FIR decimated SNDR (M=32) ==")
sig32 = 1.23*C.P['z_off'][:32]
for label, off, kw in [('zero', 0.0, {}), ('+10uV', 0.010, {}),
                       ('+100uV', 0.100, {}), ('sigma', sig32, {}),
                       ('sigma_chop_resid0.1', sig32, dict(chop_div=16, resid_frac=0.001)),
                       ('sigma_chop_ideal', sig32, dict(chop_div=16))]:
    rr = C.run(off, M=32, **kw)
    sw = fir_circ_sndr(rr['bits'])
    OUT[label] = dict(rect_spec=round(100*float(np.mean(rr['sndr'] >= 85)), 1),
        rect_med=round(float(np.median(rr['sndr'])), 1),
        fir_spec=round(100*float(np.mean(sw >= 85)), 1),
        fir_med=round(float(np.median(sw)), 1),
        fir_p5=round(float(np.percentile(sw, 5)), 1),
        fir_low75=round(100*float(np.mean(sw < 75)), 1))
    print(label, OUT[label])
OUT['runtime_s'] = round(time.time()-t0, 1)
with open('cp002_extra3_results.json', 'w') as f:
    json.dump(OUT, f, indent=1)
print(f"wrote cp002_extra3_results.json runtime {OUT['runtime_s']}s")
