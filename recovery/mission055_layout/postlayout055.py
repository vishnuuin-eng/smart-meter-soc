"""Mission055 post-layout subset: Magic cap-PEX per block + OTA AC / comp delay
base vs +PEX caps (caps to vss, conservative, 042/044 method)."""
import json, pathlib, re, subprocess, math
M=pathlib.Path(__file__).parent; NG=str(pathlib.Path.home()/"workspace/tools/ngspice/bin/ngspice")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
(M/'decks').mkdir(exist_ok=True); (M/'raw').mkdir(exist_ok=True)
caps={}
for b in ('ota','comp','bias','bg'):
    txt=(M/f'magic_pex/{b}055_magic_pex.spice').read_text()
    info=json.loads((M/f'info_{b}.json').read_text())
    named={n.upper():0.0 for n in info['nets']}; total=0.0; nc=0
    for line in txt.splitlines():
        m=re.match(r'C\S+ (\S+) (\S+) ([\d.eE+-]+)f',line)
        if not m: continue
        a,bb,v=m.group(1),m.group(2),float(m.group(3)); total+=v; nc+=1
        for n in (a,bb):
            if n in named: named[n]+=v
    caps[b]=dict(named_fF={k.lower():round(v,1) for k,v in sorted(named.items(),key=lambda x:-x[1])},
                 total_fF=round(total),ncaps=nc)
json.dump(caps,open(M/'pex_caps.json','w'),indent=1); print(json.dumps(caps,indent=1))
def run(name,deck):
    (M/f'decks/{name}.spice').write_text(deck)
    r=subprocess.run([NG,'-b',str(M/f'decks/{name}.spice')],capture_output=True,text=True,timeout=600)
    (M/f'logs/{name}.log').write_text(r.stdout+r.stderr); return r.returncode
def hdr(lib,temp):
    return (f"m055\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
            f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice bjt_{lib}\n"
            f".lib {PDK}/sm141064.ngspice res_{lib}\n.options temp={temp}\n")
res={}
# OTA AC follower, bulk as schematic (049 ota_I), caps on internal nets to vss
for tag,lib,temp in [('tt27','typical',27),('ss105','ss',105)]:
    for pex in (0,1):
        caplines=""
        if pex:
            for n,v in caps['ota']['named_fF'].items():
                if n in ('vdd','vss') or v<=0: continue
                node={'g1':'inp','g2':'out'}.get(n,n)  # follower: g1=inp g2=out
                caplines+=f"Cpex_{n} {node} 0 {v}f\n"
        deck=hdr(lib,temp)+f""".include {M}/src/blocks049.spice
Vdd vdd 0 3.3
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
Vin inp 0 DC 1.65 AC 1
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cl out 0 3p
{caplines}.ac dec 50 10 500meg
.control
run
set filetype=ascii
wrdata {M}/raw/ota_ac_{tag}_{'pex' if pex else 'base'}.csv vm(out) vp(out)
.endc
.end
"""
        name=f"ota_ac_{tag}_{'pex' if pex else 'base'}"; rc=run(name,deck)
        rows=[list(map(float,l.split())) for l in (M/f'raw/{name}.csv').read_text().splitlines() if l.strip()]
        # wrdata cols: freq vm freq vp ; loop gain T=A/(1-A) approx from follower H
        best=None
        for r in rows:
            f,hm,hp=r[0],r[1],r[3]
            H=complex(hm*math.cos(hp),hm*math.sin(hp))
            if abs(1-H)<1e-12: continue
            T=H/(1-H)
            if best is None or abs(abs(T)-1)<best[0]: best=(abs(abs(T)-1),f,abs(T),math.degrees(math.atan2(T.imag,T.real)))
        gain_db=20*math.log10(abs(complex(rows[0][1]*math.cos(rows[0][3]),rows[0][1]*math.sin(rows[0][3]))/(1-complex(rows[0][1]*math.cos(rows[0][3]),rows[0][1]*math.sin(rows[0][3])))))
        res[name]=dict(rc=rc,gain_dB=round(gain_db,2),ugb_MHz=round(best[1]/1e6,3),
                       pm_deg=round(180+best[3],1))
        print(name,res[name])
# Comparator t2x2 delay ss-40 Vid=1mV, caps va/vb/outp/outb/nt1/nt2
for pex in (0,1):
    caplines=""
    if pex:
        for n in ('va','vb','outp','outb'):  # tail-node caps to vss artefact: excluded, labelled
            v=caps['comp']['named_fF'].get(n,0)
            if v>0: caplines+=f"Cpex_{n} {n} 0 {v}f\n"
    deck=hdr('ss',-40)+f""".include {M}/src/comp_latch.spice
.include {pathlib.Path.home()}/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission052_iter/src/variants050.spice
.param t1m=1 t2m=2 lpm=3 lnm=4 ldm=1
Vdd vdd 0 3.3
Vinp inp 0 1.6505
Vinn inn 0 1.6495
Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n 0.4u 10u)
Vclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 0.4u 10u)
Vpb1 pb_t1 0 2.15
Vpb2 pb_t2 0 0.95
Xcmp inp inn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 comp_v2
Clp outp 0 20f
Clb outb 0 20f
{caplines}.ic v(outp)=3.3 v(outb)=3.3
.tran 0.5n 1.7u
.control
run
set filetype=ascii
wrdata {M}/raw/comp_ssm40_1mv_{'pex' if pex else 'base'}.csv v(outp) v(outb)
.endc
.end
"""
    name=f"comp_ssm40_1mv_{'pex' if pex else 'base'}"; rc=run(name,deck)
    rows=[list(map(float,l.split())) for l in (M/f'raw/{name}.csv').read_text().splitlines() if l.strip()]
    delay=None
    for r in rows:  # t outp t outb
        if r[0]>0.52e-6 and abs(r[1]-r[3])>1.65: delay=(r[0]-0.52e-6)*1e9; break
    res[name]=dict(rc=rc,delay_ns=round(delay,1) if delay else None,
                   final=[round(rows[-1][1],3),round(rows[-1][3],3)])
    print(name,res[name])
json.dump(res,open(M/'postlayout_results.json','w'),indent=1)
print("POSTLAYOUT_DONE")
