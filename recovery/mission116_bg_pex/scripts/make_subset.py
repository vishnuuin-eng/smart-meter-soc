#!/usr/bin/env python3
"""Convert LVS augmented netlist (M/Q/R) to ngspice X form.
Widths split into <=18u fingers (model bin); PNP NE replicated."""
import os,re,math
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out=[]
for line in open(os.path.join(ROOT,'src/bg115_schem_augmented.spice')):
    s=line.strip()
    if s.startswith('M'):
        m=re.match(r'M(\S+) (\S+) (\S+) (\S+) (\S+) (\S+) w=([\d.]+)u l=([\d.]+)u',s)
        name,d,g,so,b,model,w,l=m.groups(); w=float(w)
        n=max(1,math.ceil(w/18))
        out.append(f"X{name} {d} {g} {so} {b} {model} w={w/n}u l={l}u m={n} par={n}")
    elif s.startswith('Q'):
        p=s.split(); ne=int(re.search(r'NE=(\d+)',s).group(1))
        for i in range(ne):
            out.append(f"X{p[0][1:]}_{i} {' '.join(p[1:5])}")
    elif s.startswith('R'):
        p=s.split(); L=p[6].split('=')[1].lower(); W=p[7].split('=')[1].lower()
        out.append(f"X{p[0][1:]} {p[1]} {p[2]} {p[3]} {p[5]} r_length={L} r_width={W}")
    else: out.append(s)
open(os.path.join(ROOT,'src/bg115_subset_ngspice.spice'),'w').write('\n'.join(out)+'\n')
print('wrote subset',len(out),'lines')
