#!/usr/bin/env python3
"""Mission048 comparator+bandgap GF180, local only. ngspice-42."""
import subprocess, os, json, math, statistics, itertools, sys
HERE=os.path.dirname(os.path.abspath(__file__)); ADC=os.path.join(HERE,'..','..','adc')
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
MOS={"tt":"typical","ss":"ss","ff":"ff"}; BJT={"tt":"bjt_typical","ss":"bjt_ss","ff":"bjt_ff"}; RES={"tt":"res_typical","ss":"res_ss","ff":"res_ff"}
def parse_raw(path):
    txt=open(path).read(); i=txt.index("Values:"); toks=[]
    for t in txt[i+7:].split():
        for p in t.split(","):
            try: toks.append(float(p))
            except: pass
    nv=int([l for l in txt.splitlines() if l.startswith("No. Variables:")][0].split(":")[1])
    per=1+nv; return [toks[k+1:k+per] for k in range(0,len(toks)-per+1,per) if len(toks[k:k+per])==per]
def run(name,body,vars_):
    open(f"{HERE}/decks/{name}.spice","w").write(body)
    r=subprocess.run(["ngspice","-b",f"decks/{name}.spice"],cwd=HERE,capture_output=True,text=True,timeout=600)
    open(f"{HERE}/logs/{name}.log","w").write(r.stdout+r.stderr)
    if not os.path.exists(f"{HERE}/raw/{name}.raw"): raise RuntimeError(name+" no raw: "+(r.stdout+r.stderr)[-800:])
    return parse_raw(f"{HERE}/raw/{name}.raw")
def hdr(corner,temp,mm=0,glob=0):
    return (f"m048 {corner} {temp}\n.include {PDK}/design.ngspice\n"
      f".param sw_stat_mismatch={mm}\n.param sw_stat_global={glob}\n"
      f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n.lib {PDK}/sm141064.ngspice {BJT[corner]}\n.lib {PDK}/sm141064.ngspice {RES[corner]}\n"
      f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n")
# ---------- comparator ----------
def comp(name,corner='tt',temp=27,vdd=3.3,vid=5e-3,vcm=1.65,mm=0,kick_c=None):
    if kick_c:
        inp=f"Cinp inp 0 {kick_c}\nCinn inn 0 {kick_c}\n.ic v(inp)={vcm+vid/2} v(inn)={vcm-vid/2}\n"
    else:
        inp=f"Vinp inp 0 {vcm+vid/2}\nVinn inn 0 {vcm-vid/2}\n"
    body=hdr(corner,temp,mm)+f""".include src/comp_latch.spice
Vdd vdd 0 {vdd}
{inp}Vclk1 clk1n 0 PULSE({vdd} 0 0.5u 2n 2n 0.4u 2u)
Vclk2 clk2 0 PULSE(0 {vdd} 0.52u 2n 2n 0.4u 2u)
Vpb1 pb_t1 0 {vdd-1.15}
Vpb2 pb_t2 0 0.95
Xcmp inp inn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 comp_latch
Clp outp 0 20f
Clb outb 0 20f
.ic v(outp)={vdd} v(outb)={vdd}
.tran 1n 1.2u
.control
run
set filetype=ascii
write raw/{name}.raw v(outp) v(outb) v(inp) v(inn) i(vdd)
.endc
.end
"""
    rows=run(name,body,5); delay=None; energy=0.0; peak_i=0
    for a,b in zip(rows,rows[1:]):
        t,op,ob,ip,inn,iv=b[0],b[1],b[2],b[3],b[4],b[5]
        if delay is None and t>0.5e-6 and abs(op-ob)>vdd/2: delay=(t-0.5e-6)*1e9
        if 0.45e-6<t<0.95e-6: energy+= -iv*vdd*(b[0]-a[0]); peak_i=max(peak_i,-iv)
    last=min(rows,key=lambda r:abs(r[0]-0.90e-6))
    return dict(corner=corner,temp=temp,vdd=vdd,vid_mV=vid*1e3,vcm=vcm,delay_ns=delay,
      outp=last[1],outb=last[2],correct=bool((last[1]>last[2])==(vid>0)),energy_pJ=energy*1e12,
      peak_i_uA=peak_i*1e6,kick_p_mV=(max(r[3] for r in rows if r[0]>0.49e-6)-(vcm+vid/2))*1e3 if kick_c else None,
      kick_n_mV=(max(r[4] for r in rows if r[0]>0.49e-6)-(vcm-vid/2))*1e3 if kick_c else None,
      kick_p_min_mV=(min(r[3] for r in rows if r[0]>0.49e-6)-(vcm+vid/2))*1e3 if kick_c else None,
      kick_n_min_mV=(min(r[4] for r in rows if r[0]>0.49e-6)-(vcm-vid/2))*1e3 if kick_c else None)
# ---------- bandgap ----------
def bg(name,corner='tt',temp=27,vdd=3.3,mm=0,glob=0,ramp='20u',tstop='250u',step='1u',extra_vdd=None,cpg='20p'):
    vsrc=extra_vdd or f"PULSE(0 {vdd} 1u {ramp} {ramp} 10m 20m)"
    body=hdr(corner,temp,mm,glob)+f""".include src/bias_gen_lp.spice
.include src/ota_fc_v3.spice
.include src/bandgap.spice
Vdd vdd 0 {vsrc}
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
{('Cpg xbg.pg vdd '+cpg) if cpg else ''}
.tran {step} {tstop}
.control
run
set filetype=ascii
write raw/{name}.raw v(vref) v(vdd) i(vdd) i(vsibp) i(vsibn) i(vsicp) i(vsicn) v(xbg.nt1) v(xbg.nt2) v(xbg.pg)
.endc
.end
"""
    rows=run(name,body,10); last=rows[-1]; vref=last[1]
    peak=max(r[1] for r in rows); tpeak=max(rows,key=lambda r:r[1])[0]
    # settle: last time outside +-1% of final (after 1u)
    out=[r[0] for r in rows if r[0]>1e-6 and abs(r[1]-vref)>0.01*abs(vref)]
    out01=[r[0] for r in rows if r[0]>1e-6 and abs(r[1]-vref)>0.001*abs(vref)]
    return dict(corner=corner,temp=temp,vdd=vdd,vref=vref,peak_vref=peak,tpeak_us=tpeak*1e6,
      settle1pct_us=(max(out)*1e6 if out else 0),settle01pct_us=(max(out01)*1e6 if out01 else 0),
      idd_uA=-last[3]*1e6,ibp_uA=abs(last[4])*1e6,ibn_uA=abs(last[5])*1e6,icp1_uA=abs(last[6])*1e6,icn2_uA=abs(last[7])*1e6,
      nt1=last[8],nt2=last[9],pg=last[10],rows_tail=[[r[0],r[1],r[2]] for r in rows[-200:]])
def main():
    R={}
    # comp PVT (fixed-voltage tail biases as prior TB; bandgap-fed currents checked via bg outputs)
    R['comp_pvt']=[]
    for c,t,v in itertools.product(['tt','ss','ff'],[-40,27,105],[3.0,3.3,3.6]):
        for vid in [1e-3,5e-3,20e-3]:
            r=comp(f"comp_{c}_{t}_{v}_{int(vid*1e6)}u",c,t,v,vid); R['comp_pvt'].append(r); print(r,flush=True)
    R['comp_cm']=[comp(f"comp_cm{int(cm*100)}_{c}{t}",c,t,3.3,5e-3,cm) for cm in [0.9,1.2,1.65,1.70,2.1] for c,t in [('tt',27),('ss',105)]]
    R['comp_kick']=[comp(f"comp_kick{cap}_{c}{t}",c,t,3.3,5e-3,1.65,kick_c=cap) for cap in ['2p','0.5p','4p'] for c,t in [('tt',27),('ss',105),('ff',-40)]]
    # probit MC (agauss parse-time => fresh process per trial, probit is correct method)
    R['comp_mc']={}
    for label,c,t,n in [('tt27','tt',27,20),('ss105','ss',105,12)]:
        pts=[]
        for vidm in [-3,-2,-1,0,1,2,3]:
            hi=0
            for k in range(n):
                r=comp(f"compmc_{label}_{vidm}_{k}",c,t,3.3,vidm*1e-3 if vidm else 1e-9,1.65,mm=1)
                hi+= 1 if r['outp']>r['outb'] else 0
            pts.append(dict(vid_mV=vidm,n=n,high=hi,p=hi/n)); print(label,pts[-1],flush=True)
        # probit fit via linear reg on clipped p
        from statistics import NormalDist; nd=NormalDist()
        xs=[];ys=[]
        for p in pts:
            pp=min(max(p['p'],0.5/p['n']),1-0.5/p['n']); xs.append(p['vid_mV']); ys.append(nd.inv_cdf(pp))
        mx,my=statistics.mean(xs),statistics.mean(ys)
        slope=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)
        R['comp_mc'][label]=dict(points=pts,sigma_mV=1/slope,mean_offset_mV=-(my-slope*mx)/slope)
    # bandgap PVT
    R['bg_pvt']=[]
    for c in ['tt','ss','ff']:
        for t in [-40,0,27,60,105]:
            r=bg(f"bg_{c}_{t}",c,t); r.pop('rows_tail'); R['bg_pvt'].append(r); print(r,flush=True)
    R['bg_line']=[]
    for v in [3.0,3.3,3.6]:
        r=bg(f"bg_line{v}",'tt',27,v); r.pop('rows_tail'); R['bg_line'].append(r)
    # startup ramps
    R['bg_startup']=[]
    for ramp in ['1u','20u','200u','1m']:
        for cpg in [None,'20p']:
            r=bg(f"bg_ramp{ramp}_{cpg}",'tt',27,3.3,ramp=ramp,cpg=cpg,tstop='1.6m' if ramp=='1m' else '300u',step='2u'); r.pop('rows_tail'); r['ramp']=ramp; r['cpg']=cpg; R['bg_startup'].append(r); print(r,flush=True)
    for c,t in [('ss',105),('ff',-40)]:
        r=bg(f"bg_ramp1u_{c}{t}",c,t,3.3,ramp='1u'); r.pop('rows_tail'); r['ramp']='1u'; R['bg_startup'].append(r)
    # PSRR step: settle then +100mV step at 200u
    r=bg("bg_psrr_step",'tt',27,3.3,tstop='500u',step='1u',
         extra_vdd="PWL(0 0 1u 0 21u 3.3 200u 3.3 201u 3.4 500u 3.4)")
    tail=r.pop('rows_tail'); pre=[x[1] for x in tail if 190e-6<x[0]<199e-6]; post=[x[1] for x in tail if x[0]>450e-6]
    R['bg_psrr_step']=dict(vref_pre=statistics.mean(pre),vref_post=statistics.mean(post),
        dvref_mV=(statistics.mean(post)-statistics.mean(pre))*1e3,
        psrr_dc_dB=-20*math.log10(abs(statistics.mean(post)-statistics.mean(pre))/0.1),final=r)
    # ripple 100kHz 50mVpk after startup: use PWL approx via SIN offset? V = ramp then sine not combinable; use AC-source sum
    body=hdr('tt',27)+""".include src/bias_gen_lp.spice
.include src/ota_fc_v3.spice
.include src/bandgap.spice
Vdd0 vdd0 0 PULSE(0 3.3 1u 20u 20u 10m 20m)
Vrip vdd vdd0 SIN(0 0.05 100k 250u)
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
Cpg xbg.pg vdd 20p
.tran 0.2u 400u
.control
run
set filetype=ascii
write raw/bg_ripple100k.raw v(vref) v(vdd)
.endc
.end
"""
    rows=run("bg_ripple100k",body,2); seg=[r for r in rows if r[0]>300e-6]
    amp=(max(r[1] for r in seg)-min(r[1] for r in seg))/2
    R['bg_ripple100k']=dict(vref_ripple_pk_mV=amp*1e3,psrr_100k_dB=-20*math.log10(amp/0.05) if amp>0 else None)
    # noise via .noise with nodeset op attempt
    body=hdr('tt',27)+""".include src/bias_gen_lp.spice
.include src/ota_fc_v3.spice
.include src/bandgap.spice
Vdd vdd 0 DC 3.3 AC 1
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
Cpg xbg.pg vdd 20p
.nodeset v(vref)=1.216 v(xbg.nt1)=0.75 v(xbg.nt2)=0.75 v(xbg.pg)=2.2 v(ibp)=2.1 v(icn2)=0.95
.noise v(vref) vdd dec 10 1 10meg
.control
run
print onoise_total
set filetype=ascii
write raw/bg_noise.raw onoise_spectrum
.endc
.end
"""
    open(f"{HERE}/decks/bg_noise.spice","w").write(body)
    rr=subprocess.run(["ngspice","-b","decks/bg_noise.spice"],cwd=HERE,capture_output=True,text=True,timeout=600)
    open(f"{HERE}/logs/bg_noise.log","w").write(rr.stdout+rr.stderr)
    R['bg_noise_log_tail']=(rr.stdout+rr.stderr)[-2000:]
    # AC PSRR same nodeset
    body2=body.replace(".noise v(vref) vdd dec 10 1 10meg",".ac dec 10 1 10meg").replace("print onoise_total\n","").replace("write raw/bg_noise.raw onoise_spectrum","write raw/bg_ac.raw v(vref)")
    open(f"{HERE}/decks/bg_ac.spice","w").write(body2)
    rr=subprocess.run(["ngspice","-b","decks/bg_ac.spice"],cwd=HERE,capture_output=True,text=True,timeout=600)
    open(f"{HERE}/logs/bg_ac.log","w").write(rr.stdout+rr.stderr)
    R['bg_ac_log_tail']=(rr.stdout+rr.stderr)[-1000:]
    # bandgap MC mismatch + global
    for label,mm,glob,n in [('mm',1,0,21),('global',0,1,11),('both',1,1,11)]:
        vals=[]
        for k in range(n):
            r=bg(f"bgmc_{label}_{k}",'tt',27,3.3,mm=mm,glob=glob,tstop='200u'); vals.append(r['vref']); print(label,k,r['vref'],flush=True)
        R[f'bg_mc_{label}']=dict(n=n,vals=vals,mean=statistics.mean(vals),sigma_mV=statistics.stdev(vals)*1e3 if n>1 else 0,min=min(vals),max=max(vals))
    json.dump(R,open(f"{HERE}/results.json","w"),indent=1)
    print("DONE")
if __name__=='__main__': main()
