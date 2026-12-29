"""Mission130 PEX-est sim: anchor fin_cand decks vs lumped parasitic
caps [E] (Magic segfault on GDS, retained): Cga0.5p Cgpass2p Cgpre1p
Cout5p Cfb0.2p to vss. PSRRmin from AC csv."""
import pathlib, subprocess, json, math
M=pathlib.Path(__file__).parent
SRC=M.parent/'mission108_ldo_psrr'/'decks'
NG=str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
PEX="Cpex_ga ga 0 0.5p\nCpex_gp gpass 0 2p\nCpex_gpre gpre 0 1p\nCpex_out out 0 5p\nCpex_fb fb 0 0.2p\n"
# internal nodes ga/gpass are inside Xldo: use hierarchical? ngspice allows xldo.ga
PEX=PEX.replace(' ga ',' xldo.ga ').replace(' gpass ',' xldo.gpass ')
res={}
for tag,src in [('tt27','fin_cand_tt27_v3p3_il5m.spice'),
                ('ss105','fin_cand_ss105_v3p3_il5m.spice'),
                ('ffm40','fin_cand_ffm40_v3p3_il5m.spice')]:
 for var in ('anchor','pexest'):
    t=(SRC/src).read_text()
    t=t.replace(t.splitlines()[0],f'{var}130_{tag}',1)
    import re
    t=re.sub(r'wrdata \S+',f'wrdata {M}/sim/{var}130_{tag}.csv',t)
    if var=='pexest':
        t=t.replace('.nodeset',PEX+'.nodeset',1)
    (M/'sim'/f'{var}130_{tag}.spice').write_text(t)
    r=subprocess.run([NG,'-b',str(M/'sim'/f'{var}130_{tag}.spice')],
                     capture_output=True,text=True,timeout=600)
    (M/'sim'/f'{var}130_{tag}.log').write_text(r.stdout+r.stderr)
    vout=None
    for ln in r.stdout.splitlines():
        if 'v(out)' in ln and '=' in ln:
            try: vout=float(ln.split('=')[1])
            except: pass
    psrr=None
    csv=M/'sim'/f'{var}130_{tag}.csv'
    if csv.exists():
        vals=[]
        for ln in csv.read_text().splitlines():
            p=ln.split()
            if len(p)>=2:
                try:
                    f,v=float(p[0]),float(p[1])
                    if 100<=f<=1e7 and v>0: vals.append(-20*math.log10(v))
                except: pass
        if vals: psrr=min(vals)
    res[f'{tag}_{var}']=dict(vout=vout,psrrmin_dB=psrr)
    print(tag,var,'vout',vout,'PSRRmin',round(psrr,2) if psrr else None)
(M/'sim/results130.json').write_text(json.dumps(res,indent=1))
