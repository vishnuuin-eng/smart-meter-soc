#!/usr/bin/env python3
"""Mission128c COMP PEX sim: Mission093 cmfb_half+b1p anchor vs
bulk=vss variant vs anchor+Magic lumped caps vs as-laid augmented
netlist (resistor flavors, MIM caps, bulk=vss) + lumped caps.
Kick/OP tt27+ss105. Labels [M] deck, [E] lumped-cap PEX."""
import collections, json, pathlib, re, subprocess
M=pathlib.Path(__file__).parent
R=M.parent.parent
NG=str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
PDK='/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice'
CORN={'tt27':('typical','bjt_typical','res_typical',27,'mimcap_typical'),
      'ss105':('ss','bjt_ss','res_ss',105,'mimcap_ss')}
def hdr(corn):
    lib,bj,res,temp,mim=CORN[corn]
    return (f"m128 {corn}\n.include {PDK}/design.ngspice\n"
      f".param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
      f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {bj}\n"
      f".lib {PDK}/sm141064.ngspice {res}\n.lib {PDK}/sm141064.ngspice cap_mim\n.lib {PDK}/sm141064.ngspice {mim}\n"
      f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n")
# Magic lumped caps per labelled net [E]
caps=collections.defaultdict(float); ncap=0
for ln in open(M/'magic_pex/comp128_magic_pex.spice'):
    m=re.match(r'C\d+ (\S+) (\S+) ([\d.]+)f',ln)
    if not m: continue
    a,b,v=m.group(1),m.group(2),float(m.group(3)); ncap+=1
    for n in (a,b):
        if not n.startswith(('a_','w_')): caps[n]+=v
MAP={'INP':'inp','INN':'inn','CP':'cp','CN':'cn','VO':'vo','VGAUX':'vgaux','ND1':'xpre.nd1','NCT1':'xpre.nct1','NCT2':'xpre.nct2',
 'VREFCM':'vrefcm','PB':'xpre.pb','PB_T1':'pb_t1','PB_T2':'pb_t2',
 'OUTP':'outp','OUTB':'outb','CLK1N':'clk1n','CLK2':'clk2',
 'NT2':'xcmp.nt2','NB':'nb'}
MAP_ASLAID=dict(MAP,ND1='xdut.nd1',NCT1='xdut.nct1',NCT2='xdut.nct2',PB='xdut.pb',NT2='xdut.nt2')
def pex_lines(mp):
    out=[]
    for n,v in sorted(caps.items()):
        if n in ('VDD','VSS'): continue
        out.append(f'Cpex_{n} {mp.get(n,n.lower())} 0 {v:.2f}f')
    return out
(M/'pex_caps128.json').write_text(json.dumps(
    dict(n_caps=ncap,per_net_fF={k:round(v,1) for k,v in sorted(caps.items())},
         total_fF=round(sum(caps.values()),1)),indent=1))
print('pex caps',ncap,{k:round(v,1) for k,v in sorted(caps.items()) if v>20})

blocks=(R/'mission091_comp_ldo/src/blocks091.spice').read_text()
blocks_bv=blocks.replace('XmNB outp va nt2 nt2','XmNB outp va nt2 vss')\
                .replace('XmNA outb vb nt2 nt2','XmNA outb vb nt2 vss')\
                .replace('XmT2 nt2 pb_t2 nsw2 nsw2','XmT2 nt2 pb_t2 nsw2 vss')
aug=(M/'comp128_augmented.spice').read_text()
# LVS-format augmented -> ngspice subckt instances
_lines=[]
for ln in aug.splitlines():
    m=re.match(r'R(\S+) (\S+) (\S+) (\S+) [\d.]+ (\S+) L=([\d.]+)U W=([\d.]+)U',ln)
    if m:
        _lines.append(f"X{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)} {m.group(5)} r_length={m.group(6)}u r_width={m.group(7)}u"); continue
    m=re.match(r'C(\S+) (\S+) (\S+) cap_mim_2f0fF W=([\d.]+)u L=([\d.]+)u',ln)
    if m:
        _lines.append(f"X{m.group(1)} {m.group(2)} {m.group(3)} cap_mim_2f0ff c_width={m.group(4)}u c_length={m.group(5)}u"); continue
    if ln.startswith('M'):
        _lines.append('X'+ln[1:]+' par=1'); continue
    _lines.append(ln)
aug='\n'.join(_lines)+'\n'
aug=re.sub(r'\.subckt COMP128 .*',
  '.subckt COMP128 clk1n clk2 inn inp nb outb outp pb_t1 pb_t2 vdd vrefcm vss cp cn vo vgaux',aug)

def circuit(variant):
    if variant in ('anchor','anchor_pex'):
        d=blocks+"\nXpre inp inn cp cn vdd 0 vrefcm vo vgaux nb preamp091 rbias=600k maintm=6 auxm=2 qm=1 ccomp=15p\n"
        d+="Cbp cp 0 1p\nCbn cn 0 1p\nXcmp cp cn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 va vb comp091\n"
        if variant=='anchor_pex': d+='\n'.join(pex_lines(MAP))+'\n'
        return d
    if variant=='bulkvss':
        d=blocks_bv+"\nXpre inp inn cp cn vdd 0 vrefcm vo vgaux nb preamp091 rbias=600k maintm=6 auxm=2 qm=1 ccomp=15p\n"
        d+="Cbp cp 0 1p\nCbn cn 0 1p\nXcmp cp cn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 va vb comp091\n"
        return d
    if variant=='aslaid_pex':
        d=aug+"\nXdut clk1n clk2 inn inp nb outb outp pb_t1 pb_t2 vdd vrefcm 0 cp cn vo vgaux COMP128\n"
        # as-laid internal nodes vo/vgaux are ports; pex map uses bare names
        d+='\n'.join(pex_lines(MAP_ASLAID))+'\n'
        return d
    raise ValueError(variant)

def run(name,deck):
    (M/'sim'/f'{name}.spice').write_text(deck)
    r=subprocess.run([NG,'-b',str(M/'sim'/f'{name}.spice')],
                     capture_output=True,text=True,timeout=900)
    (M/'sim'/f'{name}.log').write_text(r.stdout+r.stderr)
    return r.returncode,r.stdout+r.stderr
def readcsv(name):
    rows=[]
    try:
        for line in open(M/'sim'/f'{name}.csv'):
            p=line.split()
            if len(p)>=2:
                try: rows.append([float(x) for x in p])
                except ValueError: pass
    except FileNotFoundError: pass
    return rows

def kick(variant,corn,vid=0.005):
    name=f'kick_{variant}_{corn}_vid{int(vid*1000)}m'
    vcm=1.65
    d=hdr(corn)+"Vdd vdd 0 3.3\nCinp inp 0 2p\nCinn inn 0 2p\n"
    d+=f".ic v(inp)={vcm+vid/2:g} v(inn)={vcm-vid/2:g}\n"
    d+="Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n 0.4u 10u)\n"
    d+="Vclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 0.4u 10u)\n"
    d+="Vpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\nVrefcm vrefcm 0 1.65\n"
    d+=circuit(variant)
    d+="Clp outp 0 20f\nClb outb 0 20f\n.ic v(outp)=3.3 v(outb)=3.3\n"
    d+=f".tran 0.5n 1.7u\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {M}/sim/{name}.csv v(inp) v(inn) v(outp) v(outb) i(vdd) v(cp) v(cn)\n.endc\n.end\n"
    rc,_=run(name,d); rows=readcsv(name)
    ev=[r for r in rows if r[0]>=0.5e-6]
    cm=[(r[1]+r[3])/2-vcm for r in ev]; diff=[(r[1]-r[3])-vid for r in ev]
    delay=None
    for r in ev:
        if r[0]>=0.52e-6 and abs(r[5]-r[7])>1.0: delay=(r[0]-0.52e-6)*1e9; break
    pre=[-r[9] for r in rows if 0.40e-6<=r[0]<=0.49e-6]
    at=lambda tus,arr: min(zip([r[0] for r in ev],arr),key=lambda x:abs(x[0]-tus*1e-6))[1]
    rec=dict(variant=variant,corner=corn,vid_mV=vid*1e3,rc=rc,
      cm_peak_mV=max(cm)*1e3,cm_pp_mV=(max(cm)-min(cm))*1e3,
      diff_peak_abs_mV=max(abs(x) for x in diff)*1e3,delay_ns=delay,
      idd_static_uA=sum(pre)/len(pre)*1e6 if pre else None,
      correct=bool((at(0.90,[r[5]-r[7] for r in ev])>0)==(vid>0)),
      preamp_cm_pre_V=(ev[0][11]+ev[0][13])/2)
    print(name,{k:rec[k] for k in ('cm_peak_mV','diff_peak_abs_mV','delay_ns','idd_static_uA','correct','preamp_cm_pre_V')})
    return rec

def op(variant,corn,vid=0.0):
    name=f'op_{variant}_{corn}_vid{int(vid*1000)}m'
    d=hdr(corn)+"Vdd vdd 0 3.3\n"
    d+=f"Vinp inp 0 {1.65+vid/2:g}\nVinn inn 0 {1.65-vid/2:g}\nVrefcm vrefcm 0 1.65\n"
    d+="Vclk1 clk1n 0 3.3\nVclk2 clk2 0 0\nVpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\n"
    d+=circuit(variant)
    d+=".op\n.control\nrun\nprint v(cp) v(cn) v(vo) v(vgaux) i(vdd)\n.endc\n.end\n"
    rc,txt=run(name,d); p={}
    for m in re.finditer(r"^([vi]\([a-z0-9_.]+\))\s*=\s*([-\d.e+]+)",txt,re.M):
        p[m.group(1)]=float(m.group(2))
    vo=p.get('v(vo)',p.get('v(xpre.vo)')); vg=p.get('v(vgaux)',p.get('v(xpre.vgaux)'))
    rec=dict(variant=variant,corner=corn,vid_mV=vid*1e3,rc=rc,
      cm_V=(p['v(cp)']+p['v(cn)'])/2,diff_V=p['v(cp)']-p['v(cn)'],
      vo_V=vo,vgaux_V=vg,idd_uA=-p['i(vdd)']*1e6)
    print(name,rec)
    return rec

res={'kick':[],'op':[]}
for variant in ('anchor','bulkvss','anchor_pex','aslaid_pex'):
    for corn in ('tt27','ss105'):
        res['kick'].append(kick(variant,corn,0.005))
        res['op'].append(op(variant,corn,0.0))
        res['op'].append(op(variant,corn,0.005))
    res['kick'].append(kick(variant,'tt27',0.001))
(M/'sim/results128.json').write_text(json.dumps(res,indent=1))
print('SIM128_DONE')
