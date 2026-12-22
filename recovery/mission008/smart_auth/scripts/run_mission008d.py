#!/usr/bin/env python3
"""MISSION008 slice D: real (non-stiff) nb bias for chop-cold + auth/git reconcile data.
Cap: 12 ngspice tran decks (+ cheap OP screens). No reserved gates
(POR42/C35/PhaseB/screen14/foundry/adoption/freeze). No push.
Context: mission007 ideal-nb sweep: PASS 1.45-1.70V, non-monotonic,
target 1.58-1.61V, natural cold nb=1.791V FAIL -852uV.
Design: keep diode-stack topology (mbncs L4 replica of cascode + mbnref
L7.9 replica of fold), lower Vgs sum ~0.195V at ss/-40/3.0V three ways
at equal DC nb~1.596V to discriminate output-impedance (non-stiffness):
 A area:    srcw=5    mcs=72 mref=12  (branch I natural, Z~14.5k, +3269um2)
 D balanced:srcw=2.5  mcs=36 mref=6   (I/2, Z~28k, +1307um2)
 C current: srcw=0.85 mcs=12 mref=2   (I/6, Z~76k, +0um2)
Predeclared predictions:
 P1 cold A/D/C pair-avg all PASS <=500uV and within 150uV of ideal-nb
    interp at 1.596V (~-50uV) -> non-stiffness is second-order.
 P2 A vs C differ <100uV (Z 14.5k vs 76k not decisive at chop rate).
 P3 D srcw +-25% (nb shift ~+-20mV) both PASS, slope sign negative.
 P4 PVT D (typ27/ff125/ss125/ff-40) pair PASS <=500uV each.
 P5 natural-bias controls typ27/ff125 PASS (cold is the only failing corner).
Falsification: any FAIL retained; ff125 nb~0.79V predicted headroom risk.
"""
import json, math, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
REC = HERE.parent.parent
SRC = REC/"mission007/smart_auth/decks/chop_cold_bbm20_idealnb1580.spice"
CAP = 12; ledger = []

BIAS_OP = """.subckt bias_x vdd vss pb_tail pb_fold nb_cascn pb_cascp
Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xmbnr pb_fold pb_fold vss vss nfet_03v3 w=11u l=7.9u m=2 par=2
Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w={srcw}u l=2u m=1 par=1
Xmbncs nb_cascn nb_cascn nx nx nfet_03v3 w=10u l=4u m={mcs} par={mcs}
Xmbnref nx nx vss vss nfet_03v3 w=11u l=7.9u m={mref} par={mref}
Xmbpref px px vdd vdd pfet_03v3 w=10u l=2u m=3 par=3
Xmbpcs pb_cascp pb_cascp px px pfet_03v3 w=10u l=4u m=12 par=12
Xsrcp pb_cascp pb_fold vss vss nfet_03v3 w=11u l=7.9u m=2 par=2
.ends bias_x"""

def op_nb(corner,temp,vdd,srcw,mcs,mref,pert=0.0):
    deck=(f"op\n.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
      f".lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {corner}\n"
      f".options temp={temp}\n"+BIAS_OP.format(srcw=srcw,mcs=mcs,mref=mref)+
      f"\nVdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
      f"Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\nIpert 0 nb_cascn {pert}u\n"
      ".control\nop\nprint v(nb_cascn) v(xbg.nx)\n.endc\n.end\n")
    p=HERE/"decks"/"op_tmp.spice"; p.write_text(deck)
    r=subprocess.run(["ngspice","-b",str(p)],capture_output=True,text=True,timeout=120)
    v=dict(re.findall(r"(v\([\w.]+\))\s*=\s*([-\d.e+]+)",r.stdout))
    return float(v['v(nb_cascn)']), float(v['v(xbg.nx)'])

CANDS={"A_area":(5,72,12),"D_balanced":(2.5,36,6),"C_current":(0.85,12,2),"natural":(5,12,2)}
PVT=[("ss",-40,3.0),("typical",27,3.3),("typical",-40,3.3),("ff",125,3.6),
     ("ss",125,3.0),("ff",-40,3.6),("ss",27,3.0)]

def op_screen():
    out={}
    for name,(s,a,b) in CANDS.items():
        nb,nx=op_nb("ss",-40,3.0,s,a,b); nbp,_=op_nb("ss",-40,3.0,s,a,b,pert=0.5)
        out[name]=dict(srcw=s,mcs=a,mref=b,nb_cold_V=nb,nx_cold_V=nx,
            vgs_cs_V=nb-nx,vgs_ref_V=nx,Z_kohm=(nbp-nb)/0.5e-6/1000,
            diode_area_um2=10*4*a+11*7.9*b,
            nb_pvt={f"{c}/{t}C/{v}V":op_nb(c,t,v,s,a,b)[0] for c,t,v in PVT})
        print(name,round(nb,4),"Z",round(out[name]['Z_kohm'],1),"k",flush=True)
    # sensitivity: D srcw +-25%, +-10% branch-current proxy
    out["D_sensitivity_nb"]={f"srcw{x}":op_nb("ss",-40,3.0,x,36,6)[0]
                             for x in (1.875,2.25,2.5,2.75,3.125)}
    return out

def extract(raw):
    import numpy as np
    txt=raw.read_text(); head,vals=txt.split("Values:",1)
    nv=int([l for l in head.splitlines() if l.startswith("No. Variables")][0].split(":")[1])
    names=[]; inv=False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv=True; continue
        if inv:
            p=l.split()
            if len(p)>=2 and p[0].isdigit(): names.append(p[1])
    arr=np.fromstring(vals,sep=" ").reshape(-1,nv+1)[:,1:]
    idx={n:i for i,n in enumerate(names)}; t=arr[:,0]
    at=lambda node,ts: float(np.interp(ts,t,arr[:,idx[node]]))
    T_NS=1220.7031; T=T_NS*1e-9
    vs=[at("v(out)",n*T+1140e-9) for n in range(12)]
    dx=[(x-0.2*math.copysign(1,x))*1e6 for x in np.diff(vs)[3:]]
    pair=[(dx[i]+dx[i+1])/2 for i in range(0,8,2)]
    asym=[(at("v(xota.nd1c)",(T_NS-38+k*T_NS)*1e-9-5e-9)
           -at("v(xota.nd2c)",(T_NS-38+k*T_NS)*1e-9-5e-9))*1e3 for k in range(2,6)]
    m=(t>4*T)&(t<11*T)
    nb=arr[m,idx["v(nb_cascn)"]]
    return dict(pair_avg_uv=pair,pair_avg_signed_mean_uv=sum(pair)/len(pair),
        pair_avg_absmax_uv=max(abs(x) for x in pair),
        ripple_pk_mv=max(abs(dx[i]-pair[i//2]) for i in range(8))/1000.0,
        asym_mean_mV=sum(asym)/len(asym),
        nb_mean_V=float(nb.mean()),nb_pkpk_mV=float((nb.max()-nb.min())*1000),
        nd1c_mean_V=float(arr[m,idx["v(xota.nd1c)"]].mean()),
        nd2c_mean_V=float(arr[m,idx["v(xota.nd2c)"]].mean()),
        gate_500uv_pass=bool(max(abs(x) for x in pair)<=500))

def run_tran(spec):
    name,corner,temp,vdd,srcw,mcs,mref=spec
    assert len(ledger)<CAP; ledger.append(name)
    body=SRC.read_text()
    body=body.replace("chop_cold_bbm20_idealnb1580",name)
    body=re.sub(r"\.lib (\S+) ss",rf".lib \1 {corner}",body)
    body=re.sub(r"\.options temp=-40",f".options temp={temp}",body)
    body=re.sub(r"Vdd vdd 0 [\d.]+",f"Vdd vdd 0 {vdd}",body)
    # real bias: Xbg drives nb_cascn, remove stiff Vnb, resize stack
    body=body.replace("Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x",
                      "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x")
    body=re.sub(r"Vnb nb_cascn 0 [\d.]+\n","",body)
    body=re.sub(r"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w=[\d.]+u",
                f"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w={srcw}u",body)
    body=re.sub(r"Xmbncs nb_cascn nb_cascn nx nx nfet_03v3 w=10u l=4u m=\d+ par=\d+",
                f"Xmbncs nb_cascn nb_cascn nx nx nfet_03v3 w=10u l=4u m={mcs} par={mcs}",body)
    body=re.sub(r"Xmbnref nx nx vss vss nfet_03v3 w=11u l=7.9u m=\d+ par=\d+",
                f"Xmbnref nx nx vss vss nfet_03v3 w=11u l=7.9u m={mref} par={mref}",body)
    body=re.sub(r"write \S+\.raw",f"write {HERE}/decks/{name}.raw",body)
    deck=HERE/"decks"/f"{name}.spice"; deck.write_text(body)
    t0=time.time()
    r=subprocess.run(["ngspice","-b",str(deck)],capture_output=True,text=True,timeout=900)
    (HERE/"logs"/f"{name}.log").write_text(r.stdout+r.stderr)
    out=extract(HERE/"decks"/f"{name}.raw")
    out.update(corner=corner,temp_C=temp,vdd_V=vdd,srcw=srcw,mcs=mcs,mref=mref,
               wall_s=round(time.time()-t0,1),rc=r.returncode)
    (HERE/"decks"/f"{name}.raw").unlink()
    print(name,round(out["pair_avg_signed_mean_uv"],1),"uV nb",round(out["nb_mean_V"],3),
          "pkpk",round(out["nb_pkpk_mV"],2),"mV asym",round(out["asym_mean_mV"],1),flush=True)
    return name,out

SPECS=[
 ("cold_A_area","ss",-40,3.0,5,72,12),
 ("cold_D_balanced","ss",-40,3.0,2.5,36,6),
 ("cold_C_current","ss",-40,3.0,0.85,12,2),
 ("cold_D_srcw_p25","ss",-40,3.0,3.125,36,6),
 ("cold_D_srcw_m25","ss",-40,3.0,1.875,36,6),
 ("typ27_D","typical",27,3.3,2.5,36,6),
 ("ff125_D","ff",125,3.6,2.5,36,6),
 ("ss125_D","ss",125,3.0,2.5,36,6),
 ("ffm40_D","ff",-40,3.6,2.5,36,6),
 ("typ27_natural","typical",27,3.3,5,12,2),
 ("ff125_natural","ff",125,3.6,5,12,2),
]
if __name__=="__main__":
    ops=op_screen()
    with ThreadPoolExecutor(max_workers=4) as ex:
        tran=dict(ex.map(run_tran,SPECS))
    res=dict(schema="mission008/smart_auth/1.0",tran_cap=CAP,tran_invocations=len(ledger),
             op_screen=ops,tran=tran)
    (HERE/"chop_bias_raw.json").write_text(json.dumps(res,indent=1))
    print("wrote chop_bias_raw.json",len(ledger),"tran decks")
