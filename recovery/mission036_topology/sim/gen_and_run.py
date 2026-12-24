#!/usr/bin/env python3
"""Mission036: area-aware OTA topology candidates, GF180MCU ngspice AC (follower).
Loop gain A = H/(1-H), H=v(out)/v(inp), inn tied to out, inp DC=1.65 AC=1.
Corners: tt27/3.3V typical, ss105/3.0V ss, ff-40/3.6V ff. Cl=3pF total incl comp.
"""
import json, math, os, subprocess, sys
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
DECKS = os.path.join(BASE, "decks"); RAW = os.path.join(BASE, "raw")
os.makedirs(DECKS, exist_ok=True); os.makedirs(RAW, exist_ok=True)
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"

# device: (name, type, d, g, s, b, w_um, l_um, m)  area = w*l*m
def P(name,d,g,s,w,l,m): return (name,"pfet_03v3",d,g,s,s,w,l,m)
def N(name,d,g,s,w,l,m): return (name,"nfet_03v3",d,g,s,s,w,l,m)
def area(devs): return sum(w*l*m for *_,w,l,m in devs)

def bias_fc(it_u, if_u, fold_ref_m=2, nb_scale=1.0, fold_l=8):
    """PMOS tail ref, NMOS fold ref, nb_cascn R+diode generator (baseline style)."""
    # nb_cascn src runs at it/2 via separate pb_bias ref (as in mission033 deck:
    # Xsrcnb gate=pb_tail 12u-ref, OTA tail gate=pb_tail_in 24u-ref)
    devs = [P("Xmbpr","pb_tail","pb_tail","vdd",10,2,1),
            P("Xmbbias","pb_bias","pb_bias","vdd",10,2,1),
            N("Xmbnr","pb_fold","pb_fold","0",10,fold_l,fold_ref_m),
            P("Xsrcnb","nb_cascn","pb_bias","vdd",10,2,1),
            N("Xdnb","nxb","nxb","0",10,8,2 if nb_scale==1 else 1)]
    extra = [f"Ipb pb_tail 0 {it_u}u", f"Ipb2 pb_bias 0 {it_u/2}u", f"Inb 0 pb_fold {if_u}u",
             f"Rnb nb_cascn nxb {45/nb_scale:.0f}k", "Cnb nb_cascn 0 10p"]
    return devs, extra

def fc_core(tail,inp,fold,ncasc,pmir,pcas,in_l=2,fold_l=8,pcas_l=4):
    return [P("Xmtail","nt","pb_tail","vdd",10,2,tail),
            P("Xmp1","nd1","inp","nt",10,in_l,inp),
            P("Xmp2","nd2","out","nt",10,in_l,inp),
            N("Xmnf1","nd1","pb_fold","0",10,fold_l,fold),
            N("Xmnf2","nd2","pb_fold","0",10,fold_l,fold),
            N("Xmnc1","na","nb_cascn","nd1",10,4,ncasc),
            N("Xmnc2","out","nb_cascn","nd2",10,4,ncasc),
            P("Xmpref","nb","nb","vdd",10,2,pmir),
            P("Xmpout","no","nb","vdd",10,2,pmir),
            P("Xmpc1","na","na","nb",10,pcas_l,pcas),
            P("Xmpc2","out","na","no",10,pcas_l,pcas)]

CANDS = {}

# 1 baseline clean029 simplified (no chop switches / clamp caps)
b,e = bias_fc(24,20)
CANDS["1_fc029_base"] = dict(core=fc_core(8,14,11,4,6,24), bias=b, extra=e, cl_pf=3.0, cc_pf=0,
    nodes=["nt","nd1","nd2","na","nb","no","pb_tail","pb_fold","nb_cascn"],
    desc="PMOS-input folded cascode, clean029 sizes, no chop switches")
c1b = {**CANDS["1_fc029_base"], "cm_mode":"vdd2",
    "desc":"SENSITIVITY only: FC029 base with CM=VDD/2 per corner (1.65/1.5/1.8V)"}
CANDS["1b_fc029_cm_vdd2_sens"] = c1b
# 2 shrink ~half fingers/current (same current density)
b,e = bias_fc(8.4,6.3,fold_ref_m=1,nb_scale=0.5,fold_l=6)
CANDS["2_fc_shrink"] = dict(core=fc_core(4,10,6,2,3,12,fold_l=6,pcas_l=3), bias=b, extra=e, cl_pf=3.0, cc_pf=0,
    nodes=["nt","nd1","nd2","na","nb","no","pb_tail","pb_fold","nb_cascn"],
    desc="FC shrink: ~0.5x fingers (input 10f kept), ~0.35x current, fold L6/pcas L3")
# 3 mid ~0.7x
b,e = bias_fc(12,10.5,fold_ref_m=2,nb_scale=0.5,fold_l=6)
CANDS["3_fc_mid"] = dict(core=fc_core(6,10,8,3,4,16,fold_l=6,pcas_l=3), bias=b, extra=e, cl_pf=3.0, cc_pf=0,
    nodes=["nt","nd1","nd2","na","nb","no","pb_tail","pb_fold","nb_cascn"],
    desc="FC mid: ~0.7x fingers, 0.5x current, fold L6/pcas L3")
# 4 two-stage Miller, PMOS input, NMOS mirror load, NMOS CS 2nd stage + PMOS load
#    Cc=1.5pF + Cl=1.5pF = 3pF total incl comp (SPEC_GATES). Rz nulling resistor.
core4 = [P("Xmtail","nt","pb_tail","vdd",10,2,2),
         P("Xmp1","n1","inp","nt",10,4,7),
         P("Xmp2","nd1","out","nt",10,4,7),
         N("Xmn1","n1","nd1","0",10,6,2),
         N("Xmn2","nd1","nd1","0",10,6,2),
         N("Xmndrv","out","n1","0",10,4,10),
         P("Xmpload","out","pb_tail","vdd",10,4,4)]
b4 = [P("Xmbpr","pb_tail","pb_tail","vdd",10,2,1)]
CANDS["4_twostage_miller"] = dict(core=core4, bias=b4, extra=["Ipb pb_tail 0 12u","Rz out nz 1.5k","Cc nz n1 2p"],
    cl_pf=1.0, cc_pf=2.0, nodes=["nt","nd1","n1","pb_tail"],
    desc="Two-stage Miller PMOS-in low-I, Cc2p+Rz1.5k, Cl1p (3p total)")
# 4b sensitivity: same, true Cl=3p external + Cc1.5p (not total-cap fair, honesty check)
c4b = dict(CANDS["4_twostage_miller"]); c4b = {**c4b, "cl_pf":3.0,
    "desc":"SENSITIVITY only: two-stage Cc2p + Cl3p external (5p total)"}
CANDS["4b_twostage_cl3_sens"] = c4b
# 5 telescopic PMOS-in, PMOS cascode, NMOS cascode-mirror load (self-biased)
core5 = [P("Xmtail","nt","pb_tail","vdd",10,2,4),
         P("Xmp1","nd1","inp","nt",10,4,20),
         P("Xmp2","nd2","out","nt",10,4,20),
         P("Xmpc1","na","pb_casc","nd1",10,4,8),
         P("Xmpc2","out","pb_casc","nd2",10,4,8),
         N("Xmnc1","na","na","nx1",10,4,3),
         N("Xmnc2","out","na","nx2",10,4,3),
         N("Xmn1","nx1","nx1","0",10,4,4),
         N("Xmn2","nx2","nx1","0",10,4,4)]
b5 = [P("Xmbpr","pb_tail","pb_tail","vdd",10,2,1),
      N("Xmbnr","pb_fold","pb_fold","0",10,8,2),
      P("Xdpb","pb_casc","pb_casc","nsb",10,4,4),
      N("Xsnkb","pb_casc","pb_fold","0",10,8,2)]
e5 = ["Ipb pb_tail 0 12u","Inb 0 pb_fold 20u","Rpb vdd nsb 65k","Cpb pb_casc 0 10p"]
CANDS["5_telescopic_pmos"] = dict(core=core5, bias=b5, extra=e5, cl_pf=3.0, cc_pf=0,
    nodes=["nt","nd1","nd2","na","nx1","nx2","pb_tail","pb_casc","nsb"],
    desc="Telescopic PMOS-in + PMOS cascode + NMOS cascode mirror load")
# 6 current-mirror OTA: PMOS diff (L4 input for ro) + NMOS cascode mirror load, no PMOS cascode
core6 = [P("Xmtail","nt","pb_tail","vdd",10,2,4),
         P("Xmp1","na","inp","nt",10,6,20),
         P("Xmp2","out","out","nt",10,6,20),
         N("Xmnc1","na","na","nx1",10,4,3),
         N("Xmnc2","out","na","nx2",10,4,3),
         N("Xmn1","nx1","nx1","0",10,6,6),
         N("Xmn2","nx2","nx1","0",10,6,6)]
b6 = [P("Xmbpr","pb_tail","pb_tail","vdd",10,2,1)]
CANDS["6_cmirror_ota"] = dict(core=core6, bias=b6, extra=["Ipb pb_tail 0 12u"], cl_pf=3.0, cc_pf=0,
    nodes=["nt","na","nx1","nx2","pb_tail"],
    desc="PMOS diff 20f L6 + NMOS cascode current-mirror load, low-I")
# 7 NMOS-input folded cascode (mirror image, mid-size: NMOS gm higher, input/tail shrunk)
core7 = [N("Xmtail","nt","nb_tail","0",10,2,4),
         N("Xmn1","nd1","inp","nt",10,2,5),
         N("Xmn2","nd2","out","nt",10,2,5),
         P("Xmpf1","nd1","pb_fold","vdd",10,8,6),
         P("Xmpf2","nd2","pb_fold","vdd",10,8,6),
         P("Xmpc1","na","pb_cascp","nd1",10,4,4),
         P("Xmpc2","out","pb_cascp","nd2",10,4,4),
         N("Xmnref","nb","nb","0",10,2,3),
         N("Xmnout","no","nb","0",10,2,3),
         N("Xmnc1","na","na","nb",10,4,6),
         N("Xmnc2","out","na","no",10,4,6)]
b7 = [N("Xmbnr","nb_tail","nb_tail","0",10,2,1),
      N("Xmbbias","nb_bias","nb_bias","0",10,2,1),
      P("Xmbpr","pb_fold","pb_fold","vdd",10,8,2),
      N("Xsnkb","pb_cascp","nb_bias","0",10,2,1),
      P("Xdpb","nxb","nxb","vdd",10,8,2)]
e7 = ["Inb 0 nb_tail 16u","Inb2 0 nb_bias 8u","Ipb pb_fold 0 16u","Rpb pb_cascp nxb 45k","Cpb pb_cascp 0 10p"]
CANDS["7_nmos_fc"] = dict(core=core7, bias=b7, extra=e7, cl_pf=3.0, cc_pf=0,
    nodes=["nt","nd1","nd2","na","nb","no","nb_tail","pb_fold","pb_cascp"],
    desc="NMOS-input folded cascode, small cascodes, branch-current raised for PM")

CORNERS = [("tt27","typical",27,3.3),("ss105","ss",105,3.0),("ffm40","ff",-40,3.6)]

def deck(name,cfg,corner):
    cn,lib,temp,vdd = corner
    L=[f"{name}_{cn}",
       f".include {PDK}/design.ngspice",
       f".lib {PDK}/sm141064.ngspice {lib}",
       f".options temp={temp}",
       f"Vdd vdd 0 {vdd}"]
    for nm,typ,d,g,s,bd,w,l,m in cfg["bias"]+cfg["core"]:
        L.append(f"{nm} {d} {g} {s} {bd} {typ} w={w}u l={l}u m={m} par={m}")
    L += cfg["extra"]
    cm = vdd/2 if cfg.get("cm_mode")=="vdd2" else 1.65
    prints = ["print i(vdd) v(out)"]
    for i in range(0,len(cfg["nodes"]),4):
        prints.append("print " + " ".join(f"v({n})" for n in cfg["nodes"][i:i+4]))
    L += [f"Vin inp 0 DC {cm} AC 1", f"Cl out 0 {cfg['cl_pf']}p",
          ".ac dec 50 10 500meg",".control","op"] + prints + [
          "run","set filetype=ascii",
          f"write {RAW}/{name}_{cn}.raw v(out) v(inp)",".endc",".end"]
    return "\n".join(L)+"\n"

def parse_raw(path):
    lines=open(path).read().splitlines()
    di=[i for i,l in enumerate(lines) if l.startswith("Values:")][0]
    vals=[];cur=[]
    def pc(s):
        a,b=s.split(","); return complex(float(a),float(b))
    for l in lines[di+1:]:
        p=l.split()
        if not p: continue
        if len(p)==2 and p[0].isdigit():
            if cur: vals.append(cur)
            cur=[pc(p[1])]
        else:
            cur += [pc(x) for x in p]
    if cur: vals.append(cur)
    f=np.array([v[0].real for v in vals]); H=np.array([v[1] for v in vals])
    A=H/(1-H); g=np.abs(A)
    gain=20*math.log10(g[0])
    idx=np.where(g<1)[0]
    if len(idx)==0: return gain,None,None
    i=idx[0]
    lf=np.interp(0,[math.log10(g[i]),math.log10(g[i-1])],[math.log10(f[i]),math.log10(f[i-1])])
    ph=np.interp(lf,[math.log10(f[i-1]),math.log10(f[i])],
                 [np.angle(A[i-1],deg=True),np.angle(A[i],deg=True)])
    # unwrap phase near -180: angle returns (-180,180]; if ph>0 it wrapped
    if ph>0: ph-=360
    return gain,10**lf/1e6,180+ph

def run_one(name,cfg,corner):
    cn=corner[0]; path=os.path.join(DECKS,f"{name}_{cn}.spice")
    open(path,"w").write(deck(name,cfg,corner))
    r=subprocess.run(["ngspice","-b",path],capture_output=True,text=True,timeout=300)
    op={}
    for line in r.stdout.splitlines():
        if "=" in line and ("i(vdd)" in line or line.strip().startswith("v(")):
            k,v=line.split("=",1)
            try: op[k.strip()]=float(v.strip())
            except ValueError: pass
    gain,ugb,pm=parse_raw(os.path.join(RAW,f"{name}_{cn}.raw"))
    idd=-op.get("i(vdd)",float("nan"))*1e3  # mA
    return dict(corner=cn,vdd=corner[3],temp=corner[2],gain_db=round(gain,2),
                ugb_mhz=round(ugb,3) if ugb else None,pm_deg=round(pm,1) if pm is not None else None,
                idd_ma=round(idd,4),power_mw=round(idd*corner[3],4),
                vout_dc=round(op.get("v(out)",float("nan")),4),
                nodes={k:round(v,4) for k,v in op.items() if k.startswith("v(")})

if __name__=="__main__":
    only=sys.argv[1:] or list(CANDS)
    results={}
    for name in only:
        cfg=CANDS[name]
        core_a,bias_a=area(cfg["core"]),area(cfg["bias"])
        cc_a=cfg["cc_pf"]*1000/2.0  # MIM 2fF/um2
        results[name]=dict(desc=cfg["desc"],cl_pf=cfg["cl_pf"],cc_pf=cfg["cc_pf"],
            core_gate_um2=core_a,bias_gate_um2=bias_a,cc_mim_um2=cc_a,
            total_gate_plus_cc_um2=core_a+bias_a+cc_a,
            devices=[dict(name=n,type=t,d=d,g=g,s=s,w_um=w,l_um=l,m=m,gate_um2=w*l*m)
                     for n,t,d,g,s,bd,w,l,m in cfg["core"]],
            bias_devices=[dict(name=n,type=t,d=d,g=g,s=s,w_um=w,l_um=l,m=m,gate_um2=w*l*m)
                     for n,t,d,g,s,bd,w,l,m in cfg["bias"]],
            extra=cfg["extra"],corners={})
        for corner in CORNERS:
            res=run_one(name,cfg,corner)
            results[name]["corners"][corner[0]]=res
            print(f"{name:26s} {corner[0]:6s} gain={res['gain_db']:7.2f}dB UGB={res['ugb_mhz']}MHz "
                  f"PM={res['pm_deg']} IDD={res['idd_ma']}mA P={res['power_mw']}mW Vout={res['vout_dc']} "
                  f"coreA={core_a:.0f} biasA={bias_a:.0f} ccA={cc_a:.0f}",flush=True)
    if not sys.argv[1:]:
        json.dump(results,open(os.path.join(BASE,"results.json"),"w"),indent=2)
        print("wrote results.json")
