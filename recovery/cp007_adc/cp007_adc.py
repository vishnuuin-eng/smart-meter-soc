#!/usr/bin/env python3
"""CP007 ADC workstream: fold W&Lx4 EXPERIMENTAL candidate qualification.

Candidate (NOT freeze): ota_fc_v3_foldWL4_exp.spice in this directory
(copy of adc/ota_fc_v3.spice, mnf1/2 eff 50/2 -> 200/8 only).
Sub-variant B: + bias_gen_foldWL4_exp.spice (NMOS ref diode/replica
scaled 10/2 -> 40/8, same L as fold, mirror ratio preserved).
Baseline: adc/ota_fc_v3.spice + adc/bias_gen.spice, read-only.

Bounded ngspice-42 sims reusing CP006 methods (cp006_spice.py fit_en /
sc_settle topology & timing; cp006_transfer.py ND budget + CP004
behavioural harness). Measured = ngspice noise spectra / OP / AC /
settling / mismatch-MC distributions. Estimated = analytic ND budget
and CP004 behavioural SNDR (M=32 paired seed 20261224). No
transistor-level SNDR FFT, no signoff/silicon claim.
Writes decks/, logs/, cp007_results.json in this directory only.
Run: python3 cp007_adc.py [noise|ac|settle|mc|sndr|all]
"""
import subprocess, os, json, math, re, sys, time, statistics
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
METER = os.path.abspath(os.path.join(HERE, '..', '..'))
ADC = os.path.join(METER, 'adc')
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
DECKS = os.path.join(HERE, 'decks'); LOGS = os.path.join(HERE, 'logs')
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
FS = 819200.0

VARIANTS = {  # name -> (ota file, ota subckt, bias file, bias subckt, ota gate um2, bias gate um2)
 'base':  (f'{ADC}/ota_fc_v3.spice', 'ota_fc_v3',
           f'{ADC}/bias_gen.spice', 'bias_gen', 2240, 20+20+160+20+20+160),
 'cand':  (f'{HERE}/ota_fc_v3_foldWL4_exp.spice', 'ota_fc_v3_foldWL4_exp',
           f'{ADC}/bias_gen.spice', 'bias_gen', 5240, 400),
 'candB': (f'{HERE}/ota_fc_v3_foldWL4_exp.spice', 'ota_fc_v3_foldWL4_exp',
           f'{HERE}/bias_gen_foldWL4_exp.spice', 'bias_gen_foldWL4_exp',
           5240, 400+600),
}

def run_deck(name, body, timeout=300, save=True):
    p = os.path.join(DECKS, name + '.spice')
    if save: open(p, 'w').write(body)
    r = subprocess.run(['ngspice', '-b', p], cwd=DECKS,
                       capture_output=True, text=True, timeout=timeout)
    log = r.stdout + r.stderr
    if save: open(os.path.join(LOGS, name + '.log'), 'w').write(log)
    if r.returncode != 0: print(f"  !! {name} rc={r.returncode}", flush=True)
    return log

def read_raw(path):
    txt = open(path).read(); head, vals = txt.split('Values:', 1)
    nv = int([l for l in head.splitlines()
              if l.startswith('No. Variables')][0].split(':')[1])
    return np.fromstring(vals, sep=' ').reshape(-1, nv + 1)[:, 1:]

def hdr(corner='typical', title='cp007', fnoicor=None, temp=None, mismatch=False):
    s = f"{title}\n.include {PDK}/design.ngspice\n"
    if fnoicor is not None: s += f".param fnoicor={fnoicor}\n"
    if mismatch: s += ".param sw_stat_mismatch=1\n"
    s += f".lib {PDK}/sm141064.ngspice {corner}\n"
    if temp is not None: s += f".options temp={temp}\n"
    return s

def circuit(variant, vdd=3.3):
    of, osub, bf, bsub, _, _ = VARIANTS[variant]
    return (f".include {bf}\n.include {of}\nVdd vdd 0 {vdd}\n"
            "Ipb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            f"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp {bsub}\n")

def prints(log, keys):
    out = {}
    for line in log.splitlines():
        s = line.strip()
        for k in keys:
            if s.startswith(k + ' ='):
                try: out[k] = float(s.split('=')[1])
                except ValueError: pass
    return out

def fit_en(f, en):  # identical method to cp006_spice.py
    ew = float(np.median(en[(f >= 8e5) & (f <= 2e6)]))
    m = (f >= 20) & (f <= 2000)
    y = np.log(np.maximum(en[m]**2 - ew**2, 1e-30)); x = np.log(f[m])
    slope, intercept = np.polyfit(x, y, 1)
    ef = float(-slope); K = float(np.exp(intercept))
    mb = (f >= 25) & (f <= 500)
    inband = float(np.sqrt(np.trapz(en[mb]**2 * f[mb], np.log(f[mb]))))
    return dict(ew_nv=ew*1e9, K=K, ef_fit=ef,
                corner_hz=float((K/ew**2)**(1/ef)),
                en_nv={str(int(v)): float(en[np.argmin(abs(f-v))]*1e9)
                       for v in (10, 50, 100, 225, 500, 1000, 10000, 100000, 1000000)},
                inband_en_uv=inband*1e6)

# ---------------- noise + OP + follower AC ----------------
def ota_noise(name, variant, corner='typical', temp=None, fnoicor=0, vdd=3.3):
    osub = VARIANTS[variant][1]
    body = hdr(corner, name, fnoicor, temp) + circuit(variant, vdd) + f"""
Vin inp 0 DC 1.65 AC 1
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn {osub}
Cl out 0 1p
.control
op
print i(vdd) v(out) v(pb_fold) v(pb_tail) v(nb_cascn) v(xota.nt) v(xota.nd1) v(xota.nd2) v(xota.na) v(xota.nb) v(xota.no)
noise v(out) Vin dec 20 10 100meg
print onoise_total inoise_total
setplot noise1
set filetype=ascii
write {DECKS}/{name}_noise.raw all
ac dec 20 10 100meg
setplot ac1
write {DECKS}/{name}_ac.raw v(out)
.endc
.end
"""
    log = run_deck(name, body)
    rows = read_raw(os.path.join(DECKS, name + '_noise.raw'))
    f, inn = rows[:, 0], rows[:, 1]
    txt = open(os.path.join(DECKS, name + '_ac.raw')).read()
    toks = []
    for line in txt.split('Values:', 1)[1].strip().splitlines():
        p = line.split()
        if len(p) == 2 and p[0].isdigit(): toks.append(p[1])
        elif len(p) == 1: toks.append(p[0])
    pts, i = [], 0
    while i < len(toks):
        fr = float(toks[i].split(',')[0]); i += 1
        a, b = toks[i].split(','); i += 1
        pts.append((fr, abs(complex(float(a), float(b)))))
    fa = np.array([p[0] for p in pts]); ga = np.array([p[1] for p in pts])
    bw = float(fa[np.argmin(abs(ga - ga[0]/np.sqrt(2)))])
    tot = prints(log, ['onoise_total', 'inoise_total', 'i(vdd)', 'v(out)',
                       'v(pb_fold)', 'v(pb_tail)', 'v(nb_cascn)', 'v(xota.nt)',
                       'v(xota.nd1)', 'v(xota.nd2)', 'v(xota.na)', 'v(xota.nb)',
                       'v(xota.no)'])
    res = fit_en(f, inn)
    res.update(variant=variant, corner=corner, temp_c=temp, fnoicor=fnoicor,
               vdd=vdd, onoise_total_uv=tot.get('onoise_total', 0)*1e6,
               idd_ua=-tot.get('i(vdd)', 0)*1e6,
               power_mw=-tot.get('i(vdd)', 0)*vdd*1e3,
               vout_v=tot.get('v(out)'),
               follower_offset_mv=(tot.get('v(out)', 1.65)-1.65)*1e3,
               pb_fold_v=tot.get('v(pb_fold)'), pb_tail_v=tot.get('v(pb_tail)'),
               nb_cascn_v=tot.get('v(nb_cascn)'), nt_v=tot.get('v(xota.nt)'),
               nd1_v=tot.get('v(xota.nd1)'), nd2_v=tot.get('v(xota.nd2)'),
               na_v=tot.get('v(xota.na)'),
               na_minus_nd1_mv=(tot.get('v(xota.na)', 0)-tot.get('v(xota.nd1)', 0))*1e3,
               follower_bw_hz=bw,
               ota_gate_area_um2=VARIANTS[variant][4],
               bias_gate_area_um2=VARIANTS[variant][5])
    res['flicker_nd_uv'] = 2.0 * res['inband_en_uv']  # (NG-1)/a1, CP006 derivation
    print(f"{name}: ew={res['ew_nv']:.2f}nV en100={res['en_nv']['100']:.0f}nV "
          f"inband={res['inband_en_uv']:.3f}uV flickND={res['flicker_nd_uv']:.3f}uV "
          f"Idd={res['idd_ua']:.1f}uA P={res['power_mw']:.4f}mW "
          f"off={res['follower_offset_mv']:+.3f}mV BW={bw/1e6:.2f}MHz "
          f"na-nd1={res['na_minus_nd1_mv']:.0f}mV", flush=True)
    return res

def noise_matrix():
    out = {}
    for v in ('base', 'cand'):
        for corner in ('typical', 'ss', 'ff'):
            for fc in (0, 1):
                n = f"{v}_{corner}_fnoicor{fc}"
                out[n] = ota_noise(n, v, corner, fnoicor=fc)
        for temp in (-40, 85, 125):
            n = f"{v}_typical_T{temp}"
            out[n] = ota_noise(n, v, 'typical', temp=temp)
        for vdd in (3.0, 3.6):
            n = f"{v}_typical_V{vdd}"
            out[n] = ota_noise(n, v, 'typical', vdd=vdd)
    for corner in ('typical', 'ss', 'ff'):
        n = f"candB_{corner}_fnoicor0"
        out[n] = ota_noise(n, 'candB', corner, fnoicor=0)
    out['candB_typical_fnoicor1'] = ota_noise('candB_typical_fnoicor1', 'candB', 'typical', fnoicor=1)
    out['candB_ss_fnoicor1'] = ota_noise('candB_ss_fnoicor1', 'candB', 'ss', fnoicor=1)
    out['candB_typical_T125'] = ota_noise('candB_typical_T125', 'candB', 'typical', temp=125)
    out['candB_typical_T-40'] = ota_noise('candB_typical_T-40', 'candB', 'typical', temp=-40)
    return out

# ---------------- L-servo AC gain/GBW/PM ----------------
def ac_check(name, variant, corner='typical', temp=None, vdd=3.3):
    osub = VARIANTS[variant][1]
    body = hdr(corner, name, temp=temp) + circuit(variant, vdd) + f"""
Va inp 0 DC 1.65 AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn 10n
Lservo out inn 100
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn {osub}
Cl out 0 1p
.control
op
print i(vdd) v(out)
ac dec 20 1k 10g
setplot ac1
set filetype=ascii
write {DECKS}/{name}_ac.raw v(out)
.endc
.end
"""
    log = run_deck(name, body)
    txt = open(os.path.join(DECKS, name + '_ac.raw')).read()
    toks = []
    for line in txt.split('Values:', 1)[1].strip().splitlines():
        p = line.split()
        if len(p) == 2 and p[0].isdigit(): toks.append(p[1])
        elif len(p) == 1: toks.append(p[0])
    pts, i = [], 0
    while i < len(toks):
        fr = float(toks[i].split(',')[0]); i += 1
        a, b = toks[i].split(','); i += 1
        pts.append((fr, complex(float(a), float(b))))
    gain0 = abs(min(pts, key=lambda r: abs(math.log10(r[0]/1e4)))[1])
    gbw = pm = None
    for a, b in zip(pts, pts[1:]):
        if a[0] < 1e5: continue
        ga, gb = abs(a[1]), abs(b[1])
        if ga >= 1.0 > gb:
            t = math.log10(ga)/(math.log10(ga)-math.log10(gb))
            gbw = 10**(math.log10(a[0]) + t*(math.log10(b[0])-math.log10(a[0])))
            ph = math.degrees(math.atan2(a[1].imag, a[1].real))
            pm = 180 + ph if ph < 0 else ph - 180
            break
    tot = prints(log, ['i(vdd)', 'v(out)'])
    res = dict(variant=variant, corner=corner, temp_c=temp, vdd=vdd,
               gain_db=20*math.log10(gain0), gbw_hz=gbw, pm_deg=pm,
               idd_ua=-tot.get('i(vdd)', 0)*1e6, vout_v=tot.get('v(out)'))
    print(f"{name}: gain={res['gain_db']:.2f}dB GBW={gbw/1e6:.2f}MHz PM={pm:.1f}deg "
          f"Idd={res['idd_ua']:.1f}uA", flush=True)
    return res

def ac_matrix():
    out = {}
    for v in ('base', 'cand', 'candB'):
        for corner in ('typical', 'ss', 'ff'):
            out[f"{v}_{corner}"] = ac_check(f"ac_{v}_{corner}", v, corner)
    for v in ('base', 'cand'):
        for temp in (-40, 125):
            out[f"{v}_typical_T{temp}"] = ac_check(f"ac_{v}_typical_T{temp}", v, 'typical', temp=temp)
        for vdd in (3.0, 3.6):
            out[f"{v}_typical_V{vdd}"] = ac_check(f"ac_{v}_typical_V{vdd}", v, 'typical', vdd=vdd)
    return out

# ---------------- settling: SC Int1 cycling + follower step ----------------
def sc_settle(name, variant, corner='typical', temp=None, vdd=3.3):
    """CP006 cycling Int1, vin alternating vcm+/-0.4 V, ideal |dx|=200 mV."""
    osub = VARIANTS[variant][1]
    T = 1/FS; ncyc = 12; dur = ncyc*T
    pwl = ['0 2.05']  # CP006 pattern: 1 ns transitions starting at cycle edge
    for k in range(1, 12):
        vin = 2.05 if k % 2 == 0 else 1.25
        prev = 1.25 if k % 2 == 0 else 2.05
        pwl.append(f"{k*T*1e9:.3f}n {prev}")
        pwl.append(f"{k*T*1e9+1:.3f}n {vin}")
    pwl.append(f"{12*T*1e9:.3f}n 1.25")  # hold last vin (CP006); a ramp here corrupts cycle 11
    body = hdr(corner, name, temp=temp) + circuit(variant, vdd) + f"""
Vcm vcm 0 1.65
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn {osub}
Cs ns nb1 2p
Cd nd nb1 2p
Cf out n1 4p
Cl out 0 1p
.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
S1 ns vin phi1 0 swmod
S2 ns vcm phi2 0 swmod
S3 nb1 vcm phi1 0 swmod
S1d nd vdac phi1 0 swmod
S2d nd vcm phi2 0 swmod
S4 nb1 n1 phi2 0 swmod
Srst out n1 rst 0 swmod
Vin vin 0 PWL({' '.join(pwl)})
Vdac vdac 0 1.65
Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 534n {T*1e9:.4f}n)
Vphi2 phi2 0 PULSE(0 3.3 610n 2n 2n 534n {T*1e9:.4f}n)
Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n {dur*2:.6g})
.ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65
.tran 0.5n {dur:.6g} 0 0.5n uic
.control
run
set filetype=ascii
write {DECKS}/{name}.raw v(out)
.endc
.end
"""
    run_deck(name, body)
    rows = read_raw(os.path.join(DECKS, name + '.raw'))
    t, outv = rows[:, 0], rows[:, 1]
    ts = np.array([n*T + 1140e-9 for n in range(ncyc)])
    vals = np.interp(ts, t, outv); dx = np.diff(vals)
    res = dict(variant=variant, corner=corner, temp_c=temp, vdd=vdd,
               dx_mv=[float(x*1e3) for x in dx[3:]],
               dx_err_uv=[float((abs(x)-0.2)*1e6) for x in dx[3:]],
               out_v=[float(x) for x in vals])
    res['dx_err_absmax_uv'] = float(max(abs(x) for x in res['dx_err_uv']))
    print(f"{name}: dx_err uV {[round(x) for x in res['dx_err_uv']]}", flush=True)
    return res

def follower_settle(name, variant, corner='typical'):
    osub = VARIANTS[variant][1]
    body = hdr(corner, name) + circuit(variant) + f"""
Va inp 0 DC 1.65 PULSE(1.65 1.75 0.2u 1n 1n 5u 10u)
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn {osub}
Cl out 0 1p
.tran 0.5n 2u
.control
run
set filetype=ascii
write {DECKS}/{name}.raw v(out)
.endc
.end
"""
    run_deck(name, body)
    rows = read_raw(os.path.join(DECKS, name + '.raw'))
    t, outv = rows[:, 0], rows[:, 1]
    final = float(np.mean(outv[-20:])); step = final - 1.65; t0 = 0.2e-6
    res = dict(variant=variant, corner=corner, final_v=final)
    for frac, nm in [(0.01, 'settle_1pct_ns'), (0.001, 'settle_0p1pct_ns'),
                     (0.0001, 'settle_100ppm_ns')]:
        idx = np.where((t > t0) & (np.abs(outv-final) <= frac*abs(step)))[0]
        # require staying in band for the rest of the record
        ok = None
        for j in idx:
            if np.all(np.abs(outv[j:]-final) <= frac*abs(step)):
                ok = float((t[j]-t0)*1e9); break
        res[nm] = ok
    print(f"{name}: final={final:.5f} 1%={res['settle_1pct_ns']} "
          f"0.1%={res['settle_0p1pct_ns']} 100ppm={res['settle_100ppm_ns']} ns", flush=True)
    return res

def settle_matrix():
    out = {'sc': {}, 'follower': {}}
    for v in ('base', 'cand', 'candB'):
        for corner in ('typical', 'ss', 'ff'):
            out['sc'][f"{v}_{corner}"] = sc_settle(f"sc_{v}_{corner}", v, corner)
            out['follower'][f"{v}_{corner}"] = follower_settle(f"fol_{v}_{corner}", v, corner)
    for v in ('base', 'cand'):
        out['sc'][f"{v}_typical_T125"] = sc_settle(f"sc_{v}_typical_T125", v, 'typical', temp=125)
        out['sc'][f"{v}_typical_T-40"] = sc_settle(f"sc_{v}_typical_T-40", v, 'typical', temp=-40)
        out['sc'][f"{v}_typical_V3.0"] = sc_settle(f"sc_{v}_typical_V3p0", v, 'typical', vdd=3.0)
    return out

# ---------------- mismatch Monte Carlo (bounded) ----------------
def mc_trial(args):
    variant, corner, idx = args
    osub = VARIANTS[variant][1]
    body = hdr(corner, f"mc_{variant}_{corner}_{idx}", mismatch=True) + \
        circuit(variant) + f"""
Vin inp 0 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn {osub}
Cl out 0 1p
.control
op
print v(out) i(vdd)
.endc
.end
"""
    # agauss is parse-time: fresh process per trial, distribution only.
    # ngspice-42 here does not read decks from stdin ('-'), so each trial
    # is a scratch deck under /tmp (regenerable; offsets kept in JSON).
    tmp = '/tmp/cp007_mc'; os.makedirs(tmp, exist_ok=True)
    path = os.path.join(tmp, f"mc_{variant}_{corner}_{idx}.spice")
    open(path, 'w').write(body)
    r = subprocess.run(['ngspice', '-b', path], cwd=DECKS,
                       capture_output=True, text=True, timeout=120)
    tot = prints(r.stdout + r.stderr, ['v(out)', 'i(vdd)'])
    if 'v(out)' not in tot: return None
    return (tot['v(out)']-1.65)*1e3, -tot.get('i(vdd)', 0)*1e6

def mc_stats(vals):
    v = sorted(vals); n = len(v)
    return dict(n=n, mean=float(statistics.mean(v)),
                sigma=float(statistics.stdev(v)) if n > 1 else 0.0,
                min=v[0], p5=v[n//20], median=v[n//2],
                p95=v[-n//20-1], max=v[-1],
                sigma_se_rel=float(1/math.sqrt(2*(n-1))) if n > 1 else None)

def mc_matrix():
    plan = [('base', 'typical', 200), ('cand', 'typical', 200),
            ('candB', 'typical', 200), ('base', 'ss', 100),
            ('cand', 'ss', 100), ('base', 'ff', 100), ('cand', 'ff', 100)]
    out = {}
    for variant, corner, n in plan:
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=4) as ex:
            res = list(ex.map(mc_trial, [(variant, corner, i) for i in range(n)]))
        res = [r for r in res if r]
        offs = [r[0] for r in res]; idds = [r[1] for r in res]
        key = f"{variant}_{corner}"
        out[key] = dict(offset_mv=mc_stats(offs), idd_ua=mc_stats(idds),
                        offsets_mv=[round(x, 4) for x in offs],
                        frac_abs_off_le_5mv=float(np.mean(np.abs(offs) <= 5.0)),
                        frac_abs_off_le_3mv=float(np.mean(np.abs(offs) <= 3.0)),
                        wall_s=time.time()-t0)
        s = out[key]['offset_mv']
        print(f"MC {key}: N={s['n']} mean={s['mean']:+.3f}mV sigma={s['sigma']:.3f}mV "
              f"p5={s['p5']:+.3f} p95={s['p95']:+.3f} |off|<=5mV "
              f"{out[key]['frac_abs_off_le_5mv']:.3f} ({out[key]['wall_s']:.0f}s)", flush=True)
    return out

# ---------------- ND budget + behavioural SNDR estimate ----------------
ND_KTC = 64*math.sqrt(1000/FS)   # 2.24 uV, CP005/CP006
ND_RESID = 0.566
def sndr_db(nd_uv, amp_mv):
    return 20*math.log10(amp_mv/math.sqrt(2)*1000/nd_uv)

def budget(noise):
    out = {}
    for name, v in noise.items():
        nd_w = 2.72*v['ew_nv']/15.67
        nd = math.sqrt(nd_w**2 + v['flicker_nd_uv']**2 + ND_KTC**2 + ND_RESID**2)
        out[name] = dict(nd_white_uv=nd_w, nd_flicker_uv=v['flicker_nd_uv'],
                         nd_ktc_uv=ND_KTC, nd_resid_uv=ND_RESID, nd_total_uv=nd,
                         sndr_201_analytic_db=sndr_db(nd, 201),
                         sndr_20_analytic_db=sndr_db(nd, 20),
                         power_mw=v['power_mw'], ew_nv=v['ew_nv'])
    return out

def behavioural(noise):
    sys.path.insert(0, os.path.join(HERE, '..', 'cp004_adc'))
    import cp004_adc as C4
    frac = 0.547  # CP006 recomputed in-band RMS fraction (record-normalised)
    sel = ['base_typical_fnoicor0', 'base_ss_fnoicor0',
           'base_typical_fnoicor1',
           'cand_typical_fnoicor0', 'cand_ss_fnoicor0', 'cand_ff_fnoicor0',
           'cand_typical_T125', 'cand_typical_T-40', 'cand_typical_V3.0',
           'cand_typical_fnoicor1', 'cand_ss_fnoicor1',
           'candB_typical_fnoicor0', 'candB_ss_fnoicor0',
           'candB_typical_fnoicor1']
    out = {}
    for name in sel:
        v = noise[name]
        white_uv = math.hypot(77.9*v['ew_nv']/15.67, 64.0)
        flick_uv = v['flicker_nd_uv']/frac
        for amp in (201.0, 20.0):
            row = C4.compute_row(name, 'cp007_predict', tone_hz=225.0,
                                 amp_mv=amp, M=32, seed=20261224,
                                 white_noise_uv=white_uv,
                                 flicker_rms_uv=flick_uv)
            s = row['sndr']
            out[f'{name}_{int(amp)}mV'] = dict(
                sndr_med=s['med'], sndr_min=s['min'], pass85=s['pass85'],
                white_uv=white_uv, flicker_rms_uv=flick_uv,
                nd_rms_uv=row['nd_rms_uv']['med'])
            print(name, int(amp), out[f'{name}_{int(amp)}mV'], flush=True)
    return out

if __name__ == '__main__':
    stages = sys.argv[1:] or ['all']
    res_path = os.path.join(HERE, 'cp007_results.json')
    OUT = json.load(open(res_path)) if os.path.exists(res_path) else {}
    if 'all' in stages or 'noise' in stages:
        OUT['noise'] = noise_matrix()
        OUT['nd_budget'] = budget(OUT['noise'])
        OUT['nd_required_85db_uv'] = float(201/math.sqrt(2)*1000/10**(85/20))
    if 'all' in stages or 'ac' in stages:
        OUT['ac'] = ac_matrix()
    if 'all' in stages or 'settle' in stages:
        OUT['settle'] = settle_matrix()
    json.dump(OUT, open(res_path, 'w'), indent=1)
    if 'all' in stages or 'mc' in stages:
        OUT['mismatch_mc'] = mc_matrix()
        json.dump(OUT, open(res_path, 'w'), indent=1)
    if 'all' in stages or 'sndr' in stages:
        OUT['predict'] = behavioural(OUT['noise'])
        json.dump(OUT, open(res_path, 'w'), indent=1)
    print('done')
