"""Mission043 fit: F3 154x97=14938 vs actual-geometry segmented layout incl
aux/CAP, routing channels, density. Geometry = gen042 finger_array verbatim:
pitch=L+2.6, Wunit10, aw(nf)=(nf-1)*(L+2.6)+L+2, shelf pitch19 proven DRC-clean
(041/042), bus channel inside pitch (M3 buses y12.5+, 1.3 pitch).
Routing channels costed explicitly (042 rectangle bound ignored them):
 - trunk street: 18 nets; single-layer M4 pitch1.5 (0.6w+0.9sp, 042) = 28.5um;
   dual-layer M4/M5 (9+9) = 13.5um street (drawn in gen043, DRC-checked).
 - inter-segment gap sx=1.5 (nwell/comp spacing guardband).
Aux allowances 037/038 NOT laid out: CHOP680(40x17) TRIM578(34x17)
BIAS510(30x17) CAP1248(48x26 MIM) = 3016 um2. Halves allowed (mirror split).
All packing = MaxRects/shelf optimistic (no mirror-symmetry, guard ring,
nd shielding, well-spacing zoning beyond sx) unless labelled drawn (gen043).
"""
import json, pathlib, random, itertools
M = pathlib.Path(__file__).parent
F3W, F3H, F3 = 154.0, 97.0, 154*97
# cluster: (core fingers, L, pmos) I_merge_GH (042)
I = dict(TAIL=(24,1,True), INP=(16,2,True), FOLD=(16,6,False),
         NCASC=(12,3,False), PMIR=(12,2,True), PCASC=(16,2,True))
AUX = dict(CHOP=(40,17), TRIM=(34,17), BIAS=(30,17), CAP=(48,26))
def aw(nf,L): return (nf-1)*(L+2.6)+L+2

def segments(nseg_per=2, dum=2, pitch=19.0):
    out=[]
    for k,(nf,L,pm) in I.items():
        assert nf % nseg_per == 0
        for s in range(nseg_per):
            out.append(dict(label=f'{k}{s+1}', w=round(aw(nf//nseg_per+dum,L),2),
                            h=pitch, core=nf//nseg_per, L=L, pmos=pm))
    return out

def aux_rects(halves=True, cap=True):
    out=[]
    for k,(w,h) in AUX.items():
        if k=='CAP' and not cap: continue
        if halves: out += [dict(label=k+'a',w=w/2,h=h), dict(label=k+'b',w=w/2,h=h)]
        else: out.append(dict(label=k,w=w,h=h))
    return out

def maxrects(rects, W, sx=1.5, iters=6000, seed=43):
    W=W+sx  # trailing gap free; sx only between rects
    """Pack rects (w+sx) into width W, minimise height. Optimistic."""
    best=None; rng=random.Random(seed)
    base=[(r['label'], r['w']+sx, r['h']) for r in rects]
    for it in range(iters):
        order=base[:]
        if it==0: order.sort(key=lambda x:-x[1]*x[2])
        elif it==1: order.sort(key=lambda x:-x[1])
        elif it==2: order.sort(key=lambda x:-x[2])
        else: rng.shuffle(order)
        free=[(0.0,0.0,W,1000.0)]; placed=[]; ok=True
        for lab,w,h in order:
            cand=None
            for (fx,fy,fw,fh) in free:
                if w<=fw+1e-9 and h<=fh+1e-9:
                    score=(fy, fw*fh-w*h, fx)
                    if cand is None or score<cand[0]: cand=(score,fx,fy)
            if cand is None: ok=False; break
            _,x,y=cand; placed.append((lab,round(x,1),round(y,1),round(w-sx,1),h))
            nf=[]
            for (fx,fy,fw,fh) in free:
                if x>=fx+fw or x+w<=fx or y>=fy+fh or y+h<=fy:
                    nf.append((fx,fy,fw,fh)); continue
                if x>fx: nf.append((fx,fy,x-fx,fh))
                if x+w<fx+fw: nf.append((x+w,fy,fx+fw-(x+w),fh))
                if y>fy: nf.append((fx,fy,fw,y-fy))
                if y+h<fy+fh: nf.append((fx,y+h,fw,fy+fh-(y+h)))
            free=[a for i,a in enumerate(nf) if not any(
                i!=j and a[0]>=b[0] and a[1]>=b[1] and a[0]+a[2]<=b[0]+b[2]
                and a[1]+a[3]<=b[1]+b[3] for j,b in enumerate(nf))]
        if not ok: continue
        H=max(p[2]+p[4] for p in placed)
        if best is None or H<best['H']:
            best=dict(H=round(H,1), area_WxH=round(W*H), placed=placed)
    return best

res=dict(F3=dict(W=F3W,H=F3H,area=F3),
         aux={k:dict(w=w,h=h,area=w*h) for k,(w,h) in AUX.items()},
         aux_total=sum(w*h for w,h in AUX.values()),
         segments_2per=segments(2))
seg=segments(2)
res['core_band19_12seg']=round(sum(s['w']*s['h'] for s in seg))
variants={}
# A: 042 rectangle bound reproduced (no routing street, W=154)
variants['A_rect_norouting_core_aux_cap']=maxrects(seg+aux_rects(),154.0)
variants['A_rect_norouting_core_only']=maxrects(seg,154.0)
variants['A_rect_norouting_core_aux_noCAP']=maxrects(seg+aux_rects(cap=False),154.0)
# B: dual-layer trunk street 13.5 + margins 2x2 -> usable 136.5, bbox W=154
for nm,rects in [('core_aux_cap',seg+aux_rects()),('core_only',seg),
                 ('core_aux_noCAP_cap_overlay',seg+aux_rects(cap=False))]:
    p=maxrects(rects,136.5)
    p['bbox_area_154xH']=round(154*p['H']); p['deficit_vs_F3']=round(154*p['H']-F3)
    p['deficit_pct']=round(100*(154*p['H']-F3)/F3,1)
    variants['B_dualtrunk_street13p5_'+nm]=p
# C: single-layer trunk street 28.5 (042 style) usable 121.5
p=maxrects(seg+aux_rects(),121.5)
p['bbox_area_154xH']=round(154*p['H']); p['deficit_vs_F3']=round(154*p['H']-F3)
variants['C_singletrunk_street28p5_core_aux_cap']=p
# D: over-array trunks (no street) but CAP in-plane: = A; plus trunk-over-array
#    density/PEX cost noted, no area. E: optimistic stack (shared dummy dum=1,
#    pitch17 unproven, CAP overlay, dual trunk)
seg_opt=segments(2,dum=1,pitch=17.0)
p=maxrects(seg_opt+aux_rects(cap=False),136.5)
p['bbox_area_154xH']=round(154*p['H']); p['deficit_vs_F3']=round(154*p['H']-F3)
p['note']='dum=1/seg shared, pitch17 UNPROVEN, CAP overlay UNPROVEN'
variants['E_optimistic_stack']=p
# F: finer segmentation 4/cluster where divisible (TAIL/INP/FOLD/PCASC 4, NCASC/PMIR 3/2->use 2)
seg_f=[]
for k,(nf,L,pm) in I.items():
    ns=4 if nf%4==0 else 2
    for s in range(ns):
        seg_f.append(dict(label=f'{k}{s+1}',w=round(aw(nf//ns+2,L),2),h=19.0,core=nf//ns,L=L,pmos=pm))
p=maxrects(seg_f+aux_rects(),136.5)
p['bbox_area_154xH']=round(154*p['H']); p['deficit_vs_F3']=round(154*p['H']-F3)
p['nseg']=len(seg_f)
variants['F_fine_seg_dualtrunk']=p

# G: footprint widths (nwell/nplus overhang beyond aw; 042 aw ignored this).
# PMOS enc1.0/side = gen043 attempt (rule >=0.93 DF.4e_LV per 042), enc2.0 = gen042.
for enc in (1.0,2.0):
    segf=[dict(s,w=round(s['w']+2*(enc if s['pmos'] else 1.0),2)) for s in seg]
    for nm,rects,W in [('core_aux_cap_dualtrunk',segf+aux_rects(),136.5),
                       ('core_only_dualtrunk',segf,136.5),
                       ('core_aux_cap_norouting',segf+aux_rects(),154.0),
                       ('core_aux_noCAP_dualtrunk',segf+aux_rects(cap=False),136.5)]:
        p=maxrects(rects,W,iters=4000)
        p['bbox_area_154xH']=round(154*p['H']); p['deficit_vs_F3']=round(154*p['H']-F3)
        p['deficit_pct']=round(100*(154*p['H']-F3)/F3,1)
        variants[f'G_footprint_enc{enc}_'+nm]=p

# Height budget at F3: shelves that fit in 97um
res['F3_height_budget']=dict(shelf_pitch19_shelves_in_97=int(97//19),
    note='5 shelves x19=95 core-only rectangle height (042); aux/CAP need +17um in A bound')
# Density analytic (039 method) at F3 and at drawn bbox (filled by gen043 info if present)
def density(area, dummies_per_seg=2):
    poly=comp=0.0; blocks={}
    for k,(nf,L,pm) in I.items():
        nd=2*dummies_per_seg
        p_=(nf+nd)*L*11.2
        c_=(nf+nd)*(L+2)*10 + 2*aw(nf//2+dummies_per_seg,L)  # tap strips, 2 segs
        blocks[k]=dict(poly=round(p_),comp=round(c_))
        poly+=p_; comp+=c_
    poly+=0.25*(680+578+510); comp+=0.35*(680+578+510)
    return dict(area=area,poly_um2=round(poly),comp_um2=round(comp),
                poly_pct=round(100*poly/area,1),comp_pct=round(100*comp/area,1),
                blocks=blocks,
                rules='COMP+dummy 25-70% global, poly>=14% no max, metal>30% each (039)')
res['density039_at_F3']=density(F3)
res['variants']=variants
json.dump(res,open(M/'fit043.json','w'),indent=1)
for k,v in variants.items():
    print(k,'H',v['H'],'bbox154',v.get('bbox_area_154xH',round(154*v['H'])),
          'vsF3',v.get('deficit_vs_F3',round(154*v['H']-F3)))
print('core_band19_12seg',res['core_band19_12seg'],'densityF3',res['density039_at_F3']['poly_pct'],res['density039_at_F3']['comp_pct'])
