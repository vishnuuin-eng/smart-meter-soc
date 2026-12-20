#!/usr/bin/env python3
"""CP002 extra: (a) synthetic validation of rect vs windowed vs sinc3-decimated
SNDR estimators under white and HP-shaped (out-of-band-heavy) noise;
(b) pole-placed 2nd/3rd-order variants (naive CIFB 3rd in resume log was
unstable - coefficients not synthesised; these are). Same paired draws."""
import json, time
import numpy as np
import cp002_adc as C

t0 = time.time(); OUT = {}

def window_sndr(bits, kbin, band, window, halfwidth):
    w = window(len(bits)) if window is not None else np.ones(len(bits))
    pw = np.abs(np.fft.rfft(bits*w[:, None], axis=0))**2
    sig_bins = list(range(kbin-halfwidth, kbin+halfwidth+1))
    noise_bins = [k for k in range(1, band+1) if k not in sig_bins]
    sigp = pw[sig_bins].sum(axis=0)
    noisep = pw[noise_bins].sum(axis=0)*band/len(noise_bins)
    # ENBW/coherent-gain correction: ratio bias (sum w)^2/(N sum w^2)
    corr = -10*np.log10((w.sum()**2)/(len(w)*(w**2).sum()))
    return 10*np.log10(sigp/noisep) + corr

def sinc3_sndr(bits):
    kern = np.convolve(np.convolve(np.ones(128), np.ones(128)), np.ones(128)); kern /= kern.sum()
    pad = np.vstack([np.zeros((192, bits.shape[1])), bits, np.zeros((192, bits.shape[1]))])
    conv = np.apply_along_axis(lambda c: np.convolve(c, kern, mode='same'), 0, pad)
    dec = conv[192+64:192+64+32768:128]
    sd, _ = C.sndr_of(dec, 9, 20)
    return sd + 0.053  # droop corr at 225 Hz

print("== synthetic estimator validation (M=32, Nfft=32768, k9 band20) ==")
r = np.random.default_rng(7); N = 32768; t = np.arange(N)
sig = 0.5*np.sin(2*np.pi*9*t/N)
synth = {}
# white noise sigma s: in-band noise power = s^2*20/16384, sig power 0.125
for s in [0.01, 0.1]:
    x = sig[:, None] + s*r.standard_normal((N, 32))
    true = 10*np.log10(0.125/(s*s*20/16384))
    synth[f'white_s{s}'] = dict(true_db=round(float(true), 1),
        rect=round(float(np.median(C.sndr_of(x, 9, 20)[0])), 1),
        hann=round(float(np.median(window_sndr(x, 9, 20, np.hanning, 2))), 1),
        blackman=round(float(np.median(window_sndr(x, 9, 20, np.blackman, 3))), 1),
        sinc3dec=round(float(np.median(sinc3_sndr(x))), 1))
# HP-shaped noise: diff of white scaled; PSD ~ (2 sin(pi f/fs))^2 * s^2 per bin equiv.
# true in-band: sum over bins1..20 of s^2*(2sin(pi k/32768))^2 /16384... approx integral
for s in [0.5, 2.0]:
    wht = r.standard_normal((N+1, 32))
    x = sig[:, None] + s*np.diff(wht, axis=0)
    ks = np.arange(1, 21)
    inband = (s*s*(2*np.sin(np.pi*ks/N))**2).sum()/ (N/2)
    true = 10*np.log10(0.125/inband)
    synth[f'hpshaped_s{s}'] = dict(true_db=round(float(true), 1),
        rect=round(float(np.median(C.sndr_of(x, 9, 20)[0])), 1),
        hann=round(float(np.median(window_sndr(x, 9, 20, np.hanning, 2))), 1),
        blackman=round(float(np.median(window_sndr(x, 9, 20, np.blackman, 3))), 1),
        sinc3dec=round(float(np.median(sinc3_sndr(x))), 1))
# 2nd-order shaped: diff twice
for s in [0.5]:
    wht = r.standard_normal((N+2, 32))
    x = sig[:, None] + s*np.diff(wht, n=2, axis=0)
    ks = np.arange(1, 21)
    inband = (s*s*(2*np.sin(np.pi*ks/N))**4).sum()/(N/2)
    true = 10*np.log10(0.125/inband)
    synth[f'hp2shaped_s{s}'] = dict(true_db=round(float(true), 1),
        rect=round(float(np.median(C.sndr_of(x, 9, 20)[0])), 1),
        hann=round(float(np.median(window_sndr(x, 9, 20, np.hanning, 2))), 1),
        blackman=round(float(np.median(window_sndr(x, 9, 20, np.blackman, 3))), 1),
        sinc3dec=round(float(np.median(sinc3_sndr(x))), 1))
print(json.dumps(synth, indent=1)); OUT['synthetic_estimators'] = synth

print("\n== windowed SNDR on modulator bits, corrected ENBW (M=32) ==")
for label, off in [('zero', 0.0), ('+10uV', 0.010), ('+100uV', 0.100),
                   ('sigma', 1.23*C.P['z_off'][:32])]:
    rr = C.run(off, M=32)
    C.stats('wincheck', f"{label} rect", rr)
    for name, win, hw in [('hann', np.hanning, 2), ('blackman', np.blackman, 3)]:
        sw = window_sndr(rr['bits'], 9, 20, win, hw)
        print(f"   {label} {name}: spec>=85 {100*np.mean(sw>=85):.1f}% med {np.median(sw):.1f} "
              f"p5 {np.percentile(sw,5):.1f} delta_med {np.median(sw-rr['sndr']):+.1f}")
        OUT[f'win_{label}_{name}'] = dict(spec85_pct=round(100*float(np.mean(sw >= 85)), 1),
            med=round(float(np.median(sw)), 1), p5=round(float(np.percentile(sw, 5)), 1))
    sd = sinc3_sndr(rr['bits'])
    print(f"   {label} sinc3dec: spec>=85 {100*np.mean(sd>=85):.1f}% med {np.median(sd):.1f} p5 {np.percentile(sd,5):.1f}")
    OUT[f'sinc3_{label}'] = dict(spec85_pct=round(100*float(np.mean(sd >= 85)), 1),
        med=round(float(np.median(sd)), 1), p5=round(float(np.percentile(sd, 5)), 1))

print("\n== pole-placed variants (M=32) ==")
# 2nd poles 0.7,0.7: b2=0.6, a2*b1=0.09, a1=b1=0.18, a2=0.5
# 3rd poles 0.5^3: b=(0.5,1.5,1.5) a=(0.5,0.5,0.5); poles 0.6^3: a=(0.256,0.5,0.5) b=(0.256,0.96,1.2)
variants = [
    ('V1b 2nd poles0.7 a.18/.5 b.18/.6', dict(coeffs=(0.18, 0.5), bcoeffs=(0.18, 0.6))),
    ('V4b 3rd poles0.5 a.5/.5/.5 b.5/1.5/1.5', dict(coeffs=(0.5, 0.5, 0.5), bcoeffs=(0.5, 1.5, 1.5))),
    ('V4c 3rd poles0.6 a.256/.5/.5 b.256/.96/1.2', dict(coeffs=(0.256, 0.5, 0.5), bcoeffs=(0.256, 0.96, 1.2))),
    ('V4d 3rd poles0.5 + multibit3b', dict(coeffs=(0.5, 0.5, 0.5), bcoeffs=(0.5, 1.5, 1.5), levels=7)),
]
sig32 = 1.23*C.P['z_off'][:32]
for label, kw in variants:
    C.stats('optionC_zero', label, C.run(0.0, M=32, **kw))
    C.stats('optionC_sigma', label, C.run(sig32, M=32, **kw))
    C.stats('optionC_chopresid0.1', label, C.run(sig32, M=32, chop_div=16, resid_frac=0.001, **kw))
    r320 = C.run(0.0, M=16, N=32768, kbin=5, band=10, tone_hz=250.0, amp_mv=320.0, **kw)
    C.stats('overload', f"{label} amp320mV", r320)

OUT['rows_extra'] = C.ROWS; OUT['runtime_s'] = round(time.time()-t0, 1)
with open('cp002_extra_results.json', 'w') as f:
    json.dump(OUT, f, indent=1)
print(f"wrote cp002_extra_results.json runtime {OUT['runtime_s']}s")
