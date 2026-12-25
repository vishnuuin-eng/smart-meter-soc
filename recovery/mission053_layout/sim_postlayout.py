#!/usr/bin/env python3
"""Post-layout AC/DC subset: schematic devices sized as layout unit fingers
(W=4u x fingers/side) + lumped cap-PEX estimates on key nodes.
NOT a full post-layout extraction sim (no RC PEX); labelled as subset."""
import subprocess, os, re, json
OUT=os.path.dirname(os.path.abspath(__file__))
PDK=os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
NG=os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
HDR=f"""* mission053 post-layout subset
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice typical
"""
OTA=HDR+"""
Vdd vdd 0 3.3
Vbp vb_p 0 2.1
Vbcp vbc_p 0 1.7
Vbn vb_n 0 0.72
Vbcn vbc_n 0 1.4
Vbt vb_tail 0 0.72
Vaux aux_gh 0 0.62
Vinp in_p 0 1.65 ac 0.5
Vinn in_n 0 1.65 ac -0.5
* pmir 4/side W16 L0.6 ; pcas 8/side W32 ; in 5/side W20 L1.0
Xpm1 pc_sl vb_p vdd vdd pfet_03v3 w=16u l=0.6u
Xpm2 pc_sr vb_p vdd vdd pfet_03v3 w=16u l=0.6u
Xpc1 out vbc_p pc_sl vdd pfet_03v3 w=32u l=0.6u
Xpc2 out_d vbc_p pc_sr vdd pfet_03v3 w=32u l=0.6u
Xin1 fold_l in_p tail_n 0 nfet_03v3 w=20u l=1.0u
Xin2 fold_r in_n tail_n 0 nfet_03v3 w=20u l=1.0u
Xf1 fold_l vb_n 0 0 nfet_03v3 w=16u l=0.8u
Xf2 fold_r vb_n 0 0 nfet_03v3 w=16u l=0.8u
Xnc1 out vbc_n fold_l 0 nfet_03v3 w=12u l=0.6u
Xnc2 out_d vbc_n fold_r 0 nfet_03v3 w=12u l=0.6u
Xaux1 fold_l aux_gh 0 0 nfet_03v3 w=8u l=0.8u
Xaux2 fold_r aux_gh 0 0 nfet_03v3 w=8u l=0.8u
Xtail tail_n vb_tail 0 0 nfet_03v3 w=24u l=0.8u
* lumped cap-PEX estimates (from verify cap_pex, allocated) + CL 3pF (mission033)
Cout out 0 3.04p
Coutd out_d 0 0.04p
Cfl fold_l 0 25f
Cfr fold_r 0 25f
Cpc pc_sl 0 15f
.op
.ac dec 20 10 100Meg
.control
run
print v(out) v(out_d) v(fold_l) v(tail_n) i(Vdd)
meas ac gain_db max vdb(out) from=10 to=100Meg
meas ac ugb when vdb(out)=0 from=10 to=100Meg
echo AC_DONE
.endc
.end
"""
COMP=HDR+"""
Vdd vdd 0 3.3
Vbc vb_cmp 0 2.4
Vbt vb_tail 0 0.72
Vinp in_p 0 1.66
Vinn in_n 0 1.64
Xp1 cmp_l vb_cmp vdd vdd pfet_03v3 w=16u l=0.6u
Xp2 cmp_r vb_cmp vdd vdd pfet_03v3 w=16u l=0.6u
Xin1 cmp_l in_p tail_c 0 nfet_03v3 w=16u l=1.0u
Xin2 cmp_r in_n tail_c 0 nfet_03v3 w=16u l=1.0u
Xlp1 cmp_l cmp_r vdd vdd pfet_03v3 w=16u l=0.5u
Xlp2 cmp_r cmp_l vdd vdd pfet_03v3 w=16u l=0.5u
Xln1 cmp_l cmp_r 0 0 nfet_03v3 w=16u l=0.5u
Xln2 cmp_r cmp_l 0 0 nfet_03v3 w=16u l=0.5u
Xtail tail_c vb_tail 0 0 nfet_03v3 w=16u l=0.8u
Cl cmp_l 0 30f
Cr cmp_r 0 30f
.op
.control
run
print v(cmp_l) v(cmp_r) i(Vdd)
.endc
.end
"""
BIAS=HDR+"""
Vdd vdd 0 3.3
Vbc vbc_bias 0 1.4
* diode-connected ref branch via resistor, cascode outputs loaded 1.65V
Xref ib_ref ib_ref vdd vdd pfet_03v3 w=16u l=1.0u
Xrc ib_ref_c vbc_bias ib_ref vdd pfet_03v3 w=16u l=0.6u
Rref ib_ref_c 0 5k
X1 ib1 ib_ref vdd vdd pfet_03v3 w=16u l=1.0u
X1c ib1_c vbc_bias ib1 vdd pfet_03v3 w=16u l=0.6u
V1 ib1_c 0 1.65
X2 ib2 ib_ref vdd vdd pfet_03v3 w=32u l=1.0u
X2c ib2_c vbc_bias ib2 vdd pfet_03v3 w=32u l=0.6u
V2 ib2_c 0 1.65
X4 ib4 ib_ref vdd vdd pfet_03v3 w=64u l=1.0u
X4c ib4_c vbc_bias ib4 vdd pfet_03v3 w=64u l=0.6u
V4 ib4_c 0 1.65
Cref ib_ref 0 20f
.op
.control
run
print v(ib_ref) i(V1) i(V2) i(V4) i(Vdd)
.endc
.end
"""
BG=HDR+"""
Vdd vdd 0 3.3
Vbcp vbc_bg 0 1.5
Vbcn vbc_bgn 0 1.0
* casc22 mirror pair, diode ref + output loaded; BJT/resistor core NOT in layout slice
Xpm1 bg_pc_l vb_bg vdd vdd pfet_03v3 w=44u l=1.0u
Xpm2 bg_pc_r vb_bg vdd vdd pfet_03v3 w=44u l=1.0u
Xpc1 bg_out vbc_bg bg_pc_l vdd pfet_03v3 w=44u l=0.6u
Xpc2 bg_d vbc_bg bg_pc_r vdd pfet_03v3 w=44u l=0.6u
Xnm1 bg_nc_l vb_bgn 0 0 nfet_03v3 w=44u l=1.0u
Xnm2 bg_nc_r vb_bgn 0 0 nfet_03v3 w=44u l=1.0u
Xnc1 bg_out vbc_bgn bg_nc_l 0 nfet_03v3 w=44u l=0.6u
Xnc2 bg_d vbc_bgn bg_nc_r 0 nfet_03v3 w=44u l=0.6u
* self-bias diode ties for DC subset only
Vbg vb_bg 0 2.0
Vbgn vb_bgn 0 0.75
Rload bg_out 0 10k
Vd bg_d 0 1.65
Cbg bg_out 0 40f
.op
.control
run
print v(bg_out) v(bg_pc_l) v(bg_nc_l) i(Vdd) i(Vd)
.endc
.end
"""
res={}
for name,deck in [("ota_ac_dc",OTA),("comparator_dc",COMP),("biasgen_dc",BIAS),("bandgap_dc",BG)]:
    p=os.path.join(OUT,name+".sp"); open(p,"w").write(deck)
    r=subprocess.run([NG,"-b",p],capture_output=True,text=True,timeout=180,cwd=PDK)
    open(os.path.join(OUT,name+".log"),"w").write(r.stdout+r.stderr)
    keep=[ln.strip() for ln in (r.stdout+r.stderr).splitlines()
          if re.search(r"v\(|i\(|gain_db|ugb|error|Error",ln) and "=" in ln or "gain_db" in ln or "ugb" in ln]
    res[name]=dict(returncode=r.returncode,lines=keep[:20])
    print(name,"rc",r.returncode); [print(" ",k) for k in keep[:12]]
json.dump(res,open(os.path.join(OUT,"sim_results.json"),"w"),indent=1)
