#!/usr/bin/env python3
"""Mission090 workstream A: PGA gain recentre / ripple / THD / MC / bootstrap driver.
Baseline: mission089 boost+0.9V w1.0 (inW2, TG L=0.5 W=1.0), same 069 template,
same pre-registered gate: fold<=0.55uV ss105 f1, asym<=0.5% all tran corners,
|gain err|<=2%, system SNDR20>=85dB (086 ADC select RSS).
Recentring: Rf 16k -> 16.470k (+2.938%, =089 tt27 correction for boost09_w10).
Stages (argv): recentre cfb thd mc bootstrap  (default: recentre cfb bootstrap)
NO layout, NO push, production frozen/HOLD, temp<=105C.
[M] measured [E] arithmetic/model [U] idealised/unqualified."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, time, sys
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks", "logs", "raw", "results"): (M / d).mkdir(exist_ok=True)
CORNERS = {"ss105": ("ss", 105, 3.0), "ssm40": ("ss", -40, 3.0),
           "tt27": ("typical", 27, 3.3), "ffm40": ("ff", -40, 3.6)}
RF_RECENTRE = 16470.0
pga_tmpl = (REC / "mission069_analog/decks/pga_swi03_swm10_ss105_dc0.spice").read_text()
assert hashlib.sha256(pga_tmpl.encode()).hexdigest() == \
    "995afd38dd3dc504dfc3de7ddd1d935b958a825419ec29ba91515bc9e63968bd", "069 tmpl drift"

def transform(w_sw=1.0, rf=RF_RECENTRE):
    t = pga_tmpl
    assert t.count("w=10u l=2u m=24 par=24") == 2
    t = t.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=48 par=48")  # inW2
    assert t.count("w=0.3u l=0.5u") == 16
    t = t.replace("w=0.3u l=0.5u", f"w={w_sw}u l=0.5u")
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
    t = t.replace("Rf out inn 16k", f"Rf out inn {rf:.0f}")  # recentre
    return t

def cornerize(t, corner):
    lib, temp, vdd = CORNERS[corner]
    t = t.replace("sm141064.ngspice ss\n", f"sm141064.ngspice {lib}\n")
    t = t.replace("sm141064.ngspice res_ss", f"sm141064.ngspice res_{lib}")
    t = t.replace(".options temp=105", f".options temp={temp}")
    t = t.replace("Vdd vdd 0 3.0", f"Vdd vdd 0 {vdd}")
    t = t.replace("PULSE(3.0 0", f"PULSE({vdd} 0").replace("PULSE(0 3.0", f"PULSE(0 {vdd}")
    return t

def boost_clocks_tran(t, vdd, boost=0.9):
    hi, lo = vdd + boost, -boost
    t = re.sub(r'Vchop chop 0 PULSE\(.*\)',
               f'Vchn chn 0 PULSE({hi} 0 1.162703u 30n 30n 1.188703u 2.441406u)\n'
               f'Vchp chp 0 PULSE({vdd} {lo} 1.162703u 30n 30n 1.188703u 2.441406u)', t)
    t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)',
               f'Vchnb chn_b 0 PULSE(0 {hi} 1.194703u 30n 30n 1.186703u 2.441406u)\n'
               f'Vchpb chp_b 0 PULSE({lo} {vdd} 1.194703u 30n 30n 1.186703u 2.441406u)', t)
    assert "Vchn chn" in t and "Vchpb chp_b" in t
    return t

# ---------- bootstrap driver subckts (cap + 5V switches, divider-lifted) ----------
# drv_n: gn high = Vdd+lift (lift~0.9V via capacitive divider), low = 0.
#  OFF(cmd=0): Cb charged to Vdd (t=Vdd,b=0), gn pulled 0, link off.
#  ON (cmd=Vdd): pre/clamp/pulldown off, link on, div rises 30ns later -> b steps
#  up by Vdd*Cdiv1/(Cdiv1+Cdiv2+Cseries), t/gn lifted above Vdd.
# drv_p: gp low = -lift, high = Vdd (mirror). nfet bulk=u: triple-well/deep-nwell
#  isolation assumed for negative node [U - not qualified in this PDK deck].
DRV = """
.subckt drv_n gn vdd cmd cmd_b div
* cascode precharge: A gate pg (bootstrapped 0->~Vdd by cmd cap) blocks
* B leakage (Vsg=boost) when t>Vdd; OFF both on, t=Vdd
XpreA xpre pg vdd vdd pfet_05v0 w=8u l=0.7u m=1 par=1
XpreB xpre cmd t t pfet_05v0 w=8u l=0.7u m=1 par=1
Xpgcl pg cmd_b 0 0 nfet_05v0 w=2u l=0.7u m=1 par=1
Cpg cmd pg 1500f
Xlink gn cmd_b t t pfet_05v0 w=6u l=0.7u m=1 par=1
Xpd gn cmd_b 0 0 nfet_05v0 w=6u l=0.7u m=1 par=1
Xbcl b cmd_b 0 0 nfet_05v0 w=2u l=1u m=1 par=1
Cb t b 600f
Cdiv1 div b 300f
Cdiv2 b 0 200f
.ends drv_n
.subckt drv_p gp vdd cmd cmd_b divb
Xpu gp cmd vdd vdd pfet_05v0 w=6u l=0.7u m=1 par=1
Xlink gp cmd u u nfet_05v0 w=6u l=0.7u m=1 par=1
* cascode u-clamp: A gate pg2 (bootstrapped Vdd->~0 by cmd_b cap) blocks
* B leakage (Vgs=boost) when u<0; OFF both on, u=0
XupdB u cmd_b xupd u nfet_05v0 w=8u l=1u m=1 par=1
XupdA xupd pg2 0 u nfet_05v0 w=8u l=0.7u m=1 par=1
Xpg2cl pg2 cmd vdd vdd pfet_05v0 w=8u l=0.7u m=1 par=1
Cpg2 cmd_b pg2 1500f
* cascode c-precharge (mirror of drv_n pre)
XcpreA xcpre pg vdd vdd pfet_05v0 w=8u l=0.7u m=1 par=1
XcpreB xcpre cmd c vdd pfet_05v0 w=8u l=0.7u m=1 par=1
Xpgcl pg cmd_b 0 0 nfet_05v0 w=2u l=0.7u m=1 par=1
Cpg cmd pg 1500f
Cb u c 800f
Cdiv1 divb c 400f
Cdiv2 c vdd 100f
.ends drv_p
"""
def logic_sources(vdd):
    """Phase A on at t=0 (chn/chp_b), phase B on ~1.22u. cmd advanced 60ns vs
    089 ideal edges (driver delay), div steps 30ns inside cmd (non-overlap)."""
    P = 2.441406
    def pu(v1, v2, td, pw): return f"PULSE({v1} {v2} {td:.6f}u 10n 10n {pw:.6f}u {P}u)"
    # A: high initially, falls 1.102703, low width 1.188703
    # B: low initially, rises 1.134703, high width 1.186703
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

def driver_instances():
    return ("XdrvnA chn vdd cmdA cmdA_b divA drv_n\n"
            "XdrvnB chn_b vdd cmdB cmdB_b divB drv_n\n"
            "XdrvpB chp vdd cmdB cmdB_b divB_b drv_p\n"
            "XdrvpA chp_b vdd cmdA cmdA_b divA_b drv_p\n")

def tran_deck(name, corner, dv, cfb=None, lpf=None, seed=None, driver=False,
              sine=None, static=False, w_sw=1.0, rf=RF_RECENTRE):
    lib, temp, vdd = CORNERS[corner]
    t = cornerize(transform(w_sw, rf), corner)
    if driver:
        t = re.sub(r'Vchop chop 0 PULSE\(.*\)',
                   DRV + logic_sources(vdd) + driver_instances().rstrip(), t)
        t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)\n', '', t)
        assert "drv_n" in t and "Vchn " not in t
    else:
        t = boost_clocks_tran(t, vdd)
    if static:  # phase A clocks frozen (THD core linearity, no chop artifacts)
        t = re.sub(r'Vchn chn 0 PULSE\(.*\)', f'Vchn chn 0 {vdd+0.9}', t)
        t = re.sub(r'Vchp chp 0 PULSE\(.*\)', f'Vchp chp 0 {vdd}', t)
        t = re.sub(r'Vchnb chn_b 0 PULSE\(.*\)', 'Vchnb chn_b 0 0', t)
        t = re.sub(r'Vchpb chp_b 0 PULSE\(.*\)', 'Vchpb chp_b 0 -0.9', t)
        t = re.sub(r'Vchbr chbr 0 PULSE\(.*\)', 'Vchbr chbr 0 1.6', t)
        t = re.sub(r'Vchbrb chbr_b 0 PULSE\(.*\)', 'Vchbrb chbr_b 0 0', t)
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
    if cfb:
        assert "Cfb out inn 47p" in t
        t = t.replace("Cfb out inn 47p", f"Cfb out inn {cfb}")
    extra = ""
    if lpf:
        r, c = lpf
        t = t.replace("Cl out 0 3p", f"Cl out 0 3p\nRlpf out lpf {r}\nClpf lpf 0 {c}")
        t = t.replace(".ic v(out)=1.45", ".ic v(lpf)=1.29 v(out)=1.45")
        extra = " v(lpf)"
    drv_nodes = (" v(xdrvnA.t) v(xdrvnA.b) v(xdrvpA.u) v(xdrvpA.c)"
                 " v(xdrvnB.t) v(xdrvpB.u) v(cmdA) v(cmdB) v(cmdA_b) v(cmdB_b) v(vdd)") if driver else ""
    t = re.sub(r'write \S+raw.*',
               f'write {M}/raw/{name}.raw i(vdd) v(out) v(vin) v(mid) v(inp) v(inn) '
               f'v(xpga.g1) v(xpga.g2) v(xbuf.g1) v(xbuf.g2) '
               f'v(chn) v(chn_b) v(chp) v(chp_b){extra}{drv_nodes}', t)
    return t

def noise_deck(name, corner, cfb=None, w_sw=1.0, rf=RF_RECENTRE):
    lib, temp, vdd = CORNERS[corner]
    t = cornerize(transform(w_sw, rf), corner)
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace(".lib", ".param fnoicor=1\n.lib", 1)
    hi, lo = vdd + 0.9, -0.9
    t = re.sub(r'Vchop chop 0 PULSE\(.*\)', f'Vchn chn 0 {hi}\nVchp chp 0 {vdd}', t)
    t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)', f'Vchnb chn_b 0 0\nVchpb chp_b 0 {lo}', t)
    t = re.sub(r'Vchbr chbr 0 PULSE\(.*\)', 'Vchbr chbr 0 1.6', t)
    t = re.sub(r'Vchbrb chbr_b 0 PULSE\(.*\)', 'Vchbrb chbr_b 0 0', t)
    t = t.replace("Vin vin 0 1.45", "Vin vin 0 1.45 ac 1")
    if cfb:
        t = t.replace("Cfb out inn 47p", f"Cfb out inn {cfb}")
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

def drv_standalone(name, corner, startup=False, ron_stair=False):
    lib, temp, vdd = CORNERS[corner]
    head = f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {lib}
.options temp={temp}
"""
    if startup:
        # Vdd ramp 0->vdd in 5us, clocks low (cmd=0,cmd_b=0), enable at 6us:
        # cmd pulses delayed; before enable all logic 0.
        body = f"""Vdd vdd 0 PWL(0 0 5u {vdd} 30u {vdd})
VcmdA cmdA 0 PULSE(0 {vdd} 6u 10n 10n 1.188703u 2.441406u)
VcmdAb cmdA_b 0 PULSE(0 {vdd} 7.188703u 10n 10n 1.188703u 2.441406u)
VdivA divA 0 PULSE(0 {vdd} 6.03u 10n 10n 1.128703u 2.441406u)
VdivAb divA_b 0 PULSE(0 {vdd} 7.158703u 10n 10n 1.128703u 2.441406u)
VcmdB cmdB 0 PULSE(0 {vdd} 7.220703u 10n 10n 1.186703u 2.441406u)
VcmdBb cmdB_b 0 PULSE(0 {vdd} 6.032u 10n 10n 1.186703u 2.441406u)
VdivB divB 0 PULSE(0 {vdd} 7.250703u 10n 10n 1.126703u 2.441406u)
VdivBb divB_b 0 PULSE(0 {vdd} 6.002u 10n 10n 1.246703u 2.441406u)
Vsrc src 0 1.45
Vdrn drn src 0.01
"""
        tran = ".tran 5n 30u 0 5n uic"
        ic = ".ic v(chn)=0 v(chp)=0 v(chn_b)=0 v(chp_b)=0\n"
    elif ron_stair:
        # Vcm staircase 0.5..2.5 step0.25, each held 4 chop periods; drn=Vcm+10mV
        pts = []
        for i, vcm in enumerate(np.arange(0.5, 2.51, 0.25)):
            t0 = i * 4 * 2.441406
            pts += [f"{t0:.4f}u {vcm:.2f}", f"{t0+4*2.441406-0.01:.4f}u {vcm:.2f}"]
        body = f"Vdd vdd 0 {vdd}\n" + logic_sources(vdd) + \
               f"Vsrc src 0 PWL({' '.join(pts)})\nVdrn drn src 0.01\n"
        tran = f".tran 5n {9*4*2.441406:.3f}u 0 5n uic"
        ic = ""
    else:
        body = f"Vdd vdd 0 {vdd}\n" + logic_sources(vdd) + "Vsrc src 0 1.45\nVdrn drn src 0.01\n"
        tran = ".tran 2n 24.41406u 0 2n uic"
        ic = ""
    # TG replica x4 pairs (gate load as in PGA: each clock drives 4 gates)
    tg = ""
    for i in range(4):
        tg += (f"Xtg{i}n src chn drn 0 nfet_03v3 w=1.0u l=0.5u m=1 par=1\n"
               f"Xtg{i}p src chp_b drn vdd pfet_03v3 w=1.0u l=0.5u m=1 par=1\n")
    deck = head + DRV + body + driver_instances() + tg + ic + tran + f"""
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

STAGES = sys.argv[1:] or ["recentre", "cfb", "bootstrap"]
if "recentre" in STAGES:
    add("pganoise_rec_ss105_f1", noise_deck("pganoise_rec_ss105_f1", "ss105"), "pganoise")
    for corner in CORNERS:
        for dv in (-20, 0, 20):
            n = f"pga_rec_{corner}_{dvtag(dv)}"
            add(n, tran_deck(n, corner, dv), "pga", corner=corner, dv=dv)
if "variant" in STAGES:
    # asym ssm40 failed at full recentre (0.509%): try (a) smaller recentre
    # Rf=16.43k (+2.69%), (b) w1.25 switches + Rf=16.51k (+3.19% est centre)
    for corner in ("ss105", "ssm40", "ffm40"):
        for dv in (-20, 0, 20):
            n = f"pga_rec269_{corner}_{dvtag(dv)}"
            add(n, tran_deck(n, corner, dv, rf=16430.0), "pga_rec269",
                corner=corner, dv=dv)
    add("pganoise_w125_ss105_f1",
        noise_deck("pganoise_w125_ss105_f1", "ss105", w_sw=1.25, rf=16510.0),
        "pganoise_w125")
    for corner in CORNERS:
        for dv in (-20, 0, 20):
            n = f"pga_w125_{corner}_{dvtag(dv)}"
            add(n, tran_deck(n, corner, dv, w_sw=1.25, rf=16510.0), "pga_w125",
                corner=corner, dv=dv)
if "cfb" in STAGES:
    for cfb, tag in (("220p", "cfb220"), ("470p", "cfb470")):
        for corner in ("ss105", "ffm40"):
            for dv in (-20, 0, 20):
                n = f"pga_{tag}_{corner}_{dvtag(dv)}"
                add(n, tran_deck(n, corner, dv, cfb=cfb), "pga_cfb",
                    corner=corner, dv=dv, cfb=tag)
    add("pganoise_cfb220_ss105_f1",
        noise_deck("pganoise_cfb220_ss105_f1", "ss105", cfb="220p"), "pganoise_cfb")
    for corner in ("ss105", "ffm40"):  # passive RC tap fc~5kHz: R318k C100p
        n = f"pga_lpfrc_{corner}_dcp20"
        add(n, tran_deck(n, corner, 20, lpf=("318k", "100p")), "pga_lpf",
            corner=corner, dv=20)
if "thd" in STAGES:
    # chopped, period-averaged demod: fin=fchop/16=25.6kHz, 4 cycles, step 5n
    for corner in ("tt27", "ss105"):
        n = f"thd_chop_{corner}_a20m"
        add(n, tran_deck(n, corner, 0, sine=(0.020, 25600, "156.25u", "5n")),
            "thd_chop", corner=corner, amp=0.020, fin=25600)
    n = "thd_chop_tt27_a100m"
    add(n, tran_deck(n, "tt27", 0, sine=(0.100, 25600, "156.25u", "5n")),
        "thd_chop", corner="tt27", amp=0.100, fin=25600)
    # static-clock core THD at 500Hz (no chop artifacts)
    for amp, tag in ((0.020, "a20m"), (0.100, "a100m")):
        n = f"thd_static_tt27_{tag}"
        add(n, tran_deck(n, "tt27", 0, sine=(amp, 500, "12m", "2u"), static=True),
            "thd_static", corner="tt27", amp=amp, fin=500)
if "mc" in STAGES:
    for corner, nseed in (("tt27", 6), ("ss105", 4)):
        for seed in range(1, nseed + 1):
            for dv in (-20, 0, 20):
                n = f"pga_mc_{corner}_s{seed}_{dvtag(dv)}"
                add(n, tran_deck(n, corner, dv, seed=1000 + seed), "pga_mc",
                    corner=corner, dv=dv, seed=seed)
if "bootstrap" in STAGES:
    for corner in ("ss105", "tt27", "ffm40"):
        n = f"drv_sa_{corner}"
        add(n, drv_standalone(n, corner), "drv_sa", corner=corner)
        for dv in (-20, 0, 20):
            n = f"pga_drv_{corner}_{dvtag(dv)}"
            add(n, tran_deck(n, corner, dv, driver=True), "pga_drv",
                corner=corner, dv=dv)
    for corner in ("tt27", "ffm40"):
        n = f"drv_startup_{corner}"
        add(n, drv_standalone(n, corner, startup=True), "drv_startup", corner=corner)
    for corner in ("ss105", "tt27"):
        n = f"drv_ron_{corner}"
        add(n, drv_standalone(n, corner, ron_stair=True), "drv_ron", corner=corner)

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    if (M / f"logs/{name}.log").exists() and (M / f"raw/{name}.raw").exists():
        return name, 0
    if (M / f"logs/{name}.log").exists() and "pganoise" in name:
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
