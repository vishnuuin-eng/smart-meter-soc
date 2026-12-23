#!/usr/bin/env python3
"""SM-RECOVERY-011 analog: chopper nb bias tracking (vref-buffered nb) + PGA servo sign fix.
Fresh shared cap 24 ngspice total (autonomous mandate, recorded in ledger.json;
all invocations incl invalid/retries count). Base: smrecovery009 decks/method,
mission008 typ27_D integrator deck, GF180 PDK. No push, no reserved gates."""
import json, math, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent          # smrecovery011/analog
METER = HERE.parents[2]
SRC = METER/"recovery/mission008/smart_auth/decks/typ27_D.spice"
CAP = 24
LEDGER = HERE/"ledger.json"
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
_src = SRC.read_text()
SUBCKTS = _src[_src.index(".subckt bias_x"):_src.index("Vdd vdd 0")]

def ledger_load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else []
def ledger_add(name, rc, wall, kind):
    led = ledger_load()
    led.append(dict(n=len(led)+1, name=name, kind=kind, rc=rc, wall_s=round(wall,1)))
    LEDGER.write_text(json.dumps(led, indent=1)); return len(led)

def run_ngspice(name, deck_text, kind):
    assert len(ledger_load()) < CAP, f"CAP {CAP} reached, refusing {name}"
    deck = HERE/"decks"/f"{name}.spice"; deck.write_text(deck_text)
    t0 = time.time()
    try:
        r = subprocess.run(["ngspice","-b",str(deck)], capture_output=True, text=True, timeout=900)
        rc, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = -99, (e.stdout or b"").decode(errors="ignore") + "\nTIMEOUT"
    wall = time.time()-t0
    n = ledger_add(name, rc, wall, kind)
    (HERE/"logs"/f"{name}.log").write_text(out[-8000:])
    print(f"[{n}/{CAP}] {name} rc={rc} {wall:.1f}s", flush=True)
    return rc, out

def parse_raw(path):
    txt = Path(path).read_text(); head, vals = txt.split("Values:",1)
    nv = int([l for l in head.splitlines() if l.startswith("No. Variables")][0].split(":")[1])
    names, inv = [], False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv=True; continue
        if inv:
            p=l.split()
            if len(p)>=2 and p[0].isdigit(): names.append(p[1])
    data = np.fromstring(vals.replace(",", " "), sep=" ")
    if "complex" in head.split("Flags:")[1].splitlines()[0]:
        raw = data.reshape(-1, 1+2*nv)[:,1:]
        arr = raw[:,0::2] + 1j*raw[:,1::2]
    else:
        arr = data.reshape(-1, nv+1)[:,1:]
    return names, arr

# ---------------- chopper integrator variants ----------------
# Nominal branch currents (ratio from m): tail 96u (mtail m8 vs ref m1 @12u),
# input 48u/side, fold 66u/side (mnf m11 vs diode m2 @12u), cascode/mirror 18u/side.
# Selective boosts scale m (par=m) inside ota_chop only; bias refs/bias_x unchanged
# unless stated, so bias_x power and nb_cascn generation are untouched.
def mscale(dev, m_new):
    # dev line e.g. Xmtail nt pb_tail vdd vdd pfet_03v3 w=10u l=2u m=8 par=8
    return (rf"({dev} \S+ \S+ \S+ \S+ \S+ w=[\d.]+u l=[\d.]+u) m=\d+ par=\d+",
            rf"\g<1> m={m_new} par={m_new}")

VARIANTS = {
 # input-tail boost 2x: tail+input m x2, fold m11->19 keeps cascode branch ~18u
 "in2":   [mscale("Xmtail",16), mscale("Xmp1",26), mscale("Xmp2",26),
           mscale("Xmnf1",19), mscale("Xmnf2",19)],
 # input-tail boost 1.5x: tail m12, input m19.5->20 (approx, disclosed), fold m15 (90u=72+18)
 "in15":  [mscale("Xmtail",12), mscale("Xmp1",20), mscale("Xmp2",20),
           mscale("Xmnf1",15), mscale("Xmnf2",15)],
 # output-branch boost 2x: fold m14 (84=48+36), n-cascode x2, p-mirror/cascode x2
 "out2":  [mscale("Xmnf1",14), mscale("Xmnf2",14), mscale("Xmnc1",8), mscale("Xmnc2",8),
           mscale("Xmpref",6), mscale("Xmpout",6), mscale("Xmpc1",24), mscale("Xmpc2",24)],
 # output-branch boost 1.5x: fold m12.5->13 (78=48+30, 1.67x cascode), rest x1.5
 "out15": [mscale("Xmnf1",13), mscale("Xmnf2",13), mscale("Xmnc1",6), mscale("Xmnc2",6),
           mscale("Xmpref",5), mscale("Xmpout",5), mscale("Xmpc1",18), mscale("Xmpc2",18)],
 # mirror-only gm boost (currents unchanged): p mirror+cascode m x2
 "mir2":  [mscale("Xmpref",6), mscale("Xmpout",6), mscale("Xmpc1",24), mscale("Xmpc2",24)],
 # n-cascode-only gm boost (currents unchanged)
 "ncasc2":[mscale("Xmnc1",8), mscale("Xmnc2",8)],
 # fold-only: mnf m11->16 (96u/side, cascode branch forced ~48u, no mirror scaling)
 "fold16":[mscale("Xmnf1",16), mscale("Xmnf2",16)],
 # combo in15+out15 (fold m17: 102=72+30)
 "in15out15":[mscale("Xmtail",12), mscale("Xmp1",20), mscale("Xmp2",20),
           mscale("Xmnf1",17), mscale("Xmnf2",17), mscale("Xmnc1",6), mscale("Xmnc2",6),
           mscale("Xmpref",5), mscale("Xmpout",5), mscale("Xmpc1",18), mscale("Xmpc2",18)],
 # combo in2+out2 (fold m22: 132=96+36)
 "in2out2":[mscale("Xmtail",16), mscale("Xmp1",26), mscale("Xmp2",26),
           mscale("Xmnf1",22), mscale("Xmnf2",22), mscale("Xmnc1",8), mscale("Xmnc2",8),
           mscale("Xmpref",6), mscale("Xmpout",6), mscale("Xmpc1",24), mscale("Xmpc2",24)],
 # global bias reference (009 method) for corner completion
 "bias2x":[(r"Ipb pb_tail 0 12u","Ipb pb_tail 0 24u"),(r"Inb 0 pb_fold 12u","Inb 0 pb_fold 24u")],
 "bias4x":[(r"Ipb pb_tail 0 12u","Ipb pb_tail 0 48u"),(r"Inb 0 pb_fold 12u","Inb 0 pb_fold 48u")],
 # negative control: global bias 0.5x, expect worse than base +664.5uV tt
 "neg05": [(r"Ipb pb_tail 0 12u","Ipb pb_tail 0 6u"),(r"Inb 0 pb_fold 12u","Inb 0 pb_fold 6u")],
 # --- current-only boosts (device sizes fixed, separate bias refs; 010 batch1
 # showed W-scaling fails: I/C at chopped nodes unchanged, cap up) ---
 # inI2: tail ref 24u (input 96u/side), fold ref 20.73u (114u/side), cascode 18u, nb orig
 "inI2": [(r"Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop",
   "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b ota_chop\n"
   "Ipb_t pb_tail_in 0 24u\nXmbpr2 pb_tail_in pb_tail_in vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
   "Inb_f 0 pb_fold_in 20.73u\nXmbnr2 pb_fold_in pb_fold_in 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2")],
 # inI15: tail ref 18u (input 72u/side), fold ref 16.36u (90u/side), cascode 18u
 "inI15": [(r"Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop",
   "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b ota_chop\n"
   "Ipb_t pb_tail_in 0 18u\nXmbpr2 pb_tail_in pb_tail_in vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
   "Inb_f 0 pb_fold_in 16.36u\nXmbnr2 pb_fold_in pb_fold_in 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2")],
 # outI2: fold ref 15.27u (84u/side), cascode/mirror 36u, input/tail/nb orig
 "outI2": [(r"Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop",
   "Xota vcm n1 out vdd 0 pb_tail pb_fold_out nb_cascn chop chop_b ota_chop\n"
   "Inb_o 0 pb_fold_out 15.27u\nXmbnr2 pb_fold_out pb_fold_out 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2")],
 # outI15: fold ref 13.64u (75u/side), cascode/mirror 27u
 "outI15": [(r"Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop",
   "Xota vcm n1 out vdd 0 pb_tail pb_fold_out nb_cascn chop chop_b ota_chop\n"
   "Inb_o 0 pb_fold_out 13.64u\nXmbnr2 pb_fold_out pb_fold_out 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2")],
 # foldI96: fold ref 17.45u (96u/side), cascode/mirror forced 48u, input orig
 "foldI96": [(r"Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop",
   "Xota vcm n1 out vdd 0 pb_tail pb_fold_f nb_cascn chop chop_b ota_chop\n"
   "Inb_f 0 pb_fold_f 17.45u\nXmbnr2 pb_fold_f pb_fold_f 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2")],
 # nb139: base currents, nb_cascn stiff at bias4x level 1.39V (voltage lever, ~0 power)
 "nb139": [(r"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x",
   "Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x\nVnb nb_cascn 0 1.39")],
 # inI2outI2: branch currents = global bias2x, but nb/bias_x at base (discriminator)
 "inI2outI2": [(r"Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop",
   "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_c nb_cascn chop chop_b ota_chop\n"
   "Ipb_t pb_tail_in 0 24u\nXmbpr2 pb_tail_in pb_tail_in vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
   "Inb_c 0 pb_fold_c 24u\nXmbnr2 pb_fold_c pb_fold_c 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2")],
 # inI15outI2: input 72, fold 108 (ref 19.64u), cascode 36
 "inI15outI2": [(r"Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop",
   "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_c nb_cascn chop chop_b ota_chop\n"
   "Ipb_t pb_tail_in 0 18u\nXmbpr2 pb_tail_in pb_tail_in vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
   "Inb_c 0 pb_fold_c 19.64u\nXmbnr2 pb_fold_c pb_fold_c 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2")],
}

# nb-source boost combos (used sims 15,18; added post-hoc for reproducibility, decks are record)
VARIANTS["inI2srcnb2"]=VARIANTS["inI2"]+[(r"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w=2.5u",
 "Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w=5u")]
VARIANTS["inI2srcnb4"]=VARIANTS["inI2"]+[(r"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w=2.5u",
 "Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w=10u")]

# --- 011 nb tracking variants ---
# stiffnb: inI2 + ideal nb=1.216V (bandgap vref value; diagnostic for buffer design)
VARIANTS["inI2stiff1216"]=VARIANTS["inI2"]+[(r"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x",
  "Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x\nVnb nb_cascn 0 1.216")]
VARIANTS["inI15stiff1216"]=VARIANTS["inI15"]+[(r"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x",
  "Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x\nVnb nb_cascn 0 1.216")]
# buffernb: realizable - vref 1.216 (ideal bandgap source, disclosed) + OTA follower
# (ota_static = ota_chop with chop switches replaced by 100ohm, 1/8 bias via own bias_x)
# + Cnb decoupling. Main bias_x nb stack disconnected (nb_dummy).
def _buf(cnb):
    return [(r"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x",
     "Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x\n"
     "Vref vref 0 1.216\nIpb_b pb_tail_b 0 1.5u\nInb_b 0 pb_fold_b 1.5u\n"
     "Xbg_b vdd 0 pb_tail_b pb_fold_b nb_cascn_b pb_cascp_b bias_x\n"
     "Xbuf vref nb_cascn nb_cascn vdd 0 pb_tail_b pb_fold_b nb_cascn_b chop chop_b ota_static\n"
     f"Cnb nb_cascn 0 {cnb}")]
VARIANTS["inI2buf2p"]=VARIANTS["inI2"]+_buf("2p")
VARIANTS["inI2buf10p"]=VARIANTS["inI2"]+_buf("10p")
VARIANTS["inI15buf2p"]=VARIANTS["inI15"]+_buf("2p")
VARIANTS["inI15buf10p"]=VARIANTS["inI15"]+_buf("10p")
# ota_static subckt injected after ota_chop ends (chop decks only; harmless elsewhere)
OTA_STATIC = None  # built below after STATIC_SUBCKTS

def _refrc(r,cnb):
    return [(r"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x",
     "Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x\n"
     f"Vref vref 0 1.216\nRref vref nb_cascn {r}\nCnb nb_cascn 0 {cnb}")]
VARIANTS["inI2ref1k10p"]=VARIANTS["inI2"]+_refrc("1k","10p")
VARIANTS["inI2ref100_10p"]=VARIANTS["inI2"]+_refrc("100","10p")
VARIANTS["inI2ref1k2p"]=VARIANTS["inI2"]+_refrc("1k","2p")
VARIANTS["inI15ref1k10p"]=VARIANTS["inI15"]+_refrc("1k","10p")

def _refrc_v(v,r,cnb):
    return [(r"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x",
     "Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x\n"
     f"Vref vref 0 {v}\nRref vref nb_cascn {r}\nCnb nb_cascn 0 {cnb}")]
VARIANTS["inI2ref110"]=VARIANTS["inI2"]+_refrc_v("1.10","1k","10p")
VARIANTS["inI2ref115"]=VARIANTS["inI2"]+_refrc_v("1.15","1k","10p")
VARIANTS["inI15ref110"]=VARIANTS["inI15"]+_refrc_v("1.10","1k","10p")

def _diode_nb(r,cnb="10p"):
    return [(r"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x",
     "Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x\n"
     "Xsrcnb nb_cascn pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
     f"Rnb nb_cascn nx {r}\n"
     "Xdnb nx nx 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2\n"
     f"Cnb nb_cascn 0 {cnb}")]
VARIANTS["inI2dnb21k"]=VARIANTS["inI2"]+_diode_nb("21k")
VARIANTS["inI2dnb16k"]=VARIANTS["inI2"]+_diode_nb("16k")
VARIANTS["inI2dnb26k"]=VARIANTS["inI2"]+_diode_nb("26k")

CORNERS = {  # as mission008 decks: chop PWL amplitude stays 3.3V (ideal switches)
 "tt27":  ("typical",27,3.3), "ff125": ("ff",125,3.6), "ss125": ("ss",125,3.0),
 "ffm40": ("ff",-40,3.6), "ssm40": ("ss",-40,3.0),
}

def chop_extract(raw):
    names, arr = parse_raw(raw); idx={n:i for i,n in enumerate(names)}; t=arr[:,0]
    at=lambda node,ts: float(np.interp(ts,t,arr[:,idx[node]]))
    T_NS=1220.7031; T=T_NS*1e-9
    vs=[at("v(out)",n*T+1140e-9) for n in range(12)]
    dx=[(x-0.2*math.copysign(1,x))*1e6 for x in np.diff(vs)[3:]]
    pair=[(dx[i]+dx[i+1])/2 for i in range(0,8,2)]
    asym=[(at("v(xota.nd1c)",(T_NS-38+k*T_NS)*1e-9-5e-9)
           -at("v(xota.nd2c)",(T_NS-38+k*T_NS)*1e-9-5e-9))*1e3 for k in range(2,6)]
    m=(t>4*T)&(t<11*T); nb=arr[m,idx["v(nb_cascn)"]]
    res=dict(pair_avg_uv=[round(x,2) for x in pair],
        pair_mean_uv=round(sum(pair)/len(pair),2),
        gate500_pass=bool(abs(sum(pair)/len(pair))<=500),
        ripple_pk_mv=round(max(abs(dx[i]-pair[i//2]) for i in range(8))/1000.0,4),
        asym_mean_mV=round(sum(asym)/len(asym),4),
        nb_mean_V=round(float(nb.mean()),4),
        nb_pkpk_mV=round(float((nb.max()-nb.min())*1000),1),
        out_samples_V=[round(x,6) for x in vs])
    if "i(vdd)" in idx:
        iv=arr[m,idx["i(vdd)"]]
        res["idd_tran_mean_uA"]=round(float(-iv.mean()*1e6),2)
    return res

def chop_variant(name, variant, corner_key):
    corner,temp,vdd = CORNERS[corner_key]
    body=_src.replace("typ27_D", name)
    _static = STATIC_SUBCKTS[STATIC_SUBCKTS.index(".subckt ota_chop"):]
    _static = _static.replace(".subckt ota_chop",".subckt ota_static").replace(".ends ota_chop",".ends ota_static")
    body=body.replace(".ends ota_chop",".ends ota_chop\n"+_static,1)
    body=re.sub(r"\.lib (\S+) typical", rf".lib \1 {corner}", body)
    body=re.sub(r"\.options temp=27", f".options temp={temp}", body)
    body=re.sub(r"Vdd vdd 0 [\d.]+", f"Vdd vdd 0 {vdd}", body)
    for pat,repl in VARIANTS[variant]:
        body2=re.sub(pat,repl,body)
        assert body2!=body, f"mod no-op {pat} in {name}"
        body=body2
    body=re.sub(r"write \S+\.raw v\(out\)",
                f"write {HERE}/decks/{name}.raw i(vdd) v(out)", body)
    rc,out=run_ngspice(name, body, "chop")
    res=dict(name=name,variant=variant,corner=corner_key,temp_C=temp,vdd_V=vdd,rc=rc)
    mm=re.findall(r"(i\(vdd\)|v\(out\)|v\(nb_cascn\)|v\(pb_fold\)|v\(pb_tail\))\s*=\s*([-0-9.e+]+)", out)
    res["op"]={k:float(v) for k,v in mm}
    if "i(vdd)" in res["op"]:
        res["idd_op_uA"]=round(-res["op"]["i(vdd)"]*1e6,2)
        res["power_op_mW"]=round(-res["op"]["i(vdd)"]*vdd*1e3,4)
    try:
        res.update(chop_extract(HERE/"decks"/f"{name}.raw"))
        if "idd_tran_mean_uA" in res:
            res["power_tran_mW"]=round(res["idd_tran_mean_uA"]*vdd/1000,4)
    except Exception as e:
        res["parse_error"]=repr(e)
    p=HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    return res

# ---------------- PGA feedback variants ----------------
STATIC_SUBCKTS = re.sub(r"Swi1 inp g1 chop 0 swchop\nSwi2 inn g1 chop_b 0 swchop\nSwi3 inn g2 chop 0 swchop\nSwi4 inp g2 chop_b 0 swchop\n",
    "Rwi1 inp g1 100\nRwi3 inn g2 100\n", SUBCKTS)
STATIC_SUBCKTS = re.sub(r"Swa1 nd1a nd1c chop 0 swchop\nSwa2 nd1a nd2c chop_b 0 swchop\nSwa3 nd2a nd2c chop 0 swchop\nSwa4 nd2a nd1c chop_b 0 swchop\nSwb1 nd1b nd1c chop 0 swchop\nSwb2 nd1b nd2c chop_b 0 swchop\nSwb3 nd2b nd2c chop 0 swchop\nSwb4 nd2b nd1c chop_b 0 swchop\n",
    "Rwa1 nd1a nd1c 100\nRwa3 nd2a nd2c 100\nRwb1 nd1b nd1c 100\nRwb3 nd2b nd2c 100\n", STATIC_SUBCKTS)
assert "swchop" not in STATIC_SUBCKTS.split("ota_chop")[1].split(".ends")[0].replace(
    ".model swchop sw(vt=0.5 vh=0.05 ron=100 roff=1e10)","")

# servo: Cf 0.75p + Cservo 0.25p (sv AC gnd at signal f) = 1p total, gain 8.
# Servo OTA = same ota_chop at 1/8 bias (separate bias_x), Rin 100Meg, Cint 100p
# => loop crossover ~5.3Hz analytic. Reset: Cf 1p + switch across Cf.
SERVO_NET = """
Cs vin n1 8p
Cf out n1 0.75p
Csv sv n1 0.25p
Cl out 0 22p
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
Ipb2 pb_tail2 0 1.5u
Inb2 0 pb_fold2 1.5u
Xbg2 vdd 0 pb_tail2 pb_fold2 nb_cascn2 pb_cascp2 bias_x
Rsv out ns 100meg
Cint sv ns 100p
Xsv ns vcm sv vdd 0 pb_tail2 pb_fold2 nb_cascn2 chop chop_b ota_chop
"""
NORF_NET = """
Cs vin n1 8p
Cf out n1 1p
Cl out 0 22p
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
"""

def pga_header(name, corner, temp, vdd, static=False):
    return (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + (STATIC_SUBCKTS if static else SUBCKTS) +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\nVcm vcm 0 1.65\n")

def pga_acnoise(name, corner_key, net, mode):
    corner,temp,vdd = CORNERS[corner_key]
    deck = pga_header(name,corner,temp,vdd,static=True) + f"""
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vin vin 0 1.65 ac 1
{net}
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
    rc,out = run_ngspice(name, deck, "pga_acnoise")
    res=dict(name=name,mode=mode,corner=corner_key,temp_C=temp,vdd_V=vdd,rc=rc)
    mm=re.findall(r"(i\(vdd\)|v\(out\)|v\(n1\)|v\(nb_cascn\))\s*=\s*([-0-9.e+]+)", out)
    res["op"]={k:float(v) for k,v in mm}
    if "i(vdd)" in res["op"]:
        res["idd_op_uA"]=round(-res["op"]["i(vdd)"]*1e6,2)
        res["power_op_mW"]=round(-res["op"]["i(vdd)"]*vdd*1e3,4)
    try:
        names,arr=parse_raw(HERE/"decks"/f"{name}_ac.raw")
        f=np.real(arr[:,0]); gain=np.abs(arr[:,1])
        at=lambda fq: float(np.interp(np.log10(fq),np.log10(f),gain))
        res["gain"]={str(q):round(at(q),4) for q in (1,5,10,40,50,500,5000,102400)}
        g50=at(50); idx=np.where((f>50)&(gain<g50/math.sqrt(2)))[0]
        res["bw_3db_Hz"]=round(float(f[idx[0]])) if len(idx) else None
        res["gain_peaking_max"]=round(float(gain[f>500].max()),4)
        enbw=float(np.trapz(gain**2,f)/g50**2); res["gain_enbw_Hz"]=round(enbw)
        names,arr=parse_raw(HERE/"decks"/f"{name}_noise.raw")
        f=np.real(arr[:,names.index("frequency")])
        ino=np.real(arr[:,names.index("inoise_spectrum")])
        psd=lambda fq: float(np.interp(np.log10(fq),np.log10(f),ino))
        res["inoise_nV_rtHz"]={str(q):round(psd(q)*1e9,2) for q in (10,40,50,100,500,102400)}
        integ=lambda f1,f2: float(np.sqrt(np.trapz(ino[(f>=f1)&(f<=f2)]**2,f[(f>=f1)&(f<=f2)])))
        res["stationary_inoise_uV"]={"40_500Hz":round(integ(40,500)*1e6,4),
                                     "10_500Hz":round(integ(10,500)*1e6,4)}
        # 009 chopped estimate method, unchanged: PSD(fchop)*sqrt(500) + alias
        chop_est=psd(102400)*math.sqrt(500)*1e6
        alias=math.sqrt(psd(102400)**2*enbw/819.2)*1e6
        res["chopped_est_uV"]=round(chop_est,4); res["alias_est_uV"]=round(alias,4)
        res["pga_nd_est_uV"]=round(math.hypot(chop_est,alias),4)
        res["total_nd_est_uV"]=round(math.hypot(res["pga_nd_est_uV"],3.25/g50),4)
        res["sndr20_est_dB"]=round(20*math.log10(20/math.sqrt(2)*1000/res["total_nd_est_uV"]),2)
    except Exception as e:
        res["parse_error"]=repr(e)
    for suf in ("_ac.raw","_noise.raw"):
        p=HERE/"decks"/f"{name}{suf}"
        if p.exists(): p.unlink()
    return res

def chop_pwl(vdd, tstop_us):
    pts,ptsb=[],[]; T=9.765625; k=0
    while k*T < tstop_us:
        t0=k*T
        pts += [(t0,vdd),(t0+T/2-0.02,vdd),(t0+T/2,0),(t0+T-0.04,0),(t0+T-0.02,0)]
        ptsb+= [(t0,0),(t0+T/2-0.02,0),(t0+T/2,0),(t0+T/2+0.02,vdd),(t0+T-0.04,vdd),(t0+T-0.02,0)]
        k+=1
    pwl=lambda p:"PWL("+" ".join(f"{t:.4f}u {v}" for t,v in p)+")"
    return f"Vchop chop 0 {pwl(pts)}\nVchopb chop_b 0 {pwl(ptsb)}\n"

def pga_tran(name, corner_key, net, mode, extra="", vin_pwl="PWL(0 1.65 19.9u 1.65 20u 1.67 60u 1.67)",
             tstop="60u", step="2n", ic=""):
    corner,temp,vdd = CORNERS[corner_key]
    deck = pga_header(name,corner,temp,vdd) + chop_pwl(vdd,60) + f"""
Vin vin 0 {vin_pwl}
{net}
{extra}
{ic}
.tran {step} {tstop} 0 {step}
.control
run
set filetype=ascii
write {HERE}/decks/{name}.raw v(out) v(n1) v(vin) i(vdd)
.endc
.end
"""
    rc,out = run_ngspice(name, deck, "pga_tran")
    res=dict(name=name,mode=mode,corner=corner_key,temp_C=temp,vdd_V=vdd,rc=rc)
    try:
        names,arr=parse_raw(HERE/"decks"/f"{name}.raw")
        t,vo,vn1,vin,ivdd=[arr[:,i] for i in range(5)]
        seg=lambda a,b: vo[(t>=a)&(t<=b)]
        pre,post=seg(10e-6,19.9e-6),seg(50e-6,59.9e-6)
        res["out_pre_mean_V"]=round(float(pre.mean()),6)
        res["out_pre_pp_mV"]=round(float((pre.max()-pre.min())*1e3),3)
        res["out_post_mean_V"]=round(float(post.mean()),6)
        res["out_post_pp_mV"]=round(float((post.max()-post.min())*1e3),3)
        res["offset_inref_uV_pre"]=round((float(pre.mean())-1.65)/8*1e6,1)
        res["step_gain_window"]=round(abs(float(post.mean()-pre.mean()))/0.020,3)
        # droop: linear fit of cycle-mean-ish samples post-step (decimate 9.765625u period means)
        means=[]
        for k in range(3,6):
            s=seg(k*9.765625e-6,(k+1)*9.765625e-6)
            if len(s): means.append(float(s.mean()))
        res["post_cycle_means_V"]=[round(x,6) for x in means]
        res["idd_mean_uA"]=round(float(-ivdd.mean()*1e6),2)
        res["power_mW"]=round(float(-ivdd.mean()*vdd*1e3),4)
        res["out_min_V"]=round(float(vo.min()),4); res["out_max_V"]=round(float(vo.max()),4)
    except Exception as e:
        res["parse_error"]=repr(e)
    p=HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    return res


DIGSERVO_NET = """
Cs vin n1 8p
Cf out n1 0.75p
Csv sv n1 0.25p
Cl out 0 22p
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
Vsv sv 0 1.65
"""

RESET_NET = NORF_NET + """
.model swrst sw(vt=0.5 vh=0.05 ron=100 roff=1e12)
Srst out n1 rst 0 swrst
"""

BATCHES = {
 "chop_tt": lambda: list(ThreadPoolExecutor(3).map(lambda a: chop_variant(*a), [
    ("chop_tt_in2","in2","tt27"),("chop_tt_out2","out2","tt27"),
    ("chop_tt_mir2","mir2","tt27"),("chop_tt_ncasc2","ncasc2","tt27"),
    ("chop_tt_fold16","fold16","tt27"),("chop_tt_neg05","neg05","tt27")])),
}

if __name__=="__main__":
    batch=sys.argv[1]
    if batch=="chop_one":
        results=[chop_variant(sys.argv[2],sys.argv[3],sys.argv[4])]
        out=HERE/f"results_{sys.argv[2]}.json"
    elif batch=="pga_ac":
        net={"servo":SERVO_NET,"norf":NORF_NET,
             "servoLdc":SERVO_NET+"\nLdc out n1 1e6\n","digservoLdc":DIGSERVO_NET+"\nLdc out n1 1e6\n","digservoRf":DIGSERVO_NET+"\nRf out n1 1e13\n",
             "rf":NORF_NET+"\nRf out n1 100g\n"}[sys.argv[4]]
        results=[pga_acnoise(sys.argv[2],sys.argv[3],net,sys.argv[4])]
        out=HERE/f"results_{sys.argv[2]}.json"
    elif batch=="pga_tran_gen":
        # argv: name corner netkind extra_kind
        name,corner,netkind,extra_kind=sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5]
        net={"servo":SERVO_NET,"digservo":DIGSERVO_NET,"reset":RESET_NET,"rf":NORF_NET+"\nRf out n1 100g\n"}[netkind]
        extra=""
        if extra_kind=="rst": extra="Vrst rst 0 PWL(0 3.3 1.9u 3.3 2u 0 60u 0)"
        elif extra_kind=="leak1p": extra="Ileak 0 n1 1p"
        elif extra_kind=="leak10p": extra="Ileak 0 n1 10p"
        results=[pga_tran(name,corner,net,netkind+"_"+extra_kind,extra=extra)]
        out=HERE/f"results_{name}.json"
    elif batch=="pga_tran_servo":
        results=[pga_tran("pga_servo_tt_tran","tt27",SERVO_NET,"servo_chop_step")]
        out=HERE/"results_pga_servo_tt_tran.json"
    elif batch=="pga_tran_reset":
        results=[pga_tran("pga_reset_tt_tran","tt27",RESET_NET,"reset_chop_step",
            extra="Vrst rst 0 PWL(0 3.3 1.9u 3.3 2u 0 60u 0)")]
        out=HERE/"results_pga_reset_tt_tran.json"
    else:
        results=BATCHES[batch](); out=HERE/f"results_{batch}.json"
    out.write_text(json.dumps(results,indent=1))
    print(json.dumps(results,indent=1))
    print("ledger",len(ledger_load()),"/",CAP)
