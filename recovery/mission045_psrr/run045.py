"""Mission045 slice B: PSRR@fchop improvement + bias-R/Cnb area fit.
Baseline Mission044 integrated OTA bulk=vss follower CM1.65 Cl3p.
Gates (adopted, unchanged): PSRR@fchop>=60dB, PM>=35deg, gain/UGB/margins
reported, IDD reported. No spec weakening. No zip/push."""
import pathlib, json, math, re, shutil, subprocess, sys, time, concurrent.futures
import numpy as np
B = pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M45 = B/"mission045_psrr"
sys.path.insert(0, str(B/"mission044_schematic"))
import run044 as M44
R = M44.R; CORN = R.CORN
FCHOP = 409600.0

def run_decks(decks, timeout=600):
    for s in ("decks","logs","raw"): (M45/s).mkdir(parents=True, exist_ok=True)
    for n,t in decks.items(): (M45/"decks"/f"{n}.spice").write_text(t)
    ng = shutil.which("ngspice") or str(pathlib.Path.home()/"workspace/tools/ngspice/bin/ngspice")
    def one(n):
        raw=M45/"raw"/f"{n}.raw"; log=M45/"logs"/f"{n}.log"
        if log.exists() and raw.exists() and raw.stat().st_size>1000: return n,0,"cached"
        t0=time.time()
        try:
            r=subprocess.run([ng,"-b",str(M45/"decks"/f"{n}.spice")],capture_output=True,text=True,timeout=timeout)
            log.write_text(r.stdout+r.stderr); return n,r.returncode,f"{time.time()-t0:.0f}s"
        except subprocess.TimeoutExpired: return n,-99,"TIMEOUT"
    with concurrent.futures.ThreadPoolExecutor(4) as e: out=list(e.map(one,list(decks)))
    print(out,flush=True)
    return [(n,rc) for n,rc,_ in out if rc!=0]

def deck(name, corner, kind, mods=(), extra="", bias_mods=()):
    """kind psrr|ac|noise ; mods = list of (old,new) exact replacements in OTA subckt text
    (applied to whole deck, asserted); extra = extra top-level elements (may use xota.* nodes);
    bias_mods applied after mods."""
    t = M44.psrr_deck(name, corner, "base", "psrr" if kind=="psrr" else "ac")
    t = t.replace(str(M44.M44)+"/psrr/raw/", str(M45)+"/raw/")
    for a,b in list(mods)+list(bias_mods):
        assert a in t, (name,a)
        t = t.replace(a,b)
    if extra:
        assert "Cl out 0 3p\n" in t
        t = t.replace("Cl out 0 3p\n", "Cl out 0 3p\n"+extra+"\n", 1)
    if kind=="noise":
        t = t.replace(".ac dec 50 10 500meg", ".noise v(out) Vin dec 20 10 100meg")
        t = t.replace(f"write {M45}/raw/{name}.raw v(out) v(inp)",
                      f"setplot noise1\nwrite {M45}/raw/{name}.raw onoise_spectrum inoise_spectrum")
        # fnoicor=1 like 044 noise decks: insert param after lib lines
        t = t.replace(".options temp=", ".param fnoicor=1\n.options temp=", 1)
    return t

# ---- size mod helpers (exact strings from I_merge_GH subckt) ----
def sz(dev_line_old, new_m=None, new_l=None):
    return dev_line_old  # placeholder
IN1="Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=2.0u m=8 par=8"
IN2="Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=2.0u m=8 par=8"
F1="Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=10u l=6.0u m=8 par=8"
F2="Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=10u l=6.0u m=8 par=8"
NC1="Xmnc1 na nb_cascn nd1c vss nfet_03v3 w=10u l=3.0u m=6 par=6"
NC2="Xmnc2 out nb_cascn nd2c vss nfet_03v3 w=10u l=3.0u m=6 par=6"
PR="Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2.0u m=6 par=6"
PO="Xmpout no nb vdd vdd pfet_03v3 w=10u l=2.0u m=6 par=6"
PC1="Xmpc1 na na nb nb pfet_03v3 w=10u l=2.0u m=8 par=8"
PC2="Xmpc2 out na no no pfet_03v3 w=10u l=2.0u m=8 par=8"
TAIL="Xmtail nt pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=24 par=24"
def ch(old, m=None, l=None):
    new=old
    if l is not None: new=re.sub(r"l=[0-9.]+u", f"l={l}u", new)
    if m is not None: new=re.sub(r"m=\d+ par=\d+", f"m={m} par={m}", new)
    return (old,new)
def both(o1,o2,m=None,l=None): return [ch(o1,m,l),ch(o2,m,l)]

VARIANTS = {}
def var(name, mods=(), extra="", bias_mods=(), note=""):
    VARIANTS[name]=dict(mods=list(mods),extra=extra,bias_mods=list(bias_mods),note=note)

var("base", note="044 base reproduce")
var("in10", both(IN1,IN2,m=10), note="044 best trade")
var("in10L16", both(IN1,IN2,m=10,l=1.6), note="same WL as in8L2, gm up")
var("in12L15", both(IN1,IN2,m=12,l=1.5), note="WL180")
var("pole1", both(IN1,IN2,m=10,l=1.6)+both(F1,F2,m=6,l=4.5)+both(NC1,NC2,m=10),
    note="in10L16 fold6L45 ncasc10")
var("pole2", both(IN1,IN2,m=12,l=1.5)+both(F1,F2,m=6,l=4.5)+both(NC1,NC2,m=10)+both(PC1,PC2,m=6),
    note="in12L15 fold6L45 ncasc10 pcas6")
var("pole3", both(IN1,IN2,m=10,l=1.6)+both(F1,F2,m=6,l=4.5)+both(NC1,NC2,m=12)+both(PC1,PC2,m=6)+[ch(PR,m=4),ch(PO,m=4)],
    note="pole1+ncasc12 pcas6 pmir4")
var("pmirlong", both(IN1,IN2,m=10)+[ch(PR,m=9,l=3.0),ch(PO,m=9,l=3.0)]+both(PC1,PC2,m=12,l=3.0),
    note="in10 + pmir/pcas L3 same W/L")
var("tailcasc", [(TAIL, "Xmtail ntc pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=24 par=24\n"
                         "Xmtc nt pb_tailc ntc ntc pfet_03v3 w=10u l=1.0u m=24 par=24")],
    extra="* tail cascode bias: diode stack from pb_tail replica (ideal-ish, labelled)\n"
          "Xbtc1 pb_tailc pb_tailc vdd vdd pfet_03v3 w=10u l=1.0u m=3 par=3\n"
          "Xbtc2 pb_tailc pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=3 par=3\n"
          "Itc pb_tailc 0 9u",
    note="tail cascode, bias diode stack Itc9u (extra current counted in IDD)")
var("in10_tailcasc", both(IN1,IN2,m=10)+[(TAIL, "Xmtail ntc pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=24 par=24\n"
                         "Xmtc nt pb_tailc ntc ntc pfet_03v3 w=10u l=1.0u m=24 par=24")],
    extra="Xbtc1 pb_tailc pb_tailc vdd vdd pfet_03v3 w=10u l=1.0u m=3 par=3\n"
          "Xbtc2 pb_tailc pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=3 par=3\n"
          "Itc pb_tailc 0 9u", note="in10+tailcasc")
for c in ("0.2p","0.5p","1p","2p"):
    var(f"ffcap{c}", extra=f"Cff vdd out {c}", note=f"supply feedforward cap vdd->out {c}")
    var(f"in10_ffcap{c}", both(IN1,IN2,m=10), extra=f"Cff vdd out {c}", note=f"in10+ffcap {c}")
for c,r in (("0.5p","0"),("1p","0"),("2p","0"),("1p","1k"),("2p","2k"),("0.5p","2k")):
    var(f"ccnd{c}r{r}", both(IN1,IN2,m=10),
        extra=f"Ccc out ncc {c}\nRcc ncc nd2c {r}" if r!="0" else f"Ccc out nd2c {c}",
        note=f"in10 cascode-comp cap out->nd2c {c} R{r}")
    var(f"ccna{c}r{r}", both(IN1,IN2,m=10),
        extra=f"Ccc out ncc {c}\nRcc ncc xota.na {r}" if r!="0" else f"Ccc out xota.na {c}",
        note=f"in10 comp cap out->na {c} R{r}")
var("chopvdd", bias_mods=[], note="placeholder replaced below")
# chop gates to vdd handled as bias_mods with corner vdd: do in builder flag
VARIANTS["chopvdd"]["chopvdd"]=True
VARIANTS["in10_chopvdd"]=dict(mods=both(IN1,IN2,m=10),extra="",bias_mods=[],note="in10+chop gates AC to vdd",chopvdd=True)
VARIANTS["pole1_chopvdd"]=dict(mods=VARIANTS["pole1"]["mods"],extra="",bias_mods=[],note="pole1+chopvdd",chopvdd=True)

def build(name, corner, kind):
    v=VARIANTS[name]
    t=deck(f"{kind}_{name}_{corner}", corner, kind, v["mods"], v["extra"], v["bias_mods"])
    if v.get("chopvdd"):
        vdd=CORN[corner][3]
        t=t.replace(f"Vchop chop 0 {vdd}", f"Vchop chop vdd {vdd}").replace("Vchopb chop_b 0 0","Vchopb chop_b vdd 0")
    return t

def ac_metrics(name):
    dd=R.parse_raw(M45/"raw"/f"{name}.raw"); f=dd["frequency"].real
    H=dd["v(out)"]/dd["v(inp)"]; A=H/(1-H)
    gain=20*math.log10(abs(A[0])); ugb=pm=None
    for i in range(len(f)-1):
        if abs(A[i])>=1>=abs(A[i+1]):
            lf=math.log10(f[i])+(math.log10(f[i+1])-math.log10(f[i]))*math.log10(abs(A[i]))/(math.log10(abs(A[i]))-math.log10(abs(A[i+1])))
            ugb=10**lf; ph=[np.angle(A[j],deg=True) for j in (i,i+1)]
            ph=[x-360 if x>0 else x for x in ph]
            frac=(lf-math.log10(f[i]))/(math.log10(f[i+1])-math.log10(f[i]))
            pm=180+ph[0]+frac*(ph[1]-ph[0]); break
    af=float(abs(A[np.argmin(abs(f-FCHOP))]))
    return dict(gain_dB=round(gain,2), ugb_MHz=round(ugb/1e6,3) if ugb else None,
                pm_deg=round(pm,1) if pm is not None else None,
                A_fchop_dB=round(20*math.log10(af),2))

def eval_variant(name, corners):
    decks={}
    for c in corners:
        decks[f"psrr_{name}_{c}"]=build(name,c,"psrr")
        decks[f"ac_{name}_{c}"]=build(name,c,"ac")
    bad=run_decks(decks)
    row=dict(note=VARIANTS[name]["note"], bad=bad, corners={})
    for c in corners:
        dd=R.parse_raw(M45/"raw"/f"psrr_{name}_{c}.raw"); f=dd["frequency"].real
        y=-20*np.log10(np.abs(dd["v(out)"]/dd["v(vdd)"]))
        v=M44.logv(M45, f"psrr_{name}_{c}")
        try:
            marg,gm,ids=M44.margins_from(v,R.DEVICES,prefix="m.xota.")
            mm=min(marg.values()); md=min(marg,key=marg.get)
        except Exception as e:
            marg,mm,md={},None,str(e)
        row["corners"][c]=dict(
            psrr_dB={f"{fq:g}Hz":round(R.at_freq(f,y,fq),1) for fq in (500,10000,100000,409600,1e6)},
            ac=ac_metrics(f"ac_{name}_{c}"), idd_mA=round(-v["i(vdd)"]*1000,4),
            power_mW=round(-v["i(vdd)"]*CORN[c][3]*1000,3), vout=round(v["v(out)"],4),
            min_margin_mV=mm, min_dev=md, margins_mV=marg)
        r=row["corners"][c]
        print(name,c,"PSRRf",r["psrr_dB"]["409600Hz"],"PM",r["ac"]["pm_deg"],"UGB",r["ac"]["ugb_MHz"],
              "gain",r["ac"]["gain_dB"],"Af",r["ac"]["A_fchop_dB"],"IDD",r["idd_mA"],"marg",mm,md,flush=True)
    return row

def save(name,obj):
    (M45/name).write_text(json.dumps(obj,indent=1)); print("saved",name,flush=True)

# ---- sweep3: chop switch Ron is PM limiter (found via invalid 6V chopvdd deck) ----
def sw_mods(wi=None, wm=None, wcl=None):
    mods=[]
    for a,b in (("Xswi1n inp chop g1 vss nfet_03v3 w=2.0u","n"),("Xswi1p inp chop_b g1 vdd pfet_03v3 w=2.0u","p"),
                ("Xswi2n inn chop_b g1 vss nfet_03v3 w=2.0u","n"),("Xswi2p inn chop g1 vdd pfet_03v3 w=2.0u","p"),
                ("Xswi3n inn chop g2 vss nfet_03v3 w=2.0u","n"),("Xswi3p inn chop_b g2 vdd pfet_03v3 w=2.0u","p"),
                ("Xswi4n inp chop_b g2 vss nfet_03v3 w=2.0u","n"),("Xswi4p inp chop g2 vdd pfet_03v3 w=2.0u","p")):
        if wi: mods.append((a, a.replace("w=2.0u", f"w={wi}u")))
    for a in ("Xswm1n nd1a chbr nd1c vss nfet_03v3 w=3.0u","Xswm2n nd1a chbr_b nd2c vss nfet_03v3 w=3.0u",
              "Xswm3n nd2a chbr nd2c vss nfet_03v3 w=3.0u","Xswm4n nd2a chbr_b nd1c vss nfet_03v3 w=3.0u"):
        if wm: mods.append((a, a.replace("w=3.0u", f"w={wm}u")))
    for a in ("Xcla0 nd1a nd1a cla0 vss nfet_03v3 w=10u","Xcla1 cla0 cla0 vss vss nfet_03v3 w=10u",
              "Xclb0 nd2a nd2a clb0 vss nfet_03v3 w=10u","Xclb1 clb0 clb0 vss vss nfet_03v3 w=10u"):
        if wcl: mods.append((a, a.replace("w=10u", f"w={wcl}u")))
    return mods
CHBR24=[("Vchbr chbr 0 1.6","Vchbr chbr 0 2.4")]
for base_name,base_mods in (("base",[]),("in10L16",both(IN1,IN2,m=10,l=1.6)),
                            ("in12L15",both(IN1,IN2,m=12,l=1.5)),("in10",both(IN1,IN2,m=10))):
    var(f"{base_name}_sw6_9", base_mods+sw_mods(6,9), note=f"{base_name}+inputTG w6 branch w9")
    var(f"{base_name}_sw10_15", base_mods+sw_mods(10,15), note=f"{base_name}+inputTG w10 branch w15")
    var(f"{base_name}_sw4_6", base_mods+sw_mods(4,6), note=f"{base_name}+inputTG w4 branch w6")
    var(f"{base_name}_chbr24", base_mods, bias_mods=CHBR24, note=f"{base_name}+branch gate 2.4V")
    var(f"{base_name}_sw6_9_chbr24", base_mods+sw_mods(6,9), bias_mods=CHBR24, note=f"{base_name}+sw6/9+chbr2.4")
    var(f"{base_name}_sw6_9_cl3", base_mods+sw_mods(6,9,3), note=f"{base_name}+sw6/9+clamp w3")
# corrected chopvdd: high gate tracks vdd (DC 0 rel vdd), low gate gnd
VARIANTS["chopvdd_fix"]=dict(mods=[],extra="",bias_mods=[],note="chop high gate =vdd (correct)",chopvdd_fix=True)
VARIANTS["in12L15_sw6_9_chopvddfix"]=dict(mods=both(IN1,IN2,m=12,l=1.5)+sw_mods(6,9),extra="",bias_mods=[],
    note="in12L15 sw6/9 chopvdd correct",chopvdd_fix=True)
# tail cascode with ideal gate bias (labelled): pb_tailc = vdd-1.25 via extra source in build? use bias_mods per corner impossible;
# use extra with voltage source to vdd: Vbtc pb_tailc vdd -1.25
var("tailcasc_ideal", [(TAIL,"Xmtail ntc pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=24 par=24\n"
                             "Xmtc nt pb_tailc ntc ntc pfet_03v3 w=10u l=1.0u m=24 par=24")],
    extra="Vbtc pb_tailc vdd -1.25", note="tail cascode ideal gate bias vdd-1.25 (labelled)")
var("in12L15_sw6_9_tailcasc_ideal", both(IN1,IN2,m=12,l=1.5)+sw_mods(6,9)+
    [(TAIL,"Xmtail ntc pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=24 par=24\n"
           "Xmtc nt pb_tailc ntc ntc pfet_03v3 w=10u l=1.0u m=24 par=24")],
    extra="Vbtc pb_tailc vdd -1.25", note="in12L15 sw6/9 tailcasc ideal bias")

_orig_build=build
def build(name, corner, kind):
    t=_orig_build(name,corner,kind)
    if VARIANTS[name].get("chopvdd_fix"):
        vdd=CORN[corner][3]
        t=t.replace(f"Vchop chop 0 {vdd}", "Vchop chop vdd 0")
    return t

if __name__=="__main__":
    which=sys.argv[1:] or ["sweep1"]
    if "sweep1" in which:
        names=["base","in10","in10L16","in12L15","pole1","pole2","pole3","pmirlong",
               "tailcasc","in10_tailcasc","chopvdd","in10_chopvdd","pole1_chopvdd"]+\
              [f"ffcap{c}" for c in ("0.2p","0.5p","1p","2p")]+\
              [f"in10_ffcap{c}" for c in ("0.2p","0.5p","1p","2p")]
        out={}
        for n in names: out[n]=eval_variant(n,["ss105","ssm40"])
        save("results_sweep1.json",out)
    if "sweep2" in which:
        names=[n for n in VARIANTS if n.startswith("cc")]
        out={}
        for n in names: out[n]=eval_variant(n,["ss105","ssm40"])
        save("results_sweep2.json",out)
    if "sweep3" in which:
        names=[]
        for b in ("base","in10L16","in12L15","in10"):
            names+=[f"{b}_sw6_9",f"{b}_sw10_15",f"{b}_sw4_6",f"{b}_chbr24",f"{b}_sw6_9_chbr24",f"{b}_sw6_9_cl3"]
        names+=["chopvdd_fix","in12L15_sw6_9_chopvddfix","tailcasc_ideal","in12L15_sw6_9_tailcasc_ideal"]
        out={}
        for n in names: out[n]=eval_variant(n,["ss105","ssm40"])
        save("results_sweep3.json",out)
    if "sweep4" in which:
        def V(name,mods,extra="",chopfix=False,note=""):
            VARIANTS[name]=dict(mods=mods,extra=extra,bias_mods=[],note=note,chopvdd_fix=chopfix)
        sw=sw_mods(6,9)
        for inm,inl in ((13,1.5),(14,1.5),(14,1.4),(16,1.4),(12,1.3),(15,1.5)):
            V(f"in{inm}L{str(inl).replace('.','')}_sw6_9", both(IN1,IN2,m=inm,l=inl)+sw, note=f"in{inm}L{inl} sw6/9")
            V(f"in{inm}L{str(inl).replace('.','')}_sw6_9_cvf", both(IN1,IN2,m=inm,l=inl)+sw, chopfix=True,
              note=f"in{inm}L{inl} sw6/9 chop-driver-vdd realistic")
        V("in12L15_sw5_8", both(IN1,IN2,m=12,l=1.5)+sw_mods(5,8), note="sw5/8")
        V("in12L15_swi6_only", both(IN1,IN2,m=12,l=1.5)+sw_mods(6,None), note="input TG w6 only")
        V("in12L15_swm9_only", both(IN1,IN2,m=12,l=1.5)+sw_mods(None,9), note="branch w9 only")
        V("in12L15_sw6_9_pole", both(IN1,IN2,m=12,l=1.5)+sw+both(F1,F2,m=6,l=4.5)+both(NC1,NC2,m=10),
          note="+fold6L45 ncasc10")
        V("in14L15_sw6_9_pole_cvf", both(IN1,IN2,m=14,l=1.5)+sw+both(F1,F2,m=6,l=4.5)+both(NC1,NC2,m=10),
          chopfix=True, note="in14 pole chopvddfix")
        V("in12L15_sw6_9_ccnd", both(IN1,IN2,m=12,l=1.5)+sw, extra="Ccc out ncc 2p\nRcc ncc nd2c 2k", note="+ccnd2p2k")
        for dv in ("0.8","0.95","1.1"):
            V(f"tailcasc_ideal{dv}", [(TAIL,"Xmtail ntc pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=24 par=24\n"
                "Xmtc nt pb_tailc ntc ntc pfet_03v3 w=10u l=1.0u m=24 par=24")],
              extra=f"Vbtc pb_tailc vdd -{dv}\n.nodeset v(out)=1.65 v(xota.nt)=2.55 v(xota.ntc)=2.8",
              note=f"tailcasc ideal pb_tailc=vdd-{dv} nodeset")
        names=[n for n in VARIANTS if n.startswith(("in13","in14","in16","in15","in12L13","in12L15_sw5","in12L15_swi","in12L15_swm","in12L15_sw6_9_pole","in12L15_sw6_9_ccnd","tailcasc_ideal0","tailcasc_ideal1"))]
        out={}
        for n in names: out[n]=eval_variant(n,["ss105","ssm40"])
        save("results_sweep4.json",out)
    if "sweep5" in which:
        def V(name,mods,extra="",chopfix=False,note=""):
            VARIANTS[name]=dict(mods=mods,extra=extra,bias_mods=[],note=note,chopvdd_fix=chopfix)
        CC="Ccc out ncc 2p\nRcc ncc nd2c 2k"
        combos=[
         ("c1_in12L13_sw6_9_ccnd",both(IN1,IN2,m=12,l=1.3)+sw_mods(6,9),CC,False),
         ("c1_in12L13_sw6_9_ccnd_cvf",both(IN1,IN2,m=12,l=1.3)+sw_mods(6,9),CC,True),
         ("c2_in13L14_sw6_9_ccnd_cvf",both(IN1,IN2,m=13,l=1.4)+sw_mods(6,9),CC,True),
         ("c3_in14L15_sw10_15_ccnd_cvf",both(IN1,IN2,m=14,l=1.5)+sw_mods(10,15),CC,True),
         ("c4_in16L14_sw10_15_ccnd_cvf",both(IN1,IN2,m=16,l=1.4)+sw_mods(10,15),CC,True),
         ("c5_in12L13_sw5_8_ccnd_cvf",both(IN1,IN2,m=12,l=1.3)+sw_mods(5,8),CC,True),
         ("c6_in14L14_sw6_12_ccnd_cvf",both(IN1,IN2,m=14,l=1.4)+sw_mods(6,12),CC,True),
         ("c7_in12L13_sw6_9_foldL4_cvf",both(IN1,IN2,m=12,l=1.3)+sw_mods(6,9)+both(F1,F2,l=4.0),"",True),
         ("c8_in12L13_sw6_9_ncasc8L25_cvf",both(IN1,IN2,m=12,l=1.3)+sw_mods(6,9)+both(NC1,NC2,m=8,l=2.5),"",True),
         ("c9_in13L13_sw6_9_ccnd_cvf",both(IN1,IN2,m=13,l=1.3)+sw_mods(6,9),CC,True),
         ("c10_in12L12_sw6_9_ccnd_cvf",both(IN1,IN2,m=12,l=1.2)+sw_mods(6,9),CC,True),
        ]
        for n,mods,extra,cvf in combos: V(n,mods,extra,cvf,n)
        # tail cascode gate inside subckt = pb_tail; and diode-shifted internal bias
        V("tailcasc_gatepbtail",[(TAIL,"Xmtail ntc pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=24 par=24\n"
            "Xmtc nt pb_tail ntc ntc pfet_03v3 w=10u l=1.0u m=24 par=24")],note="tail casc gate=pb_tail")
        V("c11_in12L13_sw6_9_tailcasc_cvf",both(IN1,IN2,m=12,l=1.3)+sw_mods(6,9)+
          [(TAIL,"Xmtail ntc pb_tail vdd vdd pfet_03v3 w=10u l=1.0u m=24 par=24\n"
                 "Xmtc nt pb_tail ntc ntc pfet_03v3 w=10u l=1.0u m=24 par=24")],chopfix=True,
          note="c11 tailcasc gate=pb_tail cvf")
        out={}
        for n,_,_,_ in combos: out[n]=eval_variant(n,["ss105","ssm40"])
        for n in ("tailcasc_gatepbtail","c11_in12L13_sw6_9_tailcasc_cvf"):
            out[n]=eval_variant(n,["ss105","ssm40"])
        save("results_sweep5.json",out)
    if "sweep6" in which:
        def V(name,mods,extra="",chopfix=True,bias_mods=[],note=""):
            VARIANTS[name]=dict(mods=mods,extra=extra,bias_mods=bias_mods,note=note,chopvdd_fix=chopfix)
        CC="Ccc out ncc 2p\nRcc ncc nd2c 2k"
        combos=[
         ("d1_in12L11_sw6_9_ccnd_cvf",both(IN1,IN2,m=12,l=1.1)+sw_mods(6,9),CC,[]),
         ("d2_in13L12_sw6_9_ccnd_cvf",both(IN1,IN2,m=13,l=1.2)+sw_mods(6,9),CC,[]),
         ("d3_in12L12_sw5_8_ccnd_cvf",both(IN1,IN2,m=12,l=1.2)+sw_mods(5,8),CC,[]),
         ("d4_in12L12_sw6_9_cl3_ccnd_cvf",both(IN1,IN2,m=12,l=1.2)+sw_mods(6,9,3),CC,[]),
         ("d5_in12L12_sw6_9_cvf_nocc",both(IN1,IN2,m=12,l=1.2)+sw_mods(6,9),"",[]),
         ("d6_in14L12_sw6_9_ccnd_cvf",both(IN1,IN2,m=14,l=1.2)+sw_mods(6,9),CC,[]),
         ("d7_in12L12_sw6_9_ccnd_cvf_chbrvdd",both(IN1,IN2,m=12,l=1.2)+sw_mods(6,9),CC,
          [("Vchbr chbr 0 1.6","Vchbr chbr vdd -1.4")]),
         ("d8_in12L12_sw6_9_ccnd1p_cvf",both(IN1,IN2,m=12,l=1.2)+sw_mods(6,9),
          "Ccc out ncc 1p\nRcc ncc nd2c 1k",[]),
        ]
        for n,mods,extra,bm in combos: V(n,mods,extra,True,bm,n)
        out={}
        for n,_,_,_ in combos: out[n]=eval_variant(n,["ss105","ssm40"])
        save("results_sweep6.json",out)
    if "sweep7" in which:
        def V(name,mods,extra="",chopfix=True,bias_mods=[],note=""):
            VARIANTS[name]=dict(mods=mods,extra=extra,bias_mods=bias_mods,note=note,chopvdd_fix=chopfix)
        CC="Ccc out ncc 2p\nRcc ncc nd2c 2k"
        combos=[
         ("e1_in14L11_sw6_9_ccnd_cvf",both(IN1,IN2,m=14,l=1.1)+sw_mods(6,9)),
         ("e2_in15L12_sw6_9_ccnd_cvf",both(IN1,IN2,m=15,l=1.2)+sw_mods(6,9)),
         ("e3_in14L12_sw5_8_ccnd_cvf",both(IN1,IN2,m=14,l=1.2)+sw_mods(5,8)),
         ("e4_in14L12_sw6_9_cl3_ccnd_cvf",both(IN1,IN2,m=14,l=1.2)+sw_mods(6,9,3)),
         ("e5_in16L12_sw6_9_ccnd_cvf",both(IN1,IN2,m=16,l=1.2)+sw_mods(6,9)),
         ("e6_in14L12_sw6_9_ccnd_cvf_cnb1p",both(IN1,IN2,m=14,l=1.2)+sw_mods(6,9)),
        ]
        for n,mods in combos:
            bm=[("Cnb nb_cascn 0 10.0p","Cnb nb_cascn 0 1p")] if n.startswith("e6") else []
            V(n,mods,CC,True,bm,n)
        out={}
        for n,_ in combos: out[n]=eval_variant(n,["ss105","ssm40"])
        save("results_sweep7.json",out)
    if "final" in which:
        # candidate d6/e-best defined in sweep6/7; re-define here for standalone run
        def V(name,mods,extra="",chopfix=True,bias_mods=[],note=""):
            VARIANTS[name]=dict(mods=mods,extra=extra,bias_mods=bias_mods,note=note,chopvdd_fix=chopfix)
        CC="Ccc out ncc 2p\nRcc ncc nd2c 2k"
        cand_mods=both(IN1,IN2,m=14,l=1.2)+sw_mods(6,9)
        V("cand",cand_mods,CC,True,[],"in14L12 sw6/9 ccnd2p2k chop-driver-vdd")
        V("cand_idealchop",cand_mods,CC,False,[],"cand ideal chop gates (044 deck convention)")
        out={}
        out["cand_allcorners"]=eval_variant("cand",["ss105","ssm40","tt27","tt105","ttm40","ff105","ffm40"])
        out["cand_idealchop_ss"]=eval_variant("cand_idealchop",["ss105","ssm40"])
        # noise ss105 cand vs base
        decks={}
        for name in ("cand","base"):
            if name=="base": VARIANTS["base"]=dict(mods=[],extra="",bias_mods=[],note="base")
            decks[f"noise_{name}_ss105"]=build(name,"ss105","noise")
            decks[f"noise_{name}_ssm40"]=build(name,"ssm40","noise")
        bad=run_decks(decks); out["noise_bad"]=bad; out["noise"]={}
        for name in ("cand","base"):
            for corner in ("ss105","ssm40"):
                dn=R.parse_raw(M45/"raw"/f"noise_{name}_{corner}.raw"); fx=dn["frequency"].real
                psd=np.abs(dn["inoise_spectrum"])**2
                out["noise"][f"{name}_{corner}"]=dict(inoise_nV={
                    f"{fq:g}Hz":round(float(np.sqrt(np.exp(np.interp(np.log(fq),np.log(fx),np.log(psd))))*1e9),2)
                    for fq in (100,10000,100000,409600)})
                print("NOISE",name,corner,out["noise"][f"{name}_{corner}"],flush=True)
        save("results_final.json",out)
    print("DONE",which)
