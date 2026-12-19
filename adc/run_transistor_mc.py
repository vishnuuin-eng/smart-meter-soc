#!/usr/bin/env python3
"""Hierarchical transistor-level Monte Carlo (milestone 5aw, 2026-12-19).

User decision (option B): transistor-level MC / spec evidence BEFORE any
SNDR re-spec or loop redesign, hierarchical circuit development:
OTA -> SC integrator -> comparator -> modulator -> 3-channel AFE.

PDK mismatch: GF180MCU ngspice models DO carry Pelgrom mismatch
(sm141064.spice .lib fets_mm: par_vth pfet 6.66 mV.um, nfet 7.148 mV.um,
agauss delvto/mulu0), gated by sw_stat_mismatch (design.ngspice default
0 = OFF; every prior sim in this project ran mismatch-off).

MODEL TRAP measured here: the mismatch subckt computes Pelgrom area from
w*l of ONE finger (par_weff = par*(w-par_w), par defaults to 1) and
ignores m=. Our blocks use w=10u m=N fingers everywhere (PDK bin cap),
so naive sw_stat_mismatch=1 overstates per-device sigma by sqrt(m)
(input pair m=12: 3.5x). The par= parameter exists exactly for this:
par=m makes the Pelgrom area the total finger area and is electrically
inert (only feeds p_sqrtarea). This script therefore runs BOTH:
  naive     = par stripped (as-instantiated before 5aw) -- upper bound
  corrected = par=m on every pfet/nfet_03v3 -- layout-intended fingers
and the design files were updated to par=m in 5aw (nominal unchanged,
verified below). agauss is evaluated at parse time: ngspice seed
commands do not reproduce a trial, so each trial is a fresh process and
only distributions are reproducible (sigma standard error ~1/sqrt(2N)).

Stages (argv, default ota comp int):
  ota   follower offset + supply current, tt corrected N=400,
        tt naive N=200, ss/ff corrected N=200; nominal mismatch-off
        control for both variants (must be identical).
  comp  Vid=0: stage-1 differential (va-vb before clk2) -> input-
        referred stage-1 offset via nominal preamp gain, N=200;
        decision probit at Vid=-10,-5,0,5,10 mV (N=80 each) ->
        total comparator offset sigma (stage1+stage2).
  int   SC integrator (Cs=Cd=2p Cf=4p as-built Int1): per-cycle step
        at Vin=Vcm (offset step) and Vin=Vcm+200mV (coefficient),
        N=60 each, corrected.
  mod   full sd_mod2 DC +200mV / 0mV density + Idd, mismatch on,
        N=12 each (320 us decks; slow).
  afe3  3-channel DC density + Idd, mismatch on, N=6 (slow).
Decks/raw go to /tmp/smartmeter_mc (not committed); summary printed.
Run from this directory.
"""
import math
import os
import re
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NGSPICE = os.environ.get("NGSPICE", "/home/hatch/workspace/tools/ngspice/bin/ngspice")
TMP = "/tmp/smartmeter_mc"
os.makedirs(TMP, exist_ok=True)
MOS = {"tt": "typical", "ss": "ss", "ff": "ff"}
BJT = {"tt": "bjt_typical", "ss": "bjt_ss", "ff": "bjt_ff"}
RES = {"tt": "res_typical", "ss": "res_ss", "ff": "res_ff"}
T = 1.220703125e-6

SRC = ["bias_gen.spice", "bias_gen_lp.spice", "ota_fc_v2.spice",
       "ota_fc_v3.spice", "comp_latch.spice", "clkgen_no.spice",
       "bandgap.spice", "sd_mod2.spice", "afe3.spice"]


def variant_files(corrected):
    """Write par-corrected (or par-stripped) copies of the block files."""
    tag = "corr" if corrected else "naive"
    out = {}
    for name in SRC:
        with open(os.path.join(HERE, name)) as f:
            txt = f.read()
        lines = []
        for line in txt.splitlines():
            if re.search(r"[pn]fet_03v3", line) and not line.startswith("*"):
                line = re.sub(r"\s+par=\S+", "", line)
                m = re.search(r"\bm=(\d+)", line)
                if corrected and m:
                    line = line.rstrip() + f" par={m.group(1)}"
            lines.append(line)
        path = os.path.join(TMP, f"{tag}_{name}")
        with open(path, "w") as f:
            f.write("\n".join(lines) + "\n")
        out[name] = path
    return out


CORR = variant_files(True)
NAIVE = variant_files(False)


def run_ngspice(deck):
    r = subprocess.run([NGSPICE, "-b"], input=deck, cwd=HERE,
                       capture_output=True, text=True, timeout=900)
    return r.stdout + r.stderr


def parallel(fn, n, workers=4):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, range(n)))


def stats(vals, unit="mV", scale=1e3):
    v = [x * scale for x in vals if x is not None]
    if not v:
        return "no data"
    v_s = sorted(v)
    return (f"N={len(v)} mean={statistics.mean(v):+.3f} "
            f"sigma={statistics.stdev(v) if len(v) > 1 else 0:.3f} "
            f"min={v_s[0]:+.3f} p5={v_s[len(v)//20]:+.3f} "
            f"med={v_s[len(v)//2]:+.3f} p95={v_s[-len(v)//20-1]:+.3f} "
            f"max={v_s[-1]:+.3f} {unit}")


def header(corner, mismatch, files, includes):
    inc = "".join(f".include {files[i]}\n" for i in includes)
    return (f"mc deck {corner}\n"
            f".include {PDK}/design.ngspice\n"
            f".param sw_stat_mismatch={1 if mismatch else 0}\n"
            f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {BJT[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {RES[corner]}\n"
            ".options temp=25\n" + inc)


# ---------------- OTA ----------------

def ota_trial(args):
    corner, mismatch, files = args
    deck = (header(corner, mismatch, files,
                   ["bias_gen.spice", "ota_fc_v3.spice"]) +
            "Vdd vdd 0 3.3\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n"
            "Vin inp 0 1.65\n"
            "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3\n"
            "Cl out 0 1p\n.control\nop\nprint v(out) i(vdd)\n.endc\n.end\n")
    log = run_ngspice(deck)
    mo = re.search(r"v\(out\)\s*=\s*([-\d.e+]+)", log)
    mi = re.search(r"i\(vdd\)\s*=\s*([-\d.e+]+)", log)
    if not mo:
        return None
    return float(mo.group(1)) - 1.65, -float(mi.group(1)) if mi else None


def stage_ota():
    print("== OTA follower offset (Vcm=1.65, Ibias=12u) ==")
    for label, files in [("naive", NAIVE), ("corrected", CORR)]:
        r = ota_trial(("tt", False, files))
        print(f"nominal mismatch-off {label}: offset {r[0]*1e3:+.4f} mV "
              f"Idd {r[1]*1e6:.1f} uA")
    for corner, n, files, label in [
            ("tt", 400, CORR, "corrected"), ("tt", 200, NAIVE, "naive"),
            ("ss", 200, CORR, "corrected"), ("ff", 200, CORR, "corrected")]:
        res = parallel(lambda i: ota_trial((corner, True, files)), n)
        offs = [r[0] for r in res if r]
        idds = [r[1] for r in res if r and r[1]]
        print(f"OTA {corner} {label}: offset {stats(offs)}")
        print(f"OTA {corner} {label}: Idd {stats(idds, 'uA', 1e6)}")


# ---------------- comparator ----------------

def comp_trial(args):
    vid, mismatch = args
    deck = (header("tt", mismatch, CORR, ["comp_latch.spice"]) +
            "Vdd vdd 0 3.3\n"
            f"Vinp inp 0 {1.65 + vid/2}\nVinn inn 0 {1.65 - vid/2}\n"
            "Vclk1 clk1n 0 PULSE(3.3 0 0.1u 2n 2n 0.3u 1u)\n"
            "Vclk2 clk2 0 PULSE(0 3.3 0.176u 2n 2n 0.224u 1u)\n"  # modulator timing: clk2=phi2+76ns, clk1n=inv(phi2)

            "Vpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\n"
            "Xcmp inp inn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 comp_latch\n"
            "Clp outp 0 20f\nClb outb 0 20f\n"
            ".ic v(outp)=3.3 v(outb)=3.3\n.tran 0.5n 0.45u\n"
            ".control\nrun\n"
            "meas tran va1 find v(xcmp.va) at=0.17u\n"
            "meas tran vb1 find v(xcmp.vb) at=0.17u\n"
            "meas tran outpend find v(outp) at=0.38u\n"
            ".endc\n.end\n")
    log = run_ngspice(deck)
    ma = re.search(r"va1\s*=\s*([-\d.e+]+)", log)
    mb = re.search(r"vb1\s*=\s*([-\d.e+]+)", log)
    mo = re.search(r"outpend\s*=\s*([-\d.e+]+)", log)
    if not ma or not mb or not mo:
        return None
    return float(ma.group(1)) - float(mb.group(1)), 1 if float(mo.group(1)) > 1.65 else 0


def norm_cdf_inv(p):
    # Acklam approximation
    a = [-3.969683028665376e+01, 2.209460984245205e+02,
         -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02,
         -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01,
         -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01,
         2.445134137142996e+00, 3.754408661907416e+00]
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
                ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5]) * q / \
           (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def stage_comp():
    print("== comparator offset (tt, corrected, Vcm=1.65) ==")
    # nominal preamp gain: va-vb vs Vid, mismatch off
    pts = []
    for vid in (-0.01, -0.005, 0.0, 0.005, 0.01):
        r = comp_trial((vid, False))
        pts.append((vid, r[0], r[1]))
        print(f"nominal Vid={vid*1e3:+.0f}mV va-vb={r[0]*1e3:+.2f}mV "
              f"outp_high={r[1]}")
    gain = (pts[4][1] - pts[0][1]) / (pts[4][0] - pts[0][0])  # negative
    print(f"stage-1 gain va-vb/Vid = {gain:.2f}")
    res = parallel(lambda i: comp_trial((0.0, True)), 200)
    vos1 = [-r[0] / gain for r in res if r]  # va-vb = gain*(Vid+Vos)
    print(f"comp stage-1 input-referred offset: {stats(vos1)}")
    # probit of total offset (stage1+stage2 latch)
    xs, ys = [], []
    for vid in (-0.003, -0.002, -0.001, 0.0, 0.001, 0.002, 0.003):
        res = parallel(lambda i, v=vid: comp_trial((v, True)), 80)
        p = sum(r[1] for r in res if r) / len([r for r in res if r])
        print(f"probit Vid={vid*1e3:+.0f}mV P(outp high)={p:.3f} N=80")
        if 0.02 < p < 0.98:
            xs.append(vid)
            ys.append(norm_cdf_inv(p))
    if len(xs) >= 2:
        n = len(xs)
        mx, my = sum(xs)/n, sum(ys)/n
        slope = sum((x-mx)*(y-my) for x, y in zip(xs, ys)) / \
            sum((x-mx)**2 for x in xs)
        inter = my - slope * mx
        print(f"comp total offset probit: sigma={1/slope*1e3:.2f} mV "
              f"mean={-inter/slope*1e3:+.2f} mV (P=Phi((Vid-mean)/sigma))")


# ---------------- SC integrator ----------------

def int_trial(vin):
    deck = (header("tt", True, CORR, ["bias_gen.spice", "ota_fc_v3.spice"]) +
            ".model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)\n"
            "Vdd vdd 0 3.3\nVcm vcm 0 1.65\n"
            "Ipb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n"
            "Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3\n"
            f"Vin vin 0 {vin}\n"
            "Vphi1 phi1 0 PULSE(0 3.3 0.05u 5n 5n 0.5u 1.220703125u)\n"
            "Vphi2 phi2 0 PULSE(0 3.3 0.65u 5n 5n 0.5u 1.220703125u)\n"
            "Vrst rst 0 PULSE(0 3.3 0 5n 5n 0.04u 20u)\n"
            "Cs ns nb 2p\nS1 ns vin phi1 0 swmod\nS2 ns vcm phi2 0 swmod\n"
            "S3 nb vcm phi1 0 swmod\nS4 nb n1 phi2 0 swmod\n"
            "Cf out n1 4p\nSrst out n1 rst 0 swmod\nCl out 0 1p\n"
            ".ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nb)=1.65\n"
            ".tran 2n 8.6u\n.control\nrun\n"
            # out at phi2 end of cycles 3 and 6 (phi2 ends 1.15u+kT)
            "meas tran o3 find v(out) at=3.59u\n"
            "meas tran o6 find v(out) at=7.25u\n"
            ".endc\n.end\n")
    log = run_ngspice(deck)
    m3 = re.search(r"o3\s*=\s*([-\d.e+]+)", log)
    m6 = re.search(r"o6\s*=\s*([-\d.e+]+)", log)
    if not m3 or not m6:
        return None
    return (float(m6.group(1)) - float(m3.group(1))) / 3.0  # step/cycle


def stage_int():
    print("== SC integrator Int1 (Cs=2p Cf=4p, tt corrected) ==")
    for vin, label in [(1.65, "Vin=Vcm offset step/cycle"),
                       (1.85, "Vin=Vcm+200mV step/cycle (ideal +100mV)")]:
        res = parallel(lambda i, v=vin: int_trial(v), 60)
        print(f"{label}: {stats([r for r in res if r is not None])}")


# ---------------- modulator / 3ch ----------------

def lfsr_bits(n, seed=0xACE1):
    s, out = seed, []
    for _ in range(n):
        out.append((s >> 15) & 1)
        fb = ((s >> 15) ^ (s >> 13) ^ (s >> 12) ^ (s >> 10)) & 1
        s = ((s << 1) & 0xFFFF) | fb
    return out


def pwl(name, vals, tstop):
    pts = []
    for k, v in enumerate(vals):
        t0 = k * T
        if t0 > tstop:
            break
        if k == 0:
            pts.append(f"0 {v*3.3:.2f}")
        else:
            pts.append(f"{t0*1e6:.4f}u {vals[k-1]*3.3:.2f} "
                       f"{(t0+2e-9)*1e6:.4f}u {v*3.3:.2f}")
    return f"{name} {name[1:].lower()} 0 PWL(" + " ".join(pts) + ")\n"


def parse_raw(path):
    with open(path) as f:
        txt = f.read()
    i = txt.index("Values:")
    toks = []
    for t in txt[i + 7:].split():
        for part in t.split(","):
            try:
                toks.append(float(part))
            except ValueError:
                pass
    nv = int(re.search(r"No\. Variables:\s*(\d+)", txt).group(1))
    per = 1 + nv
    return [toks[k + 1:k + per] for k in range(0, len(toks) - per + 1, per)]


def mod_trial(args):
    vin, idx = args
    tstop = 160e-6
    n = int(tstop / T) + 2
    p = lfsr_bits(n)
    dit, ditb = p, [1] + [1 - p[k - 1] for k in range(1, n)]
    raw = os.path.join(TMP, f"mod_{idx}.raw")
    deck = (header("tt", True, CORR,
                   ["bias_gen_lp.spice", "bandgap.spice", "bias_gen.spice",
                    "ota_fc_v2.spice", "ota_fc_v3.spice", "comp_latch.spice",
                    "clkgen_no.spice", "sd_mod2.spice"]) +
            ".model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)\n"
            "Vdd vdd 0 PULSE(0 3.3 1u 20u 20u 3m 6m)\n"
            "Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 0.534057617u 1.220703125u)\n"
            "Vphi2 phi2 0 PULSE(0 3.3 0.610351562u 2n 2n 0.534057617u 1.220703125u)\n"
            "Vclk2 clk2 0 PULSE(0 3.3 0.686645508u 2n 2n 0.381469727u 1.220703125u)\n"
            "Ven en 0 PULSE(0 3.3 0.991821289u 2n 2n 0.076293945u 1.220703125u)\n"
            "Vrst rst 0 PULSE(0 3.3 40u 5n 5n 0.04u 3m)\n"
            + pwl("Vdit", dit, tstop) + pwl("Vditb", ditb, tstop) +
            "Xmod vin rst phi1 phi2 clk2 en bit vdd 0 dit ditb sd_mod2\n"
            f"Vin vin 0 {vin}\n.tran 2n 160u\n.control\nrun\n"
            f"set filetype=ascii\nwrite {raw} v(bit) v(xmod.out) "
            "v(xmod.out1) i(vdd)\n.endc\n.end\n")
    run_ngspice(deck)
    rows = parse_raw(raw)
    # sample bit at en fall (cycle k: t=kT+1.068u), k=140..255
    bits, idd = [], []
    for k in range(55, 125):
        t = k * T + 1.068e-6
        row = min(rows, key=lambda r: abs(r[0] - t))
        bits.append(1 if row[1] > 1.65 else 0)
    seg = [r for r in rows if 80e-6 < r[0] < 160e-6]
    idd = -sum(seg[i][4] * (seg[i+1][0] - seg[i][0])
               for i in range(len(seg) - 1)) / (seg[-1][0] - seg[0][0])
    o1 = [r[3] for r in seg]
    return sum(bits) / len(bits), idd, min(o1), max(o1)


def stage_mod():
    print("== sd_mod2 DC density, mismatch on, tt corrected, dither on ==")
    for vin, expect in [(1.85, 0.250), (1.65, 0.500)]:
        res = parallel(lambda i, v=vin: mod_trial((v, i)), 6, workers=2)
        dens = [r[0] for r in res]
        print(f"Vin={vin} expect density {expect}: "
              f"{stats(dens, '', 1)}")
        print(f"  Idd {stats([r[1] for r in res], 'uA', 1e6)}  "
              f"out1 range overall [{min(r[2] for r in res):.2f},"
              f"{max(r[3] for r in res):.2f}] V")


def afe3_trial(idx, mismatch=True, dither=True):
    tstop = 160e-6
    n = int(tstop / T) + 2
    raws = os.path.join(TMP, f"afe3_{idx}.raw")
    deck = header("tt", mismatch, CORR,
                  ["bias_gen_lp.spice", "bandgap.spice", "bias_gen.spice",
                   "ota_fc_v2.spice", "ota_fc_v3.spice", "comp_latch.spice",
                   "clkgen_no.spice", "sd_mod2.spice", "afe3.spice"])
    deck += (".model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)\n"
             "Vdd vdd 0 PULSE(0 3.3 1u 20u 20u 3m 6m)\n"
             "Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 0.534057617u 1.220703125u)\n"
             "Vphi2 phi2 0 PULSE(0 3.3 0.610351562u 2n 2n 0.534057617u 1.220703125u)\n"
             "Vclk2 clk2 0 PULSE(0 3.3 0.686645508u 2n 2n 0.381469727u 1.220703125u)\n"
             "Ven en 0 PULSE(0 3.3 0.991821289u 2n 2n 0.076293945u 1.220703125u)\n"
             "Vrst rst 0 PULSE(0 3.3 40u 5n 5n 0.04u 3m)\n")
    for j, seed in enumerate([0xACE1, 0x1D3F, 0x77A5]):
        p = lfsr_bits(n, seed)
        dit, ditb = (p, [1] + [1 - p[k - 1] for k in range(1, n)]) if dither else ([1]*n, [0]*n)
        # pwl() derives node from source name[1:]: Vditv -> ditv etc.
        deck += pwl("V" + ["ditv", "diti", "ditn"][j], dit, tstop)
        deck += pwl("V" + ["ditbv", "ditbi", "ditbn"][j], ditb, tstop)
    deck += ("Xafe vinv vini vinn rst phi1 phi2 clk2 en bitv biti bitn "
             "vdd 0 ditv ditbv diti ditbi ditn ditbn afe3\n"
             "Vvinv vinv 0 1.85\nVvini vini 0 1.45\nVvinn vinn 0 1.75\n"
             ".tran 2n 160u\n.control\nrun\nset filetype=ascii\n"
             f"write {raws} v(bitv) v(biti) v(bitn) i(vdd)\n.endc\n.end\n")
    run_ngspice(deck)
    rows = parse_raw(raws)
    dens = []
    for col in (1, 2, 3):
        bits = []
        for k in range(55, 125):
            t = k * T + 1.068e-6
            row = min(rows, key=lambda r: abs(r[0] - t))
            bits.append(1 if row[col] > 1.65 else 0)
        dens.append(sum(bits) / len(bits))
    seg = [r for r in rows if 80e-6 < r[0] < 160e-6]
    idd = -sum(seg[i][4] * (seg[i+1][0] - seg[i][0])
               for i in range(len(seg) - 1)) / (seg[-1][0] - seg[0][0])
    return dens, idd


def stage_afe3():
    print("== afe3 DC densities (V +200mV exp .250, I -200mV exp .750, "
          "N +100mV exp .375), mismatch on ==")
    res = parallel(afe3_trial, 4, workers=2)
    for j, name in enumerate(["V", "I", "N"]):
        print(f"ch {name}: {stats([r[0][j] for r in res], '', 1)}")
    print(f"Idd {stats([r[1] for r in res], 'uA', 1e6)}")


if __name__ == "__main__":
    stages = sys.argv[1:] or ["ota", "comp", "int"]
    for s in stages:
        {"ota": stage_ota, "comp": stage_comp, "int": stage_int,
         "mod": stage_mod, "afe3": stage_afe3}[s]()
