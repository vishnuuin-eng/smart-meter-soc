"""Mission124 PGA layout redesign: multiplier/fingering concepts.
Owner rejected Mission123 (separate active island per finger, east
spine blob, cap plate over input pair, strips not signal flow).
124: TRUE shared-diffusion multi-finger arrays (continuous COMP,
shared S/D regions, even fingers, drains inside where possible,
dummy fingers both ends, gate contact+strap both ends), ABBAABBA
dispersion (not AAAA..BBBB), 2-row cross-quad common centroid,
multiplier unit blocks (2-finger units ABBA) where matched pair
shares no S/D node (NCASC), unit-resistor 3x3 common-centroid
Rf/R1 (R1 centre, Rf ring), ABBA resistor columns Rnb/Rbnb,
unit MIM caps bottom-plate to driven/quiet net, caps NOT over
input pair, signal-flow strip order, rows centred on symmetry
axis. Same schematic/devices/sizes as Mission111/123 (w1.5
switches, iref18uA; clockgen/drivers/Cmid/Cl excluded), 5LM.
"""
import json, pathlib, klayout.db as db
M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), VIA4=(41,0), M5=(81,0),
    SAB=(49,0), RESMK=(110,5), FUSETOP=(75,0), CAPMK=(117,5),
    MIMLMK=(117,10), M4LBL=(46,10)).items()}
core = ly.create_cell('PGA134')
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
PITCH=0.66; SPINE_L=277.5; FIELD_W=210.0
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
    NT={'SW':18,'FOLD':4,'NCASC':9,'TAIL':3,'PMIR':5,'BIAS':10,'BSW':17,
        'BPMIR':6,'BFOLD':9,'BNCBIN':9,'IN':5,'RES':10}
    nt=NT.get(name,len(set(terms)|set(reserve)))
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

# ---------- resistor arrays (122 primitive, 2-column fold) ----------
def resistor_array(x0,y0,seq,W):
    pitch_y=W+2.2; terms={}
    for i,(tag,seg) in enumerate(seq):
        sy=y0+i*pitch_y
        box('POLY',x0-1.6,sy,seg+3.2,W)
        box('PPLUS',x0-2.0,sy-0.4,seg+4.0,W+0.8)
        box('SAB',x0,sy-0.28,seg,W+0.56)
        box('RESMK',x0,sy,seg,W)
        for ex in (x0-0.8,x0+seg+0.8):
            contact(ex,sy+W/2); box('M1',ex-1.8,sy+W/2-0.45,3.6,0.9)
        if tag=='dum':
            box('M1',x0-6.6,sy+W/2-0.45,7.4,0.9)
            box('M1',x0+seg-1.0,sy+W/2-0.45,7.6,0.9)
    from collections import defaultdict
    bytag=defaultdict(list)
    for i,(tag,seg) in enumerate(seq):
        if tag!='dum': bytag[tag].append(i)
    ends={}
    for tag,idxs in bytag.items():
        for k in range(len(idxs)-1):
            i,j=idxs[k],idxs[k+1]; seg=seq[i][1]
            sy=y0+i*pitch_y+W/2; sy2=y0+j*pitch_y+W/2
            if k%2==0:
                box('M1',x0+seg+3.2,sy-0.45,0.9,(sy2-sy)+0.9)
                box('M1',x0+seg+0.35,sy-0.45,3.75,0.9)
                box('M1',x0+seg+0.35,sy2-0.45,3.75,0.9)
            else:
                box('M1',x0-4.1,sy-0.45,0.9,(sy2-sy)+0.9)
                box('M1',x0-4.1,sy-0.45,3.75,0.9)
                box('M1',x0-4.1,sy2-0.45,3.75,0.9)
        e=(x0-0.8,y0+idxs[0]*pitch_y+W/2)
        xside = x0+seq[idxs[-1]][1]+0.8 if len(idxs)%2==1 else x0-0.8
        x_=(xside,y0+idxs[-1]*pitch_y+W/2)
        ends[tag]=(e,x_,sum(seq[i][1] for i in idxs))
    maxseg=max(s for _,s in seq); ah=len(seq)*pitch_y
    box('NWELL',x0-7.6,y0-3.0,maxseg+15.2,ah+6.0)
    for tx in (x0-6.6,x0+maxseg+5.6):
        box('COMP',tx,y0-2.0,1.0,ah+4.0)
        box('NPLUS',tx-0.4,y0-2.4,1.8,ah+4.8)
        box('M1',tx,y0-2.0,1.0,ah+4.0)
        cy=y0-1.0
        while cy<y0+ah+1.5: contact(tx+0.5,cy); cy+=6.0
        terms.setdefault('vdd',[]).append((tx+0.5,y0-1.0,'tap',0,0))
    return terms,y0+ah,ends

y=8.0
# RES strip (bottom, feedback): Rf/R1 3x3 common-centroid grid
# (R1 centre segment, 8 Rf segments ring, dummy rows top/bottom)
# + Rnb/Rbnb ABBA unit columns (unit L12.2/W1, 20 units each).
terms={}; yt_max=0
def res_col(x0,seq,W):
    global yt_max
    t_,yt,ends=resistor_array(x0,y,seq,W)
    for n,ts in t_.items(): terms.setdefault(n,[]).extend(ts)
    yt_max=max(yt_max,yt); return ends
# Rf columns A|B(R1 centre)|C
eA=res_col(16.0,[('dum',22.785)]+[('Rf',22.785)]*3+[('dum',22.785)],4.0)
eB=res_col(55.2,[('dum',22.785),('Rf',22.785),('R1',22.225),('Rf',22.785),('dum',22.785)],4.0)
eC=res_col(94.4,[('dum',22.785)]+[('Rf',22.785)]*3+[('dum',22.785)],4.0)
terms.setdefault('out',[]).append(eA['Rf'][0]+('r',0,0))
terms.setdefault('rf_m1',[]).append(eA['Rf'][1]+('r',0,0)); terms.setdefault('rf_m1',[]).append(eB['Rf'][0]+('r',0,0))
terms.setdefault('rf_m2',[]).append(eB['Rf'][1]+('r',0,0)); terms.setdefault('rf_m2',[]).append(eC['Rf'][0]+('r',0,0))
terms.setdefault('inn',[]).append(eC['Rf'][1]+('r',0,0))
terms.setdefault('vin',[]).append(eB['R1'][0]+('r',0,0)); terms.setdefault('inn',[]).append(eB['R1'][1]+('r',0,0))
info['res_Rf_L']=eA['Rf'][2]+eB['Rf'][2]+eC['Rf'][2]; info['res_R1_L']=eB['R1'][2]
# Rnb/Rbnb ABBA columns: Rnb | Rbnb | Rbnb | Rnb, unit L12.2
rnb_ends={}
for ci,(x0,tag) in enumerate([(133.0,'nb'),(159.0,'bnb'),(185.0,'bnb'),(211.0,'nb')]):
    seq=[('dum',12.2)]+[('Rnb',12.2)]*10+[('dum',12.2)]
    e=res_col(x0,seq,1.0)
    rnb_ends.setdefault(tag,[]).append(e['Rnb'])
for tag,mid in (('nb','rnb_mid'),('bnb','rbnb_mid')):
    e1,e2=rnb_ends[tag]
    terms.setdefault(tag+'_cascn',[]).append(e1[0]+('r',0,0))
    terms.setdefault(mid,[]).append(e1[1]+('r',0,0)); terms.setdefault(mid,[]).append(e2[0]+('r',0,0))
    terms.setdefault(('nxb' if tag=='nb' else 'bnxb'),[]).append(e2[1]+('r',0,0))
    info['res_R'+tag+'_L']=e1[2]+e2[2]
ch_y=yt_max+4.0; nt=10
pending.append(['RES',terms,ch_y,nt])
y=ch_y+nt*PITCH+2.9
info['bands']['RES']=dict(y=8.0,h_um=round(y-8.0,1),nets=nt)

bn_dev_early={'dnb':('nxb','vss','nxb'),'bdnb':('bnxb','vss','bnxb'),
 'DUMBN8':('vss','vss','vss'),'_tap':'vss'}
swn_dev={'swi1n':('inp','g1','chn'),'swi2n':('inn','g1','chn_b'),
 'swi3n':('inn','g2','chn'),'swi4n':('inp','g2','chn_b'),
 'swm1n':('nd1a','nd1c','chbr'),'swm2n':('nd1a','nd2c','chbr_b'),
 'swm3n':('nd2a','nd2c','chbr'),'swm4n':('nd2a','nd1c','chbr_b'),
 'cla0':('nd1a','cla0','nd1a'),'cla1':('cla0','vss','cla0'),
 'clb0':('nd2a','clb0','nd2a'),'clb1':('clb0','vss','clb0'),
 'DUMSWN':('vss','vss','vss'),'_tap':'vss'}
swnL=[('DUMSWN',10),('cla0',10),('cla1',10),('swm1n',1),('swm2n',1),
      ('swi1n',1.5),('swi2n',1.5),('DUMSWN',10)]
swnR=[('DUMSWN',10),('swi3n',1.5),('swi4n',1.5),('swm3n',1),('swm4n',1),
      ('clb0',10),('clb1',10),('DUMSWN',10)]
swp_dev={'swi1p':('inp','g1','chp_b'),'swi2p':('inn','g1','chp'),
 'swi3p':('inn','g2','chp_b'),'swi4p':('inp','g2','chp'),
 'DUMSWP':('vdd','vdd','vdd'),'_tap':'vdd'}
swpL=[('DUMSWP',1.5),('swi1p',1.5),('swi2p',1.5),('DUMSWP',1.5)]
swpR=[('DUMSWP',1.5),('swi3p',1.5),('swi4p',1.5),('DUMSWP',1.5)]
def sw_rows(swn,swp,devn,devp):
    # symmetric L/R switch halves about axis, PMOS TG beside NMOS
    return [(20.0,0,(0.5,False,swn[0],devn,None)),(48.0,0,(0.5,True,swp[0],devp,None)),
            (116.0,0,(0.5,True,swp[1],devp,None)),(144.0,0,(0.5,False,swn[1],devn,None))]
# signal flow bottom->top: IN pair, chop switches, fold, cascode+tail,
# PMOS mirror/cascode, bias, then buffer, feedback RES at bottom.
y=place_strip('IN',y,pair_rows('IN',2.0,True,'mp1','mp2',48,10,
       {'mp1':('nt','nd1a','g1'),'mp2':('nt','nd2a','g2'),'_tap':'nt'}))
y=place_strip('SW',y,sw_rows((swnL,swnR),(swpL,swpR),swn_dev,swp_dev)
  +[(68.0,0,(8.0,False,[('DUMBN8',10),('dnb',10),('DUMBN8',10)],bn_dev_early,None))])
y=place_strip('FOLD',y,pair_rows('FOLD',6.0,False,'mnf1','mnf2',16,10,
       {'mnf1':('nd1b','vss','pb_fold'),'mnf2':('nd2b','vss','pb_fold'),'_tap':'vss'},x0=16.0))
nc_dev={'mnc1':('nd1c','na','nb_cascn'),'mnc2':('nd2c','mid','nb_cascn'),'_tap':'vss'}
tail_dev={'mtail':('vdd','nt','pb_tail'),'DUMTAIL':('vdd','vdd','vdd'),'_tap':'vdd'}
tail_row=[('DUMTAIL',10)]+rep('mtail',24,10)+[('DUMTAIL',10)]
y=place_strip('NCASC',y,unit_pair_rows('NCASC',3.0,False,'mnc1','mnc2',12,10,nc_dev,x0=8.0)
  +[(88.0,0,(1.0,True,tail_row,tail_dev,None)),
    (89.5,1,(1.0,True,tail_row,tail_dev,None))])
pm_dev={'mpref':('vdd','nb','nb'),'mpout':('vdd','no','nb'),
 'mpc1':('nb','na','na'),'mpc2':('no','mid','na'),
 '_tap':'vdd'}
# mirror ABBA single row (common source vdd) + cascode ABBA pair
# (common drain na), both shared-diffusion
mir_seq=[('mpref' if a=='A' else 'mpout') for a in abba(24)]
mir_row=[('DUMPMIR',10)]+[(d,10) for d in mir_seq]+[('DUMPMIR',10)]
pm_dev2=dict(pm_dev,DUMPMIR=('vdd','vdd','vdd'))
cas_seq=[('mpc1' if a=='A' else 'mpc2') for a in abba(32)]
cas_row=[('DUMPMCAS',10)]+[(d,10) for d in cas_seq]+[('DUMPMCAS',10)]
pm_dev3=dict(pm_dev,DUMPMCAS=('nb','nb','nb'))
y=place_strip('PMIR',y,[(33.0,0,(2.0,True,mir_row,pm_dev2,[(0,26,'vdd')])),
                        (17.0,1,(2.0,True,cas_row,pm_dev3,[(0,34,'nb')]))])
bp_dev={'mbpr':('vdd','pb_tail','pb_tail'),'mbbias':('vdd','pb_bias','pb_bias'),
 'srcnb':('vdd','nb_cascn','pb_bias'),'bmbpr':('vdd','bpb_tail','bpb_tail'),
 'bmbbias':('vdd','bpb_bias','bpb_bias'),'bsrcnb':('vdd','bnb_cascn','bpb_bias'),
 'DUMBP':('vdd','vdd','vdd'),'_tap':'vdd'}
bn_dev={'mbnr':('pb_fold','vss','pb_fold'),'dnb':('nxb','vss','nxb'),
 'bmbnr':('bpb_fold','vss','bpb_fold'),'bdnb':('bnxb','vss','bnxb'),
 'DUMBN':('vss','vss','vss'),'DUMBN8':('vss','vss','vss'),'_tap':'vss'}
y=place_strip('BIAS',y,[
  (8.0,0,(2.0,True,[('DUMBP',10)]+rep('mbpr',6,10)+[('mbbias',10),('srcnb',10),('DUMBP',10)],bp_dev,None)),
  (56.0,0,(2.0,True,[('DUMBP',10)]+rep('bmbpr',3,10)+[('bmbbias',10),('bsrcnb',10),('DUMBP',10)],bp_dev,None)),
  (92.0,0,(6.0,False,[('DUMBN',10)]+rep('mbnr',2,10)+[('DUMBN',10)],bn_dev,None)),
  (128.0,0,(6.0,False,[('DUMBN',10)]+rep('bmbnr',2,10)+[('DUMBN',10)],bn_dev,None)),
  ])
bswn_dev={k.replace('sw','bsw').replace('cl','bcl'):
    tuple(('b'+n if n in ('g1','g2','nd1a','nd2a','nd1c','nd2c','cla0','clb0') else
           'mid' if n=='inp' else 'out' if n=='inn' else n) for n in v)
    if isinstance(v,tuple) else v for k,v in swn_dev.items()}
bswn_dev['_tap']='vss'
def bmap(row): return [(d.replace('sw','bsw').replace('cl','bcl'),w) for d,w in row]
bswp_dev={k.replace('sw','bsw'):
    tuple(('b'+n if n in ('g1','g2') else 'mid' if n=='inp' else 'out' if n=='inn' else n) for n in v)
    if isinstance(v,tuple) else v for k,v in swp_dev.items()}
bswp_dev['_tap']='vdd'
y=place_strip('BSW',y,sw_rows((bmap(swnL),bmap(swnR)),(bmap(swpL),bmap(swpR)),bswn_dev,bswp_dev))
bnc_dev={'bmnc1':('bnd1c','bna','bnb_cascn'),'bmnc2':('bnd2c','out','bnb_cascn'),'_tap':'vss'}
bpm_dev={'bmpref':('vdd','bnb','bnb'),'bmpout':('vdd','bno','bnb'),
 'bmpc1':('bnb','bna','bna'),'bmpc2':('bno','out','bna'),'_tap':'vdd'}
bmir_seq=[('bmpref' if a=='A' else 'bmpout') for a in abba(12)]
bmir_row=[('DUMBPMIR',10)]+[(d,10) for d in bmir_seq]+[('DUMBPMIR',10)]
bpm_dev2=dict(bpm_dev,DUMBPMIR=('vdd','vdd','vdd'))
bcas_seq=[('bmpc1' if a=='A' else 'bmpc2') for a in abba(16)]
bcas_row=[('DUMBPMCAS',10)]+[(d,10) for d in bcas_seq]+[('DUMBPMCAS',10)]
bpm_dev3=dict(bpm_dev,DUMBPMCAS=('bnb','bnb','bnb'))
y=place_strip('BNCBIN',y,unit_pair_rows('BNCASC',3.0,False,'bmnc1','bmnc2',6,10,bnc_dev,x0=8.0)
  +[(62.0,0,(2.0,True,bmir_row,bpm_dev2,[(0,14,'vdd')])),
    (62.0,1,(2.0,True,bcas_row,bpm_dev3,[(0,18,'bnb')]))]
  +[(140.0,0,(8.0,False,[('DUMBN8',10),('bdnb',10),('DUMBN8',10)],bn_dev_early,None))])
btail_dev={'bmtail':('vdd','bnt','bpb_tail'),'DUMBTAIL':('vdd','vdd','vdd'),'_tap':'vdd'}
btail_row=[('DUMBTAIL',10)]+rep('bmtail',12,10)+[('DUMBTAIL',10)]
y=place_strip('BFOLD',y,pair_rows('BFOLD',6.0,False,'bmnf1','bmnf2',8,10,
       {'bmnf1':('bnd1b','vss','bpb_fold'),'bmnf2':('bnd2b','vss','bpb_fold'),'_tap':'vss'},x0=8.0)
  +pair_rows('BIN',2.0,True,'bmp1','bmp2',8,10,
       {'bmp1':('bnt','bnd1a','bg1'),'bmp2':('bnt','bnd2a','bg2'),'_tap':'bnt'},x0=96.0)
  +[(144.0,0,(1.0,True,btail_row,btail_dev,None)),
    (145.5,1,(1.0,True,btail_row,btail_dev,None))])
TOPY=y
# fold drain net merge nd1b->nd1a etc (0.01ohm deck link)
for dev in list(REG):
    typ,W,Lg,s,d,g,bulk=REG[dev]
    m={'nd1b':'nd1a','nd2b':'nd2a','bnd1b':'bnd1a','bnd2b':'bnd2a'}
    REG[dev]=(typ,W,Lg,m.get(s,s),m.get(d,d),m.get(g,g),m.get(bulk,bulk))
_ren={'nd1b':'nd1a','nd2b':'nd2a','bnd1b':'bnd1a','bnd2b':'bnd2a'}
_pending=[]
for n,t,c,nt in pending:
    mt={}
    for k,v in t.items(): mt.setdefault(_ren.get(k,k),[]).extend(v)
    _pending.append([n,mt,c,nt])
pending=_pending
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
# Cfb east column over empties; terminals route direct on M5 east to
# spine trunks (no VIA2 landing under FUSETOP: LVS via2.not(fusetop))
cap_direct=[]
def mim_cap_direct(name,x,yy,w,h,top_net,bot_net,top_drop_x,bot_drop_x):
    mim_cap(name,None,x,yy,w,h,top_net,bot_net,top_drop_x,bot_drop_x,direct=True)
    cap_direct.append((top_net,top_drop_x,yy-0.9,bot_net,bot_drop_x,yy-3.0))
# Cfb unit bank east of MOS field (NOT over input pair), bottom
# plate to driven 'out' (shield), top plate to sensitive 'inn'
_cap_y0=info['bands']['SW']['y']
for ci in range(3):
    mim_cap_direct(f'Cfb{ci}',170.0,_cap_y0+ci*81.5,100,75,'inn','out',190.0,240.0)
# Cnb/Cbnb unit caps over RES grid (bottom vss shields resistors)
mim_cap('Cnb0','RES',16.0,7.0,62.5,40,'nb_cascn','vss',36.0,58.0)
mim_cap('Cnb1','RES',81.4,7.0,62.5,40,'nb_cascn','vss',100.9,126.9)
mim_cap('Cbnb0','RES',146.8,7.0,62.5,40,'bnb_cascn','vss',166.3,188.3)
mim_cap('Cbnb1','RES',212.2,7.0,62.5,40,'bnb_cascn','vss',231.7,253.7)
info['caps']=cap_list

# ---------- routing: east spine, x-interval track sharing ----------
EXTERNAL={'vdd','vss','inp','vin','out','chn','chn_b','chp','chp_b','chbr','chbr_b',
          'pb_tail','pb_bias','pb_fold','bpb_tail','bpb_bias','bpb_fold'}
NETS=[]
for _,terms,_,_ in pending:
    for n in terms:
        if n not in NETS: NETS.append(n)
strip_count={n:sum(1 for _,t,_,_ in pending if n in t) for n in NETS}
LOCAL={n for n in NETS if strip_count[n]==1 and n not in EXTERNAL}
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
info['area_vs123_pct']=round(100*(1-info['area_um2']/114867),1)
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
ly.write(str(M/'pga134.gds'))
ports=sorted(EXTERNAL)
lines=['* Mission134B PGA compacted augmented as-laid (dummies incl), 5LM',
 '.subckt PGA134 '+' '.join(ports)]
dumagg={}
for dev,(typ,W,Lg,s,d,g,bulk) in sorted(REG.items()):
    if s==d==g==bulk:
        dumagg[(typ,Lg,s)]=dumagg.get((typ,Lg,s),0)+W; continue
    lines.append(f'M{dev} {d} {g} {s} {bulk} {typ} w={W:g}u l={Lg:g}u')
for (typ,Lg,net),W in sorted(dumagg.items()):
    lines.append(f'MDUM_{typ}_{Lg:g}_{net} {net} {net} {net} {net} {typ} w={W:g}u l={Lg:g}u')
lines.append('RRfA out rf_m1 vdd 5977.5 ppolyf_u L=68.355U W=4U')
lines.append('RRfB rf_m1 rf_m2 vdd 3985 ppolyf_u L=45.57U W=4U')
lines.append('RRfC rf_m2 inn vdd 5977.5 ppolyf_u L=68.355U W=4U')
lines.append('RR1 vin inn vdd 1944.6875 ppolyf_u L=22.225U W=4U')
lines.append('RRnbA nb_cascn rnb_mid vdd 42700 ppolyf_u L=122U W=1U')
lines.append('RRnbB rnb_mid nxb vdd 42700 ppolyf_u L=122U W=1U')
lines.append('RRbnbA bnb_cascn rbnb_mid vdd 42700 ppolyf_u L=122U W=1U')
lines.append('RRbnbB rbnb_mid bnxb vdd 42700 ppolyf_u L=122U W=1U')
lines.append('RRdum vdd vdd vdd 204.790666835 ppolyf_u L=18.7237181106U W=32U')
for c in cap_list:
    lines.append(f'C{c["name"]} {c["bot"]} {c["top"]} cap_mim_2f0fF W={c["w"]}u L={c["h"]}u')
lines.append('.ends PGA134')
(M/'pga134_augmented.spice').write_text('\n'.join(lines)+'\n')
info['devices']=len(REG); info['ports']=ports
(M/'info134.json').write_text(json.dumps(info,indent=1))
print(json.dumps({k:info[k] for k in ('w_um','h_um','area_um2','area_vs123_pct','spine_tracks','nets','devices')},indent=1))
print('bands',info['bands']); print('local',info['local_nets'])
