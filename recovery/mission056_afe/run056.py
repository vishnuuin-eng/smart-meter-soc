#!/usr/bin/env python3
"""Mission056 AFE chain integration, overnight local-only, no push.
Chain: PGAx8(045/046 core, chop409.6k) -> LPF R400k/C7.95p fc50k(046)
-> driver ota_drv2_chop_x2(054, fchop102.4k=fs/8) + bucket Cb20p(047)
-> SC ADC Int1 tg049/Int2 tg_q(049/051) behavioural quantizer+ideal DAC
   [labelled] ; Vcm from ref hybrid divider+follower k0.25(051/054);
bandgap casc22+Cpg50p+Cvref47p(052/054) startup + comp t2x2 BG-fed(050).
Behavioural full SNDR 201mV/20mV with chained noise terms [E labelled].
Production HOLD. CACHE=1 reuses raw."""
import json, math, os, re, statistics, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); REC=os.path.dirname(HERE)
M49=f"{REC}/mission049_adc_bias"; M51=f"{REC}/mission051_iter"
M52=f"{REC}/mission052_iter"; M54=f"{REC}/mission054_iter"
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NG="/home/hatch/workspace/tools/ngspice/bin/ngspice"
T=1.220703125e-6; FS=819200.0
CORN={"tt27":("typical","res_typical","bjt_typical",27,3.3),
"ss105":("ss","res_ss","bjt_ss",105,3.0),"ssm40":("ss","res_ss","bjt_ss",-40,3.0),
"ff105":("ff","res_ff","bjt_ff",105,3.6),"ffm40":("ff","res_ff","bjt_ff",-40,3.6)}
RES={}
for d in ("decks","logs","raw"): os.makedirs(f"{HERE}/{d}",exist_ok=True)
def hdr(corn):
    lib,res,bjt,temp,vdd=CORN[corn]
    return (f"m056 {corn}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
      f".param sw_stat_global=0\n.lib {PDK}/sm141064.ngspice {lib}\n"
      f".lib {PDK}/sm141064.ngspice {res}\n.lib {PDK}/sm141064.ngspice {bjt}\n"
      f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
      f".include {M49}/blocks049.spice\n.include {M51}/blocks051.spice\n"
      f".include {M54}/blocks054.spice\n.include {HERE}/blocks056.spice\n"
      f".include {M52}/src/bias_gen_lp.spice\n.include {M52}/src/ota_fc_v3.spice\n"
      f".include {M52}/src/bandgap.spice\n.include {M52}/src/comp_latch.spice\n"
      f".include {M52}/src/variants050.spice\n.include {M52}/src/variants052.spice\n")
def run(name,deck):
    open(f"{HERE}/decks/{name}.spice","w").write(deck)
    r=subprocess.run([NG,"-b",f"{HERE}/decks/{name}.spice"],capture_output=True,text=True,timeout=1200)
    out=r.stdout+r.stderr; open(f"{HERE}/logs/{name}.log","w").write(out); return out
def wr(name,deck,vecs):
    if os.environ.get("CACHE") and os.path.exists(f"{HERE}/raw/{name}.csv"):
        rows=[]
        for line in open(f"{HERE}/raw/{name}.csv"):
            p=[float(x) for x in line.split()]
            rows.append([p[0]]+[p[2*i+1] for i in range(len(vecs))])
        return rows
    run(name,deck+f".control\nrun\nset filetype=ascii\nwrdata {HERE}/raw/{name}.csv {' '.join(vecs)}\n.endc\n.end\n")
    rows=[]
    for line in open(f"{HERE}/raw/{name}.csv"):
        p=[float(x) for x in line.split()]
        rows.append([p[0]]+[p[2*i+1] for i in range(len(vecs))])
    return rows
def at(rows,t,col=1): return min(rows,key=lambda r:abs(r[0]-t))[col]
def par(jobs,fn):
    with ThreadPoolExecutor(max_workers=4) as ex: return list(ex.map(fn,jobs))

def clocks(vdd):
    return f"""Vphi1 phi1 0 PULSE(0 {vdd} 0 1n 1n 534n {T})
Vphi1b phi1b 0 PULSE({vdd} 0 0 1n 1n 534n {T})
Vphi2 phi2 0 PULSE(0 {vdd} 610.35n 1n 1n 534n {T})
Vphi2b phi2b 0 PULSE({vdd} 0 610.35n 1n 1n 534n {T})
Vrst rst 0 PULSE(0 {vdd} 0 1n 1n 2.44u 1000u)
Vrstb rstb 0 PULSE(0 {vdd} 2.44u 1n 1n 997.56u 1000u)
Vphi1e phi1e 0 PULSE(0 {vdd} 0 1n 1n 474n {T})
Vphi1eb phi1eb 0 PULSE({vdd} 0 0 1n 1n 474n {T})
Vphi2e phi2e 0 PULSE(0 {vdd} 610.35n 1n 1n 474n {T})
Vphi2eb phi2eb 0 PULSE({vdd} 0 610.35n 1n 1n 474n {T})
Vchop chop 0 PULSE({vdd} 0 1.162703u 30n 30n 1.188703u 2.441406u)
Vchopb chop_b 0 PULSE(0 {vdd} 1.194703u 30n 30n 1.186703u 2.441406u)
Vchbr chbr 0 PULSE(1.6 0 1.239203u 2n 2n 1.200203u 2.441406u)
Vchbrb chbr_b 0 PULSE(0 1.6 1.246203u 2n 2n 1.193203u 2.441406u)
Vclk clk 0 PULSE(0 {vdd} 0 2n 2n 4.8828125u 9.765625u)
Vclkb clkb 0 PULSE({vdd} 0 0 2n 2n 4.8828125u 9.765625u)
"""
PGA_BIAS="""Xmbpr pb_tail_p pb_tail_p vdd vdd pfet_03v3 w=10u l=1u m=6 par=6
Xmbbias pb_bias_p pb_bias_p vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xmbnr pb_fold_p pb_fold_p 0 0 nfet_03v3 w=10u l=6u m=2 par=2
Xsrcnb nb_cascn_p pb_bias_p vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb nxb_p nxb_p 0 0 nfet_03v3 w=10u l=8u m=1 par=1
Rnbp nb_cascn_p nxb_p 90k
Cnbp nb_cascn_p 0 10p
Ipbp pb_tail_p 0 18.0u
Ipb2p pb_bias_p 0 6.0u
Inbp 0 pb_fold_p 11.75u
Xbmbpr bpb_tail bpb_tail vdd vdd pfet_03v3 w=10u l=1u m=3 par=3
Xbmbbias bpb_bias bpb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xbmbnr bpb_fold bpb_fold 0 0 nfet_03v3 w=10u l=6u m=2 par=2
Xbsrcnb bnb_cascn bpb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xbdnb bnxb bnxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1
Rbnb bnb_cascn bnxb 90k
Cbnb bnb_cascn 0 10p
Ibpb bpb_tail 0 9.0u
Ibpb2 bpb_bias 0 6.0u
Ibnb 0 bpb_fold 11.5u
"""
def chain_deck(corn,mode,vin_dc,pgacm=1.45,shift=0.0,bypass=False,drv_sub='ota_drv2_chop_x2',cdec=10,kscale=0.25):
    vdd=CORN[corn][4]
    if bypass:
        front=f"Vpgaout pgaout 0 {vin_dc}\n"
        ic=f".ic v(lpf)={vin_dc} v(drv)={vin_dc} v(out1)=1.65 v(out2)=1.65 v(qh)=1.65 v(vcm)=1.65\n"
    else:
        front=PGA_BIAS+f"""VcmP inp 0 {pgacm}
Vin vin 0 {vin_dc}
R1 vin inn 2k
Rf pgaout inn 16k
Cfb pgaout inn 47p
Xpga inp inn mid vdd 0 pb_tail_p pb_fold_p nb_cascn_p chop chop_b chbr chbr_b nd1c nd2c pga_core
Xbuf mid pgaout pgaout vdd 0 bpb_tail bpb_fold bnb_cascn chop chop_b chbr chbr_b bnd1c bnd2c buf_core
Cmid mid 0 10p
"""
        tgt=pgacm-8*(vin_dc-pgacm)
        ic=(f".ic v(lpf)={tgt} v(drv)={tgt+shift} v(pgaout)={tgt} v(inn)={pgacm} v(mid)={pgacm} "
            f"v(out1)=1.65 v(out2)=1.65 v(qh)=1.65 v(vcm)=1.65\n")
    drv_in="drvin" if shift else "lpf"
    shift_src=f"Vshift drvin lpf {shift}\n" if shift else ""
    return hdr(corn)+f"""Vdd vdd 0 {vdd}
{clocks(vdd)}{front}Rlpf pgaout lpf 400k
Clpf lpf 0 7.95p
Rpb_d pb_tail_d 0 {2.15/3e-6:.0f}
Rnb_d vdd pb_fold_d {2.45/3e-6:.0f}
Xgen_d vdd 0 pb_tail_d pb_fold_d nb_cascn_d bias_gen_lp
{shift_src}Xdrv {drv_in} drv drv vdd 0 pb_tail_d pb_fold_d nb_cascn_d{' clk clkb' if 'chop' in drv_sub else ''} {drv_sub}
Cb drv 0 20p
Rdiv1 vdd vtap 47.2k
Rdiv2 vtap 0 47.2k
Rassist vtap vcm 23.6k
XbiasR vdd 0 pb_tail_r pb_fold_r nb_cascn_r bias049 kscale={kscale}
XbufR vtap vcm vcm vdd 0 pb_tail_r pb_fold_r nb_cascn_r ota_I
Cdec vcm 0 {cdec}p
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
Bvdac vdac 0 V={{v(qh)>v(vcm) ? v(vcm)-0.4 : v(vcm)+0.4}}
Xota1 vcm n1 out1 vdd 0 pb_tail pb_fold nb_cascn ota_I
Cs1 ns1 nb1 2p
Cd1 nd1 nb1 2p
Cf1 out1 n1 4p
Xs1 ns1 drv phi1 phi1b vdd 0 tg049
Xs2 ns1 vcm phi2 phi2b vdd 0 tg049
Xs3 nd1 vdac phi1 phi1b vdd 0 tg049
Xs4 nd1 vcm phi2 phi2b vdd 0 tg049
Xs5 nb1 vcm phi1e phi1eb vdd 0 tg049
Xs6 nb1 n1 phi2e phi2eb vdd 0 tg049
Xr1 out1 n1 rst rstb vdd 0 tg049
Xota2 vcm n2 out2 vdd 0 pb_tail pb_fold nb_cascn ota_I
Cs2 ns2 nb2 0.25p
Cd2 nd2 nb2 0.25p
Cf2 out2 n2 1p
Cl2 out2 0 1p
Xt1 ns2 out1 phi1 phi1b vdd 0 tg_q
Xt2 ns2 vcm phi2 phi2b vdd 0 tg_q
Xt3 nd2 vdac phi1 phi1b vdd 0 tg_q
Xt4 nd2 vcm phi2 phi2b vdd 0 tg_q
Xt5 nb2 vcm phi1e phi1eb vdd 0 tg_q
Xt6 nb2 n2 phi2e phi2eb vdd 0 tg_h
Xr2 out2 n2 rst rstb vdd 0 tg_q
Sq out2 qh phi2 0 swmod
.model swmod sw(vt=1.65 vh=0.05 ron=50 roff=1g)
Cqh qh 0 1p
{ic}.tran 4n 97.65625u 0 8n uic
"""
def chain_one(job):
    tag,corn,vin,pgacm,shift,bypass,ideal_drv=job[:7]
    kw=job[7] if len(job)>7 else {}
    name=f"chain_{tag}_{corn}"
    rows=wr(name,chain_deck(corn,tag,vin,pgacm,shift,bypass,**kw),
            ["v(pgaout)","v(lpf)","v(drv)","v(vcm)","v(out1)","v(out2)","v(vdac)","i(vdd)"])
    ncyc=int(rows[-1][0]/T); bits=[]; drv_s=[]; o1=[]; o2=[]
    for k in range(ncyc-40,ncyc):
        vd=at(rows,k*T+270e-9,7); vcm=at(rows,k*T+270e-9,4)
        bits.append(1.0 if vd<vcm else -1.0)
        drv_s.append(at(rows,k*T+530e-9,3)); o1.append(at(rows,k*T+530e-9,5)); o2.append(at(rows,k*T+530e-9,6))
    seg=[r for r in rows if r[0]>rows[-1][0]-20e-6]
    def pp(col): 
        v=[r[col] for r in seg]; return (max(v)-min(v))*1e3
    def mn(col): return statistics.mean([r[col] for r in seg])
    e={"corner":corn,"vin_dc":vin,"pgacm":pgacm,"shift_V":shift,"bypass_pga":bypass,
       "pgaout_mean_V":mn(1),"pgaout_ripple_mVpp":pp(1),
       "lpf_mean_V":mn(2),"lpf_ripple_mVpp":pp(2),
       "drv_mean_V":mn(3),"drv_ripple_mVpp":pp(3),
       "drv_sampled_mean_V":statistics.mean(drv_s),
       "drv_sampled_pp_mV":(max(drv_s)-min(drv_s))*1e3,
       "drv_sampled_err_mV":(statistics.mean(drv_s)-ideal_drv)*1e3 if ideal_drv else None,
       "vcm_mean_V":mn(4),"vcm_ripple_mVpp":pp(4),
       "u_eff_mV":(statistics.mean(drv_s)-mn(4))*1e3,
       "y_mean_last40":statistics.mean(bits),
       "y_expected_from_u":max(-1,min(1,(statistics.mean(drv_s)-mn(4))/0.4)),
       "out1_range_V":[min(o1),max(o1)],"out2_range_V":[min(o2),max(o2)],
       "idd_mA":-mn(8)*1e3}
    print(name,json.dumps(e),flush=True); return name,e
def chain():
    jobs=[
     ("dc20_asis","tt27",1.47,1.45,0.0,False,1.29),
     ("dc20_shift","tt27",1.47,1.45,0.20,False,1.49),
     ("dc20_shift","ss105",1.47,1.45,0.20,False,1.49),
     ("dc20_shift","ffm40",1.47,1.45,0.20,False,1.49),
     ("dcm20_shift","tt27",1.43,1.45,0.20,False,1.81),
     ("dc0_shift","tt27",1.45,1.45,0.20,False,1.65),
     ("dc20_pgacm165","tt27",1.67,1.65,0.0,False,1.49),
     ("dc20_pgacm165","ss105",1.67,1.65,0.0,False,1.49),
     ("dc201_bypass","tt27",1.851,1.45,0.0,True,1.851),
     ("dc201_bypass","ss105",1.851,1.45,0.0,True,1.851),
     ("dcm201_bypass","tt27",1.449,1.45,0.0,True,1.449),
     ("dc20_shift_drvnochop","tt27",1.47,1.45,0.20,False,1.49,{"drv_sub":"ota_drv2"}),
     ("dc20_shift_refk05c60","tt27",1.47,1.45,0.20,False,1.49,{"cdec":60,"kscale":0.5}),
    ]
    RES["chain_transistor"]=dict(par(jobs,chain_one))

LOADS="""Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
"""
def bg_one(job):
    corn,ramp=job; vdd=CORN[corn][4]
    name=f"bgstart_{corn}_r{ramp}"
    deck=hdr(corn)+f""".param r2len=1269
.param r1len=114
Vdd vdd 0 PULSE(0 {vdd} 1u {ramp} {ramp} 10m 20m)
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap_casc22
{LOADS}Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Cpg xbg.pg vdd 50p
Cvref vref 0 47p
.nodeset v(vref)=1.216 v(xbg.nt1)=0.75 v(xbg.nt2)=0.75 v(xbg.pg)=2.2
.tran 0.5u 400u 0 0.5u
"""
    rows=wr(name,deck,["v(vref)","v(vdd)","i(vdd)"])
    final=statistics.mean([r[1] for r in rows if r[0]>380e-6])
    settle=None
    for r in rows:
        if r[0]>1e-6 and all(abs(x[1]-final)<=0.01*final for x in rows if x[0]>=r[0]):
            settle=r[0]*1e6; break
    e={"corner":corn,"ramp":ramp,"vref_final_V":final,"peak_V":max(r[1] for r in rows),
       "settle1pct_us":settle,"idd_uA":-statistics.mean([r[3] for r in rows if r[0]>380e-6])*1e6}
    print(name,json.dumps(e),flush=True); return name,e
def bg():
    jobs=[(c,"20u") for c in ("tt27","ss105","ssm40","ffm40")]+[("tt27","200u"),("ssm40","200u")]
    RES["bandgap_startup_casc22_cv47"]=dict(par(jobs,bg_one))

def comp_one(job):
    corn,vid=job; vdd=CORN[corn][4]; tstart=60e-6
    name=f"comp_bgfed_{corn}_vid{int(vid*1000)}m"
    deck=hdr(corn)+f""".param r2len=1269
.param r1len=114
.param t1m=1 t2m=2 lpm=3 lnm=4 ldm=1
Vdd vdd 0 {vdd}
Vinp inp 0 {1.65+vid/2}
Vinn inn 0 {1.65-vid/2}
Vclk1 clk1n 0 PULSE({vdd} 0 {tstart} 2n 2n 0.4u 10u)
Vclk2 clk2 0 PULSE(0 {vdd} {tstart+20e-9} 2n 2n 0.4u 10u)
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap_casc22
{LOADS}Cpg xbg.pg vdd 50p
Cvref vref 0 47p
Xdt1 pb_t1 pb_t1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Rconn1 pb_t1 icp1 0.001
Xdt2 pb_t2 pb_t2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rconn2 icn2 pb_t2 0.001
.nodeset v(vref)=1.216 v(xbg.nt1)=0.75 v(xbg.nt2)=0.75 v(xbg.pg)=2.2 v(pb_t1)=2.15 v(pb_t2)=0.95
Xcmp inp inn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 comp_v2
Clp outp 0 20f
Clb outb 0 20f
.ic v(outp)={vdd} v(outb)={vdd}
.tran 0.5n {tstart+1.2e-6} {tstart-2e-6} 20n
"""
    rows=wr(name,deck,["v(outp)","v(outb)","v(vref)","i(vdd)","v(pb_t1)","v(pb_t2)"])
    delay=None
    for r in rows:
        if r[0]>tstart and abs(r[1]-r[2])>vdd/2: delay=(r[0]-tstart)*1e9; break
    last=min(rows,key=lambda r:abs(r[0]-(tstart+0.4e-6)))
    e={"corner":corn,"vid_mV":vid*1e3,"delay_ns":delay,
       "correct":bool((last[1]>last[2])==(vid>0)),"outp_V":last[1],"outb_V":last[2],
       "vref_V":last[3],"pb_t1_V":last[5],"pb_t2_V":last[6]}
    print(name,json.dumps(e),flush=True); return name,e
def comp():
    jobs=[(c,v) for c in ("tt27","ssm40","ss105") for v in (5e-3,-5e-3,1e-3)]
    RES["comparator_bgfed_t2x2"]=dict(par(jobs,comp_one))

# ---------- behavioural full-chain SNDR ----------
def beh_one(u_pk,label,nd_inref_uV=0.0,ktc=True,vos1=0.0,drift2=0.025e-3,
            gain_err=0.0,ripple_off_uV=0.0,comp_off_mV=0.0,seed=1,N=262144,fin_bin=16):
    rng=np.random.default_rng(seed); n=np.arange(N)
    u=u_pk*(1+gain_err)*np.sin(2*np.pi*fin_bin*n/N)+ripple_off_uV*1e-6
    ktc1=math.sqrt(1.38e-23*300/2e-12) if ktc else 0.0
    ktc2=math.sqrt(1.38e-23*300/0.25e-12) if ktc else 0.0
    # nd_inref (in 500Hz at chain input) -> per-sample white sigma at ADC input:
    # u_pk here is ADC-input amplitude; scale nd by (u_pk/input_pk) handled by caller
    nd_samp=nd_inref_uV*1e-6*math.sqrt(FS/1000.0)
    n1=rng.normal(0,math.hypot(ktc1,nd_samp),N)
    n2=rng.normal(0,ktc2,N)
    x1=x2=0.0; y=np.empty(N); x1pk=x2pk=0.0
    for i in range(N):
        yy=1.0 if x2+comp_off_mV*1e-3>=0 else -1.0; y[i]=yy
        x1=x1+0.5*(u[i]+vos1+n1[i])-0.5*0.4*yy
        x2=x2+0.25*x1-0.25*0.4*yy+drift2+n2[i]
        x1pk=max(x1pk,abs(x1)); x2pk=max(x2pk,abs(x2))
    Y=np.fft.rfft((y-y.mean())*np.hanning(N)); P=np.abs(Y)**2
    df=FS/N; fb=int(round(500/df))
    sig=P[max(1,fin_bin-2):fin_bin+3].sum(); noise=P[1:fb+1].sum()-sig
    e={"label":label,"u_pk_mV":u_pk*1e3,"fin_Hz":fin_bin*df,
       "SNDR_0_500Hz_dB":10*math.log10(sig/noise),"x1_pk_V":x1pk,"x2_pk_V":x2pk,
       "y_mean":float(y.mean())}
    print(e,flush=True); return e
def beh():
    res=[]
    # 201mV direct (PGA bypassed): LPF+driver+bucket+ADC. Driver alias nd
    # 0.16-0.27uV in-ref @20mV path (047) -> at 201mV input same abs [E]
    res.append(beh_one(0.201,"201mV ideal coeff, no noise",ktc=False))
    res.append(beh_one(0.201,"201mV +kT/C"))
    res.append(beh_one(0.201,"201mV +kT/C +driver-alias nd0.27uV[E] +bucket gainerr0.4%[E]",
                       nd_inref_uV=0.27,gain_err=-0.004))
    res.append(beh_one(0.201,"201mV +kT/C +nd0.27 +Vos1 1.5mV +comp_off0.86mV",
                       nd_inref_uV=0.27,vos1=1.5e-3,comp_off_mV=0.86))
    # 20mV via PGAx8 -> 160mV at ADC. nd referred to ADC input = in-ref x8:
    # PGA+LPF-R 0.641uV ss105 (046) + driver alias 0.27 (047) RSS=0.695 in-ref
    nd20=math.hypot(0.641,0.27)*8
    res.append(beh_one(0.160,"20mV PGAx8 ideal PGA +kT/C"))
    res.append(beh_one(0.160,"20mV PGAx8 +kT/C +nd0.695uV in-ref RSS(046+047)[E]",
                       nd_inref_uV=nd20))
    res.append(beh_one(0.160,"20mV PGAx8 +nd +ripple sampled off 20uV in-ref(046)[E] +gainerr-1.4% ss105(046)",
                       nd_inref_uV=nd20,ripple_off_uV=20*8,gain_err=-0.014))
    res.append(beh_one(0.160,"20mV PGAx8 +nd +Vos1 1.5mV +comp0.86mV",
                       nd_inref_uV=nd20,vos1=1.5e-3,comp_off_mV=0.86))
    res.append(beh_one(0.020,"20mV direct no PGA +kT/C (control)"))
    # flicker scenario: NOT in model; 037 fnoicor=1 PGA SNDR20 83.7-84.6dB
    RES["behavioral_sndr"]=res
    RES["behavioral_notes"]={
      "nd20_inref_uV_RSS":math.hypot(0.641,0.27),
      "flicker_scenario":"fnoicor=1 retained FAIL 83.7-84.6dB (037) NOT included above; above are ceilings",
      "bg_noise":"casc22 unchopped 67uVrms / chopped est 5.5uVrms (052) acts via DAC gain, not additive; not in model [E]",
      "ref_hybrid":"Vcm err381 -0.88..+0.16mV PVT (054) offset-class, cal-able; not in SNDR model"}

if __name__=="__main__":
    stages=sys.argv[1:] or ["beh","bg","comp","chain"]
    for s in stages: globals()[s]()
    json.dump(RES,open(f"{HERE}/results.json","w"),indent=1)
    print("DONE056",stages)
