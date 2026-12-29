"""Mission123 PGA optimised compact layout, 5LM native.
Same schematic/devices/sizes/matching sequences as Mission122
(Mission111 w1.5 switches, iref18uA clockgen excluded, bootstrap
drivers/Cmid/Cl excluded, native 5LM M4/M5 MIM-B).
Optimisations vs 122 (494.8x543.2=268,775um2):
- ABBA pairs stacked 2-level (same finger sequences, centroid
  between levels) instead of split L/R of a central spine.
- Small bands nested into shared strips (SWN+SWP, BIASP+BIASN+DNB,
  BSWN+BSWP, BFOLD+BTAIL, BNCASC+BIN): fewer bus channels, nets
  appearing once per strip.
- Resistors folded into 2 columns each (Rf/R1, Rnb, Rbnb),
  segment L/W unchanged, dummy ends each column.
- MIM caps overlaid on M4/M5 over empties (east column over
  switch/fold/bias/BUF empties, Cnb over RES) instead of cap band.
  No M4 trunk under plates (spine east of plates), no VIA3 under
  plates except cap terminal drops south of plate edge.
- East routing spine sized to actual trunk tracks, 0.8um pitch
  (M3/M4 min w/s 0.28/0.28, bus/trunk w0.44), channel track
  sharing by x-interval colouring (local nets share tracks),
  tighter channel overhead.
Primitives: gen122 finger_row/resistor_array/mim_cap unchanged.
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
core = ly.create_cell('PGA123')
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
    # contiguous same-net runs >=4 (W>=3): source/gate M1 rails, one
    # terminal per run; drains of source-railed fingers escape below rail
    def runs(idx):
        out=[]; i=0
        while i<len(fingers):
            net=devnets[fingers[i][0]][idx]; j=i
            while j+1<len(fingers) and devnets[fingers[j+1][0]][idx]==net \
                    and fingers[j+1][1]==fingers[i][1]:
                j+=1
            if j-i+1>=4 and fingers[i][1]>=3: out.append((i,j,net))
            i=j+1
        return out
    s_rail={}; g_rail={}
    for i,j,net in runs(0):
        for k in range(i,j+1): s_rail[k]=(i,j,net)
        Wf=fingers[i][1]; ty=y0+Wf-1.0
        box('M1',fxs[i]+0.25,ty+0.3,(fxs[j]+0.75)-(fxs[i]+0.25),0.5)
        for k in range(i,j+1):
            box('M1',fxs[k]+0.25,ty-0.6,0.5,1.4)
        mid=(i+j)//2
        terms.setdefault(net,[]).append((fxs[mid]+0.5,ty,'s',Wf,Lg))
    for i,j,net in runs(2):
        for k in range(i,j+1): g_rail[k]=(i,j,net)
        Wf=fingers[i][1]
        box('M1',fxs[i]+0.8,y0+Wf+0.1,(fxs[j]+Lg+0.4)-(fxs[i]+0.8),0.5)
        mid=(i+j)//2
        terms.setdefault(net,[]).append((fxs[mid]+1.0+Lg/2,y0+Wf+0.36,'g',Wf,Lg))
    for fi,((dev,Wf),fx_) in enumerate(zip(fingers,fxs)):
        box('COMP',fx_,y0,Lg+2.0,Wf)
        box('POLY',fx_+1.0,y0-0.6,Lg,Wf+1.2)
        cys=[]; cy=y0+1.0
        while cy<y0+Wf-0.4: cys.append(cy); cy+=3.9
        if not cys: cys=[y0+Wf/2]
        for cy in cys:
            contact(fx_+0.5,cy); contact(fx_+Lg+1.5,cy)
        if Wf>=3:
            box('M1',fx_+0.25,y0+0.4,0.5,Wf-1.4)
            box('M1',fx_+Lg+1.25,y0+0.4,0.5,Wf-1.4)
        else:
            box('M1',fx_+0.25,y0+0.15,0.5,0.7 if Wf<=1 else 1.0)
            box('M1',fx_+Lg+1.25,y0+0.15,0.5,0.7 if Wf<=1 else 1.0)
        contact(fx_+1.0+Lg/2,y0+Wf+0.36)
        box('M1',fx_+0.8,y0+Wf+0.1,Lg+0.4,0.5)
        s,d,g=devnets[dev]
        ty=y0+max(Wf-1.0,Wf/2)
        if fi not in s_rail:
            terms.setdefault(s,[]).append((fx_+0.5,ty,'s',Wf,Lg))
        terms.setdefault(d,[]).append((fx_+Lg+1.5,ty,'d2' if fi in s_rail else 'd',Wf,Lg))
        if fi not in g_rail:
            terms.setdefault(g,[]).append((fx_+1.0+Lg/2,y0+Wf+0.36,'g',Wf,Lg))
    for gi,(a,b,tn) in enumerate(taps):
        tx=fxs[a]-1.5
        box('M1',tx-0.5,y0-3.05,fxs[a]-(tx-0.5),0.7)
        terms.setdefault(tn,[]).append((tx,y0-2.7,'tap',Wmax,Lg))
    return aw,terms,Wmax

def row_width(Lg,fingers,taps):
    return (len(fingers)-1)*(Lg+2.35)+(len(taps)-1)*5.2+Lg+2.0
def abba(n): return ['A' if i%4 in (0,3) else 'B' for i in range(n)]
def rep(dev,n,W): return [(dev,W)]*n

# ---------- strip packer ----------
# strip = rows at (x0, level) sharing one bus channel above top level.
# reserve = extra nets (cap drops) merged later, counted for tracks.
PITCH=0.8; SPINE_L=256.0
info={'rows':{},'bands':{}}; pending=[]  # (name,terms,ch_y,ntracks_reserved)
def place_strip(name,y,rows,reserve=()):
    """rows: list of (x0,level,rowtuple). Returns strip top y."""
    terms={}; top_level=0
    for x0,level,row in rows:
        Lg,pmos,fingers,devnets,taps=row
        if taps is None: taps=[(0,len(fingers),devnets['_tap'])]
        ry=y+level*16.5
        aw=row_width(Lg,fingers,taps)
        _,t,Wm=finger_row(Lg,pmos,x0,ry,fingers,devnets,taps)
        top_level=max(top_level,level)
        for n,ts in t.items(): terms.setdefault(n,[]).extend(ts)
        info['rows'].setdefault(name,[]).append(
            dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),x=round(x0,1),y=round(ry,1)))
    ch_y=y+top_level*16.5+10.0+1.4
    # nt = tracks after x-interval sharing (verified by assert in routing;
    # sharing depends only on x-intervals, invariant to strip y)
    NT={'SW':18,'FOLD':4,'NCASC':6,'TAIL':3,'PMIR':4,'BIAS':10,'BSW':16,
        'BPMIR':4,'BFOLD':7,'BNCBIN':11,'IN':5}
    nt=NT.get(name,len(set(terms)|set(reserve)))
    top=ch_y+nt*PITCH+2.9
    pending.append([name,terms,ch_y,nt])
    info['bands'][name]=dict(y=round(y,1),h_um=round(top-y,1),nets=nt)
    return top

def pair_rows(name,Lg,pmos,devA,devB,n,W,devnets,x0=8.0):
    """ABBA pair, same sequences as 122 L/R rows, stacked 2 levels."""
    seq=[devA if a=='A' else devB for a in abba(2*n)]
    dum='DUM'+name
    devnets=dict(devnets); devnets[dum]=(devnets['_tap'],)*3
    Lrow=[(dum,W)]+[(d,W) for d in seq[:n]]+[(dum,W)]
    Rrow=[(dum,W)]+[(d,W) for d in seq[n:]][::-1]+[(dum,W)]
    # level1 shifted half finger pitch: terminal verticals interleave;
    # both devices shift equally, centroid coincidence preserved
    return [(x0,0,(Lg,pmos,Lrow,devnets,None)),
            (x0+(Lg+2.35)/2,1,(Lg,pmos,Rrow,devnets,None))]

# ---------- resistor arrays (122 primitive, 2-column fold) ----------
def resistor_array(x0,y0,seq,W):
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
# RES strip: Rf/R1 2col | Rnb 2col | Rbnb 2col, dummy ends each col
terms={}; yt_max=0
def res_col(x0,seq,W):
    global yt_max
    t,yt,ends=resistor_array(x0,y,seq,W)
    for n,ts in t.items(): terms.setdefault(n,[]).extend(ts)
    yt_max=max(yt_max,yt); return ends
eA=res_col(16.0,[('dum',22.785)]+[('Rf',22.785)]*4+[('dum',22.785)],4.0)
eB=res_col(55.2,[('dum',22.785)]+[('Rf',22.785)]*2+[('R1',22.225)]+[('Rf',22.785)]*2+[('dum',22.785)],4.0)
terms.setdefault('out',[]).append(eA['Rf'][0]+('r',0,0))
terms.setdefault('rf_mid',[]).append(eA['Rf'][1]+('r',0,0)); terms.setdefault('rf_mid',[]).append(eB['Rf'][0]+('r',0,0))
terms.setdefault('inn',[]).append(eB['Rf'][1]+('r',0,0))
terms.setdefault('vin',[]).append(eB['R1'][0]+('r',0,0)); terms.setdefault('inn',[]).append(eB['R1'][1]+('r',0,0))
info['res_Rf_L']=eA['Rf'][2]+eB['Rf'][2]; info['res_R1_L']=eB['R1'][2]
for x0,tag,mid in ((94.0,'nb','rnb_mid'),(176.0,'bnb','rbnb_mid')):
    seq=[('dum',24.4)]+[('Rnb',24.4)]*5+[('dum',24.4)]
    e1=res_col(x0,seq,1.0); e2=res_col(x0+40.8,seq,1.0)
    terms.setdefault(tag+'_cascn',[]).append(e1['Rnb'][0]+('r',0,0))
    terms.setdefault(mid,[]).append(e1['Rnb'][1]+('r',0,0)); terms.setdefault(mid,[]).append(e2['Rnb'][0]+('r',0,0))
    terms.setdefault(('nxb' if tag=='nb' else 'bnxb'),[]).append(e2['Rnb'][1]+('r',0,0))
    info['res_R'+tag+'_L']=e1['Rnb'][2]+e2['Rnb'][2]
ch_y=yt_max+2.0; nt=9
pending.append(['RES',terms,ch_y,nt])
y=ch_y+nt*PITCH+2.9
info['bands']['RES']=dict(y=8.0,h_um=round(y-8.0,1),nets=nt)

bn_dev_early={'dnb':('nxb','vss','nxb'),'bdnb':('bnxb','vss','bnxb'),
 'DUMBN8':('vss','vss','vss'),'_tap':'vss'}
# ---------- PGA core strips ----------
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
    return [(8.0,0,(0.5,False,swn[0],devn,None)),(38.5,0,(0.5,False,swn[1],devn,None)),
            (68.0,0,(0.5,True,swp[0],devp,None)),(87.0,0,(0.5,True,swp[1],devp,None))]
y=place_strip('SW',y,sw_rows((swnL,swnR),(swpL,swpR),swn_dev,swp_dev)
  +[(102.0,0,(8.0,False,[('DUMBN8',10),('dnb',10),('DUMBN8',10)],bn_dev_early,None)),
    (136.7,0,(8.0,False,[('DUMBN8',10),('bdnb',10),('DUMBN8',10)],bn_dev_early,None))])
y=place_strip('FOLD',y,pair_rows('FOLD',6.0,False,'mnf1','mnf2',16,10,
       {'mnf1':('nd1b','vss','pb_fold'),'mnf2':('nd2b','vss','pb_fold'),'_tap':'vss'}))
nc_dev={'mnc1':('nd1c','na','nb_cascn'),'mnc2':('nd2c','mid','nb_cascn'),'_tap':'vss'}
ncL=[('DUMNCASC',10)]+[(d,10) for d in
     ['mnc1' if a=='A' else 'mnc2' for a in abba(24)][:12]]+[('DUMNCASC',10)]
ncR=[('DUMNCASC',10)]+[(d,10) for d in
     ['mnc1' if a=='A' else 'mnc2' for a in abba(24)][12:]][::-1]+[('DUMNCASC',10)]
nc_dev=dict(nc_dev,DUMNCASC=('vss','vss','vss'))
y=place_strip('NCASC',y,[(8.0,0,(3.0,False,ncL,nc_dev,None)),
                          (90.6,0,(3.0,False,ncR,nc_dev,None))])
tail_dev={'mtail':('vdd','nt','pb_tail'),'DUMTAIL':('vdd','vdd','vdd'),'_tap':'vdd'}
tail_row=[('DUMTAIL',10)]+rep('mtail',24,10)+[('DUMTAIL',10)]
y=place_strip('TAIL',y,[(8.0,0,(1.0,True,tail_row,tail_dev,None)),
                         (9.675,1,(1.0,True,tail_row,tail_dev,None))])
pm_dev={'mpref':('vdd','nb','nb'),'mpout':('vdd','no','nb'),
 'mpc1':('nb','na','na'),'mpc2':('no','mid','na'),
 'DUMPMa':('vdd','vdd','vdd'),'DUMPMb':('nb','nb','nb'),'DUMPMc':('no','no','no')}
pmL=[('DUMPMa',10)]+rep('mpref',12,10)+rep('mpout',12,10)+[('DUMPMa',10)]
pmR=[('DUMPMb',10)]+rep('mpc1',16,10)+[('DUMPMb',10),('DUMPMc',10)]+rep('mpc2',16,10)+[('DUMPMc',10)]
y=place_strip('PMIR',y,[(8.0,0,(2.0,True,pmL,pm_dev,[(0,26,'vdd')])),
                         (10.175,1,(2.0,True,pmR,pm_dev,[(0,18,'nb'),(18,36,'no')]))],
              )
bp_dev={'mbpr':('vdd','pb_tail','pb_tail'),'mbbias':('vdd','pb_bias','pb_bias'),
 'srcnb':('vdd','nb_cascn','pb_bias'),'bmbpr':('vdd','bpb_tail','bpb_tail'),
 'bmbbias':('vdd','bpb_bias','bpb_bias'),'bsrcnb':('vdd','bnb_cascn','bpb_bias'),
 'DUMBP':('vdd','vdd','vdd'),'_tap':'vdd'}
bn_dev={'mbnr':('pb_fold','vss','pb_fold'),'dnb':('nxb','vss','nxb'),
 'bmbnr':('bpb_fold','vss','bpb_fold'),'bdnb':('bnxb','vss','bnxb'),
 'DUMBN':('vss','vss','vss'),'DUMBN8':('vss','vss','vss'),'_tap':'vss'}
y=place_strip('BIAS',y,[
  (8.0,0,(2.0,True,[('DUMBP',10)]+rep('mbpr',6,10)+[('mbbias',10),('srcnb',10),('DUMBP',10)],bp_dev,None)),
  (59.1,0,(2.0,True,[('DUMBP',10)]+rep('bmbpr',3,10)+[('bmbbias',10),('bsrcnb',10),('DUMBP',10)],bp_dev,None)),
  (97.2,0,(6.0,False,[('DUMBN',10)]+rep('mbnr',2,10)+[('DUMBN',10)],bn_dev,None)),
  (138.2,0,(6.0,False,[('DUMBN',10)]+rep('bmbnr',2,10)+[('DUMBN',10)],bn_dev,None)),
  ])
# ---------- BUF core strips ----------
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
bpm_dev={'bmpref':('vdd','bnb','bnb'),'bmpout':('vdd','bno','bnb'),
 'bmpc1':('bnb','bna','bna'),'bmpc2':('bno','out','bna'),
 'DUMBPMa':('vdd','vdd','vdd'),'DUMBPMb':('bnb','bnb','bnb'),'DUMBPMc':('bno','bno','bno')}
bpmL=[('DUMBPMa',10)]+rep('bmpref',6,10)+rep('bmpout',6,10)+[('DUMBPMa',10)]
bpmR=[('DUMBPMb',10)]+rep('bmpc1',8,10)+[('DUMBPMb',10),('DUMBPMc',10)]+rep('bmpc2',8,10)+[('DUMBPMc',10)]
y=place_strip('BPMIR',y,[(8.0,0,(2.0,True,bpmL,bpm_dev,[(0,14,'vdd')])),
                          (76.5,0,(2.0,True,bpmR,bpm_dev,[(0,10,'bnb'),(10,20,'bno')]))])
btail_dev={'bmtail':('vdd','bnt','bpb_tail'),'DUMBTAIL':('vdd','vdd','vdd'),'_tap':'vdd'}
btail_row=[('DUMBTAIL',10)]+rep('bmtail',12,10)+[('DUMBTAIL',10)]
y=place_strip('BFOLD',y,pair_rows('BFOLD',6.0,False,'bmnf1','bmnf2',8,10,
       {'bmnf1':('bnd1b','vss','bpb_fold'),'bmnf2':('bnd2b','vss','bpb_fold'),'_tap':'vss'})
  +[(99.1,0,(1.0,True,btail_row,btail_dev,None)),
    (100.775,1,(1.0,True,btail_row,btail_dev,None))])
bnc_dev={'bmnc1':('bnd1c','bna','bnb_cascn'),'bmnc2':('bnd2c','out','bnb_cascn'),
         'DUMBNCASC':('vss','vss','vss'),'_tap':'vss'}
bnc_seq=['bmnc1' if a=='A' else 'bmnc2' for a in abba(12)]
bncL=[('DUMBNCASC',10)]+[(d,10) for d in bnc_seq[:6]]+[('DUMBNCASC',10)]
bncR=[('DUMBNCASC',10)]+[(d,10) for d in bnc_seq[6:]][::-1]+[('DUMBNCASC',10)]
bin_dev={'bmp1':('bnt','bnd1a','bg1'),'bmp2':('bnt','bnd2a','bg2'),
         'DUMBIN':('bnt','bnt','bnt'),'_tap':'bnt'}
bin_seq=['bmp1' if a=='A' else 'bmp2' for a in abba(16)]
binL=[('DUMBIN',10)]+[(d,10) for d in bin_seq[:8]]+[('DUMBIN',10)]
binR=[('DUMBIN',10)]+[(d,10) for d in bin_seq[8:]][::-1]+[('DUMBIN',10)]
y=place_strip('BNCBIN',y,[(8.0,0,(3.0,False,bncL,bnc_dev,None)),
                           (58.4,0,(3.0,False,bncR,bnc_dev,None)),
                           (108.8,0,(2.0,True,binL,bin_dev,None)),
                           (110.975,1,(2.0,True,binR,bin_dev,None))])
# PGA input pair at top: east cap column stays clear of it
y=place_strip('IN',y,pair_rows('IN',2.0,True,'mp1','mp2',48,10,
       {'mp1':('nt','nd1a','g1'),'mp2':('nt','nd2a','g2'),'_tap':'nt'}))
TOPY=y
# fold drain net merge nd1b->nd1a etc (0.01ohm deck link)
for dev in list(REG):
    typ,W,Lg,s,d,g,bulk=REG[dev]
    m={'nd1b':'nd1a','nd2b':'nd2a','bnd1b':'bnd1a','bnd2b':'bnd2a'}
    REG[dev]=(typ,W,Lg,m.get(s,s),m.get(d,d),m.get(g,g),m.get(bulk,bulk))
pending=[[n,{{'nd1b':'nd1a','nd2b':'nd2a','bnd1b':'bnd1a','bnd2b':'bnd2a'}.get(k,k):v
             for k,v in t.items()},c,nt] for n,t,c,nt in pending]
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
mim_cap_direct('Cfb0',170.0,70.0,75,100,'out','inn',190.0,228.0)
mim_cap_direct('Cfb1',170.0,178.0,75,100,'out','inn',190.0,228.0)
mim_cap_direct('Cfb2',170.0,286.0,75,100,'out','inn',190.0,228.0)
# Cnb/Cbnb over RES below its channel: drop VIA2 lands above plate
mim_cap('Cnb','RES',40.0,8.0,100,50,'nb_cascn','vss',66.0,110.0)
mim_cap('Cbnb','RES',148.0,8.0,100,50,'bnb_cascn','vss',190.0,228.0)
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
    if n in EXTERNAL: hi=TOPY-6.0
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
    flat.sort(key=lambda e:e[1][0])
    def cand_offsets(kind,Wf):
        if kind=='s': lo,hi=(-0.5,2.25) if Wf>=3 else (-0.5,0.5)
        elif kind=='d': lo,hi=(-2.25,0.5) if Wf>=3 else (-0.5,0.5)
        elif kind=='d2': lo,hi=(-2.25,0.5)
        elif kind in ('r','cap'): lo,hi=(-0.75,0.75)
        else: lo,hi=(-1.5,1.5)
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
        for off in cand_offsets(kind,Wf):
            cx=tx+off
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
                  if abs(cx-s2)<0.66 and not (by<ylo2-0.3 or ty>yhi2+0.3):
                      ok=False; break
              if ok:
                for vx,vy2 in vias:
                    if abs(cx-vx)<0.54 and (abs(vy-vy2)<0.54 or abs(by-vy2)<0.54):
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
            rects.extend(newrects); vias.append((cx,vy)); vias.append((cx,by))
            assign.setdefault(net,[]).append((tx,ty,kind,Wf,cx,by))
            if dfs(i+1): return True
            placed.pop(); del rects[-len(newrects):]; del vias[-2:]
            assign[net].pop()
        return False
    assert dfs(0),(name,'no vertical assignment')
    info['bands'][name]['dfs_nodes']=nodes[0]
    for net,ts in terms.items():
        by=ch_y+track_of[net]*PITCH
        bx0,bx1=intervals[net]
        box('M3',bx0,by-0.22,bx1-bx0,0.44)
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
    box('M4',trunk_cx[n]-0.22,lo,0.44,hi-lo)
    ly_ = hi-0.5-(ei%5)*2.0 if n in EXTERNAL else (lo+hi)/2
    core.shapes(L['M4LBL']).insert(db.Text(n.upper(),db.Trans(
        db.Vector(round(trunk_cx[n]*1000),round(ly_*1000)))))
for top_net,tdx,ty_,bot_net,bdx,by_ in cap_direct:
    box('M5',tdx-0.6,ty_-0.6,trunk_cx[top_net]+0.6-(tdx-0.6),1.2)
    via('VIA4',trunk_cx[top_net],ty_)
    box('M5',bdx-0.6,by_-0.6,trunk_cx[bot_net]+0.6-(bdx-0.6),1.2)
    via('VIA4',trunk_cx[bot_net],by_)
# guard ring
gx0,gy0=0.0,2.0
gx1=SPINE_L+ntracks*PITCH+6.0; gy1=TOPY+2.0
for (x0_,y0_,w_,h_) in [(gx0,gy0,gx1-gx0,1.2),(gx0,gy1-1.2,gx1-gx0,1.2),
                        (gx0,gy0,1.2,gy1-gy0),(gx1-1.2,gy0,1.2,gy1-gy0)]:
    box('COMP',x0_,y0_,w_,h_); box('PPLUS',x0_-0.4,y0_-0.4,w_+0.8,h_+0.8)
    box('M1',x0_,y0_,w_,h_)
    xx=x0_+1.0
    while xx<x0_+w_-0.5 and h_<=1.2: contact(xx,y0_+0.6); xx+=6.0
via('VIA1',trunk_cx['vss'],2.6); box('M2',trunk_cx['vss']-0.25,2.35,0.5,3.0)
via('VIA2',trunk_cx['vss'],5.1); box('M3',trunk_cx['vss']-0.3,4.8,0.6,0.6)
via('VIA3',trunk_cx['vss'],5.1)
if spans['vss'][0]>4.8: box('M4',trunk_cx['vss']-0.22,4.8,0.44,spans['vss'][0]-4.8)

bb=core.bbox()
info['bbox_um']=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000]
info['area_um2']=round((bb.width()/1000)*(bb.height()/1000))
info['w_um']=round(bb.width()/1000,1); info['h_um']=round(bb.height()/1000,1)
info['area_vs122_pct']=round(100*(1-info['area_um2']/268775),1)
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
ly.write(str(M/'pga123.gds'))
ports=sorted(EXTERNAL)
lines=['* Mission123 PGA augmented as-laid (dummies incl), 5LM',
 '.subckt PGA123 '+' '.join(ports)]
dumagg={}
for dev,(typ,W,Lg,s,d,g,bulk) in sorted(REG.items()):
    if s==d==g==bulk:
        dumagg[(typ,Lg,s)]=dumagg.get((typ,Lg,s),0)+W; continue
    lines.append(f'M{dev} {d} {g} {s} {bulk} {typ} w={W:g}u l={Lg:g}u')
for (typ,Lg,net),W in sorted(dumagg.items()):
    lines.append(f'MDUM_{typ}_{Lg:g}_{net} {net} {net} {net} {net} {typ} w={W:g}u l={Lg:g}u')
lines.append('RRfA out rf_mid vdd 7974.75 ppolyf_u L=91.14U W=4U')
lines.append('RRfB rf_mid inn vdd 7974.75 ppolyf_u L=91.14U W=4U')
lines.append('RR1 vin inn vdd 1944.6875 ppolyf_u L=22.225U W=4U')
lines.append('RRnbA nb_cascn rnb_mid vdd 42700 ppolyf_u L=122U W=1U')
lines.append('RRnbB rnb_mid nxb vdd 42700 ppolyf_u L=122U W=1U')
lines.append('RRbnbA bnb_cascn rbnb_mid vdd 42700 ppolyf_u L=122U W=1U')
lines.append('RRbnbB rbnb_mid bnxb vdd 42700 ppolyf_u L=122U W=1U')
lines.append('RRdum vdd vdd vdd 339.777711811 ppolyf_u L=23.2990430956U W=24U')
for c in cap_list:
    lines.append(f'C{c["name"]} {c["bot"]} {c["top"]} cap_mim_2f0fF W={c["w"]}u L={c["h"]}u')
lines.append('.ends PGA123')
(M/'pga123_augmented.spice').write_text('\n'.join(lines)+'\n')
info['devices']=len(REG); info['ports']=ports
(M/'info123.json').write_text(json.dumps(info,indent=1))
print(json.dumps({k:info[k] for k in ('w_um','h_um','area_um2','area_vs122_pct','spine_tracks','nets','devices')},indent=1))
print('bands',info['bands']); print('local',info['local_nets'])
