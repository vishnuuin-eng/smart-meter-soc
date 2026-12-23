#!/usr/bin/env python3
"""AEIC-ANALOG-AUTONOMY-015 child B: core2x corner transfer. Cap 24 ngspice
incl invalid/reruns. No push/ZIP. Deck generation copied exactly from
autonomy014/analog/scripts/run014.py chop_body/pga_body (SPEC clamp+off50,
R16 extraction), generalised only in variant scaling (below). Pre-run check:
generated core2x ffm40 nominal deck diffed vs autonomy014 deck modulo
name/raw-path (see --check; result recorded in README).

PRE-REGISTERED (before any 015 sim):
 PRIOR base nominal D uV: tt27 -246.5, ff125 -313, ss125 -186, ssm40 -91.1,
  ffm40 +275.5 (Mission015/016). Gate |D|<=500 nominal; MC qual screen
  |mean|+3sigma(sample)<=500, n=5 seeds101-105 paired .options seed=N.
 PRIOR core2x (mnf/mpc/mnc/mpref/mpout w,l x sqrt2, area x2, input excluded):
  ffm40 nominal -11.0 (shift -286.5), paired MC mean -21 sigma97.6
  |mean|+3s=314 vs base 685 (autonomy014). Uniform-shift ESTIMATE predicts
  tt27 ~-533 / ff125 ~-600 nominal FAIL.
 Phase1 (5): core2x nominal tt27/ff125/ss125/ssm40/ffm40.
 Phase2 only if core2x nominal FAILs any corner: variants
   core15      = same device list, w,l x sqrt(1.5) (area x1.5).
                 ESTIMATE shift ~-168 (log-area scaling) -> tt~-414,
                 ff125~-481, ffm40~+108 nominal PASS, thin ff125 margin.
   core2x_in7  = core2x + input mp1/mp2 m13->7 (counter-shift, inverse of
                 013 inWLx2 m13->26 shift -206 ffm40 / -263 tt27 / -295
                 ssm40). ESTIMATE net tt~-270, ffm40~+195, ff125~-320 if
                 hot input shift ~-280. Costs: input gm/Vov/noise penalty
                 (m-only shrink), sigma effect unknown.
  each at core2x-failing corners + ffm40; a variant passing all tested
  corners completes its remaining nominal corners.
 Phase3: paired MC seeds101-105 ONLY for a variant (incl core2x itself)
  passing nominal |D|<=500 at ALL 5 corners; choose min max|D| nominal;
  MC corner = its worst-|D| nominal corner. n=5 screen, not qualification.
 PGA (budget permitting, after chopper): fc102.4k zero-swing early packet
  ss125/ssm40 (014 pga_body, W0.5 charge[0.1,0.6] dump[0.8,1.3]us) vs
  PRIOR fc204.8 zero-swing drift -2105/+3559 uV/us. |drift| <<204.8 value
  => frequency-dependent demod settling/ripple rectification; similar =>
  intrinsic DC/extraction drift. If no MC ran, add fc51.2 ss125 zero-swing.
 Worst-case count 22/24. FAILs preserved; no variant adopted here."""
import json, math, re, subprocess, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent.parent          # autonomy015/circuit
REC = HERE.parents[1]                                   # recovery/
sys.path.insert(0, str(REC/"mission016/chopper/scripts"))
import run016 as R16
CAP=24; LEDGER=HERE/"ledger.json"; RESULTS=HERE/"results.json"
NG="/home/hatch/workspace/tools/ngspice/bin/ngspice"
SPEC=dict(R16.CAND, br_ctr_offset_ns=50, mitigation=dict(kind="diode_stack",n=2,w=10,l=0.5))
CORNERS5=["tt27","ff125","ss125","ssm40","ffm40"]
# variant -> (core area factor, input m)
VARIANTS={"core2x":(2.0,13),"core15":(1.5,13),"core2x_in7":(2.0,7)}

def ledger(): return json.loads(LEDGER.read_text()) if LEDGER.exists() else []
def results(): return json.loads(RESULTS.read_text()) if RESULTS.exists() else []
def save(res):
    prev=results(); prev.append(res); RESULTS.write_text(json.dumps(prev,indent=1))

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

CORE_DEVS=[("Xmnf1","Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=10u l=7.9u m=11 par=11"),
           ("Xmnf2","Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=10u l=7.9u m=11 par=11"),
           ("Xmnc1","Xmnc1 na nb_cascn nd1c nd1c nfet_03v3 w=10u l=4u m=4 par=4"),
           ("Xmnc2","Xmnc2 out nb_cascn nd2c nd2c nfet_03v3 w=10u l=4u m=4 par=4"),
           ("Xmpref","Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m=6 par=6"),
           ("Xmpout","Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m=6 par=6"),
           ("Xmpc1","Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m=24 par=24"),
           ("Xmpc2","Xmpc2 out na no no pfet_03v3 w=10u l=4u m=24 par=24")]

def chop_body(name, corner_key, mismatch=False, seed=None, variant="core2x", offset_ns=50):
    # verbatim autonomy014 chop_body except variant block generalised
    corner,temp,vdd=R16.CORNERS[corner_key]; spec=SPEC
    body=R16.BASE.replace("chop_tt27_inI2dnb21k",name)
    body=re.sub(r"(\.lib \S+) typical",rf"\1 {corner}",body)
    body=re.sub(r"\.options temp=27",f".options temp={temp}",body)
    body=re.sub(r"Vdd vdd 0 [\d.]+",f"Vdd vdd 0 {vdd}",body)
    body=body.replace("Rnb nb_cascn nx 21k",f"Rnb nb_cascn nx {spec['rnb_k']:g}k",1)
    for old,new in [
        ("Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m=12 par=12","Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m=24 par=24"),
        ("Xmpc2 out na no no pfet_03v3 w=10u l=4u m=12 par=12","Xmpc2 out na no no pfet_03v3 w=10u l=4u m=24 par=24"),
        ("Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m=3 par=3","Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m=6 par=6"),
        ("Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m=3 par=3","Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m=6 par=6")]:
        assert old in body,old; body=body.replace(old,new,1)
    body=body.replace(".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b",
                      ".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b")
    for line in re.findall(r"(?:Swi|Swa|Swb)\d .*swchop\n",body): body=body.replace(line,"",1)
    body=body.replace(".ends ota_chop",R16.switch_net(spec)+".ends ota_chop",1)
    body=body.replace("Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b ota_chop",
                      "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b chbr chbr_b ota_chop")
    ip,ipb=R16.pwl_pair(0,vdd,spec["in_edge_ns"],spec["in_gap_ns"])
    bp,bpb=R16.pwl_pair(0,1.6,2,spec["gap_ns"],ctr_ns=R16.CTR_NS+offset_ns)
    body=re.sub(r"(?m)^Vchop chop 0 PWL\(.*\)$",f"Vchop chop 0 {ip}",body)
    body=re.sub(r"(?m)^Vchopb chop_b 0 PWL\(.*\)$",f"Vchopb chop_b 0 {ipb}\nVchbr chbr 0 {bp}\nVchbrb chbr_b 0 {bpb}",body)
    body=re.sub(r"(?m)^write \S+ .*$",
        f"write {HERE}/decks/{name}.raw i(vdd) v(out) v(n1) v(nb_cascn) "
        "v(xota.nd1a) v(xota.nd2a) v(xota.nd1c) v(xota.nd2c) v(xota.g1) v(xota.g2) "
        "v(xota.nt) v(xota.na) v(xota.no) v(xota.nb) v(pb_fold_in) v(pb_tail_in) "
        "v(chop) v(chop_b) v(chbr) v(chbr_b) v(xota.cla0) v(xota.clb0)",body)
    head,rest=body.split(".subckt ota_chop",1); ota,rest2=rest.split(".ends ota_chop",1)
    def rep(s,old,new):
        assert old in s,old; return s.replace(old,new,1)
    area,in_m=VARIANTS[variant]; s=math.sqrt(area)
    for dev,old in CORE_DEVS:
        m=re.search(r"w=([\d.]+)u l=([\d.]+)u",old); w,l=float(m.group(1)),float(m.group(2))
        new=old.replace(f"w={w:g}u",f"w={w*s:.4f}u").replace(f"l={l:g}u",f"l={l*s:.4f}u")
        ota=rep(ota,old,new)
    if in_m!=13:
        for dev in ("Xmp1 nd1a g1 nt nt","Xmp2 nd2a g2 nt nt"):
            ota=rep(ota,f"{dev} pfet_03v3 w=10u l=1.8u m=13 par=13",
                        f"{dev} pfet_03v3 w=10u l=1.8u m={in_m} par={in_m}")
    body=head+".subckt ota_chop"+ota+".ends ota_chop"+rest2
    if mismatch:
        inc=".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
        assert inc in body
        extra=".param sw_stat_mismatch=1\n.param sw_stat_global=0\n"
        if seed is not None: extra+=f".options seed={seed}\n"
        body=body.replace(inc,inc+extra,1)
    return body

def chop_run(name,corner,variant="core2x",mismatch=False,seed=None,kind="chop",offset_ns=50):
    if any(e["name"]==name for e in ledger()):
        print("skip done",name); return [r for r in results() if r["name"]==name][0]
    body=chop_body(name,corner,mismatch,seed,variant,offset_ns)
    rc,out=run_deck(name,body,kind)
    _,temp,vdd=R16.CORNERS[corner]
    res=dict(name=name,kind=kind,corner=corner,variant=variant,mismatch=mismatch,seed=seed,offset_ns=offset_ns,rc=rc)
    try:
        res.update(R16.chop_extract(HERE/"decks"/f"{name}.raw",offset_ns,vdd))
        if "idd_tran_mean_uA" in res: res["power_tran_mW"]=round(res["idd_tran_mean_uA"]*vdd/1000,4)
        res["valid"]=bool(rc==0 and math.isfinite(res["D_pair_mean_uv"]))
    except Exception as e:
        res["parse_error"]=repr(e); res["valid"]=False
    p=HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    print(json.dumps({k:res.get(k) for k in ("name","D_pair_mean_uv","fold_excursion_max_V","fold_preinput_V","ripple_pk_mv","power_tran_mW","valid","parse_error")}),flush=True)
    save(res); return res

# ---- PGA packet timing (verbatim autonomy014 pga_body/pga_run) ----
def pga_body(name,corner_key,fc_khz,packet,swing_mv,charge_start=0.1,dump_start=0.8):
    base=(REC/"mission015/pga/decks/s2_ss125_req.spice").read_text()
    corner,temp,vdd=R16.CORNERS[corner_key]
    body=base.replace("s2_ss125_req",name)
    body=re.sub(r"(\.lib \S+) ss",rf"\1 {corner}",body)
    body=re.sub(r"\.options temp=125",f".options temp={temp}",body)
    body=re.sub(r"Vdd vdd 0 [\d.]+",f"Vdd vdd 0 {vdd}",body)
    body=body.replace("l=1.8u m=13 par=13","l=1.8u m=26 par=26")
    T=1/(fc_khz*1e3); tstop=60e-6
    def pwl(events):
        return "PWL("+" ".join(f"{t:.4f}u {v:g}" for t,v in events)+")"
    H=T/2*1e6
    ev0=[(0,vdd)]; ev1=[(0,0)]; k=0
    while (k+1)*H < 62:
        c=(k+1)*H
        if k%2==0: ev0+=[(c-0.02,vdd),(c,0)]; ev1+=[(c,0),(c+0.02,0),(c+0.04,vdd)]
        else: ev0+=[(c,0),(c+0.02,0),(c+0.04,vdd)]; ev1+=[(c-0.02,vdd),(c,0)]
        k+=1
    ev0.append((62,ev0[-1][1])); ev1.append((62,ev1[-1][1]))
    body=re.sub(r"(?m)^Vchop chop 0 PWL\(.*\)$",f"Vchop chop 0 {pwl(ev0)}",body)
    body=re.sub(r"(?m)^Vchopb chop_b 0 PWL\(.*\)$",f"Vchopb chop_b 0 {pwl(ev1)}",body)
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
    body=re.sub(r"(?m)^Vphia phia 0 PWL\(.*\)$",f"Vphia phia 0 {phase(charge_start)}",body)
    body=re.sub(r"(?m)^Vphiab phiab 0 PWL\(.*\)$",f"Vphiab phiab 0 {phase_b(charge_start)}",body)
    body=re.sub(r"(?m)^Vphib phib 0 PWL\(.*\)$",f"Vphib phib 0 {phase(dump_start)}",body)
    body=re.sub(r"(?m)^Vphibb phibb 0 PWL\(.*\)$",f"Vphibb phibb 0 {phase_b(dump_start)}",body)
    body=re.sub(r"(?m)^Vvhi vhi 0 [\d.]+",f"Vvhi vhi 0 {1.65+swing_mv/1000:.6f}",body)
    body=re.sub(r"(?m)^Vrst rst 0 PWL\(.*\)$",f"Vrst rst 0 PWL(0 {vdd} 1.9u {vdd} 2u 0 60u 0)",body)
    body=re.sub(r"(?m)^write \S+ .*$",f"write {HERE}/decks/{name}.raw v(out) v(n1) v(ctop) i(vdd)",body)
    return body

def pga_run(name,corner,fc,packet_w,swing_mv,kind="pga_packet",charge_start=0.1,dump_start=0.8):
    if any(e["name"]==name for e in ledger()):
        print("skip done",name); return [r for r in results() if r["name"]==name][0]
    body=pga_body(name,corner,fc,packet_w,swing_mv,charge_start,dump_start)
    rc,out=run_deck(name,body,kind)
    res=dict(name=name,kind=kind,corner=corner,fchop_khz=fc,packet_width_us=packet_w,swing_mv=swing_mv,charge_start_us=charge_start,dump_start_us=dump_start,rc=rc)
    try:
        names,arr=R16.parse_raw(HERE/"decks"/f"{name}.raw"); idx={n:i for i,n in enumerate(names)}; t=arr[:,0]
        outv=arr[:,idx["v(out)"]]
        m=(t>20e-6)&(t<60e-6)
        A=np.polyfit(t[m]*1e6,outv[m]*1e6,1)
        res["drift_uV_per_us"]=round(float(A[0]),3)
        res["ripple_mVpp_20_60us"]=round(float((outv[m].max()-outv[m].min())*1000),4)
        # windowed means: first vs last 10us (drift cross-check, aliasing-robust-ish)
        for lab,lo,hi in [("out_mean_20_30us_V",20,30),("out_mean_50_60us_V",50,60)]:
            mm=(t>lo*1e-6)&(t<hi*1e-6); res[lab]=round(float(outv[mm].mean()),6)
        per=1/(fc*1e3)*1e6; W=packet_w
        t0=math.floor(55/per)*per
        at=lambda node,ts: float(np.interp(ts*1e-6,t,arr[:,idx[node]]))
        res["ctop_charge_end_V"]=round(at("v(ctop)",t0+charge_start+W-0.01),6)
        res["ctop_dump_end_V"]=round(at("v(ctop)",t0+dump_start+W-0.01),6)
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

def nominal(variant):
    return {r["corner"]:r for r in results()
            if r.get("variant")==variant and r.get("kind")=="candidate_nominal" and r.get("valid")}

def main():
    # Phase 1
    for c in CORNERS5:
        chop_run(f"core2x_{c}_nom",c,"core2x",False,None,"candidate_nominal")
    nom=nominal("core2x")
    failing=[c for c in CORNERS5 if c in nom and abs(nom[c]["D_pair_mean_uv"])>500]
    print("core2x nominal",{c:nom[c]["D_pair_mean_uv"] for c in nom},"failing",failing,flush=True)
    candidates=[]
    if not failing and len(nom)==5:
        candidates=["core2x"]
    else:
        test_corners=list(dict.fromkeys(failing+["ffm40"]))
        for v in ("core15","core2x_in7"):
            for c in test_corners:
                chop_run(f"{v}_{c}_nom",c,v,False,None,"candidate_nominal")
            nv=nominal(v)
            print(v,"tested",{c:nv[c]["D_pair_mean_uv"] for c in nv},flush=True)
            if all(abs(nv[c]["D_pair_mean_uv"])<=500 for c in test_corners if c in nv) \
               and len([c for c in test_corners if c in nv])==len(test_corners):
                for c in CORNERS5:
                    if c not in nv:
                        chop_run(f"{v}_{c}_nom",c,v,False,None,"candidate_nominal")
                nv=nominal(v)
                if len(nv)==5 and all(abs(nv[c]["D_pair_mean_uv"])<=500 for c in CORNERS5):
                    candidates.append(v)
            print(v,"all-corner nominal",{c:nominal(v)[c]["D_pair_mean_uv"] for c in nominal(v)},
                  "candidate",v in candidates,flush=True)
    # Phase 3 MC only if nominal all-corner pass
    mc_ran=False
    if candidates:
        def maxd(v): return max(abs(nominal(v)[c]["D_pair_mean_uv"]) for c in CORNERS5)
        v=min(candidates,key=maxd); nv=nominal(v)
        worst=max(CORNERS5,key=lambda c: abs(nv[c]["D_pair_mean_uv"]))
        print(f"MC variant {v} worst corner {worst} D={nv[worst]['D_pair_mean_uv']}",flush=True)
        for s in range(101,106):
            chop_run(f"pair_{v}_s{s}_{worst}",worst,v,True,s,"paired_mc")
        mc_ran=True
    else:
        print("NO variant nominal all-corner PASS -> no MC (pre-registered)",flush=True)
    # PGA discriminating
    pga_run("pga_fc102_ss125_zero","ss125",102.4,0.5,0.0,"pga_discriminating")
    pga_run("pga_fc102_ssm40_zero","ssm40",102.4,0.5,0.0,"pga_discriminating")
    if not mc_ran:
        pga_run("pga_fc51_ss125_zero","ss125",51.2,0.5,0.0,"pga_discriminating")
    print("ledger",len(ledger()),"/",CAP,flush=True)

if __name__=="__main__":
    if "--check" in sys.argv:
        # deck identity vs autonomy014 core2x ffm40 nominal, modulo name/raw path
        mine=chop_body("core2x_ffm40_nom","ffm40",False,None,"core2x")
        ref=(REC/"autonomy014/analog/decks/core2x_ffm40_nom.spice").read_text()
        norm=lambda x: re.sub(r"write \S+","write RAW",x).replace(
            "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/autonomy015/circuit","HERE").replace(
            "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/autonomy014/analog","HERE")
        a,b=norm(mine),norm(ref)
        print("deck identical modulo name/raw-path:",a==b)
        if a!=b:
            import difflib; print("\n".join(list(difflib.unified_diff(b.splitlines(),a.splitlines(),lineterm=""))[:40]))
        # variant decks generate without error (no sim)
        for v in VARIANTS:
            chop_body(f"chk_{v}","tt27",True,101,v); print("gen ok",v)
        pga_body("chk_pga","ss125",102.4,0.5,0.0); print("gen ok pga")
    else:
        main()
