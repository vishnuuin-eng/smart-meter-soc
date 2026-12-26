#!/usr/bin/env python3
"""Mission091-A: fix bootstrap transition charge/droop integrated FAIL (090:
gain -18..-23%). Candidate w1.25 Rf=16.510k, real driver integrated.
Diagnosis (090 raw): driver gate edges 74-88ns EARLY vs ideal clocks while
chbr demodulator fixed -> inverted-signal window each transition; div reset
stepped BEFORE link disconnect on turn-off (dragged gate through partial
conduction); Cb small -> charge-sharing droop/two-step edge.
Fix v2: (1) cmd re-aligned to ideal edge reference (chbr guard lag retained,
Drung guard-band / Pertijs settling-phase analogue); (2) div = cmd delayed
+25ns both edges: lift after link connect, reset after disconnect+pull;
(3) stronger link/pull/precharge widths, larger Cb + divider caps (lower
droop/impedance, Kim ref-driver upsizing analogue); (4) diag variant shifts
chbr only, to falsify/quantify misalignment share.
Stages: base diag v1 v2 corners standalone startup thd mc noise
NO layout, NO push, production frozen/HOLD, temp<=105C.
[M] measured [E] arithmetic/model [U] idealised/unqualified."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, time, sys
M = pathlib.Path(__file__).parent.parent; REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks", "logs", "raw", "results"): (M / d).mkdir(exist_ok=True)
CORNERS = {"ss105": ("ss", 105, 3.0), "ssm40": ("ss", -40, 3.0),
           "tt27": ("typical", 27, 3.3), "ffm40": ("ff", -40, 3.6)}
W_SW, RF = 1.25, 16510.0
pga_tmpl = (REC / "mission069_analog/decks/pga_swi03_swm10_ss105_dc0.spice").read_text()
assert hashlib.sha256(pga_tmpl.encode()).hexdigest() == \
    "995afd38dd3dc504dfc3de7ddd1d935b958a825419ec29ba91515bc9e63968bd", "069 tmpl drift"

def transform():
    t = pga_tmpl
    assert t.count("w=10u l=2u m=24 par=24") == 2
    t = t.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=48 par=48")  # inW2
    assert t.count("w=0.3u l=0.5u") == 16
    t = t.replace("w=0.3u l=0.5u", f"w={W_SW}u l=0.5u")
    assert t.count("chop chop_b chbr chbr_b") == 4
    t = t.replace("chop chop_b chbr chbr_b", "chn chn_b chp chp_b chbr chbr_b")
    out = []
    for ln in t.splitlines():
        if re.match(r'Xswi\d+n ', ln):
            ln = ln.replace(" chop_b ", " chn_b ").replace(" chop ", " chn ")
        elif re.match(r'Xswi\d+p ', ln):
            ln = ln.replace(" chop_b ", " chp_b ").replace(" chop ", " chp ")
        out.append(ln)
    t = "\n".join(out) + "\n"
    assert "Rf out inn 16k" in t
    t = t.replace("Rf out inn 16k", f"Rf out inn {RF:.0f}")
    return t

def cornerize(t, corner):
    lib, temp, vdd = CORNERS[corner]
    t = t.replace("sm141064.ngspice ss\n", f"sm141064.ngspice {lib}\n")
    t = t.replace("sm141064.ngspice res_ss", f"sm141064.ngspice res_{lib}")
    t = t.replace(".options temp=105", f".options temp={temp}")
    t = t.replace("Vdd vdd 0 3.0", f"Vdd vdd 0 {vdd}")
    t = t.replace("PULSE(3.0 0", f"PULSE({vdd} 0").replace("PULSE(0 3.0", f"PULSE(0 {vdd}")
    return t

# ---------- driver variants ----------
# drv params: link/pull width, pre width, clamp width, Cb_n, Cdiv_n(1,2),
# Cb_p, Cdiv_p(1,2), Cpg. 090 orig vs v2 strong/large-Cb.
DRV090 = dict(wlink=6, wpre=8, wcl=2, cbn="600f", cdn1="300f", cdn2="200f",
              cbp="800f", cdp1="400f", cdp2="100f", cpg="1500f")
DRVV2 = dict(wlink=16, wpre=16, wcl=6, cbn="1800f", cdn1="900f", cdn2="600f",
             cbp="2400f", cdp1="1200f", cdp2="300f", cpg="3000f")

def drv_subckts(p):
    return f"""
.subckt drv_n gn vdd cmd cmd_b div
XpreA xpre pg vdd vdd pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
XpreB xpre cmd t t pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
Xpgcl pg cmd_b 0 0 nfet_05v0 w={p['wcl']*2}u l=0.7u m=1 par=1
Cpg cmd pg {p['cpg']}
Xlink gn cmd_b t t pfet_05v0 w={p['wlink']}u l=0.7u m=1 par=1
Xpd gn cmd_b 0 0 nfet_05v0 w={p['wlink']}u l=0.7u m=1 par=1
Xbcl b cmd_b 0 0 nfet_05v0 w={p['wcl']}u l=1u m=1 par=1
Cb t b {p['cbn']}
Cdiv1 div b {p['cdn1']}
Cdiv2 b 0 {p['cdn2']}
.ends drv_n
.subckt drv_p gp vdd cmd cmd_b divb
Xpu gp cmd vdd vdd pfet_05v0 w={p['wlink']}u l=0.7u m=1 par=1
Xlink gp cmd u u nfet_05v0 w={p['wlink']}u l=0.7u m=1 par=1
XupdB u cmd_b xupd u nfet_05v0 w={p['wpre']}u l=1u m=1 par=1
XupdA xupd pg2 0 u nfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
Xpg2cl pg2 cmd vdd vdd pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
Cpg2 cmd_b pg2 {p['cpg']}
XcpreA xcpre pg vdd vdd pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
XcpreB xcpre cmd c vdd pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
Xpgcl pg cmd_b 0 0 nfet_05v0 w={p['wcl']*2}u l=0.7u m=1 par=1
Cpg cmd pg {p['cpg']}
Cb u c {p['cbp']}
Cdiv1 divb c {p['cdp1']}
Cdiv2 c vdd {p['cdp2']}
.ends drv_p
"""

def logic090(vdd):
    """090 original timing verbatim (cmd -60ns, div turn-off early)."""
    P = 2.441406
    def pu(v1, v2, td, pw): return f"PULSE({v1} {v2} {td:.6f}u 10n 10n {pw:.6f}u {P}u)"
    return "\n".join([
        f"VcmdA cmdA 0 {pu(vdd,0,1.102703,1.188703)}",
        f"VcmdAb cmdA_b 0 {pu(0,vdd,1.102703,1.188703)}",
        f"VdivA divA 0 {pu(vdd,0,1.072703,1.248703)}",
        f"VdivAb divA_b 0 {pu(0,vdd,1.072703,1.248703)}",
        f"VcmdB cmdB 0 {pu(0,vdd,1.134703,1.186703)}",
        f"VcmdBb cmdB_b 0 {pu(vdd,0,1.134703,1.186703)}",
        f"VdivB divB 0 {pu(0,vdd,1.164703,1.126703)}",
        f"VdivBb divB_b 0 {pu(vdd,0,1.164703,1.126703)}",
    ]) + "\n"

def logic_v2(vdd, shift_ns=0.0, div_delay_ns=25.0):
    """cmd edges at ideal-clock reference + shift; div = cmd delayed
    div_delay both edges (lift after connect, reset after disconnect).
    A fall 1.162703, B rise 1.194703 (32ns non-overlap retained)."""
    P = 2.441406; s = shift_ns / 1000.0; d = div_delay_ns / 1000.0
    def pu(v1, v2, td, pw): return f"PULSE({v1} {v2} {td:.6f}u 10n 10n {pw:.6f}u {P}u)"
    return "\n".join([
        f"VcmdA cmdA 0 {pu(vdd,0,1.162703+s,1.188703)}",
        f"VcmdAb cmdA_b 0 {pu(0,vdd,1.162703+s,1.188703)}",
        f"VdivA divA 0 {pu(vdd,0,1.162703+s+d,1.188703)}",
        f"VdivAb divA_b 0 {pu(0,vdd,1.162703+s+d,1.188703)}",
        f"VcmdB cmdB 0 {pu(0,vdd,1.194703+s,1.186703)}",
        f"VcmdBb cmdB_b 0 {pu(vdd,0,1.194703+s,1.186703)}",
        f"VdivB divB 0 {pu(0,vdd,1.194703+s+d,1.186703)}",
        f"VdivBb divB_b 0 {pu(vdd,0,1.194703+s+d,1.186703)}",
    ]) + "\n"

def driver_instances():
    return ("XdrvnA chn vdd cmdA cmdA_b divA drv_n\n"
            "XdrvnB chn_b vdd cmdB cmdB_b divB drv_n\n"
            "XdrvpB chp vdd cmdB cmdB_b divB_b drv_p\n"
            "XdrvpA chp_b vdd cmdA cmdA_b divA_b drv_p\n")

DRVWEAK = dict(DRV090, wlink=3)
DRVV3 = dict(DRV090, cdn1="450f", cdn2="100f", cdp1="550f", cdp2="50f")
DRVV3B = dict(DRV090, cdn1="400f", cdn2="140f", cdp1="500f", cdp2="70f")
VARIANTS = {
    # name: (drv params, logic fn, chbr shift ns)
    "base": (DRV090, lambda vdd: logic090(vdd), 0.0),
    "diag": (DRV090, lambda vdd: logic090(vdd), -75.0),
    "v1":   (DRV090, lambda vdd: logic_v2(vdd, 0.0, 25.0), 0.0),
    "v1m10": (DRV090, lambda vdd: logic_v2(vdd, -10.0, 25.0), 0.0),
    "v2":   (DRVV2, lambda vdd: logic_v2(vdd, 0.0, 25.0), 0.0),
    "v2m10": (DRVV2, lambda vdd: logic_v2(vdd, -10.0, 25.0), 0.0),
    "v1p15": (DRV090, lambda vdd: logic_v2(vdd, 15.0, 25.0), 0.0),
    "v1p5": (DRV090, lambda vdd: logic_v2(vdd, 5.0, 25.0), 0.0),
    "v1p8": (DRV090, lambda vdd: logic_v2(vdd, 8.0, 25.0), 0.0),
    "v1p11": (DRV090, lambda vdd: logic_v2(vdd, 11.0, 25.0), 0.0),
    "v3":   (DRVV3, lambda vdd: logic_v2(vdd, 0.0, 25.0), 0.0),
    "v3b":  (DRVV3B, lambda vdd: logic_v2(vdd, 0.0, 25.0), 0.0),
    "v1p8d": (DRV090, lambda vdd: logic_v2(vdd, 8.0, 25.0), 0.0),
    "vweak": (DRVWEAK, lambda vdd: logic_v2(vdd, 8.0, 25.0), 0.0),
    "vnonov": (DRV090, lambda vdd: logic_nonov(vdd), 0.0),
}

def shift_chbr(t, shift_ns):
    if shift_ns == 0: return t
    s = shift_ns / 1000.0
    t = re.sub(r'Vchbr chbr 0 PULSE\(1\.6 0 ([\d.]+)u',
               lambda m: f"Vchbr chbr 0 PULSE(1.6 0 {float(m.group(1))+s:.6f}u", t)
    t = re.sub(r'Vchbrb chbr_b 0 PULSE\(0 1\.6 ([\d.]+)u',
               lambda m: f"Vchbrb chbr_b 0 PULSE(0 1.6 {float(m.group(1))+s:.6f}u", t)
    return t

def logic_nonov(vdd, shift_ns=8.0, div_delay_ns=25.0, extra_nonov_ns=10.0):
    # A edges as v1p8; B edges delayed extra (longer guard/settling, Pertijs)
    P=2.441406; sh=shift_ns/1000; d=div_delay_ns/1000; e=extra_nonov_ns/1000
    def pu(v1,v2,td,pw): return f"PULSE({v1} {v2} {td:.6f}u 10n 10n {pw:.6f}u {P}u)"
    return "\n".join([
        f"VcmdA cmdA 0 {pu(vdd,0,1.162703+sh,1.188703)}",
        f"VcmdAb cmdA_b 0 {pu(0,vdd,1.162703+sh,1.188703)}",
        f"VdivA divA 0 {pu(vdd,0,1.162703+sh+d,1.188703)}",
        f"VdivAb divA_b 0 {pu(0,vdd,1.162703+sh+d,1.188703)}",
        f"VcmdB cmdB 0 {pu(0,vdd,1.194703+sh+e,1.186703-e)}",
        f"VcmdBb cmdB_b 0 {pu(vdd,0,1.194703+sh+e,1.186703-e)}",
        f"VdivB divB 0 {pu(0,vdd,1.194703+sh+e+d,1.186703-e)}",
        f"VdivBb divB_b 0 {pu(vdd,0,1.194703+sh+e+d,1.186703-e)}",
    ]) + "\n"
VOPTS = {"v1p8d": dict(dummy=True)}
def tran_deck(name, corner, dv, variant="v2", seed=None, sine=None):
    lib, temp, vdd = CORNERS[corner]
    p, logic, chbr_shift = VARIANTS[variant]
    t = cornerize(transform(), corner)
    if VOPTS.get(variant, {}).get("dummy"):
        dummy = ("Xd1n g1 chn_b g1 vss nfet_03v3 w=0.625u l=0.5u m=1 par=1\n"
                 "Xd1p g1 chp g1 vdd pfet_03v3 w=0.625u l=0.5u m=1 par=1\n"
                 "Xd2n g2 chn g2 vss nfet_03v3 w=0.625u l=0.5u m=1 par=1\n"
                 "Xd2p g2 chp_b g2 vdd pfet_03v3 w=0.625u l=0.5u m=1 par=1\n")
        t = t.replace(".ends pga_core", dummy + ".ends pga_core")
        t = t.replace(".ends buf_core", dummy + ".ends buf_core")
    t = re.sub(r'Vchop chop 0 PULSE\(.*\)',
               drv_subckts(p) + logic(vdd) + driver_instances().rstrip(), t)
    t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)\n', '', t)
    assert "drv_n" in t and "Vchn " not in t
    t = shift_chbr(t, chbr_shift)
    t = t.replace(t.splitlines()[0], name, 1)
    if seed:
        t = t.replace(f".options temp={temp}",
                      f".param sw_stat_mismatch=1\n.param sw_stat_global=0\n"
                      f".options temp={temp} seed={seed}")
    if sine:
        amp, freq, tstop, tstep = sine
        t = t.replace("Vin vin 0 1.45", f"Vin vin 0 SIN(1.45 {amp} {freq})")
        t = t.replace(".tran 1n 48.82812u 0 2n uic", f".tran {tstep} {tstop} 0 {tstep} uic")
    else:
        t = t.replace("Vin vin 0 1.45", f"Vin vin 0 {1.45 + dv/1000:.4f}")
        t = t.replace(".tran 1n 48.82812u 0 2n uic", ".tran 2n 24.41406u 0 2n uic")
    t = re.sub(r'write \S+raw.*',
               f'write {M}/raw/{name}.raw i(vdd) v(out) v(vin) v(mid) v(inp) v(inn) '
               f'v(xpga.g1) v(xpga.g2) v(xbuf.g1) v(xbuf.g2) '
               f'v(chn) v(chn_b) v(chp) v(chp_b) v(chbr) v(chbr_b) '
               f'v(xdrvnA.t) v(xdrvnA.b) v(xdrvpA.u) v(xdrvpA.c) '
               f'v(xdrvnB.t) v(xdrvnB.b) v(xdrvpB.u) v(xdrvpB.c) '
               f'v(cmdA) v(cmdB) v(cmdA_b) v(cmdB_b) v(divA) v(divB) v(vdd)', t)
    return t

def noise_deck(name, corner, lift=0.9):
    """Static-clock noise at measured plateau lift (driver not in noise deck;
    plateau levels from integrated tran). fnoicor=1 as 089/090."""
    lib, temp, vdd = CORNERS[corner]
    t = cornerize(transform(), corner)
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace(".lib", ".param fnoicor=1\n.lib", 1)
    hi, lo = vdd + lift, -lift
    t = re.sub(r'Vchop chop 0 PULSE\(.*\)', f'Vchn chn 0 {hi}\nVchp chp 0 {vdd}', t)
    t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)', f'Vchnb chn_b 0 0\nVchpb chp_b 0 {lo}', t)
    t = re.sub(r'Vchbr chbr 0 PULSE\(.*\)', 'Vchbr chbr 0 1.6', t)
    t = re.sub(r'Vchbrb chbr_b 0 PULSE\(.*\)', 'Vchbrb chbr_b 0 0', t)
    t = t.replace("Vin vin 0 1.45", "Vin vin 0 1.45 ac 1")
    t = re.sub(r'\.ic .*\n', '', t)
    t = re.sub(r'\.tran .*\n\.control\nrun\nset filetype=ascii\nwrite .*?\n\.endc',
               f""".control
op
print v(out) i(vdd)
ac dec 20 1 100meg
wrdata {M}/raw/{name}_ac.txt frequency vm(out) vp(out)
noise v(out) Vin dec 20 1 3meg
setplot noise1
wrdata {M}/raw/{name}.txt frequency onoise_spectrum inoise_spectrum
.endc""", t, flags=re.S)
    return t

def drv_standalone(name, corner, variant="v1p8", startup=False, ron_stair=False):
    lib, temp, vdd = CORNERS[corner]
    p, logic, _ = VARIANTS[variant]
    head = f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {lib}
.options temp={temp}
"""
    if startup:
        # Vdd ramp 0->vdd 5us, all logic 0 until enable 6us, then v2 phasing
        # offset so first A-on at 6.0us (cmdA high 6.0-7.1887, div +25ns etc.)
        body = f"""Vdd vdd 0 PWL(0 0 5u {vdd} 30u {vdd})
VcmdA cmdA 0 PULSE(0 {vdd} 6u 10n 10n 1.188703u 2.441406u)
VcmdAb cmdA_b 0 PULSE(0 {vdd} 7.188703u 10n 10n 1.188703u 2.441406u)
VdivA divA 0 PULSE(0 {vdd} 6.025u 10n 10n 1.188703u 2.441406u)
VdivAb divA_b 0 PULSE(0 {vdd} 7.213703u 10n 10n 1.188703u 2.441406u)
VcmdB cmdB 0 PULSE(0 {vdd} 7.220703u 10n 10n 1.186703u 2.441406u)
VcmdBb cmdB_b 0 PULSE(0 {vdd} 6.032u 10n 10n 1.186703u 2.441406u)
VdivB divB 0 PULSE(0 {vdd} 7.245703u 10n 10n 1.186703u 2.441406u)
VdivBb divB_b 0 PULSE(0 {vdd} 6.057u 10n 10n 1.186703u 2.441406u)
Vsrc src 0 1.45
Vdrn drn src 0.01
"""
        tran = ".tran 5n 30u 0 5n uic"
        ic = ".ic v(chn)=0 v(chp)=0 v(chn_b)=0 v(chp_b)=0\n"
    elif ron_stair:
        import numpy as np
        pts = []
        for i, vcm in enumerate(np.arange(0.5, 2.51, 0.25)):
            t0 = i * 4 * 2.441406
            pts += [f"{t0:.4f}u {vcm:.2f}", f"{t0+4*2.441406-0.01:.4f}u {vcm:.2f}"]
        body = f"Vdd vdd 0 {vdd}\n" + logic(vdd) + \
               f"Vsrc src 0 PWL({' '.join(pts)})\nVdrn drn src 0.01\n"
        tran = f".tran 5n {9*4*2.441406:.3f}u 0 5n uic"
        ic = ""
    else:
        body = f"Vdd vdd 0 {vdd}\n" + logic(vdd) + "Vsrc src 0 1.45\nVdrn drn src 0.01\n"
        tran = ".tran 2n 24.41406u 0 2n uic"
        ic = ""
    tg = ""
    for i in range(4):  # w1.25 TG replica x4 gate load per clock
        tg += (f"Xtg{i}n src chn drn 0 nfet_03v3 w={W_SW}u l=0.5u m=1 par=1\n"
               f"Xtg{i}p src chp_b drn vdd pfet_03v3 w={W_SW}u l=0.5u m=1 par=1\n")
    deck = head + drv_subckts(p) + body + driver_instances() + tg + ic + tran + f"""
.control
run
set filetype=ascii
write {M}/raw/{name}.raw i(vdd) v(vdd) v(src) i(vdrn) v(chn) v(chn_b) v(chp) v(chp_b) v(cmdA) v(cmdB) v(cmdA_b) v(cmdB_b) v(divA) v(divB) v(xdrvnA.t) v(xdrvnA.b) v(xdrvnB.t) v(xdrvnB.b) v(xdrvpA.u) v(xdrvpA.c) v(xdrvpB.u) v(xdrvpB.c) v(xdrvna.pg) v(xdrvpa.pg) v(xdrvpa.pg2)
.endc
.end
"""
    return deck

jobs = []; meta = {}
def add(name, deck, kind, **kw):
    jobs.append((name, deck)); meta[name] = dict(kind=kind, **kw)
def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")

STAGES = sys.argv[1:] or ["base", "diag", "v1", "v2"]
for stage in STAGES:
    if stage in VARIANTS:  # tt27 variant screen
        for dv in (-20, 0, 20):
            n = f"pga_{stage}_tt27_{dvtag(dv)}"
            add(n, tran_deck(n, "tt27", dv, variant=stage), "pga_var",
                variant=stage, corner="tt27", dv=dv)
    elif stage == "asymfix":
        for var in ("v1p8d", "vweak", "vnonov"):
            for corner in ("tt27", "ssm40"):
                for dv in (-20, 0, 20):
                    n = f"pga_{var}_{corner}_{dvtag(dv)}"
                    add(n, tran_deck(n, corner, dv, variant=var), "pga_asymfix",
                        variant=var, corner=corner, dv=dv)
    elif stage == "corners":  # candidate v1p8 corners (tt27 from screen)
        for corner in ("ss105", "ssm40", "ffm40"):
            for dv in (-20, 0, 20):
                n = f"pga_v1p8_{corner}_{dvtag(dv)}"
                add(n, tran_deck(n, corner, dv, variant="v1p8"), "pga_cand",
                    corner=corner, dv=dv)
        # base FAIL corners: 090 w1.0 record + 091 tt27 w1.25 base; not rerun
    elif stage == "corners11":  # v1p11 corners (asym ss-40 check)
        for corner in ("ss105", "ssm40", "ffm40"):
            for dv in (-20, 0, 20):
                n = f"pga_v1p11_{corner}_{dvtag(dv)}"
                add(n, tran_deck(n, corner, dv, variant="v1p11"), "pga_cand11",
                    corner=corner, dv=dv)
    elif stage == "cornersnonov":
        for corner in ("ss105", "ffm40"):
            for dv in (-20, 0, 20):
                n = f"pga_vnonov_{corner}_{dvtag(dv)}"
                add(n, tran_deck(n, corner, dv, variant="vnonov"), "pga_cand",
                    corner=corner, dv=dv)
    elif stage == "standalone":
        for corner in CORNERS:
            n = f"drv_sa_{corner}"
            add(n, drv_standalone(n, corner), "drv_sa", corner=corner)
        for corner in ("ss105", "tt27"):
            n = f"drv_ron_{corner}"
            add(n, drv_standalone(n, corner, ron_stair=True), "drv_ron", corner=corner)
    elif stage == "startup":
        for corner in ("tt27", "ffm40", "ss105"):
            n = f"drv_startup_{corner}"
            add(n, drv_standalone(n, corner, startup=True), "drv_startup", corner=corner)
    elif stage == "thd":
        for corner in ("tt27", "ss105"):
            n = f"thd_chop_{corner}_a20m"
            add(n, tran_deck(n, corner, 0, variant="vnonov",
                             sine=(0.020, 25600, "156.25u", "5n")),
                "thd_chop", corner=corner, amp=0.020, fin=25600)
    elif stage == "mc":
        for corner, nseed in (("tt27", 8), ("ss105", 6)):
            for seed in range(1, nseed + 1):
                for dv in (-20, 0, 20):
                    n = f"pga_mc_{corner}_s{seed}_{dvtag(dv)}"
                    add(n, tran_deck(n, corner, dv, variant="vnonov", seed=2000 + seed),
                        "pga_mc", corner=corner, dv=dv, seed=seed)
    elif stage == "noise":
        add("pganoise_v2lift_ss105_f1",
            noise_deck("pganoise_v2lift_ss105_f1", "ss105", lift=0.6), "pganoise")

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    if (M / f"logs/{name}.log").exists() and (M / f"raw/{name}.raw").exists():
        return name, 0
    if (M / f"logs/{name}.log").exists() and "pganoise" in name and \
            (M / f"raw/{name}.txt").exists():
        return name, 0
    try:
        r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=1800)
        (M / f"logs/{name}.log").write_text(r.stdout + r.stderr)
        return name, r.returncode
    except Exception as e:
        (M / f"logs/{name}.log").write_text(f"EXC {e}"); return name, 99

if __name__ == "__main__":
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        rcs = list(ex.map(run_one, jobs))
    print("stages", STAGES, "decks", len(jobs),
          "rc_nonzero", [x for x in rcs if x[1] != 0],
          "elapsed_s", round(time.time() - t0, 1), flush=True)
    json.dump(meta, open(M / f"results/meta_{'_'.join(STAGES)}.json", "w"), indent=1)
