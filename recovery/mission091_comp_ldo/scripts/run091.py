#!/usr/bin/env python3
"""Mission091-C: comparator CMFB qualification + LDO light-load PM fix.
Schematic only, no push/layout, production HOLD, gates <=105C.
PHASE=comp_op|comp_kick|comp_mc|ldo_screen|ldo_full|all
Labels [M] measured deck [E] proxy/arithmetic [P] proposal [U] unqualified."""
import subprocess, json, math, os, re, sys
from concurrent.futures import ThreadPoolExecutor
BASE=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery")
OUT=f"{BASE}/mission091_comp_ldo"; NG=os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
PHASE=os.environ.get("PHASE","all")
CORN={"tt27":("typical","bjt_typical","res_typical",27),
      "ss105":("ss","bjt_ss","res_ss",105),
      "ffm40":("ff","bjt_ff","res_ff",-40)}
def hdr(corn,bjt=True,mismatch=0,seed=None):
    lib,bj,res,temp=CORN[corn]
    s=f"m091 {corn}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n.param sw_stat_global=0\n"
    s+=f".lib {PDK}/sm141064.ngspice {lib}\n"
    if bjt: s+=f".lib {PDK}/sm141064.ngspice {bj}\n"
    s+=f".lib {PDK}/sm141064.ngspice {res}\n.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
    if seed is not None: s+=f".options seed={seed}\n"
    return s
def run(name,deck):
    open(f"{OUT}/decks/{name}.spice","w").write(deck)
    r=subprocess.run([NG,"-b",f"{OUT}/decks/{name}.spice"],capture_output=True,text=True,timeout=600)
    open(f"{OUT}/logs/{name}.log","w").write(r.stdout+r.stderr)
    return r.returncode, r.stdout+r.stderr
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
def parse_print(txt):
    d={}
    for m in re.finditer(r"^([vi]\([a-z0-9_]+\))\s*=\s*([-\d.e+]+)",txt,re.M):
        d[m.group(1)]=float(m.group(2))
    return d
def pmap(fn,items):
    with ThreadPoolExecutor(max_workers=3) as ex:
        return list(ex.map(fn,items))

R={"comp_op":[],"comp_loop":[],"comp_kick":[],"comp_mc_dc":[],"comp_mc_tran":[],
   "ldo_screen":[],"ldo_psrr":[],"ldo_loop":[],"ldo_step":[],"ldo_dropout":[]}

# ---------- comparator preamp OP / AC / loop ----------
def preamp_inst(variant):
    if variant=="cmfb": return "Xpre inp inn cp cn vdd 0 vrefcm vo vgaux nb preamp091 {P}\n"
    if variant=="cmfb_half": return "Xpre inp inn cp cn vdd 0 vrefcm vo vgaux nb preamp091 rbias=600k maintm=6 auxm=2 qm=1 {P}\n"
    if variant=="cmfbR": return "Xpre inp inn cp cn vdd 0 vrefcm vo vgaux cm nb preamp091r {P}\n"
    if variant=="open": return "Xpre inp inn cp cn vdd 0 preamp090 {P}\n"
    raise ValueError(variant)
def comp_op(item):
    tag,corn,variant,kw=item
    vdd=kw.get("vdd",3.3); vcm=kw.get("vcm",1.65); vid=kw.get("vid",0.0)
    vrefcm=kw.get("vrefcm",1.65); params=kw.get("params","")
    d=hdr(corn,mismatch=kw.get("mismatch",0),seed=kw.get("seed"))
    d+=f".include {OUT}/src/blocks091.spice\nVdd vdd 0 {vdd}\n"
    d+=f"Vinp inp 0 {vcm+vid/2:g}\nVinn inn 0 {vcm-vid/2:g}\nVrefcm vrefcm 0 {vrefcm}\n"
    d+=preamp_inst(variant).replace("{P}",params)
    if kw.get("bucket",True): d+="Cbp cp 0 1p\nCbn cn 0 1p\n"
    d+=".op\n.control\nrun\nprint v(cp) v(cn) v(vo) v(vgaux) i(vdd)\n.endc\n.end\n"
    if variant=="open": d=d.replace("print v(cp) v(cn) v(vo) v(vgaux) i(vdd)","print v(cp) v(cn) i(vdd)")
    rc,txt=run(tag,d); p=parse_print(txt)
    rec={"deck":tag,"rc":rc,"corner":corn,"variant":variant,"kw":{k:v for k,v in kw.items() if k!='seed'},
         "seed":kw.get("seed")}
    if "v(cp)" in p:
        rec.update({"cm_V":(p["v(cp)"]+p["v(cn)"])/2,"diff_V":p["v(cp)"]-p["v(cn)"],
                    "vo_V":p.get("v(vo)"),"vgaux_V":p.get("v(vgaux)"),
                    "idd_uA":-p["i(vdd)"]*1e6})
    R["comp_op"].append(rec); print(tag,rec.get("cm_V"),rec.get("diff_V"),rec.get("idd_uA"),flush=True)
    return rec

def comp_loop(item):
    tag,corn,ccomp,bucket=item
    d=hdr(corn)+f".include {OUT}/src/blocks091.spice\nVdd vdd 0 3.3\n"
    d+="Vinp inp 0 1.65\nVinn inn 0 1.65\nVrefcm vrefcm 0 1.65\n"
    # break divider->vgaux: internal rd1/rd2 made negligible, external divider+inj
    d+=f"Xpre inp inn cp cn vdd 0 vrefcm vo vgaux nb preamp091 ccomp={ccomp} rd1=1g rd2=1g\n"
    d+="Rd1 vo vgauxx 800k\nRd2 vgauxx nb 200k\nVinj vgauxx vgaux DC 0 AC 1\n"
    if bucket: d+="Cbp cp 0 1p\nCbn cn 0 1p\n"
    d+=".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv vr(vgauxx) vi(vgauxx) vr(vgaux) vi(vgaux)\n.endc\n.end\n"
    rc,_=run(tag,d); rows=readcsv(tag); pts=[]
    for r in rows:
        if r[0]<=0: continue
        a,b,c,dd=r[1],r[3],r[5],r[7]; den=c*c+dd*dd
        if den==0: continue
        tr=-(a*c+b*dd)/den; ti=-(b*c-a*dd)/den
        pts.append((r[0],abs(complex(tr,ti)),math.degrees(math.atan2(ti,tr))))
    ugb=pm=None
    for i in range(1,len(pts)):
        if pts[i-1][1]>=1>pts[i][1]:
            f0,m0,p0=pts[i-1]; f1,m1,p1=pts[i]; t=math.log(m0)/math.log(m0/m1)
            ugb=f0*(f1/f0)**t; pm=180+(p0+(p1-p0)*t); break
    rec={"deck":tag,"rc":rc,"corner":corn,"ccomp":ccomp,"bucket":bucket,
         "T0_dB":20*math.log10(pts[0][1]) if pts else None,"ugb_Hz":ugb,"pm_deg":pm}
    R["comp_loop"].append(rec); print(tag,rec,flush=True); return rec

def preamp_ac(item):
    tag,corn,variant=item
    d=hdr(corn)+f".include {OUT}/src/blocks091.spice\nVdd vdd 0 3.3\n"
    d+="Vinp inp 0 DC 1.65 AC 0.5\nVinn inn 0 DC 1.65 AC -0.5\nVrefcm vrefcm 0 1.65\n"
    d+=preamp_inst(variant).replace("{P}","")
    d+="Cbp cp 0 1p\nCbn cn 0 1p\n.ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv vm(cp,cn) vp(cp,cn)\nprint v(cp) v(cn)\n.endc\n.end\n"
    rc,txt=run(tag,d); rows=readcsv(tag); p=parse_print(txt)
    pts=[(r[0],r[1]) for r in rows if r[0]>0]; g0=pts[0][1] if pts else None; bw=None
    for f,g in pts:
        if g<g0/math.sqrt(2): bw=f; break
    rec={"deck":tag,"rc":rc,"corner":corn,"variant":variant,"gain_dB_LF":20*math.log10(g0) if g0 else None,
         "gain_LF":g0,"bw_Hz":bw,"cm_V":(p["v(cp)"]+p["v(cn)"])/2 if "v(cp)" in p else None}
    R["comp_op"].append(rec); print(tag,rec,flush=True); return rec

# ---------- comparator kick tran ----------
def comp_tran_deck(corn,variant,vid=0.005,vcm=1.65,rhold=None,mismatch=0,seed=None,stop="1.7u",step="0.5n"):
    d=hdr(corn,mismatch=mismatch,seed=seed)
    d+=f".include {OUT}/src/blocks091.spice\nVdd vdd 0 3.3\nCinp inp 0 2p\nCinn inn 0 2p\n"
    d+=f".ic v(inp)={vcm+vid/2:g} v(inn)={vcm-vid/2:g}\n"
    if rhold: d+=f"Vp vhp 0 {vcm+vid/2:g}\nVn vhn 0 {vcm-vid/2:g}\nRp inp vhp {rhold:g}\nRn inn vhn {rhold:g}\n"
    d+="Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n 0.4u 10u)\nVclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 0.4u 10u)\n"
    d+="Vpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\nVrefcm vrefcm 0 1.65\n"
    cp,cn="inp","inn"
    if variant!="base":
        var=variant.replace("_b1p","")
        d+=preamp_inst(var).replace("{P}","")
        if variant.endswith("_b1p"): d+="Cbp cp 0 1p\nCbn cn 0 1p\n"
        cp,cn="cp","cn"
    d+=f"Xcmp {cp} {cn} outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 va vb comp091\n"
    d+=f"Clp outp 0 20f\nClb outb 0 20f\n.ic v(outp)=3.3 v(outb)=3.3\n.tran {step} {stop}\n.control\nrun\nset filetype=ascii\n"
    return d
def comp_kick(item):
    tag,corn,variant,kw=item; vid=kw.get("vid",0.005); vcm=kw.get("vcm",1.65)
    d=comp_tran_deck(corn,variant,vid=vid,vcm=vcm,rhold=kw.get("rhold"))
    d+=f"wrdata {OUT}/raw/{tag}.csv v(inp) v(inn) v(outp) v(outb) i(vdd) v(cp) v(cn)\n.endc\n.end\n"
    if variant=="base": d=d.replace(" v(cp) v(cn)","")
    rc,_=run(tag,d); rows=readcsv(tag)
    ev=[r for r in rows if r[0]>=0.5e-6]
    if not ev:
        rec={"deck":tag,"rc":rc,"error":"no rows"}; R["comp_kick"].append(rec); print(tag,rec); return rec
    cm=[(r[1]+r[3])/2-vcm for r in ev]; diff=[(r[1]-r[3])-vid for r in ev]
    def at(tus,arr): return min(zip([r[0] for r in ev],arr),key=lambda x:abs(x[0]-tus*1e-6))[1]
    delay=None
    for r in ev:
        if r[0]>=0.52e-6 and abs(r[5]-r[7])>1.0: delay=(r[0]-0.52e-6)*1e9; break
    en=sum(-r[9]*3.3*0.5e-9 for r in rows if 0.5e-6<=r[0]<=1.1e-6)
    pre=[-r[9] for r in rows if 0.40e-6<=r[0]<=0.49e-6]
    rec={"deck":tag,"rc":rc,"corner":corn,"variant":variant,"vid_mV":vid*1e3,"vcm":vcm,
         "rhold":kw.get("rhold"),"cm_peak_mV":max(cm)*1e3,"cm_min_mV":min(cm)*1e3,
         "cm_pp_mV":(max(cm)-min(cm))*1e3,"diff_peak_abs_mV":max(abs(x) for x in diff)*1e3,
         "cm_at_0.9us_mV":at(0.9,cm)*1e3,"delay_ns":delay,"energy_pJ":en*1e12,
         "idd_static_uA":sum(pre)/len(pre)*1e6 if pre else None,
         "correct":bool((at(0.90,[r[5]-r[7] for r in ev])>0)==(vid>0)),
         "out_diff_0.9us_V":at(0.90,[r[5]-r[7] for r in ev])}
    if variant!="base" and len(ev[0])>12:
        cpm=[(r[11]+r[13])/2 for r in ev]
        rec["preamp_cm_pre_V"]=cpm[0]; rec["preamp_cm_min_V"]=min(cpm); rec["preamp_cm_max_V"]=max(cpm)
    R["comp_kick"].append(rec); print(tag,{k:rec[k] for k in
        ["cm_peak_mV","cm_pp_mV","diff_peak_abs_mV","delay_ns","idd_static_uA","correct"]},flush=True)
    return rec

# ---------- offset MC ----------
def mc_dc(item):
    seed,variant=item
    rec=comp_op((f"mcdc_{variant}_s{seed}","tt27",variant,
                 {"mismatch":1,"seed":seed,"vid":0.0}))
    rec2={"seed":seed,"variant":variant,"cm_V":rec.get("cm_V"),"diff_V":rec.get("diff_V"),
          "idd_uA":rec.get("idd_uA")}
    R["comp_mc_dc"].append(rec2); return rec2
def mc_tran_seed(item):
    seed,variant=item; lo,hi=-4e-3,4e-3
    for it in range(6):
        vid=(lo+hi)/2; tag=f"mct_{variant}_s{seed}_i{it}"
        d=comp_tran_deck("tt27",variant,vid=vid,mismatch=1,seed=seed,stop="0.95u",step="1n")
        d+=f"wrdata {OUT}/raw/{tag}.csv v(outp) v(outb)\n.endc\n.end\n"
        rc,_=run(tag,d); rows=readcsv(tag)
        od=min(rows,key=lambda r:abs(r[0]-0.90e-6))[1]-min(rows,key=lambda r:abs(r[0]-0.90e-6))[3] if rows else 0
        if od>0: hi=vid
        else: lo=vid
    rec={"seed":seed,"variant":variant,"vos_mV":-(lo+hi)/2*1e3,"bracket_mV":[lo*1e3,hi*1e3]}
    R["comp_mc_tran"].append(rec); print("mct",rec,flush=True); return rec

# ---------- LDO ----------
def ldo_deck(corn,iload,variant=None,ac_vdd=1,ac_vref=0):
    v=variant or {}; d=hdr(corn,bjt=False)
    for f in ["mission049_adc_bias/blocks049.spice","mission051_iter/blocks051.spice",
              "mission054_iter/blocks054.spice","mission091_comp_ldo/src/blocks091.spice"]:
        d+=f".include {BASE}/{f}\n"
    d+=f"Vdd vdd 0 DC 3.3 AC {ac_vdd}\n"
    ks=v.get("kscale",0.5); vea="vdd"; vpass="vdd"
    if "rpre" in v:
        vpass="vpre"; d+=f"Rpre vdd vpre {v['rpre']:g}\nCpre vpre 0 {v['cpre']}\n"
    d+=f"Xbias {vea} 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}\nVref vref 0 DC 1.216 AC {ac_vref}\n"
    params=(f"cc={v.get('cc','5p')} rz={v.get('rz','5k')} cff={v.get('cff','10p')} "
            f"cfb={v.get('cfb','1p')} ibuf={v.get('ibuf','50u')} passm={v.get('passm',200)} "
            f"bufm={v.get('bufm',8)} rg={v.get('rg','0.01')} cfo={v.get('cfo','0.01p')}")
    d+=f"Xldo vref out vdd 0 pb_tail pb_fold nb_cascn {vea} {vpass} fb fbx ldo091 {params}\n"
    d+="Rfb fb fbx 0.01\n"
    d+=f"Iload out 0 {iload}\nCout oc 0 {v.get('cout','33n')}\nResr out oc {v.get('esr',0.5)}\n"
    if v.get("bleed_r"): d+=f"Rbleed out 0 {v['bleed_r']:g}\n"
    d+="Dclamp 0 out dmod\n.model dmod d(is=1e-14)\n"
    return d
GB={"cout":"100n","kscale":2,"ibuf":"200u","bufm":32,"rpre":10,"cpre":"100n"}
RC={"cout":"100n","rpre":10,"cpre":"100n"}
def ldo_ac(tag,corn,il,variant,dec=20):
    # PSRR (vdd AC) + peaking (vref AC) + loop injection, 3 decks
    out={}
    d=ldo_deck(corn,il,variant)+f".ac dec {dec} 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}_psrr.csv vm(out)\nprint v(out) i(vdd)\n.endc\n.end\n"
    rc,txt=run(tag+"_psrr",d); rows=readcsv(tag+"_psrr"); p=parse_print(txt)
    pts=[(r[0],-20*math.log10(max(r[1],1e-12))) for r in rows if r[0]>0]
    if pts:
        band=[q for q in pts if 100<=q[0]<=1e7]; mn=min(band,key=lambda x:x[1])
        def at(f): return min(pts,key=lambda x:abs(math.log10(x[0]/f)))[1]
        out.update({"psrr_100k_dB":at(1e5),"psrr_819k_dB":at(819200),
                    "psrr_min_dB":mn[1],"f_min_Hz":mn[0],
                    "vout_V":p.get("v(out)"),"idd_uA":-p["i(vdd)"]*1e6 if "i(vdd)" in p else None})
    d=ldo_deck(corn,il,variant,ac_vdd=0,ac_vref=1)+f".ac dec {dec} 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}_peak.csv vm(out)\n.endc\n.end\n"
    run(tag+"_peak",d); rows=readcsv(tag+"_peak")
    pts=[(r[0],20*math.log10(max(r[1],1e-12))) for r in rows if r[0]>0]
    if pts:
        lf=pts[0][1]; band=[q for q in pts if q[0]>=100]; pk=max(band,key=lambda x:x[1])
        out.update({"cl_gain_LF_dB":lf,"cl_peak_dB_rel":pk[1]-lf,"f_peak_Hz":pk[0]})
    d=ldo_deck(corn,il,variant,ac_vdd=0).replace("Rfb fb fbx 0.01\n","Vinj fb fbx DC 0 AC 1\n")
    d+=f".ac dec {dec} 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}_loop.csv vr(fbx) vi(fbx) vr(fb) vi(fb)\n.endc\n.end\n"
    run(tag+"_loop",d); rows=readcsv(tag+"_loop"); pts=[]
    for r in rows:
        if r[0]<=0: continue
        a,b,c,dd=r[1],r[3],r[5],r[7]; den=c*c+dd*dd
        if den==0: continue
        tr=-(a*c+b*dd)/den; ti=-(b*c-a*dd)/den
        pts.append((r[0],abs(complex(tr,ti)),math.degrees(math.atan2(ti,tr))))
    ugb=pm=None; cross=[]
    for i in range(1,len(pts)):
        if pts[i-1][1]>=1>pts[i][1]:
            f0,m0,p0=pts[i-1]; f1,m1,p1=pts[i]; t=math.log(m0)/math.log(m0/m1)
            cross.append((f0*(f1/f0)**t,180+(p0+(p1-p0)*t)))
    if cross: ugb,pm=cross[0]
    out.update({"loop_T0_dB":20*math.log10(pts[0][1]) if pts else None,
                "ugb_Hz":ugb,"pm_deg":pm,"n_cross":len(cross),
                "crossings":[[c[0],c[1]] for c in cross]})
    rec={"deck":tag,"corner":corn,"iload":il,"variant":variant,**out}
    print(tag,{k:(round(v,2) if isinstance(v,float) else v) for k,v in out.items()
               if k in["psrr_min_dB","pm_deg","ugb_Hz","cl_peak_dB_rel","idd_uA"]},flush=True)
    return rec
def ldo_screen_item(item):
    name,v=item; rec=ldo_ac(f"ldos_tt27_il0.1m_{name}","tt27","0.1m",v,dec=10)
    rec["name"]=name; R["ldo_screen"].append(rec); return rec
def ldo_full_item(item):
    name,v,corn,il=item; rec=ldo_ac(f"ldo_{corn}_il{il}_{name}",corn,il,v,dec=20)
    rec["name"]=name; R["ldo_psrr"].append(rec); return rec
def ldo_step(item):
    name,v,corn,dirn=item; tag=f"step_{corn}_{name}_{dirn}"
    d=ldo_deck(corn,"0.1m",v,ac_vdd=0)
    pulse="PULSE(0.1m 5m 2u 10n 10n 8u 20u)" if dirn=="up" else "PULSE(5m 0.1m 2u 10n 10n 8u 20u)"
    d=d.replace("Iload out 0 0.1m\n",f"Iload out 0 {pulse}\n")
    d+=".tran 10n 12u\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv v(out)\n.endc\n.end\n"
    rc,_=run(tag,d); rows=readcsv(tag)
    pre=[r[1] for r in rows if r[0]<1.9e-6]; v0=sum(pre[-20:])/len(pre[-20:]) if pre else None
    ev=[r for r in rows if r[0]>=2e-6]
    fin=[r[1] for r in rows if 9e-6<r[0]<10e-6]; vf=sum(fin)/len(fin) if fin else v0
    last=[r[0] for r in ev if abs(r[1]-vf)>0.010]
    rec={"deck":tag,"rc":rc,"corner":corn,"name":name,"dir":dirn,"vout_pre_V":v0,"vout_final_V":vf,
         "dip_mV":(min(r[1] for r in ev)-v0)*1e3,"overshoot_mV":(max(r[1] for r in ev)-v0)*1e3,
         "settle10mV_us":(max(last)-2e-6)*1e6 if last else 0.0}
    R["ldo_step"].append(rec); print(tag,rec,flush=True); return rec
def ldo_dropout(item):
    name,v,corn=item; tag=f"drop_{corn}_{name}"
    d=ldo_deck(corn,"5m",v,ac_vdd=0)+".dc Vdd 3.3 2.3 -0.02\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv v(out) i(vdd)\n.endc\n.end\n"
    rc,_=run(tag,d); rows=readcsv(tag); pts=[(r[0],r[1],-r[3]) for r in rows]
    vnom=pts[0][1] if pts else None; vdrop=None
    for vv,vo,_ in pts:
        if vo<vnom-0.05: vdrop=vv; break
    rec={"deck":tag,"rc":rc,"corner":corn,"name":name,"vout_3.3V":vnom,
         "idd_5m_uA":pts[0][2]*1e6 if pts else None,
         "vout_at_2.7":min(pts,key=lambda x:abs(x[0]-2.7))[1] if pts else None,
         "vout_at_2.6":min(pts,key=lambda x:abs(x[0]-2.6))[1] if pts else None,
         "vdd_at_50mV_droop":vdrop}
    R["ldo_dropout"].append(rec); print(tag,rec,flush=True); return rec

def save(suffix):
    json.dump(R,open(f"{OUT}/results/results091_{suffix}.json","w"),indent=1)
    print("SAVED",suffix,{k:len(v) for k,v in R.items() if v})

if PHASE in ("comp_op","all"):
    items=[]
    for corn in ["tt27","ss105","ffm40"]:
        items.append((f"op_{corn}_cmfb",corn,"cmfb",{}))
        items.append((f"op_{corn}_cmfbR",corn,"cmfbR",{}))
        items.append((f"op_{corn}_open",corn,"open",{}))
    for rl in ["132k","198k"]:
        items.append((f"op_tt27_cmfb_r{rl}","tt27","cmfb",{"params":f"rload={rl}"}))
        items.append((f"op_tt27_cmfbR_r{rl}","tt27","cmfbR",{"params":f"rload={rl}"}))
        items.append((f"op_tt27_open_r{rl}","tt27","open",{"params":f"rload={rl}"}))
        items.append((f"op_ss105_cmfb_r{rl}","ss105","cmfb",{"params":f"rload={rl}"}))
        items.append((f"op_ffm40_cmfb_r{rl}","ffm40","cmfb",{"params":f"rload={rl}"}))
    items+=[
        ("op_tt27_cmfb_half","tt27","cmfb_half",{}),
        ("op_ss105_cmfb_half","ss105","cmfb_half",{}),
        ("op_tt27_cmfb_vdd3.0","tt27","cmfb",{"vdd":3.0}),
        ("op_tt27_cmfb_vdd3.6","tt27","cmfb",{"vdd":3.6}),
        ("op_tt27_cmfb_vdd3.0_ref1.5","tt27","cmfb",{"vdd":3.0,"vrefcm":1.5}),
        ("op_tt27_cmfb_vcm1.2","tt27","cmfb",{"vcm":1.2}),
        ("op_tt27_cmfb_vcm2.1","tt27","cmfb",{"vcm":2.1}),
        ("op_ss105_cmfb_vcm1.2","ss105","cmfb",{"vcm":1.2}),
        ("op_ss105_cmfb_vcm2.1","ss105","cmfb",{"vcm":2.1}),
        ("op_tt27_cmfb_vid50m","tt27","cmfb",{"vid":0.05}),
        ("op_tt27_cmfb_vid5m","tt27","cmfb",{"vid":0.005}),
        ("op_tt27_cmfb_nobucket","tt27","cmfb",{"bucket":False}),
    ]
    pmap(comp_op,items)
    pmap(comp_loop,[(f"loop_{c}_cc{cc}{'_nb' if not b else ''}",c,cc,b)
                    for c in ["tt27","ss105","ffm40"] for cc,b in [("5p",True),("10p",True),("20p",True),("10p",False)]])
    pmap(preamp_ac,[(f"ac_{c}_{v}",c,v) for c in ["tt27","ss105","ffm40"] for v in ["cmfb","open"]])
    save("comp_op")

if PHASE in ("comp_kick","all"):
    items=[]
    for corn in ["tt27","ss105","ffm40"]:
        for var in ["cmfb_b1p","cmfb","cmfbR_b1p"]:
            items.append((f"kick_{corn}_{var}",corn,var,{}))
    items+=[
        ("kick_tt27_open_b1p","tt27","open_b1p",{}),
        ("kick_tt27_base","tt27","base",{}),
        ("kick_tt27_cmfb_b1p_vid1m","tt27","cmfb_b1p",{"vid":0.001}),
        ("kick_ss105_cmfb_b1p_vid1m","ss105","cmfb_b1p",{"vid":0.001}),
        ("kick_tt27_cmfb_b1p_vid-5m","tt27","cmfb_b1p",{"vid":-0.005}),
        ("kick_ss105_cmfb_b1p_vid-5m","ss105","cmfb_b1p",{"vid":-0.005}),
        ("kick_tt27_cmfb_b1p_vcm1.2","tt27","cmfb_b1p",{"vcm":1.2}),
        ("kick_tt27_cmfb_b1p_vcm2.1","tt27","cmfb_b1p",{"vcm":2.1}),
        ("kick_ss105_cmfb_b1p_vcm1.2","ss105","cmfb_b1p",{"vcm":1.2}),
        ("kick_ss105_cmfb_b1p_vcm2.1","ss105","cmfb_b1p",{"vcm":2.1}),
        ("kick_tt27_cmfb_b1p_r100k","tt27","cmfb_b1p",{"rhold":100e3}),
        ("kick_ss105_cmfb_b1p_r100k","ss105","cmfb_b1p",{"rhold":100e3}),
        ("kick_tt27_cmfb_half_b1p","tt27","cmfb_half_b1p",{}),
        ("kick_ss105_cmfb_half_b1p","ss105","cmfb_half_b1p",{}),
    ]
    pmap(comp_kick,items); save("comp_kick")

if PHASE in ("comp_mc","all"):
    pmap(mc_dc,[(s,"cmfb") for s in range(1,31)])
    pmap(mc_dc,[(s,"open") for s in range(1,31)])
    save("comp_mc_dc")
    pmap(mc_tran_seed,[(s,"cmfb_b1p") for s in range(1,13)])
    pmap(mc_tran_seed,[(s,"base") for s in range(1,13)])
    save("comp_mc")

if PHASE in ("ldo_screen","all"):
    def G(**kw): d=dict(GB); d.update(kw); return d
    screen=[
        ("gb_rc",G()),("rc",dict(RC)),
        ("gb_cc10",G(cc="10p")),("gb_cc20",G(cc="20p")),("gb_cc2",G(cc="2p")),
        ("gb_rz1k",G(rz="1k")),("gb_rz20k",G(rz="20k")),
        ("gb_cfb5",G(cfb="5p")),("gb_cfb10",G(cfb="10p")),("gb_cfb0",G(cfb="0.01p")),
        ("gb_esr2",G(esr=2)),("gb_esr5",G(esr=5)),("gb_esr0.1",G(esr=0.1)),
        ("gb_bleed0.2m",G(bleed_r=12500)),("gb_bleed0.5m",G(bleed_r=5000)),
        ("gb_bleed1m",G(bleed_r=2500)),
        ("gb_ibuf400",G(ibuf="400u",bufm=64)),
        ("gb_pass100",G(passm=100)),("gb_pass400",G(passm=400)),
        ("gb_rg100",G(rg="100")),("gb_cfo1p",G(cfo="1p")),
        ("gb_cc10_bleed0.5m",G(cc="10p",bleed_r=5000)),
        ("gb_cc10_cfb5",G(cc="10p",cfb="5p")),
        ("gb_cc10_esr2",G(cc="10p",esr=2)),
        ("rc_cc10",dict(RC,cc="10p")),("rc_bleed0.5m",dict(RC,bleed_r=5000)),
    ]
    pmap(ldo_screen_item,screen); save("ldo_screen")

if PHASE in ("ldo_screen2",):
    def G(**kw): d=dict(GB); d.update(kw); return d
    screen=[
        ("gb_cc2_rz20k",G(cc="2p",rz="20k")),
        ("gb_cc2_esr2",G(cc="2p",esr=2)),
        ("gb_rz20k_esr2",G(rz="20k",esr=2)),
        ("gb_cc2_rz20k_esr2",G(cc="2p",rz="20k",esr=2)),
        ("gb_bleed0.2m_esr2",G(bleed_r=12500,esr=2)),
        ("gb_bleed0.2m_cc2_rz20k",G(bleed_r=12500,cc="2p",rz="20k")),
        ("gb_cc3",G(cc="3p")),("gb_rz10k",G(rz="10k")),
        ("gb_cfb2",G(cfb="2p")),("gb_cc2_cfb2",G(cc="2p",cfb="2p")),
        ("gb_esr3",G(esr=3)),("gb_bleed0.35m",G(bleed_r=7143)),
    ]
    pmap(ldo_screen_item,screen); save("ldo_screen2")

if PHASE in ("comp_extra",):
    items=[]
    for rl in ["132k","198k"]:
        items.append((f"op_tt27_cmfb_half_r{rl}","tt27","cmfb_half",{"params":f"rload={rl}"}))
        items.append((f"op_ss105_cmfb_half_r{rl}","ss105","cmfb_half",{"params":f"rload={rl}"}))
    pmap(comp_op,items)
    pmap(comp_loop,[(f"loop_{c}_cc15p",c,"15p",True) for c in ["tt27","ss105","ffm40"]])
    save("comp_extra")

if PHASE in ("ldo_full","all"):
    # winners filled from screen via env WINNERS json file if present
    winners=[("gb_rc",GB)]
    wf=f"{OUT}/results/winners.json"
    if os.path.exists(wf): winners=[(n,v) for n,v in json.load(open(wf))]
    items=[]
    for name,v in winners:
        for corn in ["tt27","ss105","ffm40"]:
            for il in ["0.05m","0.1m","0.5m","1m","5m"]:
                items.append((name,v,corn,il))
    pmap(ldo_full_item,items)
    pmap(ldo_step,[(n,v,c,d) for n,v in winners for c in ["tt27","ss105"] for d in ["up","down"]])
    pmap(ldo_dropout,[(n,v,c) for n,v in winners for c in ["tt27","ss105","ffm40"]])
    # Iq at zero load
    pmap(ldo_full_item,[(n,v,"tt27","0") for n,v in winners])
    def iq(item):
        n,v,corn,il=item; tag=f"iq_{corn}_il{il}_{n}"
        d=ldo_deck(corn,il,v,ac_vdd=0)+".op\n.control\nrun\nprint v(out) i(vdd)\n.endc\n.end\n"
        rc,txt=run(tag,d); p=parse_print(txt)
        rec={"deck":tag,"corner":corn,"name":n,"iload":il,"vout_V":p.get("v(out)"),
             "idd_uA":-p["i(vdd)"]*1e6 if "i(vdd)" in p else None}
        R["ldo_dropout"].append(rec); print(tag,rec,flush=True); return rec
    pmap(iq,[(n,v,c,il) for n,v in winners for c in ["tt27","ss105","ffm40"] for il in ["0","0.1m","5m"]])
    save("ldo_full")
print("DONE",PHASE)
