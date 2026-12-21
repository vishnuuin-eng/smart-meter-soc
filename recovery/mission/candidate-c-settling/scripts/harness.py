#!/usr/bin/env python3
"""Candidate C FF settling: parameterized OTA decks + ngspice runners.
Geometry vector s=[Win,Lin,Wfold,Lfold,Wmsrc,Wmcasc] um; Lmsrc=2,Lmcasc=4,
tail 80/2, ncasc 40/4 fixed (CP008). Bias fold ref = (Wfold/5)/Lfold.
Fingerization w=10u,m=W/10 (W multiple of 10) matching A/B/C decks;
bias ref fingered w=Wref/2,m=2 (C: 11u x2 as original)."""
import subprocess, os, json, math, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DECKS = os.path.join(ROOT, 'decks'); LOGS = os.path.join(ROOT, 'logs')
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NGSPICE = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
FS = 819200.0

GEOM = {
 'A': [120., 2., 50., 2., 30., 120.],
 'B': [120., 2., 200., 8., 30., 120.],
 'C': [130., 1.8, 110., 7.9, 20., 190.],
}

def as_dict(s):
    """s: list [Win,Lin,Wfold,Lfold,Wmsrc,Wmcasc] or dict with extras
    Wncasc (40), Wmbncs (40, bias replica cascode), Rnb_k (111)."""
    if isinstance(s, dict):
        d = dict(Wncasc=40., Wmbncs=40., Rnb_k=111.)
        d.update(s); return d
    Win, Lin, Wf, Lf, Wms, Wmc = s
    return dict(Win=Win, Lin=Lin, Wfold=Wf, Lfold=Lf, Wmsrc=Wms, Wmcasc=Wmc,
                Wncasc=40., Wmbncs=40., Rnb_k=111.)

def gate_area(s):
    d = as_dict(s)
    ota = (80*2 + 2*d['Win']*d['Lin'] + 2*d['Wfold']*d['Lfold']
           + 2*d['Wncasc']*4 + 2*d['Wmsrc']*2 + 2*d['Wmcasc']*4)
    bias = (40 + 2*(d['Wfold']/5)*d['Lfold'] + d['Wmbncs']*4 + 40*4)
    return ota, bias, ota + bias

def _dev(name, d, g, s_, b, typ, W, L):
    m = int(round(W / 10.0))
    assert abs(m * 10 - W) < 1e-9 and m >= 1, (name, W)
    return f"X{name} {d} {g} {s_} {b} {typ} w=10u l={L:g}u m={m} par={m}"

def ota_subckt(s, name='ota_x'):
    d = as_dict(s)
    Win, Lin, Wf, Lf, Wms, Wmc = (d['Win'], d['Lin'], d['Wfold'],
                                  d['Lfold'], d['Wmsrc'], d['Wmcasc'])
    lines = [f".subckt {name} inp inn out vdd vss pb_tail pb_fold nb_cascn",
             _dev('mtail','nt','pb_tail','vdd','vdd','pfet_03v3',80,2),
             _dev('mp1','nd1','inp','nt','nt','pfet_03v3',Win,Lin),
             _dev('mp2','nd2','inn','nt','nt','pfet_03v3',Win,Lin),
             _dev('mnf1','nd1','pb_fold','vss','vss','nfet_03v3',Wf,Lf),
             _dev('mnf2','nd2','pb_fold','vss','vss','nfet_03v3',Wf,Lf),
             _dev('mnc1','na','nb_cascn','nd1','nd1','nfet_03v3',d['Wncasc'],4),
             _dev('mnc2','out','nb_cascn','nd2','nd2','nfet_03v3',d['Wncasc'],4),
             _dev('mpref','nb','nb','vdd','vdd','pfet_03v3',Wms,2),
             _dev('mpout','no','nb','vdd','vdd','pfet_03v3',Wms,2),
             _dev('mpc1','na','na','nb','nb','pfet_03v3',Wmc,4),
             _dev('mpc2','out','na','no','no','pfet_03v3',Wmc,4),
             ".ends " + name]
    return "\n".join(lines) + "\n"

def bias_subckt(s, name='bias_x'):
    d = as_dict(s)
    Wf, Lf = d['Wfold'], d['Lfold']
    Wr = Wf / 5.0
    # finger ref: default w=Wr/2,m=2 (C 11x2); Wref_finger overrides
    # (A orig 10x1, B orig 10x4) for exact CP008 deck reproduction
    fw = d.get('Wref_finger', Wr / 2)
    fm = int(round(Wr / fw)); assert abs(fm * fw - Wr) < 1e-9
    ref = lambda nm, d_, g, ss, b: (f"X{nm} {d_} {g} {ss} {b} nfet_03v3 "
                                    f"w={fw:g}u l={Lf:g}u m={fm} par={fm}")
    lines = [f".subckt {name} vdd vss pb_tail pb_fold nb_cascn pb_cascp",
             "Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
             ref('mbnr','pb_fold','pb_fold','vss','vss'),
             f"Rnb nb_cascn vdd {d['Rnb_k']:g}k",
             _dev('mbncs','nb_cascn','nb_cascn','nx','vss','nfet_03v3',d['Wmbncs'],4),
             ref('mbnref','nx','pb_fold','vss','vss'),
             "Xmbpref px pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
             "Xmbpcs pb_cascp pb_cascp px vdd pfet_03v3 w=10u l=4u m=4 par=4",
             "Rpb pb_cascp vss 162k",
             ".ends " + name]
    return "\n".join(lines) + "\n"

def hdr(corner='typical', title='x', fnoicor=None, temp=None, mismatch=False):
    s = f"{title}\n.include {PDK}/design.ngspice\n"
    if fnoicor is not None: s += f".param fnoicor={fnoicor}\n"
    if mismatch: s += ".param sw_stat_mismatch=1\n"
    s += f".lib {PDK}/sm141064.ngspice {corner}\n"
    if temp is not None: s += f".options temp={temp}\n"
    return s

def circuit(s, vdd=3.3):
    return (bias_subckt(s) + ota_subckt(s) +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n")

def run_deck(name, body, timeout=300):
    p = os.path.join(DECKS, name + '.spice')
    open(p, 'w').write(body)
    t0 = time.time()
    r = subprocess.run([NGSPICE, '-b', p], cwd=DECKS,
                       capture_output=True, text=True, timeout=timeout)
    log = r.stdout + r.stderr
    open(os.path.join(LOGS, name + '.log'), 'w').write(log)
    if r.returncode != 0:
        print(f"  !! {name} rc={r.returncode}", flush=True)
    return log, time.time() - t0

def read_raw(path):
    txt = open(path).read(); head, vals = txt.split('Values:', 1)
    nv = int([l for l in head.splitlines()
              if l.startswith('No. Variables')][0].split(':')[1])
    names = []
    inv = False
    for l in head.splitlines():
        if l.startswith('Variables:'): inv = True; continue
        if inv:
            p = l.split()
            if len(p) >= 2 and p[0].isdigit(): names.append(p[1])
    arr = np.fromstring(vals, sep=' ').reshape(-1, nv + 1)[:, 1:]
    return names, arr

def prints(log, keys):
    out = {}
    for line in log.splitlines():
        st = line.strip()
        for k in keys:
            if st.startswith(k + ' ='):
                try: out[k] = float(st.split('=')[1])
                except ValueError: pass
    return out

# ---- SC Int1 settling (identical to CP008 compare_abc.sc_settle) ----
def sc_body(name, s, corner='typical', temp=None, vdd=3.3, scale=1.0,
            extra_nodes=False, cl_pf=1.0, cf_pf=4.0, cs_pf=2.0):
    T = scale / FS; ncyc = 12; dur = ncyc * T
    pwl = ['0 2.05']
    for k in range(1, 12):
        vin = 2.05 if k % 2 == 0 else 1.25
        prev = 1.25 if k % 2 == 0 else 2.05
        pwl.append(f"{k*T*1e9:.3f}n {prev}")
        pwl.append(f"{k*T*1e9+1:.3f}n {vin}")
    pwl.append(f"{12*T*1e9:.3f}n 1.25")
    phi1w = 534 * scale; phi2d = 610 * scale
    nodes = "v(out) v(n1) v(xota.nd1) v(xota.nd2) v(xota.na) v(xota.nb) v(xota.no) v(xota.nt) v(pb_fold) v(pb_tail) v(nb_cascn) v(phi2)" if extra_nodes else "v(out)"
    return hdr(corner, name, temp=temp) + circuit(s, vdd) + f"""
Vcm vcm 0 1.65
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cs ns nb1 {cs_pf:g}p
Cd nd nb1 {cs_pf:g}p
Cf out n1 {cf_pf:g}p
Cl out 0 {cl_pf:g}p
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
Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n {phi1w:g}n {T*1e9:.4f}n)
Vphi2 phi2 0 PULSE(0 3.3 {phi2d:g}n 2n 2n {phi1w:g}n {T*1e9:.4f}n)
Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n {dur*2:.6g})
.ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65
.tran 0.5n {dur:.6g} 0 0.5n uic
.control
run
set filetype=ascii
write {DECKS}/{name}.raw {nodes}
.endc
.end
"""

def sc_eval(name, s, corner='typical', **kw):
    scale = kw.get('scale', 1.0)
    log, wall = run_deck(name, sc_body(name, s, corner, **kw))
    names, rows = read_raw(os.path.join(DECKS, name + '.raw'))
    t, outv = rows[:, 0], rows[:, 1]
    T = scale / FS
    ts = np.array([n * T + (610 * scale + 530 * scale) * 1e-9 for n in range(12)])
    vals = np.interp(ts, t, outv); dx = np.diff(vals)
    dx_err = [(abs(x) - 0.2) * 1e6 for x in dx[3:]]
    return dict(name=name, geom=as_dict(s), corner=corner, scale=scale,
                dx_err_uv=[float(x) for x in dx_err],
                dx_err_absmax_uv=float(max(abs(x) for x in dx_err)),
                out_v=[float(x) for x in vals], wall_s=wall), (names, rows)

# ---- OP + device show ----
def op_eval(name, s, corner='typical'):
    body = hdr(corner, name) + circuit(s) + """
Vin inp 0 DC 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.control
op
print i(vdd) v(out) v(pb_fold) v(pb_tail) v(nb_cascn) v(xota.nt) v(xota.nd1) v(xota.nd2) v(xota.na) v(xota.nb) v(xota.no)
show all
.endc
.end
"""
    log, wall = run_deck(name, body)
    return log

def parse_show(log):
    """Parse ngspice `show all` blocks: device header line then param value."""
    devs = {}; cur = None
    for line in log.splitlines():
        st = line.strip()
        if not st: continue
        parts = st.split()
        # device header: e.g. 'm.xota.xmp1.m.pfet_03v3' alone, or 'Device ...'
        if len(parts) == 1 and ('.' in parts[0]) and not parts[0][0].isdigit():
            cur = parts[0].lower(); devs.setdefault(cur, {}); continue
        if cur and len(parts) >= 2:
            try: devs[cur][parts[0].lower()] = float(parts[1])
            except ValueError: pass
    return devs

# ---- noise/OP and L-servo AC (identical methods to CP008 compare_abc) ----
def fit_en(f, en):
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

def noise_eval(name, s, corner='typical', temp=None, fnoicor=0, vdd=3.3):
    body = hdr(corner, name, fnoicor, temp) + circuit(s, vdd) + f"""
Vin inp 0 DC 1.65 AC 1
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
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
    log, wall = run_deck(name, body)
    names, rows = read_raw(os.path.join(DECKS, name + '_noise.raw'))
    f, inn = rows[:, 0], rows[:, 1]
    tot = prints(log, ['onoise_total', 'inoise_total', 'i(vdd)', 'v(out)',
                       'v(pb_fold)', 'v(pb_tail)', 'v(nb_cascn)', 'v(xota.nt)',
                       'v(xota.nd1)', 'v(xota.nd2)', 'v(xota.na)', 'v(xota.nb)',
                       'v(xota.no)'])
    res = fit_en(f, inn)
    res.update(geom=as_dict(s), corner=corner, temp_c=temp, fnoicor=fnoicor,
               vdd=vdd, idd_ua=-tot.get('i(vdd)', 0)*1e6,
               power_mw=-tot.get('i(vdd)', 0)*vdd*1e3,
               vout_v=tot.get('v(out)'),
               follower_offset_mv=(tot.get('v(out)', 1.65)-1.65)*1e3,
               pb_fold_v=tot.get('v(pb_fold)'), pb_tail_v=tot.get('v(pb_tail)'),
               nb_cascn_v=tot.get('v(nb_cascn)'), nt_v=tot.get('v(xota.nt)'),
               nd1_v=tot.get('v(xota.nd1)'), nd2_v=tot.get('v(xota.nd2)'),
               na_v=tot.get('v(xota.na)'), nb_v=tot.get('v(xota.nb)'),
               no_v=tot.get('v(xota.no)'),
               na_minus_nd1_mv=(tot.get('v(xota.na)', 0)-tot.get('v(xota.nd1)', 0))*1e3,
               gate_area_um2=gate_area(s), wall_s=wall)
    res['flicker_nd_uv'] = 2.0 * res['inband_en_uv']
    return res

def ac_eval(name, s, corner='typical', temp=None, vdd=3.3):
    import math as _m
    body = hdr(corner, name, temp=temp) + circuit(s, vdd) + f"""
Va inp 0 DC 1.65 AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn 10n
Lservo out inn 100
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_x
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
    log, wall = run_deck(name, body)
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
    gain0 = abs(min(pts, key=lambda r: abs(_m.log10(r[0]/1e4)))[1])
    gbw = pm = None
    for a, b in zip(pts, pts[1:]):
        if a[0] < 1e5: continue
        ga, gb = abs(a[1]), abs(b[1])
        if ga >= 1.0 > gb:
            t = _m.log10(ga)/(_m.log10(ga)-_m.log10(gb))
            gbw = 10**(_m.log10(a[0]) + t*(_m.log10(b[0])-_m.log10(a[0])))
            ph = _m.degrees(_m.atan2(a[1].imag, a[1].real))
            pm = 180 + ph if ph < 0 else ph - 180
            break
    tot = prints(log, ['i(vdd)', 'v(out)'])
    return dict(geom=as_dict(s), corner=corner, temp_c=temp, vdd=vdd,
                gain_db=20*_m.log10(gain0), gbw_hz=gbw, pm_deg=pm,
                idd_ua=-tot.get('i(vdd)', 0)*1e6, vout_v=tot.get('v(out)'),
                wall_s=wall)

def follower_eval(name, s, corner='typical'):
    body = hdr(corner, name) + circuit(s) + f"""
Va inp 0 DC 1.65 PULSE(1.65 1.75 0.2u 1n 1n 5u 10u)
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.tran 0.5n 2u
.control
run
set filetype=ascii
write {DECKS}/{name}.raw v(out)
.endc
.end
"""
    log, wall = run_deck(name, body)
    names, rows = read_raw(os.path.join(DECKS, name + '.raw'))
    t, outv = rows[:, 0], rows[:, 1]
    final = float(np.mean(outv[-20:])); step = final - 1.65; t0 = 0.2e-6
    res = dict(geom=as_dict(s), corner=corner, final_v=final, wall_s=wall)
    for frac, nm in [(0.01, 'settle_1pct_ns'), (0.001, 'settle_0p1pct_ns'),
                     (0.0001, 'settle_100ppm_ns')]:
        ok = None
        idx = np.where((t > t0) & (np.abs(outv-final) <= frac*abs(step)))[0]
        for j in idx:
            if np.all(np.abs(outv[j:]-final) <= frac*abs(step)):
                ok = float((t[j]-t0)*1e9); break
        res[nm] = ok
    return res
