#!/usr/bin/env python3
"""Mission006 slice C: reference-reuse bounded experiment + layout offline analysis.
Sim: smart-meter bandgap (adc/bandgap.spice, unmodified) with two added PMOS
outputs tapped from its internal pg mirror gate (m=16, unit W10/L2 = Icore~6u)
feeding exact mission005 W40/L1.5 cascode 1:4 (Iref->TOP, Igen->VB diode).
Power-up tran (plain .op = degenerate zero state), Vout stepped 1.4/1.65/1.9
after settle for Rout secant. 12 decks. Plus ppoly resistor corner decks (9).
Layout: offline geometry/moment/routing analysis of mission004 single-row seq
and mission005 two-row model rects + R-PEX resistor stats. No layout redraw.
"""
import json, math, os, re, statistics, subprocess, pathlib
HERE = pathlib.Path(__file__).resolve().parent
METER = HERE.parents[2]  # recovery/mission006/ref_layout -> meter
ADC = METER / "adc"
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
MOS = {"tt":"typical","ss":"ss","ff":"ff"}
BJT = {"tt":"bjt_typical","ss":"bjt_ss","ff":"bjt_ff"}
RES = {"tt":"res_typical","ss":"res_ss","ff":"res_ff"}
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
if not os.path.exists(NG): NG = "ngspice"

def parse_raw(path):
    txt = open(path).read()
    head, vals = txt.split("Values:",1)
    nvars = int(re.search(r"No\. Variables:\s*(\d+)", head).group(1))
    names = []
    inv = False
    for line in head.splitlines():
        if line.startswith("Variables:"): inv=True; continue
        if inv:
            m = re.match(r"\s*\d+\s+(\S+)", line)
            if m: names.append(m.group(1))
    toks=[]
    for t in vals.split():
        for p in t.split(","):
            try: toks.append(float(p))
            except ValueError: pass
    rows=[]
    per = 1+nvars
    for k in range(0, len(toks)-per+1, per):
        rows.append(toks[k:k+per])  # index, time?, vars... ngspice: idx, v0.. ; v0=time
    return names, rows

def run_deck(name, body):
    p = HERE/"decks"/name
    p.write_text(body)
    r = subprocess.run([NG,"-b",str(p)], capture_output=True, text=True, timeout=600, cwd=HERE)
    (HERE/"logs"/(name+".log")).write_text(r.stdout+r.stderr)
    return r.stdout+r.stderr

def bg_deck(corner,temp,vdd,m):
    return f"""m006c bg_reuse {corner} T{temp} V{vdd} m{m}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {MOS[corner]}
.lib {PDK}/sm141064.ngspice {BJT[corner]}
.lib {PDK}/sm141064.ngspice {RES[corner]}
.options temp={temp} numdgt=10 abstol=1e-13
.include {ADC}/bias_gen.spice
.include {ADC}/bias_gen_lp.spice
.include {ADC}/ota_fc_v3.spice
.include {ADC}/bandgap.spice
Vdd vdd 0 PULSE(0 {vdd} 1u 20u 20u 3m 6m)
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
* added reuse outputs: PMOS mirror units off bandgap pg gate
Xmpref tref xbg.pg vdd vdd pfet_03v3 w=10u l=2u m={m} par={m}
Xmpgen tgen xbg.pg vdd vdd pfet_03v3 w=10u l=2u m={m} par={m}
Vsref tref top 0
Vsgen tgen vb 0
* exact mission005 W40/L1.5 cascode 1:4
Xgen vb vb 0 0 nfet_03v3 w=10u l=1.5u m=1 par=1
Xcref top vb midr 0 nfet_03v3 w=10u l=1.5u m=4 par=4
Xbref midr top 0 0 nfet_03v3 w=10u l=1.5u m=4 par=4
Xcout out vb mido 0 nfet_03v3 w=10u l=1.5u m=16 par=16
Xbout mido top 0 0 nfet_03v3 w=10u l=1.5u m=16 par=16
Vout out 0 PWL(0 1.4 100u 1.4 102u 1.65 160u 1.65 162u 1.9 240u 1.9)
.tran 0.5u 240u
.control
run
set filetype=ascii
write {HERE}/logs/bg_{corner}_{temp}_{vdd}_m{m}.raw v(vref) v(top) v(vb) v(midr) v(mido) i(vsref) i(vsgen) i(vout) i(vdd) i(vsibp) i(vsibn)
.endc
.end
"""

def sample(names,rows,t):
    # rows: [idx, time, var1...] names[0]=time
    best=min(rows,key=lambda r:abs(r[1]-t))
    return {names[i]:best[i+1] for i in range(len(names))}

def bg_sims():
    cases=[]
    for c in ["tt","ss","ff"]:
        for temp in [-40,27,125]: cases.append((c,temp,3.3,16))
    cases += [("tt",27,3.0,16),("tt",27,3.6,16),("tt",27,3.3,17)]
    out=[]
    for c,temp,vdd,m in cases:
        name=f"bg_{c}_{temp}_{vdd}_m{m}.spice"
        log=run_deck(name,bg_deck(c,temp,vdd,m))
        raw=HERE/f"logs/bg_{c}_{temp}_{vdd}_m{m}.raw"
        if not raw.exists():
            out.append(dict(corner=c,temp=temp,vdd=vdd,m=m,error=log[-500:])); continue
        names,rows=parse_raw(raw)
        s14=sample(names,rows,95e-6); s165=sample(names,rows,155e-6); s19=sample(names,rows,235e-6)
        # currents: vsref flows tref->top (+ = into mirror ref); vout flows out->gnd? Vout source into out node is -i(vout)
        def cur(s,k): return s[k]*1e6
        iout165=-cur(s165,"i(vout)"); iout14=-cur(s14,"i(vout)"); iout19=-cur(s19,"i(vout)")
        rout = 0.5/((iout19-iout14)*1e-6)/1000 if iout19!=iout14 else None  # kohm secant +-250mV
        rec=dict(corner=c,temp_C=temp,vdd=vdd,m=m,
            vref_V=round(s165["v(vref)"],4), vtop_V=round(s165["v(top)"],4), vb_V=round(s165["v(vb)"],4),
            vmidr_V=round(s165["v(midr)"],4), vmido_V=round(s165["v(mido)"],4),
            iref_uA=round(cur(s165,"i(vsref)"),2), igen_uA=round(cur(s165,"i(vsgen)"),2),
            iout_uA=round(iout165,2), iout_err_pct_vs400=round((iout165/400-1)*100,2),
            ratio_err_pct=round((iout165/(4*cur(s165,"i(vsref)"))-1)*100,3),
            rout_secant_kohm=round(rout,1) if rout else None,
            ibp_uA=round(abs(cur(s165,"i(vsibp)")),2), ibn_uA=round(abs(cur(s165,"i(vsibn)")),2),
            idd_total_mA=round(abs(cur(s165,"i(vdd)"))/1000,3))
        out.append(rec); print(rec)
    return out

def res_sims():
    out=[]
    for c in ["tt","ss","ff"]:
        for temp in [-40,27,125]:
            body=f"""m006c res {c} T{temp}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice typical
.lib {PDK}/sm141064.ngspice {RES[c]}
.options temp={temp} numdgt=10
V1 a 0 1.0
XR1 a 0 0 ppolyf_u r_length=114u r_width=4u
V2 b 0 1.0
XR2 b 0 0 ppolyf_u_1k r_length=1000u r_width=4u
V3 d 0 1.0
XR3 d 0 0 ppolyf_u_3k r_length=1000u r_width=4u
.control
op
print i(v1) i(v2) i(v3)
.endc
.end
"""
            log=run_deck(f"res_{c}_{temp}.spice",body)
            vals=re.findall(r"i\(v\d\)\s*=\s*([-\d.e+]+)",log)
            if len(vals)==3:
                r=[abs(1/float(v)) for v in vals]
                rec=dict(corner=c,temp_C=temp,ppolyf_u_114x4_ohm=round(r[0],1),
                         ppolyf_u_1k_1000x4_ohm=round(r[1],1),ppolyf_u_3k_1000x4_ohm=round(r[2],1))
            else:
                rec=dict(corner=c,temp_C=temp,error=log[-400:])
            out.append(rec); print(rec)
    return out

def moments(pts):
    n=len(pts); cx=sum(p[0] for p in pts)/n; cy=sum(p[1] for p in pts)/n
    vx=sum((p[0]-cx)**2 for p in pts)/n; vy=sum((p[1]-cy)**2 for p in pts)/n
    return dict(n=n,cx=round(cx,3),cy=round(cy,3),var_x_um2=round(vx,2),var_y_um2=round(vy,2),
                rms_x_um=round(math.sqrt(vx),2),rms_y_um=round(math.sqrt(vy),2),
                xmax_span_um=round(max(p[0] for p in pts)-min(p[0] for p in pts),2))

def layout_analysis():
    # two-row
    m2=json.load(open(METER/"recovery/mission005/physical/results/tworow/model_2row.json"))
    grid=m2["grid"]; pitch=m2["pitch_um"]
    pts2={}
    for r in range(2):
        for c in range(23):
            pts2.setdefault(grid[r][c],[]).append((c*pitch+1.7, 5.75 if r==0 else 26.25))
    # single-row seq
    m1=json.load(open(METER/"recovery/mission004/layout/results/model.json"))["nominal"]
    seq=m1["seq"]; pts1={}
    for i,k in enumerate(seq): pts1.setdefault(k,[]).append((i*5.0+1.7,5.75))
    # two-row rect routing stats
    nets={}
    for rect in m2["rects"]:
        dx=abs(rect["x1"]-rect["x0"]); dy=abs(rect["y1"]-rect["y0"])
        d=nets.setdefault(rect["net"],dict(rects=0,metal_len_um=0.0,metal_area_um2=0.0,vias=0,by_layer={}))
        d["rects"]+=1
        if rect["layer"].startswith("metal"):
            d["metal_len_um"]+=max(dx,dy); d["metal_area_um2"]+=dx*dy
        if rect["layer"] in ("m2c","m3c","via3"): d["vias"]+=1
        d["by_layer"][rect["layer"]]=d["by_layer"].get(rect["layer"],0)+1
    for d in nets.values():
        d["metal_len_um"]=round(d["metal_len_um"],1); d["metal_area_um2"]=round(d["metal_area_um2"],1)
    # stub lengths per kind/terminal (metal2 row0 / metal4 row1 stub rects only, tag endswith stub)
    stubs={}
    for rect in m2["rects"]:
        mt=re.match(r"u(\d+)_(\d+)_(d|g|s|guard)stub$",rect["tag"])
        if not mt: continue
        r,c,term=int(mt.group(1)),int(mt.group(2)),mt.group(3)
        kind=grid[r][c]; L=abs(rect["y1"]-rect["y0"])
        key=f"{kind}_{term}_row{r}"
        s=stubs.setdefault(key,dict(n=0,total_len_um=0.0,layer=rect["layer"],net=rect["net"]))
        s["n"]+=1; s["total_len_um"]+=L
    for s in stubs.values():
        s["mean_len_um"]=round(s["total_len_um"]/s["n"],2); s["total_len_um"]=round(s["total_len_um"],1)
    # R-PEX stats
    def rpex(path):
        rs=[]; cs=[]
        for line in open(path):
            if line.startswith("R"):
                t=line.split()
                try: rs.append(float(t[3]))
                except Exception: pass
            if line.startswith("C"):
                t=line.split()
                try: cs.append(float(t[3]))
                except Exception: pass
        rs_s=sorted(rs)
        return dict(n_R=len(rs),R_total_ohm=round(sum(rs),1),R_median_ohm=round(statistics.median(rs),2) if rs else None,
                    R_p90_ohm=round(rs_s[int(0.9*len(rs_s))],2) if rs else None,R_max_ohm=round(max(rs),1) if rs else None,
                    n_C=len(cs),C_total_fF=round(sum(cs)*1e15,1))
    # pitch alternatives offline geometry only
    pitch_alt=[]
    for p in [4.6,4.4,4.2,4.0]:
        w=22*p+5.0+2.0; h=32.9
        pitch_alt.append(dict(pitch_um=p,bbox_w_um=round(w,1),area_um2=round(w*h,0),
            area_vs_4p6_pct=round((w*h/(22*4.6+7)/h-1)*100,1),
            note="geometry only; DRC/LVS/PEX NOT_RUN at this pitch"))
    return dict(
        two_row=dict(area_um2=3559.8,bbox_um=[108.2,32.9],pitch_um=pitch,
            moments={k:moments(v) for k,v in sorted(pts2.items())},
            net_routing=nets,stub_lengths=stubs,
            rpex=rpex(METER/"recovery/mission005/physical/results/tworow/r_pex.spice")),
        single_row=dict(area_um2=4449,bbox_um=[227,19.6],pitch_um=5.0,seq_len=len(seq),
            moments={k:moments(v) for k,v in sorted(pts1.items())},
            rpex=rpex(METER/"recovery/mission005/physical/work/r_pex.spice")),
        pitch_alternatives_offline=pitch_alt)

if __name__=="__main__":
    res=dict(bg_reuse_m16_m17=bg_sims(), resistor_corners=res_sims(), layout=layout_analysis())
    json.dump(res,open(HERE/"sim_results.json","w"),indent=1)
    print(json.dumps(res["layout"],indent=1)[:6000])
