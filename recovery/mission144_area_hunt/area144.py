#!/usr/bin/env python3
"""Mission144 area hunt arithmetic. All inputs measured from files:
M137 floorplan, M138/M143 PnR (cell 1.271580mm2, free 2.274085mm2,
GPL density 0.560), LEF sizes SRAM/eFuse, synth stat."""
import json
CELL=1_271_580; FREE=2_274_085
def dens(free_add=0, cell_cut=0):
    return round((CELL-cell_cut)/(FREE+free_add),4)
levers=[
 # name, free_add um2, cell_cut um2, risk, effort
 ("analog obstruction split (above-stack+above-channels voids)",393*190+1037*80,0,"med: digital near CLK/stack, guard/substrate owed","low: config only"),
 ("A137 envelope (BG centre) vs B137",50.0*810,0,"med: LDO far from AFE +1.02mm trunk, CLK far-east","low: floorplan"),
 ("BG wide-short 1050x680 (env 2515x714)",2346.1*810-2515*713.6,0,"high: BG redraw, matching/PEX requal","high"),
 ("SRAM row gap 40->24",1867.8*16,0,"med: pin escape + PDN M5 channel strap redo","med"),
 ("SRAM col gaps 12->4",5*8*1071.62,0,"high: PDN channel straps centred in 12um, DRT ch=0 viol","med"),
 ("eFuse 128x8->32x8 reserve",464.46*365.825-222.73*365.825,0,"high: 256b only, 2 hash slots+rollback do not fit","low config, owner/security gate"),
 ("core inset reclaim E+N 30um",30*2540*2-900,0,"high: DRT-0218 guide disconnects, manual PDN ring coords break","med-high"),
 ("core inset reclaim full perimeter 30um",2600*2600-2540*2540,0,"high: as above + analog/sense pad edge","high"),
 ("repair buffers fanout20->40 (est cell cut)",0,25_000,"low-med: ss slew/hold recheck owed","low: config"),
 ("logic synth cut 5% of 0.989mm2 synth",0,49_450,"med: RTL/synth rework, PPA trade","med-high"),
 ("logic synth cut 10%",0,98_900,"med-high","high"),
]
out=dict(cell_um2=CELL,free_um2=FREE,density_now=dens(),
 need_free_for_0p50=round(CELL/0.50-FREE),need_free_for_0p45=round(CELL/0.45-FREE),
 levers=[dict(name=n,free_add_um2=round(f),cell_cut_um2=c,
   density_after=dens(f,c),risk=r,effort=e) for n,f,c,r,e in levers])
# combos
out['combos']={
 "split+fanout":dens(157_630,25_000),
 "split+fanout+A137":dens(157_630+40_500,25_000),
 "split+fanout+A137+SRAMrow":dens(157_630+40_500+29_885,25_000),
 "split+fanout+coreEN":dens(157_630+151_500,25_000),
 "split+fanout+BGwide":dens(157_630+105_000,25_000),
}
print(json.dumps(out,indent=1))
json.dump(out,open('area144.json','w'),indent=1)
