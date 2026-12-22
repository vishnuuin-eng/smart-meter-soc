#!/usr/bin/env python3
"""Mission008-A startup containment for Mission007 servo Vref/Rset reference.

Circuit reused verbatim from mission007/ref/run_mission007_ref.py (bandgap +
ota_fc_v3 servo, Miller 50k+2pF pg2->vs, PMOS m4/m16/m18, W40/L1.5 cascode
mirror, Rset 556u/4u untrimmed). Vout fixed 1.65V (m007 used PWL for Rout;
here startup only).

PREDECLARED LIMITS (before any m008 run):
  L1 peak delivered Iref <= 1.5x final Iref (same deck final, last-20us mean)
  L2 peak delivered Iout <= 1.5x final Iout
  L3 settle +-2% of final Iref by ramp_end+50us (enable variants: also
     reported from enable; L3 judged from ramp_end, enable=ramp_end+20us)
  L4 excess charge Qex = int max(Iref_del-1.02*final,0)dt <= 1000 pC
  L5 final Iref within +-1% of same-corner baseline final (DC disturbance)
  L6 late-window (last 20us) Iref swing < 1% of final (stability)
  L7 extra static Idd vs baseline <= 10 uA (target, reported)
Internal (pre-isolation) peak also reported: isolation passing L1/L2 while
internal peak stays high is containment of the load, NOT a cure.
Enable signal is IDEAL external (POR42 owner-reserved, NOT executed/assumed):
en rises ramp_end+20us unless variant says early/soft. S-switches are ideal
(Ron=100, Roff=1e12, no charge injection) unless MOS-switch variant.
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECKS = os.path.join(HERE, "decks"); LOGS = os.path.join(HERE, "logs")
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
ADC = "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/adc"
MOS = {"tt": "typical", "ss": "ss", "ff": "ff"}
BJT = {"tt": "bjt_typical", "ss": "bjt_ss", "ff": "bjt_ff"}
RES = {"tt": "res_typical", "ss": "res_ss", "ff": "res_ff"}
LIMITS = {"peak_ratio_max": 1.5, "settle_after_ramp_end_us_max": 50.0,
          "qex_pC_max": 1000.0, "final_vs_baseline_pct_max": 1.0,
          "late_swing_pct_max": 1.0, "extra_idd_uA_max": 10.0}

def header(corner, temp):
    h = [f"m008startup {corner} T{temp}",
         f".include {PDK}/design.ngspice",
         f".lib {PDK}/sm141064.ngspice {MOS[corner]}",
         f".lib {PDK}/sm141064.ngspice {BJT[corner]}",
         f".lib {PDK}/sm141064.ngspice {RES[corner]}",
         f".options temp={temp} numdgt=10 abstol=1e-13"]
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

def deck(name, corner, temp, ramp_us, variant):
    """ramp_us: VDD 0->3.3 PWL starting 1us. variant: see VARIANTS."""
    t_ramp_end = 1.0 + ramp_us
    en_delay = variant.get("en_delay_us", 20.0)
    en_rise = variant.get("en_rise_us", 1.0)
    if variant.get("en_at_vdd") is not None:  # early enable sensitivity
        frac = variant["en_at_vdd"] / 3.3
        t_en = 1.0 + frac * ramp_us
    else:
        t_en = t_ramp_end + en_delay
    t_stop = t_ramp_end + 140.0
    if variant.get("en_at_vdd") is not None:
        t_stop = max(t_stop, t_en + 140.0)
    step = 0.05 if ramp_us <= 100 else 2.0  # us, max step
    d = header(corner, temp)
    d += f"Vdd vdd 0 PWL(0 0 1u 0 {t_ramp_end}u 3.3 {t_stop+10}u 3.3)\n"
    d += (f"Ven en 0 PWL(0 0 {t_en}u 0 {t_en+en_rise}u 3.3 {t_stop+10}u 3.3)\n"
          f"Venb enb 0 PWL(0 3.3 {t_en}u 3.3 {t_en+en_rise}u 0 {t_stop+10}u 0)\n")
    d += BG
    d += """Xsvgen vdd 0 spb_tail spb_fold snb_cascn bias_gen_lp
XRspb spb_tail 0 vdd ppolyf_u_1k r_length=2864u r_width=4u
XRsnb vdd spb_fold 0 ppolyf_u_1k r_length=3264u r_width=4u
"""
    ota_out = "pg2o" if (variant.get("ota_isolate") or variant.get("rlim")) else "pg2"
    d += f"Xsv vs vref {ota_out} vdd 0 spb_tail spb_fold snb_cascn ota_fc_v3\n"
    if variant.get("ota_isolate"):
        d += "Sota pg2o pg2 en 0 swmod\n"
    if variant.get("rlim"):
        d += f"Rlim pg2o pg2 {variant['rlim']}\nCpg pg2 vdd {variant.get('cpg','2p')}\n"
    d += """Xmpset vs pg2 vdd vdd pfet_03v3 w=10u l=2u m=4 par=4
XRset vs 0 vdd ppolyf_u r_length=556.00u r_width=4u
Xmpref tref pg2 vdd vdd pfet_03v3 w=10u l=2u m=16 par=16
Xmpgen tgen pg2 vdd vdd pfet_03v3 w=10u l=2u m=18 par=18
"""
    if variant.get("iso_out"):
        if variant.get("iso_mos"):
            # PMOS series switches, gate=enb (on after enable), W40/L1
            d += """Vsref tref tref2 0
Vsgen tgen tgen2 0
Xiso1 topd enb tref2 tref2 pfet_03v3 w=10u l=1u m=4 par=4
Xiso2 vbd enb tgen2 tgen2 pfet_03v3 w=10u l=1u m=4 par=4
Vdel topd top 0
Vdelg vbd vb 0
"""
        else:
            d += """Vsref tref tref2 0
Vsgen tgen tgen2 0
Siso1 tref2 topd en 0 swmod
Siso2 tgen2 vbd en 0 swmod
Vdel topd top 0
Vdelg vbd vb 0
"""
        # pull mirror nodes down while isolated (off after enable)
        d += """Xpdt top enb 0 0 nfet_03v3 w=2u l=1u m=1 par=1
Xpdv vb enb 0 0 nfet_03v3 w=2u l=1u m=1 par=1
"""
    else:
        d += "Vsref tref top 0\nVsgen tgen vb 0\nVdel top topd 0\nVdelg vb vbd 0\n"
        # Vdel senses delivered current (topd floating stub draws ~0)
    d += MIRROR
    # containment variants
    if variant.get("clamp_m"):
        m = variant["clamp_m"]
        d += (f"Xcl1 clm clm vdd vdd pfet_03v3 w=10u l=1u m={m} par={m}\n"
              f"Xcl2 pg2 pg2 clm clm pfet_03v3 w=10u l=1u m={m} par={m}\n")
    if variant.get("precharge"):
        # replica diode PMOS m4 + Rrep to gnd (~25uA tt), switch to pg2 until en
        d += f"""Xrep pgrep pgrep vdd vdd pfet_03v3 w=10u l=2u m=4 par=4
XRrep pgrep 0 vdd ppolyf_u r_length={variant.get("rrep_L","485")}u r_width=4u
Spre pg2 pgrep enb 0 swmod
"""
    if variant.get("hold_off"):
        d += "Shold pg2 vdd enb 0 swmod\n"
    rcomp = variant.get("rcomp", "50k"); ccomp = variant.get("ccomp", "2p")
    d += f"Rcomp pg2 ncomp {rcomp}\nCcomp ncomp vs {ccomp}\n"
    if variant.get("cpg_only"):
        d += f"Cpg pg2 vdd {variant['cpg_only']}\n"
    d += "Vout out 0 1.65\n"
    d += ".model swmod SW(Ron=100 Roff=1e12 Vt=1.65 Vh=0.1)\n"
    d += f".tran {step}u {t_stop}u\n.control\nrun\nset filetype=ascii\n"
    d += (f"write {LOGS}/{name}.raw v(vdd) v(en) v(vref) v(vs) v(pg2) v(top) v(vb) "
          "i(vsref) i(vdel) i(vdelg) i(vout) i(vdd)\n.endc\n.end\n")
    meta = {"corner": corner, "temp": temp, "ramp_us": ramp_us,
            "t_ramp_end_us": t_ramp_end, "t_en_us": t_en, "t_stop_us": t_stop,
            "variant": {k: v for k, v in variant.items()}}
    return name, d, meta

VARIANTS = {
    "base": {},
    "clamp_m1": {"clamp_m": 1},
    "clamp_m4": {"clamp_m": 4},
    "clamp_m16": {"clamp_m": 16},
    "prechg": {"precharge": True},
    "prechg_isota": {"precharge": True, "ota_isolate": True},
    "prechg_isota_soft": {"precharge": True, "ota_isolate": True, "en_rise_us": 20.0},
    "ctrl_en": {"hold_off": True, "ota_isolate": True},
    "ctrl_en_soft": {"hold_off": True, "ota_isolate": True, "en_rise_us": 20.0},
    "iso_out": {"iso_out": True},
    "iso_out_mos": {"iso_out": True, "iso_mos": True},
    "mil5p": {"ccomp": "5p"},
    "mil2p_cpg5p": {"cpg_only": "5p"},
    "mil2p_r10k": {"rcomp": "10k"},
    "slew_rlim1m": {"rlim": "1Meg"},
    "slew_rlim5m": {"rlim": "5Meg"},
    "combo_prechg_iso": {"precharge": True, "ota_isolate": True, "iso_out": True},
    "combo_clamp_iso": {"clamp_m": 4, "iso_out": True},
    "prechgfix_isota": {"precharge": True, "ota_isolate": True, "rrep_L": "1024"},
    "prechgfix_isota_iso": {"precharge": True, "ota_isolate": True, "rrep_L": "1024", "iso_out": True, "iso_mos": True},
    "ctrl_en_iso_mos": {"hold_off": True, "ota_isolate": True, "iso_out": True, "iso_mos": True},
    "cpg5p_ctrl_en": {"cpg_only": "5p", "hold_off": True, "ota_isolate": True},
    "prechg_isota_early25": {"precharge": True, "ota_isolate": True, "en_at_vdd": 2.5},
    "iso_out_early25": {"iso_out": True, "en_at_vdd": 2.5},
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

def summarize(name, meta):
    path = os.path.join(LOGS, name + ".raw")
    if not os.path.exists(path):
        return {**meta, "error": "no_raw_timeout_or_fail"}
    vars_, data = parse_raw(path); idx = {v: k for k, v in enumerate(vars_)}
    t = [r[0] * 1e6 for r in data]  # us
    def col(v, scale=1.0): return [r[idx[v]] * scale for r in data]
    iref_int = col("i(vsref)", 1e6)
    # delivered: iso -> i(vdel) flows topd->top; non-iso stub Vdel top->topd ~0,
    # delivered = internal. Detect by variant.
    if meta["variant"].get("iso_out"):
        iref_del = col("i(vdel)", 1e6); igen_del = col("i(vdelg)", 1e6)
    else:
        iref_del = iref_int; igen_del = col("i(vsgen)", 1e6) if "i(vsgen)" in idx else [0]*len(t)
    iout = col("i(vout)", -1e6); idd = col("i(vdd)", -1e6)
    vref = col("v(vref)"); pg2 = col("v(pg2)"); vs = col("v(vs)")
    t_stop = meta["t_stop_us"]
    fin = [k for k in range(len(t)) if t[k] >= t_stop - 20]
    def mean(a): return sum(a[k] for k in fin) / len(fin)
    f_iref, f_iout, f_idd, f_vref = mean(iref_del), mean(iout), mean(idd), mean(vref)
    def peak(a):
        k = max(range(len(t)), key=lambda k: a[k]); return a[k], t[k]
    pk_del, t_pk = peak(iref_del); pk_int, t_pk_int = peak(iref_int)
    pk_iout, t_pk_iout = peak(iout); pk_idd, _ = peak(idd)
    # settle: last exit from +-2% band (delivered), before final window
    bad = [t[k] for k in range(len(t)) if t[k] < t_stop - 20
           and abs(iref_del[k] / f_iref - 1) > 0.02]
    settle = max(bad) if bad else 0.0
    # excess charge / energy (delivered, above 1.02*final)
    qex = 0.0; eex = 0.0; vdd = col("v(vdd)")
    for k in range(1, len(t)):
        ex = max(iref_del[k] - 1.02 * f_iref, 0.0)  # uA
        dt = (t[k] - t[k-1])  # us -> uA*us = pC
        qex += ex * dt; eex += ex * dt * vdd[k]  # pJ approx at vdd
    late = [iref_del[k] for k in fin]
    out = {**meta,
           "final_iref_uA": f_iref, "final_iout_uA": f_iout,
           "final_iout_err_pct": (f_iout / 400 - 1) * 100,
           "final_idd_uA": f_idd, "final_vref_V": f_vref,
           "peak_iref_del_uA": pk_del, "peak_iref_del_ratio": pk_del / f_iref,
           "t_peak_del_us": t_pk,
           "peak_iref_int_uA": pk_int, "peak_iref_int_ratio": pk_int / f_iref,
           "t_peak_int_us": t_pk_int,
           "peak_iout_uA": pk_iout, "peak_iout_ratio": pk_iout / f_iout,
           "t_peak_iout_us": t_pk_iout,
           "peak_idd_uA": pk_idd,
           "settle_2pct_us": settle,
           "settle_after_ramp_end_us": settle - meta["t_ramp_end_us"],
           "settle_after_en_us": settle - meta["t_en_us"],
           "qex_pC": qex, "eex_pJ_at_vdd": eex,
           "pg2_min_V": min(pg2), "vs_max_V": max(vs),
           "vref_max_dev_mV": max(abs(v - f_vref) for v in vref) * 1e3,
           "late_swing_uA": max(late) - min(late),
           "n_points": len(t)}
    out["pass_L1_peak"] = out["peak_iref_del_ratio"] <= LIMITS["peak_ratio_max"]
    out["pass_L2_iout_peak"] = out["peak_iout_ratio"] <= LIMITS["peak_ratio_max"]
    out["pass_L3_settle"] = out["settle_after_ramp_end_us"] <= LIMITS["settle_after_ramp_end_us_max"]
    out["pass_L4_qex"] = qex <= LIMITS["qex_pC_max"]
    out["pass_L6_swing"] = (out["late_swing_uA"] / f_iref * 100) <= LIMITS["late_swing_pct_max"]
    return out

def run_one(item):
    name, d, meta = item
    path = os.path.join(DECKS, name + ".spice")
    with open(path, "w") as f: f.write(d)
    if os.environ.get("REUSE") and os.path.exists(os.path.join(LOGS, name + ".raw")):
        return name, meta
    try:
        r = subprocess.run(["ngspice", "-b", path], capture_output=True,
                           text=True, timeout=600)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode(errors="ignore") + "\nTIMEOUT\n"
    with open(os.path.join(LOGS, name + ".log"), "w") as f: f.write(out)
    return name, meta

def run_batch(items):
    with ThreadPoolExecutor(max_workers=3) as ex:
        done = list(ex.map(run_one, items))
    return {name: summarize(name, meta) for name, meta in done}

def tag(ramp):
    return {1: "r1u", 100: "r100u", 10000: "r10m", 20: "r20u"}[ramp]

def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else "screen"
    R = {}
    res_path = os.path.join(HERE, "results_startup.json")
    if os.path.exists(res_path):
        R = json.load(open(res_path)).get("decks", {})
    items = []
    if phase == "base":
        for c, temp in [("tt", 27), ("ff", -40), ("ss", 125)]:
            for ramp in [1, 100, 10000]:
                nm = f"base_{c}{temp}_{tag(ramp)}"
                items.append(deck(nm, c, temp, ramp, VARIANTS["base"]))
    elif phase == "screen":
        vs = ["clamp_m1", "clamp_m4", "clamp_m16", "prechg", "prechg_isota",
              "prechg_isota_soft", "ctrl_en", "ctrl_en_soft", "iso_out",
              "mil5p", "mil2p_cpg5p", "mil2p_r10k", "slew_rlim1m", "slew_rlim5m"]
        for c, temp in [("tt", 27), ("ff", -40)]:
            for v in vs:
                nm = f"{v}_{c}{temp}_r1u"
                items.append(deck(nm, c, temp, 1, VARIANTS[v]))
    elif phase == "confirm":
        # filled after screen: variants x corners x ramps from argv[2] csv
        vs = sys.argv[2].split(",")
        for v in vs:
            for c, temp in [("tt", 27), ("ff", -40), ("ss", 125)]:
                for ramp in [1, 100, 10000]:
                    nm = f"{v}_{c}{temp}_{tag(ramp)}"
                    items.append(deck(nm, c, temp, ramp, VARIANTS[v]))
    elif phase == "extra":
        specs = [("iso_out_mos", "tt", 27, 1), ("iso_out_mos", "ff", -40, 1),
                 ("combo_prechg_iso", "tt", 27, 1), ("combo_prechg_iso", "ff", -40, 1),
                 ("combo_clamp_iso", "tt", 27, 1),
                 ("prechg_isota_early25", "tt", 27, 10000),
                 ("iso_out_early25", "tt", 27, 10000),
                 ("base", "tt", 27, 20)]
        for v, c, temp, ramp in specs:
            nm = f"{v}_{c}{temp}_{tag(ramp)}"
            items.append(deck(nm, c, temp, ramp, VARIANTS[v]))
    print(f"phase {phase}: {len(items)} decks", flush=True)
    R.update(run_batch(items))
    # L5/L7 vs same corner/ramp baseline where available
    for k, v in R.items():
        if "error" in v: continue
        bk = f"base_{v['corner']}{v['temp']}_{tag(v['ramp_us'])}"
        if bk in R and "final_iref_uA" in R[bk]:
            v["final_vs_baseline_pct"] = (v["final_iref_uA"] / R[bk]["final_iref_uA"] - 1) * 100
            v["extra_idd_uA"] = v["final_idd_uA"] - R[bk]["final_idd_uA"]
            v["pass_L5_final"] = abs(v["final_vs_baseline_pct"]) <= LIMITS["final_vs_baseline_pct_max"]
            v["pass_L7_idd"] = v["extra_idd_uA"] <= LIMITS["extra_idd_uA_max"]
    with open(res_path, "w") as f:
        json.dump({"limits_predeclared": LIMITS, "decks": R}, f, indent=1)
    for name, _, _ in items:
        v = R[name]
        if "error" in v:
            print(name, "ERROR", v["error"]); continue
        print(f"{name:34s} pkDel={v['peak_iref_del_ratio']:6.2f}x pkInt={v['peak_iref_int_ratio']:6.2f}x "
              f"pkIout={v['peak_iout_ratio']:6.2f}x settle-rampEnd={v['settle_after_ramp_end_us']:8.1f}us "
              f"Qex={v['qex_pC']:8.0f}pC finIref={v['final_iref_uA']:7.2f}uA "
              f"pg2min={v['pg2_min_V']:.2f} swing={v['late_swing_uA']:.3f}uA "
              f"L1={v['pass_L1_peak']} L3={v['pass_L3_settle']} L4={v['pass_L4_qex']}")

if __name__ == "__main__":
    main()
