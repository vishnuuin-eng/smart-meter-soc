"""Mission039: poly(COMP=diffusion) density check F1/F2 + density-aware F3.
Rules: GF180MCU open PDK KLayout density.rb (gf180mcuD):
 DCF.1b COMP+dummy >=25% global, DCF.1d COMP+dummy <=70% global,
 PL.8 poly2 >=14% global (NO poly max in deck), M*.4 metal >30% global (no max),
 DCF.1a empty COMP gaps >20um must dummy-fill.
Estimate model (floorplan, not GDS): per MOS segment nf fingers Wunit10:
 poly=nf*L*11.2 (gate+endcap, 034 geometry), comp=nf*(L+2)*10 + tap strip w*1.
 Aux CHOP/TRIM/BIAS assumed poly25%/comp35% of seg area; CAP=MIM 0/0.
 Upper bound: +1 dummy finger/MOS segment, aux poly35/comp45.
"""
import json, re, pathlib
M=pathlib.Path(__file__).parent
src=json.load(open(M.parent/'mission038_floorplan/floorplan038.json'))
seg={'TAIL':(3,2),'PCASC':(4,3),'PMIR':(4,2),'INP':(5,2),'FOLD':(2,6),'NCASC':(3,4)}
def areas(b,upper=False):
    base=re.sub(r'[^A-Z]','',b['label']); ba=b['w']*b['h']
    for k,(nf,L) in seg.items():
        if base.startswith(k):
            n=nf+(1 if upper else 0)
            return n*L*11.2, n*(L+2)*10+b['w']*1.0
    if base.startswith('CAP'): return 0.0,0.0
    return (0.35 if upper else 0.25)*ba,(0.45 if upper else 0.35)*ba
def analyse(name,W,H,placed):
    out={}
    for upper in (False,True):
        blocks=[(b,*areas(b,upper)) for b in placed]
        poly=sum(p for _,p,c in blocks); comp=sum(c for _,p,c in blocks); area=W*H
        res={'poly_um2':round(poly),'comp_um2':round(comp),
             'poly_pct':round(100*poly/area,1),'comp_pct':round(100*comp/area,1),'windows':{}}
        for win in (30,50):
            bp=bc=0
            x=0.0
            while x+win<=W+1e-9:
                y=0.0
                while y+win<=H+1e-9:
                    pa=ca=0
                    for b,p0,c0 in blocks:
                        ox=max(0,min(x+win,b['x']+b['w'])-max(x,b['x']))
                        oy=max(0,min(y+win,b['y']+b['h'])-max(y,b['y']))
                        if ox>0 and oy>0:
                            fr=ox*oy/(b['w']*b['h']); pa+=p0*fr; ca+=c0*fr
                    bp=max(bp,pa/win/win); bc=max(bc,ca/win/win); y+=2
                x+=2
            res['windows'][str(win)]={'poly_max_pct':round(100*bp,1),'comp_max_pct':round(100*bc,1)}
        out['upper' if upper else 'nominal']=res
    # worst block-local nominal
    bl=sorted(((areas(b)[1]/(b['w']*b['h']),areas(b)[0]/(b['w']*b['h']),b['label']) for b in placed),reverse=True)
    out['worst_block']={'label':bl[0][2],'comp_pct':round(100*bl[0][0],1),'poly_pct':round(100*bl[0][1],1)}
    print(name,f"{W}x{H} area{W*H:.0f}",
          f"poly {out['nominal']['poly_pct']}% (upper {out['upper']['poly_pct']}%)",
          f"comp {out['nominal']['comp_pct']}% (upper {out['upper']['comp_pct']}%)",
          "win30",out['nominal']['windows']['30'],"win50",out['nominal']['windows']['50'],
          "worstblk",out['worst_block'])
    return out
variants={}
for name in ('F1_strict3um','F2_target20'):
    v=src['variants'][name]
    variants[name]={'W':v['W'],'H':v['H'],'area':v['area'],'empty_pct':round(v['empty'],1),
                    'density':analyse(name,v['W'],v['H'],v['placed_full']),'placed_full':v['placed_full']}
# F3 density-aware: F2 + 3um extra per row gap (sy2->5), same x/mirror/ABBA
f2=src['variants']['F2_target20']['placed_full']
for add,label in ((2,'F3a_sy4'),(3,'F3_density_sy5')):
    placed=[]
    for b in f2:
        nb=dict(b); nb['y']=b['y']+add*round(b['y']/14); placed.append(nb)
    # overlap check
    ov=0
    for i,a in enumerate(placed):
        for b in placed[i+1:]:
            if a['x']<b['x']+b['w'] and b['x']<a['x']+a['w'] and a['y']<b['y']+b['h'] and b['y']<a['y']+a['h']: ov+=1
    H=max(b['y']+b['h'] for b in placed); W=154; segarea=10231.2
    variants[label]={'W':W,'H':H,'area':W*H,'empty_pct':round(100*(1-segarea/(W*H)),1),'overlaps':ov,
                     'density':analyse(label,W,H,placed),'placed_full':placed}
    assert ov==0,(label,ov)
json.dump({'rules':{'DCF.1b':'COMP+dummy >=25% global','DCF.1d':'COMP+dummy <=70% global',
  'PL.8':'poly2 >=14% global, no poly max in open deck','M1.4-M5.4/MT.3':'metal >30% global, no max',
  'DCF.1a':'COMP gaps >20um must dummy fill','DPF.5/DCF.4':'dummy poly to poly >=5um, dummy comp to comp >=3.5um (fill cannot insert in 2-3um gaps)'},
 'model':'poly=nf*L*11.2 comp=nf*(L+2)*10+tap w*1; aux poly25/comp35 CAP MIM 0; upper=+1 dummy finger/segment, aux 35/45',
 'variants':variants,'pick':'F3_density_sy5 (density-aware) over F2 until detailed layout/PEX proves F2; F1 fallback'},
 open(M/'density039.json','w'),indent=1)
# SVG F3 no fill, colour by block comp density
placed=variants['F3_density_sy5']['placed_full']; W,H=154,variants['F3_density_sy5']['H']; s=7
cols=[]
for b in placed:
    c=areas(b)[1]/(b['w']*b['h'])
    cols.append('#d73027' if c>0.65 else '#fc8d59' if c>0.5 else '#fee090' if c>0.35 else '#91bfdb')
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*s+40}" height="{H*s+90}" font-family="sans-serif">',
 f'<rect width="100%" height="100%" fill="white"/><text x="20" y="28" font-size="18" font-weight="bold">F3 density-aware floorplan 154x{H:.0f}um sy5, no dummy fill</text>',
 '<text x="20" y="50" font-size="13">Colour = block COMP(diffusion) density: red&gt;65% orange&gt;50% yellow&gt;35% blue=cap/aux. FOLD L6 hottest.</text>']
for b,col in zip(placed,cols):
    x,y=20+b['x']*s,60+(H-b['y']-b['h'])*s
    svg.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{b["w"]*s:.0f}" height="{b["h"]*s:.0f}" fill="{col}" stroke="#333"/>')
    svg.append(f'<text x="{x+3:.0f}" y="{y+16:.0f}" font-size="10">{b["label"]}</text>')
svg.append('</svg>')
(M/'floorplan039_F3_density.svg').write_text('\n'.join(svg))
print('wrote density039.json + floorplan039_F3_density.svg')
