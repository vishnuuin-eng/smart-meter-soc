#!/usr/bin/env python3
"""SM-RECOVERY-009 analog: PGAx8+chop screen + chopper E0 ablation.
SHARED cap 24 ngspice invocations total (failures/retries count).
Ledger persisted in ../ledger.json; script refuses beyond cap.
Candidate PGA: CT resistive-feedback, Rin10k Rf80k Cf20p (BW/alias limit),
reused GF180 ota_chop + D bias from mission008 typ27_D deck. No PGA existed.
"""
import json, math, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
METER = HERE.parents[2]
SRC = METER/"recovery/mission008/smart_auth/decks/typ27_D.spice"
CAP = 24
LEDGER = HERE/"ledger.json"
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"

def ledger_load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else []
def ledger_add(name, rc, wall):
    led = ledger_load(); led.append(dict(n=len(led)+1, name=name, rc=rc, wall_s=round(wall,1)))
    LEDGER.write_text(json.dumps(led, indent=1)); return len(led)

# extract bias_x + ota_chop subckts verbatim from mission008 deck
_src = SRC.read_text()
SUBCKTS = _src[_src.index(".subckt bias_x"):_src.index("Vdd vdd 0")]

def run_ngspice(name, deck_text):
    led = ledger_load()
    assert len(led) < CAP, f"CAP {CAP} reached, refusing {name}"
    deck = HERE/"decks"/f"{name}.spice"; deck.write_text(deck_text)
    t0 = time.time()
    try:
        r = subprocess.run(["ngspice","-b",str(deck)], capture_output=True, text=True, timeout=600)
        rc, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = -99, (e.stdout or b"").decode(errors="ignore") + "\nTIMEOUT"
    wall = time.time()-t0
    n = ledger_add(name, rc, wall)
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

# ---------- PGA decks ----------
def pga_header(name, corner, temp, vdd):
    return (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + SUBCKTS +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n"
            "Vcm vcm 0 1.65\n")

STATIC_SUBCKTS = re.sub(r"Swi1 inp g1 chop 0 swchop\nSwi2 inn g1 chop_b 0 swchop\nSwi3 inn g2 chop 0 swchop\nSwi4 inp g2 chop_b 0 swchop\n",
    "Rwi1 inp g1 100\nRwi3 inn g2 100\n", SUBCKTS)
STATIC_SUBCKTS = re.sub(r"Swa1 nd1a nd1c chop 0 swchop\nSwa2 nd1a nd2c chop_b 0 swchop\nSwa3 nd2a nd2c chop 0 swchop\nSwa4 nd2a nd1c chop_b 0 swchop\nSwb1 nd1b nd1c chop 0 swchop\nSwb2 nd1b nd2c chop_b 0 swchop\nSwb3 nd2b nd2c chop 0 swchop\nSwb4 nd2b nd1c chop_b 0 swchop\n",
    "Rwa1 nd1a nd1c 100\nRwa3 nd2a nd2c 100\nRwb1 nd1b nd1c 100\nRwb3 nd2b nd2c 100\n", STATIC_SUBCKTS)
assert "swchop" not in STATIC_SUBCKTS.split("ota_chop")[1].split(".ends")[0].replace(".model swchop sw(vt=0.5 vh=0.05 ron=100 roff=1e10)","")

def pga_acnoise(name, corner, temp, vdd, rf="80k", cf="20p"):
    hdr = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + STATIC_SUBCKTS +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\nVcm vcm 0 1.65\n")
    deck = hdr + f"""
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vin vin 0 1.65 ac 1
Rin vin n1 10k
Rf out n1 {rf}
Cf out n1 {cf}
Cl out 0 2p
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
.control
op
print i(vdd) v(out) v(n1) v(nb_cascn)
ac dec 20 1 20meg
set filetype=ascii
write {HERE}/decks/{name}_ac.raw v(out) v(n1)
noise v(out) Vin dec 20 1 20meg
setplot noise1
display
write {HERE}/decks/{name}_noise.raw all
.endc
.end
"""
    rc, out = run_ngspice(name, deck)
    res = dict(name=name, corner=corner, temp_C=temp, vdd_V=vdd, rc=rc)
    m = re.findall(r"(i\(vdd\)|v\(out\)|v\(n1\)|v\(nb_cascn\))\s*=\s*([-0-9.e+]+)", out)
    res["op"] = {k: float(v) for k,v in m}
    try:
        names, arr = parse_raw(HERE/"decks"/f"{name}_ac.raw")
        f = np.real(arr[:,0]); gain = np.abs(arr[:,1])
        at = lambda fq: float(np.interp(np.log10(fq), np.log10(f), gain))
        res["gain"] = {str(q): at(q) for q in (10,50,500,5000,50000,102400,500000)}
        g50 = at(50); idx = np.where((f>50)&(gain<g50/math.sqrt(2)))[0]
        res["bw_3db_Hz"] = float(f[idx[0]]) if len(idx) else None
        f_ac, gain_ac = f, gain
        names, arr = parse_raw(HERE/"decks"/f"{name}_noise.raw")
        # noise raw: freq, onoise_spectrum (V/rtHz), inoise_spectrum
        f = np.real(arr[:,names.index("frequency")])
        ono = np.real(arr[:,names.index("onoise_spectrum")])
        ino = np.real(arr[:,names.index("inoise_spectrum")])
        psd_at = lambda fq: float(np.interp(np.log10(fq), np.log10(f), ino))
        res["inoise_nV_rtHz"] = {str(q): psd_at(q)*1e9 for q in (10,50,100,500,5000,102400,409600)}
        def integ(f1,f2,vec):
            m=(f>=f1)&(f<=f2); return float(np.sqrt(np.trapz(vec[m]**2, f[m])))
        res["stationary_inoise_uV"] = {
            "10_500Hz": integ(10,500,ino)*1e6, "40_500Hz": integ(40,500,ino)*1e6,
            "1_500Hz": integ(1,500,ino)*1e6}
        # chopped estimate: OTA flicker moved; resistor thermal stays.
        # total PSD at fchop is thermal-dominated; use PSD(fchop)*500Hz brickwall
        # as chopped in-band estimate (odd-harmonic weights sum to 1 for flat PSD).
        for fc in (102400, 409600):
            res[f"chopped_est_uV_fchop{fc}"] = psd_at(fc)*math.sqrt(500)*1e6
        # alias: sampled by downstream SC at fs=819.2k, decimate to 500Hz.
        # var_in_alias = S_in_thermal * ENBW_out / (fs/(2*500)), ENBW from onoise PSD integral / S_out(50Hz)
        enbw = float(np.trapz(gain_ac**2, f_ac) / at(50)**2)
        res["output_noise_enbw_Hz"] = enbw
        s_th = psd_at(102400)**2
        res["alias_est_uV"] = math.sqrt(s_th*enbw/819.2)*1e6
        res["total_est_uV_chop102k"] = math.hypot(res["chopped_est_uV_fchop102400"], res["alias_est_uV"])
    except Exception as e:
        res["parse_error"] = repr(e)
    for suf in ("_ac.raw","_noise.raw"):
        p = HERE/"decks"/f"{name}{suf}"
        if p.exists(): p.unlink()
    return res

def pga_cap_acnoise(name, corner, temp, vdd, cs="8p", cf="1p"):
    hdr = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + STATIC_SUBCKTS +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\nVcm vcm 0 1.65\n")
    deck = hdr + f"""
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vin vin 0 1.65 ac 1
Cs vin n1 {cs}
Cf out n1 {cf}
Rf out n1 100g
Cl out 0 22p
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
.control
op
print i(vdd) v(out) v(n1) v(nb_cascn)
ac dec 20 1 20meg
set filetype=ascii
write {HERE}/decks/{name}_ac.raw v(out) v(n1)
noise v(out) Vin dec 20 1 20meg
setplot noise1
display
write {HERE}/decks/{name}_noise.raw all
.endc
.end
"""
    # reuse extraction by monkeypatching deck generation: write deck via run and parse like pga_acnoise
    rc, out = run_ngspice(name, deck)
    res = dict(name=name, corner=corner, temp_C=temp, vdd_V=vdd, rc=rc, mode=f"capPGA_Cs{cs}_Cf{cf}_Cl22p_Rf100G")
    m = re.findall(r"(i\(vdd\)|v\(out\)|v\(n1\)|v\(nb_cascn\))\s*=\s*([-0-9.e+]+)", out)
    res["op"] = {k: float(v) for k,v in m}
    try:
        names, arr = parse_raw(HERE/"decks"/f"{name}_ac.raw")
        f = np.real(arr[:,0]); gain = np.abs(arr[:,1]); phase = np.angle(arr[:,1], deg=True)
        at = lambda fq: float(np.interp(np.log10(fq), np.log10(f), gain))
        res["gain"] = {str(q): at(q) for q in (10,50,500,5000,50000,102400,500000)}
        res["phase_deg_50"] = float(np.interp(np.log10(50), np.log10(f), phase))
        g50 = at(50); idx = np.where((f>50)&(gain<g50/math.sqrt(2)))[0]
        res["bw_3db_Hz"] = float(f[idx[0]]) if len(idx) else None
        res["gain_peaking_max"] = float(gain[f>500].max())
        f_ac, gain_ac = f, gain
        names, arr = parse_raw(HERE/"decks"/f"{name}_noise.raw")
        f = np.real(arr[:,names.index("frequency")])
        ono = np.real(arr[:,names.index("onoise_spectrum")])
        ino = np.real(arr[:,names.index("inoise_spectrum")])
        psd_at = lambda fq: float(np.interp(np.log10(fq), np.log10(f), ino))
        res["inoise_nV_rtHz"] = {str(q): psd_at(q)*1e9 for q in (10,50,100,500,5000,102400,409600)}
        def integ(f1,f2,vec):
            m=(f>=f1)&(f<=f2); return float(np.sqrt(np.trapz(vec[m]**2, f[m])))
        res["stationary_inoise_uV"] = {"10_500Hz": integ(10,500,ino)*1e6,
            "40_500Hz": integ(40,500,ino)*1e6, "1_500Hz": integ(1,500,ino)*1e6}
        for fc in (102400, 409600):
            res[f"chopped_est_uV_fchop{fc}"] = psd_at(fc)*math.sqrt(500)*1e6
        enbw = float(np.trapz(gain_ac**2, f_ac) / at(50)**2)
        res["gain_enbw_Hz"] = enbw
        s_th = psd_at(102400)**2
        res["alias_est_uV"] = math.sqrt(s_th*enbw/819.2)*1e6
        res["total_est_uV_chop102k"] = math.hypot(res["chopped_est_uV_fchop102400"], res["alias_est_uV"])
        g = at(50)
        res["downstream_nd_uV"] = 3.25/g
        res["total_nd_uV"] = math.hypot(res["total_est_uV_chop102k"], 3.25/g)
        res["sndr20_est_dB"] = 20*math.log10(20/math.sqrt(2)*1000/res["total_nd_uV"])
    except Exception as e:
        res["parse_error"] = repr(e)
    for suf in ("_ac.raw","_noise.raw"):
        pp = HERE/"decks"/f"{name}{suf}"
        if pp.exists(): pp.unlink()
    return res

def pga_tran(name, corner, temp, vdd, chop=True, rf="80k", cf="20p", vin_pwl=None, tstop="40u", cs=None, step_v=0.020):
    if chop:
        # fchop=102.4kHz, period 9.765625u, 20ns edges, BBM 20ns
        pts, ptsb = [], []
        T=9.765625
        for k in range(6):
            t0=k*T
            pts += [(t0, vdd),(t0+T/2-0.02, vdd),(t0+T/2, 0),(t0+T-0.04,0),(t0+T-0.02,0)]
            ptsb += [(t0,0),(t0+T/2-0.02,0),(t0+T/2+0.02,vdd) if False else (t0+T/2,0),
                     (t0+T/2+0.02, vdd),(t0+T-0.04,vdd),(t0+T-0.02,0)]
        # simplify: chop_b = inverted with 20ns BBM (both low briefly)
        def pwl(pts): return "PWL("+" ".join(f"{t:.4f}u {v}" for t,v in pts)+")"
        chop_src = f"Vchop chop 0 {pwl(pts)}\nVchopb chop_b 0 {pwl(ptsb)}\n"
    else:
        chop_src = f"Vchop chop 0 {vdd}\nVchopb chop_b 0 0\n"
    if vin_pwl is None:
        vin_pwl = "PWL(0 1.65 19.9u 1.65 20u 1.67 40u 1.67)"  # +20mV step at 20u
    net = (f"Cs vin n1 {cs}\nCf out n1 {cf}\nRf out n1 100g\nCl out 0 22p" if cs
           else f"Rin vin n1 10k\nRf out n1 {rf}\nCf out n1 {cf}\nCl out 0 2p")
    deck = pga_header(name, corner, temp, vdd) + chop_src + f"""
Vin vin 0 {vin_pwl}
{net}
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
.tran 2n {tstop} 0 2n
.control
run
set filetype=ascii
write {HERE}/decks/{name}.raw v(out) v(n1) v(vin) v(chop) i(vdd)
.endc
.end
"""
    rc, out = run_ngspice(name, deck)
    res = dict(name=name, corner=corner, temp_C=temp, vdd_V=vdd, chop=chop, rc=rc)
    try:
        names, arr = parse_raw(HERE/"decks"/f"{name}.raw")
        t, vo, vn1, vin, vch, ivdd = [arr[:,i] for i in range(6)]
        def seg(t1,t2):
            m=(t>=t1)&(t<=t2); return vo[m]
        pre = seg(10e-6,19.9e-6); post = seg(35e-6,39.9e-6)
        res["out_pre_mean_V"]=float(pre.mean()); res["out_pre_pp_mV"]=float((pre.max()-pre.min())*1e3)
        res["out_post_mean_V"]=float(post.mean()); res["out_post_pp_mV"]=float((post.max()-post.min())*1e3)
        res["offset_inref_uV_pre"]=(float(pre.mean())-1.65)/max(res.get("step_gain",8),1e-9)*1e6 if False else (float(pre.mean())-1.65)/8*1e6
        res["step_gain"]=abs(float(post.mean()-pre.mean()))/step_v
        # settling: last time after 20u where |vo-post_mean|>0.1% of step (160uV) and >1% (1.6mV)
        for frac,lab in ((0.01,"settle_1pct_us"),(0.001,"settle_0p1pct_us")):
            thr=frac*abs(float(post.mean()-pre.mean()))
            bad=np.where((t>20e-6)&(np.abs(vo-post.mean())>thr))[0]
            res[lab]=float((t[bad[-1]]-20e-6)*1e6) if len(bad) else 0.0
        res["idd_mean_uA"]=float(-ivdd.mean()*1e6)
        res["power_mW"]=float(-ivdd.mean()*vdd*1e3)
        res["out_min_V"]=float(vo.min()); res["out_max_V"]=float(vo.max())
    except Exception as e:
        res["parse_error"]=repr(e)
    p=HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    return res

def pga_bypass_dc(name):
    # gain1 mode Rf=10k Cf=20p, vin DC sweep 1.65+-0.30 (201mVpk headroom), tt
    deck = pga_header(name, "typical", 27, 3.3) + f"""
Vchop chop 0 3.3
Vchopb chop_b 0 0
Vin vin 0 1.65
Rin vin n1 10k
Rf out n1 10k
Cf out n1 20p
Cl out 0 2p
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop
.control
dc Vin 1.35 1.95 0.005
set filetype=ascii
write {HERE}/decks/{name}.raw v(out) v(n1) i(vdd)
.endc
.end
"""
    rc,out = run_ngspice(name, deck)
    res=dict(name=name, rc=rc, mode="gain1_Rf10k_dc_sweep")
    try:
        names,arr = parse_raw(HERE/"decks"/f"{name}.raw")
        vin,vo = arr[:,0],arr[:,1]
        for dv in (0.020,0.100,0.201,0.250,0.300):
            for sgn in (1,-1):
                v=float(np.interp(1.65+sgn*dv, vin, vo))
                res[f"out_at_{sgn*dv:+.3f}V"]=v
                res[f"gain_err_pct_{sgn*dv:+.3f}V"]=((v-1.65)/(-sgn*dv)-1)*100
        res["idd_uA_at_vcm"]=float(-np.interp(1.65,vin,arr[:,3])*1e6)
    except Exception as e:
        res["parse_error"]=repr(e)
    p=HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    return res

# ---------- chopper ablation (mission008 typ27_D deck variants) ----------
def chop_extract(raw):
    names, arr = parse_raw(raw); idx={n:i for i,n in enumerate(names)}; t=arr[:,0]
    at=lambda node,ts: float(np.interp(ts,t,arr[:,idx[node]]))
    T_NS=1220.7031; T=T_NS*1e-9
    vs=[at("v(out)",n*T+1140e-9) for n in range(12)]
    dx=[(x-0.2*math.copysign(1,x))*1e6 for x in np.diff(vs)[3:]]
    pair=[(dx[i]+dx[i+1])/2 for i in range(0,8,2)]
    # zero-signal variant: raw diffs pair avg (no 0.2 subtraction)
    dx0=[x*1e6 for x in np.diff(vs)[3:]]
    pair0=[(dx0[i]+dx0[i+1])/2 for i in range(0,8,2)]
    asym=[(at("v(xota.nd1c)",(T_NS-38+k*T_NS)*1e-9-5e-9)
           -at("v(xota.nd2c)",(T_NS-38+k*T_NS)*1e-9-5e-9))*1e3 for k in range(2,6)]
    m=(t>4*T)&(t<11*T); nb=arr[m,idx["v(nb_cascn)"]]
    return dict(pair_avg_uv=pair, pair_mean_uv=sum(pair)/len(pair),
        pair0_mean_uv=sum(pair0)/len(pair0), pair0_uv=pair0,
        ripple_pk_mv=max(abs(dx[i]-pair[i//2]) for i in range(8))/1000.0,
        asym_mean_mV=sum(asym)/len(asym), nb_mean_V=float(nb.mean()),
        nb_pkpk_mV=float((nb.max()-nb.min())*1000), out_samples_V=vs)

def chop_variant(name, corner="typical", temp=27, vdd=3.3, mods=()):
    body=_src.replace("typ27_D", name)
    body=re.sub(r"\.lib (\S+) typical", rf".lib \1 {corner}", body)
    body=re.sub(r"\.options temp=27", f".options temp={temp}", body)
    body=re.sub(r"Vdd vdd 0 [\d.]+", f"Vdd vdd 0 {vdd}", body)
    for pat,repl in mods:
        body2=re.sub(pat,repl,body)
        assert body2!=body, f"mod no-op {pat}"
        body=body2
    body=re.sub(r"write \S+\.raw", f"write {HERE}/decks/{name}.raw", body)
    rc,out=run_ngspice(name, body)
    res=dict(name=name,corner=corner,temp_C=temp,vdd_V=vdd,rc=rc)
    try: res.update(chop_extract(HERE/"decks"/f"{name}.raw"))
    except Exception as e: res["parse_error"]=repr(e)
    p=HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    return res

# chop source lines in SRC are long PWLs; replace whole line by prefix
def kill_chop(body_mods):
    return body_mods
CHOP_OFF=[(r"Vchop chop 0 PWL\(.*\)\n","Vchop chop 0 3.3\n"),
          (r"Vchopb chop_b 0 PWL\(.*\)\n","Vchopb chop_b 0 0\n")]
# branch-chop only: input switches fixed phase0 -> tie g1=inp g2=inn by
# forcing Swi controls: replace Swi lines with direct shorts via 0V sources? use resistors 0.001
INPUT_FIXED=[(r"Swi1 inp g1 chop 0 swchop\nSwi2 inn g1 chop_b 0 swchop\nSwi3 inn g2 chop 0 swchop\nSwi4 inp g2 chop_b 0 swchop\n",
              "Rwi1 inp g1 0.001\nRwi3 inn g2 0.001\n")]
BRANCH_FIXED=[(r"Swa1 nd1a nd1c chop 0 swchop\nSwa2 nd1a nd2c chop_b 0 swchop\nSwa3 nd2a nd2c chop 0 swchop\nSwa4 nd2a nd1c chop_b 0 swchop\nSwb1 nd1b nd1c chop 0 swchop\nSwb2 nd1b nd2c chop_b 0 swchop\nSwb3 nd2b nd2c chop 0 swchop\nSwb4 nd2b nd1c chop_b 0 swchop\n",
               "Rwa1 nd1a nd1c 0.001\nRwa3 nd2a nd2c 0.001\nRwb1 nd1b nd1c 0.001\nRwb3 nd2b nd2c 0.001\n")]
ZERO_SIG=[(r"Vin vin 0 PWL\(.*\)\n","Vin vin 0 1.65\n")]
RON1=[(r"\.model swchop sw\(vt=0\.5 vh=0\.05 ron=100 roff=1e10\)",
       ".model swchop sw(vt=0.5 vh=0.05 ron=1 roff=1e10)")]
BIAS4=[(r"Ipb pb_tail 0 12u","Ipb pb_tail 0 48u"),(r"Inb 0 pb_fold 12u","Inb 0 pb_fold 48u")]
CL10=[(r"Cl out 0 1p","Cl out 0 10p")]
STIFFNB=[(r"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x",
          "Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x\nVnb nb_cascn 0 1.227")]

BATCHES = {
 "pga1": lambda: [pga_acnoise("pga_tt_acnoise","typical",27,3.3)],
 "pga_corners": lambda: list(ThreadPoolExecutor(2).map(lambda a: pga_acnoise(*a),
    [("pga_ssm40_acnoise","ss",-40,3.0),("pga_ff125_acnoise","ff",125,3.6)])),
 "pga_tran": lambda: list(ThreadPoolExecutor(3).map(lambda kw: pga_tran(**kw), [
    dict(name="pga_tt_chop_tran",corner="typical",temp=27,vdd=3.3,chop=True),
    dict(name="pga_tt_nochop_tran",corner="typical",temp=27,vdd=3.3,chop=False),
    dict(name="pga_ssm40_chop_tran",corner="ss",temp=-40,vdd=3.0,chop=True)])),
 "pga_bypass": lambda: [pga_bypass_dc("pga_tt_bypass_gain1_dc")],
 "cappga": lambda: list(ThreadPoolExecutor(3).map(lambda a: pga_cap_acnoise(*a), [
    ("cappga_tt_acnoise","typical",27,3.3),
    ("cappga_ssm40_acnoise","ss",-40,3.0),
    ("cappga_ff125_acnoise","ff",125,3.6)])),
 "cappga_tran": lambda: list(ThreadPoolExecutor(2).map(lambda kw: pga_tran(**kw), [
    dict(name="cappga_tt_chop_tran",corner="typical",temp=27,vdd=3.3,chop=True,cs="8p",cf="1p"),
    dict(name="cappga_tt_bypass201_tran",corner="typical",temp=27,vdd=3.3,chop=True,cs="1p",cf="1p",
         vin_pwl="PWL(0 1.65 19.9u 1.65 20u 1.851 40u 1.851)",step_v=0.201)])),
 "chop1": lambda: list(ThreadPoolExecutor(4).map(lambda a: chop_variant(a[0],mods=a[1]), [
    ("chop_tt_zerosig", ZERO_SIG),
    ("chop_tt_chopoff", CHOP_OFF),
    ("chop_tt_inputonly", BRANCH_FIXED),
    ("chop_tt_branchonly", INPUT_FIXED)])),
 "chop2": lambda: list(ThreadPoolExecutor(4).map(lambda a: chop_variant(a[0],mods=a[1]), [
    ("chop_tt_ron1", RON1),
    ("chop_tt_bias4x", BIAS4),
    ("chop_tt_cl10p", CL10),
    ("chop_tt_stiffnb", STIFFNB)])),
}

if __name__=="__main__":
    batch=sys.argv[1]
    results=BATCHES[batch]()
    out=HERE/f"results_{batch}.json"
    out.write_text(json.dumps(results,indent=1))
    print(json.dumps(results,indent=1))
    print("ledger", len(ledger_load()), "/", CAP)
