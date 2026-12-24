#!/usr/bin/env python3
"""Mission037B: D_signalflow redraw at FC-mid sizes. Floorplan only, no DRC/LVS/sim, no dummy fill.

Sizes from mission036 deck 3_fc_mid (Wunit=10um):
 TAIL m6 L2 | INP m10/side L2 | FOLD m8/side L6 | NCASC m3/side L4 | PMIR m4/side L2 | PCASC m16/side L3
 bias refs: mbpr m1 + mbbias m1 (PMOS) + mbnr m2 L6 (NMOS)
Gate area check: 120+400+960+240+160+960=2840 +bias refs 20+120=2980 (~3100 stated gate+bias).

Geometry model identical to mission035: finger pitch = L+2.6um, segment w = nf*pitch+3.4
(tap/dummy overhead), segment h=17um, 4um x-gap, 6um routing channel between bands.
Aux allowances (stated, not laid out): CHOP 2x(20x17) input+branch TG clusters,
TRIM 34x17 current-DAC, BIAS share 30x17 (refs+share of bias gen), CAP 48x26 comp-cap allowance.
Method: ordered segment list north(VDD/PMOS)->south(VSS/NMOS) signal flow; exhaustive
contiguous band partitions x split configs; each band centred on common axis (mirrored
pairs symmetric about axis, ABBA order within pair segments); score area/empty/route.
Route = weighted Manhattan between cluster centroids (weights ~ net criticality/count).
"""
import json, itertools, os

H, GAPX, CHAN = 17.0, 4.0, 6.0
def segw(nf, L): return round(nf*(L+2.6)+3.4, 1)

# block: (total fingers, L, pmos)
CORE = {
 'TAIL': (6,2,1), 'PMIR': (8,2,1), 'PCASC': (32,3,1), 'INP': (20,2,1),
 'NCASC': (6,4,0), 'FOLD': (16,6,0),
}
AUX = {  # name: (w,h,pmos,label)
 'BIAS': (30,17,1,'bias share'), 'CAP': (48,26,None,'comp cap allow.'),
 'CHOP': (20,17,None,'chop sw'), 'TRIM': (34,17,None,'trim DAC'),
}
ORDER = ['TAIL','PMIR','BIAS','PCASC','CAP','INP','CHOP','NCASC','FOLD','TRIM']
# nets: (a,b,weight) centroid Manhattan
NETS = [('TAIL','INP',2),('INP','FOLD',4),('INP','NCASC',4),('FOLD','NCASC',2),
        ('NCASC','PCASC',3),('PMIR','PCASC',2),('PMIR','TAIL',1),('BIAS','TAIL',1),
        ('BIAS','FOLD',1),('BIAS','NCASC',1),('CHOP','INP',3),('CHOP','FOLD',3),
        ('TRIM','FOLD',2),('TRIM','PMIR',1),('CAP','PCASC',2),('CAP','NCASC',2)]

def segments(splits):
    segs = []
    for b in ORDER:
        if b in AUX:
            w,h,p,lab = AUX[b]
            n = 2 if b=='CHOP' else 1
            for i in range(n):
                segs.append(dict(block=b, idx=i, nf=None, w=w, h=h, pmos=p, label=lab))
        else:
            tot,L,p = CORE[b]; n = splits[b]
            base, rem = divmod(tot, n)
            for i in range(n):
                nf = base + (1 if i < rem else 0)
                segs.append(dict(block=b, idx=i, nf=nf, w=segw(nf,L), h=H, pmos=p, L=L))
    return segs

def layout(segs, cuts):
    """cuts: set of indices after which a band breaks. Returns placed,W,H (y from north)."""
    bands, cur = [], []
    for i,s in enumerate(segs):
        cur.append(s)
        if i in cuts or i == len(segs)-1:
            bands.append(cur); cur=[]
    bw = [sum(s['w'] for s in b)+GAPX*(len(b)-1) for b in bands]
    W = max(bw)
    placed, y = [], 0.0
    for b,width in zip(bands,bw):
        bh = max(s['h'] for s in b)
        x = (W-width)/2
        for s in b:
            placed.append({**s,'x':round(x,1),'y':round(y+(bh-s['h'])/2,1)})
            x += s['w']+GAPX
        y += bh+CHAN
    return placed, round(W,1), round(y-CHAN,1), bands

def metrics(placed,W,Ht):
    seg_area = sum(s['w']*s['h'] for s in placed)
    cent = {}
    for b in ORDER:
        ps=[s for s in placed if s['block']==b]
        cent[b]=(sum(s['x']+s['w']/2 for s in ps)/len(ps), sum(s['y']+s['h']/2 for s in ps)/len(ps))
    route = sum(wt*(abs(cent[a][0]-cent[b][0])+abs(cent[a][1]-cent[b][1])) for a,b,wt in NETS)
    # nd1c/nd2c symmetry: NCASC segment centroids mirrored about axis W/2; INP likewise
    def sym(block):
        ps=sorted([s for s in placed if s['block']==block], key=lambda s:s['x']+s['w']/2)
        if len(ps)<2: return None
        return round(abs((ps[0]['x']+ps[0]['w']/2)+(ps[-1]['x']+ps[-1]['w']/2)-W),1)
    return dict(W=W,H=Ht,area=round(W*Ht),aspect=round(W/Ht,2),
                seg_area=round(seg_area),empty_pct=round(100*(1-seg_area/(W*Ht)),1),
                route_um=round(route),ncasc_sym_err_um=sym('NCASC'),inp_sym_err_um=sym('INP'))

def search():
    results=[]
    for pcas,fold,inp,nc,pm in itertools.product([2,4],[2,4],[2,4],[1,2],[1,2]):
        splits=dict(TAIL=1,PMIR=pm,PCASC=pcas,INP=inp,NCASC=nc,FOLD=fold)
        segs=segments(splits); n=len(segs)
        # greedy shelf pack in signal-flow order for each target width
        for tw in range(100,232,2):
            cuts=set(); w=0.0
            for i,s in enumerate(segs):
                add=s['w']+(GAPX if w>0 else 0)
                if w>0 and w+add>tw:
                    cuts.add(i-1); w=s['w']
                else:
                    w+=add
            placed,W,Ht,bands=layout(segs,cuts)
            m=metrics(placed,W,Ht)
            results.append((m,splits,placed,[[s['block']+str(s['idx']) for s in b] for b in bands]))
    return results

if __name__=='__main__':
    R=search()
    print(f"{len(R)} layouts")
    for tag,key in [('min area',lambda r:r[0]['area']),
                    ('min route',lambda r:r[0]['route_um']),
                    ('min empty',lambda r:r[0]['empty_pct']),
                    ('aspect~1.09 (D 035) + area',lambda r:abs(r[0]['aspect']-1.09)*20000+r[0]['area']),
                    ('balanced area+8*route',lambda r:r[0]['area']+8*r[0]['route_um'])]:
        r=min(R,key=key); m=r[0]
        print(tag, m, 'splits',r[1],'bands',r[3])
    # Pareto-ish shortlist print
    R.sort(key=lambda r:r[0]['area']+8*r[0]['route_um'])
    seen=set()
    for r in R:
        k=(r[0]['W'],r[0]['H'])
        if k in seen: continue
        seen.add(k); print('cand',r[0],r[1],r[3])
        if len(seen)>=12: break
