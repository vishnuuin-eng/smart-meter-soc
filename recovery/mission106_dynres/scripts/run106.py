#!/usr/bin/env python3
"""Mission106 dynamic-residual measurement: x4 BG SNDR straddle settle.
GF180 3.3V schematic only, layout gated, NO push, production HOLD, <=105C.
Budget frozen Mission103: SNDR20>=85dB incl BG; BG total <=38.9uVrms
(0.1-500Hz fnoicor=1) w/ PGA fold 0.5076 + other 0.413uV. No relaxation.
Mission105 straddle came from guessed dyn_frac 0.459-0.559 [E/U]. Here:
(1) group flicker spectra [M] via quiet-clone (noia=1 binned-model clones,
    DC-identical) difference spectra on x1 core, tt27+ss105;
(2) per-device slow-offset (delvto) injection: dynamic tran chain
    (DEM+servo-chop+SC-notch+chop2 buffer) vs frozen static OP transfer
    => measured retention factor per modulated group (DEM mirror branch,
    servo input, fold sink; cascode/servo-load static checks);
(3) LPTV effective spectrum in analyze106.py.
Labels [M] measured [E] model/arithmetic [U] unqualified.
Modes: anchor | groups | offset | all   (anchor first)
"""
import sys,json,math,pathlib,concurrent.futures,re
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import run104 as R
M=R.M;T=R.T
PDK_SPICE=pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.spice"
PHASES="Vph1 ph1 0 0\nVph2 ph2 0 3.3\nVph3 ph3 0 3.3\nVsch sch 0 3.3\nVschb schb 0 0\n"
# device groups in bg104_sin15mir15chop (x1 core)
GROUPS={
 "mp":   ["Xmp1","Xmp2","Xmp3"],                       # DEM-rotated mirror
 "mc":   ["Xmc1","Xmc2","Xmc3"],                       # cascodes, dest-fixed
 "sin":  ["Xsin1","Xsin2"],                            # servo input, chopped
 "sfd":  ["Xsfd1","Xsfd2"],                            # fold sinks, branch-chopped
 "snc":  ["Xsnc1","Xsnc2"],                            # servo cascodes
 "spc":  ["Xspref","Xspout","Xspc1","Xspc2"],          # servo PMOS load
 "mirp": ["Xmp6","Xmp7","Xmp8","Xmp9","Xmc6","Xmc7","Xmc8","Xmc9",
          "Xmvb1","Xmvb2","Xstail"],                   # bias mirrors/tail
 "nbiasn":["Xmn0","Xmn1","Xmn2","Xmnc1","Xmnc2","Xmnb1","Xmnb2","Xmvbn"],
}
def quiet_src(corner):
    """Generate pfet_q/nfet_q (flicker off, DC identical) + pfet_dv/nfet_dv
    (delvto offset injection, normal noise) wrappers from PDK binned models.
    Regenerated each run; excluded from ZIP (PDK-derived, regenerable)."""
    suf={"tt27":"t","ss105":"s","ffm40":"f"}[corner]
    lines=PDK_SPICE.read_text().splitlines()
    secs={};cur=None
    for i,ln in enumerate(lines):
        m=re.match(r'\.lib (\S+)',ln)
        if m:cur=m.group(1);secs[cur]=[i,None]
        if ln.startswith('.endl') and cur:secs[cur][1]=i;cur=None
    out=[f"* Mission106 generated quiet/offset wrappers, corner {corner} (regenerable, not in ZIP)"]
    for dev in("pfet_03v3","nfet_03v3"):
        tag="pfet" if dev.startswith("p") else "nfet"
        a,b=secs[f"{dev}_{suf}"]
        i=a
        while i<b:
            m=re.match(rf'\.model {dev}\.(\d+) ',lines[i])
            if m:
                j=i
                while j+1<b and lines[j+1].startswith('+'):j+=1
                blk=lines[i:j+1]
                blk[0]=blk[0].replace(f'.model {dev}.',f'.model {tag}_qm.')
                blk=[re.sub(r"noia='[^']*'",'noia=1',x) for x in blk]
                out+=blk;i=j+1;continue
            i+=1
        # wrapper (fets_mm section): copy, rename, quiet + dv variants
        for i,ln in enumerate(lines):
            if ln.startswith(f'.subckt {dev} '):
                j=i
                while not lines[j].startswith('.ends'):j+=1
                wrap=lines[i:j+1];break
        for name,model,dv in((f"{tag}_q",f"{tag}_qm",False),(f"{tag}_dv",dev,True)):
            w=list(wrap)
            w[0]=w[0].replace(f'.subckt {dev} ',f'.subckt {name} ')
            if dv:w[0]+=" dv=0"
            w=[re.sub(rf'\b{dev}\b',model,x) if x.startswith('m0 ') else x for x in w]
            if dv:
                w=[x.replace("delvto='mis_vth*sw_stat_mismatch'",
                             "delvto='mis_vth*sw_stat_mismatch+dv'") for x in w]
                assert any('sw_stat_mismatch+dv' in x for x in w)
            w[-1]=f'.ends {name}'
            out+=w
    p=M/f"src/quiet_{corner}.spice";p.write_text("\n".join(out)+"\n");return p
def variant_src(name,quiet_devs=(),dv_dev=None,dv=0.002):
    """bg104 core copy with group devices quieted and/or one device offset."""
    v=(M/"src/bg104_sin15mir15chop.spice").read_text()
    v=v.replace("bg104_sin15mir15chop",f"bg106_{name}")
    out=[]
    for ln in v.splitlines():
        dev=ln.split()[0] if ln.startswith("X") else None
        if dev in quiet_devs:
            ln=ln.replace("pfet_03v3","pfet_q").replace("nfet_03v3","nfet_q")
        if dv_dev and dev==dv_dev:
            ln=ln.replace("pfet_03v3","pfet_dv").replace("nfet_03v3","nfet_dv")+f" dv={dv:g}"
        out.append(ln)
    p=M/f"src/bg106_{name}.spice";p.write_text("\n".join(out)+"\n");return p
def inc(variant=None,corner="tt27"):
    files=["bg090_ptat_dac.spice","bg099_hys.spice","bg099_chop.spice",
           "bg094_dac_wide.spice","por091.spice","ref_buf104.spice"]
    s="".join(f".include {M}/src/{f}\n" for f in files)
    core=f"bg106_{variant}.spice" if variant else "bg104_sin15mir15chop.spice"
    s+=f".include {M}/src/{core}\n"
    s+=f".include {M}/src/quiet_{corner}.spice\n"
    return s
def core_body(variant=None):
    b=R.bg_core_block("A","ph1 ph2 ph3","sch schb")
    if variant:b=b.replace("bg104_sin15mir15chop",f"bg106_{variant}")
    return b
def noise_job(spec):
    name,variant,corner=spec;lib,temp=R.CORN[corner]
    body=core_body(variant)+"CvrefA vrefA 0 47p\n"
    deck=(f"m106_{name}\n"+R.head(lib,temp)+inc(variant,corner)
      +f"Vdd vdd 0 3.3 AC 1\n{PHASES}{body}"
      f".control\nop\nprint v(vrefA) i(vdd)\nnoise v(vrefA) Vdd dec 25 0.1 1meg\n"
      f"setplot noise1\nwrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists():return name,dict(fail=out[-400:])
    return name,dict(variant=variant,corner=corner,
        integ_0p1_500_uV=R.integ(csv,1,0.1,500),
        psd_amp_25k6_uVrtHz=R.psd_amp(csv,1,25600),
        vref=vals.get("v(vrefa)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6)
def op_job(spec):
    """Frozen static OP vref with offset variant; phase = DEM rotation frozen."""
    name,variant,corner,phase=spec;lib,temp=R.CORN[corner]
    ph={"ph1":(0,3.3,3.3),"ph2":(3.3,0,3.3),"ph3":(3.3,3.3,0)}[phase]
    phases=(f"Vph1 ph1 0 {ph[0]}\nVph2 ph2 0 {ph[1]}\nVph3 ph3 0 {ph[2]}\n"
            "Vsch sch 0 3.3\nVschb schb 0 0\n")
    body=core_body(variant)+"CvrefA vrefA 0 47p\n"
    deck=(f"m106_{name}\n"+R.head(lib,temp)+inc(variant,corner)
      +f"Vdd vdd 0 3.3\n{phases}{body}"
      f".control\nop\nprint v(vrefA) i(vdd) v(xbgA.nt1) v(xbgA.nt2)\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out)
    return name,dict(variant=variant,corner=corner,phase=phase,
        vref=vals.get("v(vrefa)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6)
def tran_job(spec):
    """x1 dynamic chain: DEM+servo-chop+SC-notch+chop2 buffer, offset variant."""
    name,variant,corner=spec;lib,temp=R.CORN[corner];ncyc=24
    clocks=R.dem_phases()+R.pulse("sch","sch",T/4,T/2)+R.pulseb("schb","schb",T/4,T/2)
    body=core_body(variant)+"CvrefA vrefA 0 0.001p\n"
    body+=R.sc_notch([("vrefA","A")])
    body+=R.chop2_buffer_chain(cq_p=10,post_wn=1,post_wp=2)
    nodes=["vrefA","vnotch","vbuf","vout"]
    wr=" ".join(f"v({x})" for x in nodes)+" i(vdd)"
    deck=(f"m106_{name}\n"+R.head(lib,temp)+inc(variant,corner)
      +f"Vdd vdd 0 3.3\n{clocks}{body}"
      f".control\nop\nprint v(vrefA) i(vdd)\ntran 100n {ncyc*T:.6g} 0 100n\n"
      f"wrdata {M}/raw/{name}.csv {wr}\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-400:])
    a=np.loadtxt(csv);t=a[:,0];m=t>(ncyc-12)*T
    r=dict(variant=variant,corner=corner,vref_op=vals.get("v(vrefa)"),
           idd_tran_uA=float(-np.mean(a[m,1+2*len(nodes)])*1e6))
    for i,node in enumerate(nodes):
        x=a[m,1+2*i];r[node+"_mean"]=float(np.mean(x))
        r[node+"_pp_uV"]=float((np.max(x)-np.min(x))*1e6)
    ph=(t[m]%T)*1e6;hm=(ph<8)|(ph>12);x=a[m,1+2*(len(nodes)-1)][hm]
    r["vout_hold_mean"]=float(np.mean(x));r["vout_hold_pp_uV"]=float((x.max()-x.min())*1e6)
    return name,r
def quiet_file(srcfile,sub_old,sub_new,outfile):
    v=(M/f"src/{srcfile}").read_text()
    v=v.replace(sub_old,sub_new)
    v=v.replace("pfet_03v3","pfet_q").replace("nfet_03v3","nfet_q")
    (M/f"src/{outfile}").write_text(v)
def resid_job(spec):
    """Residual split: DAC / PTAT / loads flicker off, global MOS floor."""
    name,kind,corner=spec;lib,temp=R.CORN[corner];extra=""
    body=core_body(None)+"CvrefA vrefA 0 47p\n"
    files=["bg099_hys.spice","bg099_chop.spice","por091.spice","ref_buf104.spice",
           "bg104_sin15mir15chop.spice",f"quiet_{corner}.spice"]
    if kind=="dacoff":
        quiet_file("bg094_dac_wide.spice","bg094_dac_wide","bg106_dac_q","bg106_dac_q.spice")
        body=body.replace("bg094_dac_wide","bg106_dac_q");files+=["bg090_ptat_dac.spice","bg106_dac_q.spice"]
    elif kind=="ptatoff":
        quiet_file("bg090_ptat_dac.spice","bg090_ptat","bg106_ptat_q","bg106_ptat_q.spice")
        body=body.replace("bg090_ptat","bg106_ptat_q");files+=["bg094_dac_wide.spice","bg106_ptat_q.spice"]
    elif kind=="loadoff":
        for d in("Xldp1A","Xldp2A"):body=re.sub(rf"({d} [^\n]*?)pfet_03v3",r"\1pfet_q",body)
        for d in("Xldn1A","Xldn2A"):body=re.sub(rf"({d} [^\n]*?)nfet_03v3",r"\1nfet_q",body)
        files+=["bg090_ptat_dac.spice","bg094_dac_wide.spice"]
    elif kind=="mosoff":
        extra=".param pfet_03v3_noia=1\n.param nfet_03v3_noia=1\n"
        files+=["bg090_ptat_dac.spice","bg094_dac_wide.spice"]
    incs="".join(f".include {M}/src/{f}\n" for f in files)
    deck=(f"m106_{name}\n"+R.head(lib,temp,extra)+incs
      +f"Vdd vdd 0 3.3 AC 1\n{PHASES}{body}"
      +f".control\nop\nprint v(vrefA) i(vdd)\nnoise v(vrefA) Vdd dec 25 0.1 1meg\n"
      +f"setplot noise1\nwrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists():return name,dict(fail=out[-400:])
    return name,dict(variant=kind,corner=corner,
        integ_0p1_500_uV=R.integ(csv,1,0.1,500),
        psd_amp_25k6_uVrtHz=R.psd_amp(csv,1,25600),
        vref=vals.get("v(vrefa)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6)
def save(res):
    path=M/"results/results106.json"
    if path.exists():
        prev=json.load(open(path))
        for k,v in res.items():
            if isinstance(v,dict) and isinstance(prev.get(k),dict):prev[k].update(v)
            else:prev[k]=v
        res=prev
    json.dump(res,open(path,"w"),indent=1);print(json.dumps(res,indent=1))
def main():
    R.buf104_src();R.bg_variant("sin15mir15chop")
    for c in("tt27","ss105"):quiet_src(c)
    mode=sys.argv[1] if len(sys.argv)>1 else "anchor";res={}
    if mode in("anchor","all"):
        specs=[("bg_x1_base_tt27",None,"tt27"),("bg_x1_base_ss105",None,"ss105")]
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res.setdefault("noise",{}).update(dict(ex.map(noise_job,specs)))
    if mode in("groups","all"):
        specs=[]
        for corner in("tt27","ss105"):
            for g,devs in GROUPS.items():
                variant_src(f"{g}off",quiet_devs=devs)
                specs.append((f"bg_x1_{g}off_{corner}",f"{g}off",corner))
            alldevs=[d for devs in GROUPS.values() for d in devs]
            # all core MOS quiet: every X..pfet/nfet line in core
            v=(M/"src/bg104_sin15mir15chop.spice").read_text()
            alldevs=sorted({ln.split()[0] for ln in v.splitlines()
                            if ln.startswith("X") and ("pfet_03v3" in ln or "nfet_03v3" in ln)})
            variant_src("alloff",quiet_devs=alldevs)
            specs.append((f"bg_x1_alloff_{corner}","alloff",corner))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("noise",{}).update(dict(ex.map(noise_job,specs)))
    if mode in("resid","all"):
        specs=[(f"bg_x1_{k}_{c}",k,c) for c in("tt27","ss105")
               for k in("dacoff","ptatoff","loadoff","mosoff")]
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("noise",{}).update(dict(ex.map(resid_job,specs)))
    if mode in("offset","all"):
        targets=["Xmp1","Xmc1","Xsin1","Xsfd1","Xsnc1","Xspc2"]
        for dev in targets:variant_src(f"dv_{dev[1:].lower()}",dv_dev=dev,dv=0.002)
        variant_src("dv_sin1m",dv_dev="Xsin1",dv=-0.002)
        tspecs=[("tran_base_tt27",None,"tt27"),("tran_base_ss105",None,"ss105")]
        ospecs=[("op_base_tt27_ph1",None,"tt27","ph1"),("op_base_ss105_ph1",None,"ss105","ph1")]
        for dev in targets:
            vn=f"dv_{dev[1:].lower()}"
            for corner in("tt27","ss105"):
                tspecs.append((f"tran_{vn}_{corner}",vn,corner))
                ospecs.append((f"op_{vn}_{corner}_ph1",vn,corner,"ph1"))
        # DEM branch frozen rotations + linearity check
        for phase in("ph2","ph3"):
            ospecs.append((f"op_dv_mp1_tt27_{phase}","dv_mp1","tt27",phase))
            ospecs.append((f"op_base_tt27_{phase}",None,"tt27",phase))
        tspecs.append(("tran_dv_sin1m_tt27","dv_sin1m","tt27"))
        ospecs.append(("op_dv_sin1m_tt27_ph1","dv_sin1m","tt27","ph1"))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["tran"]=dict(ex.map(tran_job,tspecs))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["op"]=dict(ex.map(op_job,ospecs))
    if mode=="offset2":
        # linearity (dv=0.5mV) + cascode dest dependence at ss105
        for dev in("Xmc1","Xsin1","Xsfd1","Xmp1"):
            variant_src(f"dv05_{dev[1:].lower()}",dv_dev=dev,dv=0.0005)
        for dev in("Xmc2","Xmc3"):
            variant_src(f"dv_{dev[1:].lower()}",dv_dev=dev,dv=0.002)
        tspecs=[];ospecs=[]
        for dev in("mc1","sin1","sfd1","mp1"):
            tspecs.append((f"tran_dv05_{dev}_ss105",f"dv05_{dev}","ss105"))
            ospecs.append((f"op_dv05_{dev}_ss105_ph1",f"dv05_{dev}","ss105","ph1"))
        tspecs.append(("tran_dv05_mc1_tt27","dv05_mc1","tt27"))
        for dev in("mc2","mc3"):
            tspecs.append((f"tran_dv_{dev}_ss105",f"dv_{dev}","ss105"))
            ospecs.append((f"op_dv_{dev}_ss105_ph1",f"dv_{dev}","ss105","ph1"))
        # mp1 frozen rotations ss105 for dest transfers
        for phase in("ph2","ph3"):
            ospecs.append((f"op_dv_mp1_ss105_{phase}","dv_mp1","ss105",phase))
            ospecs.append((f"op_base_ss105_{phase}",None,"ss105",phase))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["tran"]=dict(ex.map(tran_job,tspecs))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["op"]=dict(ex.map(op_job,ospecs))
    if not res:raise SystemExit(f"unknown mode {mode}")
    save(res);print("MISSION106_DONE",mode)
if __name__=="__main__":main()
