"""Post-layout sim (feasibility): augmented as-laid netlist converted to
ngspice X-instances + Magic PEX pin-net caps to vss, tt27, clocks static
(sample/share off, chop bch=1), vnotch DC 1.216 + AC 1. Compares 118/119.
Not a full SC transient qualification (retained)."""
import json, pathlib, re, subprocess
M = pathlib.Path(__file__).parent
pex = json.loads((M/'pex_caps119.json').read_text())
def convert(src):
    out=[]
    for line in open(src):
        t=line.strip().split()
        if not t or t[0].startswith('*') or t[0].startswith('.'): continue
        name=t[0]
        if name[0]=='M':
            # split W into m x 20u fingers (model bin wmax; as laid out)
            w=float(t[6][2:-1]); l=t[7]
            if w>=20: out.append(f"X{name[1:]} {' '.join(t[1:6])} w=20u {l} m={w/20:g}")
            else: out.append(f"X{name[1:]} {' '.join(t[1:])}")
        elif name[0]=='C':
            # Cname n1 n2 cap_mim_2f0fF l=.. w=..
            out.append(f"X{name[1:]} {t[1]} {t[2]} cap_mim_2f0_m3m4_noshield c_length={t[4][2:]} c_width={t[5][2:]}")
        elif name[0]=='R':
            # Rname n1 n2 bulk value model L=.. W=..
            out.append(f"X{name[1:]} {t[1]} {t[2]} {t[3]} {t[5]} r_length={t[6][2:]} r_width={t[7][2:]}")
        elif name[0]=='D':
            out.append(f"D{name[1:]} {t[1]} {t[2]} dant AREA=4p PJ=8u")
    return out
def deck(tag, src, pexkey):
    devs=convert(src)
    caps=[]
    for pin,d in pex[pexkey]['per_pin_net'].items():
        if pin in ('vdd','vss') or d['total_fF']<=0: continue
        caps.append(f"Cpex_{pin} {pin} 0 {d['total_fF']}f")
    txt=f"""notchbuf_{tag}_tt27
.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice
.param sw_stat_mismatch=0
.param sw_stat_global=0
.param fnoicor=1
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice typical
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_typical
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice mimcap_typical
.options temp=27 itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
.model dant d(is=1e-14)
Vdd vdd 0 3.3
Vss vss 0 0
VrefA vrefA 0 1.216
VrefB vrefB 0 1.216
Vnotch vnotch 0 DC 1.216 AC 1
Vbch bch 0 3.3
Vbchb bchb 0 0
Vcks1 cks1 0 0
Vcks2 cks2 0 0
Vcks3 cks3 0 0
Vcksb1 cksb1 0 3.3
Vcksb2 cksb2 0 3.3
Vcksb3 cksb3 0 3.3
Vcksh cksh 0 0
Vckshb ckshb 0 3.3
Vckq1 ckq1 0 0
Vckq2 ckq2 0 0
Vckqb1 ckqb1 0 3.3
Vckqb2 ckqb2 0 3.3
Vckqh ckqh 0 0
Vckqhb ckqhb 0 3.3
Rld vout 0 100meg
"""+"\n".join(devs+caps)+"""
.control
op
print v(vbuf) v(vout) i(vdd)
ac dec 10 1 10meg
meas ac gain_vbuf_1k FIND vm(vbuf) AT=1000
meas ac gain_vout_1k FIND vm(vout) AT=1000
meas ac gain_vbuf_100k FIND vm(vbuf) AT=100000
.endc
.end
"""
    (M/f'sim_{tag}.spice').write_text(txt)
    r=subprocess.run(['/home/hatch/workspace/tools/ngspice/bin/ngspice','-b',str(M/f'sim_{tag}.spice')],capture_output=True,text=True,timeout=300,cwd='/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice')
    (M/f'sim_{tag}.log').write_text(r.stdout+r.stderr)
    print(tag,'exit',r.returncode)
    for line in (r.stdout+r.stderr).splitlines():
        if any(k in line for k in ('v(vbuf)','v(vout)','i(vdd)','gain_','Error','error')):
            print(' ',line.strip())
deck('119', M/'bg119_notchbuf_augmented.spice','mission119')
deck('118', M/'../../mission118_bg_complete/notchbuf/bg118_notchbuf_augmented.spice','mission118')
