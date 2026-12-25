import re,sys,collections,json,os
def parse(path):
    t=open(path,errors='ignore').read()
    out={}
    # GRT final congestion table (last occurrence)
    rows=re.findall(r'^(Metal\d)\s+(\d+)\s+(\d+)\s+([\d.]+)%\s+\d+ /\s+\d+ /\s+(\d+)',t,re.M)
    out['grt']={r[0]:{'resource':int(r[1]),'demand':int(r[2]),'usage_pct':float(r[3]),'congestion':int(r[4])} for r in rows[-5:]}
    m=re.findall(r'Total wirelength: (\d+) um',t); out['grt_wl_um']=int(m[-1]) if m else None
    m=re.findall(r'Final number of vias: (\d+)',t); out['grt_vias']=int(m[-1]) if m else None
    # DRT iterations
    iters=[]
    for sec in re.split(r'Start (\d+)(?:st|nd|rd|th) optimization iteration',t)[1:]:
        pass
    parts=re.split(r'\[INFO DRT-0195\] Start (\d+)\w+ optimization iteration\.',t)
    for i in range(1,len(parts),2):
        body=parts[i+1]
        viol=re.search(r'Number of violations = (\d+)',body)
        table={}
        tm=re.search(r'Viol/Layer\s+(.+?)\n((?:.+\n)+?)\[INFO DRT-0267\]',body)
        if tm:
            layers=tm.group(1).split()
            for line in tm.group(2).strip().splitlines():
                toks=line.split(); nums=[int(x) for x in toks if x.isdigit()]
                name=' '.join(toks[:len(toks)-len(nums)])
                if len(nums)==len(layers): table[name]=dict(zip(layers,nums))
        wl=re.search(r'Total wire length = (\d+) um',body)
        layer_wl=dict(re.findall(r'Total wire length on LAYER (Metal\d) = (\d+) um',body))
        vias=re.search(r'Total number of vias = (\d+)',body)
        elapsed=re.search(r'cpu time = ([\d:]+), elapsed time = ([\d:]+)',body)
        iters.append({'iter':int(parts[i]),'violations':int(viol.group(1)) if viol else None,
          'viol_table':table,'wl_um':int(wl.group(1)) if wl else None,
          'layer_wl_um':{k:int(v) for k,v in layer_wl.items()},
          'vias':int(vias.group(1)) if vias else None,
          'cpu':elapsed.group(1) if elapsed else None,'elapsed':elapsed.group(2) if elapsed else None})
    out['drt']=iters
    for it in iters:
        tot={}
        for row in it['viol_table'].values():
            for k,v in row.items(): tot[k]=tot.get(k,0)+v
        it['viol_by_layer']=tot
        if it['violations']:
            it['m2_share_pct']=round(100*tot.get('Metal2',0)/it['violations'],2)
    return out
if __name__=='__main__':
    res={}
    for v in ['baseline','A','B','C']:
        p=os.path.join(os.path.dirname(__file__),'logs',f'{v}.log')
        if os.path.exists(p): res[v]=parse(p)
    print(json.dumps(res,indent=1))
    with open(os.path.join(os.path.dirname(__file__),'results.json'),'w') as f: json.dump(res,f,indent=1)
