#!/usr/bin/env python3
"""Mission167A PGA nb_cascn tran recheck. Base = mission150 pvt150_c20n2
staircase decks (PEX139 lumped, Cfb20/Cnb2, clockgen093, 3.3V).
Variants:
 base   deck as-is (internal nb gen R90k plain, Cnb2p) - anchor reproduction
 globB  global generators only: drawn R (ppolyf_u 244u/1u=85.4k) x3 PGA +
        BIAS (257.14u/1u=90k), caps 11p total, pb_bias 7 diodes/42u
        (per-diode 6u preserved), NO CLK load
 globC  globB + CLK134 nb diode load (0.92/1 diode to vss); clock timing
        unchanged (clockgen093 internal nb still ideal 18u) - isolates
        PGA bias effect of the diode DC load
 globC2 globC but clockgen093 nb exposed and tied to nb_cascn (Irefn
        removed): true layout tie incl. chop-delay shift. pb still ideal.
Booster bnb_cascn internal in all variants (as layout). INT/LDO cascode
gates are DC-open; their gate cap (~1-2pF est) not added - labelled limit.
"""
import concurrent.futures as cf, json, pathlib, re, subprocess, time
import numpy as np
H = pathlib.Path(__file__).resolve().parent
R = H.parents[1]
NG = str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
TCHOP = 2.44140625e-6
CLK093 = (R/'mission111_curv_trim_fold/src/clockgen093.spice').read_text()

GLOBAL = """
* --- mission167 global NB_CASCN generators (2 extra PGA + BIAS) ---
Xsrcnb2 nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb2 nxb2 nxb2 0 0 nfet_03v3 w=10u l=8u m=1 par=1
XRnb2 nb_cascn nxb2 0 ppolyf_u r_length=244u r_width=1.0u mis_r=0
Xsrcnb3 nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb3 nxb3 nxb3 0 0 nfet_03v3 w=10u l=8u m=1 par=1
XRnb3 nb_cascn nxb3 0 ppolyf_u r_length=244u r_width=1.0u mis_r=0
Xsrcnbb nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnbb nxbb nxbb 0 0 nfet_03v3 w=10u l=8u m=1 par=1
XRnbb nb_cascn nxbb 0 ppolyf_u r_length=257.14u r_width=1.0u mis_r=0
Cnbextra nb_cascn 0 9p
Xd1 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd2 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd3 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd4 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd5 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd6 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
"""
CLKLOAD = "Xclkbn nb_cascn nb_cascn 0 0 nfet_03v3 w=0.92u l=1u m=1 par=1\n"

def make(var, corn, temp):
    name = f'tran167_{var}_{corn}{temp}'
    src = R/f'mission150_caps/pga/decks/pvt150_c20n2_{corn}{temp}.spice'
    t = src.read_text()
    t = t.replace(t.splitlines()[0], name, 1)
    if var != 'base':
        # drawn R for the resident PGA generator + 42u pb_bias total
        t, n = re.subn(r'Rnb nb_cascn nxb 90k',
                       'XRnb nb_cascn nxb 0 ppolyf_u r_length=244u r_width=1.0u mis_r=0', t)
        assert n == 1
        t, n = re.subn(r'Ipb2 pb_bias 0 6\.0u', 'Ipb2 pb_bias 0 42.0u', t)
        assert n == 1
        add = GLOBAL + (CLKLOAD if var in ('globC',) else '')
        t = t.replace('Ipb pb_tail 0 18.0u', add + 'Ipb pb_tail 0 18.0u', 1)
    if var == 'globC2':
        # clockgen093 with nb exposed, Irefn removed; Xbn diode remains
        clk = CLK093.replace(
            '.subckt clockgen093 m en vdd v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b',
            '.subckt clockgen093nb m en vdd v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b nb')
        clk = clk.replace('Irefn 0 nb {iref}\n', '')
        clk = clk.replace('.ends clockgen093', '.ends clockgen093nb')
        t = re.sub(r'\.include \S*clockgen093\.spice', clk, t)
        t, n = re.subn(r'Xclk m en vdd v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b clockgen093',
                       'Xclk m en vdd v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b nb_cascn clockgen093nb', t)
        assert n == 1
    # record nb nodes too
    t = re.sub(r'(write \S+raw)', rf'write {H}/sim/{name}.raw', t)
    t = t.replace('v(vdd)\n', 'v(vdd) v(nb_cascn) v(bnb_cascn) v(pb_bias)\n', 1)
    return name, t

def raw(name):
    p = H/'sim'/f'{name}.raw'
    if not p.exists(): return None
    txt = p.read_text(errors='ignore'); head, _, body = txt.partition('Values:')
    vs = [ln.split()[1] for ln in head.splitlines()
          if len(ln.split()) >= 3 and ln.split()[0].isdigit()]
    a = np.fromstring(body, sep=' ')
    if len(a) % (len(vs)+1): return None
    a = a.reshape(-1, len(vs)+1)[:, 1:]
    d = {v: a[:, j] for j, v in enumerate(vs)}
    p.unlink()
    return d

def run(job):
    var, corn, temp = job
    name, t = make(var, corn, temp)
    (H/'decks'/f'{name}.spice').write_text(t)
    t0 = time.time()
    try:
        r = subprocess.run([NG, '-b', str(H/'decks'/f'{name}.spice')],
                           capture_output=True, text=True, timeout=1200)
        out, rc = r.stdout+r.stderr, r.returncode
    except subprocess.TimeoutExpired:
        out, rc = 'TIMEOUT', -9
    (H/'logs'/f'{name}.log').write_text(out)
    dt = round(time.time()-t0, 1)
    d = raw(name)
    if d is None:
        print(name, 'FAIL no_raw rc', rc, dt, flush=True)
        return dict(name=name, var=var, corner=corn, temp=temp, rc=rc, dt=dt, fail='no_raw')
    tt, outv = d['time'], d['v(out)']
    wins = [(4, 6), (10, 12), (16, 18)]; v = []; rip = []; idd = []
    for a, b in wins:
        sel = (tt >= a*TCHOP) & (tt < b*TCHOP)
        v.append(float(outv[sel].mean()))
        rip.append(float((outv[sel].max()-outv[sel].min())*1000))
        idd.append(float(-d['i(vdd)'][sel].mean()*1000))
    vm, v0, vp = v; gp, gm, g = abs(vp-v0)/.02, abs(v0-vm)/.02, abs(vp-vm)/.04
    sel = (tt >= 10*TCHOP) & (tt < 18*TCHOP)
    rec = dict(name=name, var=var, corner=corn, temp=temp, rc=rc, dt=dt,
               gain_err_pct=round((g/8-1)*100, 3),
               asym_pct=round(abs(gp-gm)/g*100, 3),
               offset_uV_inref=round((v0-1.45)*1e6/8, 2),
               ripple_mVpp=[round(x, 2) for x in rip],
               idd_mA=[round(x, 4) for x in idd],
               vout_m20_0_p20=[round(x, 6) for x in v],
               vnb_mean_V=round(float(d['v(nb_cascn)'][sel].mean()), 4),
               vnb_pp_mV=round(float((d['v(nb_cascn)'][sel].max()-d['v(nb_cascn)'][sel].min())*1000), 3),
               vbnb_mean_V=round(float(d['v(bnb_cascn)'][sel].mean()), 4),
               vpb_bias_V=round(float(d['v(pb_bias)'][sel].mean()), 4))
    print(name, rec['gain_err_pct'], rec['asym_pct'], rec['ripple_mVpp'],
          'Vnb', rec['vnb_mean_V'], 'pp_mV', rec['vnb_pp_mV'], dt, flush=True)
    return rec

if __name__ == '__main__':
    (H/'sim').mkdir(exist_ok=True)
    jobs = ([(v, c, tp) for v in ('base', 'globC')
             for c, tp in [('tt', 27), ('ss', 105), ('ff', -40)]]
            + [('globB', 'ss', 105), ('globC2', 'ss', 105), ('globC2', 'tt', 27)])
    with cf.ThreadPoolExecutor(3) as ex:
        out = list(ex.map(run, jobs))
    (H/'tran167_results.json').write_text(json.dumps(out, indent=1))
    print('saved tran167_results.json')
