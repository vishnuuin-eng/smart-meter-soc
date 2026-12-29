"""Mission122 PGA bottom-up layout, 5LM native.
Drawn: pga_core (w1.5 switches, Mission111 chosen) + buf_core + both
bias sets + R1/Rf real ppolyf_u + Cfb47p/Cnb/Cbnb 5LM MIM.
Excluded (separate blocks/ports): clockgen093, bootstrap drivers,
Cmid10p/Cl3p load caps, bias current sources (iref ports).
Primitives: gen115 finger_row/spine routing, gen121 mim_cap.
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
core = ly.create_cell('PGA122')
def box(layer,x,y,w,h):
    for v in (x,y,w,h): assert abs(v*200-round(v*200))<1e-6,(v,layer)
    assert w>0 and h>0,(layer,x,y,w,h)
    core.shapes(L[layer]).insert(db.Box(round(x*1000),round(y*1000),
                                     round((x+w)*1000),round((y+h)*1000)))
def contact(cx,cy): box('CONT',cx-0.11,cy-0.11,0.22,0.22)
def via(layer,cx,cy): box(layer,cx-0.13,cy-0.13,0.26,0.26)

# net registry for augmented spice: dev -> (type,Wtot,L,s,d,g,bulk)
REG={}
def reg(dev,typ,W,Lg,s,d,g,bulk):
    if dev in REG:
        r=REG[dev]; assert r[0]==typ and r[2]==Lg and r[3:]==(s,d,g,bulk),(dev,r)
        REG[dev]=(typ,r[1]+W,Lg,s,d,g,bulk)
    else: REG[dev]=(typ,W,Lg,s,d,g,bulk)

def finger_row(Lg,pmos,x0,y0,fingers,devnets,taps):
    pitch=Lg+2.35; Wmax=max(w for _,w in fingers)
    goff=[gi*5.2 for gi in range(len(taps))]
    def fx(i):
        gi=max(g for g,(a,b,tn) in enumerate(taps) if a<=i)
        return x0+i*pitch+goff[gi]
    fxs=[fx(i) for i in range(len(fingers))]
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
    for (dev,Wf),fx_ in zip(fingers,fxs):
        box('COMP',fx_,y0,Lg+2.0,Wf)
        box('POLY',fx_+1.0,y0-0.6,Lg,Wf+1.2)
        cys=[]; cy=y0+1.0
        while cy<y0+Wf-0.4: cys.append(cy); cy+=3.9
        if not cys: cys=[y0+Wf/2]
        for cy in cys:
            contact(fx_+0.5,cy); contact(fx_+Lg+1.5,cy)
        if Wf>=3:
            box('M1',fx_+0.25,y0+0.4,0.5,Wf-0.8)
            box('M1',fx_+Lg+1.25,y0+0.4,0.5,Wf-0.8)
        else:
            box('M1',fx_+0.25,y0+0.15,0.5,0.7 if Wf<=1 else 1.0)
            box('M1',fx_+Lg+1.25,y0+0.15,0.5,0.7 if Wf<=1 else 1.0)
        contact(fx_+1.0+Lg/2,y0+Wf+0.36)
        box('M1',fx_+0.8,y0+Wf+0.1,Lg+0.4,0.5)
        s,d,g=devnets[dev]
        ty=y0+max(Wf-1.0,Wf/2)
        terms.setdefault(s,[]).append((fx_+0.5,ty))
        terms.setdefault(d,[]).append((fx_+Lg+1.5,ty))
        terms.setdefault(g,[]).append((fx_+1.0+Lg/2,y0+Wf+0.36))
    for gi,(a,b,tn) in enumerate(taps):
        tx=fxs[a]-1.5
        box('M1',tx-0.5,y0-3.05,fxs[a]-(tx-0.5),0.7)
        terms.setdefault(tn,[]).append((tx,y0-2.7))
    return aw,terms,Wmax

def row_width(Lg,fingers,taps):
    return (len(fingers)-1)*(Lg+2.35)+(len(taps)-1)*5.2+Lg+2.0
def abba(n): return ['A' if i%4 in (0,3) else 'B' for i in range(n)]
def rep(dev,n,W): return [(dev,W)]*n

SPINE_L, SPINE_R = 220.0, 262.0
LEFT_R, RIGHT_L = SPINE_L-2.0, SPINE_R+2.0
info={'rows':{},'bands':{}}; pending=[]
def place_band(name,y,left,right,extras=()):
    terms={}; Wmax=0
    for side,row in (('L',left),('R',right)):
        if row is None: continue
        Lg,pmos,fingers,devnets,taps=row
        if taps is None: taps=[(0,len(fingers),devnets['_tap'])]
        aw=row_width(Lg,fingers,taps)
        x0=LEFT_R-aw if side=='L' else RIGHT_L
        _,t,Wm=finger_row(Lg,pmos,x0,y,fingers,devnets,taps)
        Wmax=max(Wmax,Wm)
        for n,ts in t.items(): terms.setdefault(n,[]).extend(ts)
        info['rows'][name+side]=dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),x=round(x0,1),y=round(y,1))
    for ename,ex,erow in extras:
        Lg,pmos,fingers,devnets,taps=erow
        if taps is None: taps=[(0,len(fingers),devnets['_tap'])]
        aw=row_width(Lg,fingers,taps)
        _,t,Wm=finger_row(Lg,pmos,ex,y,fingers,devnets,taps)
        for n,ts in t.items(): terms.setdefault(n,[]).extend(ts)
        info['rows'][ename]=dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),x=round(ex,1),y=round(y,1))
    ch_y=y+Wmax+1.6
    pending.append((name,terms,ch_y))
    top=ch_y+len(terms)*1.0+3.2
    info['bands'][name]=dict(y=round(y,1),h_um=round(top-y,1),nets=len(terms))
    return top

def pair(name,y,Lg,pmos,devA,devB,n,W,devnets):
    """ABBA common-centroid pair split mirrored L/R, dummies both ends."""
    seq=[devA if a=='A' else devB for a in abba(2*n)]
    dum='DUM'+name
    devnets=dict(devnets); devnets[dum]=(devnets['_tap'],)*3
    half=n
    Lrow=[(dum,W)]+[(d,W) for d in seq[:half]]+[(dum,W)]
    Rrow=[(dum,W)]+[(d,W) for d in seq[half:]][::-1]+[(dum,W)]
    return place_band(name,y,(Lg,pmos,Lrow,devnets,None),(Lg,pmos,Rrow,devnets,None))

# ---------- resistor arrays (gen115, per-row seg len) ----------
def resistor_array(x0,y0,seq,W):
    """seq: (tag,seg_len) tag Rf/R1/Rnb/dum; series U-turns per tag."""
    pitch_y=W+3.4; terms={}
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
        # entry left pad of first, exit: right if odd count else left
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
        terms.setdefault('vdd',[]).append((tx+0.5,y0-1.0))
    return terms,y0+ah,ends

y=8.0
# R1/Rf left, Rnb/Rbnb right-of-centre; channel above resistor band
seq=[('dum',22.785)]+[('Rf',22.785)]*3+[('R1',22.225)]+[('Rf',22.785)]*5+[('dum',22.785)]
t,yt,ends=resistor_array(30.0,y,seq,4.0)
terms=dict(t)
terms.setdefault('out',[]).append(ends['Rf'][0])
terms.setdefault('inn',[]).append(ends['Rf'][1])
terms.setdefault('vin',[]).append(ends['R1'][0])
terms.setdefault('inn',[]).append(ends['R1'][1])
info['res_Rf_L']=ends['Rf'][2]; info['res_R1_L']=ends['R1'][2]
seq2=[('dum',24.4)]+[('Rnb',24.4)]*10+[('dum',24.4)]
t2,yt2,ends2=resistor_array(120.0,y,seq2,1.0)
for n,ts in t2.items(): terms.setdefault(n,[]).extend(ts)
terms.setdefault('nb_cascn',[]).append(ends2['Rnb'][0])
terms.setdefault('nxb',[]).append(ends2['Rnb'][1])
info['res_Rnb_L']=ends2['Rnb'][2]
t3,yt3,ends3=resistor_array(320.0,y,seq2,1.0)
# rename tag in ends only; geometry identical
for n,ts in t3.items(): terms.setdefault(n,[]).extend(ts)
terms.setdefault('bnb_cascn',[]).append(ends3['Rnb'][0])
terms.setdefault('bnxb',[]).append(ends3['Rnb'][1])
pending.append(('RES',terms,max(yt,yt2)+2.0))
y=max(yt,yt2)+2.0+len(terms)+3.2
info['bands']['RES']=dict(y=8.0,h_um=round(y-8.0,1),nets=len(terms))

# ---------- PGA core bands ----------
# switch/clamp N band L0.5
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
y=place_band('SWN',y,(0.5,False,swnL,swn_dev,None),(0.5,False,swnR,swn_dev,None))
swp_dev={'swi1p':('inp','g1','chp_b'),'swi2p':('inn','g1','chp'),
 'swi3p':('inn','g2','chp_b'),'swi4p':('inp','g2','chp'),
 'DUMSWP':('vdd','vdd','vdd'),'_tap':'vdd'}
y=place_band('SWP',y,(0.5,True,[('DUMSWP',1.5),('swi1p',1.5),('swi2p',1.5),('DUMSWP',1.5)],swp_dev,None),
                     (0.5,True,[('DUMSWP',1.5),('swi3p',1.5),('swi4p',1.5),('DUMSWP',1.5)],swp_dev,None))
# fold N pair, ncasc N pair
y=pair('FOLD',y,6.0,False,'mnf1','mnf2',16,10,
       {'mnf1':('nd1b','vss','pb_fold'),'mnf2':('nd2b','vss','pb_fold'),'_tap':'vss'})
# nd1a-nd1b / nd2a-nd2b are 0.01ohm links in deck: same net in layout
# (rename fold drains to nd1a/nd2a via REG fix below)
y=pair('NCASC',y,3.0,False,'mnc1','mnc2',12,10,
       {'mnc1':('nd1c','na','nb_cascn'),'mnc2':('nd2c','mid','nb_cascn'),'_tap':'vss'})
y=pair('IN',y,2.0,True,'mp1','mp2',48,10,
       {'mp1':('nt','nd1a','g1'),'mp2':('nt','nd2a','g2'),'_tap':'nt'})
# tail + pmir/pcasc P band L2 (tail L1 separate)
tail_dev={'mtail':('vdd','nt','pb_tail'),'DUMTAIL':('vdd','vdd','vdd'),'_tap':'vdd'}
y=place_band('TAIL',y,(1.0,True,[('DUMTAIL',10)]+rep('mtail',24,10)+[('DUMTAIL',10)],tail_dev,None),
                      (1.0,True,[('DUMTAIL',10)]+rep('mtail',24,10)+[('DUMTAIL',10)],tail_dev,None))
pm_dev={'mpref':('vdd','nb','nb'),'mpout':('vdd','no','nb'),
 'mpc1':('nb','na','na'),'mpc2':('no','mid','na'),
 'DUMPMa':('vdd','vdd','vdd'),'DUMPMb':('nb','nb','nb'),'DUMPMc':('no','no','no')}
pmL=[('DUMPMa',10)]+rep('mpref',12,10)+rep('mpout',12,10)+[('DUMPMa',10)]
pmR=[('DUMPMb',10)]+rep('mpc1',16,10)+[('DUMPMb',10),('DUMPMc',10)]+rep('mpc2',16,10)+[('DUMPMc',10)]
y=place_band('PMIR',y,(2.0,True,pmL,pm_dev,[(0,26,'vdd')]),
                      (2.0,True,pmR,pm_dev,[(0,18,'nb'),(18,36,'no')]))
# bias P + N (both cores)
bp_dev={'mbpr':('vdd','pb_tail','pb_tail'),'mbbias':('vdd','pb_bias','pb_bias'),
 'srcnb':('vdd','nb_cascn','pb_bias'),'bmbpr':('vdd','bpb_tail','bpb_tail'),
 'bmbbias':('vdd','bpb_bias','bpb_bias'),'bsrcnb':('vdd','bnb_cascn','bpb_bias'),
 'DUMBP':('vdd','vdd','vdd'),'_tap':'vdd'}
y=place_band('BIASP',y,(2.0,True,[('DUMBP',10)]+rep('mbpr',6,10)+[('mbbias',10),('srcnb',10),('DUMBP',10)],bp_dev,None),
                       (2.0,True,[('DUMBP',10)]+rep('bmbpr',3,10)+[('bmbbias',10),('bsrcnb',10),('DUMBP',10)],bp_dev,None))
bn_dev={'mbnr':('pb_fold','vss','pb_fold'),'dnb':('nxb','vss','nxb'),
 'bmbnr':('bpb_fold','vss','bpb_fold'),'bdnb':('bnxb','vss','bnxb'),
 'DUMBN':('vss','vss','vss'),'_tap':'vss'}
y=place_band('BIASN',y,(6.0,False,[('DUMBN',10)]+rep('mbnr',2,10)+[('DUMBN',10)],bn_dev,None),
                       (6.0,False,[('DUMBN',10)]+rep('bmbnr',2,10)+[('DUMBN',10)],bn_dev,None),
  extras=[('DNBL',8.0,(8.0,False,[('DUMBN8',10),('dnb',10),('DUMBN8',10)],dict(bn_dev,DUMBN8=('vss','vss','vss')),None)),
          ('DNBR',400.0,(8.0,False,[('DUMBN8',10),('bdnb',10),('DUMBN8',10)],dict(bn_dev,DUMBN8=('vss','vss','vss')),None))])
# ---------- BUF core bands (b_ prefix nets) ----------
bswn_dev={k.replace('sw','bsw').replace('cl','bcl'):
    tuple(('b'+n if n in ('g1','g2','nd1a','nd2a','nd1c','nd2c','cla0','clb0') else
           'mid' if n=='inp' else 'out' if n=='inn' else n) for n in v)
    if isinstance(v,tuple) else v for k,v in swn_dev.items()}
bswn_dev['_tap']='vss'
def bmap(row): return [(d.replace('sw','bsw').replace('cl','bcl'),w) for d,w in row]
y=place_band('BSWN',y,(0.5,False,bmap(swnL),bswn_dev,None),(0.5,False,bmap(swnR),bswn_dev,None))
bswp_dev={k.replace('sw','bsw'):
    tuple(('b'+n if n in ('g1','g2') else 'mid' if n=='inp' else 'out' if n=='inn' else n) for n in v)
    if isinstance(v,tuple) else v for k,v in swp_dev.items()}
bswp_dev['_tap']='vdd'
y=place_band('BSWP',y,(0.5,True,bmap([('DUMSWP',1.5),('swi1p',1.5),('swi2p',1.5),('DUMSWP',1.5)]),bswp_dev,None),
                      (0.5,True,bmap([('DUMSWP',1.5),('swi3p',1.5),('swi4p',1.5),('DUMSWP',1.5)]),bswp_dev,None))
y=pair('BFOLD',y,6.0,False,'bmnf1','bmnf2',8,10,
       {'bmnf1':('bnd1b','vss','bpb_fold'),'bmnf2':('bnd2b','vss','bpb_fold'),'_tap':'vss'})
y=pair('BNCASC',y,3.0,False,'bmnc1','bmnc2',6,10,
       {'bmnc1':('bnd1c','bna','bnb_cascn'),'bmnc2':('bnd2c','out','bnb_cascn'),'_tap':'vss'})
y=pair('BIN',y,2.0,True,'bmp1','bmp2',8,10,
       {'bmp1':('bnt','bnd1a','bg1'),'bmp2':('bnt','bnd2a','bg2'),'_tap':'bnt'})
btail_dev={'bmtail':('vdd','bnt','bpb_tail'),'DUMBTAIL':('vdd','vdd','vdd'),'_tap':'vdd'}
y=place_band('BTAIL',y,(1.0,True,[('DUMBTAIL',10)]+rep('bmtail',12,10)+[('DUMBTAIL',10)],btail_dev,None),
                       (1.0,True,[('DUMBTAIL',10)]+rep('bmtail',12,10)+[('DUMBTAIL',10)],btail_dev,None))
bpm_dev={'bmpref':('vdd','bnb','bnb'),'bmpout':('vdd','bno','bnb'),
 'bmpc1':('bnb','bna','bna'),'bmpc2':('bno','out','bna'),
 'DUMBPMa':('vdd','vdd','vdd'),'DUMBPMb':('bnb','bnb','bnb'),'DUMBPMc':('bno','bno','bno')}
bpmL=[('DUMBPMa',10)]+rep('bmpref',6,10)+rep('bmpout',6,10)+[('DUMBPMa',10)]
bpmR=[('DUMBPMb',10)]+rep('bmpc1',8,10)+[('DUMBPMb',10),('DUMBPMc',10)]+rep('bmpc2',8,10)+[('DUMBPMc',10)]
y=place_band('BPMIR',y,(2.0,True,bpmL,bpm_dev,[(0,14,'vdd')]),
                       (2.0,True,bpmR,bpm_dev,[(0,10,'bnb'),(10,20,'bno')]))

# fold drain net merge nd1b->nd1a etc in REG (0.01ohm deck link)
for dev in list(REG):
    typ,W,Lg,s,d,g,bulk=REG[dev]
    m={'nd1b':'nd1a','nd2b':'nd2a','bnd1b':'bnd1a','bnd2b':'bnd2a'}
    REG[dev]=(typ,W,Lg,m.get(s,s),m.get(d,d),m.get(g,g),m.get(bulk,bulk))
# fix pending terms net names likewise
pending=[(n,{ {'nd1b':'nd1a','nd2b':'nd2a','bnd1b':'bnd1a','bnd2b':'bnd2a'}.get(k,k):v
              for k,v in t.items()},c) for n,t,c in pending]

# ---------- MIM cap band: Cfb47p + Cnb10p + Cbnb10p ----------
cap_terms={}; cap_list=[]
def mim_cap(name,x,yy,w,h,top_net,bot_net,top_drop_x,bot_drop_x):
    box('M4',x,yy,w+1.2,h+1.2); box('CAPMK',x,yy,w+1.2,h+1.2)
    box('M5',x+0.6,yy+0.6,w,h); box('FUSETOP',x+0.6,yy+0.6,w,h)
    box('MIMLMK',x+0.6,yy+0.6,w,0.1)
    vx=x+3.1
    while vx<x+0.6+w-2.0:
        vy=yy+3.1
        while vy<yy+0.6+h-2.0:
            via('VIA4',vx,vy); vy+=6.0
        vx+=6.0
    box('M5',top_drop_x-0.6,yy-2.3,1.2,3.5); via('VIA4',top_drop_x,yy-1.7)
    box('M4',top_drop_x-0.5,yy-2.3,1.0,1.0); via('VIA3',top_drop_x,yy-1.7)
    box('M3',top_drop_x-0.5,yy-2.3,1.0,1.0); via('VIA2',top_drop_x,yy-1.7)
    box('M1',top_drop_x-0.5,yy-2.3,1.0,1.0)
    cap_terms.setdefault(top_net,[]).append((top_drop_x,yy-1.7))
    tab_x=bot_drop_x+2.5
    box('M4',tab_x-0.6,yy-2.2,1.2,2.8); via('VIA4',tab_x,yy-1.6)
    box('M5',bot_drop_x-0.6,yy-2.2,(tab_x+0.6)-(bot_drop_x-0.6),1.2)
    via('VIA4',bot_drop_x,yy-1.6)
    box('M4',bot_drop_x-0.5,yy-2.5,1.0,1.2); via('VIA3',bot_drop_x,yy-2.0)
    box('M3',bot_drop_x-0.5,yy-2.5,1.0,1.0); via('VIA2',bot_drop_x,yy-2.0)
    box('M1',bot_drop_x-0.5,yy-2.5,1.0,1.0)
    cap_terms.setdefault(bot_net,[]).append((bot_drop_x,yy-2.0))
    cap_list.append(dict(name=name,top=top_net,bot=bot_net,w=w,h=h,pf=round(w*h*0.002,3)))
yC=y+14.0
for i,cx in enumerate((10.0,90.0,170.0)):
    mim_cap(f'Cfb{i}',cx,yC,75,100,'out','inn',cx+20.0,cx+55.0)
mim_cap('Cnb',255.0,yC,100,50,'nb_cascn','vss',285.0,330.0)
mim_cap('Cbnb',365.0,yC,100,50,'bnb_cascn','vss',395.0,440.0)
pending.append(('CAPS',cap_terms,y+1.0))
TOPY=yC+104.0
info['caps']=cap_list; info['bands']['CAPS']=dict(y=round(y,1),h_um=round(TOPY-y,1),nets=len(cap_terms))

# ---------- routing spine ----------
NETS=[]
for _,terms,_ in pending:
    for n in terms:
        if n not in NETS: NETS.append(n)
EXTERNAL={'vdd','vss','inp','vin','out','chn','chn_b','chp','chp_b','chbr','chbr_b',
          'pb_tail','pb_bias','pb_fold','bpb_tail','bpb_bias','bpb_fold'}
bus_ys={n:[] for n in NETS}; band_buses=[]
for name,terms,ch_y in pending:
    nets=sorted(terms,key=lambda n:NETS.index(n)); buses={}
    for ti,net in enumerate(nets):
        by=ch_y+ti*1.0; buses[net]=by; bus_ys[net].append(by)
    band_buses.append((name,terms,buses))
spans={}
for n in NETS:
    if not bus_ys[n]: continue
    lo,hi=min(bus_ys[n]),max(bus_ys[n])
    if n in EXTERNAL: hi=yC-6.0
    spans[n]=(lo-0.5,hi+0.5)
tracks=[]; trunk_x={}
for n in sorted(spans,key=lambda n:(spans[n][0],NETS.index(n))):
    lo,hi=spans[n]
    for ti,tr in enumerate(tracks):
        if all(hi<o[0] or lo>o[1] for o in tr):
            tr.append((lo,hi)); trunk_x[n]=ti; break
    else:
        tracks.append([(lo,hi)]); trunk_x[n]=len(tracks)-1
ntracks=len(tracks)
assert SPINE_L+ntracks<=SPINE_R+0.01,(ntracks,)
trunk_cx={n:SPINE_L+0.5+trunk_x[n]*1.0 for n in trunk_x}
info['trunk_cx']=trunk_cx; info['spine_tracks']=ntracks; info['nets']=len(NETS)
for name,terms,buses in band_buses:
    offsets={}; byx={}
    for net,ts in terms.items():
        for tx,ty in ts: byx.setdefault(round(tx,2),[]).append((net,tx,ty))
    for gx,grp in byx.items():
        if len({g[0] for g in grp})>1:
            for k,(net,tx,ty) in enumerate(sorted(grp,key=lambda g:-g[2])):
                offsets[(net,round(tx,2),round(ty,2))]=[0,0.75,-0.75,1.5,-1.5,2.25,-2.25][k%7]
    for net,ts in terms.items():
        by=buses[net]; xs=[t[0] for t in ts]
        bx0=min(min(xs)-2.5,trunk_cx[net]-0.3); bx1=max(max(xs)+2.5,trunk_cx[net]+0.3)
        box('M3',bx0,by-0.3,bx1-bx0,0.6); via('VIA3',trunk_cx[net],by)
        for tx,ty in ts:
            off=offsets.get((net,round(tx,2),round(ty,2)),0.0); sx=tx+off
            via('VIA1',sx,ty)
            ylo,yhi=min(ty,by),max(ty,by)
            box('M2',sx-0.2,ylo-0.25,0.4,(yhi+0.25)-(ylo-0.25))
            via('VIA2',sx,by)
for ei,(n,(lo,hi)) in enumerate(spans.items()):
    box('M4',trunk_cx[n]-0.3,lo,0.6,hi-lo)
    ly_ = hi-0.5-(ei%5)*2.0 if n in EXTERNAL else (lo+hi)/2
    core.shapes(L['M4LBL']).insert(db.Text(n.upper(),db.Trans(
        db.Vector(round(trunk_cx[n]*1000),round(ly_*1000)))))
# guard ring
gx0,gy0,gx1,gy1=-6.0,2.0,488.0,TOPY+2.0
for (x0_,y0_,w_,h_) in [(gx0,gy0,gx1-gx0,1.2),(gx0,gy1-1.2,gx1-gx0,1.2),
                        (gx0,gy0,1.2,gy1-gy0),(gx1-1.2,gy0,1.2,gy1-gy0)]:
    box('COMP',x0_,y0_,w_,h_); box('PPLUS',x0_-0.4,y0_-0.4,w_+0.8,h_+0.8)
    box('M1',x0_,y0_,w_,h_)
    xx=x0_+1.0
    while xx<x0_+w_-0.5 and h_<=1.2: contact(xx,y0_+0.6); xx+=6.0
via('VIA1',trunk_cx['vss'],2.6); box('M2',trunk_cx['vss']-0.25,2.35,0.5,3.0)
via('VIA2',trunk_cx['vss'],5.1); box('M3',trunk_cx['vss']-0.3,4.8,0.6,0.6)
via('VIA3',trunk_cx['vss'],5.1)
if spans['vss'][0]>4.8: box('M4',trunk_cx['vss']-0.3,4.8,0.6,spans['vss'][0]-4.8)

bb=core.bbox()
info['bbox_um']=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000]
info['area_um2']=round((bb.width()/1000)*(bb.height()/1000))
info['w_um']=round(bb.width()/1000,1); info['h_um']=round(bb.height()/1000,1)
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
ly.write(str(M/'pga122.gds'))
# augmented spice
ports=sorted(EXTERNAL)
lines=['* Mission122 PGA augmented as-laid (dummies incl), 5LM',
 '.subckt PGA122 '+' '.join(ports)]
dumagg={}
for dev,(typ,W,Lg,s,d,g,bulk) in sorted(REG.items()):
    if s==d==g==bulk:
        dumagg[(typ,Lg,s)]=dumagg.get((typ,Lg,s),0)+W; continue
    lines.append(f'M{dev} {d} {g} {s} {bulk} {typ} w={W:g}u l={Lg:g}u')
for (typ,Lg,net),W in sorted(dumagg.items()):
    lines.append(f'MDUM_{typ}_{Lg:g}_{net} {net} {net} {net} {net} {typ} w={W:g}u l={Lg:g}u')
lines.append('RRf out inn vdd 15949.5 ppolyf_u L=182.28U W=4U')
lines.append('RR1 vin inn vdd 1944.6875 ppolyf_u L=22.225U W=4U')
lines.append('RRnb nb_cascn nxb vdd 85400 ppolyf_u L=244U W=1U')
lines.append('RRbnb bnb_cascn bnxb vdd 85400 ppolyf_u L=244U W=1U')
lines.append('RRdum vdd vdd vdd 679.555423622 ppolyf_u L=23.2990430956U W=12U')
for c in cap_list:
    lines.append(f'C{c["name"]} {c["bot"]} {c["top"]} cap_mim_2f0fF W={c["w"]}u L={c["h"]}u')
lines.append('.ends PGA122')
(M/'pga122_augmented.spice').write_text('\n'.join(lines)+'\n')
info['devices']=len(REG); info['ports']=ports
(M/'info122.json').write_text(json.dumps(info,indent=1))
print(json.dumps({k:info[k] for k in ('w_um','h_um','area_um2','spine_tracks','nets','devices')},indent=1))
print('bands',info['bands'])
