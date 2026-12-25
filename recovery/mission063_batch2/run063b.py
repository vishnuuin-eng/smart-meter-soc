#!/usr/bin/env python3
"""063b: OTA cap attribution + fine UGB interp + bias power; BG noise bands."""
import subprocess,re,json,math,pathlib
M=pathlib.Path(__file__).parent; REC=M.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
PDK=str(pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice")
def run(name,deck):
    (M/f"decks/{name}.spice").write_text(deck)
    r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=900)
    (M/f"logs/{name}.log").write_text(r.stdout+r.stderr); return r
def hdr(lib,temp,fnoi=0):
    return (f"m063\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
      f".param fnoicor={fnoi}\n.lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice bjt_{lib}\n"
      f".lib {PDK}/sm141064.ngspice res_{lib}\n.lib {PDK}/sm141064.ngspice mimcap_{lib}\n"
      f".options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n")
RC=(REC/"mission062_layout_pex/magic_rc/ota_flat_rc_sub_clean.spice").read_text()
def variant(mode,factor):
    groups={"allc":None,"naoutc":{"NA","OUT"},"internalc":{"NA","NO","NB","NT"},
            "gatec":{"G1","G2","PB_TAIL","PB_FOLD","NB_CASCN"},"foldc":{"ND1A","ND2A","ND1B","ND2B","ND1C","ND2C"}}
    out=[]
    for l in RC.splitlines():
        m=re.match(r'(C\S+) (\S+) (\S+) ([\d.eE+-]+)f\s*$',l)
        if m:
            nets={m.group(2).split('.')[0],m.group(3).split('.')[0]}
            g=groups[mode]
            if g is None or nets&g:
                l=f"{m.group(1)} {m.group(2)} {m.group(3)} {max(float(m.group(4))*factor,1e-6):.6g}f"
        out.append(l)
    p=M/f"evidence/{mode}x{factor}.spice"; p.write_text("\n".join(out)+"\n"); return p
def ota(name,lib,temp,var=None,ks=1.0):
    inc=f".include {REC}/mission055_layout/src/blocks049.spice\n"
    if var is None: dut="Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_I\n"
    else:
        inc+=f".include {variant(*var) if var[0].endswith('c') else M/f'evidence/rc_{var[0]}x{var[1]}.spice'}\n"
        dut=("Xota 0 vdd nd1c na nb_cascn nd2c out nd1b pb_fold nd2b nt nd1a inp nd2a out pb_tail nb no OTA_I055_FLAT\n"
             "Rnf1 nd1a nd1b 0.01\nRnf2 nd2a nd2b 0.01\nRnc1 nd1c nd1a 0.01\nRnc2 nd2c nd2a 0.01\n")
    deck=hdr(lib,temp)+inc+(f"Vdd vdd 0 3.3\nXbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}\n"
      f"Vin inp 0 DC 1.65 AC 1\n{dut}Cl out 0 3p\n.control\nop\nprint i(vdd) v(out)\n"
      f"ac dec 100 10 500meg\nset filetype=ascii\nwrdata {M}/raw/{name}.csv vm(out) vp(out)\n.endc\n.end\n")
    r=run(name,deck); out=r.stdout+r.stderr
    rows=[list(map(float,l.split())) for l in (M/f"raw/{name}.csv").read_text().splitlines() if l.strip()]
    pts=[]
    for row in rows:
        H=complex(row[1]*math.cos(row[3]),row[1]*math.sin(row[3])); T=H/(1-H); pts.append((row[0],abs(T),math.degrees(math.atan2(T.imag,T.real))))
    ugb=pm=None
    for (f1,a1,p1),(f2,a2,p2) in zip(pts,pts[1:]):
        if a1>=1>=a2:
            t=math.log(a1)/math.log(a1/a2); ugb=f1*(f2/f1)**t; pm=180+p1+(p2-p1)*t; break
    H0=complex(rows[0][1]*math.cos(rows[0][3]),rows[0][1]*math.sin(rows[0][3]))
    idd=re.search(r'i\(vdd\)\s*=\s*([-+\d.eE]+)',out)
    return dict(gain_dB=round(20*math.log10(abs(H0/(1-H0))),2),ugb_MHz=round(ugb/1e6,3),pm_deg=round(pm,1),
                idd_uA=round(-float(idd.group(1))*1e6,1) if idd else None)
res={}
for name,var,ks in [("ota2_ss105_base",None,1),("ota2_ss105_rc",("all",1.0),1),
  ("ota2_ss105_allcx0",("allc",0.0),1),("ota2_ss105_allcx05",("allc",0.5),1),
  ("ota2_ss105_naoutcx0",("naoutc",0.0),1),("ota2_ss105_internalcx0",("internalc",0.0),1),
  ("ota2_ss105_gatecx0",("gatec",0.0),1),("ota2_ss105_foldcx0",("foldc",0.0),1),
  ("ota2_ss105_rc_ks105",("all",1.0),1.05),("ota2_ss105_rc_ks110",("all",1.0),1.10),
  ("ota2_ss105_rc_ks115",("all",1.0),1.15),("ota2_tt27_rc",("all",1.0),1)]:
    lib,temp=("typical",27) if "tt27" in name else ("ss",105)
    res[name]=ota(name,lib,temp,var,ks); print(name,res[name],flush=True)
# cap inventory fF per net (double-counted both terminals, labelled)
import collections
tot=collections.Counter()
for l in RC.splitlines():
    m=re.match(r'C\S+ (\S+) (\S+) ([\d.eE+-]+)f',l)
    if m:
        for x in m.groups()[:2]: tot[x.split('.')[0]]+=float(m.group(3))
res["cap_inventory_fF_both_ends"]={k:round(v,1) for k,v in tot.most_common()}
print(res["cap_inventory_fF_both_ends"])
# BG noise: separate band runs, onoise_total
LOADS="""Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1
Rref vref 0 100meg
"""
BGINC=f".include {REC}/mission061_bg/src/bgcompact.spice\n.include {REC}/mission061_bg/src/bg061.spice\n"
def bg_noise(name,sub,fnoi,cv,bands):
    clk="Vclk clk 0 3.3\nVclkb clkb 0 0\n" if "chop" in sub else ""
    ports=" clk clkb" if "chop" in sub else ""
    d={}
    for f1,f2 in bands:
        deck=hdr("typical",25,fnoi)+BGINC+(f"Vdd vdd 0 DC 3.3 AC 1\n{clk}Xbg vdd 0 vref ibp ibn icp1 icn2{ports} {sub}\n{LOADS}"
          f"Cvref vref 0 {cv}\n.nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36\n"
          f".noise v(vref) vdd dec 20 {f1} {f2}\n.control\nrun\nprint onoise_total\n.endc\n.end\n")
        r=run(f"{name}_{f1}_{f2}",deck)
        m=re.search(r'onoise_total\s*=\s*([-+\d.eE]+)',r.stdout+r.stderr)
        d[f"uVrms_{f1}_{f2}"]=round(float(m.group(1))*1e6,3) if m else None
    return d
bands=[(1,500),(10,500),(1,10000),(1,1000000)]
for name,sub,fnoi,cv in [("bgnoise_donly_f0","bg061_donly",0,"47p"),("bgnoise_donly_f1","bg061_donly",1,"47p"),
                          ("bgnoise_chopA_f0","bg061_chop",0,"47p"),("bgnoise_chopA_f1","bg061_chop",1,"47p"),
                          ("bgnoise_donly_f0_nocv","bg061_donly",0,"0.001p")]:
    res[name]=bg_noise(name,sub,fnoi,cv,bands); print(name,res[name],flush=True)
json.dump(res,open(M/"results063b.json","w"),indent=1)
print("RUN063B_DONE")
