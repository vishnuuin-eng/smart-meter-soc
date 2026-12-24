"""Mission042-B: F3 (154x97=14938 um2) fit for I_merge_GH, actual gen041 geometry.
Geometry (gen041 finger_array): pitch=L+2.6, Wunit10, aw(nf incl dummies)=
 (nf-1)*(L+2.6)+L+2 (+6.6 split-nwell gap if A/B halves in one array).
 Array y-extent: PMOS nwell -4.2..+12.0 (h16.2); NMOS tap -3.6..poly top +10.6 (h14.2).
 Proven row pitch 19 (041 DRC-clean geometry); bus channel inside pitch.
Aux allowances 037/038 (NOT laid out): CHOP680 TRIM578 BIAS510 CAP1248 = 3016 um2.
Lower bounds ignore mirror symmetry, trunk streets, guard rings, nd shielding
unless stated -> optimistic. Shelf pack = rectangles only, no routing."""
import json, pathlib, itertools
M = pathlib.Path(__file__).parent
F3 = 154*97
# name: (core fingers total, L, pmos)  I_merge_GH; 040 for reference
I = dict(TAIL=(24,1,True), INP=(16,2,True), FOLD=(16,6,False),
         NCASC=(12,3,False), PMIR=(12,2,True), PCASC=(16,2,True))
C040 = dict(TAIL=(16,1,True), INP=(16,2,True), FOLD=(16,6,False),
            NCASC=(6,4,False), PMIR=(8,2,True), PCASC=(32,3,True))
AUX = dict(CHOP=680, TRIM=578, BIAS=510, CAP=1248)
def aw(nf,L,split=False): return (nf-1)*(L+2.6)+L+2+(6.6 if split else 0)
def harr(pmos): return 16.2 if pmos else 14.2

def clusters(spec):
    out={}
    for k,(nf,L,pm) in spec.items():
        # unsplit min-dummy array; PCASC A/B halves -> split gap; FOLD 2 rows (154 width)
        if k=='FOLD': rows=[(nf//2+2,L,False)]*2
        elif k=='PCASC' and nf>16: rows=[(nf//2+2,L,True)]*2  # 040: 2 rows
        elif k=='PCASC': rows=[(nf+2,L,True)]
        else: rows=[(nf+2,L,pm)]
        w=sum(aw(n,l,split=(k=='PCASC')) for n,l,_ in rows)
        out[k]=dict(core=nf,L=L,pmos=pm,rows=[n for n,_,_ in rows],
                    aw_sum=round(w,1), array_rect=round(sum(aw(n,l,split=(k=='PCASC'))*harr(p) for n,l,p in rows),1),
                    band19=round(sum(aw(n,l,split=(k=='PCASC'))*19 for n,l,p in rows),1),
                    gate=10*nf*L)
    return out

def segments(spec, splits, dum=2, pitch_p=19.0, pitch_n=19.0):
    """splits: dict cluster->n segments (equal core/segment). Returns rect list."""
    rects=[]
    for k,(nf,L,pm) in spec.items():
        ns=splits[k]; assert nf%ns==0,(k,ns)
        for s in range(ns):
            rects.append(dict(label=f'{k}{s+1}',w=round(aw(nf//ns+dum,L),2),
                              h=pitch_p if pm else pitch_n,core=nf//ns,L=L,pmos=pm))
    return rects

def shelf(rects,W=154.0,sx=1.5):
    """First-fit decreasing width into shelves; shelf h=max rect h. Optimistic."""
    shelves=[]  # [used_w, h]
    for r in sorted(rects,key=lambda r:-r['w']):
        placed=False
        for sh in shelves:
            if sh[0]+sx+r['w']<=W and r['h']<=sh[1]+1e-9:
                sh[0]+=sx+r['w']; placed=True; break
        if not placed: shelves.append([r['w'],r['h']])
    H=sum(sh[1] for sh in shelves)
    return dict(shelves=len(shelves),H=round(H,1),area=round(W*H),widths=[round(s[0],1) for s in shelves])

res={'F3_um2':F3,'aux_um2':AUX,'aux_total':sum(AUX.values())}
for nm,spec in (('I_merge_GH',I),('core040',C040)):
    cl=clusters(spec); res[nm]={'clusters':cl,
        'array_rect_total':round(sum(c['array_rect'] for c in cl.values()),1),
        'band19_total':round(sum(c['band19'] for c in cl.values()),1),
        'gate_total':sum(c['gate'] for c in cl.values())}
# F3 floorplan model (h12, w=nf_seg*(L+2.6)+3.4) recomputed for I, 038 segment counts
f3seg=dict(TAIL=(12,2),INP=(5,4),FOLD=(2,8),NCASC=(3,4),PMIR=(4,2),PCASC=(4,4))  # 038: (nf/seg,nseg) FC-mid
# I segment core counts keeping 038 nseg where divisible, else nearest: TAIL24/2, INP16/4? 038 INP m5x4=20
f3I=dict(TAIL=(12,2,1),INP=(4,4,2),FOLD=(2,8,6),NCASC=(3,4,3),PMIR=(6,2,2),PCASC=(4,4,2))
seg=sum(n*(nf*(L+2.6)+3.4)*12 for nf,n,L in f3I.values())
res['F3_model_I']=dict(core_seg=round(seg),plus_aux=round(seg+3016),
    at_F3_empty31p5=round((seg+3016)/0.685),note='h12 model, no dummies; optimistic vs actual h16.2/19')
# Segmented actual-geometry variants
aux_rects=[dict(label='CHOP',w=40,h=17),dict(label='TRIM',w=34,h=17),
           dict(label='BIAS',w=30,h=17),dict(label='CAP',w=48,h=26)]  # 037 rects
aux_rects_split=[dict(label=k,w=w/2,h=h) for k,w,h in
                 [('CHOP',40,17),('TRIM',34,17),('BIAS',30,17),('CAP',48,26)] for _ in range(2)]
split_options=[dict(TAIL=2,INP=2,FOLD=2,NCASC=2,PMIR=2,PCASC=2),
               dict(TAIL=2,INP=4,FOLD=4,NCASC=3,PMIR=2,PCASC=4),
               dict(TAIL=3,INP=4,FOLD=4,NCASC=4,PMIR=3,PCASC=4),
               dict(TAIL=4,INP=4,FOLD=8,NCASC=6,PMIR=4,PCASC=8)]
variants={}
for i,sp in enumerate(split_options):
    r=segments(I,sp)
    core_band=sum(x['w']*x['h'] for x in r)
    variants[f'seg{i}_band19'] = dict(splits=sp,nseg=len(r),core_band=round(core_band),
        core_plus_aux=round(core_band+3016),deficit_vs_F3=round(core_band+3016-F3),
        deficit_pct=round(100*(core_band+3016-F3)/F3,1),
        shelf_core_aux=shelf(r+aux_rects_split),shelf_core_only=shelf(r))
# optimistic: NMOS pitch17, shared dummy (dum=1/seg), CAP overlay (aux-1248), aux split rects
r=segments(I,split_options[1],dum=1,pitch_n=17.0)
core_band=sum(x['w']*x['h'] for x in r)
variants['optimistic_shared_dum_cap_overlay']=dict(core_band=round(core_band),
    core_plus_aux_noCAP=round(core_band+3016-1248),
    surplus_vs_F3=round(F3-(core_band+3016-1248)),
    shelf=shelf(r+[x for x in aux_rects_split if x['label']!='CAP']),
    note='dum=1/seg avg, NMOS pitch17 unproven, CAP over arrays unproven, no trunk/mirror')
# lower bounds
lb1=res['I_merge_GH']['array_rect_total']+3016
variants['LB_array_rect_plus_aux']=dict(area=round(lb1),vs_F3=round(lb1-F3),
    note='array rects only h16.2/14.2, zero spacing/routing/trunk; not achievable, floor only')
res['segmented']=variants
# Density 039 method for I: poly=nf*L*11.2 comp=nf*(L+2)*10+tap; incl 2 dum/cluster (FOLD 4)
def density(spec,area,dummies=True):
    poly=comp=0; blocks={}
    for k,(nf,L,pm) in spec.items():
        nd=(4 if k=='FOLD' else 2) if dummies else 0
        p=(nf+nd)*L*11.2; awr=(2*aw(nf//2+nd//2,L) if k=='FOLD' else aw(nf+nd,L,split=(k=='PCASC')))
        c=(nf+nd)*(L+2)*10+awr
        blocks[k]=dict(poly=round(p),comp=round(c),
            block_comp_pct=round(100*c/(awr*19),1),block_comp_pct_h12seg=round(100*c/(awr*12),1),
            block_poly_pct=round(100*p/(awr*19),1))
        poly+=p; comp+=c
    poly+=0.25*(680+578+510); comp+=0.35*(680+578+510)  # aux excl CAP (039)
    return dict(area=area,poly_um2=round(poly),comp_um2=round(comp),
                poly_pct=round(100*poly/area,1),comp_pct=round(100*comp/area,1),blocks=blocks)
res['density039_I_at_F3']=density(I,F3)
res['density039_I_at_17284']=density(I,17284)
res['density039_040_at_F3']=density(C040,F3)
res['density039_I_coreonly_at_F3']=density(I,F3,dummies=False)
res['density039_040_coreonly_at_F3']=density(C040,F3,dummies=False)
json.dump(res,open(M/'fit042.json','w'),indent=1)
print(json.dumps(res,indent=1))

# --- MaxRects rectangle packing (optimistic: no mirror/routing/trunk) ---
import random
def maxrects(rects,W=154.0,sx=1.5,iters=4000,seed=42):
    best=None; rng=random.Random(seed)
    base=[(r['label'],r['w']+sx,r['h']) for r in rects]
    for it in range(iters):
        order=base[:]
        if it==0: order.sort(key=lambda x:-x[1]*x[2])
        elif it==1: order.sort(key=lambda x:-x[1])
        else: rng.shuffle(order)
        free=[(0.0,0.0,W,1000.0)]; placed=[]; ok=True
        for lab,w,h in order:
            cand=None
            for (fx,fy,fw,fh) in free:
                if w<=fw+1e-9 and h<=fh+1e-9:
                    score=(fw* fh-w*h, fy, fx)
                    if cand is None or score<cand[0]: cand=(score,fx,fy)
            if cand is None: ok=False; break
            _,x,y=cand; placed.append((lab,round(x,1),round(y,1),round(w-sx,1),h))
            newfree=[]
            for (fx,fy,fw,fh) in free:
                if x>=fx+fw or x+w<=fx or y>=fy+fh or y+h<=fy:
                    newfree.append((fx,fy,fw,fh)); continue
                if x>fx: newfree.append((fx,fy,x-fx,fh))
                if x+w<fx+fw: newfree.append((x+w,fy,fx+fw-(x+w),fh))
                if y>fy: newfree.append((fx,fy,fw,y-fy))
                if y+h<fy+fh: newfree.append((fx,y+h,fw,fy+fh-(y+h)))
            # prune contained
            free=[a for i,a in enumerate(newfree) if not any(
                i!=j and a[0]>=b[0] and a[1]>=b[1] and a[0]+a[2]<=b[0]+b[2] and a[1]+a[3]<=b[1]+b[3]
                for j,b in enumerate(newfree))]
        if not ok: continue
        H=max(p[2]+p[4] for p in placed)
        if best is None or H<best['H']: best=dict(H=round(H,1),area=round(W*H),placed=placed)
    return best
pack={}
for nm,sp in (('seg0',split_options[0]),('seg1',split_options[1])):
    r=segments(I,sp)
    pack[nm+'_core_aux']=maxrects(r+aux_rects_split)
    pack[nm+'_core_only']=maxrects(r)
    pack[nm+'_core_aux_noCAP']=maxrects(r+[x for x in aux_rects_split if x['label']!='CAP'])
r=segments(I,split_options[1],dum=1,pitch_n=17.0)
pack['optimistic_noCAP']=maxrects(r+[x for x in aux_rects_split if x['label']!='CAP'])
res['maxrects_packing']=pack
json.dump(res,open(M/'fit042.json','w'),indent=1)
for k,v in pack.items(): print(k, v['H'], v['area'], 'vsF3', v['area']-F3)
