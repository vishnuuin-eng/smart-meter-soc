"""Mission134A LDO layout compaction (from Mission131 generator): multiplier/fingering concepts.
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
core = ly.create_cell('LDO134')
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
PITCH=0.8; SPINE_L=535.0; FIELD_W=300.0  # 134A spine -10
info={'rows':{},'bands':{}}; pending=[]; STRIP_PAD=2.9  # (name,terms,ch_y,ntracks_reserved)
def place_strip(name,y,rows,reserve=()):
    """rows: list of (x0,level,rowtuple). Returns strip top y."""
    terms={}; top_level=0
    for x0,level,row in rows:
        Lg,pmos,fingers,devnets,taps=row
        if taps is None: taps=[(0,len(fingers),devnets['_tap'])]
        ry=y+level*16.5
        aw=row_width(Lg,fingers,taps,devnets)
        _,t,Wm=finger_row(Lg,pmos,x0,ry,fingers,devnets,taps,level=level)
        top_level=max(top_level,level)
        for n,ts in t.items(): terms.setdefault(n,[]).extend(ts)
        info['rows'].setdefault(name,[]).append(
            dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),x=round(x0,1),y=round(ry,1)))
    ch_y=y+top_level*16.5+10.0+1.4
    # nt = tracks after x-interval sharing (verified by assert in routing;
    # sharing depends only on x-intervals, invariant to strip y)
    NT={'SW':18,'FOLD':5,'NCASC':10,'TAIL':3,'PMIR':6,'BIAS':12,'BSW':18,
        'BPMIR':6,'BFOLD':10,'BNCBIN':14,'IN':5,'RES':12}
    nt=NT.get(name,len(set(terms)|set(reserve)))
    top=ch_y+nt*PITCH+STRIP_PAD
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
    pitch_y=W+1.3; terms={}  # 134A: W1 pitch2.3 = DAC121 Rref ppolyf_u precedent (was 3.2)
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

y=11.0  # 134A west stack +3: RES3 channel clears PRE3/PRE4 M3 buses
# RES strip bottom: divider R1(21u)/R2(20u) unit W1 L135.229 seg67.615x2/unit,
# columns R1|R2 with dummy rows; attenuator + mega resistors ppolyf_u W1
# (350 ohm/sq from mission124 extraction: L122/W1=42.7k).
terms={}; yt_max=0
def res_col(x0,seq,W):
    global yt_max
    t_,yt,ends=resistor_array(x0,y,seq,W)
    for n,ts in t_.items(): terms.setdefault(n,[]).extend(ts)
    yt_max=max(yt_max,yt); return ends
def rseq(tag,nseg,seg,dum=True):
    s=[('dum',seg)] if dum else []
    return s+[(tag,seg)]*nseg+([('dum',seg)] if dum else [])
# divider: seg 67.615, R1 42 segs, R2 40 segs
e=res_col(16.0,rseq('R1',42,67.615),1.0)
terms.setdefault('out',[]).append(e['R1'][0]+('r',0,0))
terms.setdefault('fb',[]).append(e['R1'][1]+('r',0,0))
e=res_col(100.0,rseq('R2',40,67.615),1.0)
terms.setdefault('fb',[]).append(e['R2'][0]+('r',0,0))
terms.setdefault('vss',[]).append(e['R2'][1]+('r',0,0))
# attenuators: RdivA1 700k L2000 seg62.5x32, A2 500k seg62.5x22.855->use seg55.556x25.715 no:
# exact L: 700k/350=2000=62.5*32; 500k L1428.571=59.524*24; 684k L1954.286=61.071*32; 516k L1474.286=61.429*24
for x0,tag,nseg,seg,n1,n2 in [
    (184.0,'RA1',32,62.5,'vpre','na'),(184.0,'RA2',24,59.525,'na','vss')]:
    pass
# RA1/RA2 stacked in one column via two arrays would overlap y; use separate cols
e=res_col(184.0,rseq('RA1',32,62.5),1.0)
terms.setdefault('vpre',[]).append(e['RA1'][0]+('r',0,0)); terms.setdefault('na',[]).append(e['RA1'][1]+('r',0,0))
# second row of resistor columns handled in RES2 strip below MOS? keep one strip:
# place remaining resistors east cols (field widened)
e=res_col(266.0,rseq('RB1',32,61.07),1.0)
terms.setdefault('vsw',[]).append(e['RB1'][0]+('r',0,0)); terms.setdefault('nb',[]).append(e['RB1'][1]+('r',0,0))
ch_y=yt_max+4.0; nt=8   # 134A tracks_used=8
pending.append(['RES',terms,ch_y,nt])
y=ch_y+nt*PITCH+2.9
info['bands']['RES']=dict(y=11.0,h_um=round(y-8.0,1),nets=nt)
# RES3 mega resistors: two cols 160 segs seg58.929 pitch3.2 h~518 -> split 4 cols x80
terms={}; yt_max=0; y0res3=y
def res_col3(x0,seq,W):
    global yt_max
    t_,yt,ends=resistor_array(x0,y0res3,seq,W)
    for n,ts in t_.items(): terms.setdefault(n,[]).extend(ts)
    yt_max=max(yt_max,yt); return ends
# Rgpd gpre-vss: cols A/B series via rgpd_mid; Rcpu body-cout2 cols C/D
for x0,tag,n1,n2 in [(16.0,'RgpdA','gpre','rgpd_mid'),(92.0,'RgpdB','rgpd_mid','vss'),
                      (168.0,'RcpuA','body','rcpu_mid'),(244.0,'RcpuB','rcpu_mid','cout2')]:
    e=res_col3(x0,rseq(tag,80,58.93),1.0)
    terms.setdefault(n1,[]).append(e[tag][0]+('r',0,0)); terms.setdefault(n2,[]).append(e[tag][1]+('r',0,0))
ch_y=yt_max+4.0; nt=7   # 134A tracks_used=6
pending.append(['RES3',terms,ch_y,nt])
y=ch_y+nt*PITCH+2.9
info['bands']['RES3']=dict(y=round(y0res3,1),h_um=round(y-y0res3,1),nets=nt)

# RES2b west small resistors (placed after RES3 below via y0res2 set later)
terms={}; yt_max=0; y0res2=y+20.0  # 134A: channel above COMP channel (M3 bus clash below)
def res_col2(x0,seq,W):
    global yt_max
    t_,yt,ends=resistor_array(x0,y0res2,seq,W)
    for n,ts in t_.items(): terms.setdefault(n,[]).extend(ts)
    yt_max=max(yt_max,yt); return ends
# Rz100k L285.715 seg57.143x5; Rgc20k L57.143; Rsense4k W2 L22.855; Rg1k W2 L5.715
e=res_col2(168.0,rseq('Rz',5,57.145),1.0)
terms.setdefault('gcm',[]).append(e['Rz'][0]+('r',0,0)); terms.setdefault('out',[]).append(e['Rz'][1]+('r',0,0))
e=res_col2(240.0,[('dum',57.145),('Rgc',57.145),('dum',57.145)],1.0)
terms.setdefault('vpre',[]).append(e['Rgc'][0]+('r',0,0)); terms.setdefault('gc',[]).append(e['Rgc'][1]+('r',0,0))
_t,_yt,e=resistor_array(168.0,y0res2+20.0,[('dum',22.855),('Rsense',22.855),('dum',22.855)],2.0)
for _n,_ts in _t.items(): terms.setdefault(_n,[]).extend(_ts)
yt_max=max(yt_max,_yt)
terms.setdefault('ns',[]).append(e['Rsense'][0]+('r',0,0)); terms.setdefault('vss',[]).append(e['Rsense'][1]+('r',0,0))
_t,_yt,e=resistor_array(240.0,y0res2+20.0,[('dum',5.715),('Rg',5.715),('dum',5.715)],2.0)
yt_max=max(yt_max,_yt)
for _n,_ts in _t.items(): terms.setdefault(_n,[]).extend(_ts)
terms.setdefault('gp',[]).append(e['Rg'][0]+('r',0,0)); terms.setdefault('gpass',[]).append(e['Rg'][1]+('r',0,0))
ch_y=yt_max+4.0; nt=10  # 134A tracks_used=9
pending.append(['RES2B',terms,ch_y,nt])
y=ch_y+nt*PITCH+2.9
info['bands']['RES2B']=dict(y=round(y0res2,1),h_um=round(y-y0res2,1),nets=nt)

# MOS east column beside west resistors (place near, 2-column pack)
XO=312.0; y=8.0  # 134A MOS east column -10
# Error OTA ota_I: inp=fb inn=vref out=ga
y=place_strip('ERRIN',y,pair_rows('ERRIN',2.0,True,'mp1','mp2',8,10,
       {'mp1':('nt','nd1a','fb'),'mp2':('nt','nd2a','vref'),'_tap':'nt'},x0=40.0+XO)
  +[(120.0+XO,0,(1.0,True,[('DUMTAIL',10)]+rep('mtail',24,10)+[('DUMTAIL',10)],
     {'mtail':('vdd','nt','pb_tail'),'DUMTAIL':('vdd','vdd','vdd'),'_tap':'vdd'},None))])
y=place_strip('ERRFOLD',y,pair_rows('ERRFOLD',6.0,False,'mnf1','mnf2',8,10,
       {'mnf1':('nd1a','vss','pb_fold'),'mnf2':('nd2a','vss','pb_fold'),'_tap':'vss'},x0=40.0+XO))
y=place_strip('ERRNC',y,unit_pair_rows('ERRNC',3.0,False,'mnc1','mnc2',6,10,
       {'mnc1':('nd1a','na','nb_cascn'),'mnc2':('nd2a','ga','nb_cascn'),'_tap':'vss'},x0=40.0+XO))
pm_dev={'mpref':('vdd','nb2','nb2'),'mpout':('vdd','no','nb2'),
 'mpc1':('nb2','na','na'),'mpc2':('no','ga','na'),'_tap':'vdd'}
mir_row=[('DUMPMIR',10)]+[(d,10) for d in ['mpref' if a=='A' else 'mpout' for a in abba(12)]]+[('DUMPMIR',10)]
cas_row=[('DUMPMCAS',10)]+[(d,10) for d in ['mpc1' if a=='A' else 'mpc2' for a in abba(16)]]+[('DUMPMCAS',10)]
y=place_strip('ERRPM',y,[(60.0+XO,0,(2.0,True,mir_row,dict(pm_dev,DUMPMIR=('vdd','vdd','vdd')),[(0,14,'vdd')])),
                        (40.0+XO,1,(2.0,True,cas_row,dict(pm_dev,DUMPMCAS=('nb2','nb2','nb2')),[(0,18,'nb2')]))])
# Buffer + sense/clamp/inv: Xbuf m32 W10 L0.5 (vss ga gp gp), sense m2, clamp m8, inv m8 L2
buf_dev={'xbuf':('vss','gp','ga'),'DUMBUF':('gp','gp','gp'),'_tap':'gp'}
buf_row=[('DUMBUF',10)]+rep('xbuf',32,10)+[('DUMBUF',10)]
sc_dev={'xsense':('vpre','ns','gpass'),'xclamp':('vpre','gpass','gc'),'DUMSC':('vpre','vpre','vpre'),'_tap':'vpre'}
sc_row=[('DUMSC',10)]+rep('xsense',2,10)+rep('xclamp',8,10)+[('DUMSC',10)]
inv_dev={'xinv':('vss','gc','ns'),'DUMINV':('vss','vss','vss'),'_tap':'vss'}
inv_row=[('DUMINV',10)]+rep('xinv',8,10)+[('DUMINV',10)]
y=place_strip('BUF',y,[(8.0+XO,0,(0.5,True,buf_row,buf_dev,None)),
                       (140.0+XO,1,(0.5,True,sc_row,sc_dev,None)),
                       (8.0+XO,1,(2.0,False,inv_row,inv_dev,None))])
# Pass m200: 4 rows x50 fingers W10 L0.5, bulk vpre
pass_dev={'xpass':('vpre','out','gpass'),'DUMPASS':('vpre','vpre','vpre'),'_tap':'vpre'}
pass_rows=[]
for lv in range(4):
    row=[('DUMPASS',10)]+rep('xpass',50,10)+[('DUMPASS',10)]
    pass_rows.append((8.0+lv*1.75,lv,(0.5,True,row,pass_dev,None)))
STRIP_PAD=2.6  # 134A tighter channel pad PASS..COMP (1.6 shorts VIA2 onto next tap M1)
for _lv,_r in enumerate(pass_rows): y=place_strip(f'PASS{_lv}',y,[(8.0+XO,0,_r[2])])
# Precharge: XpreA/B m100 each 2 rows x50, body diodes m2, rev m8, pull m32
pre_dev={'xprea':('vsw','mid','gpre'),'xpreb':('vpre','mid','gpre'),
 'xba':('vsw','body','vpre'),'xbb':('vpre','body','vsw'),
 'xrev':('body','gpre','vsw'),'xpull':('body','gpre','gdrv'),
 'DUMPRE':('body','body','body'),'_tap':'body'}
pre_rows=[]
for lv,dev in enumerate(['xprea','xprea','xpreb','xpreb']):
    row=[('DUMPRE',10)]+rep(dev,50,10)+[('DUMPRE',10)]
    pre_rows.append((8.0+lv*1.75,lv,(0.5,True,row,pre_dev,None)))
aux_row=[('DUMPRE',10)]+rep('xba',2,10)+rep('xbb',2,10)+rep('xrev',8,10)+rep('xpull',32,10)+[('DUMPRE',10)]
pre_rows.append((15.0,4,(0.5,True,aux_row,pre_dev,None)))
for _lv,_r in enumerate(pre_rows): y=place_strip(f'PRE{_lv}',y,[(8.0+XO,0,_r[2])])
# Reverse comparator: XcA/XcB W2 L2 m1, loads W10 L2 m1, tail W10 L6 m2, inv W10 L2, Xpd W1 L5
cmpn_dev={'xca':('tail','cn1','na'),'xcb':('tail','cout2','nb'),
 'xtail':('vss','tail','pb_fold'),'xinv2':('vss','gdrv','cout2'),
 'xpd':('vss','gpre','vsw'),'DUMCMPN':('vss','vss','vss'),'_tap':'vss'}
cmpn_row=[('DUMCMPN',2),('xca',2),('xcb',2),('DUMCMPN',2)]
cmpn_dev['DUMCMPN6']=('vss','vss','vss'); cmpn_dev['DUMCMPN5']=('vss','vss','vss')
tail2_row=[('DUMCMPN6',10)]+rep('xtail',2,10)+[('DUMCMPN6',10)]
inv2_row=[('DUMCMPN',10),('xinv2',10),('DUMCMPN',10)]
pd_row=[('DUMCMPN5',2),('xpd',1),('DUMCMPN5',2)]
cmpp_dev={'xla':('body','cn1','cn1'),'xlb':('body','cout2','cn1'),
 'xpu2':('body','gdrv','cout2'),'DUMCMPP':('body','body','body'),'_tap':'body'}
cmpp_row=[('DUMCMPP',10),('xla',10),('xlb',10),('xpu2',10),('DUMCMPP',10)]
y=place_strip('COMP',y,[(40.0+XO,0,(2.0,False,cmpn_row,cmpn_dev,None)),
                        (80.0+XO,0,(2.0,True,cmpp_row,cmpp_dev,None)),
                        (40.0+XO,1,(6.0,False,tail2_row,cmpn_dev,None)),
                        (140.0+XO,1,(5.0,False,pd_row,cmpn_dev,None)),
                        (172.0+XO,1,(2.0,False,inv2_row,cmpn_dev,None))])

# RES2A east below MOS: RA2/RB2 attenuator lower cols near comparator
terms={}; yt_max=0; y0res2a=y
def res_col2a(x0,seq,W):
    global yt_max
    t_,yt,ends=resistor_array(x0,y0res2a,seq,W)
    for n,ts in t_.items(): terms.setdefault(n,[]).extend(ts)
    yt_max=max(yt_max,yt); return ends
e=res_col2a(328.0,rseq('RA2',24,59.525),1.0)
terms.setdefault('na',[]).append(e['RA2'][0]+('r',0,0)); terms.setdefault('vss',[]).append(e['RA2'][1]+('r',0,0))
e=res_col2a(404.0,rseq('RB2',24,61.43),1.0)
terms.setdefault('nb',[]).append(e['RB2'][0]+('r',0,0)); terms.setdefault('vss',[]).append(e['RB2'][1]+('r',0,0))
ch_y=yt_max+4.0; nt=5   # 134A tracks_used=4
pending.append(['RES2A',terms,ch_y,nt])
y=ch_y+nt*PITCH+2.9
info['bands']['RES2A']=dict(y=round(y0res2a,1),h_um=round(y-y0res2a,1),nets=nt)
TOPY=max(y,info['bands']['RES2B']['y']+info['bands']['RES2B']['h_um'])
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
# MIM caps over east-column empties (near pass/pre/error, beside RES2A)
_cap_pos=[(468.0,44.0),(468.0,70.0),(468.0,96.0),(468.0,122.0),
 (468.0,190.0),(468.0,216.0),(468.0,242.0),(468.0,268.0),(468.0,294.0),(468.0,320.0),
 (468.0,148.0),(480.0,374.0),(480.0,400.0)]  # 134A: Cfb2 fills BUF slot
for (nm,tn,bn),(cx,cy) in zip([('Cc0','gcm','ga'),('Cc1','gcm','ga'),('Cc2','gcm','ga'),
    ('Cff0','gpass','vpre'),('Cff1','gpass','vpre'),('Cff2','gpass','vpre'),('Cff3','gpass','vpre'),('Cff4','gpass','vpre'),
    ('Cfb0','fb','out'),('Cfb1','fb','out'),('Cfb2','fb','out'),
    ('Cgpre0','gpre','vsw'),('Cgpre1','gpre','vsw')],_cap_pos):
    mim_cap_direct(nm,cx,cy,50,20,tn,bn,cx+20.0,cx+42.0)
mim_cap_direct('Cgpre2',480.0,426.0,50,10,'gpre','vsw',500.0,522.0)
info['caps']=cap_list

# ---------- routing: east spine, x-interval track sharing ----------
EXTERNAL={'vdd','vss','vref','out','vsw','vpre','pb_tail','pb_fold','nb_cascn','gp','ns','gc','gpre'}
NETS=[]
for _,terms,_,_ in pending:
    for n in terms:
        if n not in NETS: NETS.append(n)
strip_count={n:sum(1 for _,t,_,_ in pending if n in t) for n in NETS}
LOCAL={n for n in NETS if strip_count[n]==1 and n not in EXTERNAL and n not in ('gcm','ga','gpass','fb','gpre')}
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
gx1=SPINE_L+ntracks*PITCH+3.5; gy1=TOPY+2.0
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
info['area_vs131_pct']=round(100*(info['area_um2']/288223-1),1)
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
ly.write(str(M/'ldo134.gds'))
ports=sorted(EXTERNAL)
lines=['* Mission134A LDO augmented as-laid (dummies incl), 5LM',
 '.subckt LDO134 '+' '.join(ports)]
dumagg={}
for dev,(typ,W,Lg,s,d,g,bulk) in sorted(REG.items()):
    if s==d==g==bulk:
        dumagg[(typ,Lg,s)]=dumagg.get((typ,Lg,s),0)+W; continue
    lines.append(f'M{dev} {d} {g} {s} {bulk} {typ} w={W:g}u l={Lg:g}u')
for (typ,Lg,net),W in sorted(dumagg.items()):
    lines.append(f'MDUM_{typ}_{Lg:g}_{net} {net} {net} {net} {net} {typ} w={W:g}u l={Lg:g}u')
for nm,n1,n2,val,L,W in [
 ('RR1','out','fb',993940.5,2839.83,1),('RR2','fb','vss',946610,2704.6,1),
 ('RRA1','vpre','na',700000,2000,1),('RRA2','na','vss',500010,1428.6,1),
 ('RRB1','vsw','nb',683984,1954.24,1),('RRB2','nb','vss',516012,1474.32,1),
 ('RRg','gp','gpass',1000,5.715,2),('RRsense','ns','vss',4000,22.855,2),
 ('RRz','gcm','out',100003.75,285.725,1),('RRgc','vpre','gc',20000.75,57.145,1),
 ('RRgpd','gpre','vss',3300080,9428.8,1),('RRcpu','body','cout2',3300080,9428.8,1)]:
    lines.append(f'{nm} {n1} {n2} vdd {val:g} ppolyf_u L={L:g}U W={W:g}U')
lines.append('RRdum vdd vdd vdd 275.428966809 ppolyf_u L=25.1820769654U W=32U')
for nm,bn,tn,nunit in [('Cc','ga','gcm',3),('Cff','vpre','gpass',5),('Cfb','out','fb',3),('Cgpre','vsw','gpre',2)]:
    for ui in range(nunit):
        lines.append(f'C{nm}{ui} {bn} {tn} cap_mim_2f0fF W=50u L=20u')
lines.append('CCgpre2 vsw gpre cap_mim_2f0fF W=50u L=10u')
lines.append('.ends LDO134')
(M/'ldo134_augmented.spice').write_text('\n'.join(lines)+'\n')
info['devices']=len(REG); info['ports']=ports
(M/'info134_ldo.json').write_text(json.dumps(info,indent=1))
print(json.dumps({k:info[k] for k in ('w_um','h_um','area_um2','area_vs131_pct','spine_tracks','nets','devices')},indent=1))
print('bands',info['bands']); print('local',info['local_nets'])
