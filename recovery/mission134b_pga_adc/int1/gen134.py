"""Mission128a Int1 layout: ota_fc_v3 + SC switches + Cs/Cd/Cf unit MIM, 5LM, adapted gen124."""
import json, pathlib, klayout.db as db
M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), VIA4=(41,0), M5=(81,0),
    SAB=(49,0), RESMK=(110,5), FUSETOP=(75,0), CAPMK=(117,5),
    MIMLMK=(117,10), M4LBL=(46,10)).items()}
core = ly.create_cell('INT1_134')
def box(layer,x,y,w,h):
    for v in (x,y,w,h): assert abs(v*200-round(v*200))<1e-6,(v,layer)
    assert w>0 and h>0,(layer,x,y,w,h)
    core.shapes(L[layer]).insert(db.Box(round(x*1000),round(y*1000),
                                     round((x+w)*1000),round((y+h)*1000)))
def contact(cx,cy): box('CONT',cx-0.11,cy-0.11,0.22,0.22)
def via(layer,cx,cy): box(layer,cx-0.13,cy-0.13,0.26,0.26)

REG={}
def reg(dev,typ,W,Lg,s,d,g,bulk):
    if dev in REG:
        r=REG[dev]; assert r[0]==typ and r[2]==Lg and r[3:]==(s,d,g,bulk),(dev,r)
        REG[dev]=(typ,r[1]+W,Lg,s,d,g,bulk)
    else: REG[dev]=(typ,W,Lg,s,d,g,bulk)


def _is_dummy(dev,devnets):
    s,d,g=devnets[dev]; return s==d==g
def _positions(Lg,fingers,devnets,taps):
    """Shared-diffusion placement: orientation per finger chosen so
    adjacent fingers share the diffusion region between them when
    they have a common S/D net (ABBA pair, contiguous multiplier).
    Island break (extra gap) where no common net / dummy / W change
    / bulk-group change: multiplier unit blocks."""
    pitch=Lg+2.0; fxs=[]; orient=[]; island=[]
    def group(i):
        return max(gi for gi,(a,b,tn) in enumerate(taps) if a<=i)
    x=0.0; prev_right=None; prev=None
    for i,(dev,Wf) in enumerate(fingers):
        s,d,g=devnets[dev]
        share=False
        if prev is not None:
            pdev,pW=prev
            share=(Wf==pW and group(i)==group(i-1)
                   and not _is_dummy(dev,devnets)
                   and not _is_dummy(pdev,devnets)
                   and prev_right in (s,d))
        if share:
            left=prev_right; right=d if left==s else s
            x+=pitch
        else:
            if i>0: x+=pitch+1.0
            # lookahead: put shared net on the right if next finger has it
            left,right=s,d
            if i+1<len(fingers) and not _is_dummy(dev,devnets):
                nd=devnets[fingers[i+1][0]]
                if d not in nd[:2] and s in nd[:2]: left,right=d,s
                elif s not in nd[:2] and d in nd[:2]: left,right=s,d
                elif devnets[dev][0]==devnets[dev][1]: left,right=s,d
                else: left,right=d,s
        fxs.append(x); orient.append((left,right))
        island.append(island[-1] if share else (island[-1]+1 if island else 0))
        prev_right=right; prev=(dev,Wf)
    return fxs,orient,island

def finger_row(Lg,pmos,x0,y0,fingers,devnets,taps,level=0):
    """Multi-finger array: continuous active per island, poly fingers
    crossing it, shared S/D diffusion regions with contact columns
    and M1 straps, dummy fingers at array ends, gate poly heads
    top+bottom with contacts (gate strapping both ends), well tap
    strip below, implant/well per bulk group."""
    Wmax=max(w for _,w in fingers)
    fxs_rel,orient,island=_positions(Lg,fingers,devnets,taps)
    fxs=[x0+v for v in fxs_rel]
    aw=fxs[-1]+Lg+2.0-x0
    for gi,(a,b,tn) in enumerate(taps):
        gx0,gx1=fxs[a],fxs[b-1]+Lg+2.0
        if pmos:
            box('NWELL',gx0-2,y0-4.2,(gx1-gx0)+4,Wmax+4.7)
            box('PPLUS',gx0-1,y0-1,(gx1-gx0)+2,Wmax+2)
        else:
            box('NPLUS',gx0-1,y0-1,(gx1-gx0)+2,Wmax+2)
        box('COMP',gx0,y0-3.2,gx1-gx0,1.0)
        box('NPLUS' if pmos else 'PPLUS',gx0-0.4,y0-3.6,(gx1-gx0)+0.8,1.8)
        box('M1',gx0,y0-3.05,gx1-gx0,0.7)
        x=gx0+1.0
        while x<gx1-0.5: contact(x,y0-2.7); x+=4.0
        for dev,Wf in fingers[a:b]:
            s,d,g=devnets[dev]
            reg(dev,'pfet_03v3' if pmos else 'nfet_03v3',Wf,Lg,s,d,g,tn)
    terms={}
    # islands: continuous COMP, shared regions
    islands={}
    for i,isl in enumerate(island): islands.setdefault(isl,[]).append(i)
    for isl,idxs in islands.items():
        Wf=fingers[idxs[0]][1]
        ix0=fxs[idxs[0]]; ix1=fxs[idxs[-1]]+Lg+2.0
        box('COMP',ix0,y0,ix1-ix0,Wf)
        # diffusion regions: left of first, between fingers, right of last
        regions=[(fxs[idxs[0]]+0.5,orient[idxs[0]][0])]
        for k in idxs:
            regions.append((fxs[k]+Lg+1.5,orient[k][1]))
        for cx,net in regions:
            cys=[]; cy=y0+1.0
            while cy<y0+Wf-0.4: cys.append(cy); cy+=3.9
            if not cys: cys=[y0+Wf/2]
            for cy in cys: contact(cx,cy)
            if Wf>=3: box('M1',cx-0.25,y0+0.4,0.5,Wf-1.4)
            else: box('M1',cx-0.25,y0+0.15,0.5,0.7 if Wf<=1 else 1.0)
            ty=y0+max(Wf-1.0,Wf/2)
            terms.setdefault(net,[]).append((cx,ty,f'reg{level}',Wf,Lg))
    # poly fingers + gate heads/straps
    for fi,((dev,Wf),fx_) in enumerate(zip(fingers,fxs)):
        box('POLY',fx_+1.0,y0-0.6,Lg,Wf+1.2)
        gcx=fx_+1.0+Lg/2
        contact(gcx,y0+Wf+0.36); contact(gcx,y0-0.36)
        box('M1',fx_+0.8,y0+Wf+0.1,Lg+0.4,0.5)
        box('M1',fx_+0.8,y0-0.6,Lg+0.4,0.5)
        g=devnets[dev][2]
        terms.setdefault(g,[]).append((gcx,y0+Wf+0.36,f'gate{level}',Wf,Lg))
    # dummy fingers: tie gate+regions to rail in M1, one terminal
    for fi,((dev,Wf),fx_) in enumerate(zip(fingers,fxs)):
        if not _is_dummy(dev,devnets): continue
        net=devnets[dev][0]
        # remove this dummy's region/gate terminals, replace with one
        for lst in terms.values():
            lst[:]=[t_ for t_ in lst if not (abs(t_[0]-(fx_+0.5))<0.01 or
                    abs(t_[0]-(fx_+Lg+1.5))<0.01 or
                    (abs(t_[0]-(fx_+1.0+Lg/2))<0.01 and t_[2].startswith('gate')))]
        box('M1',fx_+0.25,y0+Wf+0.1,Lg+1.5,0.5)
        box('M1',fx_+0.25,y0+Wf-1.2,0.5,1.8)
        box('M1',fx_+Lg+1.25,y0+Wf-1.2,0.5,1.8)
        # tie dummy down to well-tap strip in M1 (no bus terminal)
        box('M1',fx_+0.83+Lg/2,y0-3.05,0.34,Wf+3.65)
    for gi,(a,b,tn) in enumerate(taps):
        tx=fxs[a]-1.5
        box('M1',tx-0.5,y0-3.05,fxs[a]-(tx-0.5),0.7)
        terms.setdefault(tn,[]).append((tx,y0-2.7,'tap',Wmax,Lg))
    return aw,terms,Wmax

def row_width(Lg,fingers,taps,devnets=None):
    if devnets is None: return (len(fingers)-1)*(Lg+3.0)+Lg+2.0
    fxs,_,_=_positions(Lg,fingers,devnets,taps)
    return fxs[-1]+Lg+2.0

def abba(n): return ['A' if i%4 in (0,3) else 'B' for i in range(n)]
def rep(dev,n,W): return [(dev,W)]*n

# ---------- strip packer ----------
# strip = rows at (x0, level) sharing one bus channel above top level.
# reserve = extra nets (cap drops) merged later, counted for tracks.
PITCH=0.66; SPINE_L=185.0; FIELD_W=140.0
info={'rows':{},'bands':{}}; pending=[]  # (name,terms,ch_y,ntracks_reserved)
def place_strip(name,y,rows,reserve=()):
    """rows: list of (x0,level,rowtuple). Returns strip top y."""
    terms={}; top_level=0
    for x0,level,row in rows:
        Lg,pmos,fingers,devnets,taps=row
        if taps is None: taps=[(0,len(fingers),devnets['_tap'])]
        ry=y+level*16.2
        aw=row_width(Lg,fingers,taps,devnets)
        _,t,Wm=finger_row(Lg,pmos,x0,ry,fingers,devnets,taps,level=level)
        top_level=max(top_level,level)
        for n,ts in t.items(): terms.setdefault(n,[]).extend(ts)
        info['rows'].setdefault(name,[]).append(
            dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),x=round(x0,1),y=round(ry,1)))
    ch_y=y+top_level*16.2+10.0+1.1
    # nt = tracks after x-interval sharing (verified by assert in routing;
    # sharing depends only on x-intervals, invariant to strip y)
    nt={'SW':17,'IN':5,'FOLD':4,'NCASC':9,'PMIR':5}[name]
    top=ch_y+nt*PITCH+2.9
    pending.append([name,terms,ch_y,nt])
    info['bands'][name]=dict(y=round(y,1),h_um=round(top-y,1),nets=nt)
    return top

def pair_rows(name,Lg,pmos,devA,devB,n,W,devnets,x0=None):
    """ABBAABBA dispersion pair, 2-row cross-quad common centroid,
    dummy fingers both ends, rows centred on symmetry axis."""
    seq=[devA if a=='A' else devB for a in abba(2*n)]
    dum='DUM'+name
    devnets=dict(devnets); devnets[dum]=(devnets['_tap'],)*3
    Lrow=[(dum,W)]+[(d,W) for d in seq[:n]]+[(dum,W)]
    Rrow=[(dum,W)]+[(d,W) for d in seq[n:]][::-1]+[(dum,W)]
    if x0 is None:
        aw=row_width(Lg,Lrow,[(0,len(Lrow),devnets['_tap'])],devnets)
        x0=8.0+max(0.0,(FIELD_W-aw)/2)
    return [(x0,0,(Lg,pmos,Lrow,devnets,None)),
            (x0+(Lg+2.0)/2,1,(Lg,pmos,Rrow,devnets,None))]
def pair_rows_n(name,Lg,pmos,devA,devB,n,W,devnets,x0=None,nrows=3):
    """Multi-row common-centroid pair: ABBA dispersion per row,
    alternate rows reversed (cross-quad in y), dummy ends."""
    seq=[devA if a=='A' else devB for a in abba(2*n)]
    dum='DUM'+name
    devnets=dict(devnets); devnets[dum]=(devnets['_tap'],)*3
    per=len(seq)//nrows; rows=[]
    for r in range(nrows):
        part=seq[r*per:(r+1)*per]
        if r%2: part=part[::-1]
        row=[(dum,W)]+[(d,W) for d in part]+[(dum,W)]
        if x0 is None:
            aw=row_width(Lg,row,[(0,len(row),devnets['_tap'])],devnets)
            rx=8.0+max(0.0,(FIELD_W-aw)/2)
        else: rx=x0
        rows.append((rx+(Lg+2.0)/2*(r%2),r,(Lg,pmos,row,devnets,None)))
    return rows
def unit_pair_rows(name,Lg,pmos,devA,devB,n,W,devnets,x0=8.0,unit=2):
    """Multiplier unit blocks: unit-finger blocks of A/B in ABBA
    order (pair shares no S/D node, so blocks are separate active
    islands, fingers inside a block share diffusion)."""
    assert n%unit==0
    units=[devA if a=='A' else devB for a in abba(2*(n//unit))]
    seq=[d for u in units for d in [u]*unit]
    dum='DUM'+name
    devnets=dict(devnets); devnets[dum]=(devnets['_tap'],)*3
    half=len(seq)//2
    Lrow=[(dum,W)]+[(d,W) for d in seq[:half]]+[(dum,W)]
    Rrow=[(dum,W)]+[(d,W) for d in seq[half:]][::-1]+[(dum,W)]
    return [(x0,0,(Lg,pmos,Lrow,devnets,None)),
            (x0+(Lg+2.0)/2,1,(Lg,pmos,Rrow,devnets,None))]
def single_row(dev,n,W,devnets,dum):
    devnets=dict(devnets); devnets[dum]=(devnets['_tap'],)*3
    return [(dum,W)]+rep(dev,n,W)+[(dum,W)],devnets


y=8.0
# Signal flow bottom->top: SC switches, IN pair, FOLD, NCASC+TAIL, PMIR.
# ota_fc_v3 sizes [M mission086 scint_cs2]: mtail W80/L2, mp1/2 W120/L2,
# mnf1/2 W50/L2, mnc1/2 W40/L4, mpref/mpout W30/L2, mpc1/2 W120/L4.
# Bulk as-laid: mp nt, mnf/mnc vss, mpref/mpout vdd, mpc nb (common;
# schematic mnc bulk=nd, mpc2 bulk=no: retained deviation, PEX-simmed).
swn_dev={'s1n':('vin','ns','phi1'),'s2n':('vcm','ns','phi2'),
 's3n':('vcm','nbs','phi1'),'s4n':('inn','nbs','phi2'),
 's5n':('vdac','ndc','phi1'),'s6n':('vcm','ndc','phi2'),
 's7n':('vcm','nbd','phi1'),'s8n':('inn','nbd','phi2'),
 'srn':('out','inn','rst'),'DUMSWN':('vss','vss','vss'),'_tap':'vss'}
swp_dev={'s1p':('vin','ns','phi1b'),'s2p':('vcm','ns','phi2b'),
 's3p':('vcm','nbs','phi1b'),'s4p':('inn','nbs','phi2b'),
 's5p':('vdac','ndc','phi1b'),'s6p':('vcm','ndc','phi2b'),
 's7p':('vcm','nbd','phi1b'),'s8p':('inn','nbd','phi2b'),
 'srp':('out','inn','rstb'),'DUMSWP':('vdd','vdd','vdd'),'_tap':'vdd'}
swn=[('DUMSWN',2)]+[(d,2) for d in ('s1n','s2n','s3n','s4n','s5n','s6n','s7n','s8n','srn')]+[('DUMSWN',2)]
swp=[('DUMSWP',2)]+[(d,2) for d in ('s1p','s2p','s3p','s4p','s5p','s6p','s7p','s8p','srp')]+[('DUMSWP',2)]
y=place_strip('SW',y,[(8.0,0,(0.5,False,swn,swn_dev,None)),
                      (64.0,0,(0.5,True,swp,swp_dev,None))])
y=place_strip('IN',y,pair_rows('IN',2.0,True,'mp1','mp2',12,10,
       {'mp1':('nt','nd1','vcm'),'mp2':('nt','nd2','inn'),'_tap':'nt'}))
y=place_strip('FOLD',y,pair_rows('FOLD',2.0,False,'mnf1','mnf2',5,10,
       {'mnf1':('vss','nd1','pb_fold'),'mnf2':('vss','nd2','pb_fold'),'_tap':'vss'}))
# NOTE fold L: schematic mnf l=2u; row Lg must be 2 (fixed below via assert-free override)
nc_dev={'mnc1':('nd1','na','nb_cascn'),'mnc2':('nd2','out','nb_cascn'),'_tap':'vss'}
tail_dev={'mtail':('vdd','nt','pb_tail'),'DUMTAIL':('vdd','vdd','vdd'),'_tap':'vdd'}
tail_row=[('DUMTAIL',10)]+rep('mtail',8,10)+[('DUMTAIL',10)]
y=place_strip('NCASC',y,unit_pair_rows('NCASC',4.0,False,'mnc1','mnc2',4,10,nc_dev,x0=8.0)
  +[(88.0,0,(2.0,True,tail_row,tail_dev,None))])
pm_dev={'mpref':('vdd','nb','nb'),'mpout':('vdd','no','nb'),
 'mpc1':('nb','na','na'),'mpc2':('no','out','na'),'_tap':'vdd'}
mir_seq=[('mpref' if a=='A' else 'mpout') for a in abba(6)]
mir_row=[('DUMPMIR',10)]+[(d,10) for d in mir_seq]+[('DUMPMIR',10)]
pm_dev2=dict(pm_dev,DUMPMIR=('vdd','vdd','vdd'))
cas_seq=[('mpc1' if a=='A' else 'mpc2') for a in abba(24)]
cas_row=[('DUMPMCAS',10)]+[(d,10) for d in cas_seq]+[('DUMPMCAS',10)]
pm_dev3=dict(pm_dev,DUMPMCAS=('nb','nb','nb'))
y=place_strip('PMIR',y,[(40.0,0,(2.0,True,mir_row,pm_dev2,[(0,8,'vdd')])),
                        (8.0,1,(4.0,True,cas_row,pm_dev3,[(0,26,'nb')]))])
TOPY=y
strip_y={n:info['bands'][n]['y'] for n,_,_,_ in pending}
print('strips',info['bands'],'TOPY',round(TOPY,1))

# ---------- MIM caps overlaid over empties ----------
cap_list=[]
def mim_cap(name,strip,x,yy,w,h,top_net,bot_net,top_drop_x,bot_drop_x,direct=False):
    box('M4',x,yy,w+1.2,h+1.2); box('CAPMK',x,yy,w+1.2,h+1.2)
    box('M5',x+0.6,yy+0.6,w,h); box('FUSETOP',x+0.6,yy+0.6,w,h)
    box('MIMLMK',x+0.6,yy+0.6,w,0.1)
    vx=x+3.1
    while vx<x+0.6+w-2.0:
        vy=yy+3.1
        while vy<yy+0.6+h-2.0:
            via('VIA4',vx,vy); vy+=6.0
        vx+=6.0
    box('M5',top_drop_x-0.6,yy-2.3,1.2,3.5)
    if not direct:
        via('VIA4',top_drop_x,yy-1.7)
        box('M4',top_drop_x-0.5,yy-2.3,1.0,1.0); via('VIA3',top_drop_x,yy-1.7)
        box('M3',top_drop_x-0.5,yy-2.3,1.0,1.0); via('VIA2',top_drop_x,yy-1.7)
        box('M1',top_drop_x-0.5,yy-2.3,1.0,1.0)
    tab_x=bot_drop_x+2.5
    box('M4',tab_x-0.6,yy-3.4,1.2,4.0); via('VIA4',tab_x,yy-2.8)
    box('M5',bot_drop_x-0.6,yy-3.4,(tab_x+0.6)-(bot_drop_x-0.6),1.2)
    if not direct:
        via('VIA4',bot_drop_x,yy-2.8)
        box('M4',bot_drop_x-0.5,yy-3.4,1.0,1.2); via('VIA3',bot_drop_x,yy-2.8)
        box('M3',bot_drop_x-0.5,yy-3.4,1.0,1.2); via('VIA2',bot_drop_x,yy-2.8)
        box('M1',bot_drop_x-0.5,yy-3.4,1.0,1.2)
    if strip is not None:
        terms=next(p[1] for p in pending if p[0]==strip)
        terms.setdefault(top_net,[]).append((top_drop_x,yy-1.7,'cap',0,0))
        terms.setdefault(bot_net,[]).append((bot_drop_x,yy-2.8,'cap',0,0))
    cap_list.append(dict(name=name,top=top_net,bot=bot_net,w=w,h=h,
                         x=x,y=yy,pf=round(w*h*0.002,3)))
cap_direct=[]
def mim_cap_direct(name,x,yy,w,h,top_net,bot_net,top_drop_x,bot_drop_x):
    mim_cap(name,None,x,yy,w,h,top_net,bot_net,top_drop_x,bot_drop_x,direct=True)
    cap_direct.append((top_net,top_drop_x,yy-0.9,bot_net,bot_drop_x,yy-3.0))
# Unit MIM bank east of MOS field: unit 1pF (50x10, 2fF/um2),
# Cf=4u (4pF) Cs=2u (2pF) Cd=2u (2pF), sequence Cf Cs Cd Cf Cf Cd Cs Cf
# (centroids coincide), bottom plate to driven net, direct M5 to spine.
_seq=[('Cf','inn','out'),('Cs','nbs','ns'),('Cd','nbd','ndc'),('Cf','inn','out'),
      ('Cf','inn','out'),('Cd','nbd','ndc'),('Cs','nbs','ns'),('Cf','inn','out')]
_cnt={}
for ci,(nm,tn,bn) in enumerate(_seq):
    _cnt[nm]=_cnt.get(nm,0)+1
    mim_cap_direct(f'{nm}{_cnt[nm]-1}',132.0,14.0+ci*16.0,50,10,tn,bn,152.0,176.0)
info['caps']=cap_list

# ---------- routing: east spine, x-interval track sharing ----------
EXTERNAL={'vdd','vss','vin','vdac','vcm','out','pb_tail','pb_fold','nb_cascn','phi1','phi1b','phi2','phi2b','rst','rstb'}
NETS=[]
for _,terms,_,_ in pending:
    for n in terms:
        if n not in NETS: NETS.append(n)
strip_count={n:sum(1 for _,t,_,_ in pending if n in t) for n in NETS}
LOCAL={n for n in NETS if strip_count[n]==1 and n not in EXTERNAL and n not in ('ns','nbs','ndc','nbd','inn')}
info['local_nets']=sorted(LOCAL)
# trunk spans first (bus interval needs trunk x): span from strip channels
spans={}
for n in NETS:
    if n in LOCAL: continue
    chs=[(ch_y,ch_y+nt*PITCH) for _,terms,ch_y,nt in pending if n in terms]
    lo,hi=min(c[0] for c in chs)-0.5,max(c[1] for c in chs)
    if n in EXTERNAL: hi=max(TOPY-6.0,hi)
    for tn,tdx,ty_,bn,bdx,by_ in cap_direct:
        if n==tn: lo,hi=min(lo,ty_),max(hi,ty_)
        if n==bn: lo,hi=min(lo,by_),max(hi,by_)
    spans[n]=(max(lo-2.0,4.0),hi+2.0)
tracks=[]; trunk_x={}
for n in sorted(spans,key=lambda n:(spans[n][0],NETS.index(n))):
    lo,hi=spans[n]
    for ti,tr in enumerate(tracks):
        if all(hi<o[0] or lo>o[1] for o in tr):
            tr.append((lo,hi)); trunk_x[n]=ti; break
    else:
        tracks.append([(lo,hi)]); trunk_x[n]=len(tracks)-1
ntracks=len(tracks)
trunk_cx={n:SPINE_L+0.5+trunk_x[n]*PITCH for n in trunk_x}
info['trunk_cx']=trunk_cx; info['spine_tracks']=ntracks; info['nets']=len(NETS)
# per-strip bus track assignment by x-interval colouring
for name,terms,ch_y,nt in pending:
    intervals={}
    for net,ts in terms.items():
        xs=[t[0] for t in ts]
        if net in LOCAL:
            intervals[net]=(min(xs)-2.5,max(xs)+2.5)
        else:
            intervals[net]=(min(min(xs)-2.5,trunk_cx[net]-0.3),
                            max(max(xs)+2.5,trunk_cx[net]+0.3))
    track_of={}; track_iv=[]
    for net in sorted(terms,key=lambda n:(intervals[n][0],NETS.index(n))):
        lo,hi=intervals[net]
        for ti,ivs in enumerate(track_iv):
            if all(hi+1.0<o[0] or lo-1.0>o[1] for o in ivs):
                ivs.append((lo,hi)); track_of[net]=ti; break
        else:
            track_iv.append([(lo,hi)]); track_of[net]=len(track_iv)-1
    assert len(track_iv)<=nt,(name,len(track_iv),nt)
    info['bands'][name]['tracks_used']=len(track_iv)
    # assign M2 vertical x per terminal: spacing >=0.7 from other-net
    # verticals with overlapping y; M1 connector bar keeps VIA1 on metal
    # backtracking assignment of M2 vertical x per terminal
    flat=[(net,term) for net,ts in terms.items() for term in ts]
    flat.sort(key=lambda e:(0 if e[1][2]=='cap' else 1,e[1][0]))
    def cand_offsets(kind,Wf):
        if kind.startswith(('reg','gate')):
            lvl=int(kind[-1]); base=[0.0,0.66,-0.66,0.33][lvl%4]; return sorted([i*0.33 for i in range(-6,7)],key=lambda o:abs(o-base))
        if kind=='s': lo,hi=(-0.5,2.25) if Wf>=3 else (-0.5,0.5)
        elif kind=='d': lo,hi=(-2.25,0.5) if Wf>=3 else (-0.5,0.5)
        elif kind=='d2': lo,hi=(-2.25,0.5)
        elif kind in ('r','cap'): lo,hi=(-0.75,0.75)
        else: return sorted([i*0.33 for i in range(-6,7)],key=abs)
        offs=[i*0.25 for i in range(int(lo*4),int(hi*4)+1)]
        return sorted(offs,key=lambda o:(abs(o),o))
    placed=[]; rects=[]; vias=[]; assign={}
    nodes=[0]
    import sys; sys.setrecursionlimit(10000)
    def dfs(i):
        if i==len(flat): return True
        nodes[0]+=1
        assert nodes[0]<400000,(name,'dfs explosion',i)
        net,(tx,ty,kind,Wf,Lg)=flat[i]
        by=ch_y+track_of[net]*PITCH
        _last=max([s2 for _,s2,_,_ in placed if s2<=tx+0.5],default=tx-1.9)
        cand=[max(tx-1.2,_last+0.7)]
        cand+=[tx-1.2+i*0.1 for i in range(25)]
        _reuse=[s2 for n2,s2,_,_ in placed if n2==net]
        if _reuse: cand.append(_reuse[-1])
        cand=list(dict.fromkeys(round(c,3) for c in cand if abs(c-tx)<=1.2))
        if kind=='cap': cand=[tx]
        for cx in cand:
            if kind=='d2':
                vy=ty-0.55
                newrects=[(net,min(tx,cx)-0.25,ty-0.8,max(tx,cx)+0.25,ty-0.3),
                          (net,tx-0.25,ty-0.8,tx+0.25,ty+0.0)]
            elif kind in ('s','d') and Wf>=3:
                vy=ty+0.55
                newrects=[(net,min(tx,cx)-0.25,ty+0.3,max(tx,cx)+0.25,ty+0.8),
                          (net,tx-0.25,ty-0.6,tx+0.25,ty+0.8)]
            else:
                vy=ty
                newrects=[(net,min(tx,cx)-0.25,ty-0.25,max(tx,cx)+0.25,ty+0.25)]
            ok=True
            # VIA2 landing must not sit under a MIM FUSETOP (LVS via2.not(fusetop))
            for cap in cap_list:
                if cap['x']+0.47<cx<cap['x']+cap['w']+0.73 and \
                   cap['y']+0.47<by<cap['y']+cap['h']+0.73:
                    ok=False; break
            if ok:
              for n2,s2,ylo2,yhi2 in placed:
                  if n2!=net and abs(cx-s2)<0.7:
                      ok=False; break
              if ok:
                for vn,vx,vy2 in vias:
                    if vn!=net and abs(cx-vx)<0.54 and (abs(vy-vy2)<0.54 or abs(by-vy2)<0.54):
                        ok=False; break
            if ok:
                for _,r0,r1,r2,r3 in newrects:
                    for n2,a,b,c,d in rects:
                        if r0<c+0.25 and a<r2+0.25 and r1<d+0.25 and b<r3+0.25:
                            if n2==net and r0<c and a<r2 and r1<d and b<r3:
                                continue
                            ok=False; break
                    if not ok: break
            if not ok: continue
            placed.append((net,cx,min(ty,by),max(ty,by)))
            rects.extend(newrects); vias.append((net,cx,vy)); vias.append((net,cx,by))
            assign.setdefault(net,[]).append((tx,ty,kind,Wf,cx,by))
            return True
        print('GREEDYFAIL',name,i,net,round(tx,2),round(ty,2),kind,'placed near',[(n,round(s,2)) for n,s,_,_ in placed if abs(s-tx)<3])
        return False
    for i in range(len(flat)):
        assert dfs(i),(name,'no vertical assignment',i)
    info['bands'][name]['dfs_nodes']=nodes[0]
    for net,ts in terms.items():
        by=ch_y+track_of[net]*PITCH
        bx0,bx1=intervals[net]
        box('M3',bx0,by-0.19,bx1-bx0,0.38)
        if net not in LOCAL: via('VIA3',trunk_cx[net],by)
    for net,lst in assign.items():
        for tx,ty,kind,Wf,sx,by in lst:
            if kind=='d2':
                # drain escape bar below source rail
                box('M1',min(tx,sx)-0.25,ty-0.8,abs(sx-tx)+0.5,0.5)
                box('M1',tx-0.25,ty-0.8,0.5,0.8)
                vy=ty-0.55
            elif kind in ('s','d') and Wf>=3:
                # M1 bar above s/d straps (strap top ty-0.0, gate M1 ty+1.1)
                box('M1',min(tx,sx)-0.25,ty+0.3,abs(sx-tx)+0.5,0.5)
                box('M1',tx-0.25,ty-0.6,0.5,1.4)
                vy=ty+0.55
            else:
                if sx!=tx: box('M1',min(tx,sx)-0.25,ty-0.25,abs(sx-tx)+0.5,0.5)
                vy=ty
            via('VIA1',sx,vy)
            ylo,yhi=min(vy,by),max(vy,by)
            box('M2',sx-0.19,ylo-0.25,0.38,(yhi+0.25)-(ylo-0.25))
            via('VIA2',sx,by)
for ei,(n,(lo,hi)) in enumerate(spans.items()):
    box('M4',trunk_cx[n]-0.19,lo,0.38,hi-lo)
    ly_ = hi-0.5-(ei%5)*2.0 if n in EXTERNAL else (lo+hi)/2
    core.shapes(L['M4LBL']).insert(db.Text(n.upper(),db.Trans(
        db.Vector(round(trunk_cx[n]*1000),round(ly_*1000)))))
for top_net,tdx,ty_,bot_net,bdx,by_ in cap_direct:
    box('M5',tdx-0.6,ty_-0.6,trunk_cx[top_net]+0.6-(tdx-0.6),1.2)
    via('VIA4',trunk_cx[top_net],ty_)
    box('M5',bdx-0.6,by_-0.6,trunk_cx[bot_net]+0.6-(bdx-0.6),1.2)
    via('VIA4',trunk_cx[bot_net],by_)
# guard ring
gx0,gy0=0.8,1.2
gx1=SPINE_L+ntracks*PITCH+2.2; gy1=TOPY+1.0
for (x0_,y0_,w_,h_) in [(gx0,gy0,gx1-gx0,1.2),(gx0,gy1-1.2,gx1-gx0,1.2),
                        (gx0,gy0,1.2,gy1-gy0),(gx1-1.2,gy0,1.2,gy1-gy0)]:
    box('COMP',x0_,y0_,w_,h_); box('PPLUS',x0_-0.4,y0_-0.4,w_+0.8,h_+0.8)
    box('M1',x0_,y0_,w_,h_)
    xx=x0_+1.0
    while xx<x0_+w_-0.5 and h_<=1.2: contact(xx,y0_+0.6); xx+=6.0
via('VIA1',trunk_cx['vss'],1.8); box('M2',trunk_cx['vss']-0.25,1.55,0.5,3.8)
via('VIA2',trunk_cx['vss'],5.1); box('M3',trunk_cx['vss']-0.3,4.8,0.6,0.6)
via('VIA3',trunk_cx['vss'],5.1)
if spans['vss'][0]>4.8: box('M4',trunk_cx['vss']-0.19,4.8,0.38,spans['vss'][0]-4.8)

bb=core.bbox()
info['bbox_um']=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000]
info['area_um2']=round((bb.width()/1000)*(bb.height()/1000))
info['w_um']=round(bb.width()/1000,1); info['h_um']=round(bb.height()/1000,1)
info['area_vs123_pct']=0
def region(layer):
    r=db.Region(); r.insert(core.begin_shapes_rec(L[layer])); return r.merged()
for nm in ('COMP','POLY','M1','M2','M3','M4','M5'):
    reg=region(nm); info[nm+'_cov_pct']=round(100*reg.area()/1e6/info['area_um2'],2)
    mx=0
    for wy in range(int(bb.bottom/1000),int(bb.top/1000)-99,25):
        for wx in range(int(bb.left/1000),int(bb.right/1000)-99,25):
            win=db.Region(db.Box(wx*1000,wy*1000,(wx+100)*1000,(wy+100)*1000))
            mx=max(mx,(reg&win).area()/1e6/100)
    info[nm+'_maxwin100_pct']=round(mx,2)
ly.write(str(M/'int1_134.gds'))
ports=sorted(EXTERNAL)
lines=['* Mission128a Int1 augmented as-laid (dummies incl), 5LM',
 '.subckt INT1_134 '+' '.join(ports)]
dumagg={}
for dev,(typ,W,Lg,s,d,g,bulk) in sorted(REG.items()):
    if s==d==g==bulk:
        dumagg[(typ,Lg,s)]=dumagg.get((typ,Lg,s),0)+W; continue
    lines.append(f'M{dev} {d} {g} {s} {bulk} {typ} w={W:g}u l={Lg:g}u')
for (typ,Lg,net),W in sorted(dumagg.items()):
    lines.append(f'MDUM_{typ}_{Lg:g}_{net} {net} {net} {net} {net} {typ} w={W:g}u l={Lg:g}u')
for c in cap_list:
    lines.append(f'C{c["name"]} {c["bot"]} {c["top"]} cap_mim_2f0fF W={c["w"]}u L={c["h"]}u')
lines.append('.ends INT1_134')
(M/'int1_134_augmented.spice').write_text('\n'.join(lines)+'\n')
info['devices']=len(REG); info['ports']=ports
(M/'info134.json').write_text(json.dumps(info,indent=1))
print(json.dumps({k:info[k] for k in ('w_um','h_um','area_um2','area_vs123_pct','spine_tracks','nets','devices')},indent=1))
print('bands',info['bands']); print('local',info['local_nets'])
