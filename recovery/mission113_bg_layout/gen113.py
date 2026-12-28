"""Mission113 BG x2 layout slice: one BG core heart drawn + x2 replication.
Base geometry/routing scheme: mission034 gen034 (proven DRC/LVS scheme).
Scope drawn: PMOS mirror+cascode, DEM, PNP 1:8:1, R1/R2 curvature
resistors, NMOS mirror+cascode, servo (in/fold/ncasc/p-load), bias stacks.
NOT drawn (pins/trunks only, retained): startup, servo chop switches,
seed/clamp/detector, MIM caps, trim DAC/buffer/SC-notch (outside core).
Bulk=source PMOS groups get split nwells; NMOS bulk=source (SNC) cannot
in plain substrate -> vss, retained LVS discrepancy (DNWELL decision owed).
No dualgate => pfet/nfet_03v3. Integer nm, 5nm grid asserted.
"""
import json, pathlib, klayout.db as db
M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), SAB=(49,0), RESMK=(110,5),
    BJTMK=(127,5), M4LBL=(46,10)).items()}
def box(c, layer, x, y, w, h):
    for v in (x,y,w,h): assert abs(v*200-round(v*200))<1e-6,(v,layer)
    assert w>0 and h>0,(layer,x,y,w,h)
    c.shapes(L[layer]).insert(db.Box(round(x*1000),round(y*1000),
                                     round((x+w)*1000),round((y+h)*1000)))
def contact(c,cx,cy): box(c,'CONT',cx-0.11,cy-0.11,0.22,0.22)
def via(c,layer,cx,cy): box(c,layer,cx-0.13,cy-0.13,0.26,0.26)

# ---- finger row: fingers list of (dev, Wf); devnets dev->(S,D,G)
# groups: list of (start_idx,end_idx,tapnet) for split wells; else one tap
def finger_row(top, name, Lg, pmos, y0, fingers, devnets, taps):
    pitch = Lg+2.6; Wmax = max(w for _,w in fingers)
    # group x offsets: extra 6.6 gap between split-well groups
    goff=[]; 
    for gi,(a,b,tn) in enumerate(taps): goff.append(gi*6.6)
    def fx(i):
        gi=max(g for g,(a,b,tn) in enumerate(taps) if a<=i)
        return i*pitch+goff[gi]
    fxs=[fx(i) for i in range(len(fingers))]
    aw=fxs[-1]+Lg+2.0
    for gi,(a,b,tn) in enumerate(taps):
        x0,x1=fxs[a],fxs[b-1]+Lg+2.0
        if pmos:
            box(top,'NWELL',x0-2,y0-4.2,(x1-x0)+4,Wmax+8.2)
            box(top,'PPLUS',x0-1,y0-1,(x1-x0)+2,Wmax+2)
        else:
            box(top,'NPLUS',x0-1,y0-1,(x1-x0)+2,Wmax+2)
        box(top,'COMP',x0,y0-3.2,x1-x0,1.0)          # tap strip
        box(top,'NPLUS' if pmos else 'PPLUS',x0-0.4,y0-3.6,(x1-x0)+0.8,1.8)
        box(top,'M1',x0,y0-3.05,x1-x0,0.7)
        x=x0+1.0
        while x<x1-0.5: contact(top,x,y0-2.7); x+=4.0
    terms={}
    for i,((dev,Wf),fx_) in enumerate(zip(fingers,fxs)):
        box(top,'COMP',fx_,y0,Lg+2.0,Wf)
        box(top,'POLY',fx_+1.0,y0-0.6,Lg,Wf+1.2)
        cys=[]; cy=y0+1.0
        while cy<y0+Wf-0.4: cys.append(cy); cy+=3.9
        if not cys: cys=[y0+Wf/2]
        for cy in cys:
            contact(top,fx_+0.5,cy); contact(top,fx_+Lg+1.5,cy)
        box(top,'M1',fx_+0.25,y0+0.4,0.5,Wf-0.8)
        box(top,'M1',fx_+Lg+1.25,y0+0.4,0.5,Wf-0.8)
        contact(top,fx_+1.0+Lg/2,y0+Wf+0.36)
        box(top,'M1',fx_+0.8,y0+Wf+0.1,Lg+0.4,0.5)
        s,d,g=devnets[dev]
        terms.setdefault(s,[]).append((fx_+0.5,y0+Wf-1.0))
        terms.setdefault(d,[]).append((fx_+Lg+1.5,y0+Wf-1.0))
        terms.setdefault(g,[]).append((fx_+1.0+Lg/2,y0+Wf+0.36))
    for gi,(a,b,tn) in enumerate(taps):
        tx=fxs[a]-1.5
        box(top,'M1',tx-0.5,y0-3.05,fxs[a]-(tx-0.5),0.7)
        terms.setdefault(tn,[]).append((tx,y0-2.7))
    return aw,terms,Wmax

def abba(n): return ['A' if i%4 in (0,3) else 'B' for i in range(n)]
def rep(dev,n,W): return [(dev,W)]*n

# PMIR: branches 1,2,3,6 CC-interleaved (DEM rotates 1-3), then 9,7,8
cc=[]
seq=['b1','b2','b3','b6','b6','b3','b2','b1']*2
ROWS=[]
pmir_dev={f'b{i}':('vdd',f'x{i}','pg') for i in (1,2,3,6,7,8,9)}
pmir_dev['DUM']=('vdd','vdd','vdd')
ROWS.append(('PMIR',6.0,True,[('DUM',18)]+[(d,18) for d in seq]+rep('b9',2,18)
             +rep('b7',9,18)+rep('b8',13,18)+[('DUM',18)],pmir_dev,None,'vdd'))
# PCASC grouped by branch, split nwell per branch (bulk=cx_i), dummy each end/group
pc_f=[]; pc_dev={}; pc_taps=[]; idx=0
for i,n in [(1,4),(2,4),(3,4),(6,4),(9,2),(7,9),(8,13)]:
    pc_f+=[('DUM'+str(i),18)]+rep('c'+str(i),n,18)+[('DUM'+str(i),18)]
    pc_dev['c'+str(i)]=({1:'cx1',2:'cx2',3:'cx3',6:'x6',9:'x9',7:'x7',8:'x8'}[i],{1:'nt1',2:'nt2',3:'vref',6:'nn',9:'nb',7:'ibn',8:'icn2'}[i],'vbc')
    pc_dev['DUM'+str(i)]=({1:'cx1',2:'cx2',3:'cx3',6:'x6',9:'x9',7:'x7',8:'x8'}[i],)*3
    pc_taps.append((idx,idx+n+2,{1:'cx1',2:'cx2',3:'cx3',6:'x6',9:'x9',7:'x7',8:'x8'}[i])); idx+=n+2
ROWS.append(('PCASC',3.0,True,pc_f,pc_dev,pc_taps,None))
# DEM grouped by bulk x1/x2/x3, split wells
dem_f=[]; dem_dev={}; dem_taps=[]; idx=0
dem_map=[('d11','cx1','ph1','x1'),('d21','cx2','ph2','x1'),('d31','cx3','ph3','x1'),
         ('d12','cx2','ph1','x2'),('d22','cx3','ph2','x2'),('d32','cx1','ph3','x2'),
         ('d13','cx3','ph1','x3'),('d23','cx1','ph2','x3'),('d33','cx2','ph3','x3')]
for gi in range(3):
    grp=dem_map[gi*3:gi*3+3]
    dem_f+=[('DDUM'+str(gi),2)]
    for nm,d,g,s in grp: dem_f+=rep(nm,2,2); dem_dev[nm]=(s,d,g)
    dem_f+=[('DDUM'+str(gi),2)]
    dem_dev['DDUM'+str(gi)]=(f'x{gi+1}',)*3
    dem_taps.append((idx,idx+8,f'x{gi+1}')); idx+=8
ROWS.append(('DEM',0.5,True,dem_f,dem_dev,dem_taps,None))
# NMOS mirror + cascode (W 6 vs 6.6 retained from schematic, flagged)
ROWS.append(('NMIR',2.0,False,[('DUM',6.6)]+rep('mn0',2,6.0)+rep('mn1',4,6.6)
             +rep('mn2',8,6.6)+[('DUM',6.6)],
             {'mn0':('vss','nn','nn'),'mn1':('vss','y1','nn'),
              'mn2':('vss','y2','nn'),'DUM':('vss','vss','vss')},None,'vss'))
ROWS.append(('NCASC',1.0,False,[('DUM',6.6)]+rep('mnc1',4,6.6)+rep('mnc2',8,6.6)
             +[('DUM',6.6)],
             {'mnc1':('y1','ibp','nb'),'mnc2':('y2','icp1','nb'),
              'DUM':('vss','vss','vss')},None,'vss'))
# Servo
ROWS.append(('SIN',5.6,True,[('DUM',14)]+[(d,14) for d in
             ['sin1' if a=='A' else 'sin2' for a in abba(32)]]+[('DUM',14)],
             {'sin1':('stt','snd1','gsin1'),'sin2':('stt','snd2','gsin2'),
              'DUM':('stt','stt','stt')},None,'stt'))
ROWS.append(('SFD',16.0,False,[('DUM',10)]+[(d,10) for d in
             ['sfd1' if a=='A' else 'sfd2' for a in abba(16)]]+[('DUM',10)],
             {'sfd1':('vss','snd1','nn'),'sfd2':('vss','snd2','nn'),
              'DUM':('vss','vss','vss')},None,'vss'))
ROWS.append(('SNC',16.0,False,[('DUM',14)]+[(d,14) for d in
             ['snc1' if a=='A' else 'snc2' for a in abba(8)]]+[('DUM',14)],
             {'snc1':('ssc1','sna','nb'),'snc2':('ssc2','pgd','nb'),
              'DUM':('vss','vss','vss')},None,'vss'))
# PMOS load: spref/spout bulk vdd; spc1 bulk snb, spc2 bulk sno (split)
sp_f=[('DUMa',10)]+rep('spref',4,10)+rep('spout',4,10)+[('DUMa',10),
      ('DUMb',10)]+rep('spc1',16,10)+[('DUMb',10),
      ('DUMc',10)]+rep('spc2',16,10)+[('DUMc',10)]
sp_dev={'spref':('vdd','snb','snb'),'spout':('vdd','sno','snb'),
        'spc1':('snb','sna','sna'),'spc2':('sno','pg','sna'),
        'DUMa':('vdd','vdd','vdd'),'DUMb':('snb','snb','snb'),
        'DUMc':('sno','sno','sno')}
ROWS.append(('SPLOAD',2.0,True,sp_f,sp_dev,[(0,10,'vdd'),(10,28,'snb'),(28,46,'sno')],None))
# Bias stacks + tail + out diode
ROWS.append(('BIASP',2.0,True,[('DUM',6)]+rep('mvb1',4,6)+[('DUM',6)],
             {'mvb1':('vdd','xb','xb'),'DUM':('vdd','vdd','vdd')},None,'vdd'))
ROWS.append(('BIASP2',1.0,True,[('DUMx',6)]+rep('mvb2',4,6)+[('DUMx',6)],
             {'mvb2':('xb','vbc','vbc'),'DUMx':('xb','xb','xb')},None,'xb'))
ROWS.append(('BIASN',1.0,False,[('DUM',6)]+rep('mnb1',2,6)+[('DUM',6)],
             {'mnb1':('yb','nb','nb'),'DUM':('vss','vss','vss')},None,'vss'))
ROWS.append(('BIASN2',2.0,False,[('DUM',6)]+rep('mnb2',2,6)+[('DUM',6)],
             {'mnb2':('vss','yb','yb'),'DUM':('vss','vss','vss')},None,'vss'))
ROWS.append(('STAIL',2.0,True,[('DUM',9.8)]+rep('stail',4,9.8)+[('DUM',9.8)],
             {'stail':('vdd','stt','pg'),'DUM':('vdd','vdd','vdd')},None,'vdd'))
ROWS.append(('OUTD',1.0,False,[('DUM',10),('outd',10),('DUM',10)],
             {'outd':('pgd','pg','pg'),'DUM':('vss','vss','vss')},None,'vss'))

NETS=['vdd','vss','pg','vbc','nb','nn','x1','x2','x3','x6','x7','x8','x9',
 'cx1','cx2','cx3','nt1','nt2','vref','e2','e3','e3a','ibn','icn2','ibp','icp1',
 'y1','y2','xb','yb','stt','snd1','snd2','gsin1','gsin2','ssc1','ssc2','sna',
 'pgd','snb','sno','ph1','ph2','ph3']
TRUNK_X0=400.0
trunk_x={}; x=TRUNK_X0
for n in NETS:
    w=1.8 if n in('vdd','vss') else 0.6
    trunk_x[n]=(x+w/2,w); x+=w+0.9
TRUNK_R=x

core=ly.create_cell('BG113_CORE')
info={'rows':{},'nets':NETS}
bus_ys={n:[] for n in NETS}
def route_terms(terms,ybase):
    """M3 bus per net in channel starting ybase; returns top y."""
    # same-x terminals of different nets: offset lower stubs (jog below
    # upper stub start) so a stub never passes through another via1
    offsets={}; byx={}
    for net,ts in terms.items():
        for tx,ty in ts: byx.setdefault(round(tx,2),[]).append((net,tx,ty))
    for gx,grp in byx.items():
        if len({g[0] for g in grp})>1:
            for k,(net,tx,ty) in enumerate(sorted(grp,key=lambda g:-g[2])):
                offsets[(net,round(tx,2),round(ty,2))]=[0,0.75,-0.75,1.5,-1.5,2.25,-2.25][k%7]
    nets=sorted(terms,key=lambda n:NETS.index(n))
    for ti,net in enumerate(nets):
        by=ybase+ti*1.3; bus_ys[net].append(by)
        xs=[t[0] for t in terms[net]]
        bx0=min(min(xs)-2.5,trunk_x[net][0]-0.3)
        bx1=max(max(xs)+2.5,trunk_x[net][0]+0.3)
        box(core,'M3',bx0,by-0.3,bx1-bx0,0.6)
        via(core,'VIA3',trunk_x[net][0],by)
        for tx,ty in terms[net]:
            off=offsets.get((net,round(tx,2),round(ty,2)),0.0)
            sx=tx+off
            via(core,'VIA1',sx,ty)  # offset via lands on widened M1 pad
            box(core,'M2',sx-0.2,ty-0.25,0.4,by+0.25-(ty-0.25))
            via(core,'VIA2',sx,by)
    return ybase+len(nets)*1.3

y=8.0
# guard ring (ptap) around core: COMP+PPLUS+M1 frame tied vss via trunk stub
for name,Lg,pmos,fingers,devnets,taps,tapnet in ROWS:
    if taps is None: taps=[(0,len(fingers),tapnet)]
    aw,terms,Wmax=finger_row(core,name,Lg,pmos,y,fingers,devnets,taps)
    ytop=route_terms(terms,y+Wmax+2.2)
    info['rows'][name]=dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),
                            y=round(y,1),h_um=round(ytop-y,1))
    y=ytop+6.0

# ---- PNP array 4x3 CC: Q1/Q3 symmetric, Q2 x8, 2 dummy (emitter=vss) ----
pnp_src=db.Layout(); pnp_src.read(
 "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/pymacros/cells/bjt/pnp_05p00x05p00.gds")
src_cell=[c for c in pnp_src.each_cell() if c.name.endswith('_0')][0]
# grid positions (col,row); centre-symmetric Q1/Q3
grid=[('q2','q1','q2','dum'),('q2','q2','q2','q2'),('dum','q2','q3','q2')]  # q1/q3, dum, q2 centroids all (1.5,1)
# centroid check: q1 at (1,0), q3 at (1,2) -> centroid x=1; q2 centroid must match
terms={'nt1':[],'e2':[],'e3':[],'vss':[]}
px0,py0,pitch=20.0,y+6.0,12.0
for r,row in enumerate(grid):
    for cidx,dev in enumerate(row):
        ox,oy=px0+cidx*pitch,py0+r*pitch
        for li in pnp_src.layer_indexes():
            info_l=pnp_src.get_info(li)
            if info_l.layer==34 and info_l.datatype==10: continue
            tgt=ly.layer(info_l.layer,info_l.datatype)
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
        terms[enet].append((cx,cy))            # emitter M1 centre
        terms['vss'].append((cx-3.77,cy))      # collector ring M1
        terms['vss'].append((cx,cy+3.03))      # base ring M1
y=route_terms(terms,py0+3*pitch+2.0)+6.0
info['rows']['PNP_CC']=dict(w_um=4*pitch,h_um=round(y-py0,1),y=round(py0,1))

# ---- Resistors: unit segments serpentine, dummies at both ends ----
def resistor(name,kind,total_len,W,seg_len,net_a,net_b,bulk_net,y0,x0=20.0):
    """kind ppoly|pplus. Segments horizontal, M1 U-turns. Returns (terms,ytop,nseg,seg)"""
    nseg=max(1,round(total_len/seg_len)); seg=round(total_len/nseg*200)/200
    terms={net_a:[],net_b:[]}
    if bulk_net: terms.setdefault(bulk_net,[])
    pitch_y=W+3.4
    # dummy segments (tied bulk/a) top and bottom
    allsegs=[('dum',seg)]+[( 'r',seg)]*nseg+[('dum',seg)]
    for i,(tag,sl) in enumerate(allsegs):
        sy=y0+i*pitch_y
        if kind=='ppoly':
            box(core,'POLY',x0-1.6,sy,sl+3.2,W)
            box(core,'PPLUS',x0-2.0,sy-0.4,sl+4.0,W+0.8)
        else:
            box(core,'COMP',x0-1.6,sy,sl+3.2,W)
            box(core,'PPLUS',x0-2.0,sy-0.4,sl+4.0,W+0.8)
        box(core,'SAB',x0,sy-0.28,sl,W+0.56)
        box(core,'RESMK',x0,sy,sl,W)
        for ex in (x0-0.8,x0+sl+0.8):
            contact(core,ex,sy+W/2)
            box(core,'M1',ex-1.8,sy+W/2-0.45,3.6,0.9)
        if tag=='dum':
            terms.setdefault(bulk_net or net_a,[]).append((x0-0.8,sy+W/2))
            terms.setdefault(bulk_net or net_a,[]).append((x0+sl+0.8,sy+W/2))
    # series U-turns between real segments (M1 vertical straps at ends)
    for i in range(nseg-1):
        sy=y0+(i+1)*pitch_y; sy2=y0+(i+2)*pitch_y
        ex=x0+seg+0.8 if i%2==0 else x0-0.8
        box(core,'M1',ex-0.45,sy+W/2-0.45,0.9,(sy2-sy)+0.9)
    # terminals: start of seg0, end of last (parity)
    terms[net_a].append((x0-0.8,y0+pitch_y+W/2))
    last_y=y0+nseg*pitch_y+W/2
    terms[net_b].append(((x0+seg+0.8) if nseg%2==1 else (x0-0.8),last_y))
    if bulk_net:  # nwell+ntap (ppoly bulk=vdd, pplus bulk=vdd)
        ah=(nseg+2)*pitch_y
        box(core,'NWELL',x0-5.6,y0-3.0,seg+11.2,ah+6.0)
        for tx in (x0-4.6,x0+seg+3.6):  # ntap columns both ends
            box(core,'COMP',tx,y0-2.0,1.0,ah+4.0)
            box(core,'NPLUS',tx-0.4,y0-2.4,1.8,ah+4.8)
            box(core,'M1',tx,y0-2.0,1.0,ah+4.0)
            cy=y0-1.0
            while cy<y0+ah+1.5: contact(core,tx+0.5,cy); cy+=6.0
            terms[bulk_net].append((tx+0.5,y0-1.0))
    ytop=y0+(nseg+2)*pitch_y
    info['rows'][name]=dict(kind=kind,total_len=total_len,W=W,nseg=nseg,
                            seg_len=round(seg,3),drawn_len=round(seg*nseg,3),y=round(y0,1),
                            w_um=round(seg+8,1),h_um=round(ytop-y0,1))
    return terms,ytop

# R1 (ppoly 57/2) beside R2a/R2b: stack vertically, centroids noted in report
t1,yt=resistor('R1','ppoly',57.0,2.0,19.0,'nt2','e2','vdd',y+8)
y=route_terms(t1,yt+2)+6
t2,yt=resistor('R2A','ppoly',460.889,2.0,20.0,'vref','e3a','vdd',y+8)
y=route_terms(t2,yt+2)+6
t3,yt=resistor('R2B_PPLUS','pplus',153.544,2.0,19.193,'e3a','e3','vdd',y+8)
y=route_terms(t3,yt+2)+6
# cx->nt/vref DEM outputs are pins: cx1=nt1? No: DEM out cx1..3 to cascode
# drains; branch dest nt1/nt2/vref connect via DEM rotation externally in
# schematic? Schematic: Xmc1 drain nt1 fixed, DEM between x and cx.
# So nt1/nt2/vref already trunk nets from PCASC? PCASC drains are cx*.
# Add labelled pin stubs: nt1/nt2/vref trunks exist via PNP/R2; PCASC
# drain nets cx1..3 are DEM-side. Schematic nt1 is mc1 drain: mismatch!
# (checked in report: layout follows schematic terminal list literally)

# guard ring frame tied vss
gx0,gy0,gx1,gy1=-8.0,0.0,TRUNK_R+4,y+4
for (x0_,y0_,w_,h_) in [(gx0,gy0,gx1-gx0,1.2),(gx0,gy1-1.2,gx1-gx0,1.2),
                        (gx0,gy0,1.2,gy1-gy0),(gx1-1.2,gy0,1.2,gy1-gy0)]:
    box(core,'COMP',x0_,y0_,w_,h_); box(core,'PPLUS',x0_-0.4,y0_-0.4,w_+0.8,h_+0.8)
    box(core,'M1',x0_,y0_,w_,h_)
    xx=x0_+1.0
    while xx<x0_+w_-0.5 and h_<=1.2: contact(core,xx,y0_+0.6); xx+=6.0
# tie guard to vss trunk (M1->via1 M2->via2 M3 stub at bottom)
via(core,'VIA1',trunk_x['vss'][0],0.6)
box(core,'M2',trunk_x['vss'][0]-0.25,0.35,0.5,3.0)
via(core,'VIA2',trunk_x['vss'][0],3.1)
box(core,'M3',trunk_x['vss'][0]-0.3,2.8,0.6,0.6)
bus_ys['vss'].append(3.1); via(core,'VIA3',trunk_x['vss'][0],3.1)

TOPY=y+6
for n in NETS:
    cx,w=trunk_x[n]
    ylo=min(bus_ys[n])-0.5 if bus_ys[n] else TOPY-2
    box(core,'M4',cx-w/2,ylo,w,TOPY-ylo)
    core.shapes(L['M4LBL']).insert(db.Text(n.upper(),db.Trans(
        db.Vector(round(cx*1000),round((TOPY-0.5)*1000)))))
bb=core.bbox()
info['core_bbox_um']=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000]
info['core_area_um2']=round((bb.width()/1000)*(bb.height()/1000))
# density: coverage + max local window 100x100 (step 25) poly/comp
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
ly.write(str(M/'bg113_core.gds'))
# x2 replication: two mirrored instances (floorplan GDS, no LVS claim)
ly2=db.Layout(); ly2.dbu=0.001
ly2.read(str(M/'bg113_core.gds'))
c2=ly2.cell('BG113_CORE')
top2=ly2.create_cell('BG113_X2')
Wc=bb.width()/1000
top2.insert(db.CellInstArray(c2.cell_index(),db.Trans(db.Vector(0,0))))
top2.insert(db.CellInstArray(c2.cell_index(),
    db.Trans(db.Trans.M90 if False else 4,db.Vector(round((2*Wc+20)*1000),0))))
ly2.write(str(M/'bg113_x2.gds'))
info['x2_bbox_um']=[0,0,round(2*Wc+20,1),round(bb.height()/1000,1)]
info['x2_area_um2']=round((2*Wc+20)*(bb.height()/1000))
(M/'info113.json').write_text(json.dumps(info,indent=1))
print(json.dumps(info,indent=1))
