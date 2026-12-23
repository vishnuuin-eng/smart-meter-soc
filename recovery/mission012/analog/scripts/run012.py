#!/usr/bin/env python3
"""MISSION012 analog: chopper MOS switches / poly-R / mismatch sensitivity,
inI1.5 vs inI2 Pareto; PGA corrected Cf1p gain/noise, reset startup, leakage
droop, servo disturbance. Fresh budget max 24 ngspice total, all counted.
Base decks: smrecovery011 analog (diode-nb inI2). No push, write scope here."""
import json, math, re, subprocess, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
M011 = HERE.parents[1]/"smrecovery011/analog"
CAP = 24
LEDGER = HERE/"ledger.json"
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
BASE = (M011/"decks/chop_tt27_inI2dnb21k.spice").read_text()
SUBCKTS = BASE[BASE.index(".subckt bias_x"):BASE.index("\nVdd vdd 0")]
# static OTA (ideal switches -> 100ohm) for AC/noise, as 011
STATIC = re.sub(r"Swi1 inp g1 chop 0 swchop\nSwi2 inn g1 chop_b 0 swchop\nSwi3 inn g2 chop 0 swchop\nSwi4 inp g2 chop_b 0 swchop\n",
    "Rwi1 inp g1 100\nRwi3 inn g2 100\n", SUBCKTS)
STATIC = re.sub(r"Swa1 nd1a nd1c chop 0 swchop\nSwa2 nd1a nd2c chop_b 0 swchop\nSwa3 nd2a nd2c chop 0 swchop\nSwa4 nd2a nd1c chop_b 0 swchop\nSwb1 nd1b nd1c chop 0 swchop\nSwb2 nd1b nd2c chop_b 0 swchop\nSwb3 nd2b nd2c chop 0 swchop\nSwb4 nd2b nd1c chop_b 0 swchop\n",
    "Rwa1 nd1a nd1c 100\nRwa3 nd2a nd2c 100\nRwb1 nd1b nd1c 100\nRwb3 nd2b nd2c 100\n", STATIC)
# MOS transmission-gate chop switches (assumed sizing, no clock driver model):
# nfet w20/l0.5 + pfet w40/l0.5 per switch, bulks to rails, gates chop/chop_b.
def tg(name, a, b, g, gb, wn=20, wp=40):
    return (f"X{name}n {a} {g} {b} vss nfet_03v3 w={wn}u l=0.5u m=1 par=1\n"
            f"X{name}p {a} {gb} {b} vdd pfet_03v3 w={wp}u l=0.5u m=1 par=1\n")
MOS_SW = "".join([
    tg("swi1","inp","g1","chop","chop_b"), tg("swi2","inn","g1","chop_b","chop"),
    tg("swi3","inn","g2","chop","chop_b"), tg("swi4","inp","g2","chop_b","chop"),
    tg("swa1","nd1a","nd1c","chop","chop_b"), tg("swa2","nd1a","nd2c","chop_b","chop"),
    tg("swa3","nd2a","nd2c","chop","chop_b"), tg("swa4","nd2a","nd1c","chop_b","chop"),
    tg("swb1","nd1b","nd1c","chop","chop_b"), tg("swb2","nd1b","nd2c","chop_b","chop"),
    tg("swb3","nd2b","nd2c","chop","chop_b"), tg("swb4","nd2b","nd1c","chop_b","chop")])
MOS_SW_SMALL = MOS_SW.replace("w=20u l=0.5u","w=5u l=0.5u").replace("w=40u l=0.5u","w=10u l=0.5u")
IDEAL_SW = re.findall(r"(?:Swi|Swa|Swb)\d .*swchop\n", SUBCKTS)
assert len(IDEAL_SW) == 12
MOS_SUBCKTS = SUBCKTS
for line in IDEAL_SW:
    MOS_SUBCKTS = MOS_SUBCKTS.replace(line, "", 1)
MOS_SUBCKTS = MOS_SUBCKTS.replace(".ends ota_chop", MOS_SW + ".ends ota_chop", 1)

CORNERS = {"tt27":("typical",27,3.3), "ff125":("ff",125,3.6), "ss125":("ss",125,3.0),
           "ffm40":("ff",-40,3.6), "ssm40":("ss",-40,3.0)}

def ledger_load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else []
def run_ngspice(name, deck_text, kind):
    assert len(ledger_load()) < CAP, f"CAP {CAP} reached, refusing {name}"
    (HERE/"decks"/f"{name}.spice").write_text(deck_text)
    t0 = time.time()
    try:
        r = subprocess.run(["/home/hatch/workspace/tools/ngspice/bin/ngspice","-b",str(HERE/"decks"/f"{name}.spice")],
                           capture_output=True, text=True, timeout=900)
        rc, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = -99, (e.stdout or b"").decode(errors="ignore") + "\nTIMEOUT"
    wall = time.time()-t0
    led = ledger_load(); led.append(dict(n=len(led)+1, name=name, kind=kind, rc=rc, wall_s=round(wall,1)))
    LEDGER.write_text(json.dumps(led, indent=1))
    (HERE/"logs"/f"{name}.log").write_text(out[-8000:])
    print(f"[{len(led)}/{CAP}] {name} rc={rc} {wall:.1f}s", flush=True)
    return rc, out

def parse_raw(path):
    txt = Path(path).read_text(); head, vals = txt.split("Values:",1)
    nv = int([l for l in head.splitlines() if l.startswith("No. Variables")][0].split(":")[1])
    names, inv = [], False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv = True; continue
        if inv:
            p = l.split()
            if len(p) >= 2 and p[0].isdigit(): names.append(p[1])
    data = np.fromstring(vals.replace(",", " "), sep=" ")
    if "complex" in head.split("Flags:")[1].splitlines()[0]:
        raw = data.reshape(-1, 1+2*nv)[:,1:]; arr = raw[:,0::2] + 1j*raw[:,1::2]
    else:
        arr = data.reshape(-1, nv+1)[:,1:]
    return names, arr

# ---------------- chopper integrator (011 deck/method) ----------------
def chop_extract(raw):
    names, arr = parse_raw(raw); idx = {n:i for i,n in enumerate(names)}; t = arr[:,0]
    at = lambda node,ts: float(np.interp(ts,t,arr[:,idx[node]]))
    T_NS = 1220.7031; T = T_NS*1e-9
    vs = [at("v(out)", n*T+1140e-9) for n in range(12)]
    dx = [(x-0.2*math.copysign(1,x))*1e6 for x in np.diff(vs)[3:]]
    pair = [(dx[i]+dx[i+1])/2 for i in range(0,8,2)]
    asym = [(at("v(xota.nd1c)",(T_NS-38+k*T_NS)*1e-9-5e-9)
             -at("v(xota.nd2c)",(T_NS-38+k*T_NS)*1e-9-5e-9))*1e3 for k in range(2,6)]
    m = (t>4*T)&(t<11*T); nb = arr[m,idx["v(nb_cascn)"]]
    res = dict(pair_avg_uv=[round(x,2) for x in pair],
        D_pair_mean_uv=round(sum(pair)/len(pair),2),
        gate500_pass=bool(abs(sum(pair)/len(pair))<=500),
        ripple_pk_mv=round(max(abs(dx[i]-pair[i//2]) for i in range(8))/1000.0,4),
        asym_mean_mV=round(sum(asym)/len(asym),4),
        nb_mean_V=round(float(nb.mean()),4),
        nb_pkpk_mV=round(float((nb.max()-nb.min())*1000),1))
    if "i(vdd)" in idx:
        res["idd_tran_mean_uA"] = round(float(-arr[m,idx["i(vdd)"]].mean()*1e6),2)
    return res

def chop_run(name, corner_key, variant):
    """variant flags: mos, in15, rnb=<k>, mc=<seed>, mis1mv"""
    corner, temp, vdd = CORNERS[corner_key]
    body = BASE.replace("chop_tt27_inI2dnb21k", name)
    body = body.replace("/smrecovery011/analog/decks/", "/mission012/analog/decks/")
    body = re.sub(r"(\.lib \S+) typical", rf"\1 {corner}", body)
    body = re.sub(r"\.options temp=27", f".options temp={temp}", body)
    body = re.sub(r"Vdd vdd 0 [\d.]+", f"Vdd vdd 0 {vdd}", body)
    flags = variant.split(",")
    if "mos" in flags or "mosS" in flags:
        for line in IDEAL_SW: body = body.replace(line, "", 1)
        body = body.replace(".ends ota_chop", (MOS_SW_SMALL if "mosS" in flags else MOS_SW) + ".ends ota_chop", 1)
        # MOS chop gates driven rail-to-rail (011 ideal-switch PWL stayed 3.3V)
        body = re.sub(r"(?m)^(Vchopb? .*)$", lambda m: m.group(1).replace(" 3.3", f" {vdd}"), body)
    if "in15" in flags:
        body = body.replace("Ipb_t pb_tail_in 0 24u", "Ipb_t pb_tail_in 0 18u")
        body = body.replace("Inb_f 0 pb_fold_in 20.73u", "Inb_f 0 pb_fold_in 16.36u")
    for f in flags:
        if f.startswith("rnb="):
            body = body.replace("Rnb nb_cascn nx 21k", f"Rnb nb_cascn nx {f[4:]}k")
        if f.startswith("mc="):
            body = body.replace(f".options temp={temp}",
                f".options temp={temp} seed={f[3:]}\n.param sw_stat_mismatch=1")
        if f == "mis1mv":  # assumed equiv Vth mismatch: mnc1 gate +1mV
            body = body.replace("Xmnc1 na nb_cascn nd1c nd1c",
                                "Xmnc1 na nb_mis nd1c nd1c")
            body = body.replace(".ends ota_chop",
                                "Vmis nb_mis nb_cascn 1m\n.ends ota_chop", 1)
    rc, out = run_ngspice(name, body, "chop")
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd, variant=variant, rc=rc)
    mm = re.findall(r"(i\(vdd\)|v\(out\)|v\(nb_cascn\))\s*=\s*([-0-9.e+]+)", out)
    res["op"] = {k:float(v) for k,v in mm}
    if "i(vdd)" in res["op"]:
        res["power_op_mW"] = round(-res["op"]["i(vdd)"]*vdd*1e3,4)
    try:
        res.update(chop_extract(HERE/"decks"/f"{name}.raw"))
        if "idd_tran_mean_uA" in res:
            res["power_tran_mW"] = round(res["idd_tran_mean_uA"]*vdd/1000,4)
    except Exception as e:
        res["parse_error"] = repr(e)
    p = HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    return res

# ---------------- PGA ----------------
# Corrected: Cs8p Cf1p Csv0.25p (sv AC-gnd digital servo), gain=Cs/Cf=8.
PGA_NET = """
Cs vin n1 8p
Cf out n1 1p
Csv sv n1 0.25p
Cl out 0 22p
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
"""
def pga_header(name, corner, temp, vdd, subckts, extra_param=""):
    return (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n{extra_param}"
            + subckts +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\nVcm vcm 0 1.65\n")

def pga_acnoise(name, corner_key, mos_static=False, fnoicor1=False):
    corner, temp, vdd = CORNERS[corner_key]
    sub = STATIC
    if mos_static:
        # one MOS TG phase statically on (chop=vdd, chop_b=0): Ron + switch noise
        sub = MOS_SUBCKTS
    deck = pga_header(name, corner, temp, vdd, sub,
                      ".param fnoicor=1\n" if fnoicor1 else "") + f"""
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vin vin 0 1.65 ac 1
Vsv sv 0 1.65
{PGA_NET}
Rf out n1 1e13
.control
op
print i(vdd) v(out) v(n1) v(nb_cascn)
ac dec 20 0.1 20meg
set filetype=ascii
write {HERE}/decks/{name}_ac.raw v(out) v(n1)
noise v(out) Vin dec 20 0.1 20meg
setplot noise1
write {HERE}/decks/{name}_noise.raw all
.endc
.end
"""
    rc, out = run_ngspice(name, deck, "pga_acnoise")
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd, rc=rc,
               mos_static=mos_static, fnoicor=1 if fnoicor1 else 0)
    mm = re.findall(r"(i\(vdd\)|v\(out\)|v\(n1\)|v\(nb_cascn\))\s*=\s*([-0-9.e+]+)", out)
    res["op"] = {k:float(v) for k,v in mm}
    if "i(vdd)" in res["op"]:
        res["idd_op_uA"] = round(-res["op"]["i(vdd)"]*1e6,2)
        res["power_op_mW"] = round(-res["op"]["i(vdd)"]*vdd*1e3,4)
    try:
        names, arr = parse_raw(HERE/"decks"/f"{name}_ac.raw")
        f = np.real(arr[:,0]); gain = np.abs(arr[:,1])
        at = lambda fq: float(np.interp(np.log10(fq),np.log10(f),gain))
        res["gain"] = {str(q):round(at(q),4) for q in (1,10,50,500,5000,102400)}
        g50 = at(50); idx = np.where((f>50)&(gain<g50/math.sqrt(2)))[0]
        res["bw_3db_Hz"] = round(float(f[idx[0]])) if len(idx) else None
        enbw = float(np.trapz(gain**2,f)/g50**2); res["gain_enbw_Hz"] = round(enbw)
        names, arr = parse_raw(HERE/"decks"/f"{name}_noise.raw")
        f = np.real(arr[:,names.index("frequency")])
        ino = np.real(arr[:,names.index("inoise_spectrum")])
        psd = lambda fq: float(np.interp(np.log10(fq),np.log10(f),ino))
        res["inoise_nV_rtHz"] = {str(q):round(psd(q)*1e9,2) for q in (10,50,500,102400)}
        integ = lambda f1,f2: float(np.sqrt(np.trapz(ino[(f>=f1)&(f<=f2)]**2,f[(f>=f1)&(f<=f2)])))
        res["stationary_inoise_uV_40_500Hz"] = round(integ(40,500)*1e6,4)
        # 011 estimate method unchanged (stationary PSD -> chopped estimate only)
        chop_est = psd(102400)*math.sqrt(500)*1e6
        alias = math.sqrt(psd(102400)**2*enbw/819.2)*1e6
        res["chopped_est_uV"] = round(chop_est,4); res["alias_est_uV"] = round(alias,4)
        res["pga_nd_est_uV"] = round(math.hypot(chop_est,alias),4)
        res["total_nd_est_uV"] = round(math.hypot(res["pga_nd_est_uV"],3.25/g50),4)
        res["sndr20_est_dB"] = round(20*math.log10(20/math.sqrt(2)*1000/res["total_nd_est_uV"]),2)
    except Exception as e:
        res["parse_error"] = repr(e)
    for suf in ("_ac.raw","_noise.raw"):
        p = HERE/"decks"/f"{name}{suf}"
        if p.exists(): p.unlink()
    return res

def chop_pwl(vdd, tstop_us):
    pts, ptsb = [], []; T = 9.765625; k = 0
    while k*T < tstop_us:
        t0 = k*T
        pts  += [(t0,vdd),(t0+T/2-0.02,vdd),(t0+T/2,0),(t0+T-0.04,0),(t0+T-0.02,0)]
        ptsb += [(t0,0),(t0+T/2-0.02,0),(t0+T/2,0),(t0+T/2+0.02,vdd),(t0+T-0.04,vdd),(t0+T-0.02,0)]
        k += 1
    pwl = lambda p: "PWL("+" ".join(f"{t:.4f}u {v}" for t,v in p)+")"
    return f"Vchop chop 0 {pwl(pts)}\nVchopb chop_b 0 {pwl(ptsb)}\n"

def pga_tran(name, corner_key, mode, extra="", vin="PWL(0 1.65 19.9u 1.65 20u 1.67 60u 1.67)",
             sv="1.65", ic="", mos=False, mos_rst=False, tstop_us=60):
    corner, temp, vdd = CORNERS[corner_key]
    sub = MOS_SUBCKTS if mos else SUBCKTS
    rst_net = ""
    if mos_rst:
        rst_net = ("Xrstn out rst n1 0 nfet_03v3 w=5u l=0.5u m=1 par=1\n"
                   "Xrstp out rst_b n1 vdd pfet_03v3 w=10u l=0.5u m=1 par=1\n"
                   f"Vrst rst 0 PWL(0 {vdd} 1.9u {vdd} 2u 0 {tstop_us}u 0)\n"
                   f"Vrstb rst_b 0 PWL(0 0 1.9u 0 2u {vdd} {tstop_us}u {vdd})\n")
    elif "rst" in mode:
        rst_net = (".model swrst sw(vt=0.5 vh=0.05 ron=100 roff=1e12)\n"
                   "Srst out n1 rst 0 swrst\n"
                   f"Vrst rst 0 PWL(0 {vdd} 1.9u {vdd} 2u 0 {tstop_us}u 0)\n")
    deck = pga_header(name, corner, temp, vdd, sub) + chop_pwl(vdd, tstop_us) + f"""
Vin vin 0 {vin}
Vsv sv 0 {sv}
{PGA_NET}
{rst_net}
{extra}
{ic}
.tran 2n {tstop_us}u 0 2n{' uic' if ic else ''}
.control
run
set filetype=ascii
write {HERE}/decks/{name}.raw v(out) v(n1) v(vin) i(vdd) v(sv)
.endc
.end
"""
    rc, out = run_ngspice(name, deck, "pga_tran")
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd, mode=mode, rc=rc)
    try:
        names, arr = parse_raw(HERE/"decks"/f"{name}.raw")
        t, vo, vn1, vin_a, ivdd, vsv = [arr[:,i] for i in range(6)]
        seg = lambda a,b: vo[(t>=a)&(t<=b)]
        T = 9.765625e-6
        cyc = [float(seg(k*T,(k+1)*T).mean()) for k in range(int(tstop_us/9.765625))]
        res["cycle_means_V"] = [round(x,6) for x in cyc]
        pre, post = seg(10e-6,19.9e-6), seg((tstop_us-10)*1e-6,(tstop_us-0.1)*1e-6)
        res["out_pre_mean_V"] = round(float(pre.mean()),6)
        res["out_pre_pp_mV"] = round(float((pre.max()-pre.min())*1e3),3)
        res["out_post_mean_V"] = round(float(post.mean()),6)
        res["out_post_pp_mV"] = round(float((post.max()-post.min())*1e3),3)
        res["offset_inref_uV_pre"] = round((float(pre.mean())-1.65)/8*1e6,1)
        res["idd_mean_uA"] = round(float(-ivdd.mean()*1e6),2)
        res["power_mW"] = round(float(-ivdd.mean()*vdd*1e3),4)
        res["out_min_V"] = round(float(vo.min()),4); res["out_max_V"] = round(float(vo.max()),4)
        if len(cyc) >= 4:  # droop slope over cycles 2..end (post reset/step settling)
            x = np.arange(2,len(cyc))*9.765625
            res["droop_slope_uV_per_us_cyc2end"] = round(float(np.polyfit(x,cyc[2:],1)[0]*1e6),3)
    except Exception as e:
        res["parse_error"] = repr(e)
    p = HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    return res

BATCHES = {
 "chop_mos": lambda: [chop_run("chop_tt27_inI2dnb_mos","tt27","mos"),
                      chop_run("chop_ffm40_inI2dnb_mos","ffm40","mos"),
                      chop_run("chop_ssm40_inI2dnb_mos","ssm40","mos")],
 "chop_mos_small_tt": lambda: [chop_run("chop_tt27_inI2dnb_mosS","tt27","mosS")],
 "chop_mc_seed2": lambda: [chop_run("chop_tt27_inI2dnb_mc2","tt27","mc=777")],
 "chop_rnb": lambda: [chop_run("chop_ffm40_inI2dnb_r25p2","ffm40","rnb=25.2"),
                      chop_run("chop_ssm40_inI2dnb_r16p8","ssm40","rnb=16.8"),
                      chop_run("chop_ff125_inI2dnb_r25p2","ff125","rnb=25.2")],
 "chop_in15": lambda: [chop_run("chop_tt27_inI15dnb","tt27","in15"),
                       chop_run("chop_ffm40_inI15dnb","ffm40","in15"),
                       chop_run("chop_ssm40_inI15dnb","ssm40","in15")],
 "chop_mc": lambda: [chop_run("chop_tt27_inI2dnb_mc1","tt27","mc=12345"),
                     chop_run("chop_ffm40_inI2dnb_mc1","ffm40","mc=12345"),
                     chop_run("chop_tt27_inI2dnb_mis1mv","tt27","mis1mv")],
 "pga_ac": lambda: [pga_acnoise("pga_cf1_tt_acnoise","tt27"),
                    pga_acnoise("pga_cf1_ss125_acnoise","ss125"),
                    pga_acnoise("pga_cf1_tt_fnoicor1_acnoise","tt27",fnoicor1=True),
                    pga_acnoise("pga_cf1_tt_mossw_acnoise","tt27",mos_static=True)],
 "pga_tran1": lambda: [
    pga_tran("pga_cf1_tt_rst_step","tt27","rst_step"),
    pga_tran("pga_cf1_ff125_rst_leak1p","ff125","rst_leak1p",extra="Ileak 0 n1 1p",
             vin="1.65"),
    pga_tran("pga_cf1_tt_rst_leak10p","tt27","rst_leak10p",extra="Ileak 0 n1 10p",
             vin="1.65")],
 "pga_tran2": lambda: [
    pga_tran("pga_cf1_tt_rst_svstep","tt27","rst_svstep",vin="1.65",
             sv="PWL(0 1.65 29.9u 1.65 30u 1.69 60u 1.69)"),
    pga_tran("pga_cf1_tt_moschop_rst_step","tt27","mos_rst_step",mos=True,mos_rst=True),
    pga_tran("pga_cf1_ff125_rst_railed_ic","ff125","rst_railed",vin="1.65",
             ic=".ic v(out)=0.31 v(n1)=0.31")],
 "contingency_in15_ss125": lambda: [chop_run("chop_ss125_inI15dnb","ss125","in15")],
}

if __name__ == "__main__":
    batch = sys.argv[1]
    results = BATCHES[batch]()
    (HERE/f"results_{batch}.json").write_text(json.dumps(results, indent=1))
    print(json.dumps(results, indent=1))
    print("ledger", len(ledger_load()), "/", CAP)
