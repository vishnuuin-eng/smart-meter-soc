"""Mission047-A behavioral ngspice: LPF-to-SC-ADC interface candidates.
Ideal PGA source (Vcm=1.45, signal -160mV = PGAx8 of +20mV), ADC Cs=2pF
phi1 sample (534ns) / phi2 reset-to-Vcm, Fs=819.2k (T=1.220703us).
Behavioral only: driver = single-pole VCVS macromodel, switches Ron=200.
VERIFIED only for behavioral deck arithmetic, NOT transistor qualification."""
import subprocess, pathlib, json, math, statistics as st
D = pathlib.Path(__file__).parent
(D/"decks").mkdir(exist_ok=True); (D/"results").mkdir(exist_ok=True)
T=1.220703125e-6; VSIG=1.29
ADC = """
Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 534n 1.220703u)
Vphi2 phi2 0 PULSE(0 3.3 610n 2n 2n 534n 1.220703u)
S1 ns {node} phi1 0 sw
S2 ns vcm phi2 0 sw
S3 nb vcm phi1 0 sw
S4 nb vcm phi2 0 sw
Cs ns nb 2p
.model sw sw(vt=1.65 vh=0.1 ron=200 roff=1e12)
Vvcm vcm 0 1.45
.ic v(ns)=1.45 v(nb)=1.45
"""
def deck(name, front, node, extra_ic=""):
    t=f"""* {name} behavioral
Vsrc src 0 {VSIG}
{front}
{ADC.format(node=node)}
{extra_ic}
.tran 2n 122.0703u
.control
run
wrdata {D}/results/{name}.txt v(ns) v({node})
.endc
.end
"""
    p=D/"decks"/f"{name}.spice"; p.write_text(t)
    r=subprocess.run(["ngspice","-b",str(p)],capture_output=True,text=True,timeout=300)
    (D/"results"/f"{name}.log").write_text(r.stdout+r.stderr)
    return r.returncode
def sampled(name):
    data=[]
    for line in (D/"results"/f"{name}.txt").read_text().splitlines():
        x=[float(v) for v in line.split()]
        if len(x)>=4: data.append(x)
    vals=[]
    for k in range(80,100):
        tt=k*T+530e-9
        row=min(data,key=lambda r:abs(r[0]-tt)); vals.append(row[1])
    nodevals=[r[3] for r in data if r[0]>100*T-20e-6]
    return vals,nodevals
results={}
def run(name, front, node, ic=""):
    rc=deck(name,front,node,ic); vals,nodevals=sampled(name)
    err=[(v-VSIG)*1000 for v in vals]
    results[name]=dict(rc=rc, sampled_err_mV=[round(e,3) for e in err],
        mean_err_mV=round(st.mean(err),3), alt_pp_mV=round(max(err)-min(err),3),
        node_mean_V=round(st.mean(nodevals),5),
        node_pp_mV=round((max(nodevals)-min(nodevals))*1000,3))
    print(name, results[name], flush=True)

run("a_lpf_r400k_direct","Rlpf src lpf 400k\nClpf lpf 0 7.95p","lpf",".ic v(lpf)=1.29")
run("a_lpf_r100k_direct","Rlpf src lpf 100k\nClpf lpf 0 31.8p","lpf",".ic v(lpf)=1.29")
# driver v2: OTA follower G=gm*(lpf-bkt) into Cb (dominant pole fc=gm/(2pi*(Cb+Cs))), Rout=10Meg, no slew limit (labelled)
for fc in (200e3,500e3,1e6):
    for cb in (20e-12,40e-12):
        gm=2*math.pi*fc*(cb+2e-12)
        nm=f"b_lpf_drv{int(fc/1e3)}k_cb{int(cb*1e12)}p"
        front=(f"Rlpf src lpf 400k\nClpf lpf 0 7.95p\nGdrv 0 bkt lpf bkt {gm:.4e}\n"
               f"Rout bkt vcm 10meg\nCb bkt 0 {cb:.3e}")
        run(nm,front,"bkt",".ic v(lpf)=1.29 v(bkt)=1.29")
gm=2*math.pi*500e3*2e-12
run("b_lpf_drv500k_nobucket",f"Rlpf src lpf 400k\nClpf lpf 0 7.95p\nGdrv 0 bkt lpf bkt {gm:.4e}\nRout bkt vcm 10meg","bkt",".ic v(lpf)=1.29 v(bkt)=1.29")
front_c="""Vrefr refr 0 PULSE(0 3.3 2.30u 2n 2n 100n 2.441406u)
Sr held src refr 0 sw2
Ch held 0 8p
.model sw2 sw(vt=1.65 vh=0.1 ron=200 roff=1e12)"""
run("c_sc_held8p_2samp",front_c,"held",".ic v(held)=1.29")
front_d="""Vrefr refr 0 PULSE(0 3.3 1.08u 2n 2n 100n 1.220703u)
Sr held src refr 0 sw2
Ch held 0 16p
.model sw2 sw(vt=1.65 vh=0.1 ron=200 roff=1e12)"""
run("d_sc4_held16p_1samp",front_d,"held",".ic v(held)=1.29")
# CT load: measure lpf node directly as ADC node but Cs disconnected effect approx via huge Ron? instead separate deck handled analytically; deck with Rin and node=lpf shows combined (labelled)
run("e_ct_rin610k_plus_sc","Rlpf src lpf 400k\nClpf lpf 0 7.95p\nRin lpf vcm 610k","lpf",".ic v(lpf)=1.29")

def alias_factor(fc,Fs=819200.0):
    return 1.0+sum(2/(1+(k*Fs/fc)**2) for k in range(1,200))
noise={}; base=0.641
for fc in (200e3,500e3,1e6,2e6):
    for en in (30e-9,50e-9):
        rms=en*math.sqrt(alias_factor(fc))*math.sqrt(490)/8*1e6
        tot=math.sqrt(base**2+rms**2)
        noise[f"fc{int(fc/1e3)}k_en{int(en*1e9)}n"]=dict(alias_factor=round(alias_factor(fc),3),
            drv_inref_uV=round(rms,4),total_uV=round(tot,4),
            SNDR20_dB=round(20*math.log10(0.020/math.sqrt(2)/(tot*1e-6)),2))
print(json.dumps(noise,indent=1))
req=1/(819200*2e-12)
analytic={f"R{int(R/1e3)}k":dict(Req_kohm=round(req/1e3,1),gain_factor=round(req/(R+req),4),
    shift_mV_at_160mV=round(160*R/(R+req),1)) for R in (100e3,400e3)}
print(analytic)
(D/"results"/"results047a.json").write_text(json.dumps(
    dict(decks=results,driver_noise=noise,analytic_req=analytic),indent=1))
print("saved")
