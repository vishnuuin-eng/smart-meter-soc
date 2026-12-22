#!/usr/bin/env python3
"""Mission007 workstream A: reference-to-output + generator robustness.

Architectures vs exact W40/L1.5 wide-swing cascode 1:4 mirror (Iref=100uA
target, Iout=400uA @1.65V, Rout>=500k, Vov<=300mV):
 (1) Vref/Rset servo: ota_fc_v3 forces Vref across ppolyf_u Rset (Iset=25uA),
     PMOS mirror m4->m16 (Iref) / m18 (Igen=112.5uA, ratio 1.125), Rset trim.
 (2) Correlated generation: PMOS taps m16/m18 off bandgap pg (PTAT current).
 (3) Regulated-Vds alternative: cascoded PMOS servo mirror + replica cbias.
Generator ratio sweep 1.05..1.30 schematic + extracted (mission006 R-PEX body).
DC PVT via .op+nodeset (bandgap degenerate zero state avoided; verified vs
tran final at tt27). Tran only for startup/stability. Bounded deck count
printed at end. No git push, writes only under this directory.
"""
import json, math, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
DECKS = os.path.join(HERE, "decks"); LOGS = os.path.join(HERE, "logs")
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
ADC = "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/adc"
EXT_SRC = ("/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
           "/recovery/mission006/elec/decks/ext_pvt_typical_T27.spice")
MOS = {"tt": "typical", "ss": "ss", "ff": "ff"}
BJT = {"tt": "bjt_typical", "ss": "bjt_ss", "ff": "bjt_ff"}
RES = {"tt": "res_typical", "ss": "res_ss", "ff": "res_ff"}
RSET_L0 = 556.0  # um, W=4u ppolyf_u; nominal Iset=25uA at Vref~1.228 unloaded

def header(corner, temp, res=None, mismatch=False):
    res = res or corner
    h = [f"m007ref {corner} T{temp}",
         f".include {PDK}/design.ngspice",
         f".lib {PDK}/sm141064.ngspice {MOS[corner]}",
         f".lib {PDK}/sm141064.ngspice {BJT[corner]}",
         f".lib {PDK}/sm141064.ngspice {RES[res]}",
         f".options temp={temp} numdgt=10 abstol=1e-13"]
    if mismatch:
        h.append(".param sw_stat_mismatch=1")
    for f in ["bias_gen.spice", "bias_gen_lp.spice", "ota_fc_v3.spice", "bandgap.spice"]:
        h.append(f".include {ADC}/{f}")
    return "\n".join(h) + "\n"

BG = """Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
"""
MIRROR = """Xgen vb vb 0 0 nfet_03v3 w=10u l=1.5u m=1 par=1
Xcref top vb midr 0 nfet_03v3 w=10u l=1.5u m=4 par=4
Xbref midr top 0 0 nfet_03v3 w=10u l=1.5u m=4 par=4
Xcout out vb mido 0 nfet_03v3 w=10u l=1.5u m=16 par=16
Xbout mido top 0 0 nfet_03v3 w=10u l=1.5u m=16 par=16
"""
NODESET = (".nodeset v(vref)=1.22 v(vs)=1.22 v(pg2)=2.24 v(top)=0.93 v(vb)=1.15 "
           "v(xbg.nt1)=0.7 v(xbg.nt2)=0.7 v(xbg.pg)=2.3 v(xbg.e2)=0.65 "
           "v(xbg.e3)=0.55 v(xbg.nn)=0.7 v(cbias)=1.74 v(cs)=2.8 v(cr)=2.8 v(cg)=2.8\n")
PRINTS = "v(vref) v(vs) v(pg2) v(top) v(vb) v(midr) v(mido) i(vsref) i(vsgen) i(vout) i(vdd)"

def servo_body(rset_scale=1.0, vos=0.0, cascode=False):
    L = RSET_L0 * rset_scale
    s = """Xsvgen vdd 0 spb_tail spb_fold snb_cascn bias_gen_lp
XRspb spb_tail 0 vdd ppolyf_u_1k r_length=2864u r_width=4u
XRsnb vdd spb_fold 0 ppolyf_u_1k r_length=3264u r_width=4u
"""
    if vos:
        s += f"Vvos vs vsx {vos}\nXsv vsx vref pg2 vdd 0 spb_tail spb_fold snb_cascn ota_fc_v3\n"
    else:
        s += "Xsv vs vref pg2 vdd 0 spb_tail spb_fold snb_cascn ota_fc_v3\n"
    if not cascode:
        s += f"""Xmpset vs pg2 vdd vdd pfet_03v3 w=10u l=2u m=4 par=4
XRset vs 0 vdd ppolyf_u r_length={L:.2f}u r_width=4u
Xmpref tref pg2 vdd vdd pfet_03v3 w=10u l=2u m=16 par=16
Xmpgen tgen pg2 vdd vdd pfet_03v3 w=10u l=2u m=18 par=18
"""
    else:
        s += f"""Xmpset cs pg2 vdd vdd pfet_03v3 w=10u l=2u m=4 par=4
Xmcset vs cbias cs cs pfet_03v3 w=10u l=2u m=4 par=4
XRset vs 0 vdd ppolyf_u r_length={L:.2f}u r_width=4u
Xmpref cr pg2 vdd vdd pfet_03v3 w=10u l=2u m=16 par=16
Xmcref top cbias cr cr pfet_03v3 w=10u l=2u m=16 par=16
Xmpgen cg pg2 vdd vdd pfet_03v3 w=10u l=2u m=18 par=18
Xmcgen vb cbias cg cg pfet_03v3 w=10u l=2u m=18 par=18
Xmprep crp pg2 vdd vdd pfet_03v3 w=10u l=2u m=4 par=4
Xmcrep cbias cbias crp crp pfet_03v3 w=10u l=2u m=4 par=4
XRcb cbias 0 vdd ppolyf_u r_length=797u r_width=4u
"""
    s += "Vsref tref top 0\nVsgen tgen vb 0\n" if not cascode else \
         "Vsref top topm 0\nVsgen vb vbm 0\n"
    return s

def mirror_with_sense(cascode=False):
    # cascode variant: sense sources in series with top/vb feeds
    if not cascode:
        return MIRROR
    return MIRROR.replace("Xgen vb vb", "Xgen vbm vbm").replace(
        "Xcref top vb", "Xcref topm vbm").replace("Xbref midr top", "Xbref midr topm").replace(
        "Xcout out vb", "Xcout out vbm").replace("Xbout mido top", "Xbout mido topm")

def op_deck(name, corner, temp, vdd, body, prints=PRINTS, mismatch=False, res=None):
    d = header(corner, temp, res=res, mismatch=mismatch)
    d += f"Vdd vdd 0 {vdd}\n" + BG + body
    d += "Vout out 0 1.65\n" + NODESET + ".control\n"
    for v in [1.4, 1.65, 1.9]:
        d += f"alter Vout = {v}\nop\necho PT {v}\nprint {prints}\n"
    d += ".endc\n.end\n"
    return name, d

def run_one(item):
    name, deck = item
    path = os.path.join(DECKS, name + ".spice")
    with open(path, "w") as f: f.write(deck)
    logpath = os.path.join(LOGS, name + ".log")
    if os.environ.get("REUSE") and os.path.exists(logpath) and os.path.getsize(logpath) > 0:
        return name, open(logpath).read()
    timeout = 240 if ".tran" in deck else 90
    try:
        r = subprocess.run(["ngspice", "-b", path], capture_output=True,
                           text=True, timeout=timeout)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode(errors="ignore") + "\nTIMEOUT\n"
    with open(os.path.join(LOGS, name + ".log"), "w") as f: f.write(out)
    return name, out

def run_batch(items):
    with ThreadPoolExecutor(max_workers=3) as ex:
        return dict(ex.map(run_one, items))

def parse_pt(out):
    """Return {vout: {var: value}} from echo PT sections."""
    secs = {}; cur = None
    for line in out.splitlines():
        m = re.match(r"\s*PT\s+([\d.]+)\s*$", line)
        if m:
            cur = float(m.group(1)); secs[cur] = {}; continue
        m = re.match(r"\s*(@?[\w().\[\]]+)\s*=\s*([-\d.e+]+)\s*$", line)
        if m and cur is not None:
            secs[cur][m.group(1)] = float(m.group(2))
    return secs

def summarize_ref(secs):
    """Common metrics at Vout=1.65 + Rout secant 1.4-1.9."""
    if 1.65 not in secs or "i(vsref)" not in secs[1.65]:
        return {"error": "no_op_data"}
    a = secs[1.65]
    iref = a["i(vsref)"] * 1e6; igen = a["i(vsgen)"] * 1e6
    iout = -a["i(vout)"] * 1e6; idd = -a["i(vdd)"] * 1e6
    rout = None
    if 1.4 in secs and 1.9 in secs:
        di = (-secs[1.9]["i(vout)"]) - (-secs[1.4]["i(vout)"])
        rout = 0.5 / di / 1e3 if di > 0 else float("inf")
    return {
        "vref": a.get("v(vref)"), "vs": a.get("v(vs)"),
        "vs_minus_vref_mV": (a["v(vs)"] - a["v(vref)"]) * 1e3 if "v(vs)" in a else None,
        "pg2": a.get("v(pg2)"), "top": a.get("v(top)", a.get("v(topm)")),
        "vb": a.get("v(vb)", a.get("v(vbm)")),
        "iref_uA": iref, "igen_uA": igen, "igen_iref": igen / iref if iref else None,
        "iout_uA": iout, "iout_err_pct": (iout / 400 - 1) * 100,
        "ratio_err_pct": (iout / (4 * iref) - 1) * 100 if iref else None,
        "rout_kohm": rout, "idd_uA": idd,
        "idd_note": "vdd supply excl. output branch (fed by Vout source)",
    }

def parse_raw(path):
    lines = open(path).read().splitlines(); vars_ = []; i = 0
    while not lines[i].startswith("Variables:"): i += 1
    i += 1
    while not lines[i].startswith("Values:"):
        vars_.append(lines[i].split()[1]); i += 1
    i += 1; data = []
    while i < len(lines):
        p = lines[i].split()
        if len(p) >= 2:
            row = [float(p[1])]; i += 1
            while len(row) < len(vars_):
                row.append(float(lines[i].split()[0])); i += 1
            data.append(row)
        else:
            i += 1
    return vars_, data

def tran_deck(name, corner, temp, vdd, ccomp):
    d = header(corner, temp)
    d += f"Vdd vdd 0 PULSE(0 {vdd} 1u 20u 20u 3m 6m)\n" + BG
    d += servo_body() + MIRROR
    if ccomp:
        d += f"Ccomp pg2 vdd {ccomp}\n"
    d += "Vout out 0 PWL(0 1.4 110u 1.4 112u 1.65 170u 1.65 172u 1.9 240u 1.9)\n"
    d += ".tran 1u 240u\n.control\nrun\nset filetype=ascii\n"
    d += (f"write {LOGS}/{name}.raw v(vref) v(vs) v(pg2) v(top) v(vb) "
          "i(vsref) i(vsgen) i(vout) i(vdd)\n.endc\n.end\n")
    return name, d

def summarize_tran(name):
    path = os.path.join(LOGS, name + ".raw")
    if not os.path.exists(path):
        return {"error": "no_raw_timeout_or_fail"}
    vars_, data = parse_raw(path); idx = {v: k for k, v in enumerate(vars_)}
    def win(t0, t1, var):
        vals = [r[idx[var]] for r in data if t0 * 1e-6 <= r[0] <= t1 * 1e-6]
        return (sum(vals) / len(vals), min(vals), max(vals)) if vals else (None,) * 3
    out = {}
    for lbl, (t0, t1) in {"v140": (100, 110), "v165": (160, 170), "v190": (230, 240)}.items():
        m, lo, hi = win(t0, t1, "i(vsref)")
        mo, _, _ = win(t0, t1, "i(vout)")
        out[lbl] = {"iref_uA": m * 1e6 if m else None,
                    "iref_swing_uA": (hi - lo) * 1e6 if m else None,
                    "iout_uA": -mo * 1e6 if mo else None}
    if out["v140"]["iout_uA"] and out["v190"]["iout_uA"]:
        di = (out["v190"]["iout_uA"] - out["v140"]["iout_uA"]) * 1e-6
        out["rout_kohm"] = 0.5 / di / 1e3 if di > 0 else float("inf")
    peak = max(data, key=lambda r: r[idx["i(vsref)"]])
    out["peak_iref_uA"] = peak[idx["i(vsref)"]] * 1e6
    out["peak_iref_t_us"] = peak[0] * 1e6
    final = out["v165"]["iref_uA"]
    if final:
        # settle: last time before 110u where iref outside +-2% of final
        bad = [r[0] * 1e6 for r in data if r[0] < 110e-6
               and abs(r[idx["i(vsref)"]] * 1e6 / final - 1) > 0.02]
        out["settle_2pct_us"] = max(bad) if bad else 0.0
    m, lo, hi = win(160, 170, "v(vref)"); out["vref_165"] = m
    m, lo, hi = win(160, 170, "v(vs)"); out["vs_165"] = m
    return out

# ---------------- generator ratio sweep ----------------
SWEEP = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.4, 1.65, 1.9]
def gen_schematic(name, corner, temp, ratio):
    d = header(corner, temp).split(".include " + ADC)[0]  # pdk+libs only
    d += f"""Vdd vdd 0 3.3
Iref vdd top 100u
Igen vdd vb {100*ratio:.1f}u
""" + MIRROR + "Vout out 0 1.65\n.control\n"
    pr = ("v(vb) v(top) v(midr) v(mido) i(Vout) @m.xbout.m0[vdsat] "
          "@m.xcout.m0[vdsat] @m.xgen.m0[vdsat] @m.xbref.m0[vdsat]")
    for v in SWEEP:
        d += f"alter Vout = {v}\nop\necho PT {v}\nprint {pr}\n"
    return name, d + ".endc\n.end\n"

def gen_extracted(name, corner, temp, ratio):
    src = open(EXT_SRC).read()
    body = src[src.index(".option scale=5n"):src.index(".control")]
    # strip original sources from body head if present before scale line: body
    # starts at scale; device/R/C network follows. Remove any V/I lines.
    lines = [l for l in body.splitlines()
             if not re.match(r"^(Vdd|Iref|Igen|Vout|Vss)\b", l)]
    d = header(corner, temp).split(".include " + ADC)[0]
    d += f"""Vdd vdd 0 3.3
Iref vdd TOP 100u
Igen vdd VB {100*ratio:.1f}u
Vout OUT 0 1.65
Vss VSS 0 0
""" + "\n".join(lines) + "\n.control\n"
    pr = ("v(VB) v(TOP) v(MIDR.t4) v(MIDO.t18) i(Vout) @m.x0.m0[vdsat] "
          "@m.x4.m0[vdsat] @m.x33.m0[vdsat] @m.x1.m0[vdsat]")
    for v in SWEEP:
        d += f"alter Vout = {v}\nop\necho PT {v}\nprint {pr}\n"
    return name, d + ".endc\n.end\n"

def summarize_gen(secs, extracted):
    if 1.65 not in secs:
        return {"error": "no_op_data"}
    pts = sorted(secs.keys())
    iout = {v: -secs[v]["i(vout)"] * 1e6 for v in pts}
    a = secs[1.65]
    rout = 0.5 / ((iout[1.9] - iout[1.4]) * 1e-6) / 1e3
    comp_rout = None; comp98 = None
    for v0, v1 in zip(pts[:-1], pts[1:]):
        seg = (v1 - v0) / ((iout[v1] - iout[v0]) * 1e-6) / 1e3 if iout[v1] > iout[v0] else 9e9
        if comp_rout is None and seg >= 500 and v0 >= 0.3:
            comp_rout = v0
    for v in pts:
        if iout[v] >= 0.98 * iout[1.65]:
            comp98 = v; break
    if extracted:
        vb, top = a.get("v(vb)"), a.get("v(top)")
        vov_b, vov_c = a.get("@m.x0.m0[vdsat]"), a.get("@m.x4.m0[vdsat]")
        vov_g = a.get("@m.x33.m0[vdsat]")
        midr, mido = a.get("v(midr.t4)"), a.get("v(mido.t18)")
    else:
        vb, top = a.get("v(vb)"), a.get("v(top)")
        vov_b, vov_c = a.get("@m.xbout.m0[vdsat]"), a.get("@m.xcout.m0[vdsat]")
        vov_g = a.get("@m.xgen.m0[vdsat]")
        midr, mido = a.get("v(midr)"), a.get("v(mido)")
    return {"iout_uA": iout[1.65], "err_pct": (iout[1.65] / 400 - 1) * 100,
            "rout_kohm": rout, "comp_rout500_V": comp_rout, "comp98_V": comp98,
            "vb": vb, "top": top, "midr": midr, "mido": mido,
            "vov_bot_mV": vov_b * 1e3 if vov_b else None,
            "vov_cas_mV": vov_c * 1e3 if vov_c else None,
            "vov_gen_mV": vov_g * 1e3 if vov_g else None,
            "sat_margin_bot_mV": (mido - vov_b) * 1e3 if (mido and vov_b) else None}

def main():
    R = {"meta": {"rset_L0_um": RSET_L0, "target_iref_uA": 100, "target_iout_uA": 400}}
    deck_count = 0

    # Phase 1: servo PVT + supply, correlated PVT, cascode subset, offset, step
    items = []
    for c in ["tt", "ss", "ff"]:
        for t in [-40, 27, 125]:
            items.append(op_deck(f"servo_{c}_{t}", c, t, 3.3, servo_body() + MIRROR))
            items.append(op_deck(f"corr_{c}_{t}", c, t, 3.3,
                                 "Xmpref tref xbg.pg vdd vdd pfet_03v3 w=10u l=2u m=16 par=16\n"
                                 "Xmpgen tgen xbg.pg vdd vdd pfet_03v3 w=10u l=2u m=18 par=18\n"
                                 "Vsref tref top 0\nVsgen tgen vb 0\n" + MIRROR,
                                 prints="v(vref) v(top) v(vb) v(midr) v(mido) i(vsref) i(vsgen) i(vout) i(vdd)"))
    for nm, c, t, v in [("servo_tt_27_v30", "tt", 27, 3.0), ("servo_tt_27_v36", "tt", 27, 3.6),
                        ("servo_ss_125_v30", "ss", 125, 3.0), ("servo_ff_125_v36", "ff", 125, 3.6)]:
        items.append(op_deck(nm, c, t, v, servo_body() + MIRROR))
    for c, t in [("tt", -40), ("tt", 27), ("tt", 125), ("ss", 125), ("ff", -40)]:
        items.append(op_deck(f"cas_{c}_{t}", c, t, 3.3,
                             servo_body(cascode=True) + mirror_with_sense(True),
                             prints=PRINTS.replace("v(top)", "v(topm)").replace("v(vb)", "v(vbm)")
                             + " v(cbias) v(cs)"))
    for vos in [-0.005, -0.002, 0.002, 0.005]:
        items.append(op_deck(f"servo_vos{int(vos*1000):+d}m", "tt", 27, 3.3,
                             servo_body(vos=vos) + MIRROR))
    for sc in [0.995, 1.005]:
        items.append(op_deck(f"servo_rset{sc}", "tt", 27, 3.3,
                             servo_body(rset_scale=sc) + MIRROR))
    # decoupled resistor corners at 27C (trim range bound)
    for nm, c, rc in [("servo_tt_res_ss", "tt", "ss"), ("servo_tt_res_ff", "tt", "ff"),
                      ("servo_ss_res_ff", "ss", "ff"), ("servo_ff_res_ss", "ff", "ss")]:
        items.append(op_deck(nm, c, 27, 3.3, servo_body() + MIRROR, res=rc))
    outs = run_batch(items); deck_count += len(items)
    for name, out in outs.items():
        R[name] = summarize_ref(parse_pt(out))
    print("phase1 done", len(items), flush=True)

    # Phase 2: one-point trim per process corner (trim at 27C/3.3V, 0.5% step)
    trim = {}
    items = []
    for c in ["tt", "ss", "ff"]:
        iref27 = R[f"servo_{c}_27"]["iref_uA"]
        scale_exact = iref27 / 100.0
        scale_q = round(scale_exact / 0.005) * 0.005
        trim[c] = {"iref27_untrimmed_uA": iref27, "rset_scale_exact": scale_exact,
                   "rset_scale_0p5pct_step": scale_q,
                   "rset_L_um": RSET_L0 * scale_q}
        for t in [-40, 27, 125]:
            items.append(op_deck(f"trim_{c}_{t}", c, t, 3.3,
                                 servo_body(rset_scale=scale_q) + MIRROR))
    R["trim"] = trim
    outs = run_batch(items); deck_count += len(items)
    for name, out in outs.items():
        R[name] = summarize_ref(parse_pt(out))
    print("phase2 trim done", len(items), flush=True)

    # Phase 3: tran startup/stability (c0 failure preserved, c20 candidate)
    items = [tran_deck("tran_servo_c0_tt27", "tt", 27, 3.3, None),
             tran_deck("tran_servo_c20_tt27", "tt", 27, 3.3, "20p"),
             tran_deck("tran_servo_c20_ffm40", "ff", -40, 3.3, "20p"),
             tran_deck("tran_servo_c20_ss125", "ss", 125, 3.3, "20p")]
    outs = run_batch(items); deck_count += len(items)
    for name in outs:
        R[name] = summarize_tran(name)
    print("phase3 tran done", flush=True)

    # Phase 4: generator ratio sweep schematic + extracted
    items = []
    for ratio in [1.05, 1.10, 1.15, 1.20, 1.25, 1.30]:
        for c, t in [("tt", 27), ("ff", -40), ("ss", 125)]:
            items.append(gen_schematic(f"gen_sch_r{ratio:.2f}_{c}_{t}", c, t, ratio))
            items.append(gen_extracted(f"gen_ext_r{ratio:.2f}_{c}_{t}", c, t, ratio))
    outs = run_batch(items); deck_count += len(items)
    for name, out in outs.items():
        R[name] = summarize_gen(parse_pt(out), extracted="_ext_" in name)
    print("phase4 gen done", len(items), flush=True)

    # Phase 5: servo mismatch MC tt27 (global off), n=10
    items = [op_deck(f"mc_servo_tt27_{i:02d}", "tt", 27, 3.3,
                     servo_body() + MIRROR, mismatch=True) for i in range(10)]
    outs = run_batch(items); deck_count += len(items)
    for name, out in outs.items():
        R[name] = summarize_ref(parse_pt(out))
    print("phase5 mc done", flush=True)


    # Phase 6: compensation alternatives (tran tt27; Miller also ff-40/ss125)
    items = []
    n, d = tran_deck("tran_servo_rc20k5p_tt27", "tt", 27, 3.3, None)
    items.append((n, d.replace(".tran", "Rcomp pg2 ncomp 20k\nCcomp ncomp vdd 5p\n.tran")))
    for nm, c, t in [("tran_servo_mil2p50k_tt27", "tt", 27),
                     ("tran_servo_mil2p50k_ffm40", "ff", -40),
                     ("tran_servo_mil2p50k_ss125", "ss", 125)]:
        n, d = tran_deck(nm, c, t, 3.3, None)
        items.append((n, d.replace(".tran", "Rcomp pg2 ncomp 50k\nCcomp ncomp vs 2p\n.tran")))
    n, d = tran_deck("tran_servo_lowbias_c5_tt27", "tt", 27, 3.3, "5p")
    d = d.replace("r_length=2864u", "r_length=11456u").replace("r_length=3264u", "r_length=13056u")
    items.append((n, d))
    outs = run_batch(items); deck_count += len(items)
    for name in outs:
        R[name] = summarize_tran(name)
    print("phase6 comp done", flush=True)

    R["meta"]["runner_decks"] = deck_count
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(R, f, indent=1)
    # CSV summary of reference decks
    with open(os.path.join(HERE, "results.csv"), "w") as f:
        f.write("deck,vref,vs_minus_vref_mV,iref_uA,igen_uA,iout_uA,iout_err_pct,"
                "ratio_err_pct,rout_kohm,idd_uA\n")
        for k in sorted(R):
            v = R[k]
            if isinstance(v, dict) and "iref_uA" in v and v["iref_uA"]:
                f.write(f"{k},{v.get('vref')},{v.get('vs_minus_vref_mV')},{v['iref_uA']:.3f},"
                        f"{v['igen_uA']:.3f},{v['iout_uA']:.3f},{v['iout_err_pct']:.3f},"
                        f"{v['ratio_err_pct']:.3f},{v.get('rout_kohm')},{v['idd_uA']:.1f}\n")
    print("TOTAL runner decks:", deck_count)
    for k in sorted(R):
        if k != "meta" and k != "trim":
            print(k, json.dumps(R[k])[:220])

if __name__ == "__main__":
    main()
