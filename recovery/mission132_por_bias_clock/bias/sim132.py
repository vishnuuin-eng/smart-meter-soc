import subprocess,pathlib,json,re
M=pathlib.Path(__file__).parent; SIM=M/'sim'; SIM.mkdir(exist_ok=True)
CORN={'tt27':('typical','res_typical',27),'ss105':('ss','res_ss',105),'ffm40':('ff','res_ff',-40)}
def deck(kind,corner,ks):
    lib,rlib,temp=CORN[corner]
    rnb=90000 if kind=='anchor' else 89999
    pex="""
* PEX-est [E] lumped: trunk series R 15ohm ea, gate/trunk caps to vss
Rpt pb_tail pb_tail_i 15
Rpf pb_fold pb_fold_i 15
Rpb pb_bias pb_bias_i 15
Cpt pb_tail_i 0 0.15p
Cpf pb_fold_i 0 0.60p
Cpb pb_bias_i 0 0.20p
Cnbpar nb_cascn 0 0.02p
""" if kind=='pexest' else ""
    # internal node names: anchor uses ports directly, pex uses _i for diode nodes
    sfx='_i' if kind=='pexest' else ''
    return f"""{kind}132_{corner}_k{ks}
.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice
.param fnoicor=0
.param sw_stat_mismatch=0
.param sw_stat_global=0
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {lib}
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {rlib}
.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6
Vdd vdd 0 DC 3.3
Xmbpr pb_tail{sfx} pb_tail{sfx} vdd vdd pfet_03v3 w=10u l=1u m=3 par=3
Xmbnr pb_fold{sfx} pb_fold{sfx} vss vss nfet_03v3 w=10u l=6u m=2 par=2
Xsrcnb nb_cascn pb_bias{sfx} vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Rnb nb_cascn nxb {rnb}
Xdnb nxb nxb vss vss nfet_03v3 w=10u l=8u m=1 par=1
Cnb nb_cascn vss 10p
Xdiodeb pb_bias{sfx} pb_bias{sfx} vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Vss vss 0 DC 0
Ipb pb_tail 0 {9.0*ks}u
Ipb2 pb_bias 0 {6.0*ks}u
Inb vdd pb_fold {11.5*ks}u
{pex}
.control
op
print v(pb_tail) v(pb_fold) v(pb_bias) v(nb_cascn) v(nxb) i(vdd)
.endc
.end
"""
res={}
for kind in ('anchor','pexest'):
 for corner in CORN:
  for ks in (1,2):
    name=f"{kind}132_{corner}_k{ks}"
    (SIM/f"{name}.spice").write_text(deck(kind,corner,ks))
    out=subprocess.run([str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice'),'-b',str(SIM/f"{name}.spice")],capture_output=True,text=True,timeout=300)
    (SIM/f"{name}.log").write_text(out.stdout+out.stderr)
    vals={}
    for k in ('pb_tail','pb_fold','pb_bias','nb_cascn','nxb'):
        m=re.search(rf"v\({k}\)\s*=\s*([-\d.e+]+)",out.stdout); vals[k]=float(m.group(1)) if m else None
    m=re.search(r"i\(vdd\)\s*=\s*([-\d.e+]+)",out.stdout); vals['idd_uA']=-float(m.group(1))*1e6 if m else None
    res[name]=vals; print(name,vals)
for corner in CORN:
 for ks in (1,2):
    a=res[f"anchor132_{corner}_k{ks}"]; p=res[f"pexest132_{corner}_k{ks}"]
    d={k:round((p[k]-a[k])*1000,4) for k in ('pb_tail','pb_fold','pb_bias','nb_cascn')}
    d['idd_uA']=round(p['idd_uA']-a['idd_uA'],4)
    res[f"delta_{corner}_k{ks}_mV"]=d; print('delta mV',corner,ks,d)
(SIM/'results132.json').write_text(json.dumps(res,indent=1))
