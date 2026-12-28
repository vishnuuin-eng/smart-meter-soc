"""Mission115 BG layout redesign: compact 2-column bands around central
routing spine, mirrored split matched arrays, PNP dummy ring,
interleaved curvature resistors with coincident centroids.
Same drawn scope as Mission113 (core heart; startup/chop/caps/DAC/
buffer/notch NOT drawn) for apples-to-apples PPA/PEX comparison.
Geometry primitives inherited from proven gen113/gen034 scheme.
"""
import json, pathlib, klayout.db as db
M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), SAB=(49,0), RESMK=(110,5),
    BJTMK=(127,5), M4LBL=(46,10)).items()}
core = ly.create_cell('BG115_CORE')
def box(layer,x,y,w,h):
    for v in (x,y,w,h): assert abs(v*200-round(v*200))<1e-6,(v,layer)
    assert w>0 and h>0,(layer,x,y,w,h)
    core.shapes(L[layer]).insert(db.Box(round(x*1000),round(y*1000),
                                     round((x+w)*1000),round((y+h)*1000)))
def contact(cx,cy): box('CONT',cx-0.11,cy-0.11,0.22,0.22)
def via(layer,cx,cy): box(layer,cx-0.13,cy-0.13,0.26,0.26)

NETS=['vdd','vss','pg','vbc','nb','nn','x1','x2','x3','x6','x7','x8','x9',
 'cx1','cx2','cx3','nt1','nt2','vref','e2','e3','e3a','ibn','icn2','ibp','icp1',
 'y1','y2','xb','yb','stt','snd1','snd2','gsin1','gsin2','ssc1','ssc2','sna',
 'pgd','snb','sno','ph1','ph2','ph3']
EXTERNAL={'vdd','vss','pg','vref','nt1','nt2','ph1','ph2','ph3','ibp','icp1',
          'ibn','icn2','gsin1','gsin2','nb','nn','vbc'}

# ---- finger row at (x0,y0); returns (width, terms, Wmax) ----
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
            box('NWELL',gx0-2,y0-4.2,(gx1-gx0)+4,Wmax+8.2)
            box('PPLUS',gx0-1,y0-1,(gx1-gx0)+2,Wmax+2)
        else:
            box('NPLUS',gx0-1,y0-1,(gx1-gx0)+2,Wmax+2)
        box('COMP',gx0,y0-3.2,gx1-gx0,1.0)
        box('NPLUS' if pmos else 'PPLUS',gx0-0.4,y0-3.6,(gx1-gx0)+0.8,1.8)
        box('M1',gx0,y0-3.05,gx1-gx0,0.7)
        x=gx0+1.0
        while x<gx1-0.5: contact(x,y0-2.7); x+=4.0
    terms={}
    for (dev,Wf),fx_ in zip(fingers,fxs):
        box('COMP',fx_,y0,Lg+2.0,Wf)
        box('POLY',fx_+1.0,y0-0.6,Lg,Wf+1.2)
        cys=[]; cy=y0+1.0
        while cy<y0+Wf-0.4: cys.append(cy); cy+=3.9
        if not cys: cys=[y0+Wf/2]
        for cy in cys:
            contact(fx_+0.5,cy); contact(fx_+Lg+1.5,cy)
        box('M1',fx_+0.25,y0+0.4,0.5,Wf-0.8)
        box('M1',fx_+Lg+1.25,y0+0.4,0.5,Wf-0.8)
        contact(fx_+1.0+Lg/2,y0+Wf+0.36)
        box('M1',fx_+0.8,y0+Wf+0.1,Lg+0.4,0.5)
        s,d,g=devnets[dev]
        terms.setdefault(s,[]).append((fx_+0.5,y0+Wf-1.0))
        terms.setdefault(d,[]).append((fx_+Lg+1.5,y0+Wf-1.0))
        terms.setdefault(g,[]).append((fx_+1.0+Lg/2,y0+Wf+0.36))
    for gi,(a,b,tn) in enumerate(taps):
        tx=fxs[a]-1.5
        box('M1',tx-0.5,y0-3.05,fxs[a]-(tx-0.5),0.7)
        terms.setdefault(tn,[]).append((tx,y0-2.7))
    return aw,terms,Wmax

def row_width(Lg,fingers,taps):
    pitch=Lg+2.35
    return (len(fingers)-1)*pitch+(len(taps)-1)*5.2+Lg+2.0
def abba(n): return ['A' if i%4 in (0,3) else 'B' for i in range(n)]
def rep(dev,n,W): return [(dev,W)]*n

# column geometry: left rows right-aligned to spine, right rows left-aligned
SPINE_L, SPINE_R = 195.0, 222.0     # 27um routing spine (1.0um pitch)
LEFT_R, RIGHT_L = SPINE_L-2.0, SPINE_R+2.0
info={'rows':{},'bands':{}}
pending=[]  # (band_name, terms, channel_y_base) routed after placement
def place_band(name,y,left,right,extras=()):
    """left/right: (Lg,pmos,fingers,devnets,taps) or None. Shared bus channel."""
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
        info['rows'][name+side]=dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),
                                     x=round(x0,1),y=round(y,1))
    for ename,ex,erow in extras:  # packed into empty side space, shared channel
        Lg,pmos,fingers,devnets,taps=erow
        if taps is None: taps=[(0,len(fingers),devnets['_tap'])]
        aw=row_width(Lg,fingers,taps)
        _,t,Wm=finger_row(Lg,pmos,ex,y,fingers,devnets,taps)
        for n,ts in t.items(): terms.setdefault(n,[]).extend(ts)
        info['rows'][ename]=dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),
                                 x=round(ex,1),y=round(y,1))
    ch_y=y+Wmax+1.6
    pending.append((name,terms,ch_y))
    top=ch_y+len(terms)*1.0+3.2
    info['bands'][name]=dict(y=round(y,1),h_um=round(top-y,1),nets=len(terms))
    return top

# ---------- passive band: PNP ring + R1 left/centre, R2 array right ----------
y=8.0
terms={}; termsR={}
# PNP 6x5 grid: inner 4x3 active (113 CC pattern), outer ring 18 dummy
pnp_src=db.Layout(); pnp_src.read(
 "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/pymacros/cells/bjt/pnp_05p00x05p00.gds")
src_cell=[c for c in pnp_src.each_cell() if c.name.endswith('_0')][0]
inner=[('q2','q1','q2','dum'),('q2','q2','q2','q2'),('dum','q2','q3','q2')]
grid=[]
for r in range(5):
    row=[]
    for c in range(6):
        row.append(inner[r-1][c-1] if 1<=r<=3 and 1<=c<=4 else 'dum')
    grid.append(row)
# centroid assert: q1/q3 pair, q2, dummy-ring(active-area) centroids coincide
def centroid(dev):
    pts=[(c,r) for r in range(5) for c in range(6) if grid[r][c]==dev]
    return (sum(p[0] for p in pts)/len(pts),sum(p[1] for p in pts)/len(pts),len(pts))
c_q13=((centroid('q1')[0]+centroid('q3')[0])/2,(centroid('q1')[1]+centroid('q3')[1])/2)
assert centroid('q2')[:2]==(2.5,2.0)==c_q13,(centroid('q2'),c_q13)
info['pnp_centroid']=dict(q13=c_q13,q2=centroid('q2'),dummy_total=18+2)
px0,py0,pitch=8.0,y,9.5
for r in range(5):
    for c in range(6):
        dev=grid[r][c]; ox,oy=px0+c*pitch,py0+r*pitch
        for li in pnp_src.layer_indexes():
            il=pnp_src.get_info(li)
            if il.layer==34 and il.datatype==10: continue
            tgt=ly.layer(il.layer,il.datatype)
            for s in src_cell.shapes(li):
                if s.is_box():
                    b=s.box; core.shapes(tgt).insert(db.Box(
                        b.left+round((ox+4.14)*1000),b.bottom+round((oy+4.14)*1000),
                        b.right+round((ox+4.14)*1000),b.top+round((oy+4.14)*1000)))
                elif s.is_polygon():
                    core.shapes(tgt).insert(s.polygon.moved(
                        round((ox+4.14)*1000),round((oy+4.14)*1000)))
        cx,cy=ox+4.14,oy+4.14
        enet={'q1':'nt1','q2':'e2','q3':'e3','dum':'vss'}[dev]
        dx=[-2.2,-1.5,-0.8,0.8,1.5][r]
        terms.setdefault(enet,[]).append((cx+dx,cy))
        terms.setdefault('vss',[]).append((cx-3.77,cy))
        terms.setdefault('vss',[]).append((cx,cy+3.03))
info['rows']['PNP_RING']=dict(w_um=57,h_um=47.5,x=px0,y=py0)

def resistor_array(x0,y0,seq,seg_len,W=2.0,ntap_terms='both'):
    """seq: list of (kind,tag) kind ppoly|pplus, tag net-pair key or 'dum'.
    Series chains per tag via M1 U-turns between consecutive same-tag segs
    (routing straps at alternating ends, may span intervening rows)."""
    pitch_y=W+3.4; terms={}
    for i,(kind,tag) in enumerate(seq):
        sy=y0+i*pitch_y
        if kind=='ppoly': box('POLY',x0-1.6,sy,seg_len+3.2,W)
        else: box('COMP',x0-1.6,sy,seg_len+3.2,W)
        box('PPLUS',x0-2.0,sy-0.4,seg_len+4.0,W+0.8)
        box('SAB',x0,sy-0.28,seg_len,W+0.56)
        box('RESMK',x0,sy,seg_len,W)
        for ex in (x0-0.8,x0+seg_len+0.8):
            contact(ex,sy+W/2); box('M1',ex-1.8,sy+W/2-0.45,3.6,0.9)
        if tag=='dum':
            # strap dummy ends locally to ntap columns (bulk=vdd)
            box('M1',x0-6.6,sy+W/2-0.45,6.6-0.8+1.8,0.9)
            box('M1',x0+seg_len+0.8-1.8,sy+W/2-0.45,seg_len+6.6-(seg_len+0.8-1.8),0.9)
    # U-turn straps: per tag, connect seg k end to seg k+1 end (same side,
    # alternating); strap is M1 vertical at that end x, spanning rows between.
    from collections import defaultdict
    bytag=defaultdict(list)
    for i,(kind,tag) in enumerate(seq):
        if tag!='dum': bytag[tag].append(i)
    ends={}
    for tag,idxs in bytag.items():
        for k in range(len(idxs)-1):
            i,j=idxs[k],idxs[k+1]
            sy=y0+i*pitch_y+W/2; sy2=y0+j*pitch_y+W/2
            # R2b straps on M2 (via1 at jogs) so A/B straps never merge;
            # other tags M1. Strap tracks beyond pads, jogs cross intervening
            # pads only at own segment rows.
            lay='M2' if tag=='R2b' else 'M1'
            if k%2==0:
                box(lay,x0+seg_len+3.2,sy-0.45,0.9,(sy2-sy)+0.9)
                box(lay,x0+seg_len+0.35,sy-0.45,3.75,0.9)
                box(lay,x0+seg_len+0.35,sy2-0.45,3.75,0.9)
                if lay=='M2':
                    via('VIA1',x0+seg_len+0.8,sy); via('VIA1',x0+seg_len+0.8,sy2)
            else:
                box(lay,x0-4.1,sy-0.45,0.9,(sy2-sy)+0.9)
                box(lay,x0-4.1,sy-0.45,3.75,0.9)
                box(lay,x0-4.1,sy2-0.45,3.75,0.9)
                if lay=='M2':
                    via('VIA1',x0-0.8,sy); via('VIA1',x0-0.8,sy2)
        ends[tag]=(idxs[0],idxs[-1],len(idxs))
    # nwell + ntap columns (bulk=vdd for both kinds, as 113)
    ah=len(seq)*pitch_y
    box('NWELL',x0-7.6,y0-3.0,seg_len+15.2,ah+6.0)
    for tx in (x0-6.6,x0+seg_len+5.6):
        box('COMP',tx,y0-2.0,1.0,ah+4.0)
        box('NPLUS',tx-0.4,y0-2.4,1.8,ah+4.8)
        box('M1',tx,y0-2.0,1.0,ah+4.0)
        cy=y0-1.0
        while cy<y0+ah+1.5: contact(tx+0.5,cy); cy+=6.0
        if ntap_terms=='both' or tx>x0:
            terms.setdefault('vdd',[]).append((tx+0.5,y0-1.0))
    if ntap_terms=='right':  # bottom M1 strap ties both ntap columns
        box('M1',x0-6.6,y0-2.45,seg_len+13.2,0.9)
    return terms,y0+ah,ends

# R1: 3x19 ppoly + dummy ends, right of PNP, centroid aligned to PNP centre
r1_seq=[('ppoly','dum')]+[('ppoly','R1')]*3+[('ppoly','dum')]
t,yt,ends=resistor_array(78.0,y+6.0,r1_seq,19.0)
for n,ts in t.items(): terms.setdefault(n,[]).extend(ts)
terms.setdefault('nt2',[]).append((78.0-0.8,y+6.0+5.4+1.0))
terms.setdefault('e2',[]).append((78.0+19.8,y+6.0+3*5.4+1.0))  # 3 segs odd: end right
info['rows']['R1']=dict(w_um=30.2,h_um=27.0,x=78.0,y=y+6.0)
# R2 interleaved: 12 ppoly (R2a) + 4 pplus (R2b), palindromic sequence =>
# both centroids exactly at array centre. Dummy A/B at both ends.
half=[('ppoly','R2a'),('ppoly','R2a'),('pplus','R2b'),('ppoly','R2a'),
      ('ppoly','R2a'),('ppoly','R2a'),('pplus','R2b'),('ppoly','R2a')]
seq=[('ppoly','dum'),('pplus','dum')]+half+half[::-1]+[('pplus','dum'),('ppoly','dum')]
tags=[s[1] for s in seq]
def cent(tag):
    idx=[i for i,tg in enumerate(tags) if tg==tag]; return sum(idx)/len(idx)
assert cent('R2a')==cent('R2b')==(len(seq)-1)/2,(cent('R2a'),cent('R2b'))
info['r2_centroid_row']=cent('R2a')
seg=38.4
# Folded 2-column array: col1=seq[:10], col2=seq[10:]; A/B counts equal per
# column and row centroids average to centre => 2D centroids coincident.
col1,col2=seq[:10],seq[10:]
def cent2(tag):
    pts=[]
    for ci,col in enumerate((col1,col2)):
        pts+=[(ci,i) for i,(k,tg) in enumerate(col) if tg==tag]
    return (sum(q[0] for q in pts)/len(pts),sum(q[1] for q in pts)/len(pts),len(pts))
assert cent2('R2a')[:2]==(0.5,4.5)==cent2('R2b')[:2],(cent2('R2a'),cent2('R2b'))
info['r2_centroid_2d']=dict(R2a=cent2('R2a'),R2b=cent2('R2b'))
R2X1,R2X2,R2Y=240.0,296.0,y
for cx,col in ((R2X1,col1),(R2X2,col2)):
    t,yt2,ends=resistor_array(cx,R2Y,col,seg,ntap_terms='right')
    for n,ts in t.items(): termsR.setdefault(n,[]).extend(ts)
def pad(cx,idx): return (cx-0.8,R2Y+idx*5.4+1.0)
def lead(net,cx,idx,lx):
    px,py=pad(cx,idx)
    via('VIA1',px,py); via('VIA2',px,py)
    box('M2',px-0.45,py-0.45,0.9,0.9)
    box('M3',lx-0.45,py-0.45,px-lx+0.9,0.9)
    box('M2',lx-0.45,py-0.45,0.9,0.9); via('VIA2',lx,py); box('M1',lx-0.45,py-0.45,0.9,0.9)
    termsR.setdefault(net,[]).append((lx,py))
# chain ends (entry/exit left pads): A col1 r2->r9, col2 r0->r7; B col1 r4->r8, col2 r1->r5
lead('vref',R2X1,2,232.0)
lead('e3a',R2X2,7,228.0)
lead('e3a',R2X1,4,228.0)
lead('e3',R2X2,5,224.0)
# inter-column chain links: A on M4 (crosses M3 leads), B on M2 (crosses M1 straps)
ax1,ay1=pad(R2X1,9); ax2,ay2=pad(R2X2,0); agx=293.5
for px,py in ((ax1,ay1),(ax2,ay2)):
    via('VIA1',px,py); via('VIA2',px,py); via('VIA3',px,py)
    box('M2',px-0.45,py-0.45,0.9,0.9); box('M3',px-0.45,py-0.45,0.9,0.9)
box('M4',ax1-0.45,ay1-0.45,agx-ax1+0.9,0.9)
box('M4',agx-0.45,ay2-0.45,0.9,ay1-ay2+0.9)
box('M4',agx-0.45,ay2-0.45,ax2-agx+0.9,0.9)
bx1,by1=pad(R2X1,8); bx2,by2=pad(R2X2,1); bgx=292.0
for px,py in ((bx1,by1),(bx2,by2)):
    via('VIA1',px,py); box('M2',px-0.45,py-0.45,0.9,0.9)
# reroute over vdd ntap stub (x284.1 to y54.5): left jog up, across at y56
box('M2',235.55,by1-0.45,bx1-235.55+0.45,0.9)
box('M2',235.55,by1-0.45,0.9,56.0-by1+0.9)
box('M2',235.55,55.55,bgx-235.55+0.45,0.9)
box('M2',bgx-0.45,by2-0.45,0.9,56.0-by2+0.9)
box('M2',bgx-0.45,by2-0.45,bx2-bgx+0.9,0.9)
info['rows']['R2_ARRAY']=dict(w_um=114,h_um=54.0,x=R2X1,y=R2Y,
                              seg_len=seg,r2a_len=12*seg,r2b_len=4*seg,cols=2)
# pack NMIR/NCASC/DEM/STAIL into passive-band side space (signal-adjacent:
# branch NMOS + DEM beside PNP/R, servo tail right), terms -> passive channel
def pack(name,Lg,pmos,x0,y0,fingers,devnets,taps,ch_y=None):
    if taps is None: taps=[(0,len(fingers),devnets['_tap'])]
    aw,t,Wm=finger_row(Lg,pmos,x0,y0,fingers,devnets,taps)
    pending.append((name,t,ch_y if ch_y else y0+Wm+1.6))
    info['rows'][name]=dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),x=x0,y=y0)
pack('NMIR',2.0,False,118.0,12.0,[('DUM',6.6)]+rep('mn0',2,6.0)+rep('mn1',4,6.6)+rep('mn2',8,6.6)+[('DUM',6.6)],
 {'mn0':('vss','nn','nn'),'mn1':('vss','y1','nn'),'mn2':('vss','y2','nn'),'DUM':('vss','vss','vss'),'_tap':'vss'},None)
pack('NCASC',1.0,False,352.0,12.0,[('DUM',6.6)]+rep('mnc1',4,6.6)+rep('mnc2',8,6.6)+[('DUM',6.6)],
 {'mnc1':('y1','ibp','nb'),'mnc2':('y2','icp1','nb'),'DUM':('vss','vss','vss'),'_tap':'vss'},None,47.85)
dem_f=[]; dem_dev={}; dem_taps=[]; idx=0
dem_map=[('d11','cx1','ph1','x1'),('d21','cx2','ph2','x1'),('d31','cx3','ph3','x1'),
         ('d12','cx2','ph1','x2'),('d22','cx3','ph2','x2'),('d32','cx1','ph3','x2'),
         ('d13','cx3','ph1','x3'),('d23','cx1','ph2','x3'),('d33','cx2','ph3','x3')]
for gi in range(3):
    dem_f+=[('DDUM'+str(gi),2)]
    for nm,d,g,s_ in dem_map[gi*3:gi*3+3]: dem_f+=rep(nm,2,2); dem_dev[nm]=(s_,d,g)
    dem_f+=[('DDUM'+str(gi),2)]; dem_dev['DDUM'+str(gi)]=(f'x{gi+1}',)*3
    dem_taps.append((idx,idx+8,f'x{gi+1}')); idx+=8
pack('DEM',0.5,True,108.0,30.0,dem_f,dem_dev,dem_taps)
# split passive channels left (PNP/R1) / right (R2), nested in passive height
pending.append(('PASSIVE_L',terms,59.0))
pending.append(('PASSIVE_R',termsR,54.5))
y=71.0  # clear R2 NWELL top (65) + SIN NWELL spacing
info['bands']['PASSIVE']=dict(y=8.0,h_um=round(y-8.0,1),nets=len(terms)+len(termsR))

# ---------- MOS bands (bottom->top: bias/nmos, dem, servo, cascode, mirror) --
# BIASP | BIASP2 ; BIASN | BIASN2+OUTD packed as separate mini bands
# SIN halves mirrored (ABBA split, inner dummies)
sin_seq=['sin1' if a=='A' else 'sin2' for a in abba(32)]
sin_dev={'sin1':('stt','snd1','gsin1'),'sin2':('stt','snd2','gsin2'),
         'DUM':('stt','stt','stt'),'_tap':'stt'}
y=place_band('SIN',y,
  (5.6,True,[('DUM',14)]+[(d,14) for d in sin_seq[:16]]+[('DUM',14)],sin_dev,None),
  (5.6,True,[('DUM',14)]+[(d,14) for d in sin_seq[16:]][::-1]+[('DUM',14)],sin_dev,None))
# SFD halves
sfd_seq=['sfd1' if a=='A' else 'sfd2' for a in abba(16)]
sfd_dev={'sfd1':('vss','snd1','nn'),'sfd2':('vss','snd2','nn'),
         'DUM':('vss','vss','vss'),'_tap':'vss'}
y=place_band('SFD',y,
  (16.0,False,[('DUM',10)]+[(d,10) for d in sfd_seq[:8]]+[('DUM',10)],sfd_dev,None),
  (16.0,False,[('DUM',10)]+[(d,10) for d in sfd_seq[8:]][::-1]+[('DUM',10)],sfd_dev,None))
# SNC halves (bulk=vss as-laid, retained from 113)
snc_seq=['snc1' if a=='A' else 'snc2' for a in abba(8)]
snc_dev={'snc1':('ssc1','sna','nb'),'snc2':('ssc2','pgd','nb'),
         'DUM':('vss','vss','vss'),'_tap':'vss'}
y=place_band('SNC',y,
  (16.0,False,[('DUM',14)]+[(d,14) for d in snc_seq[:4]]+[('DUM',14)],snc_dev,None),
  (16.0,False,[('DUM',14)]+[(d,14) for d in snc_seq[4:]][::-1]+[('DUM',14)],snc_dev,None),
  extras=[('BIASPL',8.0,(2.0,True,[('DUM',6)]+rep('mvb1',4,6)+[('DUM',6)],
     {'mvb1':('vdd','xb','xb'),'DUM':('vdd','vdd','vdd'),'_tap':'vdd'},None)),
    ('BIASNL',38.0,(1.0,False,[('DUM',6)]+rep('mnb1',2,6)+[('DUM',6),('DUM',10),('outd',10),('DUM',10)],
     {'mnb1':('yb','nb','nb'),'outd':('pgd','pg','pg'),'DUM':('vss','vss','vss'),'_tap':'vss'},None)),
    ('BIASPR',342.0,(1.0,True,[('DUMx',6)]+rep('mvb2',4,6)+[('DUMx',6)],
     {'mvb2':('xb','vbc','vbc'),'DUMx':('xb','xb','xb'),'_tap':'xb'},None)),
    ('BIASNR',368.0,(2.0,False,[('DUM',6)]+rep('mnb2',2,6)+[('DUM',6)],
     {'mnb2':('vss','yb','yb'),'DUM':('vss','vss','vss'),'_tap':'vss'},None))])
# SPLOAD: left ref/out+spc1a, right spc1b+spc2 (split wells)
sp_dev={'spref':('vdd','snb','snb'),'spout':('vdd','sno','snb'),
        'spc1':('snb','sna','sna'),'spc2':('sno','pg','sna'),
        'DUMa':('vdd','vdd','vdd'),'DUMb':('snb','snb','snb'),'DUMc':('sno','sno','sno')}
spL=[('DUMa',10)]+rep('spref',4,10)+rep('spout',4,10)+[('DUMa',10),('DUMb',10)]+rep('spc1',8,10)+[('DUMb',10)]
spR=[('DUMb',10)]+rep('spc1',8,10)+[('DUMb',10),('DUMc',10)]+rep('spc2',16,10)+[('DUMc',10)]
y=place_band('SPLOAD',y,(2.0,True,spL,sp_dev,[(0,10,'vdd'),(10,20,'snb')]),
                        (2.0,True,spR,sp_dev,[(0,10,'snb'),(10,28,'sno')]),
  extras=[('STAIL',8.0,(2.0,True,[('DUM',9.8)]+rep('stail',4,9.8)+[('DUM',9.8)],
     {'stail':('vdd','stt','pg'),'DUM':('vdd','vdd','vdd'),'_tap':'vdd'},None))])
# PCASC: left DEM branches 1,2,3 + 9 + 6 ; right 7 + 8 (split wells/group)
def pcasc(groups):
    f=[]; dev={}; taps=[]; idx=0
    for i,n in groups:
        f+=[('DUM'+str(i),18)]+rep('c'+str(i),n,18)+[('DUM'+str(i),18)]
        s={1:'cx1',2:'cx2',3:'cx3',6:'x6',9:'x9',7:'x7',8:'x8'}[i]
        d={1:'nt1',2:'nt2',3:'vref',6:'nn',9:'nb',7:'ibn',8:'icn2'}[i]
        dev['c'+str(i)]=(s,d,'vbc'); dev['DUM'+str(i)]=(s,s,s)
        taps.append((idx,idx+n+2,s)); idx+=n+2
    return (3.0,True,f,dev,taps)
y=place_band('PCASC',y,pcasc([(1,4),(2,4),(3,4),(9,2),(6,4)]),
                        pcasc([(7,9),(8,13)]))
# PMIR halves mirrored: CC seq split, inner dummies added
seq=['b1','b2','b3','b6','b6','b3','b2','b1']*2
pmir_f=[('DUM',18)]+[(d,18) for d in seq]+rep('b9',2,18)+rep('b7',9,18)+rep('b8',13,18)+[('DUM',18)]
pmir_dev={f'b{i}':('vdd',f'x{i}','pg') for i in (1,2,3,6,7,8,9)}
pmir_dev['DUM']=('vdd','vdd','vdd'); pmir_dev['_tap']='vdd'
half=len(pmir_f)//2
y=place_band('PMIR',y,(6.0,True,pmir_f[:half]+[('DUM',18)],pmir_dev,None),
                       (6.0,True,[('DUM',18)]+pmir_f[half:][::-1],pmir_dev,None))
TOPY=y+4.0

# ---------- routing: bus channels + spine tracks (interval colouring) ------
bus_ys={n:[] for n in NETS}; band_buses=[]
for name,terms,ch_y in pending:
    nets=sorted(terms,key=lambda n:NETS.index(n))
    buses={}
    for ti,net in enumerate(nets):
        by=ch_y+ti*1.0; buses[net]=by; bus_ys[net].append(by)
    band_buses.append((name,terms,buses))
# track assignment: span = bus range (+ to TOPY if external pin)
spans={}
for n in NETS:
    if not bus_ys[n]: continue
    lo,hi=min(bus_ys[n]),max(bus_ys[n])
    if n in EXTERNAL: hi=TOPY
    spans[n]=(lo-0.5,hi+0.5)
tracks=[]; trunk_x={}
for n in sorted(spans,key=lambda n:(spans[n][0],NETS.index(n))):
    lo,hi=spans[n]
    for ti,tr in enumerate(tracks):
        if all(hi<o[0] or lo>o[1] for o in tr):
            tr.append((lo,hi)); trunk_x[n]=ti; break
    else:
        tracks.append([(lo,hi)]); trunk_x[n]=len(tracks)-1
ntracks=len(tracks); pitch_t=1.0
spine_w=ntracks*pitch_t
assert SPINE_L+spine_w<=SPINE_R+0.01,(ntracks,spine_w)
trunk_cx={n:SPINE_L+0.5+trunk_x[n]*pitch_t for n in trunk_x}
info['spine_tracks']=ntracks; info['spine_w_um']=round(spine_w,1)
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
        box('M3',bx0,by-0.3,bx1-bx0,0.6)
        via('VIA3',trunk_cx[net],by)
        for tx,ty in ts:
            off=offsets.get((net,round(tx,2),round(ty,2)),0.0); sx=tx+off
            via('VIA1',sx,ty)
            ylo,yhi=min(ty,by),max(ty,by)
            box('M2',sx-0.2,ylo-0.25,0.4,(yhi+0.25)-(ylo-0.25))
            via('VIA2',sx,by)
for n,(lo,hi) in spans.items():
    w=1.8 if n in('vdd','vss') else 0.6
    # widened power trunks may overlap neighbour track: keep 0.6 in spine,
    # power widened only above TOPY pin stub
    box('M4',trunk_cx[n]-0.3,lo,0.6,hi-lo)
    core.shapes(L['M4LBL']).insert(db.Text(n.upper(),db.Trans(
        db.Vector(round(trunk_cx[n]*1000),round((hi-0.5)*1000)))))

# guard ring frame tied vss
gx0,gy0,gx1,gy1=2.0,2.0,411.0,TOPY+2.0
for (x0_,y0_,w_,h_) in [(gx0,gy0,gx1-gx0,1.2),(gx0,gy1-1.2,gx1-gx0,1.2),
                        (gx0,gy0,1.2,gy1-gy0),(gx1-1.2,gy0,1.2,gy1-gy0)]:
    box('COMP',x0_,y0_,w_,h_); box('PPLUS',x0_-0.4,y0_-0.4,w_+0.8,h_+0.8)
    box('M1',x0_,y0_,w_,h_)
    xx=x0_+1.0
    while xx<x0_+w_-0.5 and h_<=1.2: contact(xx,y0_+0.6); xx+=6.0
via('VIA1',trunk_cx['vss'],2.6)
box('M2',trunk_cx['vss']-0.25,2.35,0.5,3.0)
via('VIA2',trunk_cx['vss'],5.1); box('M3',trunk_cx['vss']-0.3,4.8,0.6,0.6)
via('VIA3',trunk_cx['vss'],5.1)
# vss span must include guard tie bus: extend trunk down if needed
if spans['vss'][0]>4.8: box('M4',trunk_cx['vss']-0.3,4.8,0.6,spans['vss'][0]-4.8)

bb=core.bbox()
info['core_bbox_um']=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000]
info['core_area_um2']=round((bb.width()/1000)*(bb.height()/1000))
def region(layer):
    r=db.Region(); r.insert(core.begin_shapes_rec(L[layer])); return r.merged()
for nm in ('COMP','POLY','M1','M2','M3','M4'):
    reg=region(nm); info[nm+'_cov_pct']=round(100*reg.area()/1e6/info['core_area_um2'],2)
    mx=0
    for wy in range(int(bb.bottom/1000),int(bb.top/1000)-99,25):
        for wx in range(int(bb.left/1000),int(bb.right/1000)-99,25):
            win=db.Region(db.Box(wx*1000,wy*1000,(wx+100)*1000,(wy+100)*1000))
            mx=max(mx,(reg&win).area()/1e6/100)
    info[nm+'_maxwin100_pct']=round(mx,2)
ly.write(str(M/'bg115_core.gds'))
# x2: mirrored pair, shared guard edge spacing 20um
ly2=db.Layout(); ly2.dbu=0.001; ly2.read(str(M/'bg115_core.gds'))
c2=ly2.cell('BG115_CORE'); top2=ly2.create_cell('BG115_X2')
Wc=bb.width()/1000
top2.insert(db.CellInstArray(c2.cell_index(),db.Trans(db.Vector(0,0))))
top2.insert(db.CellInstArray(c2.cell_index(),
    db.Trans(4,db.Vector(round((2*Wc+10)*1000),0))))
ly2.write(str(M/'bg115_x2.gds'))
info['x2_bbox_um']=[0,0,round(2*Wc+10,1),round(bb.height()/1000,1)]
info['x2_area_um2']=round((2*Wc+10)*(bb.height()/1000))
(M/'info115.json').write_text(json.dumps(info,indent=1))
print(json.dumps(info,indent=1))
