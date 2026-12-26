#!/usr/bin/env python3
"""Mission093-B LDO: qualify gb_cc2_cfb2 (091 winner, 2 external caps ACCEPTED
by owner) + bleeder Iq-vs-PM decision. PSRR/PM/peaking/load/line/startup/
dropout corners, BOM cap/ESR sensitivity. Schematic only, no push/layout,
production HOLD, <=105C. Deck structure adapted from mission091_comp_ldo.
Labels [M] measured [E] proxy/arithmetic [U] idealised (vref/bias fixtures)."""
import subprocess, json, math, os, re, sys
from concurrent.futures import ThreadPoolExecutor
BASE = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery")
OUT = f"{BASE}/mission093_clock_ldo"
NG = os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
PHASE = os.environ.get("PHASE", "qual")
# corner: lib, res, temp, vdd_in
CORN = {"tt27": ("typical", "res_typical", 27, 3.3),
        "ss105": ("ss", "res_ss", 105, 3.0),
        "ssm40": ("ss", "res_ss", -40, 3.0),
        "ffm40": ("ff", "res_ff", -40, 3.6),
        "ff105": ("ff", "res_ff", 105, 3.6),
        "tt105": ("typical", "res_typical", 105, 3.3)}
def hdr(corn):
    lib, res, temp, vdd = CORN[corn]
    return (f"m093ldo {corn}\n.include {PDK}/design.ngspice\n"
            f".param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
            f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {res}\n"
            f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n")
def run(name, deck):
    open(f"{OUT}/decks/{name}.spice", "w").write(deck)
    if os.path.exists(f"{OUT}/logs/{name}.log") and os.path.exists(f"{OUT}/raw/{name}.csv"):
        return 0, open(f"{OUT}/logs/{name}.log").read()
    r = subprocess.run([NG, "-b", f"{OUT}/decks/{name}.spice"],
                       capture_output=True, text=True, timeout=900)
    open(f"{OUT}/logs/{name}.log", "w").write(r.stdout + r.stderr)
    return r.returncode, r.stdout + r.stderr
def readcsv(name):
    rows = []
    try:
        for line in open(f"{OUT}/raw/{name}.csv"):
            p = line.split()
            if len(p) >= 2:
                try: rows.append([float(x) for x in p])
                except ValueError: pass
    except FileNotFoundError: pass
    return rows
def parse_print(txt):
    return {m.group(1): float(m.group(2)) for m in
            re.finditer(r"^([vi]\([a-z0-9_]+\))\s*=\s*([-\d.e+]+)", txt, re.M)}
def pmap(fn, items):
    with ThreadPoolExecutor(max_workers=3) as ex: return list(ex.map(fn, items))

def ldo_deck(corn, iload, v, ac_vdd=1, ac_vref=0, vdd_src=None):
    vdd = CORN[corn][3]
    d = hdr(corn)
    for f in ["mission049_adc_bias/blocks049.spice", "mission051_iter/blocks051.spice",
              "mission054_iter/blocks054.spice", "mission091_comp_ldo/src/blocks091.spice"]:
        d += f".include {BASE}/{f}\n"
    d += vdd_src or f"Vdd vdd 0 DC {vdd} AC {ac_vdd}\n"
    ks = v.get("kscale", 2); vea = "vdd"; vpass = "vdd"
    if "rpre" in v:
        vpass = "vpre"
        d += f"Rpre vdd vpre {v['rpre']:g}\nCpre vpre 0 {v['cpre']}\n"
        if v.get("esr_pre"):  # series ESR on Cpre via intermediate node
            d = d.replace(f"Cpre vpre 0 {v['cpre']}\n",
                          f"Cpre vprec 0 {v['cpre']}\nResrpre vpre vprec {v['esr_pre']:g}\n")
        if v.get("esl_pre"):
            d += f"Lpre vpre vprel {v['esl_pre']}\n"  # placeholder, unused
    d += f"Xbias {vea} 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}\n"
    d += f"Vref vref 0 DC 1.216 AC {ac_vref}\n"
    params = (f"cc={v.get('cc','2p')} rz={v.get('rz','5k')} cff={v.get('cff','10p')} "
              f"cfb={v.get('cfb','2p')} ibuf={v.get('ibuf','200u')} passm={v.get('passm',200)} "
              f"bufm={v.get('bufm',32)} rg={v.get('rg','0.01')} cfo={v.get('cfo','0.01p')}")
    d += f"Xldo vref out vdd 0 pb_tail pb_fold nb_cascn {vea} {vpass} fb fbx ldo091 {params}\n"
    d += "Rfb fb fbx 0.01\n"
    d += f"Iload out 0 {iload}\nCout oc 0 {v.get('cout','100n')}\nResr out oc {v.get('esr',0.5):g}\n"
    if v.get("bleed_r"): d += f"Rbleed out 0 {v['bleed_r']:g}\n"
    d += "Dclamp 0 out dmod\n.model dmod d(is=1e-14)\n"
    return d

GB = {"cout": "100n", "kscale": 2, "ibuf": "200u", "bufm": 32,
      "rpre": 10, "cpre": "100n", "cc": "2p", "cfb": "2p", "esr": 0.5}
def G(**kw):
    d = dict(GB); d.update(kw); return d
def bleed_r(i_uA): return round(2.493 / (i_uA * 1e-6))
VARIANTS = {
    "gb_cc2_cfb2": G(),
    "bleed50u": G(bleed_r=bleed_r(50)),
    "bleed100u": G(bleed_r=bleed_r(100)),
    "bleed200u": G(bleed_r=bleed_r(200)),
    "bleed350u": G(bleed_r=bleed_r(350)),
    "cc2_cfb2_rz20k": G(rz="20k"),
    "candA_b100_rpre5_cout150_esr005": G(bleed_r=bleed_r(100), rpre=5, cout="150n", esr=0.05),
    "candB_b100_rpre5_cout100_esr005": G(bleed_r=bleed_r(100), rpre=5, cout="100n", esr=0.05),
    "candC_b100_rpre5_cout150_esr001": G(bleed_r=bleed_r(100), rpre=5, cout="150n", esr=0.01),
    "candD_b200_rpre5_cout150_esr005": G(bleed_r=bleed_r(200), rpre=5, cout="150n", esr=0.05),
    "candE_b100_rpre5_cout220_esr005": G(bleed_r=bleed_r(100), rpre=5, cout="220n", esr=0.05),
}

R = {"ac": [], "step": [], "line": [], "startup": [], "dropout": [], "op": []}

def ldo_ac(item):
    tag, corn, il, vname, v = item; out = {}
    d = ldo_deck(corn, il, v) + ".control\nop\nprint v(out) i(vdd) v(fb)\nac dec 20 10 100meg\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}_psrr.csv vm(out)\n.endc\n.end\n"
    rc, txt = run(tag + "_psrr", d); rows = readcsv(tag + "_psrr"); p = parse_print(txt)
    pts = [(r[0], -20 * math.log10(max(r[1], 1e-12))) for r in rows if r[0] > 0]
    if pts:
        band = [q for q in pts if 100 <= q[0] <= 1e7]; mn = min(band, key=lambda x: x[1])
        def at(f): return min(pts, key=lambda x: abs(math.log10(x[0] / f)))[1]
        out.update({"psrr_1k_dB": at(1e3), "psrr_100k_dB": at(1e5),
                    "psrr_819k_dB": at(819200), "psrr_10M_dB": at(1e7),
                    "psrr_min_dB": mn[1], "f_min_Hz": mn[0],
                    "vout_V": p.get("v(out)"),
                    "idd_uA": -p["i(vdd)"] * 1e6 if "i(vdd)" in p else None})
    d = ldo_deck(corn, il, v, ac_vdd=0, ac_vref=1) + ".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}_peak.csv vm(out)\n.endc\n.end\n"
    run(tag + "_peak", d); rows = readcsv(tag + "_peak")
    pts = [(r[0], 20 * math.log10(max(r[1], 1e-12))) for r in rows if r[0] > 0]
    if pts:
        lf = pts[0][1]; band = [q for q in pts if q[0] >= 100]
        pk = max(band, key=lambda x: x[1])
        out.update({"cl_gain_LF_dB": lf, "cl_peak_dB_rel": pk[1] - lf, "f_peak_Hz": pk[0]})
    d = ldo_deck(corn, il, v, ac_vdd=0).replace("Rfb fb fbx 0.01\n", "Vinj fb fbx DC 0 AC 1\n")
    d += ".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}_loop.csv vr(fbx) vi(fbx) vr(fb) vi(fb)\n.endc\n.end\n"
    run(tag + "_loop", d); rows = readcsv(tag + "_loop"); pts = []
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
    out.update({"loop_T0_dB": 20 * math.log10(pts[0][1]) if pts else None,
                "ugb_Hz": cross[0][0] if cross else None,
                "pm_deg_inj": cross[0][1] if cross else None,
                "n_cross": len(cross), "crossings": cross})
    rec = {"deck": tag, "corner": corn, "vdd_in": CORN[corn][3], "iload": il,
           "variant": vname, "esr": v.get("esr", 0.5), "cout": v.get("cout"),
           "cpre": v.get("cpre"), "rpre": v.get("rpre"), **out}
    R["ac"].append(rec)
    print(tag, {k: (round(x, 2) if isinstance(x, float) else x) for k, x in out.items()
                if k in ["psrr_min_dB", "pm_deg_inj", "cl_peak_dB_rel", "idd_uA", "vout_V"]},
          flush=True)
    return rec

def tran_metrics(tag, rows, t_step, vcol=1):
    pre = [r[vcol] for r in rows if r[0] < t_step - 0.1e-6]
    v0 = sum(pre[-20:]) / len(pre[-20:]) if pre else None
    ev = [r for r in rows if r[0] >= t_step]
    fin = [r[vcol] for r in ev[-50:]]; vf = sum(fin) / len(fin) if fin else v0
    last10 = [r[0] for r in ev if abs(r[vcol] - vf) > 0.010]
    last1 = [r[0] for r in ev if abs(r[vcol] - vf) > 0.001]
    return {"vout_pre_V": v0, "vout_final_V": vf,
            "dip_mV": (min(r[vcol] for r in ev) - v0) * 1e3,
            "overshoot_mV": (max(r[vcol] for r in ev) - v0) * 1e3,
            "settle10mV_us": (max(last10) - t_step) * 1e6 if last10 else 0.0,
            "settle1mV_us": (max(last1) - t_step) * 1e6 if last1 else 0.0,
            "window_us": (ev[-1][0] - t_step) * 1e6 if ev else None}

def ldo_step(item):
    vname, corn, il0, il1 = item
    tag = f"step2_{corn}_{vname}_{il0}to{il1}".replace(".", "p")
    d = ldo_deck(corn, il0, VARIANTS[vname], ac_vdd=0)
    d = d.replace(f"Iload out 0 {il0}\n",
                  f"Iload out 0 PULSE({il0} {il1} 5u 10n 10n 40u 80u)\n")
    d += ".tran 10n 45u\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd)\n.endc\n.end\n"
    rc, _ = run(tag, d); rows = readcsv(tag)
    rec = {"deck": tag, "rc": rc, "corner": corn, "variant": vname,
           "il0": il0, "il1": il1, **tran_metrics(tag, rows, 5e-6)}
    R["step"].append(rec); print(tag, rec, flush=True); return rec

def ldo_line(item):
    vname, corn, il, kind = item
    tag = f"line_{corn}_{vname}_il{il}_{kind}".replace(".", "p")
    vdd = CORN[corn][3]
    if kind == "up": src = "Vdd vdd 0 PWL(0 3.0 5u 3.0 5.01u 3.6 30u 3.6)\n"
    elif kind == "dn": src = "Vdd vdd 0 PWL(0 3.6 5u 3.6 5.01u 3.0 30u 3.0)\n"
    elif kind.startswith("rip"):
        f = 100e3 if kind == "rip100k" else 819200
        src = f"Vdd vdd 0 SIN({vdd} 0.05 {f:g})\n"
    d = ldo_deck(corn, il, VARIANTS[vname], ac_vdd=0, vdd_src=src)
    stop = "30u" if kind in ("up", "dn") else "60u"
    d += f".tran 10n {stop}\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) v(vdd)\n.endc\n.end\n"
    rc, _ = run(tag, d); rows = readcsv(tag)
    rec = {"deck": tag, "rc": rc, "corner": corn, "variant": vname, "iload": il, "kind": kind}
    if kind in ("up", "dn"):
        rec.update(tran_metrics(tag, rows, 5e-6))
    else:
        ev = [r[1] for r in rows if r[0] >= 40e-6]
        rec.update({"vout_mean_V": sum(ev) / len(ev),
                    "ripple_mVpp": (max(ev) - min(ev)) * 1e3,
                    "psrr_tran_dB": 20 * math.log10(0.1 / max((max(ev) - min(ev)), 1e-9))})
    R["line"].append(rec); print(tag, rec, flush=True); return rec

def ldo_startup(item):
    vname, corn, il, ramp = item
    tag = f"startup_{corn}_{vname}_il{il}_r{ramp}".replace(".", "p")
    vdd = CORN[corn][3]
    src = f"Vdd vdd 0 PWL(0 0 {ramp} {vdd} 200u {vdd})\n"
    d = ldo_deck(corn, il, VARIANTS[vname], ac_vdd=0, vdd_src=src)
    d += ".tran 50n 200u 0 50n uic\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) v(vdd) i(vdd)\n.endc\n.end\n"
    rc, _ = run(tag, d); rows = readcsv(tag)
    fin = [r[1] for r in rows if r[0] > 190e-6]; vf = sum(fin) / len(fin) if fin else None
    t90 = next((r[0] * 1e6 for r in rows if vf and r[1] >= 0.9 * vf), None)
    tset = max([r[0] * 1e6 for r in rows if vf and abs(r[1] - vf) > 0.010], default=None)
    rec = {"deck": tag, "rc": rc, "corner": corn, "variant": vname, "iload": il,
           "ramp": ramp, "vout_final_V": vf,
           "vout_peak_V": max(r[1] for r in rows) if rows else None,
           "overshoot_mV": (max(r[1] for r in rows) - vf) * 1e3 if rows and vf else None,
           "t90_us": t90, "settle10mV_us": tset,
           "idd_peak_mA": max(-r[5] for r in rows) * 1e3 if rows else None}
    R["startup"].append(rec); print(tag, rec, flush=True); return rec

def ldo_dropout(item):
    vname, corn, il = item
    tag = f"drop_{corn}_{vname}_il{il}".replace(".", "p")
    d = ldo_deck(corn, il, VARIANTS[vname], ac_vdd=0)
    d += ".dc Vdd 3.6 2.3 -0.02\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd)\n.endc\n.end\n"
    rc, _ = run(tag, d); rows = readcsv(tag)
    pts = [(r[0], r[1], -r[3]) for r in rows]
    vnom = min(pts, key=lambda x: abs(x[0] - 3.3))[1] if pts else None
    vdrop = next((vv for vv, vo, _ in pts if vo < vnom - 0.05), None)
    rec = {"deck": tag, "rc": rc, "corner": corn, "variant": vname, "iload": il,
           "vout_3.3V": vnom, "vdd_at_50mV_droop": vdrop,
           "dropout_mV_at_iload": (vdrop - vnom) * 1e3 if vdrop and vnom else None,
           "vout_at_3.0": min(pts, key=lambda x: abs(x[0] - 3.0))[1] if pts else None,
           "vout_at_3.6": pts[0][1] if pts else None,
           "line_reg_mV_per_V": (pts[0][1] - min(pts, key=lambda x: abs(x[0] - 3.0))[1]) / 0.6 * 1e3 if pts else None}
    R["dropout"].append(rec); print(tag, rec, flush=True); return rec

def save(suffix):
    json.dump(R, open(f"{OUT}/results/results093_ldo_{suffix}.json", "w"), indent=1)
    print("SAVED", suffix, {k: len(v) for k, v in R.items() if v})

def ldo_op(item):
    vname, corn, il = item
    tag = f"op_{corn}_il{il}_{vname}"
    d = ldo_deck(corn, il, VARIANTS[vname], ac_vdd=0)
    d += ".op\n.control\nrun\nprint v(out) i(vdd) v(fb) v(vpre)\n.endc\n.end\n"
    # v(vpre) exists only with rpre (all variants have it)
    rc, txt = run(tag, d); p = parse_print(txt)
    rec = {"deck": tag, "corner": corn, "variant": vname, "iload": il,
           "vdd_in": CORN[corn][3], "vout_V": p.get("v(out)"),
           "idd_uA": -p["i(vdd)"]*1e6 if "i(vdd)" in p else None,
           "vpre_V": p.get("v(vpre)")}
    R["op"].append(rec); print(tag, rec, flush=True); return rec

if PHASE == "op":
    pmap(ldo_op, [(v, c, il) for v in ("gb_cc2_cfb2", "bleed50u", "bleed100u",
                                        "bleed200u", "bleed350u")
                  for c in CORN for il in ("0", "0.05m", "0.1m", "0.5m", "1m", "5m")])
    save("op")
elif PHASE == "qual":
    items = []
    for vname in ("gb_cc2_cfb2", "bleed100u", "bleed200u"):
        for corn in CORN:
            for il in ("0", "0.05m", "0.1m", "0.5m", "1m", "5m"):
                items.append((f"ldo_{corn}_il{il}_{vname}", corn, il, vname, VARIANTS[vname]))
    pmap(ldo_ac, items); save("qual")
elif PHASE == "bleed":
    items = []
    for vname in ("gb_cc2_cfb2", "bleed50u", "bleed100u", "bleed200u", "bleed350u",
                  "cc2_cfb2_rz20k"):
        for corn in ("ss105", "tt27", "ffm40"):
            for il in ("0", "0.05m", "0.1m"):
                items.append((f"ldo_{corn}_il{il}_{vname}", corn, il, vname, VARIANTS[vname]))
    pmap(ldo_ac, items); save("bleed")
elif PHASE == "bom":
    items = []
    for esr in (0.01, 0.05, 0.1, 0.5, 1, 2, 5):
        for corn in ("tt27", "ss105"):
            for il in ("0.05m", "0.1m", "5m"):
                items.append((f"bom_{corn}_il{il}_esr{esr:g}", corn, il,
                              f"esr{esr:g}", G(esr=esr)))
    for cout in ("33n", "47n", "68n", "100n", "150n", "220n", "470n"):
        for esr in (0.05, 0.5):
            for corn in ("tt27", "ss105"):
                for il in ("0.05m", "0.1m", "5m"):
                    items.append((f"bom_{corn}_il{il}_cout{cout}_esr{esr:g}", corn, il,
                                  f"cout{cout}_esr{esr:g}", G(cout=cout, esr=esr)))
    for cpre in ("22n", "47n", "100n", "220n"):
        for corn in ("tt27", "ss105"):
            for il in ("0.1m", "5m"):
                items.append((f"bom_{corn}_il{il}_cpre{cpre}", corn, il,
                              f"cpre{cpre}", G(cpre=cpre)))
    for rpre in (0.01, 5, 22, 47):
        for corn in ("tt27", "ss105"):
            for il in ("0.1m", "5m"):
                items.append((f"bom_{corn}_il{il}_rpre{rpre:g}", corn, il,
                              f"rpre{rpre:g}", G(rpre=rpre)))
    # dedupe tags (cout100n/esr0.5 == base etc. keep first)
    seen = set(); uniq = []
    for it in items:
        if it[0] not in seen: seen.add(it[0]); uniq.append(it)
    pmap(ldo_ac, uniq); save("bom")
elif PHASE == "tran":
    pmap(ldo_step, [(v, c, a, b) for v in ("gb_cc2_cfb2", "bleed200u")
                     for c in ("tt27", "ss105", "ffm40")
                     for a, b in (("0.05m", "5m"), ("5m", "0.05m"),
                                  ("0.1m", "1m"), ("1m", "0.1m"), ("0", "5m"))])
    pmap(ldo_line, [(v, c, il, k) for v in ("gb_cc2_cfb2", "bleed200u")
                     for c in ("tt27", "ss105") for il in ("0.1m", "5m")
                     for k in ("up", "dn")])
    pmap(ldo_line, [("gb_cc2_cfb2", c, il, k) for c in ("tt27", "ss105")
                    for il in ("0.1m", "5m") for k in ("rip100k", "rip819k")])
    pmap(ldo_startup, [(v, c, il, r) for v in ("gb_cc2_cfb2", "bleed200u")
                        for c in ("tt27", "ss105") for il in ("0.1m", "5m")
                        for r in ("10u", "100u")])
    pmap(ldo_dropout, [(v, c, il) for v in ("gb_cc2_cfb2", "bleed200u")
                        for c in ("tt27", "ss105", "ffm40")
                        for il in ("0.1m", "1m", "5m")])
    save("tran")
elif PHASE == "cand":
    items = []
    for vname in ("candA_b100_rpre5_cout150_esr005", "candB_b100_rpre5_cout100_esr005",
                  "candC_b100_rpre5_cout150_esr001", "candD_b200_rpre5_cout150_esr005",
                  "candE_b100_rpre5_cout220_esr005"):
        for corn in CORN:
            for il in ("0", "0.05m", "0.1m", "0.5m", "1m", "5m"):
                items.append((f"ldo_{corn}_il{il}_{vname}", corn, il, vname, VARIANTS[vname]))
    pmap(ldo_ac, items)
    pmap(ldo_step, [(v, c, a, b) for v in ("gb_cc2_cfb2", "bleed100u", "bleed200u",
                     "candA_b100_rpre5_cout150_esr005", "candB_b100_rpre5_cout100_esr005")
                     for c in ("tt27", "ss105", "ffm40")
                     for a, b in (("0.05m", "5m"), ("5m", "0.05m"), ("0", "5m"), ("5m", "0"))])
    pmap(ldo_line, [("candA_b100_rpre5_cout150_esr005", c, il, k)
                    for c in ("tt27", "ss105") for il in ("0.1m", "5m")
                    for k in ("up", "dn", "rip100k", "rip819k")])
    pmap(ldo_startup, [("candA_b100_rpre5_cout150_esr005", c, il, r)
                        for c in ("tt27", "ss105") for il in ("0.1m", "5m")
                        for r in ("10u", "100u")])
    pmap(ldo_dropout, [("candA_b100_rpre5_cout150_esr005", c, il)
                        for c in ("tt27", "ss105", "ffm40") for il in ("0.1m", "5m")])
    save("cand")
elif PHASE == "screen2":
    # re-screen compensation at ceramic-realistic ESR=0.05, bleed100, Rpre5,
    # Cout150n: tt27/ffm40 light load PM/peak + ss105 5m PSRR guard
    base = dict(bleed_r=bleed_r(100), rpre=5, cout="150n", esr=0.05)
    scr = {"s_base": G(**base)}
    for cc in ("1p", "1.5p", "3p", "5p"): scr[f"s_cc{cc}"] = G(cc=cc, **base)
    for cfb in ("1p", "3p", "5p", "8p"): scr[f"s_cfb{cfb}"] = G(cfb=cfb, **base)
    for rz in ("1k", "20k", "50k"): scr[f"s_rz{rz}"] = G(rz=rz, **base)
    for cff in ("0.01p", "5p", "20p", "47p"): scr[f"s_cff{cff}"] = G(cff=cff, **base)
    scr["s_ibuf100"] = G(ibuf="100u", bufm=16, **base)
    scr["s_ibuf400"] = G(ibuf="400u", bufm=64, **base)
    scr["s_cc1_cfb3"] = G(cc="1p", cfb="3p", **base)
    scr["s_cc1_cfb5_rz20k"] = G(cc="1p", cfb="5p", rz="20k", **base)
    scr["s_cfb3_rz20k"] = G(cfb="3p", rz="20k", **base)
    scr["s_cc3_cfb5"] = G(cc="3p", cfb="5p", **base)
    scr["s_pass100"] = G(passm=100, **base)
    scr["s_pass400"] = G(passm=400, **base)
    scr["s_rg100"] = G(rg="100", **base)
    scr["s_rg1k"] = G(rg="1k", **base)
    scr["s_cfo1p"] = G(cfo="1p", **base)
    scr["s_cfo5p"] = G(cfo="5p", **base)
    items = []
    for vname, v in scr.items():
        for corn, il in (("tt27", "0.05m"), ("tt27", "0"), ("ffm40", "0.05m"),
                         ("ss105", "5m"), ("tt27", "5m")):
            items.append((f"scr_{corn}_il{il}_{vname}", corn, il, vname, v))
    pmap(ldo_ac, items); save("screen2")
elif PHASE == "screen3":
    base = dict(bleed_r=bleed_r(100), rpre=5, cout="150n", esr=0.05)
    scr = {}
    for rz in ("35k", "50k", "75k", "100k", "150k", "300k"):
        scr[f"s_rz{rz}"] = G(rz=rz, **base)
    scr["s_rz50k_cc3"] = G(rz="50k", cc="3p", **base)
    scr["s_rz50k_cc1p5"] = G(rz="50k", cc="1.5p", **base)
    scr["s_rz50k_cfb3"] = G(rz="50k", cfb="3p", **base)
    scr["s_rz50k_cfb1"] = G(rz="50k", cfb="1p", **base)
    scr["s_rz100k_cc3"] = G(rz="100k", cc="3p", **base)
    scr["s_rz50k_b200"] = G(rz="50k", **dict(base, bleed_r=bleed_r(200)))
    scr["s_rz50k_b0"] = G(rz="50k", **{k: v for k, v in base.items() if k != "bleed_r"})
    scr["s_rz50k_cout100"] = G(rz="50k", **dict(base, cout="100n"))
    scr["s_rz50k_cout220"] = G(rz="50k", **dict(base, cout="220n"))
    scr["s_rz50k_esr001"] = G(rz="50k", **dict(base, esr=0.01))
    scr["s_rz50k_esr05"] = G(rz="50k", **dict(base, esr=0.5))
    items = []
    for vname, v in scr.items():
        for corn, il in (("tt27", "0.05m"), ("tt27", "0"), ("ffm40", "0.05m"),
                         ("ss105", "5m"), ("tt27", "5m"), ("ff105", "0.05m")):
            items.append((f"scr3_{corn}_il{il}_{vname}", corn, il, vname, v))
    pmap(ldo_ac, items); save("screen3")
elif PHASE == "final":
    FIN = dict(bleed_r=bleed_r(100), rpre=5, cout="150n", esr=0.05, rz="100k")
    VARIANTS["final_rz100k_b100"] = G(**FIN)
    VARIANTS["final_rz100k_b50"] = G(**dict(FIN, bleed_r=bleed_r(50)))
    VARIANTS["final_rz100k_b0"] = G(**{k: v for k, v in FIN.items() if k != "bleed_r"})
    VARIANTS["final_rz100k_b200"] = G(**dict(FIN, bleed_r=bleed_r(200)))
    items = []
    for corn in CORN:
        for il in ("0", "0.05m", "0.1m", "0.5m", "1m", "5m"):
            items.append((f"fin_{corn}_il{il}", corn, il, "final_rz100k_b100", G(**FIN)))
    for vname in ("final_rz100k_b0", "final_rz100k_b50", "final_rz100k_b200"):
        for corn in ("tt27", "ss105", "ffm40"):
            for il in ("0", "0.05m"):
                items.append((f"fin_{corn}_il{il}_{vname}", corn, il, vname, VARIANTS[vname]))
    # BOM / tolerance sensitivity around final
    for cout in ("68n", "100n", "220n", "330n"):
        for esr in (0.01, 0.5):
            for corn, il in (("tt27", "0.05m"), ("ss105", "5m"), ("ff105", "5m")):
                items.append((f"finbom_{corn}_il{il}_cout{cout}_esr{esr:g}", corn, il,
                              f"cout{cout}_esr{esr:g}", G(**dict(FIN, cout=cout, esr=esr))))
    for esr in (0.01, 0.1, 1, 2, 5):
        for corn, il in (("tt27", "0.05m"), ("ss105", "5m")):
            items.append((f"finbom_{corn}_il{il}_esr{esr:g}", corn, il,
                          f"esr{esr:g}", G(**dict(FIN, esr=esr))))
    for cpre in ("47n", "220n"):
        for corn, il in (("tt27", "0.1m"), ("ss105", "5m")):
            items.append((f"finbom_{corn}_il{il}_cpre{cpre}", corn, il,
                          f"cpre{cpre}", G(**dict(FIN, cpre=cpre))))
    for rz in ("80k", "120k"):
        for corn, il in (("tt27", "0.05m"), ("ss105", "5m")):
            items.append((f"finbom_{corn}_il{il}_rz{rz}", corn, il,
                          f"rz{rz}", G(**dict(FIN, rz=rz))))
    pmap(ldo_ac, items)
    pmap(ldo_step, [("final_rz100k_b100", c, a, b) for c in ("tt27", "ss105", "ffm40")
                     for a, b in (("0.05m", "5m"), ("5m", "0.05m"), ("0", "5m"), ("5m", "0"))])
    pmap(ldo_line, [("final_rz100k_b100", c, il, k) for c in ("tt27", "ss105")
                     for il in ("0.1m", "5m") for k in ("up", "dn", "rip100k", "rip819k")])
    pmap(ldo_startup, [("final_rz100k_b100", c, il, r) for c in ("tt27", "ss105")
                        for il in ("0.1m", "5m") for r in ("10u", "100u")])
    pmap(ldo_dropout, [("final_rz100k_b100", c, il) for c in ("tt27", "ss105", "ffm40")
                        for il in ("0.1m", "1m", "5m")])
    save("final")
print("DONE", PHASE)
