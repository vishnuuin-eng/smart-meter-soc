#!/usr/bin/env python3
"""Mission090 workstream C: comparator kickback + LDO PSRR.
Schematic only, layout gated, no push, production HOLD, <=105C gates.
PHASE=screen: tt27 screens. PHASE=full: screens + corners/winners/PM/
dropout/step/offset. Decks derived from mission089_aux (comp t2x2,
LDO fp2_cout33). Labels [M] measured deck, [E] proxy/arithmetic."""
import subprocess, json, math, os, sys
BASE=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery")
OUT=f"{BASE}/mission090_comp_ldo"; NG=os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
PHASE=os.environ.get("PHASE","full")
CORN={"tt27":("typical","bjt_typical","res_typical",27),
      "ss105":("ss","bjt_ss","res_ss",105),
      "ffm40":("ff","bjt_ff","res_ff",-40)}
def hdr(corn,bjt=True):
    lib,bj,res,temp=CORN[corn]
    s=f"m090 {corn}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
    s+=f".lib {PDK}/sm141064.ngspice {lib}\n"
    if bjt: s+=f".lib {PDK}/sm141064.ngspice {bj}\n"
    s+=f".lib {PDK}/sm141064.ngspice {res}\n.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
    return s
def run(name,deck):
    open(f"{OUT}/decks/{name}.spice","w").write(deck)
    r=subprocess.run([NG,"-b",f"{OUT}/decks/{name}.spice"],capture_output=True,text=True,timeout=300)
    open(f"{OUT}/logs/{name}.log","w").write(r.stdout+r.stderr)
    return r.returncode
def readcsv(name):
    rows=[]
    try:
        for line in open(f"{OUT}/raw/{name}.csv"):
            p=line.split()
            if len(p)>=2:
                try: rows.append([float(x) for x in p])
                except ValueError: pass
    except FileNotFoundError: pass
    return rows

results={"comp":[],"ldo":[],"ldo_loop":[],"ldo_dropout":[],"ldo_step":[],"comp_offset":[],"preamp_ac":[]}

# ---------------- Comparator ----------------
# source node inp/inn: Cnode to gnd (+bucket), optional Rhold Thevenin
# proxy [E] to ideal Vcm+-Vid/2. Variants: base/inm/casc/iso/preamp.
def comp_deck(corn,variant,vid=0.005,cnode=2e-12,rhold=None,extra=""):
    h=hdr(corn)
    d=h+f".include {BASE}/mission090_comp_ldo/src/blocks090.spice\n"
    d+=f"Vdd vdd 0 3.3\nCinp inp 0 {cnode:g}\nCinn inn 0 {cnode:g}\n"
    d+=f".ic v(inp)={1.65+vid/2:g} v(inn)={1.65-vid/2:g}\n"
    if rhold is not None:
        d+=f"Vp vhp 0 {1.65+vid/2:g}\nVn vhn 0 {1.65-vid/2:g}\nRp inp vhp {rhold:g}\nRn inn vhn {rhold:g}\n"
    iso = variant.startswith("iso")
    w1="15n" if iso else "0.4u"
    d+=f"Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n {w1} 10u)\nVclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 0.4u 10u)\n"
    d+="Vpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\n"
    cp,cn="inp","inn"
    if variant.startswith("preamp"):
        itail,rload,inm="20u","165k",8
        if "it40" in variant: itail,rload="40u","82.5k"
        if "inm16" in variant: inm=16
        d+=f"Xpre inp inn cp cn vdd 0 preamp090 itail={itail} rload={rload} inm={inm}\n"
        if "b1p" in variant: d+="Cbp cp 0 1p\nCbn cn 0 1p\n"
        cp,cn="cp","cn"
    if variant.startswith("casc"):
        pbc={"casc12":1.2,"casc15":1.5,"casc18":1.8}.get(variant,1.5)
        d+=f"Vpbc pbc 0 {pbc}\nXcmp {cp} {cn} outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 va vb pbc comp090c\n"
    elif variant.startswith("inm"):
        inm=int(variant[3])
        d+=f"Xcmp {cp} {cn} outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 va vb comp090 inm={inm}\n"
    else:
        d+=f"Xcmp {cp} {cn} outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 va vb comp090\n"
    if iso:
        ch={"iso_h0":None,"iso_h200f":"200f","iso_h1p":"1p"}.get(variant,"1p")
        if ch: d+=f"Cha va 0 {ch}\nChb vb 0 {ch}\n"
    d+=extra
    d+="Clp outp 0 20f\nClb outb 0 20f\n.ic v(outp)=3.3 v(outb)=3.3\n.tran 0.5n 1.7u\n.control\nrun\nset filetype=ascii\n"
    return d
def comp_run(tag,corn,variant,**kw):
    d=comp_deck(corn,variant,**kw)
    d+=f"wrdata {OUT}/raw/{tag}.csv v(inp) v(inn) v(outp) v(outb) i(vdd)\n.endc\n.end\n"
    rc=run(tag,d); rows=readcsv(tag)
    vid=kw.get("vid",0.005)
    ev=[r for r in rows if r[0]>=0.5e-6]
    if not ev:
        rec={"deck":tag,"rc":rc,"error":"no rows"}; results["comp"].append(rec); print(tag,rec); return rec
    cm=[(r[1]+r[3])/2-1.65 for r in ev]; diff=[(r[1]-r[3])-vid for r in ev]
    def at(tus,arr): return min(zip([r[0] for r in ev],arr),key=lambda x:abs(x[0]-tus*1e-6))[1]
    delay=None
    for r in ev:
        if r[0]>=0.52e-6 and abs(r[5]-r[7])>1.0: delay=(r[0]-0.52e-6)*1e9; break
    # energy 0.5-1.1us from i(vdd) (col 9), static idd 0.40-0.49us
    en=sum(-r[9]*3.3*0.5e-9 for r in rows if 0.5e-6<=r[0]<=1.1e-6)
    pre=[-r[9] for r in rows if 0.40e-6<=r[0]<=0.49e-6]
    rec={"deck":tag,"rc":rc,"corner":corn,"variant":variant,"vid_mV":vid*1e3,
         "cnode_pF":kw.get("cnode",2e-12)*1e12,"rhold_ohm":kw.get("rhold"),
         "cm_peak_mV":max(cm)*1e3,"cm_min_mV":min(cm)*1e3,
         "diff_peak_abs_mV":max(abs(x) for x in diff)*1e3,
         "cm_at_0.9us_mV":at(0.9,cm)*1e3,"diff_at_0.9us_mV":at(0.9,diff)*1e3,
         "delay_ns_to_1Vdiff":delay,"energy_pJ_0.5_1.1us":en*1e12,
         "idd_static_uA":(sum(pre)/len(pre)*1e6 if pre else None),
         "correct":bool((at(0.90,[r[5]-r[7] for r in ev])>0)==(vid>0)) if vid!=0 else None,
         "out_diff_0.9us_V":at(0.90,[r[5]-r[7] for r in ev])}
    results["comp"].append(rec); print(tag,{k:rec[k] for k in
        ["cm_peak_mV","diff_peak_abs_mV","cm_at_0.9us_mV","delay_ns_to_1Vdiff","energy_pJ_0.5_1.1us","idd_static_uA","correct"]})
    return rec

screen_comp=[
 ("base",{}),("base", {"cnode":5e-12}),("base",{"cnode":10e-12}),
 ("base",{"rhold":10e3}),("base",{"rhold":100e3}),
 ("inm1",{}),("inm2",{}),("inm2",{"cnode":5e-12}),
 ("casc12",{}),("casc15",{}),("casc18",{}),("casc15",{"rhold":10e3}),
 ("iso_h0",{}),("iso_h200f",{}),("iso_h1p",{}),("iso_h1p",{"rhold":10e3}),
 ("preamp",{}),("preamp_b1p",{}),("preamp",{"cnode":5e-12}),
 ("preamp",{"rhold":10e3}),("preamp_it40",{}),("preamp_inm16",{}),
]
_scr=json.load(open(f"{OUT}/results/results090_screen.json")) if PHASE=="full" and os.path.exists(f"{OUT}/results/results090_screen.json") else None
if _scr: results["comp"]+=_scr["comp"]
for var,kw in ([] if _scr else screen_comp):
    suf=""
    if kw.get("cnode"): suf+=f"_c{kw['cnode']*1e12:g}p"
    if kw.get("rhold"): suf+=f"_r{kw['rhold']/1e3:g}k"
    comp_run(f"comp_tt27_{var}{suf}","tt27",var,**kw)

# ---------------- LDO ----------------
# variant dict keys: cout,esr,cff,cc,rz,cfb,ibuf,bufm,passm,kscale,
# cascode+vbc, rpre+cpre (pass-supply RC), rea+cea (EA-supply RC),
# prereg+coutpre (cascaded ldo090 2.9V), gainboost via ks/ibuf/bufm
def ldo_deck(corn,iload,variant=None,ac=True):
    v=variant or {}
    h=hdr(corn,bjt=False); d=h
    for f in ["mission049_adc_bias/blocks049.spice","mission051_iter/blocks051.spice",
              "mission054_iter/blocks054.spice","mission090_comp_ldo/src/blocks090.spice"]:
        d+=f".include {BASE}/{f}\n"
    d+=f"Vdd vdd 0 DC 3.3 AC {1 if ac else 0}\n"
    ks=v.get("kscale",0.5)
    vea="vdd"; vpass="vdd"
    if "rea" in v:
        vea="vea"; d+=f"Rea vdd vea {v['rea']:g}\nCea vea 0 {v['cea']}\n"
    if "rpre" in v:
        vpass="vpre"; d+=f"Rpre vdd vpre {v['rpre']:g}\nCpre vpre 0 {v['cpre']}\n"
    d+=f"Xbias {vea} 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}\nVref vref 0 1.216\n"
    if v.get("prereg"):
        # pre-regulator: ldo090 r1=1.385M/r2=1M -> 2.90V, own bias ks0.5
        d+="Xbiasp vdd 0 pbt2 pbf2 nbc2 bias049 kscale=0.5\n"
        d+=(f"Xpre vref vpre vdd 0 pbt2 pbf2 nbc2 vdd vdd fbp fbxp ldo090 "
            f"cc=5p rz=5k cff=10p cfb=1p ibuf=50u passm=200 bufm=8 r1=1.385meg r2=1meg\n")
        d+="Rfbp fbp fbxp 0.01\n"
        d+=f"Coutpre opc 0 {v.get('coutpre','33n')}\nResrpre vpre opc 0.5\n"
        vpass="vpre"
        if v.get("prereg_ea"): vea="vpre"
    params=(f"cc={v.get('cc','5p')} rz={v.get('rz','5k')} cff={v.get('cff','10p')} "
            f"cfb={v.get('cfb','1p')} ibuf={v.get('ibuf','50u')} passm={v.get('passm',200)} "
            f"bufm={v.get('bufm',8)} rg=0.01 cfo=0.01p")
    if v.get("cascode"):
        d+=f"Vbc vbc 0 {v.get('vbc',2.0)}\n"
        d+=f"Xldo vref out vdd 0 pb_tail pb_fold nb_cascn {vea} {vpass} fb fbx vbc ldo090c {params} casm={v.get('casm',200)}\n"
    else:
        d+=f"Xldo vref out vdd 0 pb_tail pb_fold nb_cascn {vea} {vpass} fb fbx ldo090 {params}\n"
    d+="Rfb fb fbx 0.01\n"
    d+=f"Iload out 0 {iload}\nCout oc 0 {v.get('cout','33n')}\nResr out oc {v.get('esr',0.5)}\n"
    d+="Dclamp 0 out dmod\n.model dmod d(is=1e-14)\n"
    return d
def ldo_psrr(tag,corn,il,variant=None):
    d=ldo_deck(corn,il,variant)+".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv vm(out) vm(vdd)\nprint v(out)\n.endc\n.end\n"
    rc=run(tag,d); rows=readcsv(tag)
    pts=[(r[0],-20*math.log10(max(r[1],1e-12))) for r in rows if r[0]>0]
    if not pts:
        rec={"deck":tag,"rc":rc,"error":"no rows"}; results["ldo"].append(rec); print(tag,rec); return rec
    def at(f): return min(pts,key=lambda x:abs(math.log10(x[0]/f)))[1]
    band=[p for p in pts if 100<=p[0]<=1e7]; mn=min(band,key=lambda x:x[1])
    rec={"deck":tag,"rc":rc,"corner":corn,"iload":il,"variant":variant or {},
         "psrr_100Hz_dB":at(100),"psrr_10k_dB":at(1e4),"psrr_100k_dB":at(1e5),
         "psrr_819k_dB":at(819200),"psrr_1M_dB":at(1e6),
         "psrr_min_100_10M_dB":mn[1],"f_min_Hz":mn[0]}
    results["ldo"].append(rec); print(tag,{k:round(rec[k],2) if isinstance(rec[k],float) else rec[k]
        for k in ["psrr_100k_dB","psrr_819k_dB","psrr_min_100_10M_dB","f_min_Hz"]})
    return rec

screen_ldo=[
 ("base33",{}),("base100",{"cout":"100n"}),
 ("cff33_100",{"cout":"100n","cff":"33p"}),("cff100_100",{"cout":"100n","cff":"100p"}),
 ("cff220_100",{"cout":"100n","cff":"220p"}),("cff100_33",{"cff":"100p"}),
 ("cas18_100",{"cout":"100n","cascode":1,"vbc":1.8}),
 ("cas20_100",{"cout":"100n","cascode":1,"vbc":2.0}),
 ("cas22_100",{"cout":"100n","cascode":1,"vbc":2.2}),
 ("cas20_33",{"cascode":1,"vbc":2.0}),
 ("rc10_100n_100",{"cout":"100n","rpre":10,"cpre":"100n"}),
 ("rc10_10n_100",{"cout":"100n","rpre":10,"cpre":"10n"}),
 ("rc10_1n_100",{"cout":"100n","rpre":10,"cpre":"1n"}),
 ("rc47_100n_100",{"cout":"100n","rpre":47,"cpre":"100n"}),
 ("rc10_100n_33",{"rpre":10,"cpre":"100n"}),
 ("ea500_1n_100",{"cout":"100n","rea":500,"cea":"1n"}),
 ("ea500_10n_100",{"cout":"100n","rea":500,"cea":"10n"}),
 ("ea2000_10n_100",{"cout":"100n","rea":2000,"cea":"10n"}),
 ("prereg33_100",{"cout":"100n","prereg":1,"coutpre":"33n"}),
 ("prereg33_33",{"prereg":1,"coutpre":"33n"}),
 ("prereg1n_100",{"cout":"100n","prereg":1,"coutpre":"1n"}),
 ("prereg33ea_100",{"cout":"100n","prereg":1,"coutpre":"33n","prereg_ea":1}),
 ("gb_100",{"cout":"100n","kscale":2,"ibuf":"200u","bufm":32}),
 ("gb_33",{"kscale":2,"ibuf":"200u","bufm":32}),
 ("cc2_100",{"cout":"100n","cc":"2p"}),("cc10_100",{"cout":"100n","cc":"10p"}),
 ("rz1k_100",{"cout":"100n","rz":"1k"}),("rz20k_100",{"cout":"100n","rz":"20k"}),
 ("cfb5_100",{"cout":"100n","cfb":"5p"}),("cfb01_100",{"cout":"100n","cfb":"0.1p"}),
 ("cout200p",{"cout":"200p","esr":0.5}),("cout1n",{"cout":"1n"}),
 ("cas20_rc10_100",{"cout":"100n","cascode":1,"vbc":2.0,"rpre":10,"cpre":"100n"}),
 ("gb_rc10_100",{"cout":"100n","kscale":2,"ibuf":"200u","bufm":32,"rpre":10,"cpre":"100n"}),
]
if _scr: results["ldo"]+=_scr["ldo"]
for name,v in ([] if _scr else screen_ldo):
    ldo_psrr(f"ldo_tt27_il5m_{name}","tt27","5m",v)

if PHASE=="screen":
    json.dump(results,open(f"{OUT}/results/results090_screen.json","w"),indent=1)
    print("SCREEN DONE",len(results["comp"]),len(results["ldo"])); sys.exit(0)

# extra screens from screen learnings
for name,v in [("gb_rc10_33",{"kscale":2,"ibuf":"200u","bufm":32,"rpre":10,"cpre":"100n"}),
               ("rc22_100n_100",{"cout":"100n","rpre":22,"cpre":"100n"}),
               ("gb_prereg33_100",{"cout":"100n","kscale":2,"ibuf":"200u","bufm":32,"prereg":1,"coutpre":"33n"})]:
    ldo_psrr(f"ldo_tt27_il5m_{name}","tt27","5m",v)
# ---- Full: winners filled after screen (see REPORT) ----
COMP_WINNERS=[("base",{"cnode":5e-12}),("preamp",{}),("preamp_b1p",{}),
              ("inm1",{}),("inm2",{"cnode":5e-12})]
for corn in ["ss105","ffm40"]:
    for var,kw in COMP_WINNERS:
        suf=f"_c{kw['cnode']*1e12:g}p" if kw.get("cnode") else ""
        comp_run(f"comp_{corn}_{var}{suf}",corn,var,**kw)
    comp_run(f"comp_{corn}_base",corn,"base")
# realistic source Z + small Vid for winners tt/ss
for corn in ["tt27","ss105"]:
    for var,kw in [("preamp",{"rhold":100e3}),("preamp",{"rhold":10e3,"vid":0.001}),
                   ("base",{"cnode":5e-12,"rhold":100e3}),("base",{"cnode":5e-12,"vid":0.001}),
                   ("preamp",{"vid":0.001}),("preamp_b1p",{"vid":0.001})]:
        suf=""
        if kw.get("cnode"): suf+=f"_c{kw['cnode']*1e12:g}p"
        if kw.get("rhold"): suf+=f"_r{kw['rhold']/1e3:g}k"
        if kw.get("vid"): suf+="_vid1m"
        comp_run(f"comp_{corn}_{var}{suf}",corn,var,**kw)
# systematic offset bracket (no mismatch) tt27 float2p
for var in ["base","preamp","inm1"]:
    for vidm in [-2,-1,0.5,1,2]:
        tag=f"off_tt27_{var}_vid{vidm:g}m"
        d=comp_deck("tt27",var,vid=vidm*1e-3)
        d+=f"wrdata {OUT}/raw/{tag}.csv v(inp) v(inn) v(outp) v(outb) i(vdd)\n.endc\n.end\n"
        rc=run(tag,d); rows=readcsv(tag)
        od=min(rows,key=lambda r:abs(r[0]-0.90e-6))[5]-min(rows,key=lambda r:abs(r[0]-0.90e-6))[7] if rows else None
        rec={"deck":tag,"rc":rc,"variant":var,"vid_mV":vidm,"out_diff_0.9us_V":od,
             "correct":bool((od>0)==(vidm>0)) if od is not None else None}
        results["comp_offset"].append(rec); print(tag,rec)
# preamp AC gain/BW + noise (differential out, single-ended ref approx [E])
for corn in ["tt27","ss105","ffm40"]:
    tag=f"preamp_ac_{corn}"
    d=hdr(corn)+f".include {BASE}/mission090_comp_ldo/src/blocks090.spice\n"
    d+="Vdd vdd 0 3.3\nVinp inp 0 DC 1.65 AC 0.5\nVinn inn 0 DC 1.65 AC -0.5\n"
    d+="Xpre inp inn cp cn vdd 0 preamp090 itail=20u rload=165k inm=8\n"
    d+="Cbp cp 0 100f\nCbn cn 0 100f\n.ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv vm(cp,cn) vp(cp,cn) vm(cp) vm(cn)\nprint v(cp) v(cn)\n.endc\n.end\n"
    rc=run(tag,d); rows=readcsv(tag)
    pts=[(r[0],r[1]) for r in rows if r[0]>0]
    g0=pts[0][1] if pts else None
    bw=None
    for f,g in pts:
        if g<g0/math.sqrt(2): bw=f; break
    rec={"deck":tag,"rc":rc,"corner":corn,"gain_dB_LF":20*math.log10(g0) if g0 else None,
         "bw_Hz_-3dB":bw}
    results["preamp_ac"].append(rec); print(tag,rec)

LDO_WINNERS=[("base100",{"cout":"100n"}),
             ("rc10_100n_100",{"cout":"100n","rpre":10,"cpre":"100n"}),
             ("gb_rc10_100",{"cout":"100n","kscale":2,"ibuf":"200u","bufm":32,"rpre":10,"cpre":"100n"}),
             ("gb_rc10_33",{"kscale":2,"ibuf":"200u","bufm":32,"rpre":10,"cpre":"100n"}),
             ("prereg33_100",{"cout":"100n","prereg":1,"coutpre":"33n"})]
for corn in ["ss105","ffm40"]:
    for name,v in LDO_WINNERS:
        ldo_psrr(f"ldo_{corn}_il5m_{name}",corn,"5m",v)
for corn in ["tt27","ss105","ffm40"]:
    for il in ["0.1m","1m"]:
        for name,v in LDO_WINNERS[:3]:
            ldo_psrr(f"ldo_{corn}_il{il}_{name}",corn,il,v)
# loop gain PM (series injection fb/fbx) [E approx: EA in Z >> divider]
def ldo_loop(tag,corn,il,variant):
    d=ldo_deck(corn,il,variant,ac=False)
    d=d.replace("Rfb fb fbx 0.01\n","Vinj fb fbx DC 0 AC 1\n")
    d+=".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv vr(fbx) vi(fbx) vr(fb) vi(fb)\n.endc\n.end\n"
    rc=run(tag,d); rows=readcsv(tag)
    pts=[]
    for r in rows:
        if r[0]<=0: continue
        # T = -V(fbx)/V(fb)
        a,b,c,dd=r[1],r[3],r[5],r[7]
        den=c*c+dd*dd
        if den==0: continue
        tr=-(a*c+b*dd)/den; ti=-(b*c-a*dd)/den
        pts.append((r[0],abs(complex(tr,ti)),math.degrees(math.atan2(ti,tr))))
    ugb=pm=None
    for i in range(1,len(pts)):
        if pts[i-1][1]>=1>pts[i][1]:
            f0,m0,p0=pts[i-1]; f1,m1,p1=pts[i]
            t=math.log(m0)/math.log(m0/m1)
            ugb=f0*(f1/f0)**t; pm=180+(p0+(p1-p0)*t); break
    rec={"deck":tag,"rc":rc,"corner":corn,"iload":il,"variant":variant,
         "loop_gain_LF_dB":20*math.log10(pts[0][1]) if pts else None,
         "ugb_Hz":ugb,"phase_margin_deg":pm}
    results["ldo_loop"].append(rec); print(tag,rec)
for corn in ["tt27","ss105","ffm40"]:
    for name,v in LDO_WINNERS:
        ldo_loop(f"loop_{corn}_il5m_{name}",corn,"5m",v)
for name,v in LDO_WINNERS[:3]:
    ldo_loop(f"loop_tt27_il0.1m_{name}","tt27","0.1m",v)
# dropout DC sweep + idd/vout op
def ldo_dropout(tag,corn,il,variant):
    d=ldo_deck(corn,il,variant,ac=False)
    d+=".dc Vdd 3.3 2.3 -0.02\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd)\n.endc\n.end\n"
    rc=run(tag,d); rows=readcsv(tag)
    pts=[(r[0],r[1],-r[3]) for r in rows]  # vdd, vout, idd
    vnom=pts[0][1] if pts else None
    def vout_at(v): return min(pts,key=lambda x:abs(x[0]-v))[1] if pts else None
    vdrop=None
    for v,vo,_ in pts:
        if vo<vnom-0.05: vdrop=v; break
    rec={"deck":tag,"rc":rc,"corner":corn,"iload":il,"variant":variant,
         "vout_3.3V":vnom,"idd_3.3V_uA":pts[0][2]*1e6 if pts else None,
         "vout_at_vdd2.7":vout_at(2.7),"vout_at_vdd2.6":vout_at(2.6),
         "vdd_at_50mV_droop":vdrop}
    results["ldo_dropout"].append(rec); print(tag,rec)
for corn in ["tt27","ss105","ffm40"]:
    for name,v in LDO_WINNERS[:4]+[("base33",{})]:
        ldo_dropout(f"drop_{corn}_il5m_{name}",corn,"5m",v)
# load step 0.1->5mA
def ldo_step(tag,corn,variant):
    d=ldo_deck(corn,"0.1m",variant,ac=False)
    d=d.replace("Iload out 0 0.1m\n","Iload out 0 PULSE(0.1m 5m 2u 10n 10n 8u 20u)\n")
    d+=".tran 10n 12u\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv v(out)\n.endc\n.end\n"
    rc=run(tag,d); rows=readcsv(tag)
    pre=[r[1] for r in rows if r[0]<1.9e-6]; v0=sum(pre[-20:])/len(pre[-20:]) if pre else None
    ev=[r for r in rows if r[0]>=2e-6]
    dip=min(r[1] for r in ev)-v0 if ev else None
    settle=None
    for r in ev:
        if all(abs(x[1]-(v0-0.0))<0.010 or x[0]>r[0]+2e-6 for x in ev if x[0]>=r[0]):
            pass
    # settle to within 10mV of final (9-10us mean)
    fin=[r[1] for r in rows if 9e-6<r[0]<10e-6]; vf=sum(fin)/len(fin) if fin else v0
    last_out=[r[0] for r in ev if abs(r[1]-vf)>0.010]
    settle=(max(last_out)-2e-6)*1e6 if last_out else 0.0
    rec={"deck":tag,"rc":rc,"corner":corn,"variant":variant,"vout_pre_V":v0,
         "dip_mV":dip*1e3 if dip is not None else None,"settle10mV_us":settle}
    results["ldo_step"].append(rec); print(tag,rec)
for corn in ["tt27","ss105"]:
    for name,v in LDO_WINNERS[:3]:
        ldo_step(f"step_{corn}_{name}",corn,v)

json.dump(results,open(f"{OUT}/results/results090.json","w"),indent=1)
print("DONE",{k:len(v) for k,v in results.items()})
