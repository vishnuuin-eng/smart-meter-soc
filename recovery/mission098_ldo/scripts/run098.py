#!/usr/bin/env python3
"""Mission098 LDO brownout/latch only: add/resize transistors in the
reverse-block comparator / gpre drive. GF180 3.3V schematic only, layout
gated, production HOLD, no push, <=105C. Base = Mission097 final candidate
(cc3p/cfb6p/rz150k/prem100/cgpre5p, cmpa1/cmpb2/pullm8).
Retained 097 failures targeted: brownout backfeed -23..-35mA + 3 brownout
timeouts; degenerate DC OP latch (gpre high, precharge switch off, vout~0)
in 16/80 divider-MC samples + qual ssm40/0mA.
Usage: run098.py <diag|screen|screen2|final|probe>
Env: M098_BASE, NGSPICE, GF180_NGSPICE_PDK, M098_TIMEOUT (s/deck, def 120)
"""
import subprocess, json, math, os, re, sys, random, statistics as st
from concurrent.futures import ThreadPoolExecutor
BASE = os.environ.get("M098_BASE", os.path.expanduser(
    "~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"))
OUT = f"{BASE}/mission098_ldo"
NG = os.environ.get("NGSPICE", os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice"))
PDK = os.environ.get("GF180_NGSPICE_PDK", "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice")
TIMEOUT = int(os.environ.get("M098_TIMEOUT", "120"))
PHASE = sys.argv[1] if len(sys.argv) > 1 else "probe"
CORN = {"tt27": ("typical", "res_typical", 27, 3.3),
        "ss105": ("ss", "res_ss", 105, 3.0),
        "ssm40": ("ss", "res_ss", -40, 3.0),
        "ffm40": ("ff", "res_ff", -40, 3.6),
        "ff105": ("ff", "res_ff", 105, 3.6),
        "tt105": ("typical", "res_typical", 105, 3.3)}
# 097 final candidate (choice097 + subckt defaults)
FIN = dict(cc=3e-12, rz=150e3, cff=10e-12, cfb=6e-12, rpre=5.0, cpre=100e-9,
           cout=150e-9, esr=0.05, bleed_r=24930.0, prem=100, cgpre=5e-12,
           rgpd=3.3e6, revm=8, revl=0.5e-6, cmpa=1, cmpb=2, pullm=8,
           divl=135.229e-6, tailm=2, cmpw=2e-6, cmpl=2e-6, loadm=1,
           invpm=1, invpl=2e-6, invnm=1, invnl=2e-6,
           pdm=1e-4, pdw=1e-6, pdl=20e-6, hysm=1e-4, hysw=1e-6, hysl=20e-6,
           alnm=1e-4, alnw=1e-6, alnl=20e-6,
           pdnbm=1e-4, pdbm=1e-4, pdbw=2e-6, pdbl=2e-6, pddm=1e-4, pdgrm=1e-4, pdgrl=50e-6, pdgcm=1e-4)
if os.path.exists(f"{OUT}/results/choice098.json"):
    FIN.update(json.load(open(f"{OUT}/results/choice098.json")).get("params", {}))
SIG_UNIT = 0.0010 * math.sqrt((4*22.227)/(1*135.229))
EXT = ("rpre", "cpre", "cout", "esr", "bleed_r")
SUBP = [k for k in FIN if k not in EXT]

def hdr(corn, mismatch=0, glob=0, seed=None):
    lib, res, temp, vdd = CORN[corn]
    s = (f"m098ldo {corn}\n.include {PDK}/design.ngspice\n"
         f".param fnoicor=0\n.param sw_stat_mismatch={mismatch}\n"
         f".param sw_stat_global={glob}\n"
         f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {res}\n"
         f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n")
    if seed is not None: s += f".options seed={seed}\n"
    return s

def run(name, deck):
    os.makedirs(f"{OUT}/decks", exist_ok=True)
    os.makedirs(f"{OUT}/logs", exist_ok=True); os.makedirs(f"{OUT}/raw", exist_ok=True)
    open(f"{OUT}/decks/{name}.spice", "w").write(deck)
    if os.path.exists(f"{OUT}/logs/{name}.log"):
        return 0, open(f"{OUT}/logs/{name}.log").read()
    try:
        r = subprocess.run([NG, "-b", f"{OUT}/decks/{name}.spice"],
                           capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        open(f"{OUT}/logs/{name}.log", "w").write(f"TIMEOUT {TIMEOUT}s\n")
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
            re.finditer(r"^([vi]\([a-z0-9_.]+\)|[a-z0-9_.]+)\s*=\s*([-\d.e+]+)", txt, re.M)}

def pmap(fn, items, w=3):
    with ThreadPoolExecutor(max_workers=w) as ex: return list(ex.map(fn, items))

def stats(vals):
    v = [x for x in vals if x is not None and math.isfinite(x)]
    if not v: return {"n": 0}
    return {"n": len(v), "mean": st.mean(v),
            "sigma": st.stdev(v) if len(v) > 1 else 0.0,
            "min": min(v), "max": max(v), "median": st.median(v)}

def deck(corn, iload, v=None, ac_vdd=0, ac_vref=0, mismatch=0, glob=0,
         seed=None, vdd_src=None, extra="", vref_src=None, load_src=None, md=None):
    p = dict(FIN); p.update(v or {})
    vdd = CORN[corn][3]
    d = hdr(corn, mismatch, glob, seed)
    for f in ["mission049_adc_bias/blocks049.spice", "mission051_iter/blocks051.spice",
              "mission054_iter/blocks054.spice"]:
        dep = f"{OUT}/deps/{f.split('/')[-1]}"
        d += f".include {dep if os.path.exists(dep) else BASE + '/' + f}\n"
    d += f".include {OUT}/src/ldo098.spice\n"
    d += vdd_src or f"Vdd vdd 0 DC {vdd} AC {ac_vdd}\n"
    d += f"Rpre vdd vsw {p['rpre']:g}\nCpre vpre 0 {p['cpre']:g}\n"
    d += "Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=2\n"
    d += vref_src or f"Vref vref 0 DC 1.216 AC {ac_vref}\n"
    prm = " ".join(f"{k}={p[k]:g}" for k in SUBP)
    if md: prm += " " + " ".join(f"md{i+1}={md[i]:.6f}" for i in range(41))
    d += f"Xldo vref out vdd 0 pb_tail pb_fold nb_cascn vdd vsw vpre fb fbx ns gc gpre ldo098 {prm}\n"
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
    os.makedirs(f"{OUT}/results", exist_ok=True)
    json.dump(R, open(f"{OUT}/results/results098_{suffix}.json", "w"), indent=1)
    print("SAVED", suffix, flush=True)

INT = ["v(out)", "i(vdd)", "v(vpre)", "v(vsw)", "v(gpre)", "v(xldo.cout2)",
       "v(xldo.gdrv)", "v(xldo.na)", "v(xldo.nb)", "v(xldo.body)",
       "v(xldo.cn1)", "v(xldo.tail)", "v(fb)", "v(ns)", "v(gc)"]
def op_item(item):
    tag, corn, il, v, mc = item
    kw = dict(mismatch=mc.get("mismatch", 0), glob=mc.get("glob", 0),
              seed=mc.get("seed"), md=mc.get("md"))
    d = deck(corn, il, v, **kw)
    d += ".control\nop\nprint " + " ".join(INT) + "\n.endc\n.end\n"
    rc, txt = run(tag, d); p = pp(txt)
    rec = {"deck": tag, "rc": rc, "corner": corn, "iload": il, "params": v,
           "mc": {k: val for k, val in mc.items() if k != "md"},
           "vout_V": p.get("v(out)"),
           "idd_uA": -p["i(vdd)"]*1e6 if "i(vdd)" in p else None,
           "vpre_V": p.get("v(vpre)"), "vsw_V": p.get("v(vsw)"),
           "vgpre_V": p.get("v(gpre)"), "cout2_V": p.get("v(xldo.cout2)"),
           "gdrv_V": p.get("v(xldo.gdrv)"), "na_V": p.get("v(xldo.na)"),
           "nb_V": p.get("v(xldo.nb)"), "body_V": p.get("v(xldo.body)"),
           "cn1_V": p.get("v(xldo.cn1)"), "tail_V": p.get("v(xldo.tail)")}
    rec["latch"] = bool(rec["vout_V"] is not None and rec["vout_V"] < 1.0)
    print(tag, {k: (round(x, 4) if isinstance(x, float) else x) for k, x in rec.items()
                if k in ("vout_V", "idd_uA", "vpre_V", "vgpre_V", "cout2_V",
                         "gdrv_V", "na_V", "nb_V", "latch")}, flush=True)
    return rec

def ac_item(item):
    tag, corn, il, v, mc = item
    kw = dict(mismatch=mc.get("mismatch", 0), glob=mc.get("glob", 0),
              seed=mc.get("seed"), md=mc.get("md"))
    out = {}
    d = deck(corn, il, v, ac_vdd=1, **kw)
    d += ".control\nop\nprint v(out) i(vdd) v(vpre) v(gpre)\nac dec 20 10 100meg\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}_psrr.csv vm(out)\n.endc\n.end\n"
    rc, txt = run(tag+"_psrr", d); rows = csv(tag+"_psrr"); p = pp(txt)
    pts = [(r[0], -20*math.log10(max(r[1], 1e-12))) for r in rows if r[0] > 0]
    if pts:
        band = [q for q in pts if 100 <= q[0] <= 1e7]; mn = min(band, key=lambda x: x[1])
        def at(f): return min(pts, key=lambda x: abs(math.log10(x[0]/f)))[1]
        out.update(psrr_1k_dB=at(1e3), psrr_100k_dB=at(1e5), psrr_819k_dB=at(819200),
                   psrr_min_dB=mn[1], f_min_Hz=mn[0], vout_V=p.get("v(out)"),
                   vpre_V=p.get("v(vpre)"), vgpre_V=p.get("v(gpre)"),
                   idd_uA=-p["i(vdd)"]*1e6 if "i(vdd)" in p else None)
    d = deck(corn, il, v, ac_vref=1, **kw)
    d += f".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\nwrdata {OUT}/raw/{tag}_peak.csv vm(out)\n.endc\n.end\n"
    run(tag+"_peak", d); rows = csv(tag+"_peak")
    pts = [(r[0], 20*math.log10(max(r[1], 1e-12))) for r in rows if r[0] > 0]
    if pts:
        lf = pts[0][1]; pk = max([q for q in pts if q[0] >= 100], key=lambda x: x[1])
        out.update(cl_gain_LF_dB=lf, cl_peak_dB_rel=pk[1]-lf, f_peak_Hz=pk[0])
    d = deck(corn, il, v, **kw).replace("Rfb fb fbx 0.01\n", "Vinj fb fbx DC 0 AC 1\n")
    d += f".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\nwrdata {OUT}/raw/{tag}_loop.csv vr(fbx) vi(fbx) vr(fb) vi(fb)\n.endc\n.end\n"
    run(tag+"_loop", d); rows = csv(tag+"_loop"); pts = []
    for r in rows:
        if r[0] <= 0: continue
        a, b, c, dd = r[1], r[3], r[5], r[7]; den = c*c+dd*dd
        if den == 0: continue
        tr = -(a*c+b*dd)/den; ti = -(b*c-a*dd)/den
        pts.append((r[0], abs(complex(tr, ti)), math.degrees(math.atan2(ti, tr))))
    cross = []
    for i in range(1, len(pts)):
        if pts[i-1][1] >= 1 > pts[i][1]:
            f0, m0, p0 = pts[i-1]; f1, m1, p1 = pts[i]
            t = math.log(m0)/math.log(m0/m1)
            cross.append([f0*(f1/f0)**t, 180+(p0+(p1-p0)*t)])
    out.update(loop_T0_dB=20*math.log10(pts[0][1]) if pts else None,
               ugb_Hz=cross[0][0] if cross else None,
               pm_deg_inj=cross[0][1] if cross else None, n_cross=len(cross))
    rec = {"deck": tag, "corner": corn, "iload": il, "params": v,
           "mc": {k: val for k, val in mc.items() if k != "md"}, **out}
    print(tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in out.items()
                if k in ("psrr_min_dB", "pm_deg_inj", "cl_peak_dB_rel", "vout_V", "idd_uA")},
          flush=True)
    return rec

def md_draw(seed, mult=1.0):
    rng = random.Random(seed*104729+97)
    return [rng.gauss(0, SIG_UNIT*mult) for _ in range(41)]

def startup_item(item):
    tag, corn, il, ramp_us, v, prebias = item
    vdd = CORN[corn][3]; ramp = ramp_us*1e-6; stop = ramp+600e-6
    step = 20e-9 if ramp_us <= 1 else 100e-9
    tmax = 100e-9 if ramp_us <= 1 else 500e-9
    src = f"Vdd vdd 0 PWL(0 0 {ramp:g} {vdd} {stop:g} {vdd})\n"
    pre = prebias if prebias is not None else 0
    extra = (f".ic v(oc)={pre:g} v(out)={pre:g} v(vpre)=0 v(vsw)=0 v(gpre)=0 "
             f"v(fb)={pre*0.488:g} v(fbx)={pre*0.488:g}\n")
    d = deck(corn, il, v, vdd_src=src, extra=extra,
             vref_src=f"Vref vref 0 PWL(0 0 {ramp:g} 1.216 {stop:g} 1.216)\n")
    d += f".tran {step:g} {stop:g} 0 {tmax:g} uic\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) v(vdd) i(vdd) v(vpre) v(gpre)\n.endc\n.end\n"
    rc, txt = run(tag, d); rows = [r for r in csv(tag) if len(r) >= 10]
    rec = {"deck": tag, "rc": rc, "corner": corn, "iload": il, "ramp_us": ramp_us,
           "prebias_V": prebias, "params": v}
    if rows:
        fin = [r[1] for r in rows if r[0] > stop-50e-6]
        vf = sum(fin)/len(fin) if fin else None
        idd = [-r[5] for r in rows]
        rec.update(vout_final_V=vf, vout_peak_V=max(r[1] for r in rows),
                   overshoot_mV=(max(r[1] for r in rows)-vf)*1e3 if vf else None,
                   idd_peak_mA=max(idd)*1e3, idd_min_mA=min(idd)*1e3,
                   backfeed_charge_uC=sum(0.5*(min(idd[i],0)+min(idd[i-1],0))*
                       (rows[i][0]-rows[i-1][0]) for i in range(1, len(rows)))*1e6)
        if vf:
            last = [r[0]*1e6 for r in rows if abs(r[1]-vf) > 0.010]
            rec["settle10mV_us"] = max(last) if last else 0.0
    print(tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in rec.items()
                if k in ("idd_peak_mA", "idd_min_mA", "settle10mV_us", "vout_final_V")},
          flush=True)
    return rec

def brownout_item(item):
    # vdip given as drop below nominal vdd
    tag, corn, il, drop, tdip_us, v = item
    vdd = CORN[corn][3]; vdip = vdd-drop
    src = (f"Vdd vdd 0 PWL(0 {vdd} 20u {vdd} 21u {vdip} {21+tdip_us}u {vdip} "
           f"{22+tdip_us}u {vdd} 200u {vdd})\n")
    d = deck(corn, il, v, vdd_src=src)
    d += ".tran 100n 200u 0 500n\n.control\nrun\nset filetype=ascii\n"
    d += (f"wrdata {OUT}/raw/{tag}.csv v(out) v(vdd) i(vdd) v(vpre) v(gpre) "
          f"v(xldo.cout2) v(xldo.gdrv) v(vsw)\n.endc\n.end\n")
    rc, txt = run(tag, d); rows = [r for r in csv(tag) if len(r) >= 16]
    rec = {"deck": tag, "rc": rc, "corner": corn, "iload": il, "vdip_V": vdip,
           "drop_V": drop, "tdip_us": tdip_us, "params": v}
    if rows:
        # cols: 0 t,1 out,3 vdd,5 ivdd,7 vpre,9 gpre,11 cout2,13 gdrv,15 vsw
        fin = [r[1] for r in rows if r[0] > 180e-6]; vf = sum(fin)/len(fin)
        pre = [r[1] for r in rows if r[0] < 19e-6]
        idd = [-r[5] for r in rows]
        dip = [r for r in rows if 20e-6 <= r[0] <= (22+tdip_us)*1e-6]
        rec.update(vout_pre_V=sum(pre[-20:])/len(pre[-20:]) if pre else None,
                   vout_final_V=vf, vout_min_V=min(r[1] for r in rows),
                   vout_peak_V=max(r[1] for r in rows),
                   idd_peak_mA=max(idd)*1e3, idd_min_mA=min(idd)*1e3,
                   t_idd_min_us=rows[idd.index(min(idd))][0]*1e6,
                   backfeed_charge_uC=sum(0.5*(min(idd[i],0)+min(idd[i-1],0))*
                       (rows[i][0]-rows[i-1][0]) for i in range(1, len(rows)))*1e6,
                   gpre_max_dip_V=max(r[9] for r in dip) if dip else None,
                   cout2_max_dip_V=max(r[11] for r in dip) if dip else None,
                   vpre_min_dip_V=min(r[7] for r in dip) if dip else None)
        for name, col, thr in (("t_cout2_1p65_us", 11, 1.65), ("t_gpre_1p65_us", 9, 1.65),
                               ("t_gpre_2p5_us", 9, 2.5)):
            rec[name] = next((r[0]*1e6 for r in rows if r[0] >= 20e-6 and r[col] >= thr), None)
        last = [r[0]*1e6 for r in rows if r[0] >= (22+tdip_us)*1e-6 and abs(r[1]-vf) > 0.010]
        rec["recover10mV_us"] = (max(last)-(22+tdip_us)) if last else 0.0
        rec["idd_peak_rec_mA"] = max(-r[5] for r in rows if r[0] >= (22+tdip_us)*1e-6)*1e3
    print(tag, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in rec.items()
                if k in ("vout_pre_V", "vout_min_V", "idd_min_mA", "backfeed_charge_uC",
                         "t_cout2_1p65_us", "t_gpre_1p65_us", "recover10mV_us", "rc")},
          flush=True)
    return rec

BROWN_SCREEN = [("tt27", "0.1m", 0.7, 10), ("tt27", "5m", 0.7, 10)]
def brown_items(variants, cases=BROWN_SCREEN, prefix="br"):
    items = []
    for name, var in variants.items():
        for corn, il, drop, td in cases:
            items.append((f"{prefix}_{name}_{corn}_il{il}_drop{drop:g}_{td}u",
                          corn, il, drop, td, var or None))
    return items

def op_latch_items(variants, prefix="op"):
    items = []
    for name, var in variants.items():
        for corn in CORN:
            for il in ("0", "0.1m", "5m"):
                items.append((f"{prefix}_{name}_{corn}_il{il}", corn, il, var or None,
                              {"variant": name}))
    return items

def summ_variants(rows, variants):
    s = {}
    for name in variants:
        br = [r for r in rows.get("brownout", []) if f"_{name}_" in r["deck"]]
        op = [r for r in rows.get("op", []) if r["mc"].get("variant") == name]
        s[name] = {
            "brown_worst_idd_min_mA": min([r["idd_min_mA"] for r in br if "idd_min_mA" in r], default=None),
            "brown_worst_charge_uC": min([r["backfeed_charge_uC"] for r in br if "backfeed_charge_uC" in r], default=None),
            "brown_timeouts": sum(1 for r in br if r["rc"] != 0),
            "brown_vout_pre_min_V": min([r["vout_pre_V"] for r in br if r.get("vout_pre_V") is not None], default=None),
            "op_latch_n": sum(1 for r in op if r.get("latch")),
            "op_n": len(op),
            "op_idd_max_uA": max([r["idd_uA"] for r in op if r.get("idd_uA") is not None], default=None)}
        print(name, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in s[name].items()}, flush=True)
    return s

# ================= phases =================
if PHASE == "diag":
    # reproduce 097 latch + brownout, internal nodes
    R["op"] = pmap(op_item, op_latch_items({"base097": {}}, "diagop"))
    R["brownout"] = pmap(brownout_item, brown_items({"base097": {}}, cases=BROWN_SCREEN+[("tt27","5m",2.3,50),("tt27","0.1m",2.3,50)], prefix="diagbr"))
    R["summary"] = summ_variants(R, {"base097": {}}); save("diag")

elif PHASE == "screen":
    variants = {
        "base097": {},
        # anti-latch gpre pulldown gated vsw, weak->strong
        "pd_l20": {"pdm": 1},
        "pd_l5": {"pdm": 1, "pdl": 5e-6},
        "pd_w2l5": {"pdm": 1, "pdw": 2e-6, "pdl": 5e-6},
        # earlier comparator trip + anti-latch to protect normal OP
        "cmpb1_pull32": {"cmpb": 1, "pullm": 32},
        "cmpb1_pull32_pd_l5": {"cmpb": 1, "pullm": 32, "pdm": 1, "pdl": 5e-6},
        "cmpb15_pull16_pd_l5": {"cmpb": 1.5, "pullm": 16, "pdm": 1, "pdl": 5e-6},
        "cmpb125_pull16_pd_l5": {"cmpb": 1.25, "pullm": 16, "pdm": 1, "pdl": 5e-6},
        "loadm2_pd_l5": {"loadm": 2, "pdm": 1, "pdl": 5e-6},
        # Xrev subthreshold earlier reverse pullup
        "rev32": {"revm": 32},
        "rev32_pd_l5": {"revm": 32, "pdm": 1, "pdl": 5e-6},
        "rev32l028_pd_l5": {"revm": 32, "revl": 0.28e-6, "pdm": 1, "pdl": 5e-6},
        # comparator speed (tail current cost) / hysteresis / reinforcement
        "tail8": {"tailm": 8},
        "hys_l50": {"hysm": 1, "hysl": 50e-6},
        "aln_l50_pd_l5": {"alnm": 1, "alnl": 50e-6, "pdm": 1, "pdl": 5e-6},
        # low-threshold inverter (trip on cout2~0.77V dip excursion)
        "inv_lo_pd_l5": {"invpm": 1, "invpl": 10e-6, "invnm": 4, "invnl": 0.5e-6,
                          "pdm": 1, "pdl": 5e-6},
        "inv_lo_cmpb15_pd_l5": {"invpm": 1, "invpl": 10e-6, "invnm": 4, "invnl": 0.5e-6,
                                 "cmpb": 1.5, "pullm": 16, "pdm": 1, "pdl": 5e-6},
        # combined candidate guess
        "combo1": {"cmpb": 1.25, "pullm": 16, "revm": 32, "pdm": 1, "pdl": 5e-6,
                   "hysm": 1, "hysl": 50e-6},
    }
    R["op"] = pmap(op_item, op_latch_items(variants, "scrop"))
    R["brownout"] = pmap(brownout_item, brown_items(variants, prefix="scrbr"))
    R["summary"] = summ_variants(R, variants); save("screen")

elif PHASE == "screen2":
    # filled after screen analysis (see REPORT); variants defined in file
    variants = json.load(open(f"{OUT}/results/screen2_variants.json"))
    R["op"] = pmap(op_item, op_latch_items(variants, "scr2op"))
    R["brownout"] = pmap(brownout_item, brown_items(variants, prefix="scr2br"))
    R["startup"] = pmap(startup_item,
        [(f"scr2_start_{n}_tt27_r1u", "tt27", "0.1m", 1, v or None, None) for n, v in variants.items()] +
        [(f"scr2_start_{n}_tt27_r10u", "tt27", "0.1m", 10, v or None, None) for n, v in variants.items()] +
        [(f"scr2_prebias_{n}_tt27_pre3p6", "tt27", "0.1m", 10, v or None, 3.6) for n, v in variants.items()])
    R["summary"] = summ_variants(R, variants); save("screen2")

elif PHASE == "mc_op":
    # 097 divider-MC seeds (x1, n=80) OP latch count, base vs chosen (FIN)
    variants = json.load(open(f"{OUT}/results/mc_variants.json"))
    items = []
    for name, var in variants.items():
        for i in range(80):
            s = 970001+i
            items.append((f"mcop_{name}_s{s}", "tt27", "0.1m", var or None,
                          {"variant": name, "mismatch": 1, "glob": 1, "seed": s,
                           "md": md_draw(s)}))
    R["op_mc"] = pmap(op_item, items)
    summ = {}
    for name in variants:
        rows = [r for r in R["op_mc"] if r["mc"].get("variant") == name]
        valid = [r for r in rows if not r.get("latch")]
        summ[name] = {"n": len(rows), "latch_n": sum(1 for r in rows if r.get("latch")),
                      "vout_valid": stats([r["vout_V"] for r in valid]),
                      "idd_valid_uA": stats([r["idd_uA"] for r in valid])}
        print(name, summ[name]["latch_n"], "/", len(rows), summ[name]["vout_valid"], flush=True)
    R["summary"] = summ; save("mc_op")

elif PHASE == "final":
    # FIN = choice098 if present else 097 base
    R["op"] = pmap(op_item, [(f"fin_op_{c}_il{il}", c, il, None, {})
                             for c in CORN for il in ("0", "0.05m", "0.1m", "0.5m", "5m", "10m")])
    cases = [(c, il, drop, td) for c in CORN for il in ("0.1m", "5m")
             for drop, td in ((0.7, 10), (2.3, 50))]
    R["brownout"] = pmap(brownout_item,
        [(f"fin_br_{c}_il{il}_drop{drop:g}_{td}u", c, il, drop, td, None)
         for c, il, drop, td in cases])
    R["ac"] = pmap(ac_item, [(f"fin_ac_{c}_il{il}", c, il, None, {})
                             for c, il in (("tt27", "0.05m"), ("tt105", "0"), ("ss105", "5m"),
                                           ("ssm40", "0"), ("ffm40", "5m"), ("ff105", "0.1m"),
                                           ("tt27", "5m"), ("ss105", "0"))])
    R["startup"] = pmap(startup_item, [
        ("fin_start_tt27_il0p1m_r1u", "tt27", "0.1m", 1, None, None),
        ("fin_start_tt27_il0p1m_r10u", "tt27", "0.1m", 10, None, None),
        ("fin_start_ffm40_il0p1m_r1u", "ffm40", "0.1m", 1, None, None),
        ("fin_start_ssm40_il0_r10u", "ssm40", "0", 10, None, None),
        ("fin_start_ssm40_il5m_r10u", "ssm40", "5m", 10, None, None),
        ("fin_start_ss105_il5m_r10u", "ss105", "5m", 10, None, None),
        ("fin_prebias_tt27_pre3p6", "tt27", "0.1m", 10, None, 3.6),
        ("fin_prebias_ffm40_pre3p6", "ffm40", "0.1m", 10, None, 3.6),
        ("fin_prebias_ss105_pre3p3", "ss105", "0.1m", 10, None, 3.3)])
    save("final")

elif PHASE == "probe":
    R["op"] = pmap(op_item, [(f"probe_op_{c}_il{il}", c, il, None, {})
                             for c in ("tt27", "ssm40", "ffm40") for il in ("0", "5m")])
    R["brownout"] = pmap(brownout_item, brown_items({"fin": {}}, prefix="probebr"))
    save("probe")

print("DONE", PHASE, "FIN=", FIN)
