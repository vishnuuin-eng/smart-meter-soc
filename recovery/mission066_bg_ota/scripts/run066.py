#!/usr/bin/env python3
"""Mission066-B: BG curvature+notch, OTA ks1.10 PVT reverify. Measured vs estimate labelled in summary."""
import subprocess,re,json,math,pathlib
import numpy as np
M=pathlib.Path(__file__).parent.parent; REC=M.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
PDK=str(pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks","logs","results","src"): (M/d).mkdir(exist_ok=True)
def run(name,deck):
    (M/f"decks/{name}.spice").write_text(deck)
    r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=900)
    (M/f"logs/{name}.log").write_text(r.stdout+r.stderr); return r.stdout+r.stderr
def hdr(lib,temp,fnoi=0):
    return (f"m066\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
      f".param fnoicor={fnoi}\n.lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice bjt_{lib}\n"
      f".lib {PDK}/sm141064.ngspice res_{lib}\n.lib {PDK}/sm141064.ngspice mimcap_{lib}\n"
      f".options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n")
LIB={"tt":"typical","ss":"ss","ff":"ff"}
res={}

# ---------- 1. BG analytic curvature (data: mission061 final_op_donly, measured OP) ----------
data=json.load(open(REC/"mission061_bg/results/final_op_donly.json"))
rows={}
for r in data: rows.setdefault(r["corner"],[]).append((r["temp"],r["v(vref)"]))
bg={}
fits={}
for c,pts in rows.items():
    pts=sorted(set(pts)); T=np.array([x[0] for x in pts],float); V=np.array([x[1] for x in pts])
    cf=np.polyfit(T-25,V,2)  # V = cf0*(T-25)^2+cf1*(T-25)+cf2
    fits[c]=cf
    resid=V-np.polyval(cf,T-25)
    bg[c]=dict(pts=pts,quad_uV_K2=float(cf[0]*1e6),lin_uV_K_at25=float(cf[1]*1e6),v25_fit=float(cf[2]),
               fit_resid_max_uV=float(np.max(np.abs(resid))*1e6),fit_resid_rms_uV=float(np.sqrt(np.mean(resid**2))*1e6),
               raw_box_ppmK=float((V.max()-V.min())/1.216/145*1e6))
c_nom=float(np.mean([fits[c][0] for c in fits]))  # negative
def trim_eval(T,V):
    """single PTAT trim: subtract k*(T+273.15), k chosen V(25)=1.216 exactly (Ge/065 method)"""
    v25=float(np.interp(25,T,V)); k=(v25-1.216)/298.15; Vt=V-k*(T+273.15)
    return dict(trim_k_uV_K=float(k*1e6),max_err_mV=float(np.max(np.abs(Vt-1.216))*1e3),
                box_ppmK=float((Vt.max()-Vt.min())/1.216/145*1e6),
                err_mV={str(int(t)):round(float((v-1.216)*1e3),3) for t,v in zip(T,Vt)})
for c,pts in rows.items():
    T=np.array([x[0] for x in sorted(set(pts))],float); V=np.array([x[1] for x in sorted(set(pts))])
    bg[c]["no_curv_trim"]=trim_eval(T,V)
    # ideal fixed-ratio curvature: add -c_nom*(T-25)^2 (c_nom<0 => raises extremes)
    bg[c]["ideal_curv_trim"]=trim_eval(T,V-c_nom*(T-25)**2)
    # per-corner exact curvature (upper bound)
    bg[c]["exact_curv_trim"]=trim_eval(T,V-fits[c][0]*(T-25)**2)
    # realistic TlnT shape: g(T)= (TK*ln(TK/298.15)-(TK-298.15)); Vbe curvature ~ -eta*Vt/T *... shape approx quad;
    # fit amplitude a (per corner, LSQ) for correction +a*g(T), a>0; then fixed a = tt amplitude for all
    TK=T+273.15; g=TK*np.log(TK/298.15)-(TK-298.15)
    a=float(np.dot(g,-(V-np.polyval([0,fits[c][1],fits[c][2]],T-25)))/np.dot(g,g)) if False else None
    # amplitude from quad term: LSQ a*g ~= -cf0*(T-25)^2
    a=float(np.dot(g,-fits[c][0]*(T-25)**2)/np.dot(g,g))
    bg[c]["tlnt_amp_uV_K"]=a*1e6
    bg[c]["tlnt_own_trim"]=trim_eval(T,V+a*g)
a_tt=bg["tt"]["tlnt_amp_uV_K"]*1e-6
for c,pts in rows.items():
    T=np.array([x[0] for x in sorted(set(pts))],float); V=np.array([x[1] for x in sorted(set(pts))])
    TK=T+273.15; g=TK*np.log(TK/298.15)-(TK-298.15)
    bg[c]["tlnt_fixed_tt_trim"]=trim_eval(T,V+a_tt*g)
    # correction-ratio error sensitivity on ideal curvature
    for e in (0.05,0.10,0.20):
        bg[c][f"curv_ratio_err_{int(e*100)}pct_trim"]=trim_eval(T,V-(1+e)*c_nom*(T-25)**2)
# correction current sizing (ESTIMATE): dV/dI at vref node = R2+Vt/Iq3; R2 from (Vref-Vbe)/Icore
R2est=(1.216-0.712)/5.5e-6; dVdI=R2est+0.0257/5.5e-6
icurv={str(t):float(-c_nom*(t-25)**2/dVdI*1e9) for t in (-40,0,25,60,85,105)}  # nA
bg["_sizing_est"]=dict(c_nom_uV_K2=c_nom*1e6,R2_est_kohm=R2est/1e3,dVdI_est_kohm=dVdI/1e3,
    Icurv_nA=icurv,Icurv_max_pct_Icore=float(max(icurv.values())/5500*100),
    parent_mismatch_note="Icurv max ~27nA =0.5% of 5.5uA core; if generated as difference of ~5.5uA PTAT/CTAT parents, 0.5% parent mismatch = whole correction; parents must be scaled down (e.g. /10 => 0.55uA, 0.5% =2.75nA =10% curv err) or ratio-trimmed",
    curv_err_from_parent_mismatch={f"parent_{p}uA_mis_{m}pct":float(p*1e3*m/100/max(icurv.values())*100) for p in (5.5,0.55) for m in (0.2,0.5,1.0)})
res["bg_analytic"]=bg; print("BG analytic done",flush=True)

# ---------- 2. BG transistor core + behavioral curvature current (OP) ----------
LOADS="""Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1
Rref vref 0 100meg
Cvref vref 0 47p
"""
BGINC=f".include {REC}/mission061_bg/src/bgcompact.spice\n.include {REC}/mission061_bg/src/bg061.spice\n"
bgt={}
for c in ("tt","ss","ff"):
  for temp in (-40,0,25,60,85,105):
    for mode in ("base","curv"):
        ic=-c_nom*(temp-25)**2/dVdI if mode=="curv" else 0.0
        name=f"bg_{mode}_{c}{temp}"
        deck=hdr(LIB[c],temp)+BGINC+(f"Vdd vdd 0 3.3\nXbg vdd 0 vref ibp ibn icp1 icn2 bg061_donly\n{LOADS}"
          f"Icurv vdd vref {ic:.6g}\n.nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36\n"
          f".control\nop\nprint v(vref) i(vdd)\n.endc\n.end\n")
        out=run(name,deck)
        mv=re.search(r'v\(vref\)\s*=\s*([-+.\deE]+)',out); mi=re.search(r'i\(vdd\)\s*=\s*([-+.\deE]+)',out)
        bgt[name]=dict(vref=float(mv.group(1)) if mv else None,idd_uA=round(-float(mi.group(1))*1e6,1) if mi else None,icurv_nA=round(ic*1e9,2))
    print("bg tran",c,flush=True)
# trim-eval transistor curv data
for c in ("tt","ss","ff"):
    for mode in ("base","curv"):
        T=np.array([-40,0,25,60,85,105],float); V=np.array([bgt[f"bg_{mode}_{c}{int(t)}"]["vref"] for t in T])
        bgt[f"{c}_{mode}_trim"]=trim_eval(T,V)
res["bg_transistor_behav_curv"]=bgt

# ---------- 3. In-loop synchronous notch: transistor variant + behavioral mismatch ----------
src=(REC/"mission061_bg/src/bg061.spice").read_text()
m=re.search(r'(\.subckt bg061_chop.*?\.ends bg061_chop)',src,re.S); chop=m.group(1)
for cs in ("0.1p","0.5p","1p"):
    var=chop.replace("bg061_chop","bg066_chop_notch")
    var=var.replace("XCpg pg vdd cap_mim_2f0_m3m4_noshield c_length=50u c_width=30u",
      "XCpg pg vdd cap_mim_2f0_m3m4_noshield c_length=50u c_width=30u\n"
      f"* 066 in-loop sync notch: Cs sampled pg<->vdd synchronous w/ chop (integrator/comp node pg)\n"
      f"Xswn pg clk ncs vss nfet_03v3 w=1u l=1u m=1 par=1\nCsn ncs vdd {cs}\n")
    assert "Csn" in var
    (M/f"src/bg066_notch_{cs}.spice").write_text(var+"\n")
def bg_chop_tran(name,lib,temp,notch_cs=None):
    inc=BGINC+(f".include {M}/src/bg066_notch_{notch_cs}.spice\n" if notch_cs else "")
    sub="bg066_chop_notch" if notch_cs else "bg061_chop"
    deck=hdr(lib,temp)+inc+(f"Vdd vdd 0 3.3\nVclk clk 0 PULSE(0 3.3 5u 2n 2n 5u 10u)\nVclkb clkb 0 PULSE(3.3 0 5u 2n 2n 5u 10u)\n"
      f"Xbg vdd 0 vref ibp ibn icp1 icn2 clk clkb {sub} chopw=1u\n{LOADS}"
      f".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36\n.tran 50n 300u 0 50n\n"
      f".meas tran vavg avg v(vref) from=200u to=300u\n.meas tran vmax max v(vref) from=200u to=300u\n"
      f".meas tran vmin min v(vref) from=200u to=300u\n.meas tran idd avg i(vdd) from=200u to=300u\n.end\n")
    out=run(name,deck); d={}
    for k in ("vavg","vmax","vmin","idd"):
        mm=re.search(rf'^{k}\s*=\s*([-+.\deE]+)',out,re.M); d[k]=float(mm.group(1)) if mm else None
    if d["vmax"] is not None: d["ripple_uVpp"]=round((d["vmax"]-d["vmin"])*1e6,1)
    return d
notch={}
notch["base_tt25"]=bg_chop_tran("notch_base_tt25","typical",25)
for cs in ("0.1p","0.5p","1p"):
    notch[f"cs{cs}_tt25"]=bg_chop_tran(f"notch_cs{cs}_tt25","typical",25,cs); print("notch",cs,notch[f"cs{cs}_tt25"],flush=True)
best=min(("0.1p","0.5p","1p"),key=lambda cs:notch[f"cs{cs}_tt25"].get("ripple_uVpp",1e9))
notch["best_cs_tt25"]=best
for c,temp in (("ss",105),("ff",-40)):
    notch[f"base_{c}{temp}"]=bg_chop_tran(f"notch_base_{c}{temp}",LIB[c],temp)
    notch[f"cs{best}_{c}{temp}"]=bg_chop_tran(f"notch_cs{best}_{c}{temp}",LIB[c],temp,best)
    print("notch corner",c,flush=True)
# behavioral synchronous-averaging mismatch (estimate, Ge notch ideal)
beh={}
for mm_ in (0.001,0.01,0.05):
    resid=0.5*(1-(1+mm_))  # fraction of ripple amplitude A
    beh[f"mismatch_{mm_*100}pct"]=dict(resid_frac_of_A=abs(resid),atten_dB=round(20*math.log10(abs(resid)),1) if resid else None)
notch["behavioral_mismatch_est"]=beh
res["bg_notch"]=notch

# ---------- 4. OTA ks PVT AC (RC flat, 063b method) + settling + noise ----------
RC=str(REC/"mission063_batch2/evidence/rc_allx1.0.spice")
OTAINC=f".include {REC}/mission055_layout/src/blocks049.spice\n.include {RC}\n"
DUT=("Xota 0 vdd nd1c na nb_cascn nd2c out nd1b pb_fold nd2b nt nd1a inp nd2a out pb_tail nb no OTA_I055_FLAT\n"
     "Rnf1 nd1a nd1b 0.01\nRnf2 nd2a nd2b 0.01\nRnc1 nd1c nd1a 0.01\nRnc2 nd2c nd2a 0.01\n")
ota={}
for c in ("tt","ss","ff"):
  for temp in (-40,27,105):
    for ks in (1.0,1.10):
        name=f"ota_ac_{c}{temp}_ks{ks}"
        deck=hdr(LIB[c],temp)+OTAINC+(f"Vdd vdd 0 3.3\nXbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}\n"
          f"Vin inp 0 DC 1.65 AC 1\n{DUT}Cl out 0 3p\n.control\nop\nprint i(vdd) v(out)\n"
          f"ac dec 100 10 500meg\nset filetype=ascii\nwrdata {M}/results/{name}.csv vm(out) vp(out)\n.endc\n.end\n")
        out=run(name,deck)
        rows=[list(map(float,l.split())) for l in (M/f"results/{name}.csv").read_text().splitlines() if l.strip()]
        pts=[]
        for row in rows:
            H=complex(row[1]*math.cos(row[3]),row[1]*math.sin(row[3])); T_=H/(1-H)
            pts.append((row[0],abs(T_),math.degrees(math.atan2(T_.imag,T_.real))))
        ugb=pm=None
        for (f1,a1,p1),(f2,a2,p2) in zip(pts,pts[1:]):
            if a1>=1>=a2:
                t=math.log(a1)/math.log(a1/a2); ugb=f1*(f2/f1)**t; pm=180+p1+(p2-p1)*t; break
        H0=complex(rows[0][1]*math.cos(rows[0][3]),rows[0][1]*math.sin(rows[0][3]))
        idd=re.search(r'i\(vdd\)\s*=\s*([-+.\deE]+)',out)
        ota[name]=dict(gain_dB=round(20*math.log10(abs(H0/(1-H0))),2),ugb_MHz=round(ugb/1e6,3),
                       pm_deg=round(pm,1),idd_uA=round(-float(idd.group(1))*1e6,1))
    print("ota ac",c,flush=True)
res["ota_ac_rc"]=ota
# settling: unity follower step 1.55->1.75V at 1u, Cl3p
stl={}
for c in ("tt","ss","ff"):
  for temp in (-40,27,105):
    for ks in (1.0,1.10):
        name=f"ota_settle_{c}{temp}_ks{ks}"
        deck=hdr(LIB[c],temp)+OTAINC+(f"Vdd vdd 0 3.3\nXbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}\n"
          f"Vin inp 0 PULSE(1.55 1.75 1u 1n 1n 2u 4u)\n{DUT}Cl out 0 3p\n"
          f".tran 0.5n 2.5u 0 0.5n\n.control\nrun\nset filetype=ascii\nwrdata {M}/results/{name}.csv v(out) v(inp)\n.endc\n.end\n")
        run(name,deck)
        rows=[list(map(float,l.split())) for l in (M/f"results/{name}.csv").read_text().splitlines() if l.strip()]
        # rows: t vout t vin
        fin=np.mean([r[1] for r in rows if r[0]>2.3e-6])
        d=dict(final_V=float(fin),err_final_mV=float((fin-1.75)*1e3))
        for tol,label in ((2e-3,"t_1pct_ns"),(2e-4,"t_0p1pct_ns"),(2e-5,"t_0p01pct_ns")):  # of 200mV step
            tt_=None
            # last time |err|>tol after step, +1 sample
            bad=[r[0] for r in rows if r[0]>=1e-6 and abs(r[1]-fin)>tol]
            d[label]=round((max(bad)-1e-6)*1e9,1) if bad else 0.0
        # slew: max dv/dt in first 200ns
        seg=[r for r in rows if 1e-6<=r[0]<=1.2e-6]
        d["slew_V_us"]=round(max(abs(seg[i+1][1]-seg[i][1])/(seg[i+1][0]-seg[i][0]) for i in range(len(seg)-1))/1e6,2) if len(seg)>1 else None
        stl[name]=d
    print("ota settle",c,flush=True)
res["ota_settling"]=stl
# noise: follower, onoise bands, fnoicor 0/1 (unchopped ota_I; label)
noi={}
for c,temp in (("tt",27),("ss",105)):
  for ks in (1.0,1.10):
    for fnoi in (0,1):
        name=f"ota_noise_{c}{temp}_ks{ks}_f{fnoi}"; d={}
        for f1,f2 in ((1,500),(10,500),(1,10000)):
            deck=hdr(LIB[c],temp,fnoi)+OTAINC+(f"Vdd vdd 0 3.3\nXbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}\n"
              f"Vin inp 0 DC 1.65 AC 1\n{DUT}Cl out 0 3p\n.noise v(out) vin dec 20 {f1} {f2}\n"
              f".control\nrun\nprint onoise_total\n.endc\n.end\n")
            out=run(f"{name}_{f1}_{f2}",deck)
            mm=re.search(r'onoise_total\s*=\s*([-+.\deE]+)',out)
            d[f"uVrms_{f1}_{f2}"]=round(float(mm.group(1))*1e6,3) if mm else None
        noi[name]=d; print("noise",name,d,flush=True)
res["ota_noise_unchopped"]=noi
json.dump(res,open(M/"results/results066.json","w"),indent=1)
print("RUN066_DONE")
