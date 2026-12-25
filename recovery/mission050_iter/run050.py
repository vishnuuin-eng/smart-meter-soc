#!/usr/bin/env python3
"""Mission050 iter: driver transistor + BG cascode/flicker/trim/Cpg50 + comp sizing/kickback/BG-fed.
Local only, no push. ngspice-42 GF180MCU -40..105C. Production HOLD."""
import subprocess, os, json, math, statistics, itertools, sys, cmath
HERE=os.path.dirname(os.path.abspath(__file__))
NG=os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
MOS={"tt":"typical","ss":"ss","ff":"ff"}; BJT={"tt":"bjt_typical","ss":"bjt_ss","ff":"bjt_ff"}; RES={"tt":"res_typical","ss":"res_ss","ff":"res_ff"}
for d in ("decks","logs","raw"): os.makedirs(f"{HERE}/{d}",exist_ok=True)

def parse_raw(path):
    txt=open(path).read(); lines=txt.splitlines()
    nv=int([l for l in lines if l.startswith("No. Variables:")][0].split(":")[1])
    npts=int([l for l in lines if l.startswith("No. Points:")][0].split(":")[1])
    flags=[l for l in lines if l.startswith("Flags:")][0]
    i=txt.index("Values:")
    toks=[]
    for t in txt[i+7:].split():
        # index token at row start is integer; complex vals are a,b
        toks.append(t)
    # rows: idx, then nv values (complex = a,b single token)
    rows=[]; k=0
    while k < len(toks) and len(rows)<npts:
        # skip index
        k+=1; row=[]
        for _ in range(nv):
            if k>=len(toks): break
            t=toks[k]; k+=1
            if "," in t:
                a,b=t.split(","); row.append(complex(float(a),float(b)))
            else: row.append(float(t))
        if len(row)==nv: rows.append(row)
    return rows

def run(name,body):
    open(f"{HERE}/decks/{name}.spice","w").write(body)
    r=subprocess.run([NG,"-b",f"decks/{name}.spice"],cwd=HERE,capture_output=True,text=True,timeout=900)
    open(f"{HERE}/logs/{name}.log","w").write(r.stdout+r.stderr)
    p=f"{HERE}/raw/{name}.raw"
    if not os.path.exists(p): raise RuntimeError(name+" no raw: "+(r.stdout+r.stderr)[-1000:])
    return parse_raw(p)

def hdr(corner,temp,mm=0):
    return (f"m050 {corner} {temp}\n.include {PDK}/design.ngspice\n"
      f".param sw_stat_mismatch={mm}\n.param sw_stat_global=0\n"
      f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n.lib {PDK}/sm141064.ngspice {BJT[corner]}\n.lib {PDK}/sm141064.ngspice {RES[corner]}\n"
      f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
      f".include src/bias_gen_lp.spice\n.include src/ota_fc_v3.spice\n.include src/bandgap.spice\n.include src/comp_latch.spice\n.include src/variants050.spice\n")

# ---------- 1. DRIVER ----------
# bias feed: Rpb to vss sets Ibias unit; Rnb from vdd. ibias_uA nominal target.
def drv_bias(ibias_uA):
    # pb_tail~2.15V at 3u -> R=2.15/I ; pb_fold~0.85 -> R=(3.3-0.85)/I
    rpb=2.15/(ibias_uA*1e-6); rnb=2.45/(ibias_uA*1e-6)
    return f"Rpb pb_tail 0 {rpb:.0f}\nRnb vdd pb_fold {rnb:.0f}\nXgen vdd 0 pb_tail pb_fold nb_cascn bias_gen_lp\n"

def drv_ac(name,corner='tt',temp=27,vdd=3.3,ota='ota_drv',ibias=6,cl='22p',mm=0):
    body=hdr(corner,temp,mm)+f"""Vdd vdd 0 {vdd}
{drv_bias(ibias)}Vin inp 0 DC 1.81 AC 1
Xdrv inp out out vdd 0 pb_tail pb_fold nb_cascn {ota}
Cl out 0 {cl}
.ac dec 20 10 100meg
.control
run
set filetype=ascii
write raw/{name}.raw v(out) i(vdd)
.endc
.end
"""
    rows=run(name,body)  # f, vout(complex), i(vdd)?? ac current complex
    # DC gain approx at 10Hz, fc -3dB, phase at fc (closed-loop), unity freq & phase
    g0=abs(rows[0][1]); fc=None; ph_fc=None; fu=None; ph_u=None
    for r in rows:
        f,v=r[0].real if isinstance(r[0],complex) else r[0],r[1]
        if fc is None and abs(v)<g0/math.sqrt(2): fc=f; ph_fc=math.degrees(cmath.phase(v))
        if fu is None and f>1e4 and abs(v)<0.5: fu=f; ph_u=math.degrees(cmath.phase(v))
    return dict(corner=corner,temp=temp,vdd=vdd,ota=ota,ibias_uA=ibias,cl=cl,
        gain_dc=g0,fc_Hz=fc,phase_at_fc_deg=ph_fc,f_half_Hz=fu,phase_at_half_deg=ph_u,
        gain_500Hz=abs(min(rows,key=lambda r:abs((r[0].real if isinstance(r[0],complex) else r[0])-500))[1]),
        gain_100k=abs(min(rows,key=lambda r:abs((r[0].real if isinstance(r[0],complex) else r[0])-1e5))[1]))

def drv_op_noise(name,corner='tt',temp=27,vdd=3.3,ota='ota_drv',ibias=6,vin=1.81,mm=0):
    body=hdr(corner,temp,mm)+f"""Vdd vdd 0 {vdd}
{drv_bias(ibias)}Vin inp 0 DC {vin} AC 1
Xdrv inp out out vdd 0 pb_tail pb_fold nb_cascn {ota}
Cl out 0 22p
.noise v(out) vin dec 20 1 10meg
.control
run
setplot noise1
set filetype=ascii
write raw/{name}.raw onoise_spectrum
.endc
.end
"""
    rows=run(name,body)
    def at(f0):
        r=min(rows,key=lambda r:abs((r[0].real if isinstance(r[0],complex) else r[0])-f0))
        return r[1].real if isinstance(r[1],complex) else r[1]
    # integrate inoise^2 log trapz bands
    def integ(f1,f2):
        s=0.0
        pts=[((r[0].real if isinstance(r[0],complex) else r[0]),(r[1].real if isinstance(r[1],complex) else r[1])) for r in rows]
        for (fa,ea),(fb,eb) in zip(pts,pts[1:]):
            if fb<f1 or fa>f2: continue
            s+=0.5*(ea*ea+eb*eb)*(fb-fa)
        return math.sqrt(s)
    return dict(corner=corner,temp=temp,vdd=vdd,ota=ota,ibias_uA=ibias,vin=vin,
        en_10Hz_nV=at(10)*1e9,en_500Hz_nV=at(500)*1e9,en_100k_nV=at(1e5)*1e9,en_1M_nV=at(1e6)*1e9,
        flicker_10_500_uV=integ(10,500)*1e6,noise_1_500_uV=integ(1,500)*1e6,
        noise_wide_1_1M_uV=integ(1,1e6)*1e6)

def drv_dc(name,corner='tt',temp=27,vdd=3.3,ota='ota_drv',ibias=6,vin=1.81,mm=0):
    body=hdr(corner,temp,mm)+f"""Vdd vdd 0 {vdd}
{drv_bias(ibias)}Vin inp 0 {vin}
Xdrv inp out out vdd 0 pb_tail pb_fold nb_cascn {ota}
Cl out 0 22p
.op
.control
run
set filetype=ascii
write raw/{name}.raw v(out) v(pb_tail) v(pb_fold) i(vdd)
.endc
.end
"""
    r=run(name,body)[0]
    vals=[x.real if isinstance(x,complex) else x for x in r]
    return dict(corner=corner,temp=temp,vdd=vdd,ota=ota,ibias_uA=ibias,vin=vin,
        vout=vals[1],offset_mV=(vals[1]-vin)*1e3,pb_tail=vals[2],pb_fold=vals[3],idd_uA=-vals[4]*1e6)

def drv_sc(name,corner='tt',temp=27,vdd=3.3,ota='ota_drv',ibias=6,vin=1.81,vcs0=1.65,cb='20p'):
    # Cb bucket at out; Cs2p precharged vcs0, switched via Ron500 at 2u for phi1=534ns, then off.
    # Switch: voltage-controlled? use ideal S model.
    body=hdr(corner,temp)+f"""Vdd vdd 0 {vdd}
{drv_bias(ibias)}Vin inp 0 {vin}
Xdrv inp out out vdd 0 pb_tail pb_fold nb_cascn {ota}
Cb out 0 {cb}
Cs csn 0 2p
Vpre pre 0 {vcs0}
Spre csn pre swp 0 SWM
Ssw out csn sw 0 SWM
.model SWM SW(Ron=500 Roff=1e12 Vt=1.65 Vh=0.1)
Vswp swp 0 PULSE({vdd} 0 1.9u 2n 2n 8u 10u)
Vsw sw 0 PULSE(0 {vdd} 2u 2n 2n 534n 10u)
.tran 1n 4u
.control
run
set filetype=ascii
write raw/{name}.raw v(out) v(csn) i(vdd)
.endc
.end
"""
    rows=run(name,body)
    def at(t): return min(rows,key=lambda r:abs(r[0]-t))
    pre=at(1.99e-6); endphi=at(2.534e-6); post=at(3.5e-6)
    seg=[r for r in rows if 2e-6<=r[0]<=2.534e-6]
    droop=min(r[1] for r in seg)-vin if vcs0<vin else max(r[1] for r in seg)-vin
    return dict(corner=corner,temp=temp,vdd=vdd,ota=ota,ibias_uA=ibias,vin=vin,vcs0=vcs0,cb=cb,
        vout_pre=pre[1],droop_mV=droop*1e3,err_endphi1_mV=(endphi[1]-vin)*1e3,
        cs_err_endphi1_mV=(endphi[2]-vin)*1e3,err_post_mV=(post[1]-vin)*1e3,
        idd_pre_uA=-pre[3]*1e6)

# ---------- 2. BANDGAP ----------
def bg_deck(name,sub='bandgap_casc',corner='tt',temp=27,vdd=3.3,mm=0,mode='tran',ramp='20u',cpg='50p',r2len=1072,extra=''):
    loads="""Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
"""
    if mode=='tran':
        vsrc=f"PULSE(0 {vdd} 1u {ramp} {ramp} 10m 20m)"; ana=".tran 0.5u 90u" if ramp in ("1u","20u") else ".tran 2u 600u"; wr=f"v(vref) v(vdd) i(vdd) v(xbg.nt1) v(xbg.nt2) v(xbg.pg)"
    elif mode=='ac':
        vsrc=f"{vdd} AC 1"; ana=".ac dec 20 1 10meg"; wr="v(vref)"
    elif mode=='noise':
        vsrc=f"{vdd} AC 1"; ana=".noise v(vref) vdd dec 20 1 10meg"; wr="onoise_spectrum"
    elif mode=='op':
        vsrc=f"{vdd}"; ana=".op"; wr="v(vref) i(vdd) v(xbg.nt1) v(xbg.nt2) v(xbg.pg)"
    body=hdr(corner,temp,mm)+f""".param r2len={r2len}
Vdd vdd 0 {vsrc}
Xbg vdd 0 vref ibp ibn icp1 icn2 {sub}
{loads}{('Cpg xbg.pg vdd '+cpg) if cpg else ''}
{extra}
.nodeset v(vref)=1.216 v(xbg.nt1)=0.75 v(xbg.nt2)=0.75 v(xbg.pg)=2.2
{ana}
.control
run
{'setplot noise1' if mode=='noise' else ''}
set filetype=ascii
write raw/{name}.raw {wr}
.endc
.end
"""
    rows=run(name,body)
    if mode=='tran':
        vref=rows[-1][1]; peak=max(r[1] for r in rows)
        out=[r[0] for r in rows if r[0]>1e-6 and abs(r[1]-vref)>0.01*abs(vref)]
        out01=[r[0] for r in rows if r[0]>1e-6 and abs(r[1]-vref)>0.001*abs(vref)]
        return dict(sub=sub,corner=corner,temp=temp,vdd=vdd,ramp=ramp,cpg=cpg,r2len=r2len,vref=vref,
            peak_vref=peak,settle1pct_us=(max(out)*1e6 if out else 0),settle01pct_us=(max(out01)*1e6 if out01 else 0),
            idd_uA=-rows[-1][3]*1e6,nt1=rows[-1][4],nt2=rows[-1][5],pg=rows[-1][6])
    if mode=='op':
        r=[x.real if isinstance(x,complex) else x for x in rows[0]]
        return dict(sub=sub,corner=corner,temp=temp,vdd=vdd,r2len=r2len,vref=r[1],idd_uA=-r[2]*1e6,nt1=r[3],nt2=r[4],pg=r[5])
    if mode=='ac':
        def at(f0):
            r=min(rows,key=lambda r:abs((r[0].real if isinstance(r[0],complex) else r[0])-f0)); return abs(r[1])
        return dict(sub=sub,corner=corner,temp=temp,
            psrr_dc_dB=-20*math.log10(at(1)),psrr_1k_dB=-20*math.log10(at(1e3)),
            psrr_100k_dB=-20*math.log10(at(1e5)),psrr_1M_dB=-20*math.log10(at(1e6)))
    if mode=='noise':
        pts=[((r[0].real if isinstance(r[0],complex) else r[0]),(r[1].real if isinstance(r[1],complex) else r[1])) for r in rows]
        def integ(f1,f2):
            s=sum(0.5*(ea*ea+eb*eb)*(fb-fa) for (fa,ea),(fb,eb) in zip(pts,pts[1:]) if not(fb<f1 or fa>f2))
            return math.sqrt(s)
        def at(f0): return min(pts,key=lambda p:abs(p[0]-f0))[1]
        return dict(sub=sub,corner=corner,temp=temp,noise_1_500_uV=integ(1,500)*1e6,
            noise_1_10M_uV=integ(1,1e7)*1e6,en_500Hz_uV=at(500)*1e6,en_10Hz_uV=at(10)*1e6)

# ---------- 3. COMPARATOR ----------
def comp(name,corner='ss',temp=-40,vdd=3.3,vid=1e-3,vcm=1.65,params=(1,1,3,4,1),kick_c=None,
         bgfed=False,neut=None,mm=0):
    t1m,t2m,lpm,lnm,ldm=params
    if kick_c:
        inp=f"Cinp inp 0 {kick_c}\nCinn inn 0 {kick_c}\n.ic v(inp)={vcm+vid/2} v(inn)={vcm-vid/2}\n"
    else:
        inp=f"Vinp inp 0 {vcm+vid/2}\nVinn inn 0 {vcm-vid/2}\n"
    if bgfed:
        # bandgap_casc feeds: icp1 sinks pb_t1 diode, icn2 sources pb_t2 diode
        bias=f""".param r2len=1269
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap_casc9
Cpg xbg.pg vdd 50p
Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
Xdt1 pb_t1 pb_t1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Rconn1 pb_t1 icp1 0.001
Xdt2 pb_t2 pb_t2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rconn2 icn2 pb_t2 0.001
.nodeset v(vref)=1.216 v(xbg.nt1)=0.75 v(xbg.nt2)=0.75 v(xbg.pg)=2.2 v(pb_t1)=2.15 v(pb_t2)=0.95
"""
        tstart=30e-6  # let BG settle (Cpg50 settle ~24u worst)
    else:
        bias=f"Vpb1 pb_t1 0 {vdd-1.15}\nVpb2 pb_t2 0 0.95\n"; tstart=0.5e-6
    neut_s=f"Cn1 xcmp.va inn {neut}\nCn2 xcmp.vb inp {neut}\n" if neut else ""
    body=hdr(corner,temp,mm)+f""".param t1m={t1m} t2m={t2m} lpm={lpm} lnm={lnm} ldm={ldm}
Vdd vdd 0 {vdd}
{inp}Vclk1 clk1n 0 PULSE({vdd} 0 {tstart} 2n 2n 0.4u 10u)
Vclk2 clk2 0 PULSE(0 {vdd} {tstart+20e-9} 2n 2n 0.4u 10u)
{bias}Xcmp inp inn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 comp_v2
{neut_s}Clp outp 0 20f
Clb outb 0 20f
.ic v(outp)={vdd} v(outb)={vdd}
{'.tran 0.5n '+str(tstart+1.2e-6)+' '+str(tstart-1e-6)+' 20n' if bgfed else '.tran 0.5n '+str(tstart+1.2e-6)}
.control
run
set filetype=ascii
write raw/{name}.raw v(outp) v(outb) v(inp) v(inn) i(vdd) v(pb_t1) v(pb_t2)
.endc
.end
"""
    rows=run(name,body); delay=None; energy=0.0
    for a,b in zip(rows,rows[1:]):
        if delay is None and b[0]>tstart and abs(b[1]-b[2])>vdd/2: delay=(b[0]-tstart)*1e9
        if tstart-50e-9<b[0]<tstart+450e-9: energy+=-b[5]*vdd*(b[0]-a[0])
    last=min(rows,key=lambda r:abs(r[0]-(tstart+0.40e-6)))
    seg=[r for r in rows if r[0]>tstart-10e-9]
    return dict(corner=corner,temp=temp,vdd=vdd,vid_mV=vid*1e3,params=params,kick_c=kick_c,bgfed=bgfed,neut=neut,
        delay_ns=delay,outp=last[1],outb=last[2],correct=bool((last[1]>last[2])==(vid>0)),
        energy_pJ=energy*1e12,pb_t1=last[6],pb_t2=last[7],
        kick_p_max_mV=(max(r[3] for r in seg)-(vcm+vid/2))*1e3 if kick_c else None,
        kick_n_max_mV=(max(r[4] for r in seg)-(vcm-vid/2))*1e3 if kick_c else None,
        kick_p_final_mV=(last[3]-(vcm+vid/2))*1e3 if kick_c else None,
        kick_n_final_mV=(last[4]-(vcm-vid/2))*1e3 if kick_c else None)

def main():
    R={}
    if len(sys.argv)>1 and sys.argv[1]=='probe':
        for ota in ('ota_drv','ota_fc_v3','ota_big'):
            for ib in (1.5,3,6,12):
                print(drv_ac(f"probe_ac_{ota}_{ib}",ota=ota,ibias=ib),flush=True)
                print(drv_dc(f"probe_dc_{ota}_{ib}",ota=ota,ibias=ib),flush=True)
        print(drv_op_noise("probe_noise_drv6",ota='ota_drv',ibias=6),flush=True)
        print(bg_deck("probe_bg_casc_op",mode='op'),flush=True)
        print(bg_deck("probe_bg_casc_ac",mode='ac'),flush=True)
        print(bg_deck("probe_bg_base_ac",sub='bandgap',mode='ac'),flush=True)
        print(bg_deck("probe_bg_casc_noise",mode='noise'),flush=True)
        print(bg_deck("probe_bg_big_noise",sub='bandgap_big',mode='noise'),flush=True)
        print(comp("probe_comp_base_ssm40"),flush=True)
        print(comp("probe_comp_bgfed_ssm40",bgfed=True),flush=True)
        return
    # --- driver final pick set in code after probe (see CHECKPOINT) ---
    OTA=os.environ.get('DRV_OTA','ota_drv2'); IB=float(os.environ.get('DRV_IB','3'))
    R['drv_pick']=dict(ota=OTA,ibias_uA=IB)
    R['drv_ac_pvt']=[drv_ac(f"drv_ac_{c}_{t}_{v}",c,t,v,OTA,IB) for c,t,v in
        itertools.product(['tt','ss','ff'],[-40,27,105],[3.3])]+[drv_ac(f"drv_ac_tt27_{v}",'tt',27,v,OTA,IB) for v in (3.0,3.6)]
    for r in R['drv_ac_pvt']: print(r,flush=True)
    R['drv_dc_pvt']=[drv_dc(f"drv_dc_{c}_{t}",c,t,3.3,OTA,IB) for c,t in itertools.product(['tt','ss','ff'],[-40,27,105])]
    R['drv_dc_cm']=[drv_dc(f"drv_dc_cm{int(cm*100)}",'tt',27,3.3,OTA,IB,vin=cm) for cm in (0.5,1.0,1.65,2.1,2.6)]
    R['drv_noise']=[drv_op_noise(f"drv_noise_{c}_{t}",c,t,3.3,OTA,IB) for c,t in [('tt',27),('ss',105),('ff',-40),('ss',-40)]]
    R['drv_sc']=[drv_sc(f"drv_sc_{c}_{t}_{s}",c,t,3.3,OTA,IB,vin=1.81 if s=='p' else 1.49,vcs0=1.65)
                 for c,t in [('tt',27),('ss',105),('ss',-40),('ff',105)] for s in ('p','n')]
    R['drv_sc_cb40']=[drv_sc("drv_sc_cb40_tt27",'tt',27,3.3,OTA,IB,cb='40p')]
    # driver offset MC n=30 tt27 (fresh process/trial)
    mc=[]
    for k in range(20):
        r=drv_dc(f"drv_mc_{k}",'tt',27,3.3,OTA,IB,mm=1); mc.append(r['offset_mV'])
    R['drv_mc_offset']=dict(n=20,mean_mV=statistics.mean(mc),sigma_mV=statistics.pstdev(mc),vals=mc)
    print(R['drv_mc_offset'],flush=True)
    # --- bandgap ---
    R['bg_ac']=[bg_deck(f"bg_ac_{s}_{c}_{t}",sub=s,corner=c,temp=t,mode='ac')
                 for s in ('bandgap','bandgap_big','bandgap_casc','bandgap_casc2','bandgap_casc9','bandgap_casc5') for c,t in [('tt',27),('ss',105),('ss',-40)]]
    R['bg_noise']=[bg_deck(f"bg_noise_{s}_{c}_{t}",sub=s,corner=c,temp=t,mode='noise')
                 for s in ('bandgap','bandgap_big','bandgap_casc','bandgap_casc2','bandgap_casc9','bandgap_casc5') for c,t in [('tt',27),('ss',105)]]
    R['bg_line']=[bg_deck(f"bg_line_{s}_{v}",sub=s,vdd=v,mode='op') for s in ('bandgap','bandgap_casc','bandgap_casc9') for v in (3.0,3.3,3.6)]
    R['bg_pvt_cpg50']=[bg_deck(f"bg_casc_{c}_{t}",sub='bandgap_casc9',corner=c,temp=t,mode='op') for c,t in
        itertools.product(['tt','ss','ff'],[-40,0,27,60,105])]
    R['bg_start_cpg50']=[bg_deck(f"bg_start_{c}_{t}_{r}",sub='bandgap_casc9',corner=c,temp=t,ramp=r,mode='tran')
        for c,t in [('tt',27),('ss',-40),('ss',105),('ff',-40)] for r in ('1u','20u')]
    R['bg_start_slow']=[bg_deck(f"bg_slow_{r}",sub='bandgap_casc9',ramp=r,mode='tran') for r in ('200u',)]
    # trim: r2len codes. LSB target ~3mV: dR=500ohm=1.43sq -> dL=5.7u at W4. Use dL=6u/code, 5b +-16 codes
    R['bg_trim']=[]
    for code in (-16,-8,-4,-1,0,1,4,8,16):
        rl=1269+code*6
        ops=[bg_deck(f"bg_trim_{code}_{t}",sub='bandgap_casc9',temp=t,mode='op',r2len=rl) for t in (-40,27,105)]
        v27=ops[1]['vref']; box=(max(o['vref'] for o in ops)-min(o['vref'] for o in ops))/v27/145*1e6
        R['bg_trim'].append(dict(code=code,r2len=rl,vref_m40=ops[0]['vref'],vref_27=v27,vref_105=ops[2]['vref'],box_TC_ppmK=box))
        print(R['bg_trim'][-1],flush=True)
    # BG MC mismatch n=30 casc tt27
    mc=[]
    for k in range(20):
        r=bg_deck(f"bg_mc_{k}",sub='bandgap_casc9',mode='op',mm=1); mc.append(r['vref'])
    R['bg_mc']=dict(n=20,mean=statistics.mean(mc),sigma_mV=statistics.pstdev(mc)*1e3,vals=mc)
    print(R['bg_mc'],flush=True)
    # --- comparator ---
    variants={'base':(1,1,3,4,1),'t2x2':(1,2,3,4,1),'t1t2x2':(2,2,3,4,1),
              't2x2_ln6_lp2':(1,2,2,6,1),'t1t2x2_ld2':(2,2,3,4,2),'t2x3':(1,3,3,4,1)}
    R['comp_var_ssm40']={}
    for nm,p in variants.items():
        R['comp_var_ssm40'][nm]=[comp(f"comp_{nm}_ssm40_{int(v*1e6)}u",vid=v,params=p) for v in (1e-3,5e-3)]
        print(nm,R['comp_var_ssm40'][nm],flush=True)
    PICK=tuple(int(x) for x in os.environ.get('COMP_PICK','1,2,3,4,1').split(','))
    R['comp_pick']=PICK
    R['comp_pick_pvt']=[comp(f"comp_pick_{c}_{t}_{int(v*1e6)}u",corner=c,temp=t,vid=v,params=PICK)
        for c,t in itertools.product(['tt','ss','ff'],[-40,27,105]) for v in (1e-3,5e-3)]
    R['comp_kick']=[]
    for nm,p,neut in [('base',variants['base'],None),('pick',PICK,None),('pick_neut20f',PICK,'20f'),
                      ('pick_neut40f',PICK,'40f'),('pick_ld2',(PICK[0],PICK[1],PICK[2],PICK[3],2),None)]:
        for c,t in [('tt',27),('ss',-40)]:
            r=comp(f"comp_kick_{nm}_{c}_{t}",corner=c,temp=t,vid=5e-3,params=p,kick_c='2p',neut=neut)
            r['variant']=nm; R['comp_kick'].append(r); print(r,flush=True)
    R['comp_bgfed']=[comp(f"comp_bgfed_{c}_{t}_{int(v*1e6)}u",corner=c,temp=t,vid=v,params=PICK,bgfed=True)
        for c,t in [('tt',27),('ss',-40),('ss',105),('ff',-40)] for v in (1e-3,5e-3)]
    for r in R['comp_bgfed']: print(r,flush=True)
    json.dump(R,open(f"{HERE}/results.json","w"),indent=1,default=str)
    print("DONE")

if __name__=='__main__': main()
