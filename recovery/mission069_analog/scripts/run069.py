#!/usr/bin/env python3
"""Mission069-B parallel AFE: ledger arithmetic, OTA follower .noise WL variants,
PGA chopped-tran switch variants (045 decks transformed), BG068 const-trim
slope-recenter analysis on measured per-seed data. Production HOLD."""
import subprocess, re, json, math, pathlib, concurrent.futures
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks","logs","raw","results"): (M/d).mkdir(exist_ok=True)
out = {}

# ---------- 1. Area ledger (arithmetic on 063/064 evidence) ----------
# per-ch drawn MOS 317842 (OTA17915 aux86087 PGA58346 drv2x130113 intsw15052 comp10329)
# compact passives/ch 66176; shared MOS 96926; resbank compact 24619 once
per_ch_mos_drawn = 17915+86087+58346+130113+15052+10329
shared = 4039+21835+48654+22398
baseline_compact_passive = 3*(per_ch_mos_drawn+66176)+shared+24619
drawn_sparse = 1564349  # 063 json
variants = {
 "drawn_sparse_063": drawn_sparse,
 "baseline_drawnMOS_compactPassive_063": baseline_compact_passive,
 "baseline_compactMOS_064_0b": 687426,
 "CCIA_parallel_064": 513426, "CT_parallel_064": 439926,
 "capshare_parallel_064": 406926}
ledger = {}
for k,v in variants.items():
    ledger[k] = dict(area_um2=v, margin_vs_1p5M=1500000-v,
        margin_pct=round((1500000-v)/1500000*100,1),
        with_15pct_guard_route_E=round(v*1.15),
        margin_15pct=1500000-round(v*1.15))
# headroom spend options (ESTIMATE): input WL x4: input pair gate area 2*240*10=4800um2/ch
# drawn OTA core 17915 for ~? ; allowance 3x core growth/ch = 2*17915*3
ledger["spend_options_E"] = dict(
  inputWLx4_3ch_allowance_um2=3*2*17915,  # tripling core footprint allowance, generous
  Cs_2p_to_8p_3ch_um2=round(3*6*769.5), Cfb_LPF_31p8_3ch_um2=round(3*31.8*769.5),
  note="ESTIMATE allowances at 769.5um2/pF compact pitch; drawn sparse has NO margin")
out["ledger"] = ledger
print("LEDGER", json.dumps(ledger, indent=1))

# ---------- 2. OTA follower noise, input WL variants ----------
deck45 = (REC/"mission045_pga/pga/decks/base_ss105_tran_dc0.spice").read_text()
core0 = re.search(r'(\.subckt pga_core.*?\.ends pga_core)', deck45, re.S).group(1)
def noise_deck(name, corner, temp, vdd, fnoi, variant):
    core = core0
    if variant=="inW2":  core = core.replace("w=10u l=2u m=24 par=24","w=10u l=2u m=48 par=48")
    if variant=="inL2":  core = core.replace("w=10u l=2u m=24 par=24","w=10u l=4u m=24 par=24")
    if variant=="inWL4": core = core.replace("w=10u l=2u m=24 par=24","w=10u l=4u m=48 par=48")
    if variant=="inWL4_foldL2":  # also fold devices l6->l12 (WLx2)
        core = core.replace("w=10u l=2u m=24 par=24","w=10u l=4u m=48 par=48")
        core = core.replace("w=10u l=6u m=16 par=16","w=10u l=12u m=16 par=16")
    ks = 1.10 if variant=="ks110" else 1.0
    lib = {"ss":"ss","tt":"typical","ff":"ff"}[corner]
    return f"""{name}
.include {PDK}/design.ngspice
.param fnoicor={fnoi}
.lib {PDK}/sm141064.ngspice {lib}
.lib {PDK}/sm141064.ngspice res_{lib}
.options temp={temp}
{core}
Vdd vdd 0 {vdd}
Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=1u m=6 par=6
Xmbbias pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xmbnr pb_fold pb_fold 0 0 nfet_03v3 w=10u l=6u m=2 par=2
Xsrcnb nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1
Rnb nb_cascn nxb 90k
Cnb nb_cascn 0 10p
Ipb pb_tail 0 {18.0*ks}u
Ipb2 pb_bias 0 {6.0*ks}u
Inb 0 pb_fold {11.75*ks}u
Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vchbr chbr 0 1.6
Vchbrb chbr_b 0 0
Vin inp 0 1.65 ac 1
Xpga inp out out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c pga_core
Cl out 0 3p
.control
op
print v(out) i(vdd)
noise v(out) Vin dec 20 1 100k
setplot noise1
wrdata {M}/raw/{name}.txt frequency onoise_spectrum
.endc
.end
"""
def run_one(job):
    name, deck = job
    (M/f"decks/{name}.spice").write_text(deck)
    if (M/f"logs/{name}.log").exists() and ((M/f"raw/{name}.raw").exists() or (M/f"raw/{name}.txt").exists()):
        return name, 0
    r = subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=900)
    (M/f"logs/{name}.log").write_text(r.stdout+r.stderr)
    return name, r.returncode
jobs=[]; meta={}
for variant in ("base","inW2","inL2","inWL4","inWL4_foldL2","ks110"):
    for corner,temp,vdd in (("ss",105,3.0),("tt",27,3.3)):
        for fnoi in (0,1):
            n=f"noise_{variant}_{corner}{temp}_f{fnoi}"
            jobs.append((n, noise_deck(n,corner,temp,vdd,fnoi,variant))); meta[n]=(variant,corner,temp,fnoi)
with concurrent.futures.ThreadPoolExecutor(4) as ex: print("noise decks", list(ex.map(run_one,jobs)))
noise={}
for n,(variant,corner,temp,fnoi) in meta.items():
    a=np.loadtxt(M/f"raw/{n}.txt"); f=a[:,0]; psd=a[:,3]**2  # onoise V/rtHz
    def integ(f1,f2):
        m=(f>=f1)&(f<=f2); return float(np.sqrt(np.trapz(psd[m],f[m]))*1e6)
    log=(M/f"logs/{n}.log").read_text()
    idd=re.search(r'i\(vdd\)\s*=\s*([-+.0-9eE]+)',log)
    noise[n]=dict(variant=variant,corner=f"{corner}{temp}",fnoicor=fnoi,
        uVrms_1_500=round(integ(1,500),3), uVrms_10_500=round(integ(10,500),3),
        nVrtHz_100Hz=round(float(np.interp(100,f,a[:,3]))*1e9,1),
        nVrtHz_10kHz=round(float(np.interp(10000,f,a[:,3]))*1e9,1),
        idd_uA=round(abs(float(idd.group(1)))*1e6,1) if idd else None)
out["ota_noise_follower"]=noise
for k,v in noise.items(): print(k,v)

# SNDR arithmetic: ADC f0/f1 anchors 062 (ss125) + PGA LPF est 045 ss105 0.602uV in-ref
def sndr(sig_mVpk, noise_uV): return round(20*math.log10(sig_mVpk*1e3/math.sqrt(2)/noise_uV),2)
adc_f0, adc_f1 = 5.533, 18.519
flick = math.sqrt(adc_f1**2-adc_f0**2)
sndr_rows={}
for r in (1.0,0.4,0.3,0.2,0.0):
    adc=math.sqrt(3.25**2+adc_f0**2+(r*flick)**2)  # 062 non-flicker floor 3.25uV
    tot20=math.sqrt(0.602**2+(adc/8)**2)
    sndr_rows[f"chop_r{r}"]=dict(adc_uV=round(adc,2),sndR201=sndr(201,adc),
        sndR20_viaPGA8_inclADC=sndr(20,tot20),tot20_uV=round(tot20,3))
sndr_rows["budget20_uV"]=0.795
sndr_rows["adc_allowance_uV_if_PGA0p602"]=round(8*math.sqrt(0.795**2-0.602**2),2)
sndr_rows["pga_only_045_LPF"]=dict(uV=0.602,sndr20=sndr(20,0.602))
out["sndr_arith_E"]=sndr_rows; print("SNDR",sndr_rows)

# ---------- 3. PGA dynamic gain variants (045 decks) ----------
def pga_deck(name, cornerfile, vinfile, variant):
    t=(REC/f"mission045_pga/pga/decks/base_{cornerfile}_tran_{vinfile}.spice").read_text()
    t=t.replace(".tran 1n 73.2418u",".tran 1n 48.82812u")
    t=re.sub(r'write \S+raw', f'write {M}/raw/{name}.raw', t)
    if variant in ("swi1","swi1_chbr12"):
        t=t.replace("w=2.0u l=0.5u","w=1.0u l=0.5u")
    if variant=="swi05_swm15":
        t=t.replace("w=2.0u l=0.5u","w=0.5u l=0.5u").replace("w=3.0u l=0.5u","w=1.5u l=0.5u")
    if variant in ("chbr12","swi1_chbr12"):
        t=t.replace("PULSE(1.6 0","PULSE(1.2 0").replace("PULSE(0 1.6","PULSE(0 1.2")
    if variant=="swm15":
        t=t.replace("w=3.0u l=0.5u","w=1.5u l=0.5u")
    return t
# raw parser (ngspice ascii raw from 045 method)
def parse_raw(path):
    txt=path.read_text(errors="ignore"); lines=txt.splitlines()
    vars_=[]; i=0
    while i<len(lines):
        if lines[i].startswith("Variables:"):
            i+=1
            while i<len(lines) and not lines[i].startswith("Values:"):
                p=lines[i].split()
                if len(p)>=2: vars_.append(p[1])
                i+=1
            break
        i+=1
    vals=[]; i+=1
    row=[]
    for ln in lines[i:]:
        p=ln.split()
        if not p: continue
        try: nums=[float(x) for x in p]
        except: continue
        if len(row)==0 and len(nums)>=2: row=nums[1:]
        else: row+=nums
        if len(row)>=len(vars_): vals.append(row[:len(vars_)]); row=[]
    a=np.array(vals); return {v:a[:,j] for j,v in enumerate(vars_)}
T=2.441406e-6
jobs=[]; 
for variant in ("base","swi1","swi05_swm15","swm15","chbr12","swi1_chbr12"):
    for cornerfile in ("ss105","ffm40"):
        for vinfile in ("dc0","dcp20","dcm20"):
            n=f"pga_{variant}_{cornerfile}_{vinfile}"
            jobs.append((n,pga_deck(n,cornerfile,vinfile,variant)))
with concurrent.futures.ThreadPoolExecutor(4) as ex: print("pga decks",list(ex.map(run_one,jobs)))
pga={}
for variant in ("base","swi1","swi05_swm15","swm15","chbr12","swi1_chbr12"):
    for cornerfile in ("ss105","ffm40"):
        st={}
        for vinfile in ("dc0","dcp20","dcm20"):
            dd=parse_raw(M/f"raw/pga_{variant}_{cornerfile}_{vinfile}.raw")
            t,v=dd["time"],dd["v(out)"]; m=t>=29.29687e-6
            st[vinfile]=dict(mean=float(np.mean(v[m])),ripple_pp_mV=float((v[m].max()-v[m].min())*1e3),
                             idd_mA=float(-np.mean(dd["i(vdd)"][m])*1e3))
        gp=(st["dcp20"]["mean"]-st["dc0"]["mean"])/0.02; gm=(st["dcm20"]["mean"]-st["dc0"]["mean"])/-0.02
        pga[f"{variant}_{cornerfile}"]=dict(gain_avg=round((gp+gm)/2,4),
            gain_err_pct=round(((gp+gm)/2/-8-1)*100,3),asym_pct=round(abs(gp-gm)/8*100,3),
            offset_out_uV=round((st["dc0"]["mean"]-1.45)*1e6,1),
            ripple_pp_mV_dcp20=round(st["dcp20"]["ripple_pp_mV"],2),idd_mA=round(st["dc0"]["idd_mA"],4))
        print(variant,cornerfile,pga[f"{variant}_{cornerfile}"])
out["pga_dyn"]=pga

# ---------- 4. BG068 analysis: slope recenter sweep on const-trim measured seeds ----------
r=json.load(open(REC/"mission068_bg/results/results068.json"))
TEMPS=np.array([-40,27,85,105.]); 
def yield_rows(rows, slope_shift_uVK=0.0):
    npass=0; maxerrs=[]; boxes=[]
    for row in [x for x in rows if "err_mV" in x]:
        V=np.array([row["err_mV"][str(int(t))] for t in TEMPS])+slope_shift_uVK*(TEMPS-27)/1000
        me=np.max(np.abs(V)); box=(V.max()-V.min())/1.216/145*1e3  # mV->ppm: /1216mV/145*1e6
        box=(V.max()-V.min())/1216/145*1e6
        maxerrs.append(me); boxes.append(box); npass+=bool(me<=1.824 and box<=25)
    return dict(yield_gate=f"{npass}/{len(rows)}",max_err_mean_mV=round(float(np.mean(maxerrs)),3),
                max_err_max_mV=round(float(np.max(maxerrs)),3),box_mean_ppmK=round(float(np.mean(boxes)),2))
bg={}
for mode in ("untrim","const","twopoint"):
    for c in ("tt","ss","ff"):
        v=r["mc"][f"{mode}_{c}"]
        bg[f"{mode}_{c}"]=dict(n=v["n"],yield_reported=v["yield_gate"],
            yield_vs_30seeds=f"{v['yield_gate'].split('/')[0]}/30",
            v27_sigma_mV=round(v["v27_mV"]["sigma"],3),max_err_mean_mV=round(v["max_err_mV"]["mean"],3),
            box_mean_ppmK=round(v["box_ppmK"]["mean"],2))
sweep={}
for shift in np.arange(-6,6.01,1.0):
    tot=0; row={}
    for c in ("tt","ss","ff"):
        y=yield_rows(r["mc"][f"const_{c}"]["per_seed"],float(shift)); row[c]=y
        tot+=int(y["yield_gate"].split("/")[0])
    sweep[f"shift{shift:+.0f}uVK"]=dict(total_pass_of_87=tot,**row)
    print("BG shift",shift,tot,{c:row[c]["yield_gate"] for c in row})
bg["const_slope_recenter_sweep_E"]=sweep
bg["dac"]=dict(lsb_mV={c:round(r["nominal_dac"][c]["lsb_mV_27"],3) for c in ("tt","ss","ff")},
    codes_const={c:[min(r["mc"][f"const_{c}"]["codes"].values()),max(r["mc"][f"const_{c}"]["codes"].values())] for c in ("tt","ss","ff")},
    twopoint_k_uVK={c:[min(r["mc"][f"twopoint_{c}"]["k_uV_K"].values()),max(r["mc"][f"twopoint_{c}"]["k_uV_K"].values())] for c in ("tt","ss","ff")},
    note="twopoint PTAT actuator in 068 is behavioral alpha*|ibp|; const DAC is transistor. ff n<30 = no-OP seeds count as FAIL vs 30.")
out["bg068_analysis"]=bg
json.dump(out,open(M/"results/results069.json","w"),indent=1)
print("DONE069")
