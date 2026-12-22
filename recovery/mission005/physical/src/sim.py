import json,os,re,subprocess,sys
# generic: sim(body_lines, name, workdir, br_name, cr_name)
LIB=os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice")
DES=os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice")
NG=os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
def deck(name,body,br,cr):
    return f"""* {name}
.include {DES}
.options numdgt=10 abstol=1e-13
.lib {LIB} typical
Vdd vdd 0 3.3
Iref vdd TOP 100u
Igen vdd VB 100u
Vout OUT 0 1.65
Vss VSS 0 0
{body}
.control
op
echo OP_VTOP $&v(TOP)
echo OP_VVB $&v(VB)
echo OP_VMIDR $&v(MIDR)
echo OP_VMIDO $&v(MIDO)
echo OP_IOUT $&i(Vout)
echo OP_VTH_BR $&@m.{br}.m0[vth]
echo OP_VTH_CR $&@m.{cr}.m0[vth]
dc Vout 1.4 1.9 0.025
wrdata {name}_dc.txt i(Vout)
.endc
.end
"""
def run(name,body,br,cr,work):
    p=os.path.join(work,name+".spice"); open(p,"w").write(deck(name,body,br,cr))
    r=subprocess.run([NG,"-b",p],cwd=work,capture_output=True,text=True,timeout=300)
    open(os.path.join(work,name+".log"),"w").write(r.stdout+r.stderr)
    g=lambda pat: float(re.search(pat+r"\s*=?\s*([-\d.eE+]+)",r.stdout).group(1)) if re.search(pat+r"\s*=?\s*([-\d.eE+]+)",r.stdout) else None
    pts={}
    for ln in open(os.path.join(work,name+"_dc.txt")):
        f=ln.split()
        if len(f)>=2: pts[round(float(f[0]),4)]=abs(float(f[1]))
    iout=abs(g("OP_IOUT"))
    return dict(iout_uA=round(iout*1e6,4),err_pct=round((iout/400e-6-1)*100,4),
      rout_deriv_kohm=round(0.05/(pts[1.675]-pts[1.625])/1e3,2),
      rout_secant_kohm=round(0.5/(pts[1.9]-pts[1.4])/1e3,2),
      vtop_V=g("OP_VTOP"),vvb_V=g("OP_VVB"),vmidr_V=g("OP_VMIDR"),vmido_V=g("OP_VMIDO"),
      vov_bottom_mV=round((g("OP_VTOP")-g("OP_VTH_BR"))*1e3,2) if g("OP_VTH_BR") else None)
NETS={"BR":("MIDR","TOP","VSS"),"BO":("MIDO","TOP","VSS"),"CR":("TOP","VB","MIDR"),"CO":("OUT","VB","MIDO"),"GEN":("VB","VB","VSS"),"D":("VSS","VSS","VSS")}
COUNTS={"BR":4,"BO":16,"CR":4,"CO":16,"GEN":1,"D":4}
def parse_pex(path):
    lines=[];kinds={};br=cr=None;caps=[];res=[]
    for line in open(path):
        s=line.strip()
        m=re.match(r"(X\S+) (\S+) (\S+) (\S+) (\S+) (nfet_03v3 .*)$",s)
        if m:
            name,src,g,d,b=m.groups()[:5]
            lines.append(f"{name} {d} {g} {src} {b} {m.group(6)}")
            # classify by approx: strip suffix .t/.n from nodes
            base=lambda n: n.split('.')[0]
            for k,(dn,gn,sn) in NETS.items():
                if (base(d),base(g),base(src))==(dn,gn,sn):
                    kinds[k]=kinds.get(k,0)+1
                    if k=="BR" and not br: br=name.lower()
                    if k=="CR" and not cr: cr=name.lower()
        elif s.startswith("C"):
            lines.append(s.replace(" **FLOATING","")); caps.append(s)
        elif s.startswith("R"):
            lines.append(s); res.append(s)
        elif "scale" in s: lines.append(s)
    return "\n".join(lines),kinds,br,cr,caps,res
if __name__=="__main__":
    W=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission005/physical/work")
    schem="\n".join(f"X{k}{i} {NETS[k][0]} {NETS[k][1]} {NETS[k][2]} VSS nfet_03v3 w=10u l=1.5u m=1 par=1" for k in NETS for i in range(1,COUNTS[k]+1))
    out={"schem":run("s1_schem",schem,"xbr1","xcr1",W)}
    for label,fn in [("cap","caponly_pex.spice"),("rpex","r_pex.spice")]:
        body,kinds,br,cr,caps,res=parse_pex(os.path.join(W,fn))
        rvals=[float(x.split()[3]) for x in res] if res else []
        out[label]=run("s1_"+label,body,br,cr,W)
        out[label].update(kinds=kinds,n_caps=len(caps),n_res=len(res),
            cap_total_fF=round(sum(float(c.split()[3].rstrip('f')) if c.split()[3].endswith('f') else float(c.split()[3])*1e15 for c in caps),3) if caps else 0,
            r_total_ohm=round(sum(rvals),3),r_max_ohm=max(rvals) if rvals else 0)
    print(json.dumps(out,indent=1)); json.dump(out,open(W+"/s1_sim.json","w"),indent=1)
