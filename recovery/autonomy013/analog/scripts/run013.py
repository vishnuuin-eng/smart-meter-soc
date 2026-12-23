#!/usr/bin/env python3
"""AUTONOMY-013 analog bounded campaigns. Cap 24 ngspice total incl invalid.
Chopper base = mission016 clamp+off50 candidate rebuilt via run016 helpers
(same construction as mission016/mc run_mc016.build_deck) + variant transforms.
PGA base = mission015 packet deck s2 / mission016 t2 timing rebuilt.
No push."""
import json, math, re, subprocess, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent.parent
REC = HERE.parents[1]
sys.path.insert(0, str(REC/"mission016/chopper/scripts"))
import run016 as R16
CAP=24; LEDGER=HERE/"ledger.json"; RESULTS=HERE/"results.json"
NG="/home/hatch/workspace/tools/ngspice/bin/ngspice"
SPEC=dict(R16.CAND, br_ctr_offset_ns=50, mitigation=dict(kind="diode_stack",n=2,w=10,l=0.5))

def ledger(): return json.loads(LEDGER.read_text()) if LEDGER.exists() else []
def save(res):
    prev=json.loads(RESULTS.read_text()) if RESULTS.exists() else []
    prev.append(res); RESULTS.write_text(json.dumps(prev,indent=1))

def run_deck(name, body, kind):
    led=ledger(); assert len(led)<CAP, "CAP24"
    assert all(e["name"]!=name for e in led), name
    (HERE/"decks"/f"{name}.spice").write_text(body)
    t0=time.time()
    try:
        r=subprocess.run([NG,"-b",str(HERE/"decks"/f"{name}.spice")],capture_output=True,text=True,timeout=900)
        rc,out=r.returncode,r.stdout+r.stderr
    except subprocess.TimeoutExpired as e:
        rc,out=-99,(e.stdout or b"").decode(errors="ignore")+"\nTIMEOUT"
    wall=time.time()-t0
    led=ledger(); led.append(dict(n=len(led)+1,name=name,kind=kind,rc=rc,wall_s=round(wall,1)))
    LEDGER.write_text(json.dumps(led,indent=1))
    (HERE/"logs"/f"{name}.log").write_text(out[-8000:])
    print(f"[{len(led)}/{CAP}] {name} rc={rc} {wall:.1f}s",flush=True)
    return rc,out

def chop_body(name, corner_key, mismatch=False, seed=None, variant="base"):
    corner,temp,vdd=R16.CORNERS[corner_key]; spec=SPEC
    body=R16.BASE.replace("chop_tt27_inI2dnb21k",name)
    body=re.sub(r"(\.lib \S+) typical",rf"\1 {corner}",body)
    body=re.sub(r"\.options temp=27",f".options temp={temp}",body)
    body=re.sub(r"Vdd vdd 0 [\d.]+",f"Vdd vdd 0 {vdd}",body)
    body=body.replace("Rnb nb_cascn nx 21k",f"Rnb nb_cascn nx {spec['rnb_k']:g}k",1)
    for old,new in [
        ("Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m=12 par=12",f"Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m=24 par=24"),
        ("Xmpc2 out na no no pfet_03v3 w=10u l=4u m=12 par=12",f"Xmpc2 out na no no pfet_03v3 w=10u l=4u m=24 par=24"),
        ("Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m=3 par=3",f"Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m=6 par=6"),
        ("Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m=3 par=3",f"Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m=6 par=6")]:
        assert old in body,old; body=body.replace(old,new,1)
    body=body.replace(".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b",
                      ".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b")
    for line in re.findall(r"(?:Swi|Swa|Swb)\d .*swchop\n",body): body=body.replace(line,"",1)
    body=body.replace(".ends ota_chop",R16.switch_net(spec)+".ends ota_chop",1)
    body=body.replace("Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b ota_chop",
                      "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b chbr chbr_b ota_chop")
    ip,ipb=R16.pwl_pair(0,vdd,spec["in_edge_ns"],spec["in_gap_ns"])
    bp,bpb=R16.pwl_pair(0,1.6,2,spec["gap_ns"],ctr_ns=R16.CTR_NS+50)
    body=re.sub(r"(?m)^Vchop chop 0 PWL\(.*\)$",f"Vchop chop 0 {ip}",body)
    body=re.sub(r"(?m)^Vchopb chop_b 0 PWL\(.*\)$",f"Vchopb chop_b 0 {ipb}\nVchbr chbr 0 {bp}\nVchbrb chbr_b 0 {bpb}",body)
    body=re.sub(r"(?m)^write \S+ .*$",
        f"write {HERE}/decks/{name}.raw i(vdd) v(out) v(n1) v(nb_cascn) "
        "v(xota.nd1a) v(xota.nd2a) v(xota.nd1c) v(xota.nd2c) v(xota.g1) v(xota.g2) "
        "v(xota.nt) v(xota.na) v(xota.no) v(xota.nb) v(pb_fold_in) v(pb_tail_in) "
        "v(chop) v(chop_b) v(chbr) v(chbr_b) v(xota.cla0) v(xota.clb0)",body)
    # ---- variants (only inside ota_chop subckt: first occurrence pattern is ota; ota_static also present, scope by splitting)
    head,rest=body.split(".subckt ota_chop",1); ota,rest2=rest.split(".ends ota_chop",1)
    def rep(s,old,new):
        assert old in s,old; return s.replace(old,new,1)
    if variant=="base": pass
    elif variant=="sens_mp1":  # +2mV gate offset mp1 only (Vth-mismatch proxy)
        ota=rep(ota,"Xmp1 nd1a g1 nt nt","Xmp1 nd1a g1x nt nt")+"\nVosmp1 g1x g1 0.002\n"
    elif variant=="sens_mnf1":
        ota=rep(ota,"Xmnf1 nd1b pb_fold vss vss","Xmnf1 nd1b pbfx vss vss")+"\nVosmnf1 pbfx pb_fold 0.002\n"
    elif variant=="sens_mpc1":
        ota=rep(ota,"Xmpc1 na na nb nb","Xmpc1 na nax nb nb")+"\nVosmpc1 nax na 0.002\n"
    elif variant=="sens_mnc1":
        ota=rep(ota,"Xmnc1 na nb_cascn nd1c nd1c","Xmnc1 na nbcx nd1c nd1c")+"\nVosmnc1 nbcx nb_cascn 0.002\n"
    elif variant=="swx4":  # branch w3->12, input TG 2->8 (area x4, sigma/2 if switch-dominated)
        ota=ota.replace("w=3.0u l=0.5u","w=12.0u l=0.5u").replace("w=2.0u l=0.5u","w=8.0u l=0.5u")
    elif variant=="coreWLx4": # W/L-preserving area x4: m x2 and L x2 for mp/mnf/mpc/mnc
        ota=rep(ota,"Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m=13 par=13","Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=3.6u m=26 par=26")
        ota=rep(ota,"Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m=13 par=13","Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=3.6u m=26 par=26")
        ota=rep(ota,"Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=10u l=7.9u m=11 par=11","Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=10u l=15.8u m=22 par=22")
        ota=rep(ota,"Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=10u l=7.9u m=11 par=11","Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=10u l=15.8u m=22 par=22")
        ota=rep(ota,"Xmnc1 na nb_cascn nd1c nd1c nfet_03v3 w=10u l=4u m=4 par=4","Xmnc1 na nb_cascn nd1c nd1c nfet_03v3 w=10u l=8u m=8 par=8")
        ota=rep(ota,"Xmnc2 out nb_cascn nd2c nd2c nfet_03v3 w=10u l=4u m=4 par=4","Xmnc2 out nb_cascn nd2c nd2c nfet_03v3 w=10u l=8u m=8 par=8")
        ota=rep(ota,"Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m=24 par=24","Xmpc1 na na nb nb pfet_03v3 w=10u l=8u m=48 par=48")
        ota=rep(ota,"Xmpc2 out na no no pfet_03v3 w=10u l=4u m=24 par=24","Xmpc2 out na no no pfet_03v3 w=10u l=8u m=48 par=48")
    elif variant=="inWLx2": # PGA lever: input m13->26 (W only)
        ota=ota.replace("l=1.8u m=13 par=13","l=1.8u m=26 par=26")
    else: raise ValueError(variant)
    body=head+".subckt ota_chop"+ota+".ends ota_chop"+rest2
    if mismatch:
        inc=".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
        assert inc in body
        extra=".param sw_stat_mismatch=1\n.param sw_stat_global=0\n"
        if seed is not None: extra+=f".options seed={seed}\n"
        body=body.replace(inc,inc+extra,1)
    return body

def chop_run(name,corner,variant="base",mismatch=False,seed=None,kind="chop"):
    body=chop_body(name,corner,mismatch,seed,variant)
    rc,out=run_deck(name,body,kind)
    _,temp,vdd=R16.CORNERS[corner]
    res=dict(name=name,kind=kind,corner=corner,variant=variant,mismatch=mismatch,seed=seed,rc=rc)
    try:
        res.update(R16.chop_extract(HERE/"decks"/f"{name}.raw",50,vdd))
        if "idd_tran_mean_uA" in res: res["power_tran_mW"]=round(res["idd_tran_mean_uA"]*vdd/1000,4)
        res["valid"]=bool(rc==0 and math.isfinite(res["D_pair_mean_uv"]))
    except Exception as e:
        res["parse_error"]=repr(e); res["valid"]=False
    p=HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    print(json.dumps({k:res.get(k) for k in ("name","D_pair_mean_uv","fold_excursion_max_V","fold_preinput_V","ripple_pk_mv","power_tran_mW","valid","parse_error")}),flush=True)
    save(res); return res

# ---- PGA packet timing at fchop 204.8k, WLx2 ----
def pga_body(name,corner_key,fc_khz,packet,swing_mv):
    # base: mission015 s2 deck (packet MOS TG, Cs8/Cf1, ideal chop)
    base=(REC/"mission015/pga/decks/s2_ss125_req.spice").read_text()
    corner,temp,vdd=R16.CORNERS[corner_key]
    body=base.replace("s2_ss125_req",name)
    body=re.sub(r"(\.lib \S+) ss",rf"\1 {corner}",body)
    body=re.sub(r"\.options temp=125",f".options temp={temp}",body)
    body=re.sub(r"Vdd vdd 0 [\d.]+",f"Vdd vdd 0 {vdd}",body)
    # input WLx2
    body=body.replace("l=1.8u m=13 par=13","l=1.8u m=26 par=26")
    T=1/(fc_khz*1e3); tstop=60e-6
    def pwl(events): # events list (t_us,val)
        return "PWL("+" ".join(f"{t:.4f}u {v:g}" for t,v in events)+")"
    # chop: half period H=T/2, 20ns edge, 20ns gap (as 016 t2)
    H=T/2*1e6
    ev0=[(0,vdd)]; ev1=[(0,0)]
    k=0
    while (k+1)*H < 62:
        c=(k+1)*H
        if k%2==0: ev0+=[(c-0.02,vdd),(c,0)]; ev1+=[(c,0),(c+0.02,0),(c+0.04,vdd)]
        else: ev0+=[(c,0),(c+0.02,0),(c+0.04,vdd)]; ev1+=[(c-0.02,vdd),(c,0)]
        k+=1
    ev0.append((62,ev0[-1][1])); ev1.append((62,ev1[-1][1]))
    body=re.sub(r"(?m)^Vchop chop 0 PWL\(.*\)$",f"Vchop chop 0 {pwl(ev0)}",body)
    body=re.sub(r"(?m)^Vchopb chop_b 0 PWL\(.*\)$",f"Vchopb chop_b 0 {pwl(ev1)}",body)
    # packet phases: charge [0.2,0.2+W], dump [0.2+W+0.2, +W] within each chop period, W=packet width us
    W=packet; per=T*1e6
    def phase(start_off):
        ev=[(0,0)]; t=start_off
        while t < 61:
            ev+=[(t,0),(t+0.02,vdd),(t+W,vdd),(t+W+0.02,0)]; t+=per
        ev.append((62,0)); return pwl(ev)
    def phase_b(start_off):
        ev=[(0,vdd)]; t=start_off
        while t < 61:
            ev+=[(t,vdd),(t+0.02,0),(t+W,0),(t+W+0.02,vdd)]; t+=per
        ev.append((62,vdd)); return pwl(ev)
    body=re.sub(r"(?m)^Vphia phia 0 PWL\(.*\)$",f"Vphia phia 0 {phase(0.2)}",body)
    body=re.sub(r"(?m)^Vphiab phiab 0 PWL\(.*\)$",f"Vphiab phiab 0 {phase_b(0.2)}",body)
    body=re.sub(r"(?m)^Vphib phib 0 PWL\(.*\)$",f"Vphib phib 0 {phase(0.4+W)}",body)
    body=re.sub(r"(?m)^Vphibb phibb 0 PWL\(.*\)$",f"Vphibb phibb 0 {phase_b(0.4+W)}",body)
    body=re.sub(r"(?m)^Vvhi vhi 0 [\d.]+",f"Vvhi vhi 0 {1.65+swing_mv/1000:.6f}",body)
    body=re.sub(r"(?m)^Vrst rst 0 PWL\(.*\)$",f"Vrst rst 0 PWL(0 {vdd} 1.9u {vdd} 2u 0 60u 0)",body)
    body=re.sub(r"(?m)^write \S+ .*$",f"write {HERE}/decks/{name}.raw v(out) v(n1) v(ctop) i(vdd)",body)
    return body

def pga_run(name,corner,fc,packet_w,swing_mv,kind="pga_packet"):
    body=pga_body(name,corner,fc,packet_w,swing_mv)
    rc,out=run_deck(name,body,kind)
    res=dict(name=name,kind=kind,corner=corner,fchop_khz=fc,packet_width_us=packet_w,swing_mv=swing_mv,rc=rc)
    try:
        names,arr=R16.parse_raw(HERE/"decks"/f"{name}.raw"); idx={n:i for i,n in enumerate(names)}; t=arr[:,0]
        outv=arr[:,idx["v(out)"]]; ctop=arr[:,idx["v(ctop)"]]
        m=(t>20e-6)&(t<60e-6)
        # drift: linear fit out vs t in window (015 method approx)
        A=np.polyfit(t[m]*1e6,outv[m]*1e6,1)
        res["drift_uV_per_us"]=round(float(A[0]),3)
        res["ripple_mVpp_20_60us"]=round(float((outv[m].max()-outv[m].min())*1000),4)
        # ctop at charge-end / dump-end of last full cycle
        per=1/(fc*1e3)*1e6; W=packet_w
        t0=math.floor(55/per)*per
        at=lambda node,ts: float(np.interp(ts*1e-6,t,arr[:,idx[node]]))
        res["ctop_charge_end_V"]=round(at("v(ctop)",t0+0.2+W-0.01),6)
        res["ctop_dump_end_V"]=round(at("v(ctop)",t0+0.4+2*W-0.01),6)
        res["vhi_V"]=round(1.65+swing_mv/1000,6)
        res["charge_settle_err_mV"]=round((res["ctop_charge_end_V"]-res["vhi_V"])*1000,4)
        res["dump_settle_err_mV"]=round((res["ctop_dump_end_V"]-1.65)*1000,4)
        if "i(vdd)" in idx:
            _,_,vdd=R16.CORNERS[corner]
            res["power_mW"]=round(float(-arr[m,idx["i(vdd)"]].mean()*vdd*1000),4)
        res["valid"]=bool(rc==0)
    except Exception as e:
        res["parse_error"]=repr(e); res["valid"]=False
    p=HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    print(json.dumps(res),flush=True); save(res); return res

if __name__=="__main__":
    batch=sys.argv[1]
    if batch=="seed":
        chop_run("seed42a_ffm40_mc","ffm40","base",True,42,"seed_test")
        chop_run("seed42b_ffm40_mc","ffm40","base",True,42,"seed_test")
    elif batch=="sens":
        for v in ("sens_mp1","sens_mnf1","sens_mpc1","sens_mnc1"):
            chop_run(f"{v}_ffm40","ffm40",v,False,None,"sensitivity")
    elif batch=="cand_nom":
        for v in ("swx4","coreWLx4","inWLx2"):
            chop_run(f"{v}_ffm40_nom","ffm40",v,False,None,"candidate_nominal")
    elif batch=="mc":
        # args: variant corner n tag
        v,corner,n,tag=sys.argv[2],sys.argv[3],int(sys.argv[4]),sys.argv[5]
        for i in range(n):
            chop_run(f"mc_{tag}_{i:02d}",corner,v,True,None,"candidate_mc")
    elif batch=="pga":
        # ss125 WLx2 fc204 packet W=1.0us swing for Qreq~-0.075fC/cyc (016) -> ~ -3.4mV; also zero swing control is analytic, use req swing at 3 corners + narrow W at ss-40
        pga_run("pga_ss125_fc204_w10","ss125",204.8,1.0,-3.4)
        pga_run("pga_ssm40_fc204_w10","ssm40",204.8,1.0,-3.4)
        pga_run("pga_ssm40_fc204_w05","ssm40",204.8,0.5,-3.4)
        pga_run("pga_tt27_fc204_w10","tt27",204.8,1.0,-0.55)
    print("ledger",len(ledger()),"/",CAP)
