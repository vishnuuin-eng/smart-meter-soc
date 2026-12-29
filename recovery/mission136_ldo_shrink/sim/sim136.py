#!/usr/bin/env python3
"""Mission136 LDO 3k-resistor sim: anchor ldo108 (Mission108 candidate
cc6p/rz100k) vs ldo136 (divider/attenuator/mega ppolyf_u_3k real PDK
model, Rz/Rgc/Rg/Rsense ideal as anchor). tt27/ss105/ff-40, v3.3, il5m.
PSRRmin 100Hz-10MHz as Mission108."""
import json, math, pathlib, re, subprocess
HERE=pathlib.Path(__file__).resolve().parent
REC=HERE.parent.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
src=(REC/"mission108_ldo_psrr/src/ldo108.spice").read_text()
cand=src.replace("ldo108","ldo136")
cand=cand.replace("Rgpd gpre vss {rgpd}",
  "Xrgpd gpre vss vss ppolyf_u_3k r_length=1100u r_width=1u")
cand=cand.replace("RdivA1 vpre na 700k","XdivA1 vpre na vss ppolyf_u_3k r_length=233.31u r_width=1u")
cand=cand.replace("RdivA2 na vss 500k","XdivA2 na vss vss ppolyf_u_3k r_length=166.67u r_width=1u")
cand=cand.replace("RdivB1 vsw nb 684k","XdivB1 vsw nb vss ppolyf_u_3k r_length=227.99u r_width=1u")
cand=cand.replace("RdivB2 nb vss 516k","XdivB2 nb vss vss ppolyf_u_3k r_length=171.99u r_width=1u")
cand=cand.replace("Rcpu body cout2 3.3meg",
  "Xrcpu body cout2 vss ppolyf_u_3k r_length=1100u r_width=1u")
cand=re.sub(r"(Xdiv\d+ \S+ \S+ vss) ppolyf_u r_length=\{divl\} r_width=\{divw\} mis_r=\{md\d+\}",
            r"\1 ppolyf_u_3k r_length={divl} r_width={divw}",cand)
assert "ppolyf_u_3k" in cand and "RdivA1" not in cand
(HERE/"ldo136.spice").write_text(cand)
CONDS={"tt27":("typical",27),"ss105":("ss",105),"ffm40":("ff",-40)}
def deck(name,cond,variant):
    lib,temp=CONDS[cond]
    sub="ldo108" if variant=="anchor" else "ldo136"
    inc=(REC/"mission108_ldo_psrr/src/ldo108.spice") if variant=="anchor" else (HERE/"ldo136.spice")
    divl="0.000135229" if variant=="anchor" else "15.78e-06"
    return f"""{name}
.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice
.param fnoicor=0
.param sw_stat_mismatch=0
.param sw_stat_global=0
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {lib}
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_{lib}
.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6
.include {REC}/mission049_adc_bias/blocks049.spice
.include {REC}/mission051_iter/blocks051.spice
.include {REC}/mission054_iter/blocks054.spice
.include {inc}
Vdd vdd 0 DC 3.3 AC 1
Rpre vdd vsw 5
Cpre vpre 0 1e-07
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=2
Vref vref 0 DC 1.216 AC 0
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn vdd vsw vpre fb fbx ns gc gpre {sub} cc=6e-12 rz=100000 cff=1e-11 cfb=6e-12 cfo=1e-14 rg=1000 ibuf=0.0002 bufm=32 passm=200 prem=100 cgpre=5e-12 rgpd=3.3e+06 revm=8 revl=5e-07 cmpa=1 cmpb=1 pullm=32 divl={divl} tailm=2 cmpw=2e-06 cmpl=2e-06 loadm=1 invpm=1 invpl=2e-06 invnm=1 invnl=2e-06 pdm=1 pdw=1e-06 pdl=5e-06 pdnbm=0.0001 pdbm=0.0001 pddm=0.0001 pdgrm=0.0001 pdgcm=0.0001 hysm=0.0001 alnm=0.0001
Rfb fb fbx 0.01
Iload out 0 0.005
Cout oc 0 1.5e-07
Resr out oc 0.05
Rbleed out 0 24930
Dclamp 0 out dmod
.model dmod d(is=1e-14)
.nodeset v(out)=2.493 v(vpre)=3.3 v(vsw)=3.3 v(gpre)=0 v(fb)=1.216 v(fbx)=1.216
.control
op
print v(out) i(vdd) v(vpre) v(gpre) v(xldo.na) v(xldo.nb) v(fb)
ac dec 20 10 100meg
set filetype=ascii
wrdata {HERE}/{name}.csv vm(out)
.endc
.end
"""
res=[]
for variant in ("anchor","cand136"):
    for cond in CONDS:
        name=f"{variant}_{cond}"
        dp=HERE/f"{name}.spice"; dp.write_text(deck(name,cond,variant))
        r=subprocess.run([NG,"-b",str(dp)],capture_output=True,text=True,timeout=300)
        (HERE/f"{name}.log").write_text(r.stdout+r.stderr)
        rec=dict(name=name,rc=r.returncode)
        for key,pat in [("vout_V",r"v\(out\)\s*=\s*([-\d.eE+]+)"),
                        ("idd_A",r"i\(vdd\)\s*=\s*([-\d.eE+]+)"),
                        ("vpre_V",r"v\(vpre\)\s*=\s*([-\d.eE+]+)"),
                        ("gpre_V",r"v\(gpre\)\s*=\s*([-\d.eE+]+)"),
                        ("na_V",r"v\(xldo\.na\)\s*=\s*([-\d.eE+]+)"),
                        ("nb_V",r"v\(xldo\.nb\)\s*=\s*([-\d.eE+]+)"),
                        ("fb_V",r"v\(fb\)\s*=\s*([-\d.eE+]+)")]:
            m=re.search(pat,r.stdout); rec[key]=float(m.group(1)) if m else None
        if rec["vout_V"] and rec["idd_A"]:
            rec["iq_uA"]=round((-rec["idd_A"]-0.005-rec["vout_V"]/24930)*1e6,1)
        rows=[]
        csv=HERE/f"{name}.csv"
        if csv.exists():
            for ln in csv.read_text().splitlines():
                q=ln.split()
                try: rows.append([float(x) for x in q])
                except ValueError: pass
        pts=[(row[0],-20*math.log10(max(row[1],1e-12))) for row in rows if len(row)>=2 and row[0]>0]
        band=[q for q in pts if 100<=q[0]<=1e7]
        if band:
            mn=min(band,key=lambda x:x[1])
            rec.update(psrr_min_dB=round(mn[1],2),f_min_Hz=round(mn[0]),
              psrr_819k_dB=round(min(pts,key=lambda x:abs(math.log10(x[0]/819200)))[1],2),
              psrr_100k_dB=round(min(pts,key=lambda x:abs(math.log10(x[0]/1e5)))[1],2))
        print(rec,flush=True); res.append(rec)
(HERE/"results136.json").write_text(json.dumps(res,indent=1))
