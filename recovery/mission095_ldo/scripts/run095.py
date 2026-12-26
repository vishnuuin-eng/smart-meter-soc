#!/usr/bin/env python3
"""Mission095-B LDO only: mismatch/global MC, output noise, inrush /
current-limit+soft-start candidate, startup/prebiased/short/brownout.
GF180 3.3V schematic only, no layout, no AFE PVT/MC, no push,
production HOLD, <=105C. Baseline = 093 final (Rz100k bleed100uA Rpre5
Cpre100n/Cout150n eff ESR0.05, PSRRmin>=30.2 PM>=59 Iq551uA).
vref=1.216V ideal fixture, bias049 master currents are ideal fixtures
[Ipb/Inb], divider/Rz/bleed/Rpre and Cc/Cfb/Cff are ideal R/C elements
(no PDK passive MC in deck) -> passive spread is an assumed-sigma
scenario [E/U], transistor MC is PDK sw_stat_mismatch/global [M].
Labels: [M] measured deck, [E] arithmetic/assumed scenario, [U] unqualified.
Usage: run095.py <phase>  phases: probe mc_dc mc_ac noise screen qual tran
"""
import subprocess, json, math, os, re, sys, random, statistics as st
from concurrent.futures import ThreadPoolExecutor
BASE = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery")
OUT = f"{BASE}/mission095_ldo"
NG = os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
PHASE = sys.argv[1] if len(sys.argv) > 1 else "probe"
# corner: lib, res, temp, vdd_in  (as 093)
CORN = {"tt27": ("typical", "res_typical", 27, 3.3),
        "ss105": ("ss", "res_ss", 105, 3.0),
        "ssm40": ("ss", "res_ss", -40, 3.0),
        "ffm40": ("ff", "res_ff", -40, 3.6),
        "ff105": ("ff", "res_ff", 105, 3.6),
        "tt105": ("typical", "res_typical", 105, 3.3)}
FIN = dict(cc=2e-12, rz=100e3, cff=10e-12, cfb=2e-12, ibuf="200u", passm=200,
           bufm=32, rg=0.01, cfo="0.01p", r1=1.05e6, r2=1e6,
           rpre=5.0, cpre=100e-9, cout=150e-9, esr=0.05, bleed_r=24930.0)
# current-limit candidate defaults (screen phase may override; qual uses LIM)
LIM = dict(sensem=2, rsense=5000.0, invm=2, clampm=8, rgc=200e3,
           cgc="1p", cns="0.01p", invl="2u")
if os.path.exists(f"{OUT}/results/lim_choice.json"):
    LIM.update(json.load(open(f"{OUT}/results/lim_choice.json")))

def hdr(corn, mismatch=0, glob=0, seed=None, fnoi=0):
    lib, res, temp, vdd = CORN[corn]
    s = (f"m095ldo {corn}\n.include {PDK}/design.ngspice\n"
         f".param fnoicor={fnoi}\n.param sw_stat_mismatch={mismatch}\n"
         f".param sw_stat_global={glob}\n"
         f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {res}\n"
         f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n")
    if seed is not None: s += f".options seed={seed}\n"
    return s

def run(name, deck):
    open(f"{OUT}/decks/{name}.spice", "w").write(deck)
    if os.path.exists(f"{OUT}/logs/{name}.log"):
        return 0, open(f"{OUT}/logs/{name}.log").read()
    try:
        r = subprocess.run([NG, "-b", f"{OUT}/decks/{name}.spice"],
                           capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        open(f"{OUT}/logs/{name}.log", "w").write("TIMEOUT 240s\n")
        return -1, "TIMEOUT"
    open(f"{OUT}/logs/{name}.log", "w").write(r.stdout + r.stderr)
    return r.returncode, r.stdout + r.stderr

def csv(name):
    rows = []
    try:
        for line in open(f"{OUT}/raw/{name}.csv"):
            p = line.split()
            if len(p) >= 2:
                try: rows.append([float(x) for x in p])
                except ValueError: pass
    except FileNotFoundError: pass
    return rows

def pp(txt):
    return {m.group(1): float(m.group(2)) for m in
            re.finditer(r"^([vi]\([a-z0-9_.]+\))\s*=\s*([-\d.e+]+)", txt, re.M)}

def pmap(fn, items, w=3):
    with ThreadPoolExecutor(max_workers=w) as ex: return list(ex.map(fn, items))

def stats(vals):
    v = [x for x in vals if x is not None and math.isfinite(x)]
    if not v: return {"n": 0}
    sd = st.stdev(v) if len(v) > 1 else 0.0
    se = sd / math.sqrt(2 * (len(v) - 1)) if len(v) > 1 else 0
    sv = sorted(v)
    return {"n": len(v), "mean": st.mean(v), "sigma": sd,
            "sigma_ci95": [max(0.0, sd - 1.96 * se), sd + 1.96 * se],
            "min": min(v), "max": max(v), "median": st.median(v),
            "p5": sv[int(0.05 * (len(sv) - 1))], "p95": sv[int(0.95 * (len(sv) - 1))]}

def deck(corn, iload, variant="base", v=None, ac_vdd=0, ac_vref=0,
         mismatch=0, glob=0, seed=None, fnoi=0, vdd_src=None, extra="",
         vref_src=None, load_src=None):
    """variant base|lim|ss (ss = base + vref RC soft-start, v['rss'],v['css'])"""
    p = dict(FIN); p.update(v or {})
    if variant == "lim" and "rg" in LIM and not (v and "rg" in v):
        p["rg"] = LIM["rg"]
    vdd = CORN[corn][3]
    d = hdr(corn, mismatch, glob, seed, fnoi)
    for f in ["mission049_adc_bias/blocks049.spice", "mission051_iter/blocks051.spice",
              "mission054_iter/blocks054.spice"]:
        d += f".include {BASE}/{f}\n"
    d += f".include {OUT}/src/ldo095.spice\n"
    d += vdd_src or f"Vdd vdd 0 DC {vdd} AC {ac_vdd}\n"
    d += f"Rpre vdd vpre {p['rpre']:g}\nCpre vpre 0 {p['cpre']:g}\n"
    d += "Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=2\n"
    if variant.endswith("_dc"):  # 093-style: vref fixture DC while vdd ramps
        d = deck(corn, il, variant[:-3], v, vdd_src=src, extra=extra)
    elif variant == "ss":
        d += vref_src or "Vref vref0 0 DC 1.216\n"
        d += f"Rss vref0 vref {p.get('rss', 100e3):g}\nCss vref 0 {p.get('css', 100e-12):g}\n"
    else:
        d += vref_src or f"Vref vref 0 DC 1.216 AC {ac_vref}\n"
    prm = (f"cc={p['cc']:g} rz={p['rz']:g} cff={p['cff']:g} cfb={p['cfb']:g} "
           f"ibuf={p['ibuf']} passm={p['passm']} bufm={p['bufm']} rg={p['rg']:g} "
           f"cfo={p['cfo']} r1={p['r1']:g} r2={p['r2']:g}")
    if variant in ("lim", "limga"):
        lp = dict(LIM); lp.update({k: p[k] for k in LIM if k in p})
        prm += (f" sensem={lp['sensem']} rsense={lp['rsense']:g} invm={lp['invm']} "
                f"clampm={lp['clampm']} rgc={lp['rgc']:g} cgc={lp['cgc']} "
                f"cns={lp['cns']} invl={lp['invl']}")
        d += f"Xldo vref out vdd 0 pb_tail pb_fold nb_cascn vdd vpre fb fbx ns gc ldo095_{variant} {prm}\n"
    else:
        d += f"Xldo vref out vdd 0 pb_tail pb_fold nb_cascn vdd vpre fb fbx ldo095_base {prm}\n"
    d += "Rfb fb fbx 0.01\n"
    d += load_src or f"Iload out 0 {iload}\n"
    d += f"Cout oc 0 {p['cout']:g}\nResr out oc {p['esr']:g}\n"
    if p.get("bleed_r"): d += f"Rbleed out 0 {p['bleed_r']:g}\n"
    d += "Dclamp 0 out dmod\n.model dmod d(is=1e-14)\n"
    d += extra
    return d

R = {}
def save(suffix):
    json.dump(R, open(f"{OUT}/results/results095_{suffix}.json", "w"), indent=1)
    print("SAVED", suffix, {k: (len(v) if isinstance(v, list) else type(v).__name__)
                            for k, v in R.items()}, flush=True)

# ---------------- AC (psrr/peak/loop) ----------------
def ac_item(item):
    tag, corn, il, variant, v, mc = item
    kw = dict(mismatch=mc.get("mismatch", 0), glob=mc.get("glob", 0), seed=mc.get("seed"))
    out = {}
    d = deck(corn, il, variant, v, ac_vdd=1, **kw)
    d += ".control\nop\nprint v(out) i(vdd) v(fb)\nac dec 20 10 100meg\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}_psrr.csv vm(out)\n.endc\n.end\n"
    rc, txt = run(tag + "_psrr", d); rows = csv(tag + "_psrr"); p = pp(txt)
    pts = [(r[0], -20 * math.log10(max(r[1], 1e-12))) for r in rows if r[0] > 0]
    if pts:
        band = [q for q in pts if 100 <= q[0] <= 1e7]; mn = min(band, key=lambda x: x[1])
        def at(f): return min(pts, key=lambda x: abs(math.log10(x[0] / f)))[1]
        out.update(psrr_1k_dB=at(1e3), psrr_100k_dB=at(1e5), psrr_819k_dB=at(819200),
                   psrr_10M_dB=at(1e7), psrr_min_dB=mn[1], f_min_Hz=mn[0],
                   vout_V=p.get("v(out)"),
                   idd_uA=-p["i(vdd)"] * 1e6 if "i(vdd)" in p else None)
    d = deck(corn, il, variant, v, ac_vref=1, **kw)
    d += ".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}_peak.csv vm(out)\n.endc\n.end\n"
    run(tag + "_peak", d); rows = csv(tag + "_peak")
    pts = [(r[0], 20 * math.log10(max(r[1], 1e-12))) for r in rows if r[0] > 0]
    if pts:
        lf = pts[0][1]; pk = max([q for q in pts if q[0] >= 100], key=lambda x: x[1])
        out.update(cl_gain_LF_dB=lf, cl_gain_LF_lin=10 ** (lf / 20),
                   cl_peak_dB_rel=pk[1] - lf, f_peak_Hz=pk[0])
    d = deck(corn, il, variant, v, **kw).replace("Rfb fb fbx 0.01\n", "Vinj fb fbx DC 0 AC 1\n")
    d += ".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}_loop.csv vr(fbx) vi(fbx) vr(fb) vi(fb)\n.endc\n.end\n"
    run(tag + "_loop", d); rows = csv(tag + "_loop"); pts = []
    for r in rows:
        if r[0] <= 0: continue
        a, b, c, dd = r[1], r[3], r[5], r[7]; den = c * c + dd * dd
        if den == 0: continue
        tr = -(a * c + b * dd) / den; ti = -(b * c - a * dd) / den
        pts.append((r[0], abs(complex(tr, ti)), math.degrees(math.atan2(ti, tr))))
    cross = []
    for i in range(1, len(pts)):
        if pts[i-1][1] >= 1 > pts[i][1]:
            f0, m0, p0 = pts[i-1]; f1, m1, p1 = pts[i]
            t = math.log(m0) / math.log(m0 / m1)
            cross.append([f0 * (f1 / f0) ** t, 180 + (p0 + (p1 - p0) * t)])
    out.update(loop_T0_dB=20 * math.log10(pts[0][1]) if pts else None,
               ugb_Hz=cross[0][0] if cross else None,
               pm_deg_inj=cross[0][1] if cross else None, n_cross=len(cross))
    rec = {"deck": tag, "corner": corn, "vdd_in": CORN[corn][3], "iload": il,
           "variant": variant, "mc": mc, "passive": v, **out}
    print(tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in out.items()
                if k in ("psrr_min_dB", "pm_deg_inj", "cl_peak_dB_rel", "vout_V", "idd_uA")},
          flush=True)
    return rec

# ---------------- DC OP ----------------
def op_item(item):
    tag, corn, il, variant, v, mc = item
    kw = dict(mismatch=mc.get("mismatch", 0), glob=mc.get("glob", 0), seed=mc.get("seed"))
    d = deck(corn, il, variant, v, **kw)
    pr = "v(out) i(vdd) v(fb) v(vpre)" + (" v(ns) v(gc)" if variant in ("lim","limga") else "")
    d += f".control\nop\nprint {pr}\n.endc\n.end\n"
    rc, txt = run(tag, d); p = pp(txt)
    rec = {"deck": tag, "rc": rc, "corner": corn, "iload": il, "variant": variant,
           "mc": mc, "passive": v, "vout_V": p.get("v(out)"),
           "idd_uA": -p["i(vdd)"] * 1e6 if "i(vdd)" in p else None,
           "vfb_V": p.get("v(fb)"), "vpre_V": p.get("v(vpre)"),
           "vns_V": p.get("v(ns)"), "vgc_V": p.get("v(gc)")}
    return rec

def passive_draw(seed, sig_div=0.002):
    """Assumed-sigma passive scenario [E/U]: divider R each sig_div,
    Rz/bleed poly 15%, Rpre 20%, Cc/Cfb/Cff MIM 5%, Cout/Cpre eff 20%
    (truncated), ESR lognormal sigma_ln=0.5. Independent draws."""
    rng = random.Random(seed * 7919 + 95)
    def g(sig, lo=0.2, hi=5.0):
        return min(hi, max(lo, 1 + rng.gauss(0, sig)))
    return {"r1": FIN["r1"] * g(sig_div, 0.9, 1.1), "r2": FIN["r2"] * g(sig_div, 0.9, 1.1),
            "rz": FIN["rz"] * g(0.15), "bleed_r": FIN["bleed_r"] * g(0.15),
            "rpre": FIN["rpre"] * g(0.20), "cc": FIN["cc"] * g(0.05),
            "cfb": FIN["cfb"] * g(0.05), "cff": FIN["cff"] * g(0.05),
            "cout": FIN["cout"] * g(0.20, 0.4, 1.8), "cpre": FIN["cpre"] * g(0.20, 0.4, 1.8),
            "esr": FIN["esr"] * math.exp(rng.gauss(0, 0.5))}

# ---------------- tran helpers ----------------
def tran_run(tag, d):
    rc, txt = run(tag, d); return rc, csv(tag)

def startup_item(item):
    tag, corn, il, variant, ramp_us, v, prebias = item
    vdd = CORN[corn][3]; ramp = ramp_us * 1e-6
    stop = ramp + 400e-6
    step = 20e-9 if ramp_us <= 1 else 100e-9
    tmax = 100e-9 if ramp_us <= 1 else 500e-9
    src = f"Vdd vdd 0 PWL(0 0 {ramp:g} {vdd} {stop:g} {vdd})\n"
    extra = ""
    if prebias is not None:
        extra = f".ic v(oc)={prebias:g} v(out)={prebias:g} v(vpre)=0\n"
    if variant.endswith("_dc"):  # 093-style: vref fixture DC while vdd ramps
        d = deck(corn, il, variant[:-3], v, vdd_src=src, extra=extra)
    elif variant == "ss":
        d = deck(corn, il, variant, v, vdd_src=src, extra=extra,
                 vref_src=f"Vref vref0 0 PWL(0 0 {ramp:g} 1.216 {stop:g} 1.216)\n")
    else:
        d = deck(corn, il, variant, v, vdd_src=src, extra=extra,
                 vref_src=f"Vref vref 0 PWL(0 0 {ramp:g} 1.216 {stop:g} 1.216)\n")
    # NOTE vref ramped with vdd: real bandgap startup unknown [U]; 093 kept
    # vref fixture DC -- see probe/base_dc variant for that comparison.
    d += f".tran {step:g} {stop:g} 0 {tmax:g} uic\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) v(vdd) i(vdd) v(vpre)\n.endc\n.end\n"
    rc, rows = tran_run(tag, d); rows = [r for r in rows if len(r) >= 6]
    rec = {"deck": tag, "rc": rc, "corner": corn, "iload": il, "variant": variant,
           "ramp_us": ramp_us, "prebias_V": prebias, "params": v}
    if rows:
        fin = [r[1] for r in rows if r[0] > stop - 50e-6]
        vf = sum(fin) / len(fin) if fin else None
        idd = [-r[5] for r in rows]
        rec.update(vout_final_V=vf, vout_peak_V=max(r[1] for r in rows),
                   vout_min_V=min(r[1] for r in rows),
                   overshoot_mV=(max(r[1] for r in rows) - vf) * 1e3 if vf else None,
                   idd_peak_mA=max(idd) * 1e3, idd_min_mA=min(idd) * 1e3,
                   t_idd_peak_us=rows[idd.index(max(idd))][0] * 1e6,
                   charge_uC=sum(0.5 * (idd[i] + idd[i-1]) * (rows[i][0] - rows[i-1][0])
                                 for i in range(1, len(rows))) * 1e6)
        if vf:
            rec["t90_us"] = next((r[0] * 1e6 for r in rows if r[1] >= 0.9 * vf), None)
            last = [r[0] * 1e6 for r in rows if abs(r[1] - vf) > 0.010]
            rec["settle10mV_us"] = max(last) if last else 0.0
            last1 = [r[0] * 1e6 for r in rows if abs(r[1] - vf) > 0.001]
            rec["settle1mV_us"] = max(last1) if last1 else 0.0
    print(tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in rec.items()
                if k in ("idd_peak_mA", "idd_min_mA", "t90_us", "settle10mV_us",
                         "overshoot_mV", "vout_final_V")}, flush=True)
    return rec

def short_item(item):
    tag, corn, variant, rsh, mc = item[:5]
    v = item[5] if len(item) > 5 else None
    kw = dict(mismatch=mc.get("mismatch", 0), seed=mc.get("seed"))
    extra = (f"Sshort out nsh ctrl 0 swmod\nRsh nsh 0 {rsh:g}\n"
             ".model swmod sw(vt=1.65 vh=0.1 ron=0.01 roff=1e9)\n"
             "Vctrl ctrl 0 PULSE(0 3.3 20u 10n 10n 80u 400u)\n")
    d = deck(corn, "0.1m", variant, v, extra=extra, **kw)
    d += ".tran 50n 180u 0 200n\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd) v(vpre)\n.endc\n.end\n"
    rc, rows = tran_run(tag, d); rows = [r for r in rows if len(r) >= 6]
    rec = {"deck": tag, "rc": rc, "corner": corn, "variant": variant,
           "rshort_ohm": rsh, "mc": mc}
    if rows:
        def avg(t0, t1, col):
            s = [r[col] for r in rows if t0 <= r[0] < t1]
            return sum(s) / len(s) if s else None
        rec.update(vout_pre_V=avg(15e-6, 20e-6, 1),
                   idd_pre_mA=-(avg(15e-6, 20e-6, 3) or 0) * 1e3,
                   vout_short_V=avg(80e-6, 95e-6, 1),
                   idd_short_mA=-(avg(80e-6, 95e-6, 3) or 0) * 1e3,
                   idd_peak_mA=max(-r[3] for r in rows) * 1e3,
                   vout_min_V=min(r[1] for r in rows),
                   vout_final_V=avg(170e-6, 180e-6, 1),
                   overshoot_rec_mV=(max(r[1] for r in rows if r[0] >= 100e-6)
                                     - (avg(170e-6, 180e-6, 1) or 0)) * 1e3)
        vf = rec["vout_final_V"]
        last = [r[0] * 1e6 for r in rows if vf is not None and r[0] >= 100e-6
                and abs(r[1] - vf) > 0.010]
        rec["recover10mV_us_after_release"] = (max(last) - 100) if last else 0.0
        # pass dissipation in short [E]: (vpre-vout)*idd_short approx
        ev = [r for r in rows if 20e-6 <= r[0] < 40e-6]
        rec["excess_charge_20_40u_uC"] = sum(
            0.5 * ((-ev[i][3]) + (-ev[i-1][3])) * (ev[i][0] - ev[i-1][0])
            for i in range(1, len(ev))) * 1e6
        rec["t_idd_gt20mA_us"] = sum(1 for r in rows if -r[3] > 0.020) * 0.05
        rec["p_pass_short_mW_E"] = ((avg(80e-6, 95e-6, 5) or 0) - (rec["vout_short_V"] or 0)) \
            * rec["idd_short_mA"]
    print(tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in rec.items()
                if k in ("idd_short_mA", "idd_peak_mA", "vout_short_V",
                         "recover10mV_us_after_release", "overshoot_rec_mV")}, flush=True)
    return rec

def step_item(item):
    tag, corn, variant, il0, il1 = item
    d = deck(corn, il0, variant, None,
             load_src=f"Iload out 0 PULSE({il0} {il1} 5u 10n 10n 40u 80u)\n")
    d += ".tran 20n 45u 0 100n\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd)\n.endc\n.end\n"
    rc, rows = tran_run(tag, d); rows = [r for r in rows if len(r) >= 4]
    rec = {"deck": tag, "rc": rc, "corner": corn, "variant": variant, "il0": il0, "il1": il1}
    if rows:
        pre = [r[1] for r in rows if r[0] < 4.9e-6]; v0 = sum(pre[-20:]) / len(pre[-20:])
        ev = [r for r in rows if r[0] >= 5e-6]
        fin = [r[1] for r in ev[-50:]]; vf = sum(fin) / len(fin)
        rec.update(vout_pre_V=v0, vout_final_V=vf,
                   dip_mV=(min(r[1] for r in ev) - v0) * 1e3,
                   overshoot_mV=(max(r[1] for r in ev) - v0) * 1e3,
                   settle1mV_us=(max([r[0] for r in ev if abs(r[1] - vf) > 0.001],
                                     default=5e-6) - 5e-6) * 1e6,
                   idd_peak_mA=max(-r[3] for r in ev) * 1e3)
    print(tag, rec, flush=True); return rec

def brownout_item(item):
    tag, corn, variant, il, vdip, tdip_us = item
    vdd = CORN[corn][3]
    src = (f"Vdd vdd 0 PWL(0 {vdd} 20u {vdd} 21u {vdip} {21 + tdip_us}u {vdip} "
           f"{22 + tdip_us}u {vdd} 300u {vdd})\n")
    d = deck(corn, il, variant, None, vdd_src=src)
    d += ".tran 100n 300u 0 500n\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) v(vdd) i(vdd)\n.endc\n.end\n"
    rc, rows = tran_run(tag, d); rows = [r for r in rows if len(r) >= 6]
    rec = {"deck": tag, "rc": rc, "corner": corn, "variant": variant, "iload": il,
           "vdip_V": vdip, "tdip_us": tdip_us}
    if rows:
        fin = [r[1] for r in rows if r[0] > 280e-6]; vf = sum(fin) / len(fin)
        rec.update(vout_final_V=vf, vout_min_V=min(r[1] for r in rows),
                   vout_peak_V=max(r[1] for r in rows),
                   idd_peak_mA=max(-r[5] for r in rows) * 1e3,
                   idd_min_mA=min(-r[5] for r in rows) * 1e3)
        last = [r[0] * 1e6 for r in rows if r[0] >= (22 + tdip_us) * 1e-6
                and abs(r[1] - vf) > 0.010]
        rec["recover10mV_us"] = (max(last) - (22 + tdip_us)) if last else 0.0
    print(tag, rec, flush=True); return rec

# ---------------- noise ----------------
def noise_item(item):
    tag, corn, il, variant, fnoi = item
    d = deck(corn, il, variant, None, fnoi=fnoi)
    d += ".noise v(out) Vref dec 20 0.1 10meg\n.control\nrun\nset filetype=ascii\nsetplot noise1\n"
    d += f"wrdata {OUT}/raw/{tag}.csv onoise_spectrum inoise_spectrum\n.endc\n.end\n"
    rc, txt = run(tag, d); rows = csv(tag)
    rec = {"deck": tag, "rc": rc, "corner": corn, "iload": il, "variant": variant,
           "fnoicor": fnoi}
    pts = [(r[0], r[1]) for r in rows if r[0] > 0 and len(r) >= 2]
    if pts:
        def integ(f0, f1):
            s = [(f, v) for f, v in pts if f0 <= f <= f1]
            return math.sqrt(sum(0.5 * (s[i][1] ** 2 + s[i-1][1] ** 2) *
                                 (s[i][0] - s[i-1][0]) for i in range(1, len(s)))) if len(s) > 1 else None
        def spot(f):
            return min(pts, key=lambda x: abs(math.log10(x[0] / f)))[1] * 1e9
        rec.update({f"onoise_{a}_{b}_uVrms": (integ(a, b) or 0) * 1e6 for a, b in
                    [(0.1, 10), (10, 100), (100, 100e3), (10, 100e3), (0.1, 100e3),
                     (100e3, 1e6), (1e6, 10e6), (0.1, 10e6), (100, 500)]})
        rec.update({f"psd_{f:g}Hz_nVrtHz": spot(f) for f in (1, 10, 100, 1e3, 10e3, 100e3, 1e6)})
    print(tag, {k: (round(x, 2) if isinstance(x, float) else x) for k, x in rec.items()
                if "uVrms" in k or "psd" in k}, flush=True)
    return rec

# ================= phases =================
if PHASE == "probe":
    R["ac"] = pmap(ac_item, [("probe_tt27_il0p05m_base", "tt27", "0.05m", "base", None, {}),
                             ("probe_tt27_il0p05m_lim", "tt27", "0.05m", "lim", None, {})])
    R["op"] = pmap(op_item, [(f"probe_op_tt27_il{il}_{v}", "tt27", il, v, None, {})
                             for v in ("base", "lim") for il in ("0", "0.1m", "5m", "10m")])
    R["noise"] = pmap(noise_item, [("probe_noise_tt27_il0p1m_base", "tt27", "0.1m", "base", 0)])
    R["startup"] = pmap(startup_item, [(f"probe_start_tt27_il0p1m_{v}_r10u", "tt27", "0.1m", v, 10, None, None)
                                       for v in ("base", "lim")])
    R["short"] = pmap(short_item, [(f"probe_short_tt27_{v}", "tt27", v, 0.1, {})
                                   for v in ("base", "lim")])
    save("probe")

elif PHASE == "mc_dc":
    items = []
    def add(name, corn, il, n, seed0, mismatch=1, glob=0, passive=None):
        for i in range(n):
            s = seed0 + i
            v = passive_draw(s, passive) if passive else None
            items.append((f"mcdc_{name}_s{s}", corn, il, "base", v,
                          {"mismatch": mismatch, "glob": glob, "seed": s, "group": name}))
    add("mis_tt27_il0p1m", "tt27", "0.1m", 150, 950001)
    add("mis_ss105_il5m", "ss105", "5m", 80, 951001)
    add("mis_ffm40_il0p05m", "ffm40", "0.05m", 80, 952001)
    add("globmis_tt27_il0p1m", "tt27", "0.1m", 80, 953001, glob=1)
    add("globonly_tt27_il0p1m", "tt27", "0.1m", 50, 954001, mismatch=0, glob=1)
    add("mis_passdiv0p2_tt27", "tt27", "0.1m", 80, 955001, passive=0.002)
    add("mis_passdiv0p5_tt27", "tt27", "0.1m", 80, 956001, passive=0.005)
    # nominal references
    for corn, il in (("tt27", "0.1m"), ("ss105", "5m"), ("ffm40", "0.05m")):
        items.append((f"mcdc_nom_{corn}_il{il}", corn, il, "base", None,
                      {"mismatch": 0, "glob": 0, "seed": None, "group": "nominal"}))
    R["mc_dc"] = pmap(op_item, items)
    summ = {}
    for g in sorted({r["mc"]["group"] for r in R["mc_dc"]}):
        rows = [r for r in R["mc_dc"] if r["mc"]["group"] == g]
        summ[g] = {"vout_V": stats([r["vout_V"] for r in rows]),
                   "idd_uA": stats([r["idd_uA"] for r in rows]),
                   "corner": rows[0]["corner"], "iload": rows[0]["iload"]}
        print(g, "vout mean/sig mV", round(summ[g]["vout_V"]["mean"] * 1e3, 3),
              round(summ[g]["vout_V"]["sigma"] * 1e3, 3),
              "idd mean/sig uA", round(summ[g]["idd_uA"]["mean"], 1),
              round(summ[g]["idd_uA"]["sigma"], 1), flush=True)
    R["summary"] = summ; save("mc_dc")

elif PHASE == "mc_ac":
    items = []
    def add(name, corn, il, n, seed0, passive=True, mismatch=1, glob=0):
        for i in range(n):
            s = seed0 + i
            v = passive_draw(s) if passive else None
            items.append((f"mcac_{name}_s{s}", corn, il, "base", v,
                          {"mismatch": mismatch, "glob": glob, "seed": s, "group": name,
                           "passive_scenario": passive}))
    add("mis_pass_tt27_il0p05m", "tt27", "0.05m", 50, 960001)
    add("mis_pass_ss105_il5m", "ss105", "5m", 50, 961001)
    add("mis_pass_tt105_il0", "tt105", "0", 40, 962001)
    add("mis_only_tt27_il0p05m", "tt27", "0.05m", 30, 963001, passive=False)
    add("globmis_pass_tt27_il0p05m", "tt27", "0.05m", 30, 964001, glob=1)
    R["mc_ac"] = pmap(ac_item, items)
    summ = {}
    for g in sorted({r["mc"]["group"] for r in R["mc_ac"]}):
        rows = [r for r in R["mc_ac"] if r["mc"]["group"] == g]
        summ[g] = {k: stats([r.get(k) for r in rows]) for k in
                   ("vout_V", "idd_uA", "psrr_min_dB", "psrr_100k_dB", "psrr_819k_dB",
                    "cl_peak_dB_rel", "pm_deg_inj", "ugb_Hz")}
        summ[g]["n_pm_none"] = sum(1 for r in rows if r.get("pm_deg_inj") is None)
        summ[g]["corner"] = rows[0]["corner"]; summ[g]["iload"] = rows[0]["iload"]
        print(g, "PSRRmin min/med", round(summ[g]["psrr_min_dB"]["min"], 2),
              round(summ[g]["psrr_min_dB"]["median"], 2),
              "peak max", round(summ[g]["cl_peak_dB_rel"]["max"], 2),
              "PM min", summ[g]["pm_deg_inj"].get("min"), flush=True)
    R["summary"] = summ; save("mc_ac")

elif PHASE == "noise":
    items = []
    for corn in ("tt27", "ss105", "ffm40", "tt105"):
        for il in ("0", "0.05m", "0.1m", "5m"):
            items.append((f"noise_{corn}_il{il}_base_f0", corn, il, "base", 0))
    for il in ("0.1m", "5m"):
        items.append((f"noise_tt27_il{il}_base_f1", "tt27", il, "base", 1))
        items.append((f"noise_tt27_il{il}_lim_f0", "tt27", il, "lim", 0))
    R["noise"] = pmap(noise_item, items); save("noise")

elif PHASE == "screen":
    # current-limit sizing screen: op5m + short + startup10u per variant
    variants = {
      "rs5k_base": {"rsense": 5000.0},
      "rs8k": {"rsense": 8000.0},
      "rs12k": {"rsense": 12000.0},
      "rs5k_clamp32": {"rsense": 5000.0, "clampm": 32},
      "rs5k_clamp64": {"rsense": 5000.0, "clampm": 64},
      "rs5k_rg1k": {"rsense": 5000.0, "rg": 1000.0},
      "rs5k_rg5k": {"rsense": 5000.0, "rg": 5000.0},
      "rs5k_rg20k": {"rsense": 5000.0, "rg": 20000.0},
      "rs5k_rg5k_clamp32": {"rsense": 5000.0, "rg": 5000.0, "clampm": 32},
      "rs5k_rg1k_clamp32": {"rsense": 5000.0, "rg": 1000.0, "clampm": 32},
      "rs8k_rg5k": {"rsense": 8000.0, "rg": 5000.0},
      "rs8k_rg5k_clamp32": {"rsense": 8000.0, "rg": 5000.0, "clampm": 32},
      "rs3p5k_rg5k": {"rsense": 3500.0, "rg": 5000.0},
      "rs5k_invm8_rgc20k": {"rsense": 5000.0, "invm": 8, "rgc": 20e3},
      "rs5k_invm8_rgc20k_cgc0p01": {"rsense": 5000.0, "invm": 8, "rgc": 20e3, "cgc": "0.01p"},
      "rs5k_rg5k_invm8_rgc20k_cgc0p01": {"rsense": 5000.0, "rg": 5000.0, "invm": 8, "rgc": 20e3, "cgc": "0.01p"},
      "rs5k_cgc0p01": {"rsense": 5000.0, "cgc": "0.01p"},
      "rs5k_cgc5p": {"rsense": 5000.0, "cgc": "5p"},
    }
    # store screen variants for tran functions via global override trick:
    # startup/short take v=None and use LIM; pass overrides through v for
    # startup (deck merges LIM keys from v) -- short_item needs v too:
    R["screen_op"] = pmap(op_item, [(f"scr_op_{n}_il{il}", "tt27", il, "lim", v, {})
                                    for n, v in variants.items() for il in ("0.1m", "5m", "8m")])
    # short/startup with per-variant params: monkeypatch via closure items
    def scr_short(nv):
        n, v = nv
        # temporarily encode variant in deck by direct call replicating short_item
        extra = ("Sshort out nsh ctrl 0 swmod\nRsh nsh 0 0.1\n"
                 ".model swmod sw(vt=1.65 vh=0.1 ron=0.01 roff=1e9)\n"
                 "Vctrl ctrl 0 PULSE(0 3.3 20u 10n 10n 80u 400u)\n")
        tag = f"scr_short_{n}"
        d = deck("tt27", "0.1m", "lim", v, extra=extra)
        d += ".tran 50n 180u 0 200n\n.control\nrun\nset filetype=ascii\n"
        d += f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd) v(vpre) v(ns) v(gc)\n.endc\n.end\n"
        rc, rows = tran_run(tag, d)
        rec = {"deck": tag, "variant": n, "params": v}
        if rows:
            def avg(t0, t1, col):
                s = [r[col] for r in rows if t0 <= r[0] < t1]
                return sum(s) / len(s) if s else None
            rec.update(vout_short_V=avg(80e-6, 95e-6, 1),
                       idd_short_mA=-(avg(80e-6, 95e-6, 3) or 0) * 1e3,
                       idd_peak_mA=max(-r[3] for r in rows) * 1e3,
                       vns_short_V=avg(80e-6, 95e-6, 7), vgc_short_V=avg(80e-6, 95e-6, 9),
                       vout_final_V=avg(170e-6, 180e-6, 1))
        print(tag, rec, flush=True); return rec
    R["screen_short"] = pmap(scr_short, list(variants.items()))
    R["screen_startup"] = pmap(startup_item,
        [(f"scr_start_{n}_r10u", "tt27", "0.1m", "lim", 10, v, None)
         for n, v in variants.items()] +
        [(f"scr_start_{n}_r1u", "tt27", "0.1m", "lim", 1, v, None)
         for n, v in list(variants.items())[:4]])
    # soft-start-only comparison (vref RC), startup + short via op/short base
    R["ss_startup"] = pmap(startup_item,
        [(f"ss_start_rss{rss//1000}k_css{css}", "tt27", "0.1m", "ss", 10,
          {"rss": float(rss), "css": css}, None)
         for rss, css in ((100e3, 100e-12), (100e3, 470e-12), (470e3, 100e-12))])
    save("screen")

elif PHASE == "screen2":
    cand = {"rsense": 5000.0, "rg": 5000.0, "invm": 8, "rgc": 20e3, "cgc": "0.01p"}
    variants = {"cand_rs5k": cand,
                "cand_rs6p5k": dict(cand, rsense=6500.0),
                "cand_rs7k": dict(cand, rsense=7000.0),
                "cand_rg2k": dict(cand, rg=2000.0),
                "cand_rpre22": dict(cand, rpre=22.0),
                "cand_rpre47": dict(cand, rpre=47.0)}
    R["screen2_short"] = pmap(short_item,
        [(f"scr2_short_{n}", "tt27", "lim", 0.1, {}, v) for n, v in variants.items()])
    R["screen2_startup"] = pmap(startup_item,
        [(f"scr2_start_{n}_r{r}u", "tt27", "0.1m", "lim", r, v, None)
         for n, v in variants.items() for r in (1, 10)])
    R["screen2_ac"] = pmap(ac_item,
        [(f"scr2_ac_{c}_il{il}_{n}", c, il, "lim", v, {})
         for n, v in variants.items()
         for c, il in (("tt27", "0.05m"), ("ss105", "5m"), ("tt105", "0"))])
    R["screen2_op"] = pmap(op_item,
        [(f"scr2_op_{n}_il{il}", "tt27", il, "lim", v, {})
         for n, v in variants.items() for il in ("5m", "10m", "15m")])
    save("screen2")

elif PHASE == "screen3":
    cand = {"rsense": 5000.0, "invm": 8, "rgc": 20e3, "cgc": "0.01p"}
    variants = {}
    for rg in (500.0, 1000.0, 1500.0, 2000.0):
        variants[f"rg{rg:g}_rs5k"] = ("lim", dict(cand, rg=rg))
    variants["rg2k_rs4k"] = ("lim", dict(cand, rg=2000.0, rsense=4000.0))
    variants["rg1k_rs4k"] = ("lim", dict(cand, rg=1000.0, rsense=4000.0))
    variants["limga_rs5k"] = ("limga", dict(cand, rg=0.01))
    variants["limga_rs5k_clamp2"] = ("limga", dict(cand, rg=0.01, clampm=2))
    variants["limga_rs8k_clamp2"] = ("limga", dict(cand, rg=0.01, clampm=2, rsense=8000.0))
    R["screen3_short"] = pmap(short_item,
        [(f"scr3_short_{n}", "tt27", var, 0.1, {}, v) for n, (var, v) in variants.items()])
    R["screen3_startup"] = pmap(startup_item,
        [(f"scr3_start_{n}_r10u", "tt27", "0.1m", var, 10, v, None)
         for n, (var, v) in variants.items()])
    R["screen3_ac"] = pmap(ac_item,
        [(f"scr3_ac_{c}_il{il}_{n}", c, il, var, v, {})
         for n, (var, v) in variants.items()
         for c, il in (("tt27", "0.05m"), ("ss105", "5m"), ("tt105", "0"))])
    R["screen3_op"] = pmap(op_item,
        [(f"scr3_op_{n}_il{il}", "tt27", il, var, v, {})
         for n, (var, v) in variants.items() for il in ("5m", "10m")])
    save("screen3")

elif PHASE == "screen4":
    cand = {"rsense": 5000.0, "invm": 8, "rgc": 20e3, "cgc": "0.01p"}
    variants = {"rg1k_rs4k": ("lim", dict(cand, rg=1000.0, rsense=4000.0)),
                "rg2k_rs4k": ("lim", dict(cand, rg=2000.0, rsense=4000.0)),
                "rg1500_rs5k": ("lim", dict(cand, rg=1500.0)),
                "limga_rs5k_clamp2": ("limga", dict(cand, rg=0.01, clampm=2)),
                "limga_rs8k_clamp2": ("limga", dict(cand, rg=0.01, clampm=2, rsense=8000.0))}
    R["screen4_ac"] = pmap(ac_item,
        [(f"scr4_ac_{c}_il{il}_{n}", c, il, var, v, {})
         for n, (var, v) in variants.items()
         for c, il in (("tt27", "0.05m"), ("ss105", "5m"), ("tt105", "0"), ("ssm40", "5m"))])
    R["screen4_startup"] = pmap(startup_item,
        [(f"scr4_start_{n}_r10u", "tt27", "0.1m", var, 10, v, None)
         for n, (var, v) in variants.items()])
    R["screen4_short"] = pmap(short_item,
        [(f"scr4_short_{n}", "tt27", var, 0.1, {}, v)
         for n, (var, v) in variants.items() if var == "limga"])
    R["screen4_op"] = pmap(op_item,
        [(f"scr4_op_{n}_il{il}", "tt27", il, var, v, {})
         for n, (var, v) in variants.items() for il in ("5m", "8m", "10m")])
    save("screen4")

elif PHASE == "qual":
    # chosen LIM (lim_choice.json) vs base: AC corners, op load ceiling,
    # dropout sweep, step, noise already in noise phase for lim tt
    items = []
    for corn in CORN:
        for il in ("0", "0.05m", "0.5m", "5m"):
            items.append((f"qual_{corn}_il{il}_lim", corn, il, "lim", None, {}))
    for corn in ("tt27", "ss105"):
        for il in ("8m", "10m", "12m", "15m"):
            items.append((f"qual_{corn}_il{il}_lim", corn, il, "lim", None, {}))
            items.append((f"qual_{corn}_il{il}_base", corn, il, "base", None, {}))
    R["ac"] = pmap(ac_item, items)
    R["op"] = pmap(op_item, [(f"qual_op_{c}_il{il}_{v}", c, il, v, None, {})
                             for c in CORN for v in ("base", "lim")
                             for il in ("0", "0.1m", "5m")])
    # dropout DC sweep
    def drop(item):
        tag, corn, il, variant = item
        d = deck(corn, il, variant, None)
        d += ".dc Vdd 3.6 2.2 -0.02\n.control\nrun\nset filetype=ascii\n"
        d += f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd)\n.endc\n.end\n"
        rc, rows = tran_run(tag, d)
        pts = [(r[0], r[1], -r[3]) for r in rows]
        vnom = min(pts, key=lambda x: abs(x[0] - 3.3))[1] if pts else None
        vdrop = next((vv for vv, vo, _ in pts if vo < vnom - 0.05), None)
        rec = {"deck": tag, "corner": corn, "iload": il, "variant": variant,
               "vout_3p3_V": vnom, "vdd_at_50mV_droop_V": vdrop,
               "vout_at_3p0_V": min(pts, key=lambda x: abs(x[0] - 3.0))[1] if pts else None}
        print(tag, rec, flush=True); return rec
    R["dropout"] = pmap(drop, [(f"qual_drop_{c}_il{il}_{v}", c, il, v)
                               for c in ("tt27", "ss105", "ffm40")
                               for il in ("0.1m", "5m") for v in ("base", "lim")])
    R["step"] = pmap(step_item, [(f"qual_step_{c}_{v}_{a}to{b}", c, v, a, b)
                                 for c in ("tt27", "ss105", "ffm40")
                                 for v in ("base", "lim")
                                 for a, b in (("0.05m", "5m"), ("5m", "0.05m"), ("0", "5m"))])
    save("qual")

elif PHASE == "tran":
    items = []
    for variant in ("base", "lim"):
        for corn in ("tt27", "ss105", "ffm40"):
            for il, ramps in (("0.1m", (1, 10, 100, 1000)), ("5m", (10, 100))):
                for ramp in ramps:
                    items.append((f"start_{corn}_il{il}_{variant}_r{ramp}u",
                                  corn, il, variant, ramp, None, None))
    R["startup"] = pmap(startup_item, items)
    # prebiased output, 10u ramp
    items = []
    for variant in ("base", "lim"):
        for corn, pres in (("tt27", (1.0, 2.493, 3.3, 3.6)), ("ffm40", (3.6,))):
            for pre in pres:
                items.append((f"prebias_{corn}_{variant}_pre{pre:g}",
                              corn, "0.1m", variant, 10, None, pre))
    R["prebias"] = pmap(startup_item, items)
    # short corners + rshort sweep + MC short (lim, mismatch tt)
    R["short"] = pmap(short_item,
        [(f"short_{c}_{v}_r{r:g}", c, v, r, {}) for c in ("tt27", "ss105", "ffm40", "tt105")
         for v in ("base", "lim") for r in (0.1,)] +
        [(f"short_tt27_{v}_r{r:g}", "tt27", v, r, {}) for v in ("base", "lim")
         for r in (1.0, 10.0, 100.0)])
    R["short_mc"] = pmap(short_item,
        [(f"shortmc_tt27_lim_s{s}", "tt27", "lim", 0.1, {"mismatch": 1, "seed": s})
         for s in range(970001, 970031)] +
        [(f"shortmc_ss105_lim_s{s}", "ss105", "lim", 0.1, {"mismatch": 1, "seed": s})
         for s in range(971001, 971016)])
    summ = {}
    for corn in ("tt27", "ss105"):
        rows = [r for r in R["short_mc"] if r["corner"] == corn]
        summ[corn] = {k: stats([r.get(k) for r in rows]) for k in
                      ("idd_short_mA", "idd_peak_mA", "vout_short_V")}
        print("short_mc", corn, summ[corn]["idd_short_mA"], flush=True)
    R["short_mc_summary"] = summ
    R["brownout"] = pmap(brownout_item,
        [(f"brown_tt27_{v}_il{il}_dip{vd:g}_{td}u", "tt27", v, il, vd, td)
         for v in ("base", "lim") for il in ("0.1m", "5m")
         for vd, td in ((2.0, 50), (1.0, 50), (2.6, 10))])
    save("tran")

if PHASE == "noise2":
    R["noise"] = pmap(noise_item,
        [(f"noise2_{c}_il{il}_lim_f0", c, il, "lim", 0)
         for c in ("tt27", "ss105", "tt105") for il in ("0.1m", "5m")])
    save("noise2")
print("DONE", PHASE, "LIM=", LIM)
