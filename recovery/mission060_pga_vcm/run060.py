#!/usr/bin/env python3
"""Mission060 slice A: PGA SAR trim integration + Vcm ripple reduction.
Transistor-level ngspice-42, GF180MCU, <=105C, CM=1.65V, production HOLD.
Reuses blocks060.spice (provenance in file). No push."""
import subprocess, os, re, json, sys, math
ROOT = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NG = "/home/hatch/workspace/tools/ngspice/bin/ngspice"
CORNER = {'tt':'typical','ss':'ss','ff':'ff'}
os.makedirs(f"{ROOT}/decks", exist_ok=True); os.makedirs(f"{ROOT}/results", exist_ok=True)

def head(corner, temp, mismatch_seed=None):
    mos = CORNER[corner]
    mm = ""
    if mismatch_seed is not None:
        mm = f".param sw_stat_mismatch=1\n.param sw_stat_global=0\n.options seed={mismatch_seed}\n"
    return f""".include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {mos}
.lib {PDK}/sm141064.ngspice bjt_{mos if mos!='typical' else 'typical'}
.lib {PDK}/sm141064.ngspice res_{mos if mos!='typical' else 'typical'}
.lib {PDK}/sm141064.ngspice mimcap_{mos if mos!='typical' else 'typical'}
{mm}.options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
.include {ROOT}/blocks060.spice
"""

def run(name, src, timeout=300):
    path = f"{ROOT}/decks/{name}.spice"; open(path,'w').write(src)
    try:
        r = subprocess.run([NG,'-b',path], capture_output=True, text=True, timeout=timeout)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        print(name, "TIMEOUT"); return {'name':name,'error':'TIMEOUT'}
    open(f"{ROOT}/logs/{name}.log",'w').write(out)
    d = {'name':name}
    for m in re.finditer(r'^(\w[\w_]*)\s*=\s*([-+\d.eE]+)', out, re.M):
        d[m.group(1)] = float(m.group(2))
    for m in re.finditer(r'(v\([\w.]+\))\s*=\s*([-+\d.eE]+)', out):
        d[m.group(1)] = float(m.group(2))
    for m in re.finditer(r'(i\(\w+\))\s*=\s*([-+\d.eE]+)', out):
        d[m.group(1)] = float(m.group(2))
    if len(d) < 3: d['error'] = out[-1000:]
    print(json.dumps(d)); sys.stdout.flush()
    return d

BIAS = "Xbias vdd 0 pb_tail pb_fold nb_cascn bias049\n"

def trim_src(code, sub="trim_dac_ota", prefix=""):
    """code>0: |code| units to R bus (sink nd2c); code<0: to L (sink nd1c); rest dummy."""
    n = abs(code); sels = []
    names = []
    for bus in "LRD":
        for k in range(31):
            on = (bus=='R' and code>0 and k<n) or (bus=='L' and code<0 and k<n) \
                 or (bus=='D' and k>=n)
            sels.append(f"V{prefix}sel{bus}{k} {prefix}sel{bus}{k} 0 {3.3 if on else 0}")
            names.append(f"{prefix}sel{bus}{k}")
    clampL = 0 if code<0 else 3.3
    clampR = 0 if code>0 else 3.3
    clampD = 3.3 if n==31 else 0
    sels += [f"V{prefix}clampL {prefix}clampL 0 {clampL}",
             f"V{prefix}clampR {prefix}clampR 0 {clampR}",
             f"V{prefix}clampD {prefix}clampD 0 {clampD}"]
    inst = (f"X{prefix}trim vdd 0 nd1c nd2c pb_trim_p {prefix}clampL {prefix}clampR "
            f"{prefix}clampD " + " ".join(names) + f" {sub}\n")
    return "\n".join(sels) + "\n" + inst

TRIMBIAS = """Vrefbg vrefbg 0 1.216
Vdis dis_trim_b 0 3.3
Xgen vdd 0 vrefbg nb_trim_i dis_trim_b trim_bias_gen034c
Xtrimref vdd 0 pb_trim_p nb_trim_i dis_trim_b trim_ref_shared
"""

def pga_dc(name, corner, temp, vin, core="chop", code_fine=0, code_coarse=None, seed=None):
    """Resistive x8 PGA, Rin10k to Vcm1.65 Rf70k. core: chop(static phase)/in14/ota_I.
    Trim DACs inject nd1c/nd2c (chop cores only). Returns out etc."""
    if core == "ota_I":
        ota = "Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_I\n"; trim = ""
    else:
        sub = "ota_fcmid_chop" if core=="chop" else "ota_chop_in14"
        ota = (f"Vchop chop 0 3.3\nVchopb chop_b 0 0\nVchbr chbr 0 3.3\nVchbrb chbr_b 0 0\n"
               f"Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c {sub}\n")
        trim = TRIMBIAS + trim_src(code_fine, "trim_dac_ota", "f")
        if code_coarse is not None:
            trim += trim_src(code_coarse, "trim_dac_coarse8", "c")
    src = f"""m060 {name}
{head(corner,temp,seed)}Vdd vdd 0 3.3
{BIAS}Vcm vcm 0 1.65
Vin inp 0 {vin}
{ota}Rin inn vcm 10k
Rf out inn 70k
Cl out 0 3p
{trim}.op
.control
run
print v(out) v(inn) v(xota.na) v(xota.no) v(xota.nb) v(xota.nt) i(Vdd)
.endc
.end
"""
    return run(name, src)

def diag():
    res = []
    for core in ("ota_I","chop","in14"):
        for corner,temp in [('tt',27),('ss',105),('ff',-40),('ss',-40),('ff',105)]:
            for vin in (1.65,1.67):
                d = pga_dc(f"diag_{core}_{corner}{temp}_v{vin}", corner, temp, vin, core)
                d.update(core=core,corner=corner,temp=temp,vin=vin)
                if 'v(out)' in d:
                    d['offset_in_uV'] = (d['v(out)']-(1.65+8*(vin-1.65)))/8*1e6
                res.append(d)
    return res

def sweep():
    res = []
    for label,kw in [("fine",{}),("coarse8",{'code_fine':0})]:
        for code in (-31,-16,-8,-4,0,4,8,16,31):
            if label=="fine":
                d = pga_dc(f"sweep_fine_c{code}",'tt',27,1.65,"chop",code_fine=code)
            else:
                d = pga_dc(f"sweep_coarse_c{code}",'tt',27,1.65,"chop",code_fine=0,code_coarse=code)
            d.update(dac=label,code=code)
            if 'v(out)' in d: d['offset_in_uV']=(d['v(out)']-1.65)/8*1e6
            res.append(d)
    return res

# ---- SAR: sign-only binary search, each decision = one ngspice DC run ----
def sar_pga(corner, temp, seed=None, tag=""):
    cache = {}
    def measure(cc, cf):
        if (cc,cf) not in cache:
            nm = f"sar{tag}_{corner}{temp}_c{cc}_f{cf}" + (f"_s{seed}" if seed else "")
            d = pga_dc(nm, corner, temp, 1.65, "chop", code_fine=cf, code_coarse=cc, seed=seed)
            cache[(cc,cf)] = (d['v(out)']-1.65)/8*1e6  # input-referred offset uV
        return cache[(cc,cf)]
    decisions = []
    def search(get_off, lo=-31, hi=31):
        # smallest code with offset>=0 assuming monotonic increasing; verify later
        a,b = lo,hi
        while a<b:
            mid=(a+b)//2; off=get_off(mid); decisions.append((mid,off))
            if off<0: a=mid+1
            else: b=mid
        return a
    # coarse first (fine=0), pick nearer bracket by magnitude (final check)
    cc = search(lambda c: measure(c,0))
    cand = [c for c in (cc-1,cc) if -31<=c<=31]
    cc = min(cand, key=lambda c: abs(measure(c,0)))
    cf = search(lambda f: measure(cc,f))
    cand = [f for f in (cf-1,cf) if -31<=f<=31]
    cf = min(cand, key=lambda f: abs(measure(cc,f)))
    resid = measure(cc,cf); untrim = measure(0,0)
    # gain check at +20mV with final code
    d = pga_dc(f"sar{tag}_{corner}{temp}_gain20" + (f"_s{seed}" if seed else ""),
               corner, temp, 1.67, "chop", code_fine=cf, code_coarse=cc, seed=seed)
    gain = (d['v(out)']-(1.65+resid*8e-6))/0.02 if 'v(out)' in d else None
    return {'corner':corner,'temp':temp,'seed':seed,'code_coarse':cc,'code_fine':cf,
            'untrim_offset_in_uV':untrim,'residual_in_uV':resid,
            'gain_x8_at_20mV':gain,'out_20mV':d.get('v(out)'),
            'n_decisions':len(decisions),'n_ngspice_runs':len(cache)+1,
            'monotonic_check': all(decisions[i][1]<=decisions[i+1][1]+1e-9
                                   for i in range(len(decisions)-1)) if False else 'see cache',
            'cache':{f"{k[0]},{k[1]}":v for k,v in sorted(cache.items())}}

def sar_all():
    res = [sar_pga(c,t) for c,t in [('tt',27),('ss',105),('ff',-40),('ss',-40),('ff',105)]]
    # drift: tt27 code applied at other corners (no recal)
    tt = res[0]; drift=[]
    for c,t in [('ss',105),('ff',-40),('ss',-40),('ff',105)]:
        d = pga_dc(f"drift_ttcode_{c}{t}",c,t,1.65,"chop",
                   code_fine=tt['code_fine'],code_coarse=tt['code_coarse'])
        drift.append({'corner':c,'temp':t,'residual_in_uV':(d['v(out)']-1.65)/8*1e6})
    return {'sar_corners':res,'drift_tt_code':drift}

def sar_mc():
    return [sar_pga('tt',27,seed=s,tag="_mc") for s in range(101,107)]

def pga_tran_chopped(name, corner, temp, vin, cc, cf):
    """Chopped PGA 64kHz tran, avg/ripple last 2 chop periods. Branch chop
    delayed 0.5us vs input chop (mission015 lever, approx)."""
    src = f"""m060 {name}
{head(corner,temp)}Vdd vdd 0 3.3
{BIAS}Vcm vcm 0 1.65
Vin inp 0 {vin}
Vchop chop 0 PULSE(0 3.3 1u 2n 2n 7.8125u 15.625u)
Vchopb chop_b 0 PULSE(3.3 0 1u 2n 2n 7.8125u 15.625u)
Vchbr chbr 0 PULSE(0 3.3 1.5u 2n 2n 7.8125u 15.625u)
Vchbrb chbr_b 0 PULSE(3.3 0 1.5u 2n 2n 7.8125u 15.625u)
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c ota_fcmid_chop
Rin inn vcm 10k
Rf out inn 70k
Cl out 0 3p
{TRIMBIAS}{trim_src(cf,'trim_dac_ota','f')}{trim_src(cc,'trim_dac_coarse8','c')}
.ic v(out)=1.65 v(inn)=1.65
.tran 10n 125u uic
.meas tran out_avg avg v(out) from=93.75u to=125u
.meas tran out_max max v(out) from=109.375u to=125u
.meas tran out_min min v(out) from=109.375u to=125u
.end
"""
    return run(name, src)

# ---- Vcm ripple ----
def vcm_ripple(name, corner='tt', temp=27, cc='5p', rz='1k', passm=30, isink='100u',
               decap='20p', riso=200, split=1, compcap=None, kelvin_r=None,
               ff_pulse=None, packet_vhi=2.05, comp_flip=False, ff_flip=False):
    """Packet: Csc 2pF between x and vcmsc, x toggled vcmsc<->vhi at 64kHz
    (mission059 model). split=N: N sub-packets staggered T/(2N).
    compcap: continuous cap vcm-y, y toggles opposite swing vhi<->1.65.
    kelvin_r: resistor clean(buf out+Riso node) -> dirty packet node; decap on dirty.
    ff_pulse: (I_uA,width_us) behavioural comp current pulses at packet edges."""
    T=15.625; pkt=[]
    for i in range(split):
        dly = 1.0 + i*(T/(2*split))
        pkt.append(f"""Vphi{i} phi{i} 0 PULSE(0 3.3 {dly}u 2n 2n 7.8125u 15.625u)
Vphib{i} phib{i} 0 PULSE(3.3 0 {dly}u 2n 2n 7.8125u 15.625u)
Xsw1_{i} x{i} vhi phi{i} phib{i} vdd 0 tg049
Xsw2_{i} x{i} vcmsc phib{i} phi{i} vdd 0 tg049
Csc{i} x{i} vcmsc {2.0/split}p""")
    comp = ""
    if compcap:
        y0,y1 = (1.65,packet_vhi) if comp_flip else (packet_vhi,1.65)
        comp = f"""Vy y 0 PULSE({y0} {y1} 1u 2n 2n 7.8125u 15.625u)
Ccomp vcmsc y {compcap}"""
    ff = ""
    if ff_pulse:
        I,w = ff_pulse
        a,b = ('vcmsc 0','0 vcmsc') if ff_flip else ('0 vcmsc','vcmsc 0')
        ff = f"""Iffp {a} PULSE(0 {I}u 1u 2n 2n {w}u 15.625u)
Iffn {b} PULSE(0 {I}u 8.8125u 2n 2n {w}u 15.625u)"""
    if kelvin_r:
        net = f"""Riso vcmbuf vcmclean {riso}
Rk vcmclean vcmsc {kelvin_r}
Cdec vcmsc 0 {decap}
Cclean vcmclean 0 2p"""
        meas_node, clean_meas = "vcmsc", """
.meas tran clean_max max v(vcmclean) from=109.375u to=125u
.meas tran clean_min min v(vcmclean) from=109.375u to=125u
.meas tran clean_avg avg v(vcmclean) from=109.375u to=125u"""
    else:
        net = f"""Riso vcmbuf vcmsc {riso}
Cdec vcmsc 0 {decap}"""
        clean_meas = ""
    src = f"""m060 {name}
{head(corner,temp)}Vdd vdd 0 3.3
{BIAS}Vref vref 0 1.216
Xvcm vref vcmbuf vdd 0 pb_tail pb_fold nb_cascn refgen059 cc={cc} rz={rz} passm={passm} isink={isink}
{net}
Vhi vhi 0 {packet_vhi}
{chr(10).join(pkt)}
{comp}
{ff}
.ic v(vcmsc)=1.65 v(vcmbuf)=1.65
.tran 10n 125u uic
.meas tran vcm_max max v(vcmsc) from=109.375u to=125u
.meas tran vcm_min min v(vcmsc) from=109.375u to=125u
.meas tran vcm_avg avg v(vcmsc) from=109.375u to=125u
{clean_meas}
.end
"""
    d = run(name, src)
    if 'vcm_max' in d:
        d['ripple_pp_mV'] = (d['vcm_max']-d['vcm_min'])*1e3
        d['avg_err_mV'] = (d['vcm_avg']-1.65)*1e3
    if 'clean_max' in d:
        d['clean_ripple_pp_mV'] = (d['clean_max']-d['clean_min'])*1e3
        d['clean_avg_err_mV'] = (d['clean_avg']-1.65)*1e3
    return d

def ripple_all():
    V = []
    def add(name, **kw):
        d = vcm_ripple(name, **kw); d['variant']=name; d['params']={k:str(v) for k,v in kw.items()}; V.append(d)
    add("rip_base_cc5")                                   # m059 recommended
    add("rip_base_cc10", cc='10p', rz='500', passm=10, isink='30u')
    add("rip_split2", split=2)
    add("rip_split4", split=4)
    add("rip_comp1p", compcap='1p')
    add("rip_comp2p", compcap='2p')
    add("rip_comp3p", compcap='3p')
    add("rip_kelvin1k", kelvin_r=1000)
    add("rip_kelvin5k", kelvin_r=5000)
    add("rip_kelvin10k", kelvin_r=10000)
    add("rip_ff_0p8u_1us", ff_pulse=(0.8,1.0))           # Q=0.8pC
    add("rip_ff_1p6u_0p5us", ff_pulse=(1.6,0.5))
    add("rip_strongbuf", isink='300u', passm=60)
    add("rip_decap50p", decap='50p')
    add("rip_split4_comp2p", split=4, compcap='2p')
    add("rip_split2_kelvin5k", split=2, kelvin_r=5000)
    add("rip_comp2p_kelvin5k", compcap='2p', kelvin_r=5000)
    return V

def ripple_corners():
    V=[]
    for corner,temp in [('ss',105),('ff',-40),('ss',-40),('ff',105)]:
        for name,kw in [("base",{}),("split4",{'split':4}),
                        ("comp2p",{'compcap':'2p'}),
                        ("kelvin5k",{'kelvin_r':5000}),
                        ("split2_kelvin5k",{'split':2,'kelvin_r':5000})]:
            d=vcm_ripple(f"ripc_{name}_{corner}{temp}",corner=corner,temp=temp,**kw)
            d.update(variant=name,corner=corner,temp=temp); V.append(d)
    return V

if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv)>1 else 'diag'
    fn = {'diag':diag,'sweep':sweep,'sar':sar_all,'sarmc':sar_mc,
          'ripple':ripple_all,'ripcorn':ripple_corners}[which]
    res = fn()
    json.dump(res, open(f"{ROOT}/results/results_{which}.json",'w'), indent=1)
    print("WROTE", which)
