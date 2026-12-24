"""Mission037A FC-mid precision gates.
Integrated deck: FC-mid core (mission036 3_fc_mid: tail6 in10 fold8/L6 ncasc3
pmir4 pcas16/L3, Wunit10, Ipb12u Ipb2 6u Inb10.5u, CM1.65 Cl3p, VDD tt3.3
ss3.0 ff3.6) + core125 ota_chop input TG switches (w2/l0.5), branch NMOS
switches (w3/l0.5, gate 1.6V), diode-stack clamps (w10/l0.5 x2) verbatim
topology from mission034 A deck + Mission025 trim DAC (verbatim subckts) +
gen034c trim bias (Rset scale ff1.219482 ss0.8125 tt0.975342 from mission034
27C OP, per-die Rset trim modelled) + trim_ref_shared. Vref=1.216 ideal
(labelled, bandgap not in loop). OTA bias currents ideal sources + 036 diode
mirrors (labelled; no real OTA bias generator yet).
D method = mission033/034 verbatim (SC Cs/Cd2p Cf4p Cl3p, Vin +-0.4V,
chop 409.6kHz, D_of sampling). Trim code formula: LSB and hot->cold span
MEASURED on nominal FC-mid first (code0 ff105/ffm40/ss105/ssm40 + code+8
ff105), then code=clip(round((target-D_hot_code0)/LSB),-31,31),
target=-span_nominal/2 (span=D_cold-D_hot nominal, ff span for MC seeds,
ss span for ss nominal). Frozen before MC. Gate |mean|+3sd<=500uV and
max|D|<=500uV (unchanged). MC seeds101-111 ff105 code0 -> trimmed ff105/ffm40,
mismatch on all devices incl trim/gen (Rset scale fixed ff).
Adopted gates where owner spec silent (labelled ADOPTED, not owner spec):
PSRR_cl>=60dB 10-500Hz, CMRR>=60dB DC/500Hz, slew SR>=1V/us + 1% settle
<=534ns on 0.8V follower step, startup settle/no-latch, excursion <=VDD+0.3.
036 gates: gain>=60/80dB, PM>=28/35deg, UGB>=5/8MHz hard/preferred.
Noise: measured .noise PSD fnoicor=1 + measured A(f), mission034 folding
COMPUTED estimate, both OTA-ref and SC-pin-ref (x4) SNDR vs 85dB.
Resumable cache: existing raw/log skipped. No zip/push (parent).
"""
import pathlib, re, json, shutil, os, statistics, bisect, subprocess, concurrent.futures, time, math, sys
import numpy as np

B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M = B / "mission040_schematic"
for d in ("decks", "logs", "raw"):
    (M / d).mkdir(parents=True, exist_ok=True)
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
CORN = {  # lib, reslib, temp, vdd
 "ff105": ("ff", "res_ff", 105, 3.6), "ffm40": ("ff", "res_ff", -40, 3.6),
 "ss105": ("ss", "res_ss", 105, 3.0), "ssm40": ("ss", "res_ss", -40, 3.0),
 "tt27": ("typical", "res_typical", 27, 3.3), "tt105": ("typical", "res_typical", 105, 3.3),
 "ss27": ("ss", "res_ss", 27, 3.0), "ff27": ("ff", "res_ff", 27, 3.6), "ttm40": ("typical", "res_typical", -40, 3.3)}
RSET_SCALE = {"ff": 1.219482421875, "ss": 0.8125, "tt": 0.975341796875}
SEEDS = list(range(101, 112))

A_DECK = (B / "mission034_trim_bias/decks/A_nom_code0_tt27.spice").read_text()
def extract(txt, start, end):
    return txt[txt.index(start):txt.index(end) + len(end)]
TRIM_REF = extract(A_DECK, ".subckt trim_ref_shared", ".ends trim_ref_shared")
TRIM_DAC = extract(A_DECK, ".subckt trim_dac_ota", ".ends trim_dac_ota")
GEN_RAW = (B / "mission034_trim_bias/trim_bias_gen034c.spice").read_text()
GEN = extract(GEN_RAW, ".subckt trim_bias_gen034c", ".ends trim_bias_gen034c")
def gen_sub(corner):
    scale = RSET_SCALE[corner[:2]]
    g, n = re.subn(r"r_length=6785\.7u", f"r_length={6785.7*scale:.1f}u", GEN)
    assert n == 1
    return g
def pwl_of(name):
    m = re.search(rf"^{name} \S+ 0 (PWL\(.*\))$", A_DECK, flags=re.M)
    assert m, name
    return m.group(1)
CHOP_PWL = {n: pwl_of(n) for n in ("Vchop", "Vchopb", "Vchbr", "Vchbrb", "Vin")}

PARAMS=dict(tail_m=16,tail_l=1.0,in_m=8,diode_m=2,diode_l=1.0,ipb_u=9.0,inb_u=10.5,cm=1.65)  # Mission040 final: tail16/L1 in8, CM1.65 frozen
def ota_sub():
 P=PARAMS
 return f""".subckt ota_fcmid_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c
* FC-mid core mission036 (Wunit10): tail6 in10 fold8/L6 ncasc3/L4 pmir4 pcas16/L3
Xmtail nt pb_tail vdd vdd pfet_03v3 w=10u l={P["tail_l"]}u m={P["tail_m"]} par={P["tail_m"]}
Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=2u m={P["in_m"]} par={P["in_m"]}
Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=2u m={P["in_m"]} par={P["in_m"]}
Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=10u l=6u m=8 par=8
Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=10u l=6u m=8 par=8
Xmnc1 na nb_cascn nd1c nd1c nfet_03v3 w=10u l=4u m=3 par=3
Xmnc2 out nb_cascn nd2c nd2c nfet_03v3 w=10u l=4u m=3 par=3
Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m=4 par=4
Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m=4 par=4
Xmpc1 na na nb nb pfet_03v3 w=10u l=3u m=16 par=16
Xmpc2 out na no no pfet_03v3 w=10u l=3u m=16 par=16
* chop switches/clamps verbatim topology/sizes from core125 ota_chop (mission034 A)
Xswi1n inp chop g1 vss nfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi1p inp chop_b g1 vdd pfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi2n inn chop_b g1 vss nfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi2p inn chop g1 vdd pfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi3n inn chop g2 vss nfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi3p inn chop_b g2 vdd pfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi4n inp chop_b g2 vss nfet_03v3 w=2.0u l=0.5u m=1 par=1
Xswi4p inp chop g2 vdd pfet_03v3 w=2.0u l=0.5u m=1 par=1
Rnf1 nd1a nd1b 0.01
Rnf2 nd2a nd2b 0.01
Xswm1n nd1a chbr nd1c vss nfet_03v3 w=3.0u l=0.5u m=1 par=1
Xswm2n nd1a chbr_b nd2c vss nfet_03v3 w=3.0u l=0.5u m=1 par=1
Xswm3n nd2a chbr nd2c vss nfet_03v3 w=3.0u l=0.5u m=1 par=1
Xswm4n nd2a chbr_b nd1c vss nfet_03v3 w=3.0u l=0.5u m=1 par=1
Xcla0 nd1a nd1a cla0 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xcla1 cla0 cla0 vss vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xclb0 nd2a nd2a clb0 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xclb1 clb0 clb0 vss vss nfet_03v3 w=10u l=0.5u m=1 par=1
.ends ota_fcmid_chop"""

def code_sources(code, vl):
    L = [f"VclampL clampL 0 {0 if code > 0 else vl}",
         f"VclampR clampR 0 {0 if code < 0 else vl}",
         "VclampD clampD 0 0", f"Vdis_trim_b dis_trim_b 0 {vl}"]
    for i in range(31):
        L.append(f"VselL{i} selL{i} 0 {vl if i < code else 0}")
        L.append(f"VselR{i} selR{i} 0 {vl if i < -code else 0}")
        L.append(f"VselD{i} selD{i} 0 {0 if i < abs(code) else vl}")
    return "\n".join(L)

def header(name, corner, seed=None, fnoicor=False):
    lib, reslib, temp, vdd = CORN[corner]
    s = f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {lib}
.lib {PDK}/sm141064.ngspice {reslib}
"""
    if fnoicor:
        s += ".param fnoicor=1\n"
    if seed is not None:
        s += f".param sw_stat_mismatch=1\n.param sw_stat_global=0\n.options seed={seed}\n"
    s += f".options temp={temp}\n{ota_sub()}\n{TRIM_REF}\n{TRIM_DAC}\n{gen_sub(corner)}\n"
    return s

def bias_and_trim(corner, code, vdd_src=None, dis_src=None, bias_ramp=False):
    """036 bias diodes+ideal currents, gen034c+trim. vdd_src overrides Vdd line."""
    lib, reslib, temp, vdd = CORN[corner]
    if bias_ramp:  # startup only: ideal currents scaled by vdd ramp (labelled model)
        bias = f"""Bpb pb_tail 0 I={PARAMS["ipb_u"]}u*min(max(v(vdd)/{vdd},0),1)
Bpb2 pb_bias 0 I=6.0u*min(max(v(vdd)/{vdd},0),1)
Bnb 0 pb_fold I={PARAMS["inb_u"]}u*min(max(v(vdd)/{vdd},0),1)"""
    else:
        bias = f"Ipb pb_tail 0 {PARAMS['ipb_u']}u\nIpb2 pb_bias 0 6.0u\nInb 0 pb_fold {PARAMS['inb_u']}u"
    s = f"""{vdd_src or f'Vdd vdd 0 {vdd}'}
Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l={PARAMS["diode_l"]}u m={PARAMS["diode_m"]} par={PARAMS["diode_m"]}
Xmbbias pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xmbnr pb_fold pb_fold 0 0 nfet_03v3 w=10u l=6u m=2 par=2
Xsrcnb nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1
Rnb nb_cascn nxb 90k
Cnb nb_cascn 0 10p
{bias}
Vref_bg vref_bg 0 1.216
Xgen vdd 0 vref_bg nb_trim_i dis_trim_b trim_bias_gen034c
Xtrimref vdd 0 pb_trim_p nb_trim_i dis_trim_b trim_ref_shared
Xtrim vdd 0 nd1c nd2c pb_trim_p clampL clampR clampD
"""
    for pre in ("selL", "selR", "selD"):
        s += "+ " + " ".join(f"{pre}{i}" for i in range(31)) + "\n"
    s += "+ trim_dac_ota\n" + code_sources(code, vdd) + "\n"
    if dis_src:  # override the static dis source from code_sources
        s = s.replace(f"Vdis_trim_b dis_trim_b 0 {vdd}", f"Vdis_trim_b dis_trim_b 0 {dis_src}")
    return s

def write_deck(name, text):
    (M / "decks" / f"{name}.spice").write_text(text)
    return name

DEVICES = ["xmtail","xmp1","xmp2","xmnf1","xmnf2","xmnc1","xmnc2","xmpref","xmpout","xmpc1","xmpc2"]
BIASDEV = ["xmbpr","xmbbias","xmbnr","xsrcnb","xdnb"]

def op_deck(corner):
    lib, reslib, temp, vdd = CORN[corner]
    name = f"op_{corner}"
    prints = []
    for d in DEVICES:
        prints.append(" ".join(f"@m.xota.{d}.m0[{q}]" for q in ("id","vgs","vds","vth","gm")))
    for d in BIASDEV:
        prints.append(" ".join(f"@m.{d}.m0[{q}]" for q in ("id","vgs","vds","vth","gm")))
    t = header(name, corner) + bias_and_trim(corner, 0) + f"""Vin inp 0 DC {PARAMS["cm"]}
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vchbr chbr 0 1.6
Vchbrb chbr_b 0 0
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop
Cl out 0 3p
.control
op
print i(vdd) v(out) v(inp) v(pb_tail) v(pb_bias) v(pb_fold) v(nb_cascn) v(nxb)
print v(xota.nt) v(xota.g1) v(xota.g2) v(xota.nd1a) v(xota.nd2a) v(nd1c) v(nd2c) v(xota.na) v(xota.nb) v(xota.no)
print v(nb_trim_i) v(pb_trim_p) v(xgen.vx) v(xgen.pb_mir) v(xgen.nt) v(xgen.nd_d)
""" + "\n".join(f"print {p}" for p in prints) + "\n.endc\n.end\n"
    return write_deck(name, t)

def ac_deck(corner, kind):
    """kind: ac (follower gain) | psrr | cmrr (servo) | noise"""
    lib, reslib, temp, vdd = CORN[corner]
    name = f"{kind}_{corner}"
    if kind == "psrr":
        vdd_src = f"Vdd vdd 0 DC {vdd} AC 1"
        vin = f"Vin inp 0 DC {PARAMS['cm']} AC 0"
        ota = "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop"
        ana = ".ac dec 50 10 500meg"
        wr = f"write {M}/raw/{name}.raw v(out) v(vdd) v(inp)"
    elif kind == "cmrr":
        vdd_src = None
        vin = f"Vcm vcm 0 DC {PARAMS['cm']} AC 1\nVin inp vcm 0"
        ota = """Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop
Lfb out inn 1e5
Ccm vcm inn 100u"""
        ana = ".ac dec 50 10 500meg"
        wr = f"write {M}/raw/{name}.raw v(out) v(vcm) v(inn)"
    elif kind == "noise":
        vdd_src = None
        vin = f"Vin inp 0 DC {PARAMS['cm']} AC 1"
        ota = "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop"
        ana = ".noise v(out) Vin dec 20 10 100meg"
        wr = f"setplot noise1\nwrite {M}/raw/{name}.raw onoise_spectrum inoise_spectrum"
    else:
        vdd_src = None
        vin = f"Vin inp 0 DC {PARAMS['cm']} AC 1"
        ota = "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop"
        ana = ".ac dec 50 10 500meg"
        wr = f"write {M}/raw/{name}.raw v(out) v(inp)"
    t = header(name, corner, fnoicor=(kind == "noise")) + bias_and_trim(corner, 0, vdd_src=vdd_src) + f"""{vin}
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vchbr chbr 0 1.6
Vchbrb chbr_b 0 0
{ota}
Cl out 0 3p
{ana}
.control
op
print i(vdd) v(out)
run
set filetype=ascii
{wr}
.endc
.end
"""
    return write_deck(name, t)

def cmrr_dc_deck(corner):
    lib, reslib, temp, vdd = CORN[corner]
    name = f"cmrrdc_{corner}"
    t = header(name, corner) + bias_and_trim(corner, 0) + f"""Vin inp 0 {PARAMS["cm"]}
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vchbr chbr 0 1.6
Vchbrb chbr_b 0 0
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop
Cl out 0 3p
.dc Vin 1.2 2.1 0.05
.control
run
set filetype=ascii
write {M}/raw/{name}.raw v(out) v(inp)
.endc
.end
"""
    return write_deck(name, t)

def slew_deck(corner):
    lib, reslib, temp, vdd = CORN[corner]
    name = f"slew_{corner}"
    v = log_vals(f"op_{corner}")  # OP .ic so follower starts settled at Vin=1.25 (g1/g2/out overridden)
    ic_nodes = ["pb_tail","pb_bias","pb_fold","nb_cascn","nxb","nd1c","nd2c","nb_trim_i","pb_trim_p",
                "xgen.vx","xgen.pb_mir","xgen.nt","xgen.nd_d"]
    ic = " ".join(f"v({k})={v['v('+k+')']:.6f}" for k in ic_nodes)
    ic += " " + " ".join(f"v(xota.{k})={v['v(xota.'+k+')']:.6f}" for k in ("nt","nd1a","nd2a","na","nb","no"))
    ic += " v(xgen.en_b)=0 v(out)=1.25 v(xota.g1)=1.25 v(xota.g2)=1.25"
    t = header(name, corner) + bias_and_trim(corner, 0) + f"""Vin inp 0 PWL(0 1.25 1u 1.25 1.002u 2.05 4u 2.05 4.002u 1.25 7u 1.25)
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vchbr chbr 0 1.6
Vchbrb chbr_b 0 0
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop
Cl out 0 3p
.ic {ic}
.tran 0.2n 7u 0 0.2n uic
.control
run
set filetype=ascii
write {M}/raw/{name}.raw i(vdd) v(out) v(inp) v(xota.nd1a) v(xota.nd2a)
.endc
.end
"""
    return write_deck(name, t)

def startup_deck(corner):
    lib, reslib, temp, vdd = CORN[corner]
    name = f"startup_{corner}"
    t = header(name, corner) + bias_and_trim(
        corner, 0,
        vdd_src=f"Vdd vdd 0 PWL(0 0 10u {vdd} 200u {vdd})",
        dis_src=f"PWL(0 0 50u 0 51u {vdd} 200u {vdd})",
        bias_ramp=True) + f"""Vin inp 0 {PARAMS["cm"]}
Vchop chop 0 PWL(0 0 10u {vdd} 200u {vdd})
Vchopb chop_b 0 0
Vchbr chbr 0 1.6
Vchbrb chbr_b 0 0
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop
Cl out 0 3p
.tran 20n 200u 0 20n uic
.control
run
set filetype=ascii
write {M}/raw/{name}.raw i(vdd) v(vdd) v(out) v(nb_trim_i) v(pb_trim_p) v(xgen.vx) v(xota.nd1a) v(xota.nd2a)
.endc
.end
"""
    # vref ramp instead of constant
    t = t.replace("Vref_bg vref_bg 0 1.216", "Vref_bg vref_bg 0 PWL(0 0 20u 0 30u 1.216 200u 1.216)")
    return write_deck(name, t)

def d_deck(name, corner, code, seed=None, gen_ic=None):
    lib, reslib, temp, vdd = CORN[corner]
    def scale_pwl(p):
        return p.replace(" 3.3", f" {vdd}")
    ic = ""
    if gen_ic:
        ic = " ".join(f"v({k})={v:.6f}" for k, v in gen_ic.items()) + " "
    t = header(name, corner, seed=seed) + bias_and_trim(corner, code) + f"""Vchop chop 0 {scale_pwl(CHOP_PWL['Vchop'])}
Vchopb chop_b 0 {scale_pwl(CHOP_PWL['Vchopb'])}
Vchbr chbr 0 {CHOP_PWL['Vchbr']}
Vchbrb chbr_b 0 {CHOP_PWL['Vchbrb']}
Vcm vcm 0 {PARAMS["cm"]}
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop
Cs ns nb1 2p
Cd nd nb1 2p
Cf out n1 4p
Cl out 0 3p
.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
S1 ns vin phi1 0 swmod
S2 ns vcm phi2 0 swmod
S1d nd vdac phi1 0 swmod
S2d nd vcm phi2 0 swmod
S3 nb1 vcm phi1 0 swmod
S4 nb1 n1 phi2 0 swmod
Srst out n1 rst 0 swmod
Vin vin 0 {CHOP_PWL['Vin']}
Vdac vdac 0 {PARAMS["cm"]}
Vphi1 phi1 0 PULSE(0 {vdd} 0 2n 2n 534n 1220.7031n)
Vphi2 phi2 0 PULSE(0 {vdd} 610n 2n 2n 534n 1220.7031n)
Vrst rst 0 PULSE(0 {vdd} 0 2n 2n 40n 29.2969u)
.ic {ic}v(out)={PARAMS["cm"]} v(n1)={PARAMS["cm"]} v(ns)={PARAMS["cm"]} v(nd)={PARAMS["cm"]} v(nb1)={PARAMS["cm"]}
.tran 1n 1.46484e-05 0 1n uic
.control
op
print i(vdd) v(out) v(nb_cascn) v(pb_fold) v(pb_tail)
run
set filetype=ascii
write {M}/raw/{name}.raw i(vdd) v(out) v(nb_trim_i) v(xgen.vx) v(xota.nd1a) v(xota.nd2a) v(nd1c) v(nd2c)
.endc
.end
"""
    return write_deck(name, t)

def run_one(name):
    raw = M / "raw" / f"{name}.raw"; log = M / "logs" / f"{name}.log"
    if raw.exists() and raw.stat().st_size > 1000:
        return name, 0, "cached"
    if name.startswith("op_") and log.exists() and "xmp1" in log.read_text(errors="ignore"):
        return name, 0, "cached"
    t0 = time.time()
    try:
        ng = shutil.which("ngspice") or str(pathlib.Path.home()/"workspace/tools/ngspice/bin/ngspice")
        r = subprocess.run([ng, "-b", str(M / "decks" / f"{name}.spice")],
                           capture_output=True, text=True, timeout=900)
        log.write_text(r.stdout + r.stderr)
        return name, r.returncode, f"{time.time()-t0:.0f}s"
    except subprocess.TimeoutExpired:
        return name, -99, "TIMEOUT"

def run_all(names, label):
    print(f"[{label}] {len(names)} decks", flush=True)
    with concurrent.futures.ThreadPoolExecutor(6) as e:
        out = list(e.map(run_one, names))
    bad = [(n, rc) for n, rc, _ in out if rc != 0]
    print(f"[{label}] {[(n, s) for n, _, s in out]} bad={bad}", flush=True)
    return bad

def parse_raw(p):
    txt = p.read_text(errors="ignore")
    nv = int(re.search(r"No\. Variables: (\d+)", txt).group(1))
    cx = "Flags: complex" in txt
    varsec = txt.split("\nVariables:")[1].split("Values:")[0]
    vars_ = [l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
    nums = np.array([float(x) for x in re.findall(
        r"[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+", txt.split("Values:")[1])])
    per = nv * (2 if cx else 1)
    rows = nums[:len(nums) // per * per].reshape(-1, per)
    if cx:
        return {v: rows[:, 2*i] + 1j*rows[:, 2*i+1] for i, v in enumerate(vars_)}
    return {v: rows[:, i] for i, v in enumerate(vars_)}

def log_vals(name):
    txt = (M / "logs" / f"{name}.log").read_text(errors="ignore")
    return {k: float(v) for k, v in re.findall(r"^(\S+)\s*=\s*([-+0-9.eE]+)\s*$", txt, flags=re.M)}

def D_of(name):
    d = parse_raw(M / "raw" / f"{name}.raw")
    t = d["time"] * 1e9; v = d["v(out)"]; T = 1220.7031
    def interp(x):
        return float(np.interp(x, t, v))
    vs = [interp(n*T + 1140) for n in range(12)]
    diffs = [vs[i+1] - vs[i] for i in range(11)][3:]
    signs = [1, -1, 1, -1, 1, -1, 1, -1]
    dx = [(dd - s*0.2) * 1e6 for dd, s in zip(diffs, signs)]
    pair = [(dx[i] + dx[i+1]) / 2 for i in range(0, 8, 2)]
    half = len(d["i(vdd)"]) // 2
    return dict(D_uv=round(sum(pair)/4, 1),
                idd_mA=round(float(-np.mean(d["i(vdd)"][half:])) * 1000, 4),
                nb_trim_i_V=round(float(np.mean(d["v(nb_trim_i)"][half:])), 4),
                vx_V=round(float(np.mean(d["v(xgen.vx)"][half:])), 4),
                nd1a_max_V=round(float(np.max(d["v(xota.nd1a)"])), 3),
                nd2a_max_V=round(float(np.max(d["v(xota.nd2a)"])), 3),
                nd1a_min_V=round(float(np.min(d["v(xota.nd1a)"])), 3),
                nd2a_min_V=round(float(np.min(d["v(xota.nd2a)"])), 3),
                out_min_V=round(float(np.min(v)), 3), out_max_V=round(float(np.max(v)), 3))

def stats(vals):
    m, sd = statistics.mean(vals), statistics.stdev(vals)
    scr = abs(m) + 3*sd; mx = max(abs(x) for x in vals)
    return dict(n=len(vals), vals=[round(v, 1) for v in vals], mean=round(m, 1), sd=round(sd, 1),
                screen=round(scr, 1), maxabs=round(mx, 1),
                gate_pass=bool(scr <= 500 and mx <= 500))

def ac_metrics(corner):
    d = parse_raw(M / "raw" / f"ac_{corner}.raw")
    f = d["frequency"].real; H = d["v(out)"] / d["v(inp)"]; A = H / (1 - H)
    gain = 20 * math.log10(abs(A[0]))
    ugb = pm = None
    for i in range(len(f) - 1):
        if abs(A[i]) >= 1 >= abs(A[i+1]):
            lf = math.log10(f[i]) + (math.log10(f[i+1]) - math.log10(f[i])) * \
                 math.log10(abs(A[i])) / (math.log10(abs(A[i])) - math.log10(abs(A[i+1])))
            ugb = 10**lf
            ph = np.angle(A[i], deg=True)
            if ph > 0:
                ph -= 360
            ph2 = np.angle(A[i+1], deg=True)
            if ph2 > 0:
                ph2 -= 360
            frac = (lf - math.log10(f[i])) / (math.log10(f[i+1]) - math.log10(f[i]))
            pm = 180 + ph + frac * (ph2 - ph)
            break
    return dict(gain_dB=round(gain, 2), ugb_MHz=round(ugb/1e6, 3) if ugb else None,
                pm_deg=round(pm, 1) if pm is not None else None,
                gain_500Hz_dB=round(20*math.log10(abs(A[np.argmin(abs(f-500))])), 2))

def at_freq(f, y, fq):
    return float(np.interp(math.log10(fq), np.log10(f), y))

def phase_opac(res):
    corners_op = ["tt27", "ss105", "ffm40", "ff105", "ssm40"]
    names = [op_deck(c) for c in corners_op]
    names += [ac_deck(c, "ac") for c in ("tt27", "ss105", "ffm40", "ff105")]
    names += [ac_deck(c, "psrr") for c in ("tt27", "ss105", "ffm40")]
    names += [ac_deck(c, "cmrr") for c in ("tt27", "ss105", "ffm40")]
    names += [cmrr_dc_deck(c) for c in ("tt27", "ss105", "ffm40")]
    run_all(names[:5], "op-first")  # slew_deck needs OP logs for .ic
    names += [slew_deck(c) for c in ("tt27", "ss105", "ffm40")]
    names += [startup_deck(c) for c in ("tt27", "ss105", "ff105")]
    names += [ac_deck(c, "noise") for c in ("tt27", "ss105", "ff105")]
    bad = run_all(names, "opac")
    res["bad_opac"] = bad
    # OP
    op = {}
    for c in corners_op:
        v = log_vals(f"op_{c}")
        devs = {}
        for d in DEVICES:
            g = lambda q, d=d: v[f"@m.xota.{d}.m0[{q}]"]
            devs[d] = dict(id_uA=round(g("id")*1e6, 3), vgs=round(g("vgs"), 4), vds=round(g("vds"), 4),
                           vth=round(g("vth"), 4), gm_uS=round(g("gm")*1e6, 1),
                           sat_margin_mV=round((abs(g("vds")) - abs(g("vgs") - g("vth"))) * 1000, 1))
        bdevs = {}
        for d in BIASDEV:
            g = lambda q, d=d: v[f"@m.{d}.m0[{q}]"]
            bdevs[d] = dict(id_uA=round(g("id")*1e6, 3), vgs=round(g("vgs"), 4), vds=round(g("vds"), 4),
                            vth=round(g("vth"), 4),
                            sat_margin_mV=round((abs(g("vds")) - abs(g("vgs") - g("vth"))) * 1000, 1))
        nodes = {k: round(v[k], 4) for k in v if k.startswith("v(")}
        op[c] = dict(idd_mA=round(-v["i(vdd)"]*1000, 4), vout=v["v(out)"], nodes=nodes,
                     devices=devs, bias_devices=bdevs,
                     min_core_sat_margin_mV=min(d["sat_margin_mV"] for d in devs.values()),
                     min_bias_sat_margin_mV=min(d["sat_margin_mV"] for d in bdevs.values()))
    res["op"] = op
    print(json.dumps({c: dict(idd=op[c]["idd_mA"], vout=op[c]["vout"],
          mincore=op[c]["min_core_sat_margin_mV"], minbias=op[c]["min_bias_sat_margin_mV"],
          margins={d: op[c]["devices"][d]["sat_margin_mV"] for d in DEVICES}) for c in corners_op}, indent=1), flush=True)
    # AC
    res["ac"] = {c: ac_metrics(c) for c in ("tt27", "ss105", "ffm40", "ff105")}
    print("AC", res["ac"], flush=True)
    # PSRR closed-loop follower
    psrr = {}
    for c in ("tt27", "ss105", "ffm40"):
        d = parse_raw(M / "raw" / f"psrr_{c}.raw")
        f = d["frequency"].real; y = -20*np.log10(np.abs(d["v(out)"] / d["v(vdd)"]))
        psrr[c] = {f"{fq}Hz": round(at_freq(f, y, fq), 1) for fq in (10, 100, 500, 10000, 409600)}
    res["psrr_cl_dB"] = psrr; print("PSRRcl", psrr, flush=True)
    # CMRR AC servo + DC sweep
    cmrr = {}
    for c in ("tt27", "ss105", "ffm40"):
        d = parse_raw(M / "raw" / f"cmrr_{c}.raw")
        f = d["frequency"].real; aocm = np.abs(d["v(out)"] / d["v(vcm)"])
        da = parse_raw(M / "raw" / f"ac_{c}.raw")
        fa = da["frequency"].real; H = da["v(out)"]/da["v(inp)"]; A = np.abs(H/(1-H))
        cm = 20*np.log10(A / aocm)
        dd = parse_raw(M / "raw" / f"cmrrdc_{c}.raw")
        vin, vout = dd["v(inp)"], dd["v(out)"]
        vos = vin - vout
        slope = np.polyfit(vin, vos, 1)[0]
        cmrr[c] = dict(ac_dB={f"{fq}Hz": round(at_freq(f, cm, fq), 1) for fq in (10, 100, 500, 10000, 409600)},
                       aocm_500Hz_dB=round(at_freq(f, 20*np.log10(aocm), 500), 1),
                       dc_slope_uV_per_V=round(float(slope)*1e6, 1),
                       dc_cmrr_dB=round(-20*math.log10(abs(slope)), 1) if slope != 0 else None,
                       dc_local_slope_1p5_1p8_uV_per_V=round(float(np.polyfit(vin[(vin>=1.5)&(vin<=1.8)], vos[(vin>=1.5)&(vin<=1.8)], 1)[0])*1e6, 1),
                       vos_mV_at_cm={f"{x:.2f}": round(float(np.interp(x, vin, vos))*1000, 3)
                                     for x in (1.2, 1.65, 2.1)},
                       vout_at_cm={f"{x:.2f}": round(float(np.interp(x, vin, vout)), 4)
                                   for x in (1.2, 1.65, 2.1)})
    res["cmrr"] = cmrr; print("CMRR", json.dumps(cmrr, indent=1), flush=True)
    # Slew
    slew = {}
    for c in ("tt27", "ss105", "ffm40"):
        d = parse_raw(M / "raw" / f"slew_{c}.raw")
        t, v = d["time"], d["v(out)"]
        dv = np.gradient(v, t)
        # smooth derivative over ~5ns
        k = max(1, int(5e-9 / np.median(np.diff(t))))
        dvs = np.convolve(dv, np.ones(k)/k, mode="same")
        def settle(t0, target, tol):
            m = (t >= t0) & (t < t0 + 2.9e-6)
            bad_t = t[m][np.abs(v[m] - target) > tol]
            return round(float((bad_t.max() - t0) * 1e9), 1) if len(bad_t) else 0.0
        def t_cross(t0, level, rising=True):
            m = (t >= t0) & (t < t0 + 2.9e-6)
            tt, vv = t[m], v[m]
            idx = np.where(vv >= level)[0] if rising else np.where(vv <= level)[0]
            return float(tt[idx[0]]) if len(idx) else None
        t10, t90 = t_cross(1.002e-6, 1.33), t_cross(1.002e-6, 1.97)
        t10d, t90d = t_cross(4.002e-6, 1.97, False), t_cross(4.002e-6, 1.33, False)
        slew[c] = dict(sr_10_90_up_V_per_us=round(0.64/(t90-t10)/1e6, 3) if t10 and t90 else None,
                       sr_10_90_dn_V_per_us=round(0.64/(t90d-t10d)/1e6, 3) if t10d and t90d else None,
                       sr_up_V_per_us=round(float(np.max(dvs[(t > 1e-6) & (t < 4e-6)])) / 1e6, 3),
                       sr_dn_V_per_us=round(float(-np.min(dvs[t > 4e-6])) / 1e6, 3),
                       settle_up_1pct_ns=settle(1.002e-6, 2.05, 0.008),
                       settle_up_01pct_ns=settle(1.002e-6, 2.05, 0.0008),
                       settle_dn_1pct_ns=settle(4.002e-6, 1.25, 0.008),
                       overshoot_up_mV=round(float(np.max(v[(t > 1e-6) & (t < 4e-6)]) - 2.05) * 1000, 2),
                       undershoot_dn_mV=round(float(1.25 - np.min(v[t > 4e-6])) * 1000, 2),
                       nd_max_V=round(float(max(np.max(d["v(xota.nd1a)"]), np.max(d["v(xota.nd2a)"]))), 3))
    res["slew"] = slew; print("SLEW", slew, flush=True)
    # Startup
    su = {}
    for c in ("tt27", "ss105", "ff105"):
        d = parse_raw(M / "raw" / f"startup_{c}.raw")
        t, v = d["time"], d["v(out)"]; nb, vx = d["v(nb_trim_i)"], d["v(xgen.vx)"]
        def settle_t(sig, target, tol, t0=0.0):
            m = t >= t0
            bad_t = t[m][np.abs(sig[m] - target) > tol]
            return round(float(bad_t.max() * 1e6), 2) if len(bad_t) else 0.0
        su[c] = dict(out_final_V=round(float(v[-1]), 4), out_max_V=round(float(np.max(v)), 3),
                     out_min_V=round(float(np.min(v)), 3),
                     out_settle_10mV_us=settle_t(v, 1.65, 0.010),
                     out_settle_1mV_us=settle_t(v, float(v[-1]), 0.001),
                     nb_final_V=round(float(nb[-1]), 4), nb_max_V=round(float(np.max(nb)), 3),
                     nb_settle_1pct_us_after_enable=round(settle_t(nb, float(nb[-1]), 0.01*abs(nb[-1]), t0=51e-6)-51,2),
                     vx_final_V=round(float(vx[-1]), 4),
                     idd_max_uA=round(float(np.max(-d["i(vdd)"])) * 1e6, 1),
                     idd_final_uA=round(float(-d["i(vdd)"][-1]) * 1e6, 1),
                     nd_max_V=round(float(max(np.max(d["v(xota.nd1a)"]), np.max(d["v(xota.nd2a)"]))), 3))
    res["startup"] = su; print("STARTUP", su, flush=True)
    return res

def gen_ic(corner):
    v = log_vals(f"op_{corner}")
    return {"nb_trim_i": v["v(nb_trim_i)"], "pb_trim_p": v["v(pb_trim_p)"],
            "xgen.vx": v["v(xgen.vx)"], "xgen.pb_mir": v["v(xgen.pb_mir)"],
            "xgen.nt": v["v(xgen.nt)"], "xgen.nd_d": v["v(xgen.nd_d)"], "xgen.en_b": 0.0}

def phase_dnom(res):
    names = []
    for c in ("ff105", "ffm40", "ss105", "ssm40", "tt27"):
        names.append(d_deck(f"d_nom_code0_{c}", c, 0, gen_ic=gen_ic(c)))
    names.append(d_deck("d_nom_codep8_ff105", "ff105", 8, gen_ic=gen_ic("ff105")))
    names.append(d_deck("d_nom_codem8_ss105", "ss105", -8, gen_ic=gen_ic("ss105")))
    bad = run_all(names, "dnom")
    res["bad_dnom"] = bad
    dn = {n: D_of(n) for n in names}
    res["d_nominal_code0"] = dn
    print(json.dumps(dn, indent=1), flush=True)
    lsb_ff = (dn["d_nom_codep8_ff105"]["D_uv"] - dn["d_nom_code0_ff105"]["D_uv"]) / 8
    lsb_ss = (dn["d_nom_codem8_ss105"]["D_uv"] - dn["d_nom_code0_ss105"]["D_uv"]) / -8
    span_ff = dn["d_nom_code0_ffm40"]["D_uv"] - dn["d_nom_code0_ff105"]["D_uv"]
    span_ss = dn["d_nom_code0_ssm40"]["D_uv"] - dn["d_nom_code0_ss105"]["D_uv"]
    res["trim_cal"] = dict(lsb_ff105_uv_per_code=round(lsb_ff, 2), lsb_ss105_uv_per_code=round(lsb_ss, 2),
                           span_ff_uv=round(span_ff, 1), span_ss_uv=round(span_ss, 1),
                           target_ff_uv=round(-span_ff/2, 1), target_ss_uv=round(-span_ss/2, 1),
                           lsb_used_uv=round(lsb_ff, 2),
                           formula="code=clip(round((target-D_hot_code0)/LSB_ff),-31,31); target=-span_nom/2")
    print("TRIMCAL", res["trim_cal"], flush=True)
    def code_from(d_hot, target):
        return max(-31, min(31, round((target - d_hot) / lsb_ff)))
    nom_codes = {"ff": code_from(dn["d_nom_code0_ff105"]["D_uv"], -span_ff/2),
                 "ss": code_from(dn["d_nom_code0_ss105"]["D_uv"], -span_ss/2)}
    res["d_nominal_codes"] = nom_codes
    names2 = [d_deck(f"d_nom_trim_{c}", c, nom_codes[c[:2]], gen_ic=gen_ic(c))
              for c in ("ff105", "ffm40", "ss105", "ssm40")]
    bad2 = run_all(names2, "dnom trim")
    res["bad_dnom_trim"] = bad2
    res["d_nominal_trim"] = {n: D_of(n) for n in names2}
    print("NOMCODES", nom_codes, json.dumps(res["d_nominal_trim"], indent=1), flush=True)
    return res

def phase_dmc(res):
    cal = res["trim_cal"]; lsb = cal["lsb_used_uv"]; target = cal["target_ff_uv"]
    names = [d_deck(f"d_code0_s{s}_ff105", "ff105", 0, seed=s, gen_ic=gen_ic("ff105")) for s in SEEDS]
    bad = run_all(names, "dmc code0")
    res["bad_dmc_code0"] = bad
    d0 = {n: D_of(n) for n in names}
    codes = {s: max(-31, min(31, round((target - d0[f"d_code0_s{s}_ff105"]["D_uv"]) / lsb))) for s in SEEDS}
    print("MC codes", codes, flush=True)
    names2 = [d_deck(f"d_trim_s{s}_{c}", c, codes[s], seed=s, gen_ic=gen_ic(c))
              for s in SEEDS for c in ("ff105", "ffm40")]
    bad2 = run_all(names2, "dmc trim")
    res["bad_dmc_trim"] = bad2
    dt = {n: D_of(n) for n in names2}
    res["d_mc"] = dict(
        codes={str(k): v for k, v in codes.items()},
        code0_hot={str(s): d0[f"d_code0_s{s}_ff105"] for s in SEEDS},
        trim_hot={str(s): dt[f"d_trim_s{s}_ff105"] for s in SEEDS},
        trim_cold={str(s): dt[f"d_trim_s{s}_ffm40"] for s in SEEDS},
        stats=dict(code0_ff105=stats([d0[f"d_code0_s{s}_ff105"]["D_uv"] for s in SEEDS]),
                   trim_ff105=stats([dt[f"d_trim_s{s}_ff105"]["D_uv"] for s in SEEDS]),
                   trim_ffm40=stats([dt[f"d_trim_s{s}_ffm40"]["D_uv"] for s in SEEDS])),
        per_seed=[dict(seed=s, code=codes[s], code0_hot=d0[f"d_code0_s{s}_ff105"]["D_uv"],
                       trim_hot=dt[f"d_trim_s{s}_ff105"]["D_uv"],
                       trim_cold=dt[f"d_trim_s{s}_ffm40"]["D_uv"],
                       span=round(dt[f"d_trim_s{s}_ffm40"]["D_uv"] - dt[f"d_trim_s{s}_ff105"]["D_uv"], 1),
                       nd_max_hot=max(dt[f"d_trim_s{s}_ff105"]["nd1a_max_V"], dt[f"d_trim_s{s}_ff105"]["nd2a_max_V"]),
                       nd_max_cold=max(dt[f"d_trim_s{s}_ffm40"]["nd1a_max_V"], dt[f"d_trim_s{s}_ffm40"]["nd2a_max_V"]))
                  for s in SEEDS])
    print(json.dumps(res["d_mc"]["stats"], indent=1), flush=True)
    print(json.dumps(res["d_mc"]["per_seed"], indent=1), flush=True)
    return res

def phase_noise(res):
    """mission034 folding on measured PSD+A(f). COMPUTED estimate."""
    FCHOP = 1/2.441406e-6; FS = 819200.0; BETA = 0.5
    def interp_ll(fx, y, f):
        return np.exp(np.interp(np.log(np.maximum(f, fx[0])), np.log(fx), np.log(np.maximum(y, 1e-30))))
    out = {}
    for c in ("ss105", "tt27", "ff105"):
        dn = parse_raw(M / "raw" / f"noise_{c}.raw")
        fx = dn["frequency"].real; psd = np.abs(dn["inoise_spectrum"])**2
        da = parse_raw(M / "raw" / f"ac_{c}.raw")
        fa = da["frequency"].real; H = da["v(out)"]/da["v(inp)"]; A = H/(1-H)
        f = np.unique(np.concatenate([np.linspace(1, 1000, 2000), np.logspace(3, math.log10(60e6), 20000)]))
        Sota = interp_ll(fx, psd, f)
        Sch = np.zeros_like(f)
        for n in range(1, 40, 2):
            w = 4/(math.pi**2*n*n)
            Sch += w*interp_ll(fx, psd, np.abs(f - n*FCHOP))
            Sch += w*interp_ll(fx, psd, f + n*FCHOP)
        Ar = np.interp(np.log(f), np.log(fa), A.real); Ai = np.interp(np.log(f), np.log(fa), A.imag)
        Ac = Ar + 1j*Ai; Hc = Ac/(1+BETA*Ac); H2 = np.abs(Hc)**2; H0 = abs(Hc[0])
        r = {}
        for tag, S in (("unchopped", Sota), ("chopped", Sch)):
            Scont = S*H2
            m = (f >= 10) & (f <= 500)
            r[f"{tag}_cont_10_500_uV_OTAref"] = float(math.sqrt(np.trapz(Scont[m], f[m]))/H0*1e6)
            fb = np.linspace(10, 500, 491)
            for ap in ("instant", "aperture534ns"):
                Ss = np.zeros_like(fb)
                for k in range(80):
                    fk = fb + k*FS
                    hap = 1.0 if ap == "instant" else np.abs(np.sinc(fk*534e-9))**2
                    Ss += interp_ll(f, Scont, np.maximum(fk, 1.0))*hap
                    if k > 0:
                        fk2 = np.abs(fb - k*FS)
                        hap2 = 1.0 if ap == "instant" else np.abs(np.sinc(fk2*534e-9))**2
                        Ss += interp_ll(f, Scont, np.maximum(fk2, 1.0))*hap2
                r[f"{tag}_sampled_{ap}_10_500_uV_OTAref"] = float(math.sqrt(np.trapz(Ss, fb))/H0*1e6)
            r[f"{tag}_cont_wideband_uV_OTAref"] = float(math.sqrt(np.trapz(Scont[m | (f > 500)], f[m | (f > 500)]))/H0*1e6)
        s100 = float(interp_ll(fx, psd, np.array([100.0]))[0])
        s100k = float(interp_ll(fx, psd, np.array([1e5]))[0])
        sfchop = float(interp_ll(fx, psd, np.array([FCHOP]))[0])
        K = (s100 - s100k)/(1/100 - 1/1e5); Sth = s100k - K/1e5
        r.update(psd_100Hz_nV=math.sqrt(s100)*1e9, psd_100kHz_nV=math.sqrt(s100k)*1e9,
                 psd_fchop_nV=math.sqrt(sfchop)*1e9,
                 Sth_nVrtHz=math.sqrt(max(Sth, 0))*1e9,
                 flicker_corner_kHz=(K/Sth/1e3 if Sth > 0 else None))
        for k in list(r):
            if k.endswith("_OTAref") and "_uV_" in k:
                r[k.replace("OTAref", "SCpinref")] = r[k]*4
        for sig, lab in ((0.201, "201mVpk"), (0.020, "20mVpk")):
            v = r["chopped_sampled_instant_10_500_uV_OTAref"]*1e-6
            r[f"SNDR_{lab}_chopped_sampled_OTAref_dB"] = 20*math.log10(sig/math.sqrt(2)/v)
            r[f"SNDR_{lab}_chopped_sampled_SCpinref_dB"] = r[f"SNDR_{lab}_chopped_sampled_OTAref_dB"] - 20*math.log10(4)
        out[c] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
    res["noise_fold_estimate"] = out
    print(json.dumps(out, indent=1), flush=True)
    return res


def phase_opgrid(res):
    """OP saturation grid: process x temp x VDD (27) + CM-range margin sweep ss."""
    grid={}
    names=[]
    for proc,lib,reslib in (("tt","typical","res_typical"),("ss","ss","res_ss"),("ff","ff","res_ff")):
        for temp in (-40,27,105):
            for vdd in (3.0,3.3,3.6):
                key=f"{proc}{temp}_{vdd}"
                CORN[key]=(lib,reslib,temp,vdd)
                # gen Rset scale keyed by corner[:2]: tt/ss/ff ok
                names.append(op_deck(key))
    bad=run_all(names,"opgrid"); res["bad_opgrid"]=bad
    for key in [n[3:] for n in names]:
        v=log_vals(f"op_{key}")
        marg={d:round((abs(v[f"@m.xota.{d}.m0[vds]"])-abs(v[f"@m.xota.{d}.m0[vgs]"]-v[f"@m.xota.{d}.m0[vth]"]))*1000,1) for d in DEVICES}
        bmarg={d:round((abs(v[f"@m.{d}.m0[vds]"])-abs(v[f"@m.{d}.m0[vgs]"]-v[f"@m.{d}.m0[vth]"]))*1000,1) for d in BIASDEV}
        grid[key]=dict(idd_mA=round(-v["i(vdd)"]*1000,4),margins_mV=marg,min_core_mV=min(marg.values()),
                       min_dev=min(marg,key=marg.get),min_bias_mV=min(bmarg.values()),vout=round(v["v(out)"],4))
    res["op_grid"]=grid
    print("OPGRID worst",sorted(grid.items(),key=lambda kv:kv[1]["min_core_mV"])[:5],flush=True)
    # CM range: ss105/ssm40 VDD3.0, CM 1.2..2.1
    cmr={}
    names2=[]
    for corner in ("ss105","ssm40"):
        for cmv in (1.2,1.35,1.5,1.65,1.8,1.95,2.1):
            PARAMS["cm"]=cmv
            n=op_deck(corner)
            import shutil as _sh
            _sh.copy(M/"decks"/f"{n}.spice",M/"decks"/f"cmrange_{corner}_{cmv}.spice")
            names2.append(f"cmrange_{corner}_{cmv}")
    PARAMS["cm"]=1.65
    op_deck("ss105"); op_deck("ssm40")  # restore canonical decks
    # run manually (deck names differ from log names handled by run_one)
    bad2=run_all(names2,"cmrange"); res["bad_cmrange"]=bad2
    for corner in ("ss105","ssm40"):
        cmr[corner]={}
        for cmv in (1.2,1.35,1.5,1.65,1.8,1.95,2.1):
            v=log_vals(f"cmrange_{corner}_{cmv}")
            marg={d:round((abs(v[f"@m.xota.{d}.m0[vds]"])-abs(v[f"@m.xota.{d}.m0[vgs]"]-v[f"@m.xota.{d}.m0[vth]"]))*1000,1) for d in DEVICES}
            cmr[corner][str(cmv)]=dict(tail_margin_mV=marg["xmtail"],min_core_mV=min(marg.values()),min_dev=min(marg,key=marg.get),vout=round(v["v(out)"],4))
    res["cm_range_ss"]=cmr; print("CMRANGE",json.dumps(cmr,indent=1),flush=True)
    return res

def phase_dmc_ss(res):
    cal=res["trim_cal"]; lsb=cal["lsb_ss105_uv_per_code"]; target=cal["target_ss_uv"]
    names=[d_deck(f"dss_code0_s{s}_ss105","ss105",0,seed=s,gen_ic=gen_ic("ss105")) for s in SEEDS]
    bad=run_all(names,"dmc ss code0"); res["bad_dmc_ss_code0"]=bad
    d0={n:D_of(n) for n in names}
    codes={s:max(-31,min(31,round((target-d0[f"dss_code0_s{s}_ss105"]["D_uv"])/lsb))) for s in SEEDS}
    print("SS MC codes",codes,flush=True)
    names2=[d_deck(f"dss_trim_s{s}_{c}",c,codes[s],seed=s,gen_ic=gen_ic(c)) for s in SEEDS for c in ("ss105","ssm40")]
    bad2=run_all(names2,"dmc ss trim"); res["bad_dmc_ss_trim"]=bad2
    dt={n:D_of(n) for n in names2}
    res["d_mc_ss"]=dict(codes={str(k):v for k,v in codes.items()},
        stats=dict(code0_ss105=stats([d0[f"dss_code0_s{s}_ss105"]["D_uv"] for s in SEEDS]),
                   trim_ss105=stats([dt[f"dss_trim_s{s}_ss105"]["D_uv"] for s in SEEDS]),
                   trim_ssm40=stats([dt[f"dss_trim_s{s}_ssm40"]["D_uv"] for s in SEEDS])),
        per_seed=[dict(seed=s,code=codes[s],code0_hot=d0[f"dss_code0_s{s}_ss105"]["D_uv"],
                       trim_hot=dt[f"dss_trim_s{s}_ss105"]["D_uv"],trim_cold=dt[f"dss_trim_s{s}_ssm40"]["D_uv"],
                       nd_max_hot=max(dt[f"dss_trim_s{s}_ss105"]["nd1a_max_V"],dt[f"dss_trim_s{s}_ss105"]["nd2a_max_V"]),
                       nd_max_cold=max(dt[f"dss_trim_s{s}_ssm40"]["nd1a_max_V"],dt[f"dss_trim_s{s}_ssm40"]["nd2a_max_V"]),
                       nd_min_hot=min(dt[f"dss_trim_s{s}_ss105"]["nd1a_min_V"],dt[f"dss_trim_s{s}_ss105"]["nd2a_min_V"])) for s in SEEDS])
    print(json.dumps(res["d_mc_ss"]["stats"],indent=1),flush=True)
    return res

if __name__ == "__main__":
    phases = sys.argv[1:] or ["opac","opgrid","dnom","dmc","dmcss","noise"]
    res = {}
    if (M / "results.json").exists():
        res = json.loads((M / "results.json").read_text())
    res["method"] = dict(core="FC-mid040 tail16/L1 in8 fold8/L6 ncasc3/L4 pmir4 pcas16/L3 Wunit10, diode2/L1 Ipb9u",
                         bias="Ipb12u Ipb2 6u Inb10.5u ideal + 036 diodes; gen034c trim bias Rset-trim modelled; Vref1.216 ideal",
                         cm_V=1.65, cl_pF=3, vdd=dict(tt=3.3, ss=3.0, ff=3.6), seeds=SEEDS)
    for ph in phases:
        res = {"opac": phase_opac, "opgrid": phase_opgrid, "dnom": phase_dnom, "dmc": phase_dmc, "dmcss": phase_dmc_ss, "noise": phase_noise}[ph](res)
        (M / "results.json").write_text(json.dumps(res, indent=1))
        print(f"phase {ph} done, results.json updated", flush=True)
    print("DONE")
