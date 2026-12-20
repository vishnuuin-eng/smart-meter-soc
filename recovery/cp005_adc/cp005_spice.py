#!/usr/bin/env python3
"""CP005 stream B: ADC transistor-level qualification (ngspice, GF180MCU).
Bounded: OTA noise (white+flicker), SC-integrator per-sample noise
equivalence via sine-injection transfer H_dx(f), slew/settling,
reference (divider/bandgap) noise, comparator delay/offset, power.
Writes only recovery/cp005_adc/. No architecture change.
Run: python3 cp005_spice.py [section ...]   sections: noise hdx slew ref comp power
"""
import subprocess, os, sys, json, math, time
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
METER=os.path.abspath(os.path.join(HERE,'..','..')); ADC=os.path.join(METER,'adc')
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
FS=819200.0; T=1/FS
OUT={}
def deck(name,body,timeout=1200):
    p=os.path.join(HERE,name); open(p,'w').write(body)
    t0=time.time()
    r=subprocess.run(['ngspice','-b',name],cwd=HERE,capture_output=True,text=True,timeout=timeout)
    log=r.stdout+r.stderr; open(p+'.log','w').write(log)
    print(f"  {name}: {time.time()-t0:.1f}s rc={r.returncode}",flush=True)
    return log
def hdr(corner='typical',incs=('bias_gen','ota_fc_v3'),title='cp005'):
    s=f"{title} {corner}\n.include {PDK}/design.ngspice\n.lib {PDK}/sm141064.ngspice {corner}\n"
    for i in incs: s+=f".include {ADC}/{i}.spice\n"
    return s
def bias():
    return ("Vdd vdd 0 3.3\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n")
def read_raw(path):
    txt=open(path).read(); head,vals=txt.split('Values:',1)
    nv=int([l for l in head.splitlines() if l.startswith('No. Variables')][0].split(':')[1])
    names=[]
    inv=False
    for l in head.splitlines():
        if l.startswith('Variables:'): inv=True; continue
        if inv and l.strip(): names.append(l.split()[1])
    if 'complex' not in head:
        toks=np.fromstring(vals,sep=' ')
        rows=toks.reshape(-1,nv+1)[:,1:].tolist()
        return names,rows
    rows=[]
    # complex raws: values as a,b pairs on continuation lines
    if 'complex' in head:
        toks=[]
        for line in vals.strip().splitlines():
            p=line.split()
            if len(p)==2 and p[0].isdigit(): toks.append(p[1])
            elif len(p)==1: toks.append(p[0])
        rows=[]
        for t in toks:
            a,b=t.split(','); rows.append([float(a),float(b)])
        # regroup: first token of each point is real sweep var (b=0)
        pts=[]; i=0
        while i<len(rows):
            pt=[rows[i][0]]; i+=1
            for _ in range(nv-1):
                pt.append(complex(rows[i][0],rows[i][1])); i+=1
            pts.append(pt)
        return names,pts
    return names,rows
def noise_deck(name,corner,circuit,src='Vin'):
    body=hdr(corner,title=name)+bias()+circuit+f"""
.noise v(out) {src} dec 20 10 100meg
.control
run
print onoise_total inoise_total
setplot noise1
set filetype=ascii
write {name}.raw all
.endc
.end
"""
    log=deck(name+'.spice',body)
    names,rows=read_raw(os.path.join(HERE,name+'.raw'))
    f=np.array([r[0] for r in rows]); inn=np.array([r[1] for r in rows]); on=np.array([r[2] for r in rows])
    tot={}
    for line in log.splitlines():
        s=line.strip()
        for k in ('onoise_total','inoise_total','i(vdd)'):
            if s.startswith(k+' ='): tot[k]=float(s.split('=')[1])
    return f,inn,on,tot
def band_rms(f,psd_amp,lo,hi):
    # integrate PSD df on log-spaced grid: df = f d(ln f)
    m=(f>=lo)&(f<=hi)
    return float(np.sqrt(np.trapz(psd_amp[m]**2*f[m],np.log(f[m]))))
def fit_flicker(f,en):
    """en^2 = ew^2 + K/f ; fit ew from 0.8-2MHz median, K from 50-2000Hz."""
    ew=float(np.median(en[(f>=8e5)&(f<=2e6)]))
    m=(f>=50)&(f<=2000); K=float(np.median((en[m]**2-ew**2)*f[m]))
    return ew,K,K/ew**2

def sec_noise():
    res={}
    for corner in ('typical','ss','ff'):
        # follower CL=1p (reproduce 5aw 218uV)
        f,inn,on,tot=noise_deck(f'ota_follower_noise_{corner}',corner,
            "Vin inp 0 DC 1.65 AC 1\nXota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3\nCl out 0 1p\n")
        ew,K,fc=fit_flicker(f,inn)  # inoise=follower e_n at f where gain>>1; ew@1MHz ok
        # e_n spectrum for record: use inn below 2MHz, model above
        res[f'follower_{corner}']=dict(onoise_total_uv=tot.get('onoise_total',0)*1e6,
            inoise_total_uv=tot.get('inoise_total',0)*1e6,idd_ua=-tot.get('i(vdd)',0)*1e6,
            ew_nv=float(ew*1e9),K=K,corner_hz=float(fc),
            en_nv={str(int(x)):float(inn[np.argmin(abs(f-x))]*1e9) for x in (10,50,100,500,1000,10000,100000,1000000)},
            onoise_band_uv={'10_500':band_rms(f,on,10,500)*1e6,'25_500':band_rms(f,on,25,500)*1e6,
                            '500_409600':band_rms(f,on,500,409600)*1e6,'409600_100M':band_rms(f,on,409600,1e8)*1e6})
        print(corner,'follower onoise uV',res[f'follower_{corner}']['onoise_total_uv'],'ew nV',ew*1e9,'K',K,'fc',fc)
        np.savez(os.path.join(HERE,f'ota_follower_noise_{corner}.npz'),f=f,inn=inn,on=on)
        # Int1 phi2-frozen: Cs=Cd=2p Cf=4p CL=1p NG=2
        f2,inn2,on2,tot2=noise_deck(f'int1_phi2_noise_{corner}',corner,
            "Vcm vcm 0 DC 1.65\nVser inp vcm DC 0 AC 1\n"
            "Xota inp n1 out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3\n"
            "Cs vcm nb1 2p\nCd vcm nb1 2p\nCf out n1 4p\nRsw nb1 n1 20\nRleak n1 vcm 1e12\nCl out 0 1p\n",src='Vser')
        res[f'int1_phi2_{corner}']=dict(onoise_total_uv=tot2.get('onoise_total',0)*1e6,
            on_nv={str(int(x)):float(on2[np.argmin(abs(f2-x))]*1e9) for x in (100,1000,100000,1000000,5000000)},
            onoise_band_uv={'10_500':band_rms(f2,on2,10,500)*1e6,'25_500':band_rms(f2,on2,25,500)*1e6,
                            '500_409600':band_rms(f2,on2,500,409600)*1e6,'409600_100M':band_rms(f2,on2,409600,1e8)*1e6})
        print(corner,'int1 phi2 onoise uV',res[f'int1_phi2_{corner}']['onoise_total_uv'])
        np.savez(os.path.join(HERE,f'int1_phi2_noise_{corner}.npz'),f=f2,inn=inn2,on=on2)
        # Int2 phi2-frozen: Cs=Cd=0.25p Cf=1p CL=1p NG=1.5
        f3,inn3,on3,tot3=noise_deck(f'int2_phi2_noise_{corner}',corner,
            "Vcm vcm 0 DC 1.65\nVser inp vcm DC 0 AC 1\n"
            "Xota inp n1 out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3\n"
            "Cs vcm nb1 0.25p\nCd vcm nb1 0.25p\nCf out n1 1p\nRsw nb1 n1 20\nRleak n1 vcm 1e12\nCl out 0 1p\n",src='Vser')
        res[f'int2_phi2_{corner}']=dict(onoise_total_uv=tot3.get('onoise_total',0)*1e6,
            onoise_band_uv={'25_500':band_rms(f3,on3,25,500)*1e6,'500_100M':band_rms(f3,on3,500,1e8)*1e6})
        print(corner,'int2 phi2 onoise uV',res[f'int2_phi2_{corner}']['onoise_total_uv'])
    OUT['noise']=res

def sc_int_deck(name,corner,cs,cd,cf,vin_expr,extra='',ncyc=96,step='1n',src_node='vin'):
    """Cycling SC integrator, phi1 0-534ns phi2 610-1144ns of 1220.7ns.
    vin_expr: voltage source line for vin. extra: extra lines (e.g. Vser)."""
    dur=ncyc*T
    body=hdr(corner,title=name)+bias()+f"""
Vcm vcm 0 1.65
{extra}
Xota inp n1 out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3
Cs ns nb1 {cs}
Cd nd nb1 {cd}
Cf out n1 {cf}
Cl out 0 1p
.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
S1 ns {src_node} phi1 0 swmod
S2 ns vcm phi2 0 swmod
S3 nb1 vcm phi1 0 swmod
S1d nd vdac phi1 0 swmod
S2d nd vcm phi2 0 swmod
S4 nb1 n1 phi2 0 swmod
Srst out n1 rst 0 swmod
{vin_expr}
Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 534n {T*1e9:.4f}n)
Vphi2 phi2 0 PULSE(0 3.3 610n 2n 2n 534n {T*1e9:.4f}n)
Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n {dur*2:.6g})
.ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65
.tran {step} {dur:.6g} 0 {step} uic
.control
run
set filetype=ascii
write {name}.raw v(out) v(inp)
print i(vdd)
.endc
.end
"""
    log=deck(name+'.spice',body)
    names,rows=read_raw(os.path.join(HERE,name+'.raw'))
    t=np.array([r[0] for r in rows]); out=np.array([r[1] for r in rows])
    return t,out,log

def sample_dx(t,out,ncyc,skip=16):
    ts=np.array([(n*T+1140e-9) for n in range(ncyc)])
    vals=np.interp(ts,t,out)
    return ts[skip:],np.diff(vals[skip-1:]),vals

def sec_hdx():
    freqs=[100,225,500,1000,2500,5000,10000,25000,50000,100000,200000,300000,
           409600*0.9,500000,700000,1000000,1500000,2000000,3000000,5000000,
           8000000,12000000,20000000,30000000]
    res={}
    for stage,cs,cd,cf,a in (('int1','2p','2p','4p',0.5),('int2','0.25p','0.25p','1p',0.25)):
        H=[]
        for fq in freqs:
            amp=1e-3
            step='1n' if fq<=3e6 else '0.25n'
            ncyc=80
            t,out,_=sc_int_deck(f'hdx_{stage}_{int(fq)}','typical',cs,cd,cf,
                "Vin vin 0 1.65\nVdac vdac 0 1.65",
                extra=f"Vser inp vcm DC 0 SIN(0 {amp} {fq} 0 0 0)",
                ncyc=ncyc,step=step)
            ts,dx,vals=sample_dx(t,out,ncyc,skip=16)
            # LS fit dx = A cos(w ts)+B sin(w ts)+C (C absorbs drift/offset)
            w=2*math.pi*fq
            M=np.column_stack([np.cos(w*ts),np.sin(w*ts),np.ones_like(ts)])
            coef,resid,_,_=np.linalg.lstsq(M,dx,rcond=None)
            h=float(np.hypot(coef[0],coef[1])/amp)
            fit_rms=float(np.sqrt(np.mean((dx-M@coef)**2)))
            H.append(h)
            print(stage,fq,'H_dx=%.4f'%h,'fitresid uV=%.2f'%(fit_rms*1e6),'dxrms uV=%.1f'%(np.std(dx)*1e6),flush=True)
        res[stage]=dict(freqs=freqs,H=H,a=a)
    OUT['hdx']=res
    # integrate measured e_n model (tt follower ew,K) through H
    nz=OUT.get('noise',{}).get('follower_typical')
    if nz:
        ew=nz['ew_nv']*1e-9; K=nz['K']
        for stage in res:
            f=np.array(freqs,float); H=np.array(res[stage]['H']); a=res[stage]['a']
            # log-freq integration: integral S(f)|H|^2 df, interp H in log-log, dense grid
            fg=np.logspace(1,8,4000)
            Hg=np.exp(np.interp(np.log(fg),np.log(f),np.log(np.maximum(H,1e-6))))
            Hg[fg<f[0]]=H[0]
            white_var=np.trapz(ew**2*Hg**2,fg)
            flick_var_all=np.trapz((K/fg)*Hg**2,fg)  # 10Hz..100MHz
            m=(fg>=25)&(fg<=500)
            flick_inband_var=np.trapz((K/fg[m])*Hg[m]**2,fg[m])
            res[stage].update(
                white_dx_uv=float(np.sqrt(white_var)*1e6),
                white_input_equiv_uv=float(np.sqrt(white_var)/a*1e6),
                flicker_dx_uv_10Hz_100MHz=float(np.sqrt(flick_var_all)*1e6),
                flicker_inband_input_uv=float(np.sqrt(flick_inband_var)/a*1e6),
                flicker_dx_uv_25_500=float(np.sqrt(flick_inband_var)*1e6))
            print(stage,res[stage])

def sec_slew():
    res={}
    for corner in ('typical','ss','ff'):
        for stepv in (0.2,0.5,1.0):
            for sgn in (1,-1):
                v0=1.65; v1=1.65+sgn*stepv
                name=f'slew_follower_{corner}_{int(stepv*1000)}{"p" if sgn>0 else "m"}'
                body=hdr(corner,title=name)+bias()+f"""
Vin inp 0 PWL(0 {v0} 0.5u {v0} 0.501u {v1} 3u {v1})
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3
Cl out 0 1p
.ic v(out)={v0}
.tran 0.2n 2u 0 0.2n uic
.control
run
set filetype=ascii
write {name}.raw v(out) v(inp)
.endc
.end
"""
                deck(name+'.spice',body)
                names,rows=read_raw(os.path.join(HERE,name+'.raw'))
                t=np.array([r[0] for r in rows]); o=np.array([r[1] for r in rows])
                m=t>0.5e-6; tt,oo=t[m],o[m]
                d=np.gradient(oo,tt)
                final=oo[-1]
                def tsettle(frac):
                    err=np.abs(oo-final); thr=frac*abs(stepv)
                    idx=np.where(err>thr)[0]
                    return float((tt[idx[-1]]-0.5e-6)*1e9) if len(idx) else 0.0
                res[name]=dict(max_slew_v_per_us=float(np.max(np.abs(d))/1e6),
                    slew_10_90_v_per_us=None,final_v=float(final),
                    settle_ns={'1pct':tsettle(0.01),'0.1pct':tsettle(0.001),'60ppm':tsettle(60e-6)},
                    err_at_490ns_uv=float(abs(np.interp(0.5e-6+490e-9,t,o)-final)*1e6))
                print(name,res[name])
    # SC integrator large-step settling: vin-vcm = +0.4V (dx ideal +0.2 int1), +0.8 (dx+0.4)
    for corner in ('typical','ss','ff'):
        for dv in (0.4,0.8,-0.8):
            name=f'slew_scint1_{corner}_{int(dv*1000)}'
            t,out,_=sc_int_deck(name,corner,'2p','2p','4p',
                f"Vin vin 0 {1.65+dv}\nVdac vdac 0 1.65",
                extra="Vser inp vcm DC 0",ncyc=12,step='0.5n')
            ts,dx,vals=sample_dx(t,out,12,skip=3)
            # slope during first phi2 after skip: window cycle 4 phi2
            t0=4*T+610e-9; m=(t>=t0)&(t<=t0+534e-9)
            d=np.gradient(out[m],t[m])
            res[name]=dict(dx_mv=[float(x*1e3) for x in dx],ideal_dx_mv=dv*500,
                max_slope_v_per_us=float(np.max(np.abs(d))/1e6),
                out_end_phi2_v=[float(x) for x in vals[3:]])
            print(name,res[name])
    OUT['slew']=res

def sec_ref():
    res={}
    # divider + decap as in sd_mod2 (35uA, 60p/30p/30p), noise at vdacp/vcm/vdacn
    for node in ('vdacp','vcm','vdacn'):
        name=f'ref_divider_noise_{node}'
        body=hdr('typical',incs=(),title=name)+f"""
Vdd vdd 0 DC 3.3 AC 1
Rdv1 vdd vdacp 35.7k
Rdv2 vdacp vcm 11.4k
Rdv3 vcm vdacn 11.4k
Rdv4 vdacn vss 35.7k
Cdvcm vcm 0 60p
Cdvp vdacp 0 30p
Cdvn vdacn 0 30p
Vss vss 0 0
.noise v({node}) Vdd dec 20 10 100meg
.ac dec 20 10 100meg
.control
run
print onoise_total
setplot noise1
set filetype=ascii
write {name}.raw all
setplot ac1
write {name}_ac.raw v(vdacp) v(vcm) v(vdacn)
.endc
.end
"""
        log=deck(name+'.spice',body)
        names,rows=read_raw(os.path.join(HERE,name+'.raw'))
        f=np.array([r[0] for r in rows]); on=np.array([r[2] for r in rows])
        tot=[float(l.split('=')[1]) for l in log.splitlines() if l.strip().startswith('onoise_total =')]
        res[node]=dict(onoise_total_uv=tot[0]*1e6 if tot else None,
            band_uv={'25_500':band_rms(f,on,25,500)*1e6,'500_409600':band_rms(f,on,500,409600)*1e6,
                     '10_100M':band_rms(f,on,10,1e8)*1e6},
            psd_nv={str(int(x)):float(on[np.argmin(abs(f-x))]*1e9) for x in (100,1000,100000,1000000)})
        print(node,res[node])
    # AC supply transfer from divider ac raw (complex)
    names,pts=read_raw(os.path.join(HERE,'ref_divider_noise_vdacp_ac.raw'))
    f=np.array([p[0] for p in pts])
    res['divider_supply_transfer']={n:{str(int(x)):float(abs(pts[np.argmin(abs(f-x))][i+1]))
        for x in (100,1000,10000,100000,1000000)} for i,n in enumerate(('vdacp','vcm','vdacn'))}
    print('supply transfer',res['divider_supply_transfer'])
    # bandgap: op, vref noise, PSRR, power (typical/ss/ff op; noise tt)
    for corner in ('typical','ss','ff'):
        name=f'bandgap_{corner}'
        body=hdr(corner,incs=('bias_gen','bias_gen_lp','ota_fc_v3','bandgap'),title=name)+f".lib {PDK}/sm141064.ngspice bjt_{'typical' if corner=='typical' else corner}\n.lib {PDK}/sm141064.ngspice res_{'typical' if corner=='typical' else corner}\n"+"""
Vdd vdd 0 DC 3.3 AC 1
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Rref vref 0 10meg
Ribp ibp 0 0.001
* ibp is NMOS sink: needs source; use V sources to rails instead
.op
.ac dec 10 10 10meg
.control
run
print v(vref) i(vdd)
setplot ac1
set filetype=ascii
write BANDGAPNAME_ac.raw v(vref)
.endc
.end
""".replace('BANDGAPNAME',name)
        # fix loads: ibp sink to vdd via 0V source, ibn/icn2 sources to gnd, icp1 sink to vdd
        body=body.replace("Ribp ibp 0 0.001\n","Vibp vdd ibp 0\nVibn ibn 0 0\nVicp vdd icp1 0\nVicn icn2 0 0\n")
        log=deck(name+'.spice',body)
        vals={}
        for line in log.splitlines():
            s=line.strip()
            for k in ('v(vref)','i(vdd)'):
                if s.startswith(k+' ='): vals[k]=float(s.split('=')[1])
        names2,pts2=read_raw(os.path.join(HERE,name+'_ac.raw'))
        f2=np.array([p[0] for p in pts2]); g=np.array([abs(p[1]) for p in pts2])
        res[name]=dict(vref_v=vals.get('v(vref)'),idd_ua=-vals.get('i(vdd)',0)*1e6,
            psrr_vref_per_vdd={str(int(x)):float(g[np.argmin(abs(f2-x))]) for x in (100,1000,10000,100000,1000000)})
        print(name,res[name])
    # bandgap vref noise tt (src=Vdd dummy; onoise at vref is what matters)
    name='bandgap_noise_typical'
    body=hdr('typical',incs=('bias_gen','bias_gen_lp','ota_fc_v3','bandgap'),title=name)+f".lib {PDK}/sm141064.ngspice bjt_typical\n.lib {PDK}/sm141064.ngspice res_typical\n"+"""
Vdd vdd 0 DC 3.3 AC 1
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Rref vref 0 10meg
Vibp vdd ibp 0
Vibn ibn 0 0
Vicp vdd icp1 0
Vicn icn2 0 0
.noise v(vref) Vdd dec 20 10 100meg
.control
run
print onoise_total
setplot noise1
set filetype=ascii
write bandgap_noise_typical.raw all
.endc
.end
"""
    log=deck(name+'.spice',body)
    names,rows=read_raw(os.path.join(HERE,name+'.raw'))
    f=np.array([r[0] for r in rows]); on=np.array([r[2] for r in rows])
    tot=[float(l.split('=')[1]) for l in log.splitlines() if l.strip().startswith('onoise_total =')]
    res[name]=dict(onoise_total_uv=tot[0]*1e6 if tot else None,
        band_uv={'25_500':band_rms(f,on,25,500)*1e6,'500_409600':band_rms(f,on,500,409600)*1e6},
        psd_nv={str(int(x)):float(on[np.argmin(abs(f-x))]*1e9) for x in (100,1000,10000,100000,1000000)})
    print(name,res[name])
    OUT['ref']=res

def sec_comp():
    res={}
    # bias diodes as in sd_mod2: icp1 sink 24u -> pb_t1, icn2 source 18u -> pb_t2
    def comp_deck(name,corner,dv,cm=1.65):
        body=hdr(corner,incs=('comp_latch',),title=name)+f"""
Vdd vdd 0 3.3
Icp1 pb_t1 0 24u
Icn2 vdd pb_t2 18u
Xldp1 pb_t1 pb_t1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn2 pb_t2 pb_t2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
VinP inp 0 {cm+dv/2}
VinN inn 0 {cm-dv/2}
Vclk1n clk1n 0 PULSE(3.3 0 100n 1n 1n 400n 2u)
Vclk2 clk2 0 PULSE(0 3.3 120n 1n 1n 380n 2u)
Xcomp inp inn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 comp_latch
Clp outp 0 20f
Clb outb 0 20f
.tran 0.1n 800n 0 0.1n
.control
run
set filetype=ascii
write {name}.raw v(outp) v(outb) i(vdd)
.endc
.end
"""
        deck(name+'.spice',body)
        names,rows=read_raw(os.path.join(HERE,name+'.raw'))
        t=np.array([r[0] for r in rows]); op=np.array([r[1] for r in rows]); ob=np.array([r[2] for r in rows]); idd=np.array([r[3] for r in rows])
        diff=op-ob
        # decision time: |diff|>1.65 after clk2 rise 120n
        idx=np.where((t>120e-9)&(np.abs(diff)>1.65))[0]
        tdec=float((t[idx[0]]-120e-9)*1e9) if len(idx) else None
        return dict(dv_mv=dv*1e3,decision_ns=tdec,final_diff_v=float(diff[-1]),
                    avg_idd_ua=float(-np.mean(idd[(t>100e-9)&(t<500e-9)])*1e6))
    for corner in ('typical','ss','ff'):
        rows=[]
        for dv in (0.2,0.05,0.02,0.005,0.001,0.0002,-0.001,-0.005,-0.02):
            r=comp_deck(f'comp_{corner}_{int(dv*1e6)}u',corner,dv); rows.append(r); print(corner,r)
        res[corner]=rows
    OUT['comp']=res

def sec_power():
    res={}
    for corner in ('typical','ss','ff'):
        name=f'power_ota_bias_{corner}'
        body=hdr(corner,title=name)+bias()+"""
Vin inp 0 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3
Cl out 0 1p
.op
.control
run
print v(out) i(vdd)
.endc
.end
"""
        log=deck(name+'.spice',body)
        vals={}
        for line in log.splitlines():
            s=line.strip()
            for k in ('v(out)','i(vdd)'):
                if s.startswith(k+' ='): vals[k]=float(s.split('=')[1])
        res[name]=dict(idd_ua=-vals.get('i(vdd)',0)*1e6,power_mw=-vals.get('i(vdd)',0)*3.3*1e3,vout=vals.get('v(out)'))
        print(name,res[name])
    OUT['power']=res

if __name__=='__main__':
    secs=sys.argv[1:] or ['noise','hdx','slew','ref','comp','power']
    # load prior results to merge
    jf=os.path.join(HERE,'cp005_results.json')
    if os.path.exists(jf): OUT.update(json.load(open(jf)))
    for s in secs:
        print('==',s,flush=True)
        globals()['sec_'+s]()
        json.dump(OUT,open(jf,'w'),indent=1)
    print('done',list(OUT))
