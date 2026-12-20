#!/usr/bin/env python3
"""CP006 flicker validation: bounded ngspice noise decks.

Independent re-measurement of CP005 OTA flicker + corner/temp/fnoicor
sensitivity + input-device alternatives. Writes only cp006_flicker/
(decks/, logs/, cp006_spice_results.json). adc/ sources read-only;
OTA variants are generated copies in decks/ with renamed subckt.
No RTL, no architecture change (variants are sizing/device probes).
Run: python3 cp006_spice.py
"""
import subprocess, os, json, math, re, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
METER = os.path.abspath(os.path.join(HERE, '..', '..'))
ADC = os.path.join(METER, 'adc')
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
DECKS = os.path.join(HERE, 'decks'); LOGS = os.path.join(HERE, 'logs')
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
FS = 819200.0

def run_deck(name, body, timeout=300):
    p = os.path.join(DECKS, name + '.spice'); open(p, 'w').write(body)
    t0 = time.time()
    r = subprocess.run(['ngspice', '-b', p], cwd=DECKS,
                       capture_output=True, text=True, timeout=timeout)
    log = r.stdout + r.stderr
    open(os.path.join(LOGS, name + '.log'), 'w').write(log)
    if r.returncode != 0:
        print(f"  !! {name} rc={r.returncode}")
    return log

def read_raw(path):
    txt = open(path).read(); head, vals = txt.split('Values:', 1)
    nv = int([l for l in head.splitlines()
              if l.startswith('No. Variables')][0].split(':')[1])
    toks = np.fromstring(vals, sep=' ')
    rows = toks.reshape(-1, nv + 1)[:, 1:]
    return rows

def hdr(corner='typical', title='cp006', fnoicor=None, temp=None):
    s = f"{title}\n.include {PDK}/design.ngspice\n"
    if fnoicor is not None:
        s += f".param fnoicor={fnoicor}\n"   # after design.ngspice default=0
    s += f".lib {PDK}/sm141064.ngspice {corner}\n"
    if temp is not None:
        s += f".options temp={temp}\n"
    return s

# ---- OTA variant generation from adc/ota_fc_v3.spice (read-only) ----
BASE_OTA = open(os.path.join(ADC, 'ota_fc_v3.spice')).read()

def make_variant(name, subs):
    """subs: dict device-instance -> full replacement line (or None=keep)."""
    txt = BASE_OTA.replace('ota_fc_v3', name)
    for dev, line in subs.items():
        txt = re.sub(rf'^X{dev} .*$', line, txt, flags=re.M)
    # strip comment header to keep decks small but keep provenance line
    lines = [l for l in txt.splitlines() if not l.startswith('*')]
    body = f"* CP006 variant {name} derived from adc/ota_fc_v3.spice\n" + \
           "\n".join(lines) + "\n"
    path = os.path.join(DECKS, name + '.spice'); open(path, 'w').write(body)
    return path

def dev(devname, nodes, typ, w, l, m):
    return f"X{devname} {nodes} {typ} w={w}u l={l}u m={m} par={m}"

INP = "nd1 inp nt nt"; INN = "nd2 inn nt nt"
def input_subs(typ='pfet_03v3', w=10, l=2, m=12):
    return {'mp1': dev('mp1', INP, typ, w, l, m),
            'mp2': dev('mp2', INN, typ, w, l, m)}

VARIANTS = {
    'base': {},
    'inW2': input_subs(m=24),
    'inW4': input_subs(m=48),
    'inW8': input_subs(m=96),
    'inL4': input_subs(l=4, m=12),
    'inL8': input_subs(l=8, m=12),
    'inW2L4': input_subs(l=4, m=24),      # area x4, W/L = base
    'inW4L4': input_subs(l=4, m=48),      # area x8
    'inW4L8': input_subs(l=8, m=48),      # area x16
    'inP06': input_subs(typ='pfet_06v0', l=2, m=12),
    'inP06W4': input_subs(typ='pfet_06v0', l=2, m=48),
    'inW16': input_subs(m=192),
    'inW8loadW4': {**input_subs(m=96),
               'mpref': dev('mpref', "nb nb vdd vdd", 'pfet_03v3', 10, 2, 12),
               'mpout': dev('mpout', "no nb vdd vdd", 'pfet_03v3', 10, 2, 12),
               'mpc1': dev('mpc1', "na na nb nb", 'pfet_03v3', 10, 4, 48),
               'mpc2': dev('mpc2', "out na no no", 'pfet_03v3', 10, 4, 48)},
    'loadW4': {'mpref': dev('mpref', "nb nb vdd vdd", 'pfet_03v3', 10, 2, 12),
               'mpout': dev('mpout', "no nb vdd vdd", 'pfet_03v3', 10, 2, 12),
               'mpc1': dev('mpc1', "na na nb nb", 'pfet_03v3', 10, 4, 48),
               'mpc2': dev('mpc2', "out na no no", 'pfet_03v3', 10, 4, 48)},
}

# constant-current group probes: scale W and L by k (W/L, Id, gm ~preserved)
def grp(fold=1, casc=1, load=1, tail=1, inp=None):
    d = {}
    if fold != 1:
        d['mnf1'] = dev('mnf1', "nd1 pb_fold vss vss", 'nfet_03v3', 10, 2*fold, 5*fold)
        d['mnf2'] = dev('mnf2', "nd2 pb_fold vss vss", 'nfet_03v3', 10, 2*fold, 5*fold)
    if casc != 1:
        d['mnc1'] = dev('mnc1', "na nb_cascn nd1 nd1", 'nfet_03v3', 10, 4*casc, 4*casc)
        d['mnc2'] = dev('mnc2', "out nb_cascn nd2 nd2", 'nfet_03v3', 10, 4*casc, 4*casc)
    if load != 1:
        d['mpref'] = dev('mpref', "nb nb vdd vdd", 'pfet_03v3', 10, 2*load, 3*load)
        d['mpout'] = dev('mpout', "no nb vdd vdd", 'pfet_03v3', 10, 2*load, 3*load)
        d['mpc1'] = dev('mpc1', "na na nb nb", 'pfet_03v3', 10, 4*load, 12*load)
        d['mpc2'] = dev('mpc2', "out na no no", 'pfet_03v3', 10, 4*load, 12*load)
    if tail != 1:
        d['mtail'] = dev('mtail', "nt pb_tail vdd vdd", 'pfet_03v3', 10, 2*tail, 8*tail)
    if inp:
        d.update(inp)
    return d
VARIANTS.update({
    'foldWL2': grp(fold=2), 'foldWL4': grp(fold=4),
    'cascWL2': grp(casc=2), 'cascWL4': grp(casc=4),
    'loadWL2': grp(load=2), 'loadWL4': grp(load=4),
    'tailWL2': grp(tail=2),
    'foldcascWL2': grp(fold=2, casc=2),
    'allWL2': grp(fold=2, casc=2, load=2, tail=2),
    'allWL4': grp(fold=4, casc=4, load=4, tail=4),
    'inW4foldWL2': grp(fold=2, inp=input_subs(m=48)),
    'inW4foldWL4': grp(fold=4, inp=input_subs(m=48)),
    'inW4allWL2': grp(fold=2, casc=2, load=2, tail=2, inp=input_subs(m=48)),
    'inW8allWL2': grp(fold=2, casc=2, load=2, tail=2, inp=input_subs(m=96)),
    'inW2foldWL2': grp(fold=2, inp=input_subs(m=24)),
    'inW2foldWL4': grp(fold=4, inp=input_subs(m=24)),
    'foldWL8': grp(fold=8),
})

# gate area (um^2) of OTA devices, base sizes from ota_fc_v3.spice
BASE_AREA = {'mtail': 80*2, 'mp1': 120*2, 'mp2': 120*2, 'mnf1': 50*2,
             'mnf2': 50*2, 'mnc1': 40*4, 'mnc2': 40*4, 'mpref': 30*2,
             'mpout': 30*2, 'mpc1': 120*4, 'mpc2': 120*4}
def variant_area(subs):
    a = dict(BASE_AREA)
    for d, line in subs.items():
        mm = re.search(r'w=([\d.]+)u l=([\d.]+)u m=(\d+)', line)
        a[d] = float(mm.group(1)) * float(mm.group(2)) * int(mm.group(3))
    return sum(a.values()), a

def fit_en(f, en):
    """en^2 = ew^2 + K/f^ef. ew: median 0.8-2 MHz. K,ef: LSQ log-log
    of (en^2-ew^2) over 20-2000 Hz. Also K1 with ef forced 1 (CP005)."""
    ew = float(np.median(en[(f >= 8e5) & (f <= 2e6)]))
    m = (f >= 20) & (f <= 2000)
    y = np.log(np.maximum(en[m]**2 - ew**2, 1e-30)); x = np.log(f[m])
    slope, intercept = np.polyfit(x, y, 1)
    ef = float(-slope); K = float(np.exp(intercept))
    K1 = float(np.median((en[m]**2 - ew**2) * f[m]))
    # direct in-band integral of measured spectrum (no fit)
    mb = (f >= 25) & (f <= 500)
    inband = float(np.sqrt(np.trapz(en[mb]**2 * f[mb], np.log(f[mb]))))
    # fit-model in-band integral 25-500
    fit_inband = float(np.sqrt(K * (500**(1-ef) - 25**(1-ef)) / (1-ef))
                       if abs(ef-1) > 1e-6 else np.sqrt(K*np.log(20)))
    return dict(ew_nv=ew*1e9, K=K, ef_fit=ef, K_ef1=K1,
                corner_hz=float((K/ew**2)**(1/ef)),
                en_nv={str(int(v)): float(en[np.argmin(abs(f-v))]*1e9)
                       for v in (10, 50, 100, 225, 500, 1000, 10000, 100000, 1000000)},
                inband_en_uv=inband*1e6, fit_inband_en_uv=fit_inband*1e6)

def ota_noise(name, variant='base', corner='typical', temp=None,
              fnoicor=None, ibias_ua=12.0):
    vpath = make_variant('ota_' + variant, VARIANTS[variant])
    body = hdr(corner, name, fnoicor, temp) + f"""
.include {ADC}/bias_gen.spice
.include {vpath}
Vdd vdd 0 3.3
Ipb pb_tail 0 {ibias_ua}u
Inb 0 pb_fold {ibias_ua}u
Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen
Vin inp 0 DC 1.65 AC 1
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_{variant}
Cl out 0 1p
.control
op
print i(vdd) v(out)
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
    f, inn, on = rows[:, 0], rows[:, 1], rows[:, 2]
    # AC raw is complex: parse pairs
    txt = open(os.path.join(DECKS, name + '_ac.raw')).read()
    vals = txt.split('Values:', 1)[1]
    toks = []
    for line in vals.strip().splitlines():
        p = line.split()
        if len(p) == 2 and p[0].isdigit(): toks.append(p[1])
        elif len(p) == 1: toks.append(p[0])
    pts = []
    i = 0
    while i < len(toks):
        fr = float(toks[i].split(',')[0]); i += 1
        a, b = toks[i].split(','); i += 1
        pts.append((fr, abs(complex(float(a), float(b)))))
    fa = np.array([p[0] for p in pts]); ga = np.array([p[1] for p in pts])
    bw = float(fa[np.argmin(abs(ga - ga[0]/np.sqrt(2)))]) if len(fa) else None
    tot = {}
    for line in log.splitlines():
        s = line.strip()
        for k in ('onoise_total', 'inoise_total', 'i(vdd)', 'v(out)'):
            if s.startswith(k + ' ='):
                tot[k] = float(s.split('=')[1])
    res = fit_en(f, inn)
    area, _ = variant_area(VARIANTS[variant])
    res.update(variant=variant, corner=corner, temp_c=temp, fnoicor=fnoicor,
               ibias_ua=ibias_ua,
               onoise_total_uv=tot.get('onoise_total', 0)*1e6,
               idd_ua=-tot.get('i(vdd)', 0)*1e6,
               power_mw=-tot.get('i(vdd)', 0)*3.3*1e3,
               vout_v=tot.get('v(out)'),
               follower_bw_hz=bw, ota_gate_area_um2=area)
    # input-referred in-band flicker ND: factor (NG-1)/a1 = 2 (derived
    # in cp006_transfer.py); white ND scaled from CP005 alias result
    res['flicker_nd_uv'] = 2.0 * res['inband_en_uv']
    print(f"{name}: ew={res['ew_nv']:.2f}nV K={res['K']:.3e} ef={res['ef_fit']:.3f} "
          f"fc={res['corner_hz']/1e3:.1f}k en100={res['en_nv']['100']:.0f}nV "
          f"inband_en={res['inband_en_uv']:.2f}uV flickND={res['flicker_nd_uv']:.2f}uV "
          f"Idd={res['idd_ua']:.0f}uA BW={bw/1e6 if bw else 0:.2f}MHz", flush=True)
    return res

def device_noise(name, typ, w, l, m, id_ua=48.0, corner='typical'):
    """Single device at fixed Id: Vg iterated in fixed-Vd op deck, then
    noise deck with ideal current-source load + 1Meg DC path.
    inoise = device e_n (load noiseless except 1Meg)."""
    pfet = typ.startswith('pfet')
    vg = 2.4 if pfet else 0.9
    op = {}
    for it in range(6):
        if pfet:
            circ = f"Vdd vdd 0 3.3\nVg g 0 DC {vg} AC 1\nXd d g vdd vdd {typ} w={w}u l={l}u m={m} par={m}\nVd d 0 DC 2.1\n"
        else:
            circ = f"Vdd vdd 0 3.3\nVg g 0 DC {vg} AC 1\nXd d g 0 0 {typ} w={w}u l={l}u m={m} par={m}\nVd d 0 DC 1.2\n"
        body = hdr(corner, name+'_op') + circ + """
.control
op
print @m.xd.m0[gm] @m.xd.m0[id] @m.xd.m0[vgs] @m.xd.m0[vth]
.endc
.end
"""
        log = run_deck(name+'_op', body)
        op = {}
        for line in log.splitlines():
            st = line.strip()
            for k in ('@m.xd.m0[gm]', '@m.xd.m0[id]', '@m.xd.m0[vgs]', '@m.xd.m0[vth]'):
                if st.startswith(k + ' ='):
                    op[k] = float(st.split('=')[1])
        id_meas = abs(op.get('@m.xd.m0[id]', 0)) * 1e6
        gm = op.get('@m.xd.m0[gm]', 0)
        if abs(id_meas - id_ua) / id_ua < 0.01 or gm == 0:
            break
        dv = (id_ua - id_meas) * 1e-6 / gm
        vg += -dv if pfet else dv
    if pfet:
        circ = f"Vdd vdd 0 3.3\nVg g 0 DC {vg} AC 1\nXd d g vdd vdd {typ} w={w}u l={l}u m={m} par={m}\nId d 0 {id_ua}u\nRd d 0 1meg\n"
    else:
        circ = f"Vdd vdd 0 3.3\nVg g 0 DC {vg} AC 1\nXd d g 0 0 {typ} w={w}u l={l}u m={m} par={m}\nId vdd d {id_ua}u\nRd vdd d 1meg\n"
    body = hdr(corner, name) + circ + f"""
.control
op
print v(d)
noise v(d) Vg dec 20 10 100meg
setplot noise1
set filetype=ascii
write {DECKS}/{name}_noise.raw all
.endc
.end
"""
    log = run_deck(name, body)
    vd = [float(l.split('=')[1]) for l in log.splitlines()
          if l.strip().startswith('v(d) =')]
    rows = read_raw(os.path.join(DECKS, name + '_noise.raw'))
    res = fit_en(rows[:, 0], rows[:, 1])
    res.update(device=typ, w_um=w*m, l_um=l, area_um2=w*l*m, vg_v=vg,
               vd_noise_v=vd[0] if vd else None, op=op)
    print(f"{name}: {typ} W={w*m} L={l} Id={abs(op.get('@m.xd.m0[id]',0))*1e6:.1f}uA "
          f"gm={op.get('@m.xd.m0[gm]',0)*1e6:.0f}uS ew={res['ew_nv']:.2f}nV "
          f"K={res['K']:.3e} en100={res['en_nv']['100']:.0f}nV "
          f"inband_en={res['inband_en_uv']:.2f}uV", flush=True)
    return res

def sc_settle(name, variant='base', corner='typical'):
    """Cycling Int1 (CP005 timing), vin-vcm=+0.4 V step each cycle:
    ideal dx=+0.2 V. Report dx error at phi2 end, cycles 4..11."""
    vpath = make_variant('ota_' + variant, VARIANTS[variant])
    T = 1/FS; ncyc = 12; dur = ncyc*T
    body = hdr(corner, name) + f"""
.include {ADC}/bias_gen.spice
.include {vpath}
Vdd vdd 0 3.3
Ipb pb_tail 0 12u
Inb 0 pb_fold 12u
Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen
Vcm vcm 0 1.65
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_{variant}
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
Vin vin 0 PWL(0 2.05 {T*1e9:.3f}n 2.05 {T*1e9+1:.3f}n 1.25 {2*T*1e9:.3f}n 1.25 {2*T*1e9+1:.3f}n 2.05 {3*T*1e9:.3f}n 2.05 {3*T*1e9+1:.3f}n 1.25 {4*T*1e9:.3f}n 1.25 {4*T*1e9+1:.3f}n 2.05 {5*T*1e9:.3f}n 2.05 {5*T*1e9+1:.3f}n 1.25 {6*T*1e9:.3f}n 1.25 {6*T*1e9+1:.3f}n 2.05 {7*T*1e9:.3f}n 2.05 {7*T*1e9+1:.3f}n 1.25 {8*T*1e9:.3f}n 1.25 {8*T*1e9+1:.3f}n 2.05 {9*T*1e9:.3f}n 2.05 {9*T*1e9+1:.3f}n 1.25 {10*T*1e9:.3f}n 1.25 {10*T*1e9+1:.3f}n 2.05 {11*T*1e9:.3f}n 2.05 {12*T*1e9:.3f}n 2.05)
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
    t, out = rows[:, 0], rows[:, 1]
    ts = np.array([n*T + 1140e-9 for n in range(ncyc)])
    vals = np.interp(ts, t, out); dx = np.diff(vals)
    res = dict(variant=variant, corner=corner,
               dx_mv=[float(x*1e3) for x in dx[3:]],
               dx_err_uv=[float((abs(x)-0.2)*1e6) for x in dx[3:]],
               out_v=[float(x) for x in vals])
    print(f"{name}: dx_err uV {[round(x) for x in res['dx_err_uv']]}", flush=True)
    return res


def ideal_bias():
    """Base OTA with ideal bias voltages (from bias_probe op) instead of
    bias_gen: isolates bias-generator noise contribution."""
    body = hdr('typical', 'base_idealbias') + f"""
.include {ADC}/ota_fc_v3.spice
Vdd vdd 0 3.3
Vpb pb_tail 0 2.122261
Vnb pb_fold 0 0.8321052
Vnc nb_cascn 0 1.966139
Vin inp 0 DC 1.65 AC 1
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3
Cl out 0 1p
.control
op
print v(out) i(vdd)
noise v(out) Vin dec 20 10 100meg
setplot noise1
set filetype=ascii
write {DECKS}/base_idealbias_noise.raw all
.endc
.end
"""
    run_deck('base_idealbias', body)
    rows = read_raw(os.path.join(DECKS, 'base_idealbias_noise.raw'))
    res = fit_en(rows[:, 0], rows[:, 1])
    print(f"base_idealbias: ew={res['ew_nv']:.2f}nV inband_en={res['inband_en_uv']:.2f}uV", flush=True)
    return res

if __name__ == '__main__':
    OUT = {'ota': {}, 'device': {}, 'sc_settle': {}}
    # 1. baseline reproduction + corners + temp + fnoicor
    for corner in ('typical', 'ss', 'ff'):
        OUT['ota'][f'base_{corner}'] = ota_noise(f'base_{corner}', 'base', corner)
    for temp in (-40, 85, 125):
        OUT['ota'][f'base_typical_T{temp}'] = ota_noise(
            f'base_typical_T{temp}', 'base', 'typical', temp=temp)
    for corner in ('typical', 'ss', 'ff'):
        OUT['ota'][f'base_{corner}_fnoicor1'] = ota_noise(
            f'base_{corner}_fnoicor1', 'base', corner, fnoicor=1)
    # 2. sizing / type variants at tt 27C
    for v in VARIANTS:
        if v == 'base': continue
        OUT['ota'][v + '_typical'] = ota_noise(v + '_typical', v, 'typical')
    # 3. current scaling (all OTA bias scales with Ibias)
    for ib in (6.0, 24.0, 48.0):
        OUT['ota'][f'base_ib{int(ib)}'] = ota_noise(
            f'base_ib{int(ib)}', 'base', 'typical', ibias_ua=ib)
    OUT['ota']['inW4_ib24'] = ota_noise('inW4_ib24', 'inW4', 'typical', ibias_ua=24.0)
    OUT['ota']['inW2L4_ib24'] = ota_noise('inW2L4_ib24', 'inW2L4', 'typical', ibias_ua=24.0)
    # 3b. fold-variant corners / worst-case flicker / temp
    for corner in ('ss', 'ff'):
        OUT['ota'][f'foldWL4_{corner}'] = ota_noise(f'foldWL4_{corner}', 'foldWL4', corner)
    OUT['ota']['foldWL4_typical_T125'] = ota_noise('foldWL4_typical_T125', 'foldWL4', 'typical', temp=125)
    OUT['ota']['foldWL4_typical_fnoicor1'] = ota_noise('foldWL4_typical_fnoicor1', 'foldWL4', 'typical', fnoicor=1)
    OUT['ota']['inW2foldWL4_ss'] = ota_noise('inW2foldWL4_ss', 'inW2foldWL4', 'ss')
    OUT['ota']['inW2foldWL4_typical_fnoicor1'] = ota_noise('inW2foldWL4_typical_fnoicor1', 'inW2foldWL4', 'typical', fnoicor=1)
    # 4. single-device type comparison (gate bias 1.65 V; Id as biased)
    for typ, l, m in (('pfet_03v3', 2, 12), ('nfet_03v3', 2, 12),
                      ('pfet_06v0', 2, 12), ('nfet_06v0', 2, 12),
                      ('pfet_03v3', 8, 12), ('nfet_03v3', 8, 12),
                      ('pfet_03v3', 2, 48), ('nfet_03v3', 2, 48),
                      ('pfet_03v3', 4, 24), ('nfet_03v3', 4, 24),
                      ('pfet_06v0', 2, 48), ('nfet_06v0', 2, 48)):
        nm = f"dev_{typ}_L{l}_m{m}"
        OUT['device'][nm] = device_noise(nm, typ, 10, l, m)
    # 5. SC settling for enlarged-input variants (gate-cap penalty)
    for v in ('base', 'inW2', 'inW4', 'inW8', 'foldWL2', 'foldWL4', 'foldWL8', 'inW2foldWL2', 'inW2foldWL4', 'inW4foldWL4'):
        OUT['sc_settle'][v] = sc_settle('sc_' + v, v, 'typical')
    OUT['sc_settle']['foldWL4_ss'] = sc_settle('sc_foldWL4_ss', 'foldWL4', 'ss')
    OUT['sc_settle']['inW2foldWL4_ss'] = sc_settle('sc_inW2foldWL4_ss', 'inW2foldWL4', 'ss')
    OUT['ota']['base_idealbias'] = ideal_bias()
    json.dump(OUT, open(os.path.join(HERE, 'cp006_spice_results.json'), 'w'), indent=1)
    print('done')
