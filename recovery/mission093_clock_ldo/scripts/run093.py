#!/usr/bin/env python3
"""Mission093-B clock-gen: transistor delay/non-overlap gen for PGA bootstrap
sequencing (cmd+8ns equiv, div+25, B guard+10 -> cmdB at cmdA+42, chbr lag
68.5/80 asymmetric in 091). Schematic only, no push/layout, HOLD, <=105C.
Stages: symideal | clksa | clkint | skew
PGA template/driver copied from mission091_pga/scripts/run091.py (w1.25,
Rf16.510k, DRV090). Labels [M] measured [E] arithmetic [U] idealised."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, time, sys
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks", "logs", "raw", "results"): (M / d).mkdir(exist_ok=True)
CORNERS = {"ss105": ("ss", 105, 3.0), "ssm40": ("ss", -40, 3.0),
           "tt27": ("typical", 27, 3.3), "ffm40": ("ff", -40, 3.6),
           "ff105": ("ff", 105, 3.6), "tt105": ("typical", 105, 3.3)}
W_SW, RF = 1.25, 16510.0
pga_tmpl = (REC / "mission069_analog/decks/pga_swi03_swm10_ss105_dc0.spice").read_text()
assert hashlib.sha256(pga_tmpl.encode()).hexdigest() == \
    "995afd38dd3dc504dfc3de7ddd1d935b958a825419ec29ba91515bc9e63968bd"

def transform():
    t = pga_tmpl
    t = t.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=48 par=48")
    t = t.replace("w=0.3u l=0.5u", f"w={W_SW}u l=0.5u")
    t = t.replace("chop chop_b chbr chbr_b", "chn chn_b chp chp_b chbr chbr_b")
    out = []
    for ln in t.splitlines():
        if re.match(r'Xswi\d+n ', ln):
            ln = ln.replace(" chop_b ", " chn_b ").replace(" chop ", " chn ")
        elif re.match(r'Xswi\d+p ', ln):
            ln = ln.replace(" chop_b ", " chp_b ").replace(" chop ", " chp ")
        out.append(ln)
    t = "\n".join(out) + "\n"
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

DRV090 = dict(wlink=6, wpre=8, wcl=2, cbn="600f", cdn1="300f", cdn2="200f",
              cbp="800f", cdp1="400f", cdp2="100f", cpg="1500f")
def drv_subckts(p=DRV090):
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
def driver_instances():
    return ("XdrvnA chn vdd cmdA cmdA_b divA drv_n\n"
            "XdrvnB chn_b vdd cmdB cmdB_b divB drv_n\n"
            "XdrvpB chp vdd cmdB cmdB_b divB_b drv_p\n"
            "XdrvpA chp_b vdd cmdA cmdA_b divA_b drv_p\n")

def logic_sym(vdd, chbr_shift_ns=0.0, guard_ns=42.0, pw_low=1.188703):
    """Symmetric-delay idealisation of 091 vnonov: cmdA fall td0=1.170703u
    (=ideal+8ns), div=cmd+25, cmdB=~cmdA+42, chbr=cmdA+68.5 (1.6V),
    chbr_b=~cmdA+75.5. All both-edge symmetric, pw = cmdA low 1.188703u."""
    P = 2.441406; s = chbr_shift_ns / 1000.0
    def pu(v1, v2, td, pw=pw_low): return f"PULSE({v1} {v2} {td:.6f}u 10n 10n {pw:.6f}u {P}u)"
    return "\n".join([
        f"VcmdA cmdA 0 {pu(vdd,0,1.170703)}",
        f"VcmdAb cmdA_b 0 {pu(0,vdd,1.170703)}",
        f"VdivA divA 0 {pu(vdd,0,1.195703)}",
        f"VdivAb divA_b 0 {pu(0,vdd,1.195703)}",
        f"VcmdB cmdB 0 {pu(0,vdd,1.170703+guard_ns/1000)}",
        f"VcmdBb cmdB_b 0 {pu(vdd,0,1.170703+guard_ns/1000)}",
        f"VdivB divB 0 {pu(0,vdd,1.195703+guard_ns/1000)}",
        f"VdivBb divB_b 0 {pu(vdd,0,1.195703+guard_ns/1000)}",
        f"Vchbrx chbr 0 PULSE(1.6 0 {1.239203+s:.6f}u 2n 2n {pw_low:.6f}u {P}u)",
        f"Vchbrbx chbr_b 0 PULSE(0 1.6 {1.246203+s:.6f}u 2n 2n {pw_low:.6f}u {P}u)",
    ]) + "\n"

def logic_clkgen(vdd, iref_uA=10.0, cunit_f=180.0, en_delay_us=None):
    en = f"PULSE(0 {vdd} {en_delay_us}u 2n 2n 100u 200u)" if en_delay_us else f"{vdd}"
    return (f".include {M}/src/clockgen093.spice\n"
            f"Vm m 0 PULSE({vdd} 0 1.170703u 2n 2n 1.188703u 2.441406u)\n"
            f"Ven en 0 {en}\nV16 v16 0 1.6\n"
            f"Xclk m en vdd v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b "
            f"clockgen093 iref={iref_uA}u cunit={cunit_f}f\n")

def tran_deck(name, corner, dv, logic):
    lib, temp, vdd = CORNERS[corner]
    t = cornerize(transform(), corner)
    t = re.sub(r'Vchop chop 0 PULSE\(.*\)',
               drv_subckts() + logic(vdd) + driver_instances().rstrip(), t)
    t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)\n', '', t)
    t = re.sub(r'Vchbr chbr 0 PULSE\(.*\)\n', '', t)
    t = re.sub(r'Vchbrb chbr_b 0 PULSE\(.*\)\n', '', t)
    assert "drv_n" in t and "Vchop" not in t
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace("Vin vin 0 1.45", f"Vin vin 0 {1.45 + dv/1000:.4f}")
    t = t.replace(".tran 1n 48.82812u 0 2n uic", ".tran 2n 24.41406u 0 2n uic")
    t = re.sub(r'write \S+raw.*',
               f'write {M}/raw/{name}.raw i(vdd) v(out) v(vin) v(mid) v(inp) v(inn) '
               f'v(xpga.g1) v(xpga.g2) v(xbuf.g1) v(xbuf.g2) '
               f'v(chn) v(chn_b) v(chp) v(chp_b) v(chbr) v(chbr_b) '
               f'v(xdrvnA.t) v(xdrvnA.b) v(xdrvpA.u) v(xdrvpA.c) '
               f'v(xdrvnB.t) v(xdrvnB.b) v(xdrvpB.u) v(xdrvpB.c) '
               f'v(cmdA) v(cmdB) v(cmdA_b) v(cmdB_b) v(divA) v(divB) v(divA_b) v(divB_b) v(vdd)', t)
    return t

def clksa_deck(name, corner, iref_uA=10.0, cunit_f=180.0, startup=False, seed=None):
    """Clockgen + real bootstrap driver loads + TG gate replicas + chbr gates."""
    lib, temp, vdd = CORNERS[corner]
    head = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {lib}\n.options temp={temp}\n")
    if seed:
        head += f".param sw_stat_mismatch=1\n.param sw_stat_global=0\n.options seed={seed}\n"
    if startup:
        body = (f"Vdd vdd 0 PWL(0 0 5u {vdd} 20u {vdd})\n"
                f"Vm m 0 PULSE({vdd} 0 1.170703u 2n 2n 1.188703u 2.441406u)\n"
                f"Ven en 0 PULSE(0 {vdd} 6u 2n 2n 100u 200u)\nV16 v16 0 PWL(0 0 5u 1.6 20u 1.6)\n")
        tran = ".tran 2n 20u 0 2n uic"
    else:
        body = f"Vdd vdd 0 {vdd}\n" + logic_clkgen(vdd, iref_uA, cunit_f).split("\n", 1)[1]
        tran = ".tran 1n 7.32422u 0 2n uic"
    body = f".include {M}/src/clockgen093.spice\n" + body
    if startup:
        body += (f"Xclk m en vdd v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b "
                 f"clockgen093 iref={iref_uA}u cunit={cunit_f}f\n")
    tg = ""
    for i in range(4):
        tg += (f"Xtg{i}n src chn drn 0 nfet_03v3 w={W_SW}u l=0.5u m=1 par=1\n"
               f"Xtg{i}p src chp_b drn vdd pfet_03v3 w={W_SW}u l=0.5u m=1 par=1\n"
               f"Xtg{i}nb src chn_b drn 0 nfet_03v3 w={W_SW}u l=0.5u m=1 par=1\n"
               f"Xtg{i}pb src chp drn vdd pfet_03v3 w={W_SW}u l=0.5u m=1 par=1\n")
    for i in range(4):  # chbr demod NMOS gates x4 per core x2 cores /2 nodes
        tg += (f"Xbr{i} src chbr drn 0 nfet_03v3 w=1.0u l=0.5u m=1 par=1\n"
               f"Xbr{i}b src chbr_b drn 0 nfet_03v3 w=1.0u l=0.5u m=1 par=1\n")
    deck = head + drv_subckts() + body + driver_instances() + \
        "Vsrc src 0 1.45\nVdrn drn src 0.01\n" + tg + tran + f"""
.control
run
set filetype=ascii
write {M}/raw/{name}.raw i(vdd) v(vdd) v(m) v(cmdA) v(cmdA_b) v(cmdB) v(cmdB_b) v(divA) v(divA_b) v(divB) v(divB_b) v(chbr) v(chbr_b) v(chn) v(chn_b) v(chp) v(chp_b) v(xclk.n1) v(xclk.n3) v(xclk.n7) v(xclk.n9) v(xclk.n10) v(xclk.pb) v(xclk.nb) v(en)
.endc
.end
"""
    return deck

jobs = []; meta = {}
def add(name, deck, kind, **kw):
    jobs.append((name, deck)); meta[name] = dict(kind=kind, **kw)
def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")

STAGES = sys.argv[1:] or ["symideal"]
for stage in STAGES:
    if stage == "symideal":
        for corner in ("ss105", "ssm40", "tt27", "ffm40"):
            for dv in (-20, 0, 20):
                n = f"pga_symideal_{corner}_{dvtag(dv)}"
                add(n, tran_deck(n, corner, dv, lambda vdd: logic_sym(vdd)),
                    "pga_symideal", corner=corner, dv=dv)
    elif stage == "sym2":
        for vname, guard, sh in (("g42l79", 42, 11), ("g51l79", 51, 11),
                                 ("g51l68", 51, 0), ("g60l79", 60, 11)):
            for corner in ("ssm40", "tt27", "ss105"):
                for dv in (-20, 0, 20):
                    n = f"pga_sym{vname}_{corner}_{dvtag(dv)}"
                    add(n, tran_deck(n, corner, dv,
                                     lambda vdd, g=guard, s=sh: logic_sym(vdd, s, g)),
                        "pga_sym2", corner=corner, dv=dv, guard_ns=guard, chbr_shift_ns=sh)
    elif stage == "sym3":
        for vname, guard, sh in (("g60l85", 60, 16.5), ("g68l90", 68, 21.5),
                                 ("g60l90", 60, 21.5)):
            for corner in ("ssm40", "tt27", "ss105", "ffm40"):
                for dv in (-20, 0, 20):
                    n = f"pga_sym{vname}_{corner}_{dvtag(dv)}"
                    add(n, tran_deck(n, corner, dv,
                                     lambda vdd, g=guard, s=sh: logic_sym(vdd, s, g)),
                        "pga_sym3", corner=corner, dv=dv, guard_ns=guard, chbr_shift_ns=sh)
    elif stage == "sym4":
        for vname, guard, sh, pw in (("g60l79d1176", 60, 11, 1.176703),
                                     ("g68l90d1176", 68, 21.5, 1.176703),
                                     ("g60l79d1164", 60, 11, 1.164703)):
            for corner in ("ssm40", "tt27", "ss105", "ffm40"):
                for dv in (-20, 0, 20):
                    n = f"pga_sym{vname}_{corner}_{dvtag(dv)}"
                    add(n, tran_deck(n, corner, dv,
                                     lambda vdd, g=guard, s=sh, pw=pw: logic_sym(vdd, s, g, pw)),
                        "pga_sym4", corner=corner, dv=dv, guard_ns=guard,
                        chbr_shift_ns=sh, pw_low=pw)
    elif stage == "skew":
        # chbr shift sweep (cmd fixed): maps gain/asym window vs skew [M]
        for corner in ("tt27", "ss105"):
            for sh in (-25, -15, -6, 6, 15, 25):
                for dv in (-20, 0, 20):
                    n = f"pga_skew{sh:+d}_{corner}_{dvtag(dv)}".replace("+", "p").replace("-", "m")
                    add(n, tran_deck(n, corner, dv,
                                     lambda vdd, sh=sh: logic_sym(vdd, sh)),
                        "pga_skew", corner=corner, dv=dv, chbr_shift_ns=sh)
    elif stage == "clksa":
        # open-loop: iref fixed; corners x iref grid for calibration search
        for corner in CORNERS:
            for iref in (5.0, 7.5, 10.0, 15.0, 22.0):
                n = f"clksa_{corner}_i{iref:g}".replace(".", "p")
                add(n, clksa_deck(n, corner, iref), "clksa", corner=corner, iref_uA=iref)
        for corner in ("tt27", "ffm40", "ss105"):
            n = f"clk_startup_{corner}"
            add(n, clksa_deck(n, corner, 10.0, startup=True), "clk_startup", corner=corner)
    elif stage == "clksa2":
        for corner in ("ss105", "ssm40", "tt27", "ffm40", "ff105", "tt105"):
            for iref in (8.0, 9.0, 10.0, 11.0):
                n = f"clksa2_{corner}_i{iref:g}"
                add(n, clksa_deck(n, corner, iref), "clksa2", corner=corner, iref_uA=iref)
        for corner in ("tt27", "ffm40", "ss105"):
            n = f"clk2_startup_{corner}"
            add(n, clksa_deck(n, corner, 10.0, startup=True), "clk_startup", corner=corner)
    elif stage == "clkmc":
        cal = json.load(open(M / "results/iref_cal.json"))
        for corner in ("tt27", "ss105"):
            for seed in range(1, 13):
                n = f"clkmc_{corner}_s{seed}"
                add(n, clksa_deck(n, corner, cal[corner], seed=3000+seed),
                    "clkmc", corner=corner, seed=seed, iref_uA=cal[corner])
    elif stage.startswith("clkint2"):
        mode = stage.split("_", 1)[1]
        irefs = {"open": {c: 9.5 for c in CORNERS},
                 "cal": json.load(open(M / "results/iref_cal2.json"))}
        for corner in ("ss105", "ssm40", "tt27", "ffm40"):
            iref = irefs[mode][corner]
            for dv in (-20, 0, 20):
                n = f"pga_clk2{mode}_{corner}_{dvtag(dv)}"
                add(n, tran_deck(n, corner, dv,
                                 lambda vdd, iref=iref: logic_clkgen(vdd, iref)),
                    f"pga_clk2{mode}", corner=corner, dv=dv, iref_uA=iref)
    elif stage.startswith("clkint"):
        # clkint:<iref per corner json-ish> e.g. clkint_open (10u all) / clkint_cal
        mode = stage.split("_", 1)[1]
        irefs = {"open": {c: 9.5 for c in CORNERS}}
        if mode == "cal":
            irefs = {"cal": json.load(open(M / "results/iref_cal.json"))}
        for corner in ("ss105", "ssm40", "tt27", "ffm40"):
            iref = irefs[mode][corner]
            for dv in (-20, 0, 20):
                n = f"pga_clk{mode}_{corner}_{dvtag(dv)}"
                add(n, tran_deck(n, corner, dv,
                                 lambda vdd, iref=iref: logic_clkgen(vdd, iref)),
                    f"pga_clk{mode}", corner=corner, dv=dv, iref_uA=iref)

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    if (M / f"logs/{name}.log").exists() and (M / f"raw/{name}.raw").exists():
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
