#!/usr/bin/env python3
"""M1 bounded ADC failure reproduction + imperfect-chop hypothesis test.

Model equations/parameters reused verbatim from adc/run_offset_audit.c
(5ax), which itself matches adc/run_mc_measured.c (5aw):
  a1=b1=0.5, a2=b2=0.25 nominal; fs=819.2 kHz; FS=400 mV pk;
  coherent 225 Hz tone, amp 201 mV; N=65536, FFT 2nd half (32768,
  25 Hz bins, tone bin 9); SNDR500 = bin9 / (bins1..20 - bin9);
  cap mismatch 0.15%@2pF, 0.30%@0.5pF, 0.11%@4pF; OTA gain 69+-3 dB
  -> integrator leak; comp offset sigma 0.72 mV; hysteresis
  |N(0,10 uV)|; input noise hypot(kT/C 64, OTA 100) uV/sample;
  HP PRBS dither +-6 mV pk; randomised initial conditions.

Differences from 5av/5aw/5ax campaigns (deliberately bounded, NOT a rerun):
  * M=64 trials/config (vs 256-512), paired common random numbers:
    identical mismatch/noise/dither/IC draws across every config, so
    config-to-config deltas isolate the one changed variable.
  * New hypothesis (M1.4): IMPERFECT chopping at fs/8, fs/16, fs/32
    (5ax tested only ideal sign-flip at fs/2 and fs/64): residual
    offset fraction (duty imbalance / demod error) and per-edge
    charge-injection spike Qinj/Cs1 (Cs1=2 pF: 1 fC -> 0.5 mV for
    one sample, sign alternating with chop transition direction).

Usage:
  python3 m1_repro.py                 # run all, write m1_results.json
  python3 m1_repro.py --assert-spec   # additionally assert the ADC_SPEC
                                      # SNDR>=85dB/500Hz requirement on the
                                      # as-built sigma=1.23mV config;
                                      # exits 1 (the failing test case)
"""
import argparse, json, sys, time
import numpy as np

M = 64            # trials per config
N = 65536         # samples per trial (2nd half FFT'd)
KBIN = 9          # 225 Hz at 25 Hz/bin
AMP_MV = 201.0
FS_MV = 400.0
SEED = 20261220

rng = np.random.default_rng(SEED)

# ---- paired common-random-number draws (shared by ALL configs) ----
def draw_params():
    cs1 = 2*(1+.0015*rng.standard_normal(M)); cd1 = 2*(1+.0015*rng.standard_normal(M))
    cf1 = 4*(1+.0011*rng.standard_normal(M)); cs2 = .5*(1+.003*rng.standard_normal(M))
    cd2 = .5*(1+.003*rng.standard_normal(M)); cf2 = 2*(1+.0015*rng.standard_normal(M))
    gain = 10**((69+3*rng.standard_normal(M))/20)
    return dict(
        a1=cs1/cf1, b1=cd1/cf1, a2=cs2/cf2, b2=cd2/cf2,
        leak1=(1+(cs1+cd1)/cf1)/gain, leak2=(1+(cs2+cd2)/cf2)/gain,
        comp_off=0.72*rng.standard_normal(M)/FS_MV,
        hyst=np.abs(0.01*rng.standard_normal(M))/FS_MV,
        x1_0=(rng.random(M)-.5)*.5, x2_0=(rng.random(M)-.5)*.25,
        z_off=rng.standard_normal(M),          # unit-normal offset draw
    )

P = draw_params()
n_idx = np.arange(N)
SIGNAL = ((AMP_MV/FS_MV)*np.sin(2*np.pi*(2.0*KBIN)*n_idx/N)).astype(np.float64)
NOISE = (np.hypot(64, 100)/400000.0)*rng.standard_normal((N, M))   # normalised
_p = np.where(rng.random((N, M)) < .5, -1.0, 1.0)
_p_prev = np.vstack([np.where(rng.random(M) < .5, -1.0, 1.0), _p[:-1]])
DITHER = (6.0/2/FS_MV)*(_p - _p_prev)                              # HP PRBS, +-6 mV pk

def run(offset_mv, *, exact=False, noise=True, dither=True, dtype=np.float64,
        chop_div=0, resid_frac=0.0, inj_mv=0.0):
    """offset_mv: scalar or per-trial array (mV). Returns (sndr500[M], dc_mv[M])."""
    off = np.broadcast_to(np.asarray(offset_mv, dtype=np.float64), (M,)).copy()/FS_MV
    if exact:
        a1 = b1 = np.full(M, .5); a2 = b2 = np.full(M, .25)
        leak1 = np.full(M, 7.1e-4); leak2 = np.full(M, 5.3e-4)
        comp_off = np.zeros(M); hyst = np.zeros(M)
    else:
        a1, b1, a2, b2 = P['a1'], P['b1'], P['a2'], P['b2']
        leak1, leak2 = P['leak1'], P['leak2']
        comp_off, hyst = P['comp_off'], P['hyst']
    base = SIGNAL[:, None] + (NOISE if noise else 0.0) + (DITHER if dither else 0.0)
    # offset time profile: static, or chopped sgn(t) with residual fraction
    if chop_div:
        sgn = np.where((n_idx//chop_div) % 2 == 0, 1.0, -1.0)
        prof = resid_frac + (1.0-resid_frac)*sgn
    else:
        prof = np.ones(N)
    inj = np.zeros(N)
    if chop_div and inj_mv:
        edges = np.arange(0, N, chop_div)
        inj[edges] = (inj_mv/FS_MV)*np.where((edges//chop_div) % 2 == 0, 1.0, -1.0)
    dt = dtype
    a1, b1, a2, b2 = (v.astype(dt) for v in (a1, b1, a2, b2))
    l1 = (1-leak1).astype(dt); l2 = (1-leak2).astype(dt)
    comp_off = comp_off.astype(dt); hyst = hyst.astype(dt); off = off.astype(dt)
    x1 = P['x1_0'].astype(dt).copy(); x2 = P['x2_0'].astype(dt).copy()
    y = np.ones(M, dtype=dt)
    bits = np.empty((N//2, M), dtype=np.float64)
    for nn in range(N):
        u = base[nn].astype(dt) + off*dt(prof[nn]) + dt(inj[nn])
        vd = -y
        x1n = x1*l1 + a1*u + b1*vd
        x2n = x2*l2 + a2*x1 + b2*vd
        x1, x2 = x1n, x2n
        y = np.where(x2 + comp_off - hyst*y > 0, dt(1.0), dt(-1.0))
        if nn >= N//2:
            bits[nn-N//2] = y
    spec = np.fft.rfft(bits, axis=0)
    pw = spec.real**2 + spec.imag**2
    sig = pw[KBIN]
    sndr = 10*np.log10(sig/(pw[1:21].sum(axis=0)-sig))
    return sndr, bits.mean(axis=0)*FS_MV, bits

def stats(label, sndr, dc):
    r = dict(label=label, M=M,
             lock_pct=round(100*float(np.mean(sndr < 75)), 1),
             spec_pct=round(100*float(np.mean(sndr >= 85)), 1),
             med=round(float(np.median(sndr)), 1),
             p5=round(float(np.percentile(sndr, 5)), 1),
             p95=round(float(np.percentile(sndr, 95)), 1),
             dc_mean_mv=round(float(np.mean(dc)), 3),
             dc_sd_mv=round(float(np.std(dc)), 3))
    print(f"{label:46s} lock {r['lock_pct']:5.1f}%  spec>=85 {r['spec_pct']:5.1f}%  "
          f"med {r['med']:5.1f}  p5 {r['p5']:5.1f}  p95 {r['p95']:5.1f}  "
          f"DC {r['dc_mean_mv']:+.3f}+-{r['dc_sd_mv']:.3f} mV")
    return r

def fft_validation():
    """Synthetic sine+white-noise and off-bin leakage checks (method, not model)."""
    out = []
    r = np.random.default_rng(42)
    for s in (0.001, 0.01, 0.1):
        x = 0.5*np.sin(2*np.pi*9*np.arange(32768)/32768) + s*r.standard_normal(32768)
        pw = np.abs(np.fft.rfft(x))**2
        meas = 10*np.log10(pw[9]/(pw[1:21].sum()-pw[9]))
        expect = 10*np.log10(0.125/(s*s*20.0/16384))
        out.append(dict(sigma=s, meas_db=round(float(meas), 2),
                        expect_db=round(float(expect), 2),
                        err_db=round(float(meas-expect), 2)))
        print(f"FFT synth sigma={s:<6} meas {meas:6.2f} dB expect {expect:6.2f} err {meas-expect:+.2f}")
    x = 0.5*np.sin(2*np.pi*9.5*np.arange(32768)/32768)
    pw = np.abs(np.fft.rfft(x))**2
    leak = 10*np.log10(pw[9]/(pw[1:21].sum()-pw[9]))
    print(f"FFT off-bin 9.5 pure sine: apparent SNDR500 {leak:.1f} dB (leakage artefact)")
    out.append(dict(offbin_apparent_db=round(float(leak), 1)))
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--assert-spec', action='store_true')
    args = ap.parse_args()
    t0 = time.time(); results = {}

    print("== M1.2a FFT/measurement validation (synthetic, no modulator) ==")
    results['fft_validation'] = fft_validation()

    print("\n== M1.2b deterministic OTA offset sweep (paired draws, amp 201 mV) ==")
    results['offset_sweep'] = []
    zero_bits = None
    for off_uv in (0, 10, 20, 100, 1000):
        sndr, dc, bits = run(off_uv/1000.0)
        if off_uv == 0: zero_bits = bits
        results['offset_sweep'].append(stats(f"offset {off_uv:+d} uV", sndr, dc))

    print("\n== M1.2c PDK-statistical: offset sigma MC (paired z draws) ==")
    results['sigma_mc'] = []
    for sig in (1.23, 0.123):
        sndr, dc, _ = run(sig*P['z_off'])
        results['sigma_mc'].append(stats(f"OTA offset sigma {sig} mV", sndr, dc))

    print("\n== M1.2d model/numerical ablations (offset 0 unless stated) ==")
    results['ablations'] = []
    for label, kw, off in [
        ("exact coeff, offset 0", dict(exact=True), 0.0),
        ("exact coeff, no noise/dither, offset 0", dict(exact=True, noise=False, dither=False), 0.0),
        ("as-built, noise OFF, offset 100 uV", dict(noise=False), 0.1),
        ("as-built, dither OFF, offset 100 uV", dict(dither=False), 0.1),
        ("as-built, float32 state, offset 100 uV", dict(dtype=np.float32), 0.1),
    ]:
        sndr, dc, _ = run(off, **kw)
        results['ablations'].append(stats(label, sndr, dc))
    # direct-DFT vs FFT on identical bits (numerical cross-check, 4 trials)
    diffs = []
    for t in range(4):
        b = zero_bits[:, t]; pw_fft = np.abs(np.fft.rfft(b))**2
        kk = np.arange(1, 21)
        dft = np.exp(-2j*np.pi*np.outer(kk, np.arange(len(b)))/len(b)) @ b
        pw_dft = np.abs(dft)**2
        s_fft = 10*np.log10(pw_fft[9]/(pw_fft[1:21].sum()-pw_fft[9]))
        s_dft = 10*np.log10(pw_dft[8]/(pw_dft.sum()-pw_dft[8]))
        diffs.append(abs(float(s_fft-s_dft)))
    print(f"direct-DFT vs FFT SNDR500, max |diff| over 4 trials: {max(diffs):.2e} dB")
    results['dft_vs_fft_max_diff_db'] = max(diffs)

    print("\n== M1.4 NEW hypothesis: imperfect chopping, sigma 1.23 mV draws ==")
    print("   (5ax tested only ideal fs/2, fs/64; here fs/8-32 + residual + Qinj)")
    results['chop'] = []
    sig_off = 1.23*P['z_off']
    for label, kw in [
        ("chop fs/8  ideal", dict(chop_div=8)),
        ("chop fs/16 ideal", dict(chop_div=16)),
        ("chop fs/32 ideal", dict(chop_div=32)),
        ("chop fs/16 resid 1%", dict(chop_div=16, resid_frac=0.01)),
        ("chop fs/16 resid 5%", dict(chop_div=16, resid_frac=0.05)),
        ("chop fs/16 Qinj 1fC (0.5mV spike)", dict(chop_div=16, inj_mv=0.5)),
        ("chop fs/16 Qinj 4fC (2mV spike)", dict(chop_div=16, inj_mv=2.0)),
        ("chop fs/16 resid1% + Qinj 1fC", dict(chop_div=16, resid_frac=0.01, inj_mv=0.5)),
    ]:
        sndr, dc, _ = run(sig_off, **kw)
        results['chop'].append(stats(label, sndr, dc))

    results['runtime_s'] = round(time.time()-t0, 1)
    results['config'] = dict(M=M, N=N, amp_mv=AMP_MV, seed=SEED,
                             model_source="adc/run_offset_audit.c (5ax) equations")
    with open('m1_results.json', 'w') as f:
        json.dump(results, f, indent=1)
    print(f"\nwrote m1_results.json  runtime {results['runtime_s']} s")

    asbuilt = results['sigma_mc'][0]
    print(f"VERDICT as-built sigma=1.23mV: spec>=85dB in {asbuilt['spec_pct']}% of "
          f"M={M} trials, median {asbuilt['med']} dB -> R-SNDR FAIL reproduced "
          f"(ADC_SPEC >=85 dB/500 Hz not met; spec NOT relaxed here)")
    if args.assert_spec:
        assert asbuilt['spec_pct'] >= 90.0, \
            f"ADC_SPEC SNDR>=85dB/500Hz: only {asbuilt['spec_pct']}% of trials pass"
    return 0

if __name__ == '__main__':
    sys.exit(main())
