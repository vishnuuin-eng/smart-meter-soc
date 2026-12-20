#!/usr/bin/env python3
"""CP003 stream A: CP003-01 multibit defect correction + CP003-02 1-bit
actual-chain (continuous CIC + droop) requalification.

Preserves CP002 untouched: imports cp002_adc read-only with bytecode
writing disabled, reuses its paired draws (seed 20261220), noise/dither
realisations and modulator equations exactly. No rtl/fw edits.

CP003-01: corrected multibit model separating
  idx        quantizer index
  y_dig      nominal digital level  linspace(-1,1,L)[idx]   (ADC output)
  y_fb       analog DAC feedback    y_dig + dac_err[idx]    (loop only)
  dac_err    static DAC mismatch error per level (unit-element, no DEM,
             construction identical to cp002_adc.run)
SNDR is computed from y_dig (and, for audit, from y_fb = the defective
historical recording).

CP003-02: 1-bit full bitstream (full_bits=True) -> continuous integer
CIC reference (rtl/cic_decimator.v semantics incl. nonblocking delays,
R=128, 36-bit modular integrators/combs, >>>4 truncation + the RTL
saturation pattern, replicated faithfully incl. its -FS edge defect)
-> integer droop reference (rtl/droop_comp.v Q12 coeffs/rounding/clamps,
2-sample zero flush = zero histories). SNDR500 on the second half of the
decimated record (startup discarded after filtering; coherent tone;
bins 1..500Hz, signal bin excluded from noise, DC bin excluded).
Historical estimator (rect FFT of second half of raw bits) reported
alongside for comparison.

Outputs (this directory): cp003_results.json, cp003_tables.csv,
cp003_per_trial.csv, rtl_vectors/ (selected bitstreams + expected
outputs for run_rtl_check.py).
"""
import csv, json, os, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'cp002', 'adc'))
import numpy as np
import cp002_adc as C

FS = C.FS_HZ; FS_MV = C.FS_MV; P = C.P
OUT = {'config': {}, 'multibit': [], 'onebit_main': [], 'estimators': {},
       'sweeps': [], 'synthetic': {}}
ROWS = []        # summary table rows
TRIALS = []      # per-trial rows (main configs)

def sndr(x, k, band):
    pw = np.abs(np.fft.rfft(x, axis=0))**2
    return 10*np.log10(pw[k]/(pw[1:band+1].sum(axis=0)-pw[k]))

def summ(s):
    s = np.asarray(s, dtype=float)
    return dict(M=int(len(s)), med=round(float(np.median(s)), 3),
                min=round(float(s.min()), 3), p5=round(float(np.percentile(s, 5)), 3),
                p95=round(float(np.percentile(s, 95)), 3),
                pass85=int((s >= 85).sum()),
                pass85_pct=round(100*float(np.mean(s >= 85)), 1))

# ---------------------------------------------------------------- CIC/droop
def cic_ref(bits):
    """Exact integer model of rtl/cic_decimator.v (R=128, en=1).
    bits: N x M of +-1. Returns (sample_out counts, comb, scaled=comb//16).
    Derivation: I1[n]=sum x[0..n]; I2[n]=sum_{k<n} I1[k]; I3[n]=sum_{k<n} I2[k]
    (nonblocking delays). Decimation at n=128k+127 samples I3[128k+126]
    (register value before that clock); comb = 3rd difference (step 128)
    of that sequence with zero history. 36-bit wrap cancels in the comb
    differences (Hogenauer), so unbounded int64 cumsums are exact here
    (N<=262144: |I3| < 2^63). Output = comb[21:4] as signed 18-bit, except
    pattern 18'h20000 with !comb_out[22] clamped to +131071 (CP003-04
    fix; pre-fix RTL also clamped comb=-2^21 to +131071)."""
    x = np.asarray(bits).astype(np.int64)
    i1 = np.cumsum(x, axis=0)
    i2 = np.zeros_like(i1); i2[1:] = np.cumsum(i1[:-1], axis=0)
    i3 = np.zeros_like(i1); i3[1:] = np.cumsum(i2[:-1], axis=0)
    S = i3[126::128]
    Sp = np.vstack([np.zeros((3, S.shape[1]), dtype=np.int64), S])
    comb = Sp[3:] - 3*Sp[2:-1] + 3*Sp[1:-2] - Sp[:-3]
    trunc = (comb >> 4) & 0x3FFFF
    # Current RTL (CP003-04 fix by RTL stream, during CP003): clamp only
    # if trunc==18'h20000 and !comb_out[22]. Pre-fix RTL clamped both
    # +2^21 and -2^21 to +131071 (negative-FS sign flip, verified by
    # step-simulation against the pre-fix file, sha256 ea643ad2...;
    # current file e191ce46...). Reachable comb range makes this
    # equivalent to clip(comb//16, -131072, 131071).
    out = np.where((trunc == 0x20000) & (((comb >> 22) & 1) == 0), 131071,
                   np.where(trunc >= 0x20000, trunc - 0x40000, trunc))
    return out, comb, np.floor_divide(comb, 16)

def droop_ref(x):
    """Exact integer model of rtl/droop_comp.v per channel.
    x: T x M counts. y state in counts<<4; acc = 5993*(x<<4)+3979*(xh0<<4)
    -92*(xh1<<4)-4491*yh0-1293*yh1; y=clamp24((acc+2048)>>>12);
    out=sat18((y+8)>>>4). Reset flush (2 dummy zero samples) => zero
    histories. Returns (out, sat, y_state)."""
    x = np.asarray(x).astype(np.int64)
    T, M = x.shape
    xh = np.zeros((2, M), dtype=np.int64); yh = np.zeros((2, M), dtype=np.int64)
    out = np.empty_like(x); sat = np.zeros((T, M), bool); ys = np.empty_like(x)
    for n in range(T):
        acc = (5993*(x[n] << 4) + 3979*(xh[0] << 4) - 92*(xh[1] << 4)
               - 4491*yh[0] - 1293*yh[1])
        y = np.clip(np.floor_divide(acc + 2048, 4096), -8388608, 8388607)
        ys[n] = y
        yr = np.floor_divide(y + 8, 16)
        sat[n] = (yr > 131071) | (yr < -131072)
        out[n] = np.clip(yr, -131072, 131071)
        xh[1] = xh[0]; xh[0] = x[n]; yh[1] = yh[0]; yh[0] = y
    return out, sat, ys

def processed_sndr(bits, tone_hz):
    """Continuous CIC (+droop), SNDR500 on second half of decimated record."""
    cic, comb, scaled = cic_ref(bits)
    dro, sat, _ = droop_ref(cic)
    T = len(cic); L = T//2
    k = int(round(tone_hz*L/6400.0)); band = int(round(500*L/6400.0))
    assert abs(tone_hz*L/6400.0 - k) < 1e-9 and abs(500*L/6400.0 - band) < 1e-9
    return dict(cic=cic, dro=dro, sat=sat, comb=comb, L=L, k=k, band=band,
                cic_sndr=sndr(cic[L:].astype(float), k, band),
                dro_sndr=sndr(dro[L:].astype(float), k, band))

def cic_float(x):
    i1 = np.cumsum(x, axis=0)
    i2 = np.zeros_like(i1); i2[1:] = np.cumsum(i1[:-1], axis=0)
    i3 = np.zeros_like(i1); i3[1:] = np.cumsum(i2[:-1], axis=0)
    S = i3[126::128]; Sp = np.vstack([np.zeros((3, S.shape[1])), S])
    return (Sp[3:]-3*Sp[2:-1]+3*Sp[1:-2]-Sp[:-3])/2097152.0

def droop_float(x):
    y = np.zeros_like(x); xh = np.zeros((2, x.shape[1])); yh = np.zeros((2, x.shape[1]))
    for n in range(len(x)):
        yn = (5993*x[n]+3979*xh[0]-92*xh[1]-4491*yh[0]-1293*yh[1])/4096.0
        y[n] = yn; xh[1] = xh[0]; xh[0] = x[n]; yh[1] = yh[0]; yh[0] = yn
    return y

def processed_float_sndr(x, tone_hz):
    y = droop_float(cic_float(x)); L = len(y)//2
    k = int(round(tone_hz*L/6400.0)); band = int(round(500*L/6400.0))
    return sndr(y[L:], k, band)

# ---------------------------------------------------------------- multibit
def multibit(levels, dac_sigma, tone_hz=225.0, M=32, amp_mv=201.0):
    """Corrected multibit loop; draws/noise/dither/DAC construction and
    loop equations identical to cp002_adc.run(levels=..., dac_unit_sigma=...)
    except y_dig / y_fb / dac_err are separated and both recorded."""
    N = 65536; nb = N//2; sl = slice(0, M)
    a = [0.5*P['a1'][sl]/0.5, 0.25*P['a2'][sl]/0.25]
    b = [0.5*P['b1'][sl]/0.5, 0.25*P['b2'][sl]/0.25]
    leak = [P['leak1'][sl], P['leak2'][sl]]
    comp, hyst = P['comp_off'][sl], P['hyst'][sl]
    if tone_hz == 225.0 and amp_mv == 201.0:
        sig = C.SIGNAL0
    else:
        sig = (amp_mv/FS_MV)*np.sin(2*np.pi*tone_hz*np.arange(N)/FS)
    base = sig[:, None] + C.NOISE0[:, sl] + C.DITHER0[:, sl]
    off = (1.23*P['z_off'][sl])/FS_MV
    lvl = np.linspace(-1, 1, levels)
    if dac_sigma > 0:
        rd = np.random.default_rng(20261222)
        unit = 2.0/(levels-1)
        elem = unit*(1 + dac_sigma*rd.standard_normal((M, levels-1)))
        dac_levels = np.concatenate([-np.ones((M, 1)),
                                     -1 + np.cumsum(elem, axis=1)], axis=1)
        # cp002 construction verbatim (mean-removed; its -lvl/+lvl terms cancel)
        dac_levels = (dac_levels - dac_levels.mean(axis=1, keepdims=True)
                      - lvl[None, :] + lvl[None, :])
        dac_err = dac_levels - lvl[None, :]
    else:
        dac_err = np.zeros((M, levels))
    x = [P['x1_0'][sl].copy(), P['x2_0'][sl].copy()]
    y_fb = np.ones(M); ysign = np.ones(M)
    rec_fb = np.empty((nb, M)); rec_dig = np.empty((nb, M))
    full_fb = np.empty((N, M)); full_dig = np.empty((N, M))
    rec_err = np.empty((nb, M)); overload = np.zeros(M)
    ar = np.arange(M)
    for nn in range(N):
        u = base[nn] + off
        x = [x[0]*(1-leak[0]) + a[0]*u - b[0]*y_fb,
             x[1]*(1-leak[1]) + a[1]*x[0] - b[1]*y_fb]
        q = x[-1] + comp - hyst*ysign
        idx = np.clip(np.rint((q+1)*(levels-1)/2).astype(int), 0, levels-1)
        y_dig = lvl[idx]
        err = dac_err[ar, idx]
        y_fb = y_dig + err
        ysign = np.where(q > 0, 1.0, -1.0)
        overload += (np.abs(q) > 1.0)
        full_fb[nn] = y_fb; full_dig[nn] = y_dig
        if nn >= nb:
            rec_fb[nn-nb] = y_fb; rec_dig[nn-nb] = y_dig; rec_err[nn-nb] = err
    k = int(round(tone_hz/25.0))  # nb=32768, bin width 25 Hz
    return dict(fb_sndr=sndr(rec_fb, k, 20), dig_sndr=sndr(rec_dig, k, 20),
                dac_err=dac_err, err_seq_rms=np.sqrt((rec_err**2).mean(axis=0)),
                overload_frac=overload/N, rec_fb=rec_fb, rec_dig=rec_dig,
                fb_proc_sndr=processed_float_sndr(full_fb, tone_hz),
                dig_proc_sndr=processed_float_sndr(full_dig, tone_hz))

def main():
    t0 = time.time()
    OUT['config'] = dict(seed_draws=20261220, seed_dac=20261222,
        seed_longrecord_noise=20261221, fs_hz=FS, fs_mv=FS_MV,
        sigma_offset_mv=1.23, spec_db=85, band_hz=500,
        historical='rect FFT, 2nd half of raw bits, bins1..band excl signal',
        processed='full bits -> integer CIC -> integer droop, SNDR on 2nd half of decimated record',
        numpy=np.__version__)
    off64 = 1.23*P['z_off']; off32 = off64[:32]

    print('== CP003-01 multibit corrected model (M=32, sigma1.23mV, 201mV) ==')
    alita_mb = [  # label, levels, dac_sigma, tone, fb_med, dig_med, dig_pass
        ('15lvl ideal 225Hz', 15, 0.0, 225.0, 88.604, 88.604, 29),
        ('15lvl dac0.5% 225Hz', 15, 0.005, 225.0, 88.957, 67.202, 1),
        ('15lvl dac2% 225Hz', 15, 0.02, 225.0, 89.836, 55.277, 0),
        ('15lvl dac0.5% 50Hz', 15, 0.005, 50.0, 87.784, 60.563, 0),
    ]
    for label, levels, ds, tone, afb, adig, apass in alita_mb:
        r = multibit(levels, ds, tone_hz=tone)
        fb, dig = summ(r['fb_sndr']), summ(r['dig_sndr'])
        lsb_mv = 2*FS_MV/(levels-1)
        row = dict(label=label, levels=levels, dac_unit_sigma=ds, tone_hz=tone,
                   feedback=fb, digital=dig, feedback_processed=summ(r['fb_proc_sndr']),
                   digital_processed=summ(r['dig_proc_sndr']),
                   alita_fb_med=afb, alita_dig_med=adig, alita_dig_pass=apass,
                   match_fb=abs(fb['med']-afb) < 0.0005,
                   match_dig=abs(dig['med']-adig) < 0.0005 and dig['pass85'] == apass,
                   dac_err_rms_lsb=round(float(np.sqrt((r['dac_err']**2).mean())/ (2/(levels-1))), 4),
                   dac_err_max_lsb=round(float(np.abs(r['dac_err']).max()/(2/(levels-1))), 4),
                   err_seq_rms_mv_med=round(float(np.median(r['err_seq_rms'])*FS_MV), 4),
                   overload_frac_med=round(float(np.median(r['overload_frac'])), 5))
        OUT['multibit'].append(row)
        ROWS.append(dict(section='multibit', label=label, M=32,
                         raw_med=fb['med'], raw_pass=fb['pass85'],
                         cic_med='', cic_pass='', droop_med=dig['med'],
                         droop_pass=dig['pass85'],
                         note='raw=feedback(defective recording) droop=digital(corrected)'))
        print(f"{label:24s} fb med{fb['med']:.3f} pass{fb['pass85']}/32 | "
              f"dig med{dig['med']:.3f} pass{dig['pass85']}/32 | Alita {afb}/{adig} "
              f"match={row['match_fb'] and row['match_dig']} "
              f"dacErr rms{row['dac_err_rms_lsb']}LSB max{row['dac_err_max_lsb']}LSB "
              f"errSeqRmsMed{row['err_seq_rms_mv_med']}mV "
              f"procDig med{row['digital_processed']['med']:.3f} pass{row['digital_processed']['pass85']}/32")
    # reclassify CP002 3b variants too (same defect affected V6/V7/V9)
    for label, levels, ds in [('7lvl ideal 225Hz', 7, 0.0),
                              ('7lvl dac0.5% 225Hz', 7, 0.005),
                              ('7lvl dac2% 225Hz', 7, 0.02)]:
        r = multibit(levels, ds)
        fb, dig = summ(r['fb_sndr']), summ(r['dig_sndr'])
        OUT['multibit'].append(dict(label=label, levels=levels, dac_unit_sigma=ds,
            tone_hz=225.0, feedback=fb, digital=dig,
            feedback_processed=summ(r['fb_proc_sndr']),
            digital_processed=summ(r['dig_proc_sndr']),
            dac_err_rms_lsb=round(float(np.sqrt((r['dac_err']**2).mean())/(2/(levels-1))), 4),
            err_seq_rms_mv_med=round(float(np.median(r['err_seq_rms'])*FS_MV), 4)))
        ROWS.append(dict(section='multibit', label=label, M=32, raw_med=fb['med'],
                         raw_pass=fb['pass85'], cic_med='', cic_pass='',
                         droop_med=dig['med'], droop_pass=dig['pass85'],
                         note='raw=feedback droop=digital'))
        print(f"{label:24s} fb med{fb['med']:.3f} pass{fb['pass85']}/32 | "
              f"dig med{dig['med']:.3f} pass{dig['pass85']}/32 | "
              f"procDig med{np.median(r['dig_proc_sndr']):.3f} pass{(r['dig_proc_sndr']>=85).sum()}/32")

    print('\n== CP003-02 1-bit main configs (sigma1.23mV) ==')
    main_cfgs = [
        # label, run kwargs, tone, alita raw med, alita proc med, alita proc pass
        ('50Hz N65536 M64 201mV', dict(M=64, kbin=2, tone_hz=50.0), 50.0, 69.43, 91.01, 64),
        ('225Hz N65536 M64 201mV', dict(M=64), 225.0, 68.47, 91.10, 64),
        ('475Hz N65536 M32 201mV', dict(M=32, kbin=19, tone_hz=475.0), 475.0, 69.02, 90.95, 32),
        ('225Hz N262144 M32 201mV', dict(M=32, N=262144, kbin=36, band=80, tone_hz=225.0), 225.0, 75.36, 90.63, 32),
        ('225Hz N65536 M32 20mV', dict(M=32, amp_mv=20.0), 225.0, 49.67, 70.85, 0),
    ]
    store = {}
    for label, kw, tone, araw, aproc, apass in main_cfgs:
        M = kw['M']; off = off64 if M == 64 else off32
        r = C.run(off, full_bits=True, **kw)
        pr = processed_sndr(r['bits'], tone)
        raw, cic, dro = summ(r['sndr']), summ(pr['cic_sndr']), summ(pr['dro_sndr'])
        dc_mv = pr['dro'][pr['L']:].mean(axis=0)/131072.0*FS_MV
        row = dict(label=label, tone_hz=tone, raw_historical=raw, cic=cic, droop=dro,
                   alita_raw_med=araw, alita_proc_med=aproc, alita_proc_pass=apass,
                   match_raw=abs(raw['med']-araw) < 0.005,
                   match_proc=abs(dro['med']-aproc) < 0.005 and dro['pass85'] == apass,
                   cic_range=[int(pr['cic'].min()), int(pr['cic'].max())],
                   droop_range=[int(pr['dro'].min()), int(pr['dro'].max())],
                   droop_sat_count=int(pr['sat'].sum()),
                   dc_out_mv_med=round(float(np.median(dc_mv)), 4),
                   dc_out_mv_sd=round(float(np.std(dc_mv)), 4))
        OUT['onebit_main'].append(row); store[label] = (r, pr)
        ROWS.append(dict(section='onebit_main', label=label, M=M,
                         raw_med=raw['med'], raw_pass=raw['pass85'],
                         cic_med=cic['med'], cic_pass=cic['pass85'],
                         droop_med=dro['med'], droop_pass=dro['pass85'], note=''))
        for j in range(M):
            TRIALS.append(dict(config=label, trial=j,
                               offset_mv=round(float(off[j]), 6),
                               raw_sndr=round(float(r['sndr'][j]), 3),
                               cic_sndr=round(float(pr['cic_sndr'][j]), 3),
                               droop_sndr=round(float(pr['dro_sndr'][j]), 3),
                               dc_out_mv=round(float(dc_mv[j]), 4)))
        print(f"{label:26s} raw med{raw['med']:.3f} pass{raw['pass85']}/{M} | "
              f"CIC med{cic['med']:.3f} pass{cic['pass85']} | droop med{dro['med']:.3f} "
              f"min{dro['min']:.2f} pass{dro['pass85']}/{M} | Alita {araw}/{aproc} "
              f"match={row['match_raw'] and row['match_proc']} sat{row['droop_sat_count']}")

    # ---- estimator / leakage investigation on 225Hz M64 config ----
    print('\n== Estimator comparison (225Hz M64 bits, same bitstreams) ==')
    rB, prB = store['225Hz N65536 M64 201mV']
    bits = rB['bits']; nb = len(bits)//2; seg = bits[nb:]
    est = {}
    est['raw_hist_2ndhalf_rect'] = summ(sndr(seg, 9, 20))
    est['raw_full_rect'] = summ(sndr(bits, 18, 40))
    est['cic_2ndhalf'] = summ(prB['cic_sndr'])
    est['droop_2ndhalf'] = summ(prB['dro_sndr'])
    # windowed raw (cp002_resume method: demeaned, signal bins k+-hw,
    # noise density scaled to full band)
    def window_sndr(x, k, band, win, hw):
        w = win(len(x)); pw = np.abs(np.fft.rfft((x-x.mean(0))*w[:, None], axis=0))**2
        sb = list(range(k-hw, k+hw+1)); nbins = [i for i in range(1, band+1) if i not in sb]
        return 10*np.log10(pw[sb].sum(0)/(pw[nbins].sum(0)*band/len(nbins)))
    est['raw_2ndhalf_hann_hw2'] = summ(window_sndr(seg, 9, 20, np.hanning, 2))
    est['raw_2ndhalf_blackman_hw3'] = summ(window_sndr(seg, 9, 20, np.blackman, 3))
    # zero-pad centred sinc3 on extracted segment (cp002_resume method)
    kern = np.convolve(np.convolve(np.ones(128), np.ones(128)), np.ones(128)); kern /= kern.sum()
    pad = np.vstack([np.zeros((192, seg.shape[1])), seg, np.zeros((192, seg.shape[1]))])
    conv = np.apply_along_axis(lambda c: np.convolve(c, kern, mode='same'), 0, pad)
    est['segment_zeropad_sinc3'] = summ(sndr(conv[192+64:192+64+len(seg):128], 9, 20))
    # circular Kaiser FIR on extracted segment (cp002_extra3 method)
    from scipy.signal import firwin, fftconvolve
    FIR = firwin(8193, 550.0, fs=FS, window=('kaiser', 8.6))
    H = np.fft.rfft(FIR, n=len(seg))
    ycirc = np.fft.irfft(np.fft.rfft(seg, axis=0)*H[:, None], n=len(seg), axis=0)
    est['segment_circular_fir'] = summ(sndr(ycirc[::128], 9, 20))
    # continuous linear FIR on full stream, segment clear of both edges:
    # decimated outputs at input indices 28672..61312 step128 (L=256)
    yfull = fftconvolve(bits, FIR[:, None], mode='full', axes=0)  # idx n+4096
    idx = 28672 + 128*np.arange(256)
    est['continuous_linear_fir'] = summ(sndr(yfull[idx+4096], 9, 20))
    # truncated-then-filter vs filter-then-truncate (N262144 config):
    rD, prD = store['225Hz N262144 M32 201mV']
    trunc_bits = rD['bits'][len(rD['bits'])//2:]
    pr_trunc = processed_sndr(trunc_bits, 225.0)  # zero-state CIC on segment, 2nd half
    est['truncated_then_cic_droop_N262k'] = summ(pr_trunc['dro_sndr'])
    est['continuous_cic_droop_N262k'] = summ(prD['dro_sndr'])
    # PSD floor / boundary metrics
    pw_raw = np.abs(np.fft.rfft(seg, axis=0))**2
    inband = [i for i in range(1, 21) if i != 9]
    est['raw_inband_floor_dbc_per_bin_med'] = round(float(np.median(
        10*np.log10(pw_raw[inband].mean(0)/pw_raw[9]))), 2)
    pw_dro = np.abs(np.fft.rfft(prB['dro'][256:].astype(float), axis=0))**2
    est['droop_inband_floor_dbc_per_bin_med'] = round(float(np.median(
        10*np.log10(pw_dro[inband].mean(0)/pw_dro[9]))), 2)
    est['raw_segment_endpoint_jump_med'] = float(np.median(np.abs(seg[-1]-seg[0])))
    est['droop_segment_endpoint_jump_counts_med'] = float(np.median(
        np.abs(prB['dro'][-1].astype(float)-prB['dro'][256].astype(float))))
    est['raw_oob_floor_dbc_per_bin_med_bins1025_4096'] = round(float(np.median(
        10*np.log10(pw_raw[1025:4097].mean(0)/pw_raw[9]))), 2)
    est['raw_total_to_inband_noise_power_db_med'] = round(float(np.median(
        10*np.log10(pw_raw[1:].sum(0)/(pw_raw[inband].sum(0))))), 2)
    OUT['estimators'] = est
    for k_, v in est.items():
        print(f" {k_:38s} {v}")
        if isinstance(v, dict):
            ROWS.append(dict(section='estimator', label=k_, M=v['M'], raw_med=v['med'],
                             raw_pass=v['pass85'], cic_med='', cic_pass='',
                             droop_med='', droop_pass='', note='225Hz M64 unless N262k'))

    # ---- synthetic shaped-noise leakage check (no circuit) ----
    print('\n== Synthetic 2nd-order-shaped noise (leakage mechanism) ==')
    rng = np.random.default_rng(7); N = 65536; t = np.arange(N)
    sig = 0.5025*np.sin(2*np.pi*225*t/FS)
    synth = sig[:, None] + 0.5*np.diff(rng.standard_normal((N+2, 32)), n=2, axis=0)
    # analytic in-band noise: PSD of 0.5*diff2 white, integrate 0..500 Hz
    f = np.linspace(0, 500, 20001)
    psd = (0.25/(FS/2))*(2*np.sin(np.pi*f/FS))**4  # per Hz, one-sided
    true_sndr = 10*np.log10((0.5025**2/2)/np.trapz(psd, f))
    # float CIC (comb/16 counts scaled to FS=131072) + float droop
    sc = cic_float(synth); sd_ = droop_float(sc)
    OUT['synthetic'] = dict(true_inband_sndr_db=round(float(true_sndr), 2),
        raw_2ndhalf_rect=summ(sndr(synth[N//2:], 9, 20)),
        raw_full_rect=summ(sndr(synth, 18, 40)),
        continuous_cic_2ndhalf=summ(sndr(sc[256:], 9, 20)),
        continuous_cic_droop_2ndhalf=summ(sndr(sd_[256:], 9, 20)))
    print(json.dumps(OUT['synthetic'], indent=1))

    # ---- bounded sweeps (M=32, sigma unless stated) ----
    print('\n== Sweeps (raw historical vs CIC vs droop) ==')
    def sweep(label, off, tone=225.0, **kw):
        r = C.run(off, full_bits=True, **kw)
        pr = processed_sndr(r['bits'], tone)
        raw, cic, dro = summ(r['sndr']), summ(pr['cic_sndr']), summ(pr['dro_sndr'])
        dc = pr['dro'][pr['L']:].mean(axis=0)/131072.0*FS_MV
        row = dict(label=label, raw=raw, cic=cic, droop=dro,
                   dc_out_mv_med=round(float(np.median(dc)), 4),
                   dc_out_mv_sd=round(float(np.std(dc)), 4),
                   droop_sat_count=int(pr['sat'].sum()))
        OUT['sweeps'].append(row)
        ROWS.append(dict(section='sweep', label=label, M=raw['M'], raw_med=raw['med'],
                         raw_pass=raw['pass85'], cic_med=cic['med'], cic_pass=cic['pass85'],
                         droop_med=dro['med'], droop_pass=dro['pass85'], note=''))
        print(f"{label:38s} raw{raw['med']:7.2f}({raw['pass85']}) cic{cic['med']:7.2f}({cic['pass85']}) "
              f"droop{dro['med']:7.2f}({dro['pass85']}/{raw['M']}) min{dro['min']:.2f} DCmed{row['dc_out_mv_med']}mV")
        return row
    # frequency (50/225/475 from main store subsets for M=32 comparability)
    for label, key, tone in [('freq 50Hz M32(subset)', '50Hz N65536 M64 201mV', 50.0),
                             ('freq 225Hz M32(subset)', '225Hz N65536 M64 201mV', 225.0),
                             ('freq 475Hz M32', '475Hz N65536 M32 201mV', 475.0)]:
        r_, pr_ = store[key]
        raw, dro = summ(r_['sndr'][:32]), summ(pr_['dro_sndr'][:32])
        cic = summ(pr_['cic_sndr'][:32])
        OUT['sweeps'].append(dict(label=label, raw=raw, cic=cic, droop=dro))
        ROWS.append(dict(section='sweep', label=label, M=32, raw_med=raw['med'],
                         raw_pass=raw['pass85'], cic_med=cic['med'], cic_pass=cic['pass85'],
                         droop_med=dro['med'], droop_pass=dro['pass85'], note='subset of main'))
        print(f"{label:38s} raw{raw['med']:7.2f}({raw['pass85']}) cic{cic['med']:7.2f}({cic['pass85']}) droop{dro['med']:7.2f}({dro['pass85']}/32)")
    sweep('freq 125Hz M32', off32, tone=125.0, M=32, kbin=5, tone_hz=125.0)
    sweep('amp 100mV M32', off32, M=32, amp_mv=100.0)
    sweep('amp 320mV M32', off32, M=32, amp_mv=320.0)
    sweep('amp 360mV M32', off32, M=32, amp_mv=360.0)
    for lab, off in [('offset zero M32', 0.0), ('offset +10uV M32', 0.010),
                     ('offset +100uV M32', 0.100), ('offset +1mV M32', 1.0),
                     ('offset -1mV M32', -1.0)]:
        sweep(lab, off, M=32)
    sweep('IC zero sigma M32', off32, M=32, ic='zero')
    sweep('IC large sigma M32', off32, M=32, ic='large')
    sweep('noise off sigma M32', off32, M=32, noise=False)
    sweep('dither off sigma M32', off32, M=32, dither=False)
    sweep('noise+dither off sigma M32', off32, M=32, noise=False, dither=False)
    sweep('record N131072 225Hz M32', off32, M=32, N=131072, kbin=18, band=40, tone_hz=225.0)
    # amplitude threshold for 85 dB from 20/100/201 points (log-linear)
    amp_pts = [(20.0, OUT['onebit_main'][4]['droop']['med'])]
    for row in OUT['sweeps']:
        if row['label'].startswith('amp 100'): amp_pts.append((100.0, row['droop']['med']))
        if row['label'].startswith('amp 320'): amp_pts.append((320.0, row['droop']['med']))
    amp_pts.append((201.0, OUT['onebit_main'][1]['droop']['med']))
    amp_pts.sort()
    OUT['amp_points'] = amp_pts
    # interpolate 85 dB crossing between bracketing points
    thr = None
    for (a1, s1), (a2, s2) in zip(amp_pts, amp_pts[1:]):
        if s1 < 85 <= s2:
            thr = a1*10**((85-s1)/(s2-s1)*np.log10(a2/a1))
    OUT['amp_85db_threshold_mv_interp'] = round(float(thr), 1) if thr else None
    print('amp points', amp_pts, '85dB threshold interp mV', OUT['amp_85db_threshold_mv_interp'])

    # ---- select RTL vectors: min/median/max droop-SNDR trials of B + edges ----
    print('\n== RTL vector selection ==')
    order = np.argsort(prB['dro_sndr'])
    sel = dict(min=int(order[0]), median=int(order[len(order)//2]), max=int(order[-1]))
    vecdir = os.path.join(HERE, 'rtl_vectors'); os.makedirs(vecdir, exist_ok=True)
    expected = {'selected_trials': sel,
                'selected_droop_sndr': {k: round(float(prB['dro_sndr'][v]), 3)
                                        for k, v in sel.items()}}
    for name, j in sel.items():
        b = (bits[:, j] > 0).astype(int)
        with open(os.path.join(vecdir, f'bits_{name}.txt'), 'w') as fh:
            fh.write('\n'.join(map(str, b)) + '\n')
        expected[f'cic_{name}'] = prB['cic'][:, j].astype(int).tolist()
        expected[f'droop_{name}'] = prB['dro'][:, j].astype(int).tolist()
        expected[f'droop_sat_{name}'] = prB['sat'][:, j].astype(int).tolist()
    edge_bits = dict(all1=np.ones(8192, int), all0=np.zeros(8192, int),
                     alt=(np.arange(8192) % 2))
    for name, b in edge_bits.items():
        with open(os.path.join(vecdir, f'bits_{name}.txt'), 'w') as fh:
            fh.write('\n'.join(map(str, b)) + '\n')
        cic_e, comb_e, scaled_e = cic_ref((2*b-1)[:, None])
        dro_e, sat_e, _ = droop_ref(cic_e)
        expected[f'cic_{name}'] = cic_e[:, 0].astype(int).tolist()
        expected[f'comb_{name}'] = comb_e[:, 0].astype(int).tolist()
        expected[f'droop_{name}'] = dro_e[:, 0].astype(int).tolist()
        expected[f'droop_sat_{name}'] = sat_e[:, 0].astype(int).tolist()
        print(f"edge {name}: cic first6 {cic_e[:6,0].tolist()} last {cic_e[-1,0]} "
              f"comb last {comb_e[-1,0]} droop last {dro_e[-1,0]} sat {int(sat_e.sum())}")
    # cascade/metrology expected: median trial, WINDOW=256, v=i=droop out
    med_dro = prB['dro'][:, sel['median']].astype(np.int64)
    expected['metrology_window'] = 256
    expected['metrology_p_sum_first256'] = int((med_dro[:256]**2).sum())
    expected['cascade_trial'] = 'median'
    with open(os.path.join(vecdir, 'expected.json'), 'w') as fh:
        json.dump(expected, fh)
    OUT['rtl_selection'] = expected['selected_trials']
    OUT['rtl_selected_sndr'] = expected['selected_droop_sndr']
    print('selected', sel, expected['selected_droop_sndr'],
          'metrology p_sum256', expected['metrology_p_sum_first256'])

    OUT['config']['runtime_s'] = round(time.time()-t0, 1)
    with open(os.path.join(HERE, 'cp003_results.json'), 'w') as fh:
        json.dump(OUT, fh, indent=1)
    with open(os.path.join(HERE, 'cp003_tables.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(ROWS[0].keys())); w.writeheader()
        for r_ in ROWS: w.writerow(r_)
    with open(os.path.join(HERE, 'cp003_per_trial.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(TRIALS[0].keys())); w.writeheader()
        for r_ in TRIALS: w.writerow(r_)
    print(f"\nwrote cp003_results.json cp003_tables.csv cp003_per_trial.csv "
          f"rtl_vectors/ runtime {OUT['config']['runtime_s']}s")

if __name__ == '__main__':
    main()
