#!/usr/bin/env python3
"""Resume after cp002_adc.py hit 570 s timeout in Option C (log preserved,
residual NOT rerun). Completes: corrected window/decimation artifact
methods (first attempt in cp002_run.log used 3-bin signal sum, invalid for
Blackman/off-coherent - kept in log, superseded here), PSD shape by class,
remaining Option C variants, reduced overload scan. Same paired draws."""
import csv, json, time
import numpy as np
import cp002_adc as C

t0 = time.time(); OUT = {}
sig32 = 1.23*C.P['z_off'][:32]

def window_sndr(bits, kbin, band, window, halfwidth):
    """Signal = bins k+-halfwidth; noise density from remaining in-band
    bins scaled to full band width (ENBW cancels in ratio approx)."""
    w = window(len(bits)) if window is not None else np.ones(len(bits))
    pw = np.abs(np.fft.rfft(bits*w[:, None], axis=0))**2
    sig_bins = list(range(kbin-halfwidth, kbin+halfwidth+1))
    noise_bins = [k for k in range(1, band+1) if k not in sig_bins]
    sigp = pw[sig_bins].sum(axis=0)
    noisep = pw[noise_bins].sum(axis=0)*band/len(noise_bins)
    return 10*np.log10(sigp/noisep)

print("== corrected artifact methods (M=32) ==")
art = {}
for label, off in [('zero', 0.0), ('+100uV', 0.100)]:
    r = C.run(off, M=32, full_bits=True)
    C.stats('artifact2', f"{label} rect ref", r)
    b2 = r['bits'][32768:]
    for name, win, hw in [('rect_hw0', None, 0), ('hann_hw2', np.hanning, 2),
                          ('blackman_hw3', np.blackman, 3)]:
        sw = window_sndr(b2, 9, 20, win, hw)
        art[f'{label}_{name}'] = dict(spec85_pct=round(100*float(np.mean(sw >= 85)), 1),
            med=round(float(np.median(sw)), 1),
            delta_p10_p50_p90=[round(float(np.percentile(sw-r['sndr'], q)), 2)
                               for q in (10, 50, 90)])
    # decimation with per-trial delta percentiles + droop correction sinc3
    box = b2.reshape(256, 128, 32).mean(axis=1)
    kern = np.convolve(np.convolve(np.ones(128), np.ones(128)), np.ones(128)); kern /= kern.sum()
    pad = np.vstack([np.zeros((192, 32)), b2, np.zeros((192, 32))])
    conv = np.apply_along_axis(lambda c: np.convolve(c, kern, mode='same'), 0, pad)
    sinc = conv[192+64:192+64+32768:128]
    # sinc3 droop at 225 Hz, fs_out 6.4 kHz: |sin(pi f R/fs)/(R sin(pi f/fs))|^3
    f, R, fs = 225.0, 128, C.FS_HZ
    droop = abs(np.sin(np.pi*f*R/fs)/(R*np.sin(np.pi*f/fs)))**3
    for name, dec, corr in [('boxcar128', box, 0.0), ('sinc3', sinc, -20*np.log10(droop))]:
        sd, _ = C.sndr_of(dec, 9, 20); sd = sd + corr
        art[f'{label}_{name}'] = dict(spec85_pct=round(100*float(np.mean(sd >= 85)), 1),
            med=round(float(np.median(sd)), 1), droop_corr_db=round(float(corr), 3),
            delta_p10_p50_p90=[round(float(np.percentile(sd-r['sndr'], q)), 2)
                               for q in (10, 50, 90)])
    # PSD shape by class: mean dBc/bin in bands
    pw = r['pw']; s = r['sndr']
    bands = {'1-8': range(1, 9), '10-20': range(10, 21), '21-64': range(21, 65),
             '65-256': range(65, 257), '257-1024': range(257, 1025),
             '1025-4096': range(1025, 4097), '4097-16384': range(4097, 16384)}
    for cls, mask in [('low<75', s < 75), ('pass>=85', s >= 85)]:
        if mask.sum():
            art[f'{label}_psd_dbc_per_bin_{cls}'] = {
                bn: round(float(np.median(10*np.log10(
                    pw[list(br)][:, mask].mean(axis=0)/pw[9][mask]))), 1)
                for bn, br in bands.items()}
    print(label, json.dumps({k: v for k, v in art.items() if k.startswith(label)}))
# off-coherent corrected
r = C.run(0.0, M=32, tone_hz=237.5)
for name, win, hw in [('rect_hw0', None, 0), ('hann_hw2', np.hanning, 2),
                      ('blackman_hw3', np.blackman, 3)]:
    sw = window_sndr(r['bits'], 9, 20, win, hw)
    art[f'offcoh237.5_{name}'] = dict(med=round(float(np.median(sw)), 1),
        spec85_pct=round(100*float(np.mean(sw >= 85)), 1))
print('offcoh', {k: v for k, v in art.items() if k.startswith('offcoh')})
OUT['artifacts_corrected'] = art

print("\n== Option C remaining variants ==")
variants = [
    ('V3b resonator g=3e-5 (zero~350Hz)', dict(resonator_g=3e-5)),
    ('V4 3rd a.5/.25/.125 b.5/.25/.125', dict(coeffs=(0.5, 0.25, 0.125), bcoeffs=(0.5, 0.25, 0.125))),
    ('V5 3rd a.5/.5/.5 b.5/.5/.5', dict(coeffs=(0.5, 0.5, 0.5), bcoeffs=(0.5, 0.5, 0.5))),
    ('V6 multibit 3b/7lvl DAC ideal', dict(levels=7)),
    ('V7 multibit 3b DAC unitSig0.5% noDEM', dict(levels=7, dac_unit_sigma=0.005)),
    ('V8 multibit 4b/15lvl DAC unitSig0.5% noDEM', dict(levels=15, dac_unit_sigma=0.005)),
    ('V9 multibit 3b DAC unitSig2% noDEM', dict(levels=7, dac_unit_sigma=0.02)),
]
for label, kw in variants:
    if not label.startswith('V3b'):  # V3b sigma already in cp002_run.log
        C.stats('optionC_sigma', label, C.run(sig32, M=32, **kw))
    C.stats('optionC_chopresid0.1', label,
            C.run(sig32, M=32, chop_div=16, resid_frac=0.001, **kw))
C.stats('optionC_sigma', 'V10 OSR x2 fs=1.6384MHz',
        C.run(sig32, M=32, N=131072, kbin=9, band=20, tone_hz=225.0, fs_hz=2*C.FS_HZ))
C.stats('optionC_chopresid0.1', 'V10 OSR x2 (chop_div32)',
        C.run(sig32, M=32, N=131072, kbin=9, band=20, tone_hz=225.0, fs_hz=2*C.FS_HZ,
              chop_div=32, resid_frac=0.001))
for label, kw in [variants[1], variants[3]]:
    C.stats('optionC_zero', label, C.run(0.0, M=32, **kw))

print("\n== overload scan reduced (M=16, N=32768, 250Hz k5 band10, zero offset) ==")
ov = [('V0 baseline', {}), ('V1 coeff', dict(coeffs=(0.25, 0.5), bcoeffs=(0.25, 0.5))),
      ('V4 3rd mild', variants[1][1]), ('V5 3rd strong', variants[2][1]),
      ('V6 multibit3b', dict(levels=7)), ('V8 multibit4b', dict(levels=15))]
for label, kw in ov:
    for amp in [320.0, 360.0]:
        r = C.run(0.0, M=16, N=32768, kbin=5, band=10, tone_hz=250.0, amp_mv=amp, **kw)
        row = C.stats('overload', f"{label} amp{amp:g}mV", r)
        row['overload_frac_med'] = round(float(np.median(r['overload_frac'])), 4)
        print(f"   overload_frac med {row['overload_frac_med']}")

OUT['rows_resume'] = C.ROWS
OUT['runtime_s'] = round(time.time()-t0, 1)
with open('cp002_resume_results.json', 'w') as f:
    json.dump(OUT, f, indent=1)
print(f"wrote cp002_resume_results.json runtime {OUT['runtime_s']}s")
