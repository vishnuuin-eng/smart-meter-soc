#!/usr/bin/env python3
"""Mission052: fix 050 fails. Local only no push. GF180 ngspice-42 -40..105."""
import subprocess,os,json,math,statistics,sys
from multiprocessing import Pool
HERE=os.path.dirname(os.path.abspath(__file__))
NG=os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
MOS={"tt":"typical","ss":"ss","ff":"ff"};BJT={"tt":"bjt_typical","ss":"bjt_ss","ff":"bjt_ff"};RES={"tt":"res_typical","ss":"res_ss","ff":"res_ff"}
for d in ("decks","logs","raw"): os.makedirs(f"{HERE}/{d}",exist_ok=True)
def parse_raw(path):
    txt=open(path).read();lines=txt.splitlines()
    nv=int([l for l in lines if l.startswith("No. Variables:")][0].split(":")[1])
    npts=int([l for l in lines if l.startswith("No. Points:")][0].split(":")[1])
    i=txt.index("Values:");toks=txt[i+7:].split();rows=[];k=0
    while k<len(toks) and len(rows)<npts:
        k+=1;row=[]
        for _ in range(nv):
            if k>=len(toks):break
            t=toks[k];k+=1
            if "," in t:
                a,b=t.split(",");row.append(complex(float(a),float(b)))
            else:row.append(float(t))
        if len(row)==nv:rows.append(row)
    return rows
def run(name,body):
    open(f"{HERE}/decks/{name}.spice","w").write(body)
    r=subprocess.run([NG,"-b",f"decks/{name}.spice"],cwd=HERE,capture_output=True,text=True,timeout=600)
    open(f"{HERE}/logs/{name}.log","w").write(r.stdout+r.stderr)
    p=f"{HERE}/raw/{name}.raw"
    if not os.path.exists(p):raise RuntimeError(name+" no raw: "+(r.stdout+r.stderr)[-800:])
    return parse_raw(p)
def hdr(corner,temp,mm=0):
    return (f"m052 {corner} {temp}\n.include {PDK}/design.ngspice\n"
      f".param sw_stat_mismatch={mm}\n.param sw_stat_global=0\n"
      f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n.lib {PDK}/sm141064.ngspice {BJT[corner]}\n.lib {PDK}/sm141064.ngspice {RES[corner]}\n"
      f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
      ".include src/bias_gen_lp.spice\n.include src/ota_fc_v3.spice\n.include src/bandgap.spice\n.include src/comp_latch.spice\n.include src/variants050.spice\n.include src/variants052.spice\n")
LOADS="""Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
"""
def bg(name,sub='bandgap_casc11',corner='tt',temp=27,vdd=3.3,mm=0,mode='op',ramp='20u',cpg='50p',cpg_to='vdd',r2len=1269,r1len=114,extra='',clk=None,tran_t='90u',step='0.5u'):
    ports=" clk clkb" if clk else ""
    clksrc=""
    if clk: # clk=(fchop_Hz, tstart[, 'inv'])
        per=1.0/clk[0]; inv=len(clk)>2
        a,b=(vdd,0) if inv else (0,vdd)
        clksrc=(f"Vclk clk 0 PULSE({a} {b} {clk[1]} 2n 2n {per/2:.6g} {per:.6g})\n"
                                 f"Vclkb clkb 0 PULSE({b} {a} {clk[1]} 2n 2n {per/2:.6g} {per:.6g})\n")
    if mode=='tran':
        vsrc=f"{vdd}" if ramp=='dc' else f"PULSE(0 {vdd} 1u {ramp} {ramp} 10m 20m)";ana=f".tran {step} {tran_t} 0 {step}"
        wr="v(vref) v(vdd) i(vdd) v(xbg.nt1) v(xbg.nt2) v(xbg.pg)"
    elif mode=='ac':
        vsrc=f"{vdd} AC 1";ana=".ac dec 20 1 10meg";wr="v(vref)"
    elif mode=='noise':
        vsrc=f"{vdd} AC 1";ana=".noise v(vref) vdd dec 20 1 10meg";wr="onoise_spectrum"
    else:
        vsrc=f"{vdd}";ana=".op";wr="v(vref) i(vdd) v(xbg.nt1) v(xbg.nt2) v(xbg.pg) v(xbg.pb_tail) v(xbg.pb_fold) v(xbg.nb_cascn) v(xbg.pcb)"
    cpgline=""
    if cpg:
        if cpg_to=='split':cpgline=f"Cpg1 xbg.pg vdd {cpg}\nCpg2 xbg.pg 0 {cpg}\n"
        else:cpgline=f"Cpg xbg.pg {cpg_to} {cpg}\n"
    body=hdr(corner,temp,mm)+f".param r2len={r2len}\n.param r1len={r1len}\nVdd vdd 0 {vsrc}\n{clksrc}Xbg vdd 0 vref ibp ibn icp1 icn2{ports} {sub}\n{LOADS}{cpgline}{extra}\n.nodeset v(vref)=1.216 v(xbg.nt1)=0.75 v(xbg.nt2)=0.75 v(xbg.pg)=2.2\n{ana}\n.control\nrun\n{'setplot noise1' if mode=='noise' else ''}\nset filetype=ascii\nwrite raw/{name}.raw {wr}\n.endc\n.end\n"
    rows=run(name,body)
    if mode=='tran':
        vref=rows[-1][1];peak=max(r[1] for r in rows)
        out=[r[0] for r in rows if r[0]>1e-6 and abs(r[1]-vref)>0.01*abs(vref)]
        seg=[r[1] for r in rows if r[0]>float(tran_t[:-1])*1e-6*0.8]
        return dict(sub=sub,corner=corner,temp=temp,vdd=vdd,ramp=ramp,cpg=cpg,cpg_to=cpg_to,r2len=r2len,r1len=r1len,
            vref=vref,peak_vref=peak,settle1pct_us=(max(out)*1e6 if out else 0),idd_uA=-rows[-1][3]*1e6,
            nt1=rows[-1][4],nt2=rows[-1][5],pg=rows[-1][6],
            vref_tail_pp_mV=(max(seg)-min(seg))*1e3,vref_tail_mean=sum(seg)/len(seg))
    if mode=='op':
        r=[x.real if isinstance(x,complex) else x for x in rows[0]]
        return dict(sub=sub,corner=corner,temp=temp,vdd=vdd,r2len=r2len,r1len=r1len,vref=r[1],idd_uA=-r[2]*1e6,
            nt1=r[3],nt2=r[4],pg=r[5],pb_tail=r[6],pb_fold=r[7],nb_cascn=r[8],pcb=r[9],servo_err_mV=(r[3]-r[4])*1e3)
    if mode=='ac':
        def at(f0):
            r=min(rows,key=lambda r:abs((r[0].real if isinstance(r[0],complex) else r[0])-f0));return abs(r[1])
        return dict(sub=sub,corner=corner,temp=temp,cpg=cpg,cpg_to=cpg_to,extra=extra.strip(),
            psrr_dc_dB=-20*math.log10(at(1)),psrr_1k_dB=-20*math.log10(at(1e3)),
            psrr_100k_dB=-20*math.log10(at(1e5)),psrr_1M_dB=-20*math.log10(at(1e6)))
    if mode=='noise':
        pts=[((r[0].real if isinstance(r[0],complex) else r[0]),(r[1].real if isinstance(r[1],complex) else r[1])) for r in rows]
        def integ(f1,f2):
            s=sum(0.5*(ea*ea+eb*eb)*(fb-fa) for (fa,ea),(fb,eb) in zip(pts,pts[1:]) if not(fb<f1 or fa>f2));return math.sqrt(s)
        def at(f0):return min(pts,key=lambda p:abs(p[0]-f0))[1]
        return dict(sub=sub,corner=corner,temp=temp,noise_1_500_uV=integ(1,500)*1e6,noise_10_500_uV=integ(10,500)*1e6,
            en_500Hz_uV=at(500)*1e6,en_10Hz_uV=at(10)*1e6,en_100k_uV=at(1e5)*1e6)
def drv_bias(ibias_uA):
    return f"Rpb pb_tail 0 {2.15/(ibias_uA*1e-6):.0f}\nRnb vdd pb_fold {2.45/(ibias_uA*1e-6):.0f}\nXgen vdd 0 pb_tail pb_fold nb_cascn bias_gen_lp\n"
def drv(name,corner='tt',temp=27,ota='ota_drv2',ibias=3,vin=1.81,mode='noise',mm=0,clk=None,extra=''):
    ports=" clk clkb" if clk else "";clksrc=""
    if clk:
        per=1.0/clk[0];inv=len(clk)>2;a,b=(3.3,0) if inv else (0,3.3)
        clksrc=(f"Vclk clk 0 PULSE({a} {b} {clk[1]} 2n 2n {per/2:.6g} {per:.6g})\n"
                               f"Vclkb clkb 0 PULSE({b} {a} {clk[1]} 2n 2n {per/2:.6g} {per:.6g})\n")
    if mode=='noise':
        ana=".noise v(out) vin dec 20 1 10meg";wr="onoise_spectrum";vsrc=f"DC {vin} AC 1"
    elif mode=='ac':
        ana=".ac dec 20 10 100meg";wr="v(out)";vsrc=f"DC {vin} AC 1"
    elif mode=='tran':
        ana=".tran 50n 80u 0 50n";wr="v(out) i(vdd)";vsrc=f"{vin}"
    else:
        ana=".op";wr="v(out) i(vdd)";vsrc=f"{vin}"
    body=hdr(corner,temp,mm)+f"Vdd vdd 0 3.3\n{drv_bias(ibias)}Vin inp 0 {vsrc}\n{clksrc}Xdrv inp out out vdd 0 pb_tail pb_fold nb_cascn{ports} {ota}\nCl out 0 22p\n{extra}\n{ana}\n.control\nrun\n{'setplot noise1' if mode=='noise' else ''}\nset filetype=ascii\nwrite raw/{name}.raw {wr}\n.endc\n.end\n"
    rows=run(name,body)
    if mode=='noise':
        pts=[((r[0].real if isinstance(r[0],complex) else r[0]),(r[1].real if isinstance(r[1],complex) else r[1])) for r in rows]
        def integ(f1,f2):
            s=sum(0.5*(ea*ea+eb*eb)*(fb-fa) for (fa,ea),(fb,eb) in zip(pts,pts[1:]) if not(fb<f1 or fa>f2));return math.sqrt(s)
        def at(f0):return min(pts,key=lambda p:abs(p[0]-f0))[1]*1e9
        return dict(corner=corner,temp=temp,ota=ota,en10_nV=at(10),en500_nV=at(500),en100k_nV=at(1e5),
            flicker_10_500_uV=integ(10,500)*1e6,noise_1_500_uV=integ(1,500)*1e6)
    if mode=='ac':
        g0=abs(rows[0][1]);fc=None
        for r in rows:
            f=r[0].real if isinstance(r[0],complex) else r[0]
            if fc is None and abs(r[1])<g0/math.sqrt(2):fc=f
        return dict(corner=corner,temp=temp,ota=ota,gain_dc=g0,fc_Hz=fc)
    if mode=='tran':
        seg=[r[1] for r in rows if r[0]>50e-6]
        return dict(corner=corner,temp=temp,ota=ota,vin=vin,vout_mean=sum(seg)/len(seg),
            offset_mean_mV=(sum(seg)/len(seg)-vin)*1e3,ripple_pp_mV=(max(seg)-min(seg))*1e3,
            idd_uA=-rows[-1][2]*1e6)
    r=[x.real if isinstance(x,complex) else x for x in rows[0]]
    return dict(corner=corner,temp=temp,ota=ota,vin=vin,vout=r[1],offset_mV=(r[1]-vin)*1e3,idd_uA=-r[2]*1e6)
def par(jobs):
    with Pool(4) as p:return p.starmap(jobs[0][0],[j[1:] for j in jobs]) if False else p.map(_call,jobs)
def _call(j):
    fn,kw=j;return fn(**kw)
def save(stage,res):
    json.dump(res,open(f"{HERE}/results_{stage}.json","w"),indent=1)
    print(json.dumps(res,indent=1))
