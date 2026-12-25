#!/usr/bin/env python3
"""Block floorplan drawing (estimate, signal-flow): MOS mirror/servo
north, PNP common-centroid centre, resistor serpentines south,
MIM caps stacked over resistors (hatched overlay)."""
blocks=[
 ("PMOS cascode mirrors\n+ outputs",5,5,150,42,"#cfe3ff"),
 ("Servo FC (in W160L4)\n+ startup detector",160,5,85,42,"#ffe3cf"),
 ("NMOS sinks + nb/vbc\nbias stacks",5,52,90,34,"#d9f2d9"),
 ("PNP 5x5 x10\nQ2x8 CC, Q1/Q3",100,52,55,34,"#f2d9f2"),
 ("R1 57/2 + R2 581/2 + trim\nppolyf_u serpentine",160,52,85,34,"#fff3b0"),
 ("seed2 280/1 ppolyf_u_3k",5,91,70,16,"#fff3b0"),
 ("MIM Cvref7p+Cpg3p stacked over R/MOS (plate 5000um2)",80,91,165,16,"#e0e0e0"),
]
W,H,sc=250,112,3
p=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*sc}" height="{H*sc+24}">',
   '<rect width="100%" height="100%" fill="white"/>',
   '<text x="4" y="16" font-family="monospace" font-size="13">mission057 bgcompact floorplan estimate ~250x112um=28k um2 incl routing (analytic 22.4k)</text>']
for name,x,y,w,h,c in blocks:
    p.append(f'<rect x="{x*sc}" y="{20+y*sc}" width="{w*sc}" height="{h*sc}" fill="{c}" stroke="black"/>')
    for i,line in enumerate(name.split("\n")):
        p.append(f'<text x="{x*sc+4}" y="{20+y*sc+14+i*12}" font-family="monospace" font-size="10">{line}</text>')
p.append("</svg>")
open("floorplan_bgcompact.svg","w").write("\n".join(p))
print("floorplan_bgcompact.svg")
