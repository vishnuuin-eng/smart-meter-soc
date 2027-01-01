#!/usr/bin/env python3
"""LVS residual audit: schematic vs extracted pin sets (case-insensitive),
top instance pin->net diff, unnamed $ nets, device model counts.
Usage: audit166.py <schematic.spice> <extracted.cir> <topcell>"""
import sys, collections, json, os
def parse(path):
    lines=[]
    for raw in open(path):
        s=raw.rstrip("\n")
        if s.startswith("+") and lines: lines[-1]+=" "+s[1:].strip()
        else: lines.append(s)
    cells={}; cur=None
    for s in lines:
        t=s.strip()
        if not t or t.startswith("*"): continue
        toks=t.replace("\\$","$").split()
        if toks[0].lower()==".subckt": cur=toks[1]; cells[cur]={"pins":toks[2:],"devs":[]}
        elif toks[0].lower()==".ends": cur=None
        elif cur: cells[cur]["devs"].append(toks)
    return cells
sch=parse(sys.argv[1]); ext=parse(sys.argv[2]); TOP=sys.argv[3]
out={"cells":{},"top_diffs":[],"dollar_nets":{}}
for name in sorted(set(sch)|set(ext)):
    if name not in sch or name not in ext:
        out["cells"][name]={"only":"sch" if name in sch else "ext"}; continue
    sp=[p.lower() for p in sch[name]['pins']]; ep=[p.lower() for p in ext[name]['pins']]
    def models(cell):
        c=collections.Counter()
        for d in cell['devs']:
            # model: last token that is not a param (no '=') and not a net for X
            if d[0][0].upper()=='X': c['X:'+d[-1]]+=1
            else:
                cand=[t for t in d[1:] if '=' not in t]
                c[d[0][0].upper()+':'+(cand[-1] if cand else '?')]+=1
        return dict(c)
    out["cells"][name]={"sch_pins":len(sp),"ext_pins":len(ep),
        "sch_only_pins":[p for p in sp if p not in ep],
        "ext_only_pins":[p for p in ep if p not in sp],
        "sch_models":models(sch[name]),"ext_models":models(ext[name])}
    print(f"{name}: pins sch{len(sp)} ext{len(ep)} sch-only{out['cells'][name]['sch_only_pins']} ext-only{out['cells'][name]['ext_only_pins']}")
sch_inst={}
for d in sch[TOP]['devs']:
    if d[0].startswith('X'):
        cell=d[-1]; sch_inst[d[0]]=(cell,dict(zip([p.lower() for p in sch[cell]['pins']],d[1:-1])))
used=set(); dollar=collections.defaultdict(list)
for d in ext[TOP]['devs']:
    if not d[0].startswith('X'): continue
    cell=d[-1]; emap=dict(zip([p.lower() for p in ext[cell]['pins']],d[1:-1]))
    best=None
    for sname,(scell,smap) in sch_inst.items():
        if scell!=cell or sname in used: continue
        agree=sum(1 for p in emap if p in smap and emap[p]==smap[p])
        if best is None or agree>best[0]: best=(agree,sname,smap)
    agree,sname,smap=best; used.add(sname)
    diffs={p:[smap.get(p),emap.get(p)] for p in sorted(set(emap)|set(smap)) if emap.get(p)!=smap.get(p)}
    out["top_diffs"].append({"ext":d[0],"cell":cell,"sch":sname,"agree":agree,"diffs":diffs})
    print(f"{d[0]} {cell} ~= {sname} agree{agree} diffs{diffs}")
    for p,n in emap.items():
        if n.startswith('$'): dollar[n].append(f"{sname}.{p}")
out["dollar_nets"]=dict(dollar)
print("unnamed top nets:",dict(dollar))
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"audit166.json"),"w"),indent=1)
