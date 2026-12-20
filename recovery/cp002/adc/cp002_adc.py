#!/usr/bin/env python3
"""CP002 ADC workstream A: residual reproduction (once), model audit,
Option C behavioural screening. No spec relaxation (85 dB/500 Hz stands).

Model equations/paired draws identical to recovery/m1/m1_repro.py (seed
20261220, M=64 draws; sweeps use first 32 paired trials). Chop profile:
sgn flips every chop_div samples => period 2*chop_div, f_chop=fs/(2*chop_div)
(div16 => fs/32 = 25.6 kHz, NOT fs/16 as previously labelled).
Outputs: cp002_results.json, cp002_tables.csv (this directory).
"""
import csv, json, time
import numpy as np

FS_HZ = 819200.0; FS_MV = 400.0; AMP_MV = 201.0; SEED = 20261220
OUT = {}
ROWS = []  # csv rows: section,label,M,lock75_pct,spec85_pct,med,p5,p95,dc_sd,amp_err_pct,max_state

rng = np.random.default_rng(SEED)
M64 = 64
def draw_params():
    cs1 = 2*(1+.0015*rng.standard_normal(M64)); cd1 = 2*(1+.0015*rng.standard_normal(M64))
    cf1 = 4*(1+.0011*rng.standard_normal(M64)); cs2 = .5*(1+.003*rng.standard_normal(M64))
    cd2 = .5*(1+.003*rng.standard_normal(M64)); cf2 = 2*(1+.0015*rng.standard_normal(M64))
    gain = 10**((69+3*rng.standard_normal(M64))/20)
    return dict(a1=cs1/cf1, b1=cd1/cf1, a2=cs2/cf2, b2=cd2/cf2,
        leak1=(1+(cs1+cd1)/cf1)/gain, leak2=(1+(cs2+cd2)/cf2)/gain,
        comp_off=0.72*rng.standard_normal(M64)/FS_MV,
        hyst=np.abs(0.01*rng.standard_normal(M64))/FS_MV,
        x1_0=(rng.random(M64)-.5)*.5, x2_0=(rng.random(M64)-.5)*.25,
        z_off=rng.standard_normal(M64))
P = draw_params()
N0 = 65536
n0 = np.arange(N0)
SIGNAL0 = ((AMP_MV/FS_MV)*np.sin(2*np.pi*18*n0/N0)).astype(np.float64)  # 225 Hz
NOISE0 = (np.hypot(64, 100)/400000.0)*rng.standard_normal((N0, M64))
_p = np.where(rng.random((N0, M64)) < .5, -1.0, 1.0)
_p_prev = np.vstack([np.where(rng.random(M64) < .5, -1.0, 1.0), _p[:-1]])
DITHER0 = (6.0/2/FS_MV)*(_p - _p_prev)

def sndr_of(bits, kbin, band):
    pw = np.abs(np.fft.rfft(bits, axis=0))**2
    sig = pw[kbin]
    return 10*np.log10(sig/(pw[1:band+1].sum(axis=0)-sig)), pw

def run(offset_mv, M=32, N=N0, kbin=9, band=20, amp_mv=AMP_MV, tone_hz=None,
        chop_div=0, resid_frac=0.0, coeffs=(0.5, 0.25), bcoeffs=(0.5, 0.25),
        resonator_g=0.0, levels=2, dac_unit_sigma=0.0, dac_seed=20261222,
        dtype=np.float64, ic='random', exact=False, noise=True, dither=True,
        capture_states=0, full_bits=False, fs_hz=FS_HZ):
    """Generalised CIFB loop; defaults = baseline 2nd-order 1-bit.
    coeffs/bcoeffs per stage (len 2 or 3); stage i input = prev state
    (stage1 input u). Quantizer levels: 2 => +-1; L>2 => linspace(-1,1,L).
    DAC static INL from unit-element mismatch (no DEM) if dac_unit_sigma>0."""
    stages = len(coeffs)
    sl = slice(0, M)
    if exact:
        ratios_a = [np.ones(M)]*stages; ratios_b = [np.ones(M)]*stages
        leak = [np.full(M, 7.1e-4), np.full(M, 5.3e-4), np.full(M, 5.3e-4)][:stages]
        comp_off = np.zeros(M); hyst = np.zeros(M)
    else:
        ratios_a = [P['a1'][sl]/0.5, P['a2'][sl]/0.25, P['a2'][sl]/0.25][:stages]
        ratios_b = [P['b1'][sl]/0.5, P['b2'][sl]/0.25, P['b2'][sl]/0.25][:stages]
        leak = [P['leak1'][sl], P['leak2'][sl], P['leak2'][sl]][:stages]
        comp_off = P['comp_off'][sl]; hyst = P['hyst'][sl]
    a = [coeffs[i]*ratios_a[i] for i in range(stages)]
    b = [bcoeffs[i]*ratios_b[i] for i in range(stages)]
    if N == N0 and amp_mv == AMP_MV and tone_hz is None and fs_hz == FS_HZ:
        sig = SIGNAL0
    else:
        f = tone_hz if tone_hz is not None else kbin*fs_hz/(N//2)
        sig = (amp_mv/FS_MV)*np.sin(2*np.pi*f*np.arange(N)/fs_hz)
    if N == N0:
        nz, di = NOISE0[:, sl], DITHER0[:, sl]
    else:
        r = np.random.default_rng(SEED+1)
        nz = (np.hypot(64, 100)/400000.0)*r.standard_normal((N, M))
        pp = np.where(r.random((N, M)) < .5, -1.0, 1.0)
        pp_prev = np.vstack([np.where(r.random(M) < .5, -1.0, 1.0), pp[:-1]])
        di = (6.0/2/FS_MV)*(pp-pp_prev)
    base = sig[:, None] + (nz if noise else 0.0) + (di if dither else 0.0)
    off = np.broadcast_to(np.asarray(offset_mv, dtype=np.float64), (M,)).copy()/FS_MV
    if chop_div:
        sgn = np.where((np.arange(N)//chop_div) % 2 == 0, 1.0, -1.0)
        prof = resid_frac + (1.0-resid_frac)*sgn
    else:
        prof = np.ones(N)
    # DAC INL per level per trial (unit elements, cumulative, mean-removed)
    if levels > 2 and dac_unit_sigma > 0:
        rd = np.random.default_rng(dac_seed)
        unit = 2.0/(levels-1)
        elem = unit*(1+dac_unit_sigma*rd.standard_normal((M, levels-1)))
        dac_levels = np.concatenate([-np.ones((M, 1)),
                                     -1+np.cumsum(elem, axis=1)], axis=1)
        dac_levels = dac_levels - dac_levels.mean(axis=1, keepdims=True) \
                     - np.linspace(-1, 1, levels)[None, :] \
                     + np.linspace(-1, 1, levels)[None, :]  # keep endpoints nominal-ish
        dac_err = dac_levels - np.linspace(-1, 1, levels)[None, :]
    else:
        dac_err = np.zeros((M, levels))
    dt = dtype
    a = [v.astype(dt) for v in a]; b = [v.astype(dt) for v in b]
    lfac = [(1-leak[i]).astype(dt) for i in range(stages)]
    comp_off = comp_off.astype(dt); hyst = hyst.astype(dt); off = off.astype(dt)
    dac_err = dac_err.astype(dt)
    if ic == 'zero':
        x = [np.zeros(M, dtype=dt) for _ in range(stages)]
    elif ic == 'large':
        x = [np.full(M, 0.9, dtype=dt), np.full(M, -0.45, dtype=dt),
             np.full(M, 0.3, dtype=dt)][:stages]
    else:
        x = [P['x1_0'][sl].astype(dt).copy(), P['x2_0'][sl].astype(dt).copy(),
             (P['x2_0'][sl]*0.5).astype(dt).copy()][:stages]
    y = np.ones(M, dtype=dt); ysign = np.ones(M, dtype=dt)
    nb = N//2
    bits = np.empty((N if full_bits else nb, M), dtype=np.float64)
    states = np.empty((nb, capture_states, stages), dtype=np.float32) if capture_states else None
    max_state = np.zeros(M); overload = np.zeros(M)
    lvl_vals = np.linspace(-1, 1, levels).astype(dt)
    for nn in range(N):
        u = base[nn].astype(dt) + off*dt(prof[nn])
        xn = []
        for i in range(stages):
            inp = u if i == 0 else x[i-1]
            v = x[i]*lfac[i] + a[i]*inp - b[i]*y
            if i == 0 and resonator_g:
                v = v - dt(resonator_g)*x[1]
            xn.append(v)
        x = xn
        q = x[-1] + comp_off - hyst*ysign
        if levels == 2:
            y = np.where(q > 0, dt(1.0), dt(-1.0)); ysign = y
        else:
            idx = np.clip(np.rint((q+1)*(levels-1)/2).astype(int), 0, levels-1)
            y = lvl_vals[idx] + dac_err[np.arange(M), idx]
            ysign = np.where(q > 0, dt(1.0), dt(-1.0))
            overload += (np.abs(q) > 1.0)
        for i in range(stages):
            max_state = np.maximum(max_state, np.abs(x[i].astype(np.float64)))
        if full_bits:
            bits[nn] = y
        elif nn >= nb:
            bits[nn-nb] = y
            if capture_states:
                for i in range(stages):
                    states[nn-nb, :, i] = x[i][:capture_states]
    meas = bits[nb:] if full_bits else bits
    sndr, pw = sndr_of(meas, kbin, band)
    amp_est = 2*np.sqrt(pw[kbin])/nb*FS_MV
    return dict(sndr=sndr, dc_mv=meas.mean(axis=0)*FS_MV, bits=bits,
                amp_err_pct=(amp_est/amp_mv-1)*100, max_state=max_state,
                overload_frac=overload/N, states=states, pw=pw)

def stats(section, label, r):
    s = r['sndr']; M = len(s)
    row = dict(section=section, label=label, M=M,
        lock75_pct=round(100*float(np.mean(s < 75)), 1),
        spec85_pct=round(100*float(np.mean(s >= 85)), 1),
        med=round(float(np.median(s)), 1), p5=round(float(np.percentile(s, 5)), 1),
        p95=round(float(np.percentile(s, 95)), 1),
        dc_sd_mv=round(float(np.std(r['dc_mv'])), 3),
        amp_err_med_pct=round(float(np.median(r['amp_err_pct'])), 3),
        max_state_med=round(float(np.median(r['max_state'])), 2))
    ROWS.append(row)
    print(f"[{section}] {label:52s} M={M} low<75 {row['lock75_pct']:5.1f}% "
          f"spec>=85 {row['spec85_pct']:5.1f}% med {row['med']:6.1f} "
          f"p5 {row['p5']:6.1f} p95 {row['p95']:6.1f} DCsd {row['dc_sd_mv']:.3f}mV "
          f"ampErr {row['amp_err_med_pct']:+.3f}% maxX {row['max_state_med']:.2f}")
    return row

def main():
    t0 = time.time()
    sig_off64 = 1.23*P['z_off']; sig_off32 = sig_off64[:32]

    print("== 1. Residual table reproduction ONCE (M=64 seed20261220 sigma1.23mV chop_div16, f_chop=fs/32=25.6kHz) ==")
    given = [(0.0, 53.1, 85.9), (0.0003, 45.3, 84.3), (0.001, 40.6, 82.0),
             (0.003, 23.4, 73.9), (0.01, 6.2, 68.7)]
    resid = []
    keep = {}
    for frac, gspec, gmed in given:
        r = run(sig_off64, M=64, chop_div=16, resid_frac=frac)
        row = stats('residual', f"chop_div16 resid {frac*100:g}%", r)
        row.update(given_spec85_pct=gspec, given_med=gmed,
                   match=(row['spec85_pct'] == gspec and row['med'] == gmed))
        resid.append(row); keep[frac] = r
        print(f"   given {gspec}%/{gmed}dB  match={row['match']}")
    OUT['residual_reproduction'] = resid

    print("\n== 2a. Diagnostics runs (M=64): zero / +10uV / sigma / ideal-chop(from above) ==")
    diag_runs = {}
    for label, off, kw in [('zero offset', 0.0, {}), ('+10uV', 0.010, {}),
                           ('sigma1.23mV', sig_off64, {})]:
        r = run(off, M=64, capture_states=16, **kw)
        stats('diag', label, r); diag_runs[label] = r
    diag_runs['ideal chop div16'] = keep[0.0]
    diag_runs['resid 0.1% chop'] = keep[0.001]

    def diagnostics(label, r):
        bits = r['bits']; s = r['sndr']; pw = r['pw']
        nonsig = [k for k in range(1, 21) if k != 9]
        spur = pw[nonsig].max(axis=0); noise_pw = pw[1:21].sum(axis=0)-pw[9]
        top3 = np.sort(pw[nonsig], axis=0)[-3:].sum(axis=0)
        ent = []
        for j in range(bits.shape[1]):
            q = pw[nonsig, j]/pw[nonsig, j].sum()
            ent.append(-(q*np.log(q+1e-300)).sum()/np.log(len(nonsig)))
        # residual autocorr peak (DC+sine removed), lag 2..2048
        t = np.arange(bits.shape[0])
        basis = np.vstack([np.ones_like(t, float),
                           np.sin(2*np.pi*9*t/len(t)), np.cos(2*np.pi*9*t/len(t))]).T
        coef, *_ = np.linalg.lstsq(basis, bits, rcond=None)
        resid_b = bits - basis@coef
        ac_peak, ac_lag, uniq128, uniq1024 = [], [], [], []
        for j in range(bits.shape[1]):
            f = np.fft.rfft(resid_b[:, j], 65536)
            ac = np.fft.irfft(f*np.conj(f))[:2049]; ac /= ac[0]
            lag = 2+int(np.argmax(np.abs(ac[2:])))
            ac_peak.append(abs(ac[lag])); ac_lag.append(lag)
            bb = (bits[:, j] > 0).astype(np.uint8)
            for L, acc in ((128, uniq128), (1024, uniq1024)):
                blocks = bb[:len(bb)//L*L].reshape(-1, L)
                acc.append(len(np.unique(blocks, axis=0))/len(blocks))
        out = dict(label=label)
        for cls, mask in [('low<75', s < 75), ('mid75-85', (s >= 75) & (s < 85)),
                          ('pass>=85', s >= 85)]:
            if mask.sum() == 0:
                out[cls] = dict(n=0); continue
            out[cls] = dict(n=int(mask.sum()),
                med_sndr=round(float(np.median(s[mask])), 1),
                spur_dbc_med=round(float(np.median(10*np.log10(spur[mask]/pw[9][mask]))), 1),
                tone_prominence_db_med=round(float(np.median(
                    10*np.log10(spur[mask]/np.median(pw[nonsig][:, mask], axis=0)))), 1),
                top3_spur_share_med=round(float(np.median(top3[mask]/noise_pw[mask])), 3),
                spectral_entropy_med=round(float(np.median(np.array(ent)[mask])), 3),
                autocorr_peak_med=round(float(np.median(np.array(ac_peak)[mask])), 3),
                autocorr_lag_med=int(np.median(np.array(ac_lag)[mask])),
                uniq_block128_med=round(float(np.median(np.array(uniq128)[mask])), 3),
                uniq_block1024_med=round(float(np.median(np.array(uniq1024)[mask])), 3))
        if r['states'] is not None:
            st = r['states']  # nb x 16 x stages
            reps = []
            for j in range(st.shape[1]):
                keys = np.round(st[:, j, :2]/2**-10).astype(np.int64)
                reps.append(1-len(np.unique(keys, axis=0))/len(keys))
            out['state_repeat_frac_grid2^-10_first16'] = [round(float(v), 4) for v in reps]
            out['state_sndr_first16'] = [round(float(v), 1) for v in s[:16]]
        print(json.dumps(out))
        return out
    OUT['diagnostics'] = [diagnostics(k, v) for k, v in diag_runs.items()]

    print("\n== 2b. Measurement/numerical artifact checks ==")
    art = {}
    # window + first/second half + decimation on stored full-bits runs
    for label, off in [('zero', 0.0), ('+100uV', 0.100)]:
        r = run(off, M=32, full_bits=True)
        stats('artifact', f"{label} rect 2nd-half (ref)", r)
        b2 = r['bits'][32768:]; b1 = r['bits'][:32768]
        s_first, _ = sndr_of(b1, 9, 20)
        art[f'{label}_first_half'] = dict(spec85_pct=round(100*float(np.mean(s_first >= 85)), 1),
                                          med=round(float(np.median(s_first)), 1))
        for wname, w in [('hann', np.hanning(32768)), ('blackman', np.blackman(32768))]:
            pw = np.abs(np.fft.rfft(b2*w[:, None], axis=0))**2
            sigp = pw[8:11].sum(axis=0)
            noisep = pw[1:21].sum(axis=0)-sigp
            sw = 10*np.log10(sigp/noisep)
            art[f'{label}_{wname}_3bin'] = dict(
                spec85_pct=round(100*float(np.mean(sw >= 85)), 1),
                med=round(float(np.median(sw)), 1),
                med_delta_vs_rect=round(float(np.median(sw-r['sndr'][:32])), 2))
        # decimation R=128: boxcar and centred sinc3, FFT256 bin25Hz k9 band20
        box = b2.reshape(256, 128, 32).mean(axis=1)
        kern = np.convolve(np.convolve(np.ones(128), np.ones(128)), np.ones(128))
        kern = kern/kern.sum()
        sinc = np.empty((256, 32))
        pad = np.vstack([np.zeros((192, 32)), b2, np.zeros((192, 32))])
        conv = np.apply_along_axis(lambda c: np.convolve(c, kern, mode='same'), 0, pad)
        sinc = conv[192+64:192+64+32768:128]
        for dname, dec in [('boxcar128', box), ('sinc3_128_centred', sinc)]:
            sd, _ = sndr_of(dec, 9, 20)
            art[f'{label}_{dname}'] = dict(
                spec85_pct=round(100*float(np.mean(sd >= 85)), 1),
                med=round(float(np.median(sd)), 1),
                med_delta_vs_raw=round(float(np.median(sd-r['sndr'][:32])), 2))
        print(label, json.dumps({k: v for k, v in art.items() if k.startswith(label)}))
    # off-coherent tone rect vs Hann
    r = run(0.0, M=32, tone_hz=237.5)
    stats('artifact', 'zero off-coherent 237.5Hz rect', r)
    pw = np.abs(np.fft.rfft(r['bits']*np.hanning(32768)[:, None], axis=0))**2
    sigp = pw[8:11].sum(axis=0); sw = 10*np.log10(sigp/(pw[1:21].sum(axis=0)-sigp))
    art['offcoherent237.5_rect'] = dict(med=round(float(np.median(r['sndr'])), 1),
        spec85_pct=round(100*float(np.mean(r['sndr'] >= 85)), 1))
    art['offcoherent237.5_hann3bin'] = dict(med=round(float(np.median(sw)), 1),
        spec85_pct=round(100*float(np.mean(sw >= 85)), 1))
    print('off-coherent', art['offcoherent237.5_rect'], art['offcoherent237.5_hann3bin'])
    # precision
    for dtname, dt in [('float32', np.float32), ('float16state', np.float16)]:
        for label, off in [('zero', 0.0), ('+100uV', 0.100)]:
            r = run(off, M=32, dtype=dt)
            stats('artifact', f"{label} {dtname}", r)
    # record length series at 250 Hz coherent: N=32768/65536/131072/262144
    for N, kbin, band in [(32768, 5, 10), (65536, 10, 20), (131072, 20, 40), (262144, 40, 80)]:
        for label, off in [('zero', 0.0), ('+100uV', 0.100)]:
            r = run(off, M=32, N=N, kbin=kbin, band=band, tone_hz=250.0)
            stats('recordlen', f"250Hz N={N} {label}", r)
    OUT['artifacts'] = art

    print("\n== 2c. Bounded sweep: freq / amplitude / polarity / IC (M=32 paired) ==")
    for f_hz, kbin in [(50, 2), (125, 5), (225, 9), (475, 19)]:
        for label, off in [('zero', 0.0), ('sigma', sig_off32)]:
            r = run(off, M=32, kbin=kbin, tone_hz=float(f_hz))
            stats('sweep_freq', f"{f_hz}Hz {label}", r)
    for amp in [20.0, 100.0, 201.0, 320.0]:
        for label, off in [('zero', 0.0), ('sigma', sig_off32)]:
            r = run(off, M=32, amp_mv=amp)
            stats('sweep_amp', f"amp{amp:g}mV {label}", r)
    for off_uv in [10, -10, 100, -100, 1000, -1000]:
        r = run(off_uv/1000.0, M=32)
        stats('sweep_polarity', f"offset {off_uv:+d}uV", r)
    for ic in ['zero', 'random', 'large']:
        for label, off in [('zero', 0.0), ('+100uV', 0.100)]:
            r = run(off, M=32, ic=ic)
            stats('sweep_ic', f"IC={ic} {label}", r)
    # longer record at 225 Hz, sigma + zero (bimodal survival)
    for label, off in [('zero', 0.0), ('sigma', sig_off32)]:
        r = run(off, M=32, N=262144, kbin=36, band=80, tone_hz=225.0)
        stats('longrecord', f"225Hz N=262144 {label}", r)
        s = r['sndr']
        print(f"   histogram <65:{np.mean(s<65)*100:.0f}% 65-75:{np.mean((s>=65)&(s<75))*100:.0f}% "
              f"75-85:{np.mean((s>=75)&(s<85))*100:.0f}% >=85:{np.mean(s>=85)*100:.0f}%")

    print("\n== 3. Option C behavioural screening (M=32 paired; sigma unchopped + sigma chop resid0.1%) ==")
    variants = [
        ('V0 baseline 2nd a.5/.25 b.5/.25', {}),
        ('V1 coeff a.25/.5 b.25/.5', dict(coeffs=(0.25, 0.5), bcoeffs=(0.25, 0.5))),
        ('V2 coeff a.5/.125 b.5/.125', dict(coeffs=(0.5, 0.125), bcoeffs=(0.5, 0.125))),
        ('V3 resonator g=0.01 (zero~6.5kHz)', dict(resonator_g=0.01)),
        ('V3b resonator g=3e-5 (zero~350Hz)', dict(resonator_g=3e-5)),
        ('V4 3rd a.5/.25/.125 b.5/.25/.125', dict(coeffs=(0.5, 0.25, 0.125), bcoeffs=(0.5, 0.25, 0.125))),
        ('V5 3rd a.5/.5/.5 b.5/.5/.5', dict(coeffs=(0.5, 0.5, 0.5), bcoeffs=(0.5, 0.5, 0.5))),
        ('V6 multibit 3b/7lvl DAC ideal', dict(levels=7)),
        ('V7 multibit 3b DAC unitSig0.5% noDEM', dict(levels=7, dac_unit_sigma=0.005)),
        ('V8 multibit 4b/15lvl DAC unitSig0.5% noDEM', dict(levels=15, dac_unit_sigma=0.005)),
        ('V9 multibit 3b DAC unitSig2% noDEM', dict(levels=7, dac_unit_sigma=0.02)),
    ]
    for label, kw in variants:
        r = run(sig_off32, M=32, **kw); stats('optionC_sigma', label, r)
        r = run(sig_off32, M=32, chop_div=16, resid_frac=0.001, **kw)
        stats('optionC_chopresid0.1', label, r)
    # higher OSR: fs x2, same duration/bin width, same per-sample noise (optimistic, labelled)
    r = run(sig_off32, M=32, N=131072, kbin=9, band=20, tone_hz=225.0, fs_hz=2*FS_HZ)
    stats('optionC_sigma', 'V10 OSR x2 fs=1.6384MHz', r)
    r = run(sig_off32, M=32, N=131072, kbin=9, band=20, tone_hz=225.0, fs_hz=2*FS_HZ,
            chop_div=32, resid_frac=0.001)
    stats('optionC_chopresid0.1', 'V10 OSR x2 fs=1.6384MHz (chop_div32)', r)
    # zero-offset reference for best-class variants is in sweep (V0); add V4/V6 zero
    for label, kw in [variants[5], variants[7]]:
        r = run(0.0, M=32, **kw); stats('optionC_zero', label, r)

    print("\n== 3b. Overload/stability scan (M=16, zero offset, amp sweep) ==")
    for label, kw in variants + [('V10 OSR x2', dict(N=131072, fs_hz=2*FS_HZ))]:
        for amp in [201.0, 320.0, 360.0]:
            r = run(0.0, M=16, amp_mv=amp, **kw)
            row = stats('overload', f"{label} amp{amp:g}mV", r)
            row['overload_frac_med'] = round(float(np.median(r['overload_frac'])), 4)

    OUT['rows'] = ROWS
    OUT['config'] = dict(seed=SEED, fs_hz=FS_HZ, chop_div16_freq_hz=FS_HZ/32,
        sndr='bin k / (bins1..band - k), rect, 2nd half', spec_db=85, band_hz=500,
        runtime_s=round(time.time()-t0, 1))
    with open('cp002_results.json', 'w') as f:
        json.dump(OUT, f, indent=1)
    with open('cp002_tables.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(ROWS[0].keys()) +
                           [k for r in ROWS for k in r if k not in ROWS[0]])
        w.writeheader()
        for r in ROWS: w.writerow(r)
    print(f"\nwrote cp002_results.json cp002_tables.csv runtime {OUT['config']['runtime_s']}s")

if __name__ == '__main__':
    main()
