#!/usr/bin/env python3
"""Mission096 PGA only close: real-resistor recentre, larger MC n=16/corner, asym-margin variants (Wsw/iref), REAL
clockgen093 (iref=12.5uA, cunit=180f) + real bootstrap driver (DRV090),
w1.25 switches. GF180 3.3V smart meter, schematic only, no layout,
no AFE PVT/MC, no push, production HOLD, <=105C. ngspice-42.
Prior: mission093_clock_ldo/REPORT (gain -0.27..+0.34%, asym<=0.399%,
ripple 26-32mVpp at Rf16.186k/iref12.5u), mission091_pga (THD/MC/fold
method at Rf16.510k ideal-source timing), mission090_pga.
Stages: nominal | realres | mc | ratio | thd | noise
  nominal: ideal R1/Rf, 4 corners x dv -20/0/+20mV (093 replication)
  realres: ppolyf_u R1/Rf geometry (W=4u), 4 corners x dv
  mc:      transistor mismatch (sw_stat_mismatch=1, global=0, seeds
           9501-9503) + real ppolyf_u + per-instance mis_r resistor
           mismatch scenario [U: foundry mis_r=0 default, no Pelgrom
           coeff in open PDK; sigma_R1=0.10% assumed at W4xL22.3u,
           sigma_Rf=sigma_R1*sqrt(A_R1/A_Rf) Pelgrom area scaling],
           4 corners x 3 seeds x dv. Same seed across dv (paired).
  ratio:   deterministic Rf ratio +-0.2% sensitivity, tt27 x dv
  thd:     chopped 25.6kHz (fchop/16), tt27 x 5/20/50 + ss105 x 20mVpk
  noise:   static-plateau noise (ngspice has no PSS/PNoise: switching
           fold cannot be simulated directly; plateau lift taken from
           real clockgen+driver tran, labelled [U] as 091) fnoicor=1,
           4 corners ideal-R + ss105/tt27 real-R + ss105 fnoicor=0 +
           ss105 mismatch seeds 9501-9504 (fold MC, ideal-R)
Labels: [M] measured [E] arithmetic/model [U] idealised/unqualified."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, time, sys
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
for d in ("decks", "logs", "raw", "results", "src"): (M / d).mkdir(exist_ok=True)
CORNERS = {"ss105": ("ss", 105, 3.0), "ssm40": ("ss", -40, 3.0),
           "tt27": ("typical", 27, 3.3), "ffm40": ("ff", -40, 3.6)}
W_SW, RF, R1V, IREF = 1.25, 16186.0, 2000.0, 12.5
# ppolyf_u geometry W=4u: R = 2*60*(1/4) + 350*(L)/(4-0.051) approx (tt)
# solve L for R1=2000, Rf=16186 at tt27/25C nominal sheet 350
RW = 4.0
def res_len(R): return (R - 30.0) / 350.0 * (RW - 0.051)
L_R1, L_RF = res_len(R1V), res_len(RF)   # ~22.28u, ~182.3u
SIG_R1 = 0.0010                          # 0.10% scenario sigma [U]
SIG_RF = SIG_R1 * math.sqrt(L_R1 / L_RF) # Pelgrom area scaling [E/U]
pga_tmpl = (M / "src/pga_template069.spice").read_text()
assert hashlib.sha256(pga_tmpl.encode()).hexdigest() == \
    "995afd38dd3dc504dfc3de7ddd1d935b958a825419ec29ba91515bc9e63968bd", "069 tmpl drift"

def transform(rf=RF, wsw=W_SW):
    t = pga_tmpl
    assert t.count("w=10u l=2u m=24 par=24") == 2
    t = t.replace("w=10u l=2u m=24 par=24", "w=10u l=2u m=48 par=48")
    assert t.count("w=0.3u l=0.5u") == 16
    t = t.replace("w=0.3u l=0.5u", f"w={wsw}u l=0.5u")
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
    assert "Rf out inn 16k" in t and "R1 vin inn 2k" in t
    t = t.replace("Rf out inn 16k", f"Rf out inn {rf:.1f}")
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

def logic_clkgen(vdd, iref=IREF):
    return (f".include {M}/src/clockgen093.spice\n"
            f"Vm m 0 PULSE({vdd} 0 1.170703u 2n 2n 1.188703u 2.441406u)\n"
            f"Ven en 0 {vdd}\nV16 v16 0 1.6\n"
            f"Xclk m en vdd v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b "
            f"clockgen093 iref={iref}u cunit=180.0f\n")

def realres(t, mis_r1=0.0, mis_rf=0.0, rf_scale=1.0):
    l_rf = res_len(RF*rf_scale)
    t = t.replace("R1 vin inn 2k",
                  f"XR1 vin inn 0 ppolyf_u r_length={L_R1:.3f}u r_width={RW}u mis_r={mis_r1:.6f}")
    t = re.sub(r'Rf out inn [\d.]+',
               f"XRf out inn 0 ppolyf_u r_length={l_rf:.3f}u r_width={RW}u mis_r={mis_rf:.6f}", t)
    assert "XRf out inn 0 ppolyf_u" in t and "XR1 vin inn 0 ppolyf_u" in t
    return t

def tran_deck(name, corner, dv, rf=RF, seed=None, sine=None, use_realres=False,
              mis_r1=0.0, mis_rf=0.0, tstop_us=14.64844, rf_scale=1.0, wsw=W_SW, iref=IREF):
    lib, temp, vdd = CORNERS[corner]
    t = cornerize(transform(rf, wsw), corner)
    if use_realres: t = realres(t, mis_r1, mis_rf, rf_scale)
    t = re.sub(r'Vchop chop 0 PULSE\(.*\)',
               drv_subckts() + logic_clkgen(vdd, iref) + driver_instances().rstrip(), t)
    t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)\n', '', t)
    t = re.sub(r'Vchbr chbr 0 PULSE\(.*\)\n', '', t)
    t = re.sub(r'Vchbrb chbr_b 0 PULSE\(.*\)\n', '', t)
    assert "drv_n" in t and "clockgen093" in t and "Vchop" not in t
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
        t = t.replace(".tran 1n 48.82812u 0 2n uic", f".tran 2n {tstop_us}u 0 2n uic")  # 6 chop periods, mean last 2 (settled by period 4 [M nominal])
    t = re.sub(r'write \S+raw.*',
               f'write {M}/raw/{name}.raw i(vdd) v(out) v(vin) v(mid) v(inp) v(inn) '
               f'v(xpga.g1) v(xpga.g2) v(xbuf.g1) v(xbuf.g2) '
               f'v(chn) v(chn_b) v(chp) v(chp_b) v(chbr) v(chbr_b) '
               f'v(cmdA) v(cmdB) v(cmdA_b) v(cmdB_b) v(divA) v(divB) v(divA_b) v(divB_b) v(vdd)', t)
    return t

def noise_deck(name, corner, lift=0.6, use_realres=False, fnoicor=1, seed=None, rf_scale=1.0, wsw=W_SW):
    """Static-clock noise at conservative plateau lift (091 lift=0.6);
    clockgen/driver not in noise deck (no PSS/PNoise in ngspice) [U]."""
    lib, temp, vdd = CORNERS[corner]
    t = cornerize(transform(wsw=wsw), corner)
    if use_realres: t = realres(t, rf_scale=rf_scale)
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace(".lib", f".param fnoicor={fnoicor}\n.lib", 1)
    if seed:
        t = t.replace(f".options temp={temp}",
                      f".param sw_stat_mismatch=1\n.param sw_stat_global=0\n"
                      f".options temp={temp} seed={seed}")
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
    assert "noise v(out)" in t
    return t

jobs = []; meta = {}
def add(name, deck, kind, **kw):
    jobs.append((name, deck)); meta[name] = dict(kind=kind, **kw)
def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")

STAGES = sys.argv[1:] or ["recentre"]
import os
CH_W=float(os.environ.get("PGA_W","1.25")); CH_I=float(os.environ.get("PGA_IREF","12.5"))
CH_S=float(os.environ.get("PGA_RFSCALE","1.0025")); NSEED=int(os.environ.get("PGA_NSEED","16"))
for stage in STAGES:
    if stage == "recentre":
        for scale in (0.9975,1.0,1.0025,1.005):
            tag=f"s{int(round(scale*10000))}"
            for corner in CORNERS:
                for dv in (-20,0,20):
                    n=f"pga_rec{tag}_{corner}_{dvtag(dv)}"
                    add(n, tran_deck(n,corner,dv,use_realres=True,rf_scale=scale),
                        "recentre",corner=corner,dv=dv,rf_scale=scale,
                        l_rf_um=round(res_len(RF*scale),3))
    elif stage == "asym":
        for wsw,iref in ((1.1,12.5),(1.4,12.5),(1.25,10.0),(1.25,15.0)):
            tag=f"w{str(wsw).replace('.','p')}i{str(iref).replace('.','p')}"
            for corner in ("ssm40","ss105"):
                for dv in (-20,0,20):
                    n=f"pga_asym{tag}_{corner}_{dvtag(dv)}"
                    add(n, tran_deck(n,corner,dv,use_realres=True,rf_scale=CH_S,wsw=wsw,iref=iref),
                        "asym",corner=corner,dv=dv,wsw=wsw,iref=iref,rf_scale=CH_S)
    elif stage == "mc":
        rng=np.random.default_rng(9600); draws={}
        for corner in CORNERS:
            for s in range(1,NSEED+1):
                draws[(corner,s)]=(float(rng.normal(0,SIG_R1)),float(rng.normal(0,SIG_RF)))
        json.dump({f"{c}_s{s}":dict(mis_r1=v[0],mis_rf=v[1],ratio_err_pct=(v[1]-v[0])*100)
                   for (c,s),v in draws.items()}, open(M/"results/mc_resistor_draws.json","w"),indent=1)
        for corner in CORNERS:
            for s in range(1,NSEED+1):
                m1,mf=draws[(corner,s)]
                for dv in (-20,0,20):
                    n=f"pga_mc_{corner}_s{s}_{dvtag(dv)}"
                    add(n, tran_deck(n,corner,dv,seed=9600+s,use_realres=True,mis_r1=m1,mis_rf=mf,
                                     rf_scale=CH_S,wsw=CH_W,iref=CH_I),
                        "mc",corner=corner,dv=dv,seed=9600+s,mis_r1=m1,mis_rf=mf,
                        rf_scale=CH_S,wsw=CH_W,iref=CH_I)
    elif stage == "noise":
        for corner in ("ss105","tt27","ssm40","ffm40"):
            n=f"pganoise_realres_{corner}_f1"
            add(n, noise_deck(n,corner,use_realres=True,rf_scale=CH_S,wsw=CH_W),
                "noise_realres",corner=corner,fnoicor=1,rf_scale=CH_S,wsw=CH_W)
        for s in range(1,9):
            n=f"pganoise_mc_ss105_s{s}_f1"
            add(n, noise_deck(n,"ss105",seed=9600+s,use_realres=True,rf_scale=CH_S,wsw=CH_W),
                "noise_mc",corner="ss105",seed=9600+s,fnoicor=1,rf_scale=CH_S,wsw=CH_W)
    elif stage == "thd":
        for corner in ("tt27","ss105","ssm40"):
            n=f"thd_{corner}_a20m"
            add(n, tran_deck(n,corner,0,sine=(0.020,25600,"117.1875u","5n"),
                             use_realres=True,rf_scale=CH_S,wsw=CH_W,iref=CH_I),
                "thd",corner=corner,amp_mVpk=20,fin=25600,rf_scale=CH_S,wsw=CH_W,iref=CH_I)

    elif stage == "fold111":
        for wsw,iref in ((1.25,15.0),(1.5,15.0),(1.5,18.0),(1.75,18.0),(1.5,21.0)):
            tag=f"w{str(wsw).replace('.','p')}i{str(iref).replace('.','p')}"
            for corner in ("ssm40","ss105"):
                for dv in (-20,0,20):
                    n=f"fold111_{tag}_{corner}_{dvtag(dv)}"
                    add(n, tran_deck(n,corner,dv,use_realres=True,rf_scale=1.0,wsw=wsw,iref=iref),
                        "fold111_tran",corner=corner,dv=dv,wsw=wsw,iref=iref,rf_scale=1.0)
            n=f"fold111noise_{tag}_ss105_f1"
            add(n, noise_deck(n,"ss105",use_realres=True,rf_scale=1.0,wsw=wsw),
                "fold111_noise",corner="ss105",fnoicor=1,wsw=wsw,iref=iref,rf_scale=1.0)
        for wsw,iref in ((1.25,15.0),(1.5,18.0)):
            tag=f"w{str(wsw).replace('.','p')}i{str(iref).replace('.','p')}"
            for s_ in range(1,17):
                n=f"fold111noise_mc_{tag}_ss105_s{s_}_f1"
                add(n, noise_deck(n,"ss105",seed=9600+s_,use_realres=True,rf_scale=1.0,wsw=wsw),
                    "fold111_noise_mc",corner="ss105",seed=9600+s_,fnoicor=1,wsw=wsw,iref=iref,rf_scale=1.0)
    elif stage == "nominal":
        for corner in CORNERS:
            for dv in (-20,0,20):
                n=f"pga_nom_{corner}_{dvtag(dv)}"
                add(n, tran_deck(n,corner,dv,use_realres=True,rf_scale=CH_S,wsw=CH_W,iref=CH_I),
                    "nominal_chosen",corner=corner,dv=dv,rf_scale=CH_S,wsw=CH_W,iref=CH_I)

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    done = (M / f"raw/{name}.raw").exists() or (M / f"raw/{name}.txt").exists()
    if (M / f"logs/{name}.log").exists() and done:
        return name, 0
    try:
        r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=1800)
        (M / f"logs/{name}.log").write_text(r.stdout + r.stderr)
        return name, r.returncode
    except Exception as e:
        (M / f"logs/{name}.log").write_text(f"EXC {e}"); return name, 99

if __name__ == "__main__":
    print(f"L_R1={L_R1:.3f}u L_RF={L_RF:.3f}u SIG_R1={SIG_R1*100:.3f}% "
          f"SIG_RF={SIG_RF*100:.4f}% sigma_ratio={math.hypot(SIG_R1,SIG_RF)*100:.4f}%")
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        rcs = list(ex.map(run_one, jobs))
    print("stages", STAGES, "decks", len(jobs),
          "rc_nonzero", [x for x in rcs if x[1] != 0],
          "elapsed_s", round(time.time() - t0, 1), flush=True)
    json.dump(meta, open(M / f"results/meta_{'_'.join(STAGES)}.json", "w"), indent=1)
