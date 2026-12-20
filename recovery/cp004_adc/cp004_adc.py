#!/usr/bin/env python3
"""CP004 ADC qualification campaign (behavioural screening evidence class).

Retain 1-bit 2nd-order DS ADC, provisional qualification only:
  SNDR >= 85 dB, 201 mVpk, 500 Hz BW, measurement AFTER continuous
  CIC + droop (exact integer references reused from ../cp003/adc/cp003_adc.py,
  which replicate rtl/cic_decimator.v + rtl/droop_comp.v), startup discarded
  only after continuous filtering (second half of decimated record),
  DC bin excluded from SNDR but DC offset reported separately,
  coherent tones, R-SNDR / R-EN reported separately.
  This is NOT a customer/regulatory specification.

Modulator equations / baseline parameter distributions replicate
cp002_adc.py (cap mismatch, OTA gain 69+/-3 dB leak, comparator offset
sigma 0.72 mV, hysteresis, input white noise hypot(64,100)=118.7 uV/sample,
HP-shaped PRBS dither +/-6 mV peak input-referred, OTA offset sigma
1.23 mV).  CP004 adds bounded behavioural impairment terms (see simulate()
kwargs); every non-baseline term is a labelled sensitivity proxy, not a
transistor-level result.  No chopping, no multibit.

Outputs in this directory: cp004_results.json, cp004_tables.csv,
cp004_per_trial_mc.csv.  Run:  python3 cp004_adc.py
"""
import csv, json, math, os, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'cp003', 'adc'))
import numpy as np
from scipy import stats as _st
import cp003_adc as C3          # exact CIC/droop integer references (CP003)
C = C3.C                        # cp002_adc (paired draws, for validation only)

FS = 819200.0; FS_MV = 400.0; N0 = 65536
BASE_NOISE_UV = float(np.hypot(64.0, 100.0))   # 118.7 uV/sample, CP002/003
OUT = {'config': {}, 'validation': {}, 'mc_reference': [], 'sweeps': [],
       'corners': [], 'idle_zero': [], 'overload_recovery': [],
       'three_channel': [], 'derived': {}}
ROWS = []; TRIALS = []

# ------------------------------------------------------------------ metrics
def metrics(dro_counts, tone_hz, amp_mv):
    """FFT metrics on 2nd half of decimated (6.4 kHz) record.
    dro counts: 131072 counts = 400 mV.  Coherent tone, bins 1..20
    (25 Hz/bin, L=256 for N=65536), DC excluded."""
    Ltot = len(dro_counts); L = Ltot // 2
    x = dro_counts[L:].astype(float) / 131072.0 * FS_MV   # mV
    k = int(round(tone_hz * L / 6400.0)); band = int(round(500 * L / 6400.0))
    assert abs(tone_hz * L / 6400.0 - k) < 1e-9, (tone_hz, L)
    pw = np.abs(np.fft.rfft(x, axis=0)) ** 2
    harm = [h * k for h in range(2, band // max(k, 1) + 1) if h * k <= band] if k > 0 else []
    nonsig = [i for i in range(1, band + 1) if i != k]
    nonharm = [i for i in nonsig if i not in harm]
    sig_pw = pw[k] if k > 0 else np.zeros(x.shape[1])
    nd_pw = pw[nonsig].sum(axis=0)              # noise+distortion in band
    n_pw = pw[nonharm].sum(axis=0)              # noise only (excl harmonics)
    h_pw = pw[harm].sum(axis=0) if harm else np.zeros(x.shape[1])
    # mean-square (mV^2) of a bin set = 2*sum|X|^2/L^2 (real signal)
    def rms_uv(p): return np.sqrt(2.0 * p) / L * 1000.0
    with np.errstate(divide='ignore', invalid='ignore'):
        sndr = 10 * np.log10(sig_pw / nd_pw)
        snr = 10 * np.log10(sig_pw / n_pw)
        thd = 10 * np.log10(h_pw / sig_pw) if harm else np.full(x.shape[1], np.nan)
    amp_est = 2 * np.sqrt(sig_pw) / L if k > 0 else np.zeros(x.shape[1])
    spur_pw = pw[nonharm].max(axis=0) if nonharm else np.zeros(x.shape[1])
    return dict(sndr=sndr, snr=snr, thd_db=thd, amp_est_mv=amp_est,
                amp_err_pct=(amp_est / amp_mv - 1) * 100 if amp_mv else np.full(x.shape[1], np.nan),
                dc_mv=x.mean(axis=0), noise_rms_uv=rms_uv(n_pw),
                nd_rms_uv=rms_uv(nd_pw),
                spur_dbc=10 * np.log10(spur_pw / sig_pw) if k > 0 else np.full(x.shape[1], np.nan),
                spur_dbfs=20 * np.log10(rms_uv(spur_pw) * np.sqrt(2) / 1000.0 / FS_MV),
                L=L, k=k, band=band)

def ci_pass(npass, n):
    """Clopper-Pearson (two-sided 95% and one-sided 95% lower) + Wilson."""
    if n == 0: return {}
    lo2 = 0.0 if npass == 0 else float(_st.beta.ppf(0.025, npass, n - npass + 1))
    hi2 = 1.0 if npass == n else float(_st.beta.ppf(0.975, npass + 1, n - npass))
    lo1 = 0.0 if npass == 0 else float(_st.beta.ppf(0.05, npass, n - npass + 1))
    p = npass / n; z = 1.959964
    den = 1 + z * z / n; cen = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return dict(cp95_lo=round(lo2, 4), cp95_hi=round(hi2, 4),
                cp95_onesided_lo=round(lo1, 4),
                wilson95_lo=round(max(0.0, cen - half), 4),
                wilson95_hi=round(min(1.0, cen + half), 4))

def summ(a):
    a = np.asarray(a, dtype=float); a = a[np.isfinite(a)]
    if len(a) == 0: return dict(M=0)
    return dict(M=int(len(a)), med=round(float(np.median(a)), 3),
                mean=round(float(np.mean(a)), 3), sd=round(float(np.std(a)), 3),
                min=round(float(a.min()), 3), p5=round(float(np.percentile(a, 5)), 3),
                p95=round(float(np.percentile(a, 95)), 3), max=round(float(a.max()), 3))

def sndr_summ(s):
    s = np.asarray(s, dtype=float); d = summ(s)
    npass = int((s >= 85).sum())
    d.update(pass85=npass, pass85_pct=round(100 * npass / len(s), 2),
             enob_med=round(float((np.median(s) - 1.76) / 6.02), 2))
    d.update(ci_pass(npass, len(s)))
    return d

# ---------------------------------------------------------------- simulator
def simulate(M=32, seed=20261224, tone_hz=225.0, amp_mv=201.0, N=N0,
             phase_rad=0.0, signal_mv=None,
             offset_sigma_mv=1.23, offset_fixed_mv=None,
             white_noise_uv=BASE_NOISE_UV, flicker_rms_uv=0.0,
             dither=True, dither_scale=1.0,
             cap_mismatch_scale=1.0, coeff_sys_pct=0.0,
             ota_gain_db=None, ota_gain_sd_db=3.0, settle_eps=0.0,
             slew_v_per_us=None,
             comp_offset_sigma_mv=0.72, comp_noise_mv=0.0,
             eld_alpha=0.0, metastable_prob=0.0,
             charge_inj_uv=0.0, charge_inj_sigdep_pct=0.0,
             feedthrough_uv=0.0, feedthrough_hz=6400.0,
             ref_noise_uv=0.0, ref_gain_err_pct=0.0, ref_offset_mv=0.0,
             jitter_ns=0.0, ic='random', group_common=0):
    """Vectorised-over-trials 2nd-order 1-bit CIFB loop (cp002 equations:
    stage-2 input is the OLD stage-1 state).  Returns bits + diagnostics.
    group_common=G: reference noise/gain shared within groups of G trials
    (3-channel shared bandgap).  All rng draws are consumed in fixed order
    so configs sharing a seed are paired (common random numbers)."""
    rng = np.random.default_rng(seed)
    ms = cap_mismatch_scale
    cs1 = 2 * (1 + .0015 * ms * rng.standard_normal(M)); cd1 = 2 * (1 + .0015 * ms * rng.standard_normal(M))
    cf1 = 4 * (1 + .0011 * ms * rng.standard_normal(M)); cs2 = .5 * (1 + .003 * ms * rng.standard_normal(M))
    cd2 = .5 * (1 + .003 * ms * rng.standard_normal(M)); cf2 = 2 * (1 + .0015 * ms * rng.standard_normal(M))
    gain_db = (69.0 if ota_gain_db is None else ota_gain_db) + ota_gain_sd_db * rng.standard_normal(M)
    gain = 10 ** (gain_db / 20)
    sysf = 1 + coeff_sys_pct / 100.0
    a1 = (cs1 / cf1) * sysf; b1 = cd1 / cf1; a2 = (cs2 / cf2) * sysf; b2 = cd2 / cf2
    leak1 = (1 + (cs1 + cd1) / cf1) / gain; leak2 = (1 + (cs2 + cd2) / cf2) / gain
    comp_off = comp_offset_sigma_mv * rng.standard_normal(M) / FS_MV
    hyst = np.abs(0.01 * rng.standard_normal(M)) / FS_MV
    x1_0 = (rng.random(M) - .5) * .5; x2_0 = (rng.random(M) - .5) * .25
    z_off = rng.standard_normal(M)
    off_mv = (np.full(M, float(offset_fixed_mv)) if offset_fixed_mv is not None
              else offset_sigma_mv * z_off)
    white = rng.standard_normal((N, M))
    p = np.where(rng.random((N, M)) < .5, -1.0, 1.0)
    p_prev0 = np.where(rng.random(M) < .5, -1.0, 1.0)
    flick_w = rng.standard_normal((N, M))
    ref_w = rng.standard_normal((N, M))
    comp_w = rng.standard_normal((N, M))
    jit_w = rng.standard_normal((N, M))
    meta_u = rng.random((N, M))
    if group_common and M % group_common == 0:
        g = M // group_common
        ref_w = np.repeat(ref_w[:, :g], group_common, axis=1)
    # signal (mV -> normalised by FS_MV)
    n = np.arange(N)
    if signal_mv is None:
        if np.ndim(amp_mv) or np.ndim(phase_rad):   # per-trial amp/phase (3ch)
            sig_mv = (np.asarray(amp_mv, dtype=float)[None, :] *
                      np.sin(2 * np.pi * tone_hz * n[:, None] / FS + np.asarray(phase_rad, dtype=float)[None, :]))
        else:
            sig_mv = amp_mv * np.sin(2 * np.pi * tone_hz * n / FS + phase_rad)
    else:
        sig_mv = np.asarray(signal_mv, dtype=float)
    sig = sig_mv / FS_MV
    if sig.ndim == 1: sig = sig[:, None] * np.ones((1, M))
    base = sig + off_mv[None, :] / FS_MV
    base = base + (white_noise_uv / 1000.0 / FS_MV) * white
    if dither:
        p_prev = np.vstack([p_prev0[None, :], p[:-1]])
        base = base + dither_scale * (6.0 / 2 / FS_MV) * (p - p_prev)
    if flicker_rms_uv:
        F = np.fft.rfft(flick_w, axis=0)
        f = np.fft.rfftfreq(N, 1 / FS); f[0] = f[1]
        F = F / np.sqrt(f)[:, None]; F[0] = 0
        fl = np.fft.irfft(F, N, axis=0)
        fl = fl / fl.std(axis=0, keepdims=True)
        base = base + (flicker_rms_uv / 1000.0 / FS_MV) * fl
    if feedthrough_uv:
        base = base + (feedthrough_uv / 1000.0 / FS_MV) * np.sin(2 * np.pi * feedthrough_hz * n / FS)[:, None]
    if charge_inj_uv or charge_inj_sigdep_pct:
        base = base + charge_inj_uv / 1000.0 / FS_MV + (charge_inj_sigdep_pct / 100.0) * sig
    if jitter_ns:
        dsig = np.gradient(sig_mv, axis=0) * FS if sig_mv.ndim == 2 else np.gradient(sig_mv) * FS
        if dsig.ndim == 1: dsig = dsig[:, None]
        base = base + (dsig / FS_MV) * (jitter_ns * 1e-9) * jit_w
    ref_noise = (ref_noise_uv / 1000.0 / FS_MV) * ref_w if ref_noise_uv else None
    comp_noise = (comp_noise_mv / FS_MV) * comp_w if comp_noise_mv else None
    ref_gain = 1 + ref_gain_err_pct / 100.0
    inj = charge_inj_uv / 1000.0 / FS_MV     # also as integrator injection proxy? no: input only
    slew_cap = None if slew_v_per_us is None else slew_v_per_us * 0.49 * 1000.0 / FS_MV
    if ic == 'zero': x1 = np.zeros(M); x2 = np.zeros(M)
    elif ic == 'large': x1 = np.full(M, 0.9); x2 = np.full(M, -0.45)
    else: x1 = x1_0.copy(); x2 = x2_0.copy()
    y = np.ones(M); y_prev = np.ones(M)
    bits = np.empty((N, M)); max_state = np.zeros(M); overload = np.zeros(M)
    one_m_eps = 1.0 - settle_eps
    for nn in range(N):
        y_fb = y * ref_gain + ref_offset_mv / FS_MV
        if ref_noise is not None: y_fb = y_fb + ref_noise[nn] * y
        if eld_alpha: y_fb = (1 - eld_alpha) * y_fb + eld_alpha * y_prev
        dx1 = a1 * base[nn] - b1 * y_fb - leak1 * x1
        dx2 = a2 * x1 - b2 * y_fb - leak2 * x2
        if settle_eps: dx1 = dx1 * one_m_eps; dx2 = dx2 * one_m_eps
        if slew_cap is not None:
            dx1 = np.clip(dx1, -slew_cap, slew_cap); dx2 = np.clip(dx2, -slew_cap, slew_cap)
        x1 = x1 + dx1; x2 = x2 + dx2
        q = x2 + comp_off - hyst * y
        if comp_noise is not None: q = q + comp_noise[nn]
        y_prev = y
        y = np.where(q > 0, 1.0, -1.0)
        if metastable_prob:
            flip = (np.abs(q) < 0.01) & (meta_u[nn] < metastable_prob)
            y = np.where(flip, -y, y)
        bits[nn] = y
        max_state = np.maximum(max_state, np.maximum(np.abs(x1), np.abs(x2)))
        overload += (np.abs(x2) > 1.0)
    return dict(bits=bits, offset_mv=off_mv, max_state=max_state,
                overload_frac=overload / N)

def compute_row(label, section, tone_hz=225.0, amp_mv=201.0, **kw):
    r = simulate(tone_hz=tone_hz, amp_mv=amp_mv, **kw)
    pr = C3.processed_sndr(r['bits'], tone_hz)
    m = metrics(pr['dro'], tone_hz, amp_mv if np.isscalar(amp_mv) else 201.0)
    row = dict(section=section, label=label, tone_hz=tone_hz,
               amp_mv=amp_mv if np.isscalar(amp_mv) else 'per-trial',
               sndr=sndr_summ(m['sndr']), snr=summ(m['snr']), thd_db=summ(m['thd_db']),
               amp_err_pct=summ(m['amp_err_pct']), dc_mv=summ(m['dc_mv']),
               noise_rms_uv=summ(m['noise_rms_uv']), nd_rms_uv=summ(m['nd_rms_uv']),
               spur_dbc=summ(m['spur_dbc']),
               cic_sndr=sndr_summ(pr['cic_sndr']),
               droop_sat_count=int(pr['sat'].sum()),
               max_state=summ(r['max_state']), overload_frac=summ(r['overload_frac']))
    row['_csv'] = dict(section=section, label=label, tone_hz=tone_hz,
                     amp_mv=row['amp_mv'], M=row['sndr']['M'],
                     sndr_med=row['sndr']['med'], sndr_min=row['sndr']['min'],
                     sndr_p5=row['sndr']['p5'], pass85=row['sndr']['pass85'],
                     pass85_pct=row['sndr']['pass85_pct'],
                     cp95_lo=row['sndr'].get('cp95_lo', ''),
                     snr_med=row['snr'].get('med', ''), thd_med=row['thd_db'].get('med', ''),
                     amp_err_med_pct=row['amp_err_pct'].get('med', ''),
                     dc_med_mv=row['dc_mv'].get('med', ''), dc_sd_mv=row['dc_mv'].get('sd', ''),
                     noise_rms_uv_med=row['noise_rms_uv'].get('med', ''),
                     spur_dbc_med=row['spur_dbc'].get('med', ''),
                     droop_sat=row['droop_sat_count'],
                     max_state_med=row['max_state'].get('med', ''))
    return row

def register(row):
    ROWS.append(row.pop('_csv'))
    print(f"[{row['section']}] {row['label']:46s} {row['tone_hz']:g}Hz {row['amp_mv']}mV "
          f"SNDR med{row['sndr']['med']:7.2f} min{row['sndr']['min']:7.2f} "
          f"pass{row['sndr']['pass85']}/{row['sndr']['M']} SNRmed{row['snr'].get('med', float('nan')):.2f} "
          f"THDmed{row['thd_db'].get('med', float('nan')):.1f} ampErr{row['amp_err_pct'].get('med', float('nan')):+.3f}% "
          f"DCsd{row['dc_mv'].get('sd', float('nan')):.3f}mV noise{row['noise_rms_uv'].get('med', float('nan')):.2f}uV",
          flush=True)
    return row

def run_config(label, section, tone_hz=225.0, amp_mv=201.0, **kw):
    return register(compute_row(label, section, tone_hz, amp_mv, **kw)), None, None, None

def _task(args):
    label, section, tone, amp, kw = args
    return compute_row(label, section, tone, amp, **kw)

def run_many(tasks):
    """Deterministic parallel execution (fork pool, order preserved,
    per-config seeds unchanged => identical results to serial)."""
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as pool:
        rows = pool.map(_task, tasks)
    return [register(r) for r in rows]

def _mc_task(args):
    tone, seed = args
    r = simulate(M=64, seed=seed, tone_hz=tone, amp_mv=201.0)
    pr = C3.processed_sndr(r['bits'], tone)
    m = metrics(pr['dro'], tone, 201.0)
    return tone, seed, r['offset_mv'].tolist(), {k: np.asarray(v).tolist() for k, v in m.items()
                                                 if isinstance(v, np.ndarray)}

def main():
    t0 = time.time()
    OUT['config'] = dict(
        provisional_qual='SNDR>=85dB, 201mVpk, 500Hz BW, after continuous CIC+droop, '
                         'startup discarded after filtering (2nd half decimated), DC excluded '
                         'but reported, coherent tones, R-SNDR/R-EN separate; NOT customer/regulatory spec',
        fs_hz=FS, fs_mv=FS_MV, N=N0, decimated_rate_hz=6400, meas_L=256, bin_hz=25,
        baseline_white_noise_uv_per_sample=round(BASE_NOISE_UV, 2),
        offset_sigma_mv=1.23, comp_offset_sigma_mv=0.72,
        evidence_class='behavioural screening (transistor evidence cited, not rerun)',
        numpy=np.__version__, seeds='MC 20261224..27 (4x64); sweeps paired seed 20261224 unless stated')
    print('== Validation: CP003 reference reproduction + estimator ==')
    off64 = 1.23 * C.P['z_off']
    r = C.run(off64, M=64, full_bits=True)               # 225 Hz 201 mV CP003 main
    pr = C3.processed_sndr(r['bits'], 225.0)
    m = metrics(pr['dro'], 225.0, 201.0)
    OUT['validation']['cp003_225hz_M64'] = dict(
        droop=sndr_summ(pr['dro_sndr']), metrics_sndr=sndr_summ(m['sndr']),
        expected_med=91.102, expected_pass=64,
        match=bool(abs(np.median(pr['dro_sndr']) - 91.102) < 0.005 and (pr['dro_sndr'] >= 85).sum() == 64),
        metrics_vs_cp003_maxdiff_db=float(np.abs(m['sndr'] - pr['dro_sndr']).max()))
    print(' CP003 repro', OUT['validation']['cp003_225hz_M64'])
    # synthetic shaped-noise estimator check (CP003 method, seed 7)
    rng = np.random.default_rng(7); N = N0; t = np.arange(N)
    sig = 0.5025 * np.sin(2 * np.pi * 225 * t / FS)
    synth = sig[:, None] + 0.5 * np.diff(rng.standard_normal((N + 2, 32)), n=2, axis=0)
    f = np.linspace(0, 500, 20001)
    psd = (0.25 / (FS / 2)) * (2 * np.sin(np.pi * f / FS)) ** 4
    true_sndr = 10 * np.log10((0.5025 ** 2 / 2) / np.trapz(psd, f))
    sc = C3.cic_float(synth); sd_ = C3.droop_float(sc)
    OUT['validation']['synthetic_shaped_noise'] = dict(
        true_inband_sndr_db=round(float(true_sndr), 2),
        raw_2ndhalf_rect=sndr_summ(C3.sndr(synth[N // 2:], 9, 20)),
        continuous_cic_droop=sndr_summ(C3.sndr(sd_[256:], 9, 20)))
    print(' synthetic', OUT['validation']['synthetic_shaped_noise'])
    # analytic white-noise floor prediction at 201/20 mV
    for amp in (201.0, 20.0):
        # white per-sample noise: in-band (500Hz of fs/2) rms
        nb_uv = BASE_NOISE_UV * math.sqrt(500.0 / (FS / 2))
        pred = 20 * math.log10((amp * 1000 / math.sqrt(2)) / nb_uv)
        OUT['validation'][f'analytic_white_floor_{amp:g}mv'] = dict(
            inband_noise_uv=round(nb_uv, 3), predicted_sndr_db=round(pred, 2))
    print(' analytic', {k: v for k, v in OUT['validation'].items() if 'analytic' in k})

    print('\n== MC reference: 256 independent (4 seeds x 64) per frequency, 201 mV ==', flush=True)
    import multiprocessing as mp
    mc_tasks=[(tone,seed) for tone in (50.0,125.0,225.0,475.0)
              for seed in (20261224,20261225,20261226,20261227)]
    with mp.get_context('fork').Pool(4) as pool:
        mc_res=pool.map(_mc_task, mc_tasks)
    for tone in (50.0, 125.0, 225.0, 475.0):
        chunks=[r for r in mc_res if r[0]==tone]
        all_m=[{k: np.asarray(v) for k,v in r[3].items()} for r in chunks]
        for (_,seed,offs,m) in [(r[0],r[1],r[2],{k:np.asarray(v) for k,v in r[3].items()}) for r in chunks]:
            for j in range(64):
                TRIALS.append(dict(tone_hz=tone, seed=seed, trial=j,
                                   offset_mv=round(float(offs[j]), 4),
                                   sndr=round(float(m['sndr'][j]), 3),
                                   snr=round(float(m['snr'][j]), 3),
                                   thd_db=round(float(m['thd_db'][j]), 2) if np.isfinite(m['thd_db'][j]) else '',
                                   amp_err_pct=round(float(m['amp_err_pct'][j]), 4),
                                   dc_mv=round(float(m['dc_mv'][j]), 4),
                                   noise_rms_uv=round(float(m['noise_rms_uv'][j]), 3)))
        s = np.concatenate([x['sndr'] for x in all_m])
        agg = dict(tone_hz=tone, amp_mv=201.0, sndr=sndr_summ(s),
                   snr=summ(np.concatenate([x['snr'] for x in all_m])),
                   thd_db=summ(np.concatenate([x['thd_db'] for x in all_m])),
                   amp_err_pct=summ(np.concatenate([x['amp_err_pct'] for x in all_m])),
                   dc_mv=summ(np.concatenate([x['dc_mv'] for x in all_m])),
                   noise_rms_uv=summ(np.concatenate([x['noise_rms_uv'] for x in all_m])),
                   spur_dbc=summ(np.concatenate([x['spur_dbc'] for x in all_m])))
        OUT['mc_reference'].append(agg)
        ROWS.append(dict(section='mc256', label=f'MC256 {tone:g}Hz 201mV', tone_hz=tone,
                         amp_mv=201, M=256, sndr_med=agg['sndr']['med'],
                         sndr_min=agg['sndr']['min'], sndr_p5=agg['sndr']['p5'],
                         pass85=agg['sndr']['pass85'], pass85_pct=agg['sndr']['pass85_pct'],
                         cp95_lo=agg['sndr']['cp95_lo'], snr_med=agg['snr']['med'],
                         thd_med=agg['thd_db'].get('med', ''),
                         amp_err_med_pct=agg['amp_err_pct']['med'],
                         dc_med_mv=agg['dc_mv']['med'], dc_sd_mv=agg['dc_mv']['sd'],
                         noise_rms_uv_med=agg['noise_rms_uv']['med'],
                         spur_dbc_med=agg['spur_dbc']['med'], droop_sat='', max_state_med=''))
        print(f" MC256 {tone:g}Hz SNDR med{agg['sndr']['med']:.2f} min{agg['sndr']['min']:.2f} "
              f"p5 {agg['sndr']['p5']:.2f} pass{agg['sndr']['pass85']}/256 "
              f"CP95lo{agg['sndr']['cp95_lo']} 1side{agg['sndr']['cp95_onesided_lo']} "
              f"DCsd{agg['dc_mv']['sd']:.3f}mV ampErrMed{agg['amp_err_pct']['med']:+.4f}%", flush=True)

    print('\n== Amplitude sweep (225 Hz, M=64 paired) + low-amp at 50 Hz ==')
    amps=(5, 10, 20, 50, 80, 100, 102, 110, 120, 150, 201, 250, 320, 360, 380, 400, 440, 480, 560)
    rows=run_many([(f'amp {a}mV','amp',225.0,float(a),dict(M=64)) for a in amps]+
                  [(f'amp {a}mV 50Hz','amp',50.0,float(a),dict(M=64)) for a in (20,102)])
    OUT['sweeps'].extend(rows); amp_rows=dict(zip(amps, rows[:len(amps)]))
    # median 85 dB crossing by log-linear interpolation (descriptive only)
    pts = sorted((a, amp_rows[a]['sndr']['med']) for a in amp_rows if a <= 201)
    thr = None
    for (a1, s1), (a2, s2) in zip(pts, pts[1:]):
        if s1 < 85 <= s2: thr = a1 * 10 ** ((85 - s1) / (s2 - s1) * math.log10(a2 / a1))
    OUT['derived']['amp_85db_median_crossing_mv'] = round(float(thr), 1) if thr else None
    print(' median crossing mV (descriptive, NOT approved threshold):', thr)

    print('\n== Impairment sweeps (225 Hz 201 mV M=32 paired, unless stated) ==')
    imp = [
        ('offset zero', dict(offset_fixed_mv=0.0)),
        ('offset +3.69mV (3sigma)', dict(offset_fixed_mv=3.69)),
        ('offset -3.69mV', dict(offset_fixed_mv=-3.69)),
        ('offset sigma x3 (3.69mV)', dict(offset_sigma_mv=3.69)),
        ('white noise 60uV/sample', dict(white_noise_uv=60.0)),
        ('white noise 227uV (64+218 OTA)', dict(white_noise_uv=float(np.hypot(64, 218)))),
        ('white noise 400uV/sample', dict(white_noise_uv=400.0)),
        ('flicker 10uVrms', dict(flicker_rms_uv=10.0)),
        ('flicker 30uVrms', dict(flicker_rms_uv=30.0)),
        ('flicker 100uVrms', dict(flicker_rms_uv=100.0)),
        ('flicker 100uVrms 50Hz', dict(flicker_rms_uv=100.0, tone_hz=50.0)),
        ('dither off', dict(dither=False)),
        ('dither x2', dict(dither_scale=2.0)),
        ('OTA gain 40dB', dict(ota_gain_db=40.0, ota_gain_sd_db=0.0)),
        ('OTA gain 50dB', dict(ota_gain_db=50.0, ota_gain_sd_db=0.0)),
        ('OTA gain 60dB', dict(ota_gain_db=60.0, ota_gain_sd_db=0.0)),
        ('OTA gain 80dB', dict(ota_gain_db=80.0, ota_gain_sd_db=0.0)),
        ('settle eps 60ppm (meas bound)', dict(settle_eps=60e-6)),
        ('settle eps 0.1%', dict(settle_eps=0.001)),
        ('settle eps 1%', dict(settle_eps=0.01)),
        ('settle eps 5%', dict(settle_eps=0.05)),
        ('slew 2V/us proxy', dict(slew_v_per_us=2.0)),
        ('slew 1V/us proxy', dict(slew_v_per_us=1.0)),
        ('slew 0.75V/us proxy', dict(slew_v_per_us=0.75)),
        ('slew 0.5V/us proxy', dict(slew_v_per_us=0.5)),
        ('slew 0.2V/us proxy', dict(slew_v_per_us=0.2)),
        ('comp offset sigma 2mV', dict(comp_offset_sigma_mv=2.0)),
        ('comp offset sigma 5mV', dict(comp_offset_sigma_mv=5.0)),
        ('comp noise 0.5mVrms', dict(comp_noise_mv=0.5)),
        ('comp noise 2mVrms', dict(comp_noise_mv=2.0)),
        ('comp ELD alpha 0.1', dict(eld_alpha=0.1)),
        ('comp ELD alpha 0.25', dict(eld_alpha=0.25)),
        ('comp ELD alpha 0.5', dict(eld_alpha=0.5)),
        ('metastable p=1e-3 |q|<0.01', dict(metastable_prob=1e-3)),
        ('metastable p=1e-2 |q|<0.01', dict(metastable_prob=1e-2)),
        ('cap mismatch x3', dict(cap_mismatch_scale=3.0)),
        ('cap mismatch x10', dict(cap_mismatch_scale=10.0)),
        ('coeff sys +1% (a1,a2)', dict(coeff_sys_pct=1.0)),
        ('coeff sys -1% (a1,a2)', dict(coeff_sys_pct=-1.0)),
        ('charge inj 100uV const', dict(charge_inj_uv=100.0)),
        ('charge inj 1mV const', dict(charge_inj_uv=1000.0)),
        ('charge inj sigdep 1%', dict(charge_inj_sigdep_pct=1.0)),
        ('clk feedthrough 1mV@6.4kHz', dict(feedthrough_uv=1000.0)),
        ('pickup 100uV@50Hz (225Hz tone)', dict(feedthrough_uv=100.0, feedthrough_hz=50.0)),
        ('ref noise 50uV/sample', dict(ref_noise_uv=50.0)),
        ('ref noise 100uV/sample', dict(ref_noise_uv=100.0)),
        ('ref noise 150uV/sample', dict(ref_noise_uv=150.0)),
        ('ref noise 200uV/sample', dict(ref_noise_uv=200.0)),
        ('ref gain err +0.5%', dict(ref_gain_err_pct=0.5)),
        ('ref gain err -0.5%', dict(ref_gain_err_pct=-0.5)),
        ('ref offset 5mV', dict(ref_offset_mv=5.0)),
        ('jitter 10ns rms', dict(jitter_ns=10.0)),
        ('jitter 100ns rms', dict(jitter_ns=100.0)),
        ('jitter 1us rms (stress)', dict(jitter_ns=1000.0)),
        ('jitter 100ns 475Hz', dict(jitter_ns=100.0, tone_hz=475.0)),
        ('IC large', dict(ic='large')),
        ('IC zero', dict(ic='zero')),
    ]
    tasks=[]
    for label, kw in imp:
        kw=dict(kw); tone = kw.pop('tone_hz', 225.0)
        tasks.append((label,'impairment',tone,201.0,dict(M=32,**kw)))
    OUT['sweeps'].extend(run_many(tasks))

    print('\n== Noise-reduction verification at 20 mV (white-noise scale) ==')
    scales=(1.0, 0.5, 0.25, 0.2, 0.125, 0.0625, 0.0)
    noise_rows=run_many([(f'20mV noise x{sc}','noise20',225.0,20.0,
                          dict(M=64, white_noise_uv=BASE_NOISE_UV*sc)) for sc in scales])
    OUT['sweeps'].extend(noise_rows)
    s20 = amp_rows[20]['sndr']
    need_med = 85 - s20['med']; need_p5 = 85 - s20['p5']
    OUT['derived']['noise_reduction_20mv'] = dict(
        sndr20_med=s20['med'], sndr20_p5=s20['p5'],
        db_needed_median=round(need_med, 2), db_needed_p5=round(need_p5, 2),
        voltage_factor_median=round(10 ** (-need_med / 20), 4),
        voltage_factor_p5=round(10 ** (-need_p5 / 20), 4),
        total_white_uv_now=round(BASE_NOISE_UV, 1),
        total_white_uv_needed_median=round(BASE_NOISE_UV * 10 ** (-need_med / 20), 1),
        total_white_uv_needed_p5=round(BASE_NOISE_UV * 10 ** (-need_p5 / 20), 1),
        inband_noise_uv_needed_for_85db=round(20 * 1000 / math.sqrt(2) / 10 ** (85 / 20), 3),
        cap_area_factor_if_kTC_dominated_median=round(10 ** (need_med / 10), 1))
    # Residual (quantisation+dither+distortion) floor from noise-off run:
    # total in-band ND rms^2 = (scale*white_inband)^2 + residual^2.
    nd0 = noise_rows[-1]['nd_rms_uv']['med']; nd1 = noise_rows[0]['nd_rms_uv']['med']
    white_ib = math.sqrt(max(nd1**2 - nd0**2, 0.0))
    nd_budget = 20*1000/math.sqrt(2)/10**(85/20)   # uVrms for exactly 85dB at 20mV
    scale_med = math.sqrt(max(nd_budget**2-nd0**2,0.0))/white_ib if white_ib else None
    # p5 criterion: shift distribution so p5 = 85 (approx, shape preserved)
    OUT['derived']['noise_reduction_20mv'].update(
        residual_nd_rms_uv_noiseoff=nd0, white_inband_nd_rms_uv=round(white_ib,3),
        nd_budget_uv_for_85db_median=round(nd_budget,3),
        white_scale_needed_median_floor_aware=round(scale_med,4) if scale_med else None,
        total_white_uv_needed_median_floor_aware=round(BASE_NOISE_UV*scale_med,1) if scale_med else None,
        sndr20_noiseoff_med=noise_rows[-1]['sndr']['med'],
        note='simple dB-shift estimate ignores residual floor; floor-aware '
             'value from measured noise-off ND rms is the one to use. '
             'p5/yield criterion needs still lower noise (see x0.0625 run).')

    print('\n== Deterministic PVT proxy corners (M=32 paired; NOT PDK corners) ==')
    corners = [
        ('tt 25C 3.3V (baseline)', dict()),
        ('ss-proxy hot60C 3.0V', dict(ota_gain_db=60.0, ota_gain_sd_db=1.0, settle_eps=0.001,
                                      white_noise_uv=140.0, comp_offset_sigma_mv=1.08,
                                      offset_sigma_mv=1.60, ref_gain_err_pct=0.10, coeff_sys_pct=-0.25)),
        ('ff-proxy cold-10C 3.6V', dict(ota_gain_db=75.0, ota_gain_sd_db=1.0, settle_eps=30e-6,
                                        white_noise_uv=105.0, ref_gain_err_pct=-0.10, coeff_sys_pct=0.25)),
        ('ss-proxy cold-10C 3.0V', dict(ota_gain_db=60.0, ota_gain_sd_db=1.0, settle_eps=0.001,
                                        white_noise_uv=110.0, ref_gain_err_pct=-0.10)),
        ('ff-proxy hot60C 3.6V', dict(ota_gain_db=75.0, ota_gain_sd_db=1.0,
                                      white_noise_uv=125.0, ref_gain_err_pct=0.10)),
        ('T hot60 only (noise+refTC)', dict(white_noise_uv=BASE_NOISE_UV * math.sqrt(333 / 298),
                                            ref_gain_err_pct=0.10)),
        ('T cold-10 only (noise+refTC)', dict(white_noise_uv=BASE_NOISE_UV * math.sqrt(263 / 298),
                                              ref_gain_err_pct=-0.10)),
        ('V 3.0V proxy (gain/settle)', dict(ota_gain_db=63.0, ota_gain_sd_db=1.0, settle_eps=0.0005)),
        ('V 3.6V proxy', dict(ota_gain_db=72.0, ota_gain_sd_db=1.0, settle_eps=30e-6)),
    ]
    OUT['corners'].extend(run_many([(label,'corner',225.0,201.0,dict(M=32,**kw))
                                    for label,kw in corners]))

    print('\n== Idle tones / zero input / DC (M=32) ==')
    for label, kw in [('zero input', dict(amp_mv=0.0)),
                      ('zero input dither off', dict(amp_mv=0.0, dither=False)),
                      ('DC +10mV', dict(signal_mv=np.full(N0, 10.0), amp_mv=0.0)),
                      ('DC -10mV', dict(signal_mv=np.full(N0, -10.0), amp_mv=0.0)),
                      ('DC +100mV', dict(signal_mv=np.full(N0, 100.0), amp_mv=0.0)),
                      ('DC +1mV dither off', dict(signal_mv=np.full(N0, 1.0), amp_mv=0.0, dither=False)),
                      ('sine 5mV 225Hz', dict(amp_mv=5.0)),
                      ('sine 5mV dither off', dict(amp_mv=5.0, dither=False))]:
        amp = kw.pop('amp_mv')
        r = simulate(M=32, tone_hz=225.0, amp_mv=amp, **kw)
        pr = C3.processed_sndr(r['bits'], 225.0)
        m = metrics(pr['dro'], 225.0, amp if amp else 1.0)
        # in-band (1..500Hz) total rms excl DC, and max spur
        row = dict(label=label, dc_mv=summ(m['dc_mv']), nd_rms_uv=summ(m['nd_rms_uv']),
                   spur_dbfs=summ(m['spur_dbfs']),
                   sndr=sndr_summ(m['sndr']) if amp else None)
        OUT['idle_zero'].append(row)
        ROWS.append(dict(section='idle', label=label, tone_hz=225, amp_mv=amp, M=32,
                         sndr_med=row['sndr']['med'] if amp else '', sndr_min='',
                         sndr_p5='', pass85='', pass85_pct='', cp95_lo='', snr_med='',
                         thd_med='', amp_err_med_pct='', dc_med_mv=row['dc_mv']['med'],
                         dc_sd_mv=row['dc_mv']['sd'], noise_rms_uv_med=row['nd_rms_uv']['med'],
                         spur_dbc_med=row['spur_dbfs']['med'], droop_sat=int(pr['sat'].sum()),
                         max_state_med=round(float(np.median(r['max_state'])), 3)))
        print(f" {label:24s} DC med{row['dc_mv']['med']:+.3f} sd{row['dc_mv']['sd']:.3f}mV "
              f"inbandRMS med{row['nd_rms_uv']['med']:.2f}uV spurDBFS med{row['spur_dbfs']['med']:.1f} "
              f"max{row['spur_dbfs']['max']:.1f}" + (f" SNDRmed{row['sndr']['med']:.2f}" if amp else ''))

    print('\n== Overload recovery (M=16, custom signal) ==')
    # 40ms 201mV sine | 20ms overload | 80ms 201mV sine ; decimated 6.4kHz
    n = np.arange(114688)
    base_sig = 201 * np.sin(2 * np.pi * 50 * n / FS)
    for label, ov in [('sine 600mVpk 20ms', 600 * np.sin(2 * np.pi * 50 * n / FS)),
                      ('DC +600mV 20ms', np.full(len(n), 600.0)),
                      ('DC -600mV 20ms', np.full(len(n), -600.0))]:
        sig = base_sig.copy(); sig[32768:49152] = ov[32768:49152]
        r = simulate(M=16, tone_hz=50.0, amp_mv=201.0, N=len(n), signal_mv=sig)
        cic, comb, scaled = C3.cic_ref(r['bits']); dro, sat, _ = C3.droop_ref(cic)
        x = dro / 131072.0 * FS_MV   # mV, 6.4kHz; overload ends at sample 384
        # windowed amp estimate (128-sample = 20ms windows, coherent 50Hz)
        wins = []
        for w0 in range(256, 768, 128):
            seg = x[w0:w0 + 128]; pw = np.abs(np.fft.rfft(seg, axis=0)) ** 2
            wins.append(dict(start_sample=int(w0), t_after_overload_ms=round((w0 - 384) / 6.4, 1),
                             amp_mv_med=round(float(np.median(2 * np.sqrt(pw[1]) / 128)), 2),
                             dc_mv_med=round(float(np.median(seg.mean(axis=0))), 3),
                             max_abs_mv=round(float(np.abs(seg).max()), 1)))
        # recovery: first decimated sample after 384 where |x - ideal delayed|
        # stays < 4mV (1% FS) for 128 samples; ideal = 201 sine, delay fitted
        # by minimising error over last window over integer delays 0..8.
        ideal = 201 * np.sin(2 * np.pi * 50 * np.arange(len(x)) / 6400.0)
        best = min(range(9), key=lambda d: np.mean((x[640:768] - ideal[640 - d:768 - d, None]) ** 2))
        err = np.abs(x - np.roll(ideal, best)[:, None])
        rec = []
        for j in range(16):
            ok = np.convolve((err[:, j] < 4.0).astype(int), np.ones(128, int), 'valid') == 128
            idx = np.argmax(ok[384:]) if ok[384:].any() else -1
            rec.append(int(idx) if idx >= 0 else None)
        row = dict(label=label, delay_samples=int(best), windows=wins,
                   recovery_samples_after_overload=rec,
                   recovery_ms_med=round(float(np.median([v for v in rec if v is not None])) / 6.4, 2)
                   if any(v is not None for v in rec) else None,
                   droop_sat_count=int(sat.sum()), max_state=summ(r['max_state']))
        OUT['overload_recovery'].append(row)
        print(f" {label}: delay{best} recov_ms_med{row['recovery_ms_med']} sat{row['droop_sat_count']} "
              f"wins amp {[w['amp_mv_med'] for w in wins]}")

    print('\n== Actual 3-channel digital processing (V / I-phase / I-neutral) ==')
    for pf in (1.0, 0.8, 0.5):
        phi = math.acos(pf); Msys = 32
        amps = np.tile([201.0, 201.0, 20.0], Msys)
        phases = np.tile([0.0, -phi, -phi], Msys)
        r = simulate(M=3 * Msys, seed=20261228, tone_hz=50.0, amp_mv=amps,
                     phase_rad=phases, ref_noise_uv=50.0, group_common=3)
        pr = C3.processed_sndr(r['bits'], 50.0)
        x = pr['dro'][256:] / 131072.0 * FS_MV     # 256 samples = 40ms = 2 cycles
        V, I, In = x[:, 0::3], x[:, 1::3], x[:, 2::3]
        P_meas = (V * I).mean(axis=0); P_ideal = 201 * 201 / 2 * pf
        Vr = np.sqrt((V ** 2).mean(axis=0)); Ir = np.sqrt((I ** 2).mean(axis=0))
        m = metrics(pr['dro'], 50.0, 201.0)
        row = dict(pf=pf, Msys=Msys,
                   P_err_pct=summ((P_meas / P_ideal - 1) * 100),
                   Vrms_err_pct=summ((Vrms := Vr) / (201 / math.sqrt(2)) * 100 - 100),
                   Irms_err_pct=summ(Ir / (201 / math.sqrt(2)) * 100 - 100),
                   sndr_V=sndr_summ(m['sndr'][0::3]), sndr_I=sndr_summ(m['sndr'][1::3]),
                   sndr_Ineutral_20mv=sndr_summ(m['sndr'][2::3]),
                   dc_V_mv=summ(m['dc_mv'][0::3]), dc_I_mv=summ(m['dc_mv'][1::3]),
                   shared_ref_noise_uv=50.0, droop_sat_count=int(pr['sat'].sum()))
        OUT['three_channel'].append(row)
        print(f" PF{pf}: Perr med{row['P_err_pct']['med']:+.4f}% sd{row['P_err_pct']['sd']:.4f}% "
              f"min{row['P_err_pct']['min']:+.3f} max{row['P_err_pct']['max']:+.3f} "
              f"SNDR V{row['sndr_V']['med']:.2f} I{row['sndr_I']['med']:.2f} "
              f"Ineut(20mV){row['sndr_Ineutral_20mv']['med']:.2f} sat{row['droop_sat_count']}")

    OUT['derived']['yield_demonstration'] = dict(
        note='zero failures in n trials does not guarantee yield; '
             'n for one-sided 95% lower bound >= target with 0 failures:',
        n_for_99pct=int(math.ceil(math.log(0.05) / math.log(0.99))),
        n_for_999pct=int(math.ceil(math.log(0.05) / math.log(0.999))))
    OUT['config']['runtime_s'] = round(time.time() - t0, 1)
    with open(os.path.join(HERE, 'cp004_results.json'), 'w') as fh:
        json.dump(OUT, fh, indent=1)
    with open(os.path.join(HERE, 'cp004_tables.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(ROWS[0].keys())); w.writeheader()
        for r_ in ROWS: w.writerow(r_)
    with open(os.path.join(HERE, 'cp004_per_trial_mc.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(TRIALS[0].keys())); w.writeheader()
        for r_ in TRIALS: w.writerow(r_)
    print(f"\nwrote cp004_results.json cp004_tables.csv cp004_per_trial_mc.csv "
          f"runtime {OUT['config']['runtime_s']}s")

if __name__ == '__main__':
    main()
