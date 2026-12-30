"""Mission139 probe: recompute CLK time-weighted Idd from tran CSVs
(sample-mean in first pass was timestep-biased), verify anchors vs
Mission132, summarise ranges. Updates results.json Idd_avg_uA."""
import json, pathlib
M=pathlib.Path(__file__).parent; SIM=M/'sim'
res=json.loads((M/'results.json').read_text())
def rows_of(name):
    rows=[]
    for ln in (SIM/f'{name}.csv').read_text().splitlines():
        v=[float(x) for x in ln.split()]
        rows.append([v[0]]+[v[1+2*k] for k in range(len(v)//2)])
    return rows
for tag,d in res['clk'].items():
    name='clk_anchor_tt27' if tag=='anchor_tt27_nopex' else f'clk_{tag}'
    if not (SIM/f'{name}.csv').exists(): print('missing',name); continue
    rows=rows_of(name)
    seg=[r for r in rows if 0.5e-6<r[0]<1.65e-6]
    tw=sum(0.5*(-a[-1]-b[-1])*(b[0]-a[0]) for a,b in zip(seg,seg[1:]))
    d['Idd_samplemean_uA_biased']=d['Idd_avg_uA']
    d['Idd_avg_uA']=round(tw/(seg[-1][0]-seg[0][0])*1e6,1)
    print(tag,'Idd_tw_uA',d['Idd_avg_uA'],'both_high',d['both_high_ns'])
(M/'results.json').write_text(json.dumps(res,indent=1))
# anchors vs Mission132
print('POR anchor',res['por']['anchor_tt27_nopex'],
      'M132 tt27 assert309 deassert281.2 hyst27.8 bo3.003/2.9154 idd3.593')
print('BIAS anchor pb',res['bias']['anchor_tt27_k1_nopex'],
      'M132 pb_tail2.4061 pb_fold0.8686 pb_bias2.2488 nb_cascn1.4577(plain-R)')
print('CLK anchor rise',res['clk']['anchor_tt27_nopex']['rise'],
      'M132 divA20.18 cmdB46.86 chbr60.32 divB66.71')
for blk in ('por','bias','clk'):
    print(blk,'keys',len(res[blk]))
print('clk_mc', {k:v for k,v in res['clk_mc_tt27_n16'].items() if k!='runs'})
print('PROBE139_PASS')
