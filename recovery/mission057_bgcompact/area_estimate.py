#!/usr/bin/env python3
"""Analytic area estimate, same model for casc22 baseline and bgcompact.
MOS footprint=(Wtot+4)*(L+2.6)*1.35 (S/D contacts, well, routing)
Resistor footprint=L*(W+2)*1.15 (serpentine pitch W+2, ends)
PNP cell: 10x10->18x18, 5x5->12x12. MIM cap plate=C/2fF/um2 (stacked
over core, counted separately, not added to footprint).
Estimate only - not layout. Drawn MOS core GDS is generator-inflated
(stitch channels), see checkpoint."""
import re,json
def mos_area(w,l,m): return (w*m+4)*(l+2.6)*1.35
def parse_mos(text):
    tot=0; gate=0; n=0
    for line in text.splitlines():
        if line.startswith('*'): continue
        mm=re.search(r'\b[pn]fet_03v3 w=([\d.]+)u l=([\d.]+)u m=(\d+)',line)
        if mm:
            w,l,m=float(mm.group(1)),float(mm.group(2)),int(mm.group(3))
            tot+=mos_area(w,l,m); gate+=w*l*m; n+=1
    return tot,gate,n
def res_area(length,width): return length*(width+2)*1.15

# bgcompact
bg=open('bgcompact.spice').read()
mos,gate,n=parse_mos(bg)
res=res_area(57,2)+res_area(581,2)+res_area(280,1)  # R1 R2 seed2
trim_switch=6*mos_area(10,0.5,1)  # 6 trim switches est, not in spice
pnp=10*144
caps_plate=70*50+50*30+25*5  # Cvref7p Cpg3p Cst0.25p MIM plates
foot=(mos+res+trim_switch+pnp)*1.20
print(f"bgcompact MOSfoot={mos:.0f} gate={gate:.0f} dev={n} res={res:.0f} trimsw={trim_switch:.0f} pnp={pnp} capplate={caps_plate}")
print(f"bgcompact footprint(+20% guard/route, caps stacked)={foot:.0f} um2")

# casc22 baseline: extract subckts from variants052 + ota_big_hdrm + bias_gen_lp2
var=open('/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission052_iter/src/variants052.spice').read()
def subckt(name,text):
    m=re.search(rf'\.subckt {name}\b(.*?)\n\.ends',text,re.S); return m.group(1) if m else ''
base=subckt('bandgap_casc22',var)+subckt('ota_big_hdrm',var)+subckt('bias_gen_lp2',var)
mos2,gate2,n2=parse_mos(base)
# resistors: XRpb2864/4 XRnb3264/4 XRpcb2864/4 R1 114/4 R2 1072/4 XRseed40000/4 XRseed2 2720/4, Rnb888k ideal -> as ppolyf_u_1k W4 L3552
res2=sum(res_area(l,4) for l in (2864,3264,2864,114,1072,40000,2720,3552))
pnp2=10*324
caps2=47e3/2+50e3/2  # Cvref47p + Cpg50p as MIM2f plate (task numbers)
foot2=(mos2+res2+pnp2)*1.20
print(f"casc22 MOSfoot={mos2:.0f} gate={gate2:.0f} dev={n2} res={res2:.0f} pnp={pnp2} capplate47+50p={caps2:.0f}")
print(f"casc22 footprint(+20%, caps stacked)={foot2:.0f} um2")
print(f"ratio footprint {foot/foot2:.3f}  MOS {mos/mos2:.3f} res {res/res2:.4f}")
json.dump(dict(bgcompact=dict(mos=mos,gate=gate,res=res,trim_switch=trim_switch,pnp=pnp,cap_plate=caps_plate,footprint=foot),
               casc22=dict(mos=mos2,gate=gate2,res=res2,pnp=pnp2,cap_plate=caps2,footprint=foot2)),
          open('results/area.json','w'),indent=1)
