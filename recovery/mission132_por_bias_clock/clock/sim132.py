"""Mission132c clockgen sim: anchor clockgen093 (iref12.5u, Mission093
integrated PGA PASS point) vs PEX-est lumped caps [E] on CLK132
augmented as-laid netlist (dummies incl, iref fixtures external).
Stimulus m period 2.441406us, en=1, v16=1.6, output load 50f [E].
Corners tt27/ss105/ff-40 anchor+pexest; iref18u tt spot; en=0 check.
Delays relative cmdA both edges, thresholds 1.65V (chbr 0.8V)."""
import pathlib, subprocess, json
M=pathlib.Path(__file__).parent
SRC=M.parents[1]/'mission093_clock_ldo'/'src'/'clockgen093.spice'
NG=str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
PDK='/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice'
OUTS=['cmdA','cmdA_b','cmdB','cmdB_b','divA','divA_b','divB','divB_b','chbr','chbr_b']
# PEX-est lumped routing caps to vss [E]: spine/bus/M5 cap bars est.
# from drawn lengths ~0.15f/um + via/fringe allowance, rounded.
PEX={'cmdA':90,'cmdA_b':70,'cmdB':70,'cmdB_b':70,'divA':60,'divA_b':60,
     'divB':70,'divB_b':80,'chbr':60,'chbr_b':70,'pb':120,'nb':120,
     'enb':150,'chbrpre':40,'chbrbpre':40}
for i in range(1,11):
    PEX[f'n{i}']=50; PEX[f'u{i}_x']=25; PEX[f'u{i}_xp']=20; PEX[f'u{i}_xn']=20

def deck(tag,corner,temp,var,iref=12.5,en=1):
    lib={'tt':'typical','ss':'ss','ff':'ff'}[corner]
    lines=[f'{var}132_{tag}',
     f'.include {PDK}/design.ngspice',
     '.param fnoicor=0','.param sw_stat_mismatch=0','.param sw_stat_global=0',
     f'.lib {PDK}/sm141064.ngspice {lib}',
     f'.lib {PDK}/sm141064.ngspice res_typical',
     f'.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6']
    if var=='anchor':
        lines.append(f'.include {SRC}')
        lines.append(f'Xclk m en vdd v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b clockgen093 iref={iref}u cunit=180f')
        # anchor internal nodes for pex caps are inside Xclk; anchor has none
    else:
        # simulatable copy of augmented: ideal MIM caps, dummy names de-dotted
        import re
        aug=(M/'clk132_augmented.spice').read_text().splitlines()
        out=[]
        for ln in aug:
            m=re.match(r'C(\S+) (\S+) (\S+) cap_mim_2f0fF W=([\d.]+)u L=([\d.]+)u',ln)
            if m:
                out.append(f"C{m.group(1)} {m.group(2)} {m.group(3)} {float(m.group(4))*float(m.group(5))*2:g}f")
            elif ln.startswith('M'):
                parts=ln.split(); parts[0]=parts[0].replace('.','p')
                mm=1
                for k,pt in enumerate(parts):
                    if pt.startswith('w='):
                        W=float(pt[2:-1])
                        if W>10:
                            import math; mm=math.ceil(W/10); parts[k]=f'w={W/mm:g}u'
                out.append(' '.join(parts)+f' m={mm}')
            else:
                out.append(ln)
        (M/'sim/clk132_sim.spice').write_text('\n'.join(out)+'\n')
        lines.append(f'.include {M}/sim/clk132_sim.spice')
        lines.append('Xclk m en vdd vss v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b pb nb CLK132')
        lines.append(f'Irefp pb vss {iref}u')
        lines.append(f'Irefn vss nb {iref}u')
        for net,cf in PEX.items():
            node=net if net in OUTS+['pb','nb'] else f'xclk.{net}'
            lines.append(f'Cpex_{net} {node} vss {cf}f')
    lines += ['Vdd vdd 0 DC 3.3','Vss vss 0 DC 0','V16 v16 0 DC 1.6',
     f'Ven en 0 DC {3.3*en}',
     'Vm m 0 PULSE(0 3.3 100n 0.5n 0.5n 1.220703u 2.441406u)']
    for o in OUTS:
        lines.append(f'Cload_{o} {o} 0 50f')
    lines += ['.control','tran 0.05n 2.8u 0 0.2n','set filetype=ascii',
     f'wrdata {M}/sim/{var}132_{tag}.csv ' + ' '.join(f'v({o})' for o in OUTS) + ' i(Vdd)',
     '.endc','.end']
    p=M/'sim'/f'{var}132_{tag}.spice'; p.write_text('\n'.join(lines)+'\n')
    r=subprocess.run([NG,'-b',str(p)],capture_output=True,text=True,timeout=900)
    (M/'sim'/f'{var}132_{tag}.log').write_text(r.stdout+r.stderr)
    return r

def measure(tag,var):
    csv=M/'sim'/f'{var}132_{tag}.csv'
    rows=[]
    for ln in csv.read_text().splitlines():
        p=[float(x) for x in ln.split()]
        # wrdata: t v t v ... pairs
        rows.append([p[0]]+[p[1+2*k] for k in range(len(OUTS)+1)])
    def cross(idx,thr,rising,tmin,tmax):
        for a,b in zip(rows,rows[1:]):
            if a[0]<tmin or a[0]>tmax: continue
            va,vb=a[1+idx],b[1+idx]
            if rising and va<thr<=vb or (not rising and va>thr>=vb):
                return a[0]+(b[0]-a[0])*(thr-va)/(vb-va)
        return None
    res={}
    for edge,rising,tmin,tmax in [('rise',True,50e-9,600e-9),('fall',False,1.2e-6,1.9e-6)]:
        tref=cross(0,1.65,rising,tmin,tmax)
        res[edge]={'cmdA_ns':round(tref*1e9,2) if tref else None}
        for o in OUTS[1:]:
            idx=OUTS.index(o); thr=0.8 if o.startswith('chbr') else 1.65
            # complements fall when cmdA rises etc: detect either direction
            t1=cross(idx,thr,rising,tmin,tmax)
            t2=cross(idx,thr,not rising,tmin,tmax)
            cand=[t for t in (t1,t2) if t is not None]
            t=min(cand,key=lambda t:abs(t-tref)) if cand else None
            res[edge][o+'_rel_ns']=round((t-tref)*1e9,2) if t else None
    # Idd average over settled window 0.5-2.5us (i(Vdd) negative = supplying)
    vals=[r[-1] for r in rows if 0.5e-6<r[0]<2.5e-6]
    res['Idd_avg_uA']=round(-sum(vals)/len(vals)*1e6,1) if vals else None
    res['final']={o:round(rows[-1][1+OUTS.index(o)],3) for o in OUTS}
    return res

res={}
for tag,corner,temp in [('tt27','tt',27),('ss105','ss',105),('ffm40','ff',-40)]:
    for var in ('anchor','pexest'):
        deck(tag,corner,temp,var)
        res[f'{tag}_{var}']=measure(tag,var)
        print(tag,var,json.dumps(res[f'{tag}_{var}']))
# iref 18u spot tt27 pexest + anchor
for var in ('anchor','pexest'):
    deck('tt27_i18','tt',27,var,iref=18)
    res[f'tt27_i18_{var}']=measure('tt27_i18',var)
    print('tt27_i18',var,json.dumps(res[f'tt27_i18_{var}']))
for var in ('anchor','pexest'):
    deck('tt27_i10','tt',27,var,iref=10)
    res[f'tt27_i10_{var}']=measure('tt27_i10',var)
    print('tt27_i10',var,json.dumps(res[f'tt27_i10_{var}']))
# en=0 check tt27 pexest (as-laid)
deck('tt27_en0','tt',27,'pexest',en=0)
res['tt27_en0_pexest']=measure('tt27_en0','pexest')
print('en0 final',res['tt27_en0_pexest']['final'],'Idd',res['tt27_en0_pexest']['Idd_avg_uA'])
(M/'sim/results132.json').write_text(json.dumps(res,indent=1))
print('SIM132_DONE')
