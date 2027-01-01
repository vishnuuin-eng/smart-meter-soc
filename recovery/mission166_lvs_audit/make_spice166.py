#!/usr/bin/env python3
"""Align schematic subckt pins to extracted166 pin sets: over-pinned
internal nodes (BG core/DAC, LDO gc/gp/..., PGA chn/chp, COMP nb)
become internal; PGA nb_cascn added (layout ties it to NB_CASCN).
No device/net renamed. Top ports unchanged 136."""
import os
HERE=os.path.dirname(os.path.abspath(__file__))
def parse(path):
    lines=[]
    for raw in open(path):
        s=raw.rstrip("\n")
        if s.startswith("+") and lines: lines[-1]+=" "+s[1:].strip()
        else: lines.append(s)
    cells={}; order=[]; cur=None
    for s in lines:
        t=s.strip()
        if not t or t.startswith("*"): continue
        toks=t.replace("\\$","$").split()
        if toks[0].lower()==".subckt": cur=toks[1]; cells[cur]={"pins":toks[2:],"devs":[]}; order.append(cur)
        elif toks[0].lower()==".ends": cur=None
        elif cur: cells[cur]["devs"].append(toks)
    return cells,order
sch,order=parse(f"{HERE}/../mission165_channel_spacing/analog165_augmented.spice")
ext,_=parse(f"{HERE}/extracted166.cir")
# new pin list per cell = extracted pins (lowercase), except top
newpins={}
for name in order:
    if name=="ANALOG165": newpins[name]=sch[name]["pins"]; continue
    ep=[p.lower() for p in ext[name]["pins"]]
    # keep schematic pin spelling where present
    spell={p.lower():p for p in sch[name]["pins"]}
    newpins[name]=[spell.get(p,p) for p in ep]
    print(name,"pins",len(sch[name]["pins"]),"->",len(ep),
          "internalised",[p for p in sch[name]["pins"] if p.lower() not in ep],
          "added",[p for p in ep if p not in spell])
out=["* Mission166: 165 schematic, subckt pins aligned to extracted166 (internalised over-pinned nodes, PGA nb_cascn added), top diodes retained"]
for name in order:
    top = name=="ANALOG165"
    outname="ANALOG166" if top else name
    out.append(f".subckt {outname} "+" ".join(newpins[name]))
    for d in sch[name]["devs"]:
        if d[0].startswith("X"):
            cell=d[-1]; nets=d[1:-1]
            old=dict(zip([p.lower() for p in sch[cell]["pins"]],nets))
            # added pins: PGA nb_cascn -> NB_CASCN (top only)
            newnets=[]
            for p in newpins[cell]:
                if p.lower() in old: newnets.append(old[p.lower()])
                elif cell=="PGA150" and p.lower()=="nb_cascn": newnets.append("NB_CASCN")
                else: raise SystemExit(f"no net for {cell}.{p}")
            out.append(" ".join([d[0]]+newnets+[cell]))
        else:
            out.append(" ".join(d))
    out.append(f".ends {outname}")
open(f"{HERE}/analog166_augmented.spice","w").write("\n".join(out)+"\n")
print("wrote analog166_augmented.spice")
