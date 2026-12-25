#!/usr/bin/env python3
"""Mission060b: SAR trim on REAL mission044 PGA (pga_core+buf_core in loop,
R1=2k Rf=16k Cfb47p Cmid10p) at CM=1.65V (044/045 used 1.45V).
Static-phase DC for SAR decisions; chopped tran (409.6kHz, 044 timing)
validates averaged offset/gain/ripple at final code."""
import json, sys, os
from run060 import run, head, trim_src, TRIMBIAS, ROOT

PGABIAS = """Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=1u m=6 par=6
Xmbbias pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xmbnr pb_fold pb_fold 0 0 nfet_03v3 w=10u l=6u m=2 par=2
Xsrcnb nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1
Rnb nb_cascn nxb 90k
Cnb nb_cascn 0 10p
Ipb pb_tail 0 18.0u
Ipb2 pb_bias 0 6.0u
Inb 0 pb_fold 11.5u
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
VDD = {'tt':3.3,'ss':3.0,'ff':3.6}  # 045 convention

def pga_real_dc(name, corner, temp, vin, code=0, seed=None, buf_code=None):
    vdd = VDD[corner]
    trim = TRIMBIAS + trim_src(code, "trim_dac_ota", "f")
    # trim_src drives nd1c/nd2c = pga_core nodes (names match)
    src = f"""m060 {name}
{head(corner,temp,seed)}Vdd vdd 0 {vdd}
{PGABIAS}Vchop chop 0 {vdd}
Vchopb chop_b 0 0
Vchbr chbr 0 1.6
Vchbrb chbr_b 0 0
Vcm inp 0 1.65
Vin vin 0 {vin}
R1 vin inn 2k
Rf out inn 16k
Cfb out inn 47p
Xpga inp inn mid vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c pga_core
Xbuf mid out out vdd 0 bpb_tail bpb_fold bnb_cascn chop chop_b chbr chbr_b bnd1c bnd2c buf_core
Cmid mid 0 10p
Cl out 0 3p
{trim}.op
.control
run
print v(out) v(inn) v(mid) i(Vdd)
.endc
.end
"""
    d = run(name, src)
    if 'v(out)' in d:
        d['offset_out_uV'] = (d['v(out)']-(1.65-8*(vin-1.65)))*1e6
        d['offset_in_uV'] = d['offset_out_uV']/8
    return d

def pga_real_tran(name, corner, temp, vin, code=0, seed=None):
    vdd = VDD[corner]
    src = f"""m060 {name}
{head(corner,temp,seed)}Vdd vdd 0 {vdd}
{PGABIAS}Vchop chop 0 PULSE({vdd} 0 1.162703u 30n 30n 1.188703u 2.441406u)
Vchopb chop_b 0 PULSE(0 {vdd} 1.194703u 30n 30n 1.186703u 2.441406u)
Vchbr chbr 0 PULSE(1.6 0 1.239203u 2n 2n 1.200203u 2.441406u)
Vchbrb chbr_b 0 PULSE(0 1.6 1.246203u 2n 2n 1.193203u 2.441406u)
Vcm inp 0 1.65
Vin vin 0 {vin}
R1 vin inn 2k
Rf out inn 16k
Cfb out inn 47p
Xpga inp inn mid vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c pga_core
Xbuf mid out out vdd 0 bpb_tail bpb_fold bnb_cascn chop chop_b chbr chbr_b bnd1c bnd2c buf_core
Cmid mid 0 10p
Cl out 0 3p
{TRIMBIAS}{trim_src(code,'trim_dac_ota','f')}
.ic v(out)=1.65 v(inn)=1.65 v(mid)=1.65
.tran 2n 73.2418u 0 5n uic
.meas tran out_avg avg v(out) from=48.828u to=73.2418u
.meas tran out_max max v(out) from=70.8u to=73.2418u
.meas tran out_min min v(out) from=70.8u to=73.2418u
.end
"""
    d = run(name, src, timeout=600)
    if 'out_avg' in d:
        d['offset_out_uV'] = (d['out_avg']-(1.65-8*(vin-1.65)))*1e6
        d['ripple_pp_mV'] = (d['out_max']-d['out_min'])*1e3
    return d

def sweep_real():
    res=[]
    for code in (-31,-16,-8,-4,-2,0,2,4,8,16,31):
        d=pga_real_dc(f"real_sweep_c{code}",'tt',27,1.65,code)
        d['code']=code; res.append(d)
    return res

def sar_real(corner,temp,seed=None):
    cache={}
    def meas(code):
        if code not in cache:
            nm=f"realsar_{corner}{temp}_c{code}"+(f"_s{seed}" if seed else "")
            cache[code]=pga_real_dc(nm,corner,temp,1.65,code,seed)['offset_in_uV']
        return cache[code]
    # sign-only SAR: offset monotonic in code (sign from sweep); find bracket
    a,b=-31,31; dec=[]
    inc = meas(31) > meas(-31)
    while a<b:
        mid=(a+b)//2; off=meas(mid); dec.append([mid,off])
        if (off<0)==inc: a=mid+1
        else: b=mid
    cand=[c for c in (a-1,a) if -31<=c<=31]
    code=min(cand,key=lambda c:abs(meas(c)))
    d20=pga_real_dc(f"realsar_{corner}{temp}_gain20"+(f"_s{seed}" if seed else ""),
                    corner,temp,1.67,code,seed)
    return {'corner':corner,'temp':temp,'seed':seed,'code':code,
            'untrim_in_uV':meas(0),'residual_in_uV':meas(code),
            'range_in_uV':[meas(-31),meas(31)],
            'lsb_in_uV_est':(meas(31)-meas(-31))/62,
            'gain_dc_20mV':(d20['v(out)']-(1.65+meas(code)*8e-6))/(-0.02),
            'decisions':dec,'n_runs':len(cache)+1,
            'cache':{str(k):v for k,v in sorted(cache.items())}}

def sar_corners():
    res=[sar_real(c,t) for c,t in [('tt',27),('ss',105),('ff',-40),('ss',-40),('ff',105)]]
    tt=res[0]; drift=[]
    for c,t in [('ss',105),('ff',-40),('ss',-40),('ff',105)]:
        d=pga_real_dc(f"realdrift_ttcode_{c}{t}",c,t,1.65,tt['code'])
        drift.append({'corner':c,'temp':t,'residual_in_uV':d['offset_in_uV']})
    return {'sar':res,'drift_tt_code':drift}

def sar_mc():
    return [sar_real('tt',27,seed=s) for s in range(101,109)]

def tran_val():
    # codes from sar_corners if present else 0
    try:
        sar=json.load(open(f"{ROOT}/results/results_realsar.json"))['sar']
        codes={(r['corner'],r['temp']):r['code'] for r in sar}
    except Exception:
        codes={}
    res=[]
    for c,t in [('tt',27),('ss',105),('ff',-40)]:
        code=codes.get((c,t),0)
        for vin in (1.65,1.67):
            for cd,lab in [(0,'untrim'),(code,'sar')]:
                d=pga_real_tran(f"realtran_{c}{t}_v{vin}_{lab}",c,t,vin,cd)
                d.update(corner=c,temp=t,vin=vin,code=cd,label=lab); res.append(d)
    return res

if __name__=='__main__':
    which=sys.argv[1]
    fn={'sweep':sweep_real,'sar':sar_corners,'mc':sar_mc,'tran':tran_val}[which]
    res=fn()
    json.dump(res,open(f"{ROOT}/results/results_real{which}.json",'w'),indent=1)
    print("WROTE",which)
