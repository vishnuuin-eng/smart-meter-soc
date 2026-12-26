#!/usr/bin/env python3
"""Mission097 LDO only: divider matching (41-unit ppolyf_u), Cpre inrush /
prebias backfeed (back-to-back precharge + reverse block), tt105 zero-load
peaking tail (compensation/bleed screen). GF180 3.3V schematic only, no
layout, no AFE PVT/MC, no push, production HOLD, <=105C. Base=095 lim.
vref/bias ideal fixtures [U]; divider mis_r Pelgrom scenario [E/U]:
sigma_unit=0.081% from 095/096 scenario (0.10% at W4xL22.3u, area scaling
to W1xL135.2u); also 3x/5x worse scenarios. Passive spread scenario as 095.
Usage: run097.py <probe|screen_peak|screen_pre|div_mc|qual|tran|mc_final>
"""
import subprocess, json, math, os, re, sys, random, statistics as st
from concurrent.futures import ThreadPoolExecutor
BASE = os.environ.get("M097_BASE", os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"))
OUT = f"{BASE}/mission097_ldo"
NG = os.environ.get("NGSPICE", os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice"))
PDK = os.environ.get("GF180_NGSPICE_PDK", "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice")
PHASE = sys.argv[1] if len(sys.argv) > 1 else "probe"
CORN = {"tt27": ("typical", "res_typical", 27, 3.3),
        "ss105": ("ss", "res_ss", 105, 3.0),
        "ssm40": ("ss", "res_ss", -40, 3.0),
        "ffm40": ("ff", "res_ff", -40, 3.6),
        "ff105": ("ff", "res_ff", 105, 3.6),
        "tt105": ("typical", "res_typical", 105, 3.3)}
FIN = dict(cc=2e-12, rz=100e3, cff=10e-12, cfb=2e-12, rpre=5.0, cpre=100e-9,
           cout=150e-9, esr=0.05, bleed_r=24930.0, prem=200, cgpre=10e-12,
           rgpd=3.3e6, revm=8, cmpa=1, cmpb=2, pullm=8, divl=135.229e-6)
if os.path.exists(f"{OUT}/results/choice097.json"):
    FIN.update(json.load(open(f"{OUT}/results/choice097.json")).get("params", {}))
SIG_UNIT = 0.0010 * math.sqrt((4*22.227)/(1*135.229))  # 0.081% scenario

def hdr(corn, mismatch=0, glob=0, seed=None):
    lib, res, temp, vdd = CORN[corn]
    s = (f"m097ldo {corn}\n.include {PDK}/design.ngspice\n"
         f".param fnoicor=0\n.param sw_stat_mismatch={mismatch}\n"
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
    return {"n": len(v), "mean": st.mean(v), "sigma": sd,
            "min": min(v), "max": max(v), "median": st.median(v)}

def deck(corn, iload, v=None, ac_vdd=0, ac_vref=0, mismatch=0, glob=0,
         seed=None, vdd_src=None, extra="", vref_src=None, load_src=None,
         md=None):
    p = dict(FIN); p.update(v or {})
    vdd = CORN[corn][3]
    d = hdr(corn, mismatch, glob, seed)
    for f in ["mission049_adc_bias/blocks049.spice", "mission051_iter/blocks051.spice",
              "mission054_iter/blocks054.spice"]:
        d += f".include {BASE}/{f}\n"
    d += f".include {OUT}/src/ldo097.spice\n"
    d += vdd_src or f"Vdd vdd 0 DC {vdd} AC {ac_vdd}\n"
    d += f"Rpre vdd vsw {p['rpre']:g}\nCpre vpre 0 {p['cpre']:g}\n"
    d += "Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=2\n"
    d += vref_src or f"Vref vref 0 DC 1.216 AC {ac_vref}\n"
    prm = (f"cc={p['cc']:g} rz={p['rz']:g} cff={p['cff']:g} cfb={p['cfb']:g} "
           f"prem={p['prem']:g} cgpre={p['cgpre']:g} rgpd={p['rgpd']:g} revm={p['revm']:g} "
           f"cmpa={p['cmpa']:g} cmpb={p['cmpb']:g} pullm={p['pullm']:g} divl={p['divl']:g}")
    if md:
        prm += " " + " ".join(f"md{i+1}={md[i]:.6f}" for i in range(41))
    d += f"Xldo vref out vdd 0 pb_tail pb_fold nb_cascn vdd vsw vpre fb fbx ns gc gpre ldo097 {prm}\n"
    d += "Rfb fb fbx 0.01\n"
    d += load_src or f"Iload out 0 {iload}\n"
    d += f"Cout oc 0 {p['cout']:g}\nResr out oc {p['esr']:g}\n"
    if p.get("bleed_r"): d += f"Rbleed out 0 {p['bleed_r']:g}\n"
    d += "Dclamp 0 out dmod\n.model dmod d(is=1e-14)\n"
    d += ".nodeset v(out)=2.493 v(vpre)=3.3 v(vsw)=3.3 v(gpre)=0 v(fb)=1.216 v(fbx)=1.216\n"
    d += extra
    return d

R = {}
def save(suffix):
    json.dump(R, open(f"{OUT}/results/results097_{suffix}.json", "w"), indent=1)
    print("SAVED", suffix, flush=True)

def ac_item(item):
    tag, corn, il, v, mc = item
    kw = dict(mismatch=mc.get("mismatch", 0), glob=mc.get("glob", 0),
              seed=mc.get("seed"), md=mc.get("md"))
    out = {}
    d = deck(corn, il, v, ac_vdd=1, **kw)
    d += ".control\nop\nprint v(out) i(vdd) v(fb) v(vpre) v(gpre)\nac dec 20 10 100meg\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}_psrr.csv vm(out)\n.endc\n.end\n"
    rc, txt = run(tag + "_psrr", d); rows = csv(tag + "_psrr"); p = pp(txt)
    pts = [(r[0], -20 * math.log10(max(r[1], 1e-12))) for r in rows if r[0] > 0]
    if pts:
        band = [q for q in pts if 100 <= q[0] <= 1e7]; mn = min(band, key=lambda x: x[1])
        def at(f): return min(pts, key=lambda x: abs(math.log10(x[0] / f)))[1]
        out.update(psrr_1k_dB=at(1e3), psrr_100k_dB=at(1e5), psrr_819k_dB=at(819200),
                   psrr_min_dB=mn[1], f_min_Hz=mn[0], vout_V=p.get("v(out)"),
                   vpre_V=p.get("v(vpre)"), vgpre_V=p.get("v(gpre)"),
                   idd_uA=-p["i(vdd)"] * 1e6 if "i(vdd)" in p else None)
    d = deck(corn, il, v, ac_vref=1, **kw)
    d += ".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}_peak.csv vm(out)\n.endc\n.end\n"
    run(tag + "_peak", d); rows = csv(tag + "_peak")
    pts = [(r[0], 20 * math.log10(max(r[1], 1e-12))) for r in rows if r[0] > 0]
    if pts:
        lf = pts[0][1]; pk = max([q for q in pts if q[0] >= 100], key=lambda x: x[1])
        out.update(cl_gain_LF_dB=lf, cl_peak_dB_rel=pk[1] - lf, f_peak_Hz=pk[0])
    d = deck(corn, il, v, **kw).replace("Rfb fb fbx 0.01\n", "Vinj fb fbx DC 0 AC 1\n")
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
    rec = {"deck": tag, "corner": corn, "iload": il, "params": v,
           "mc": {k: val for k, val in mc.items() if k != "md"}, **out}
    print(tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in out.items()
                if k in ("psrr_min_dB", "pm_deg_inj", "cl_peak_dB_rel", "vout_V",
                         "idd_uA", "vpre_V", "vgpre_V")}, flush=True)
    return rec

def op_item(item):
    tag, corn, il, v, mc = item
    kw = dict(mismatch=mc.get("mismatch", 0), glob=mc.get("glob", 0),
              seed=mc.get("seed"), md=mc.get("md"))
    d = deck(corn, il, v, **kw)
    d += ".control\nop\nprint v(out) i(vdd) v(fb) v(vpre) v(vsw) v(gpre) v(ns) v(gc)\n.endc\n.end\n"
    rc, txt = run(tag, d); p = pp(txt)
    return {"deck": tag, "rc": rc, "corner": corn, "iload": il, "params": v,
            "mc": {k: val for k, val in mc.items() if k != "md"},
            "vout_V": p.get("v(out)"),
            "idd_uA": -p["i(vdd)"] * 1e6 if "i(vdd)" in p else None,
            "vfb_V": p.get("v(fb)"), "vpre_V": p.get("v(vpre)"),
            "vsw_V": p.get("v(vsw)"), "vgpre_V": p.get("v(gpre)")}

def passive_draw(seed, sig_div=None):
    """095 passive scenario, divider excluded (real units now)."""
    rng = random.Random(seed * 7919 + 95)
    def g(sig, lo=0.2, hi=5.0):
        return min(hi, max(lo, 1 + rng.gauss(0, sig)))
    # consume divider draws to keep 095 seed alignment for other passives
    _ = g(0.002, 0.9, 1.1); _ = g(0.002, 0.9, 1.1)
    return {"rz": FIN["rz"] * g(0.15), "bleed_r": FIN["bleed_r"] * g(0.15),
            "rpre": FIN["rpre"] * g(0.20), "cc": FIN["cc"] * g(0.05),
            "cfb": FIN["cfb"] * g(0.05), "cff": FIN["cff"] * g(0.05),
            "cout": FIN["cout"] * g(0.20, 0.4, 1.8), "cpre": FIN["cpre"] * g(0.20, 0.4, 1.8),
            "esr": FIN["esr"] * math.exp(rng.gauss(0, 0.5))}

def md_draw(seed, mult=1.0):
    rng = random.Random(seed * 104729 + 97)
    return [rng.gauss(0, SIG_UNIT * mult) for _ in range(41)]

def tran_deck_run(tag, d):
    rc, txt = run(tag, d); return rc, csv(tag)

def startup_item(item):
    tag, corn, il, ramp_us, v, prebias = item
    vdd = CORN[corn][3]; ramp = ramp_us * 1e-6; stop = ramp + 600e-6
    step = 20e-9 if ramp_us <= 1 else 100e-9
    tmax = 100e-9 if ramp_us <= 1 else 500e-9
    src = f"Vdd vdd 0 PWL(0 0 {ramp:g} {vdd} {stop:g} {vdd})\n"
    pre = prebias if prebias is not None else 0
    extra = f".ic v(oc)={pre:g} v(out)={pre:g} v(vpre)=0 v(vsw)=0 v(gpre)=0 v(fb)={pre*0.488:g} v(fbx)={pre*0.488:g}\n"
    d = deck(corn, il, v, vdd_src=src, extra=extra,
             vref_src=f"Vref vref 0 PWL(0 0 {ramp:g} 1.216 {stop:g} 1.216)\n")
    d += f".tran {step:g} {stop:g} 0 {tmax:g} uic\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) v(vdd) i(vdd) v(vpre) v(gpre)\n.endc\n.end\n"
    rc, rows = tran_deck_run(tag, d); rows = [r for r in rows if len(r) >= 8]
    rec = {"deck": tag, "rc": rc, "corner": corn, "iload": il, "ramp_us": ramp_us,
           "prebias_V": prebias, "params": v}
    if rows:
        fin = [r[1] for r in rows if r[0] > stop - 50e-6]
        vf = sum(fin) / len(fin) if fin else None
        idd = [-r[5] for r in rows]
        rec.update(vout_final_V=vf, vout_peak_V=max(r[1] for r in rows),
                   vout_min_V=min(r[1] for r in rows),
                   overshoot_mV=(max(r[1] for r in rows) - vf) * 1e3 if vf else None,
                   idd_peak_mA=max(idd) * 1e3, idd_min_mA=min(idd) * 1e3,
                   t_idd_peak_us=rows[idd.index(max(idd))][0] * 1e6,
                   vpre_final_V=rows[-1][7], vgpre_final_V=rows[-1][9] if len(rows[-1]) > 9 else None,
                   charge_uC=sum(0.5 * (idd[i] + idd[i-1]) * (rows[i][0] - rows[i-1][0])
                                 for i in range(1, len(rows))) * 1e6,
                   backfeed_charge_uC=sum(0.5 * (min(idd[i], 0) + min(idd[i-1], 0)) *
                                          (rows[i][0] - rows[i-1][0])
                                          for i in range(1, len(rows))) * 1e6)
        if vf:
            rec["t90_us"] = next((r[0] * 1e6 for r in rows if r[1] >= 0.9 * vf), None)
            last = [r[0] * 1e6 for r in rows if abs(r[1] - vf) > 0.010]
            rec["settle10mV_us"] = max(last) if last else 0.0
    print(tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in rec.items()
                if k in ("idd_peak_mA", "idd_min_mA", "t90_us", "settle10mV_us",
                         "overshoot_mV", "vout_final_V", "backfeed_charge_uC")}, flush=True)
    return rec

def brownout_item(item):
    tag, corn, il, vdip, tdip_us, v = item
    vdd = CORN[corn][3]
    src = (f"Vdd vdd 0 PWL(0 {vdd} 20u {vdd} 21u {vdip} {21 + tdip_us}u {vdip} "
           f"{22 + tdip_us}u {vdd} 320u {vdd})\n")
    d = deck(corn, il, v, vdd_src=src)
    d += ".tran 200n 320u 0 1u\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) v(vdd) i(vdd) v(vpre) v(gpre)\n.endc\n.end\n"
    rc, rows = tran_deck_run(tag, d); rows = [r for r in rows if len(r) >= 8]
    rec = {"deck": tag, "rc": rc, "corner": corn, "iload": il, "vdip_V": vdip,
           "tdip_us": tdip_us, "params": v}
    if rows:
        fin = [r[1] for r in rows if r[0] > 300e-6]; vf = sum(fin) / len(fin)
        rec.update(vout_final_V=vf, vout_min_V=min(r[1] for r in rows),
                   vout_peak_V=max(r[1] for r in rows),
                   idd_peak_mA=max(-r[5] for r in rows) * 1e3,
                   idd_min_mA=min(-r[5] for r in rows) * 1e3)
        last = [r[0] * 1e6 for r in rows if r[0] >= (22 + tdip_us) * 1e-6
                and abs(r[1] - vf) > 0.010]
        rec["recover10mV_us"] = (max(last) - (22 + tdip_us)) if last else 0.0
        rec["idd_peak_rec_mA"] = max(-r[5] for r in rows if r[0] >= (22 + tdip_us) * 1e-6) * 1e3
    print(tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in rec.items()
                if k in ("vout_min_V", "idd_peak_mA", "idd_min_mA", "recover10mV_us",
                         "idd_peak_rec_mA")}, flush=True)
    return rec

def short_item(item):
    tag, corn, rsh, v = item
    extra = (f"Sshort out nsh ctrl 0 swmod\nRsh nsh 0 {rsh:g}\n"
             ".model swmod sw(vt=1.65 vh=0.1 ron=0.01 roff=1e9)\n"
             "Vctrl ctrl 0 PULSE(0 3.3 20u 10n 10n 80u 400u)\n")
    d = deck(corn, "0.1m", v, extra=extra)
    d += ".tran 50n 300u 0 200n\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd) v(vpre)\n.endc\n.end\n"
    rc, rows = tran_deck_run(tag, d); rows = [r for r in rows if len(r) >= 6]
    rec = {"deck": tag, "rc": rc, "corner": corn, "rshort_ohm": rsh, "params": v}
    if rows:
        def avg(t0, t1, col):
            s = [r[col] for r in rows if t0 <= r[0] < t1]
            return sum(s) / len(s) if s else None
        rec.update(vout_pre_V=avg(15e-6, 20e-6, 1),
                   vout_short_V=avg(80e-6, 95e-6, 1),
                   idd_short_mA=-(avg(80e-6, 95e-6, 3) or 0) * 1e3,
                   idd_peak_mA=max(-r[3] for r in rows) * 1e3,
                   vout_final_V=avg(280e-6, 300e-6, 1))
        vf = rec["vout_final_V"]
        last = [r[0] * 1e6 for r in rows if vf is not None and r[0] >= 100e-6
                and abs(r[1] - vf) > 0.010]
        rec["recover10mV_us_after_release"] = (max(last) - 100) if last else 0.0
    print(tag, rec, flush=True); return rec

def step_item(item):
    tag, corn, il0, il1, v = item
    d = deck(corn, il0, v, load_src=f"Iload out 0 PULSE({il0} {il1} 5u 10n 10n 40u 80u)\n")
    d += ".tran 20n 45u 0 100n\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd)\n.endc\n.end\n"
    rc, rows = tran_deck_run(tag, d); rows = [r for r in rows if len(r) >= 4]
    rec = {"deck": tag, "rc": rc, "corner": corn, "il0": il0, "il1": il1}
    if rows:
        pre = [r[1] for r in rows if r[0] < 4.9e-6]; v0 = sum(pre[-20:]) / len(pre[-20:])
        ev = [r for r in rows if r[0] >= 5e-6]
        fin = [r[1] for r in ev[-50:]]; vf = sum(fin) / len(fin)
        rec.update(vout_pre_V=v0, vout_final_V=vf,
                   dip_mV=(min(r[1] for r in ev) - v0) * 1e3,
                   overshoot_mV=(max(r[1] for r in ev) - v0) * 1e3,
                   settle1mV_us=(max([r[0] for r in ev if abs(r[1] - vf) > 0.001],
                                     default=5e-6) - 5e-6) * 1e6)
    print(tag, rec, flush=True); return rec

# ================= phases =================
if PHASE == "probe":
    R["op"] = pmap(op_item, [(f"probe_op_{c}_il{il}", c, il, None, {})
                             for c in ("tt27", "ss105", "ffm40", "tt105")
                             for il in ("0", "0.1m", "5m")])
    R["ac"] = pmap(ac_item, [("probe_ac_tt105_il0", "tt105", "0", None, {}),
                             ("probe_ac_tt27_il0p05m", "tt27", "0.05m", None, {}),
                             ("probe_ac_ss105_il5m", "ss105", "5m", None, {})])
    R["startup"] = pmap(startup_item, [(f"probe_start_tt27_r{r}u", "tt27", "0.1m", r, None, None)
                                       for r in (1, 10)] +
                                      [("probe_prebias_tt27_pre3p6", "tt27", "0.1m", 10, None, 3.6)])
    save("probe")

elif PHASE == "screen_peak":
    # worst 095 tt105/0 passive seeds + nominal; variants scale cc/cfb/rz/bleed
    worst = [962033, 962038, 962014, 962002, 962032]
    variants = {
        "base": {},
        "cc3p": {"cc": 3e-12}, "cc4p": {"cc": 4e-12}, "cc6p": {"cc": 6e-12},
        "cfb4p": {"cfb": 4e-12}, "cfb6p": {"cfb": 6e-12},
        "rz50k": {"rz": 50e3}, "rz150k": {"rz": 150e3}, "rz200k": {"rz": 200e3},
        "bleed150u": {"bleed_r": 24930 * 100 / 150},
        "bleed200u": {"bleed_r": 24930 * 100 / 200},
        "cc4p_cfb4p": {"cc": 4e-12, "cfb": 4e-12},
        "cc4p_bleed150u": {"cc": 4e-12, "bleed_r": 24930 * 100 / 150},
        "cc3p_cfb4p_bleed150u": {"cc": 3e-12, "cfb": 4e-12, "bleed_r": 24930 * 100 / 150},
    }
    items = []
    for name, var in variants.items():
        for s in worst:
            v = passive_draw(s)
            # variant nominal replaces drawn nominal for cc/cfb/rz/bleed ratio-wise:
            for k in ("cc", "cfb", "rz", "bleed_r"):
                if k in var: v[k] = v[k] / FIN[k] * var[k]
            items.append((f"scrpeak_{name}_s{s}", "tt105", "0", v,
                          {"mismatch": 1, "seed": s, "variant": name}))
        items.append((f"scrpeak_{name}_nom_tt105", "tt105", "0", var or None,
                      {"variant": name}))
        items.append((f"scrpeak_{name}_nom_ss105il5m", "ss105", "5m", var or None,
                      {"variant": name}))
        items.append((f"scrpeak_{name}_nom_tt27il0p05m", "tt27", "0.05m", var or None,
                      {"variant": name}))
    R["screen_peak"] = pmap(ac_item, items)
    summ = {}
    for name in variants:
        rows = [r for r in R["screen_peak"] if r["mc"].get("variant") == name]
        w = [r for r in rows if "seed" in r["mc"]]
        nom = [r for r in rows if "seed" not in r["mc"]]
        summ[name] = {"worst_peak_dB": max(r["cl_peak_dB_rel"] for r in w),
                      "worst_pm_deg": min(r["pm_deg_inj"] for r in w if r["pm_deg_inj"]),
                      "nom_peak_max_dB": max(r["cl_peak_dB_rel"] for r in nom),
                      "nom_psrr_min_dB": min(r["psrr_min_dB"] for r in nom),
                      "nom_idd_max_uA": max(r["idd_uA"] for r in nom)}
        print(name, {k: round(x, 2) for k, x in summ[name].items()}, flush=True)
    R["summary"] = summ; save("screen_peak")

elif PHASE == "screen_peak2":
    worst = [962033, 962038, 962014]
    variants = {
        "cfb4p": {"cfb": 4e-12}, "cfb6p": {"cfb": 6e-12}, "cfb10p": {"cfb": 10e-12},
        "cc3p_cfb6p": {"cc": 3e-12, "cfb": 6e-12},
        "cfb6p_bleed150u": {"cfb": 6e-12, "bleed_r": 24930 * 100 / 150},
        "div27u_cfb2p": {"divl": 26.6e-6},
        "div27u_cfb4p": {"divl": 26.6e-6, "cfb": 4e-12},
        "div67u_cfb4p": {"divl": 67e-6, "cfb": 4e-12},
        "div27u_cc3p_cfb4p": {"divl": 26.6e-6, "cc": 3e-12, "cfb": 4e-12},
    }
    items = []
    for name, var in variants.items():
        for s in worst:
            v = passive_draw(s)
            for k in ("cc", "cfb", "rz", "bleed_r"):
                if k in var: v[k] = v[k] / FIN[k] * var[k]
            if "divl" in var: v["divl"] = var["divl"]
            items.append((f"scrpeak2_{name}_s{s}", "tt105", "0", v,
                          {"mismatch": 1, "seed": s, "variant": name}))
        items.append((f"scrpeak2_{name}_nom_tt105", "tt105", "0", var,
                      {"variant": name}))
        items.append((f"scrpeak2_{name}_nom_ss105il5m", "ss105", "5m", var,
                      {"variant": name}))
    R["screen_peak2"] = pmap(ac_item, items)
    summ = {}
    for name in variants:
        rows = [r for r in R["screen_peak2"] if r["mc"].get("variant") == name]
        w = [r for r in rows if "seed" in r["mc"]]
        nom = [r for r in rows if "seed" not in r["mc"]]
        summ[name] = {"worst_peak_dB": max(r["cl_peak_dB_rel"] for r in w),
                      "worst_pm_deg": min(r["pm_deg_inj"] for r in w if r["pm_deg_inj"]),
                      "nom_peak_max_dB": max(r["cl_peak_dB_rel"] for r in nom),
                      "nom_psrr_min_dB": min(r["psrr_min_dB"] for r in nom),
                      "nom_idd_max_uA": max(r["idd_uA"] for r in nom),
                      "nom_vout": [r["vout_V"] for r in nom]}
        print(name, {k: (round(x, 2) if isinstance(x, float) else x)
                     for k, x in summ[name].items()}, flush=True)
    R["summary"] = summ; save("screen_peak2")

elif PHASE == "screen_peak3":
    worst = [962033, 962038, 962014]
    variants = {
        "cc3p_cfb6p": {"cc": 3e-12, "cfb": 6e-12},
        "cc4p_cfb6p": {"cc": 4e-12, "cfb": 6e-12},
        "cc3p_cfb8p": {"cc": 3e-12, "cfb": 8e-12},
        "cc4p_cfb8p": {"cc": 4e-12, "cfb": 8e-12},
        "cc3p_cfb6p_rz150k": {"cc": 3e-12, "cfb": 6e-12, "rz": 150e3},
        "cc3p_cfb6p_bleed150u": {"cc": 3e-12, "cfb": 6e-12, "bleed_r": 24930*100/150},
        "div67u_cc3p_cfb6p": {"divl": 67e-6, "cc": 3e-12, "cfb": 6e-12},
    }
    items = []
    for name, var in variants.items():
        for s in worst:
            v = passive_draw(s)
            for k in ("cc", "cfb", "rz", "bleed_r"):
                if k in var: v[k] = v[k] / FIN[k] * var[k]
            if "divl" in var: v["divl"] = var["divl"]
            items.append((f"scrpeak3_{name}_s{s}", "tt105", "0", v,
                          {"mismatch": 1, "seed": s, "variant": name}))
        items.append((f"scrpeak3_{name}_nom_tt105", "tt105", "0", var,
                      {"variant": name}))
        items.append((f"scrpeak3_{name}_nom_ss105il5m", "ss105", "5m", var,
                      {"variant": name}))
    R["screen_peak3"] = pmap(ac_item, items)
    summ = {}
    for name in variants:
        rows = [r for r in R["screen_peak3"] if r["mc"].get("variant") == name]
        w = [r for r in rows if "seed" in r["mc"]]
        nom = [r for r in rows if "seed" not in r["mc"]]
        summ[name] = {"worst_peak_dB": max(r["cl_peak_dB_rel"] for r in w),
                      "worst_pm_deg": min(r["pm_deg_inj"] for r in w if r["pm_deg_inj"]),
                      "nom_peak_max_dB": max(r["cl_peak_dB_rel"] for r in nom),
                      "nom_psrr_min_dB": min(r["psrr_min_dB"] for r in nom),
                      "nom_idd_max_uA": max(r["idd_uA"] for r in nom),
                      "nom_vout": [r["vout_V"] for r in nom]}
        print(name, {k: (round(x, 2) if isinstance(x, float) else x)
                     for k, x in summ[name].items()}, flush=True)
    R["summary"] = summ; save("screen_peak3")

elif PHASE == "screen_pre":
    variants = {
        "prem200_cg10p_rg3p3m": {},
        "prem100_cg10p_rg3p3m": {"prem": 100},
        "prem400_cg10p_rg3p3m": {"prem": 400},
        "prem200_cg5p_rg3p3m": {"cgpre": 5e-12},
        "prem200_cg20p_rg3p3m": {"cgpre": 20e-12},
        "prem200_cg10p_rg1m": {"rgpd": 1e6},
        "prem200_cg10p_rg10m": {"rgpd": 10e6},
        "prem200_cg20p_rg10m": {"cgpre": 20e-12, "rgpd": 10e6},
        "prem400_cg20p_rg10m": {"prem": 400, "cgpre": 20e-12, "rgpd": 10e6},
        "prem200_cg10p_rg3p3m_revm32": {"revm": 32},
    }
    items = []
    for name, var in variants.items():
        items.append((f"scrpre_start_{name}_r1u", "tt27", "0.1m", 1, var or None, None))
        items.append((f"scrpre_start_{name}_r10u", "tt27", "0.1m", 10, var or None, None))
        items.append((f"scrpre_prebias_{name}", "tt27", "0.1m", 10, var or None, 3.6))
    R["startup"] = pmap(startup_item, items)
    R["op"] = pmap(op_item, [(f"scrpre_op_{n}_il{il}", "tt27", il, v or None, {"variant": n})
                             for n, v in variants.items() for il in ("0", "5m")])
    R["brownout"] = pmap(brownout_item,
        [(f"scrpre_brown_{n}_dip1", "tt27", "0.1m", 1.0, 50, v or None)
         for n, v in variants.items()])
    save("screen_pre")

elif PHASE == "screen_cmp":
    variants = {"cmpb1": {"cmpb": 1}, "cmpb2x": {"cmpb": 2}, "cmpb2base": {},
                "cmpb8": {"cmpb": 8}, "cmpb16": {"cmpb": 16},
                "cmpb4_pull32": {"pullm": 32}, "cmpb8_pull32": {"cmpb": 8, "pullm": 32},
                "cmpb4_cg5p": {"cgpre": 5e-12}}
    R["brownout"] = pmap(brownout_item,
        [(f"scrcmp_brown_{n}_dip1", "tt27", "0.1m", 1.0, 50, v or None)
         for n, v in variants.items()])
    R["startup"] = pmap(startup_item,
        [(f"scrcmp_start_{n}_r1u", "tt27", "0.1m", 1, v or None, None)
         for n, v in variants.items()] +
        [(f"scrcmp_prebias_{n}", "tt27", "0.1m", 10, v or None, 3.6)
         for n, v in variants.items()])
    R["op"] = pmap(op_item, [(f"scrcmp_op_{n}_il{il}", "tt27", il, v or None, {"variant": n})
                             for n, v in variants.items() for il in ("0", "5m")])
    save("screen_cmp")

elif PHASE == "div_mc":
    items = []
    for mult, n, seed0 in ((1.0, 80, 970001), (3.0, 40, 971001), (5.0, 40, 972001)):
        for i in range(n):
            s = seed0 + i
            items.append((f"divmc_x{mult:g}_s{s}", "tt27", "0.1m", None,
                          {"mismatch": 1, "glob": 1, "seed": s, "mult": mult,
                           "md": md_draw(s, mult)}))
    for corn in CORN:
        items.append((f"divnom_{corn}", corn, "0.1m", None, {"group": "nominal"}))
    R["div_mc"] = pmap(op_item, items)
    summ = {}
    for mult in (1.0, 3.0, 5.0):
        rows = [r for r in R["div_mc"] if r["mc"].get("mult") == mult]
        summ[f"x{mult:g}"] = {"vout_V": stats([r["vout_V"] for r in rows]),
                              "idd_uA": stats([r["idd_uA"] for r in rows])}
        print(mult, summ[f"x{mult:g}"]["vout_V"], flush=True)
    R["summary"] = summ; R["sig_unit"] = SIG_UNIT; save("div_mc")

elif PHASE == "qual":
    items = [(f"qual_{c}_il{il}", c, il, None, {})
             for c in CORN for il in ("0", "0.05m", "0.5m", "5m")]
    R["ac"] = pmap(ac_item, items)
    R["op"] = pmap(op_item, [(f"qual_op_{c}_il{il}", c, il, None, {})
                             for c in CORN for il in ("0", "0.1m", "5m", "10m")])
    def drop(item):
        tag, corn, il = item
        d = deck(corn, il, None)
        d += ".dc Vdd 3.6 2.2 -0.02\n.control\nrun\nset filetype=ascii\n"
        d += f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd) v(vpre)\n.endc\n.end\n"
        rc, rows = tran_deck_run(tag, d)
        pts = [(r[0], r[1]) for r in rows if len(r) >= 2]
        vnom = min(pts, key=lambda x: abs(x[0] - 3.3))[1] if pts else None
        vdrop = next((vv for vv, vo in pts if vo < vnom - 0.05), None)
        rec = {"deck": tag, "corner": corn, "iload": il, "vout_3p3_V": vnom,
               "vdd_at_50mV_droop_V": vdrop}
        print(tag, rec, flush=True); return rec
    R["dropout"] = pmap(drop, [(f"qual_drop_{c}_il{il}", c, il)
                               for c in ("tt27", "ss105", "ffm40") for il in ("0.1m", "5m")])
    R["step"] = pmap(step_item, [(f"qual_step_{c}_{a}to{b}", c, a, b, None)
                                 for c in ("tt27", "ss105", "ffm40")
                                 for a, b in (("0.05m", "5m"), ("5m", "0.05m"))])
    save("qual")

elif PHASE == "tran":
    items = []
    for corn in ("tt27", "ss105", "ffm40"):
        for il, ramps in (("0.1m", (1, 10, 100, 1000)), ("5m", (10, 100))):
            for ramp in ramps:
                items.append((f"start_{corn}_il{il}_r{ramp}u", corn, il, ramp, None, None))
    R["startup"] = pmap(startup_item, items)
    items = []
    for corn, pres in (("tt27", (1.0, 2.493, 3.3, 3.6)), ("ffm40", (3.6,)), ("ss105", (3.3,))):
        for pre in pres:
            items.append((f"prebias_{corn}_pre{pre:g}", corn, "0.1m", 10, None, pre))
            items.append((f"prebias_{corn}_pre{pre:g}_r1u", corn, "0.1m", 1, None, pre))
    R["prebias"] = pmap(startup_item, items)
    R["short"] = pmap(short_item, [(f"short_{c}_r0p1", c, 0.1, None)
                                   for c in ("tt27", "ss105", "ffm40", "tt105")])
    R["brownout"] = pmap(brownout_item,
        [(f"brown_tt27_il{il}_dip{vd:g}_{td}u", "tt27", il, vd, td, None)
         for il in ("0.1m", "5m") for vd, td in ((2.0, 50), (1.0, 50), (2.6, 10))])
    save("tran")

elif PHASE == "mc_final":
    # tt105 zero-load peaking MC with final compensation + divider units
    items = []
    for i in range(50):
        s = 973001 + i
        items.append((f"mcf_tt105_il0_s{s}", "tt105", "0", passive_draw(s),
                      {"mismatch": 1, "glob": 1, "seed": s, "md": md_draw(s)}))
    for i in range(30):
        s = 974001 + i
        items.append((f"mcf_ss105_il5m_s{s}", "ss105", "5m", passive_draw(s),
                      {"mismatch": 1, "glob": 1, "seed": s, "md": md_draw(s)}))
    R["mc_ac"] = pmap(ac_item, items)
    summ = {}
    for corn in ("tt105", "ss105"):
        rows = [r for r in R["mc_ac"] if r["corner"] == corn]
        summ[corn] = {k: stats([r.get(k) for r in rows]) for k in
                      ("vout_V", "idd_uA", "psrr_min_dB", "cl_peak_dB_rel", "pm_deg_inj")}
        print(corn, {k: (round(v["min"], 2), round(v["max"], 2)) if v.get("n") else None
                     for k, v in summ[corn].items()}, flush=True)
    R["summary"] = summ; save("mc_final")
elif PHASE == "final_check":
    variants = {"base": None, "pull32": {"pullm": 32},
                "pull32_cg2p": {"pullm": 32, "cgpre": 2e-12},
                "cmpb1_pull32": {"cmpb": 1, "pullm": 32}}
    R["brownout"] = pmap(brownout_item,
        [(f"fin_brown_{n}_dip26", "tt27", "0.1m", 2.6, 10, v) for n, v in variants.items()] +
        [(f"fin_brown_{n}_dip1il5", "tt27", "5m", 1.0, 50, v) for n, v in variants.items()])
    R["startup_cold"] = pmap(startup_item,
        [(f"fin_start_ssm40_il{il}_r10u", "ssm40", il, 10, None, None)
         for il in ("0", "0.1m", "5m")] +
        [(f"fin_start_ssm40_il0_r1u", "ssm40", "0", 1, None, None)])
    save("final_check")

print("DONE", PHASE, "FIN=", FIN)
