"""Mission055 layout redo from REAL schematics (Mission053 assumed sizing superseded, not reused).
Blocks: OTA I_merge_GH core (049 ota_I plain core = I sizes), comparator comp_latch t2x2
(stage2 tail m=2, Mission050 pick), bandgap_casc22 MOS (052, incl ota_big_hdrm servo +
bias_gen_lp2), bias049 MOS (049). Unit finger W=10u, ABBA where paired, end dummies,
tap/guard rails per row, M2 stubs/M3 buses/M4 trunks (gen042 proven geometry).
NOT drawn (labelled in CHECKPOINT): OTA chop/trim/Cnb/bias-R, comp none (all MOS drawn),
BG PNP/resistors/Cpg/Cvref, bias049 Rnb/Cnb/master-current fixtures.
Bulk discrepancies vs schematic (substrate vss): OTA NCASC, comp T2/NB/NA, BG servo NCASC.
Integer nm, 5nm grid asserted."""
import argparse, json, pathlib, collections
import klayout.db as db
M = pathlib.Path(__file__).parent
ap = argparse.ArgumentParser(); ap.add_argument('--block', required=True,
    choices=['ota','comp','bg','bias']); ap.add_argument('--fill', action='store_true')
A = ap.parse_args()
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), M5=(81,0), MT=(53,0), M4LBL=(46,10),
    DCOMP=(22,4), DPOLY=(30,4), DM1=(34,4), DM2=(36,4), DM3=(42,4),
    DM4=(46,4), DM5=(81,4), DMT=(53,4)).items()}
def box(c, layer, x, y, w, h):
    for v in (x,y,w,h): assert abs(v*200-round(v*200))<1e-6, f'off grid {v}'
    assert w>0 and h>0
    c.shapes(L[layer]).insert(db.Box(round(x*1000),round(y*1000),
                                      round((x+w)*1000),round((y+h)*1000)))
def contact(c,cx,cy): box(c,'CONT',cx-0.11,cy-0.11,0.22,0.22)
def via(c,layer,cx,cy): box(c,layer,cx-0.13,cy-0.13,0.26,0.26)
def finger_array(name,nf,Lg,pmos,split_at=None):
    c=ly.create_cell(name); pitch=Lg+2.6; W=10.0
    gap=6.6 if split_at else 0.0
    fxs=[i*pitch+(gap if split_at and i>=split_at else 0.0) for i in range(nf)]
    aw=fxs[-1]+Lg+2.0
    halves=[(0,split_at),(split_at,nf)] if split_at else [(0,nf)]
    for a,b in halves:
        x0,x1=fxs[a],fxs[b-1]+Lg+2.0
        if pmos:
            box(c,'NWELL',x0-2,-4.2,(x1-x0)+4,16.2)
            box(c,'PPLUS',x0-1,-1,(x1-x0)+2,W+2)
        else:
            box(c,'NPLUS',x0-1,-1,(x1-x0)+2,W+2)
        # tap/guard rail south of array
        box(c,'COMP',x0,-3.2,x1-x0,1.0)
        box(c,'NPLUS' if pmos else 'PPLUS',x0-0.4,-3.6,(x1-x0)+0.8,1.8)
        box(c,'M1',x0,-3.05,x1-x0,0.7)
        x=x0+1.0
        while x<x1-0.5: contact(c,x,-2.7); x+=4.0
    for fx in fxs:
        box(c,'COMP',fx,0,Lg+2.0,W)
        box(c,'POLY',fx+1.0,-0.6,Lg,W+1.2)
        for cy in (1.0,4.9,8.8):
            contact(c,fx+0.5,cy); contact(c,fx+Lg+1.5,cy)
        box(c,'M1',fx+0.25,0.4,0.5,W-0.8)
        box(c,'M1',fx+Lg+1.25,0.4,0.5,W-0.8)
        contact(c,fx+1.0+Lg/2,W+0.36)
        box(c,'M1',fx+0.8,W+0.1,Lg+0.4,0.5)
    return c,aw,fxs
def abba(n): return ['A' if (i%4) in (0,3) else 'B' for i in range(n)]
def pair_row(name,Lg,pmos,na,nb,devnets,tap,split=False):
    """ABBA paired row; if split, A half then B half (separate nwells)."""
    if split:
        assign=['DUM']+['A']*na+['B']*nb+['DUM']; sp=na+1
    else:
        assert na==nb; assign=['DUM']+abba(na+nb)+['DUM']; sp=None
    return (name,len(assign),Lg,pmos,assign,devnets,tap,sp)
def seq_row(name,Lg,pmos,items,devnets,tap):
    """items: list of (key,count) sequential (unpaired / ratio devices)."""
    assign=['DUM']
    for k,n in items: assign += [k]*n
    assign += ['DUM']
    return (name,len(assign),Lg,pmos,assign,devnets,tap,None)

# devnets: key -> (S,D,G,bulk) ; DUM handled per-row via devnets['DUM']
BLOCKS={}
# ---- OTA I_merge_GH core (049 ota_I: tail24/L1 in8/L2 fold8/L6 ncasc6/L3 pmir6/L2 pcas8/L2)
BLOCKS['ota']=dict(top='OTA_I055',rows=[
 pair_row('NCASC',3,False,6,6,{'A':('nd1c','na','nb_cascn','vss'),'B':('nd2c','out','nb_cascn','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('FOLD1',6,False,[('A',4),('B',4)],{'A':('vss','nd1b','pb_fold','vss'),'B':('vss','nd2b','pb_fold','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('FOLD2',6,False,[('B',4),('A',4)],{'A':('vss','nd1b','pb_fold','vss'),'B':('vss','nd2b','pb_fold','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 pair_row('INP',2,True,8,8,{'A':('nt','nd1a','g1','nt'),'B':('nt','nd2a','g2','nt'),'DUM':('nt','nt','nt','nt')},'nt'),
 seq_row('TAIL',1,True,[('A',24)],{'A':('vdd','nt','pb_tail','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 pair_row('PMIR',2,True,6,6,{'A':('vdd','nb','nb','vdd'),'B':('vdd','no','nb','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 pair_row('PCASC',2,True,8,8,{'A':('nb','na','na','nb'),'B':('no','out','na','no'),'DUM':('nb','nb','nb','nb')},'nb',split=True),
])
# FOLD rows: 4+4 per row x2 rows = 8/side, mirrored order (ABBA across rows)
# ---- Comparator t2x2 (comp_latch, XmT2 m=2)
BLOCKS['comp']=dict(top='COMP_T2X2_055',rows=[
 pair_row('LOAD',4,False,1,1,{'A':('vss','va','va','vss'),'B':('vss','vb','vb','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 pair_row('LATCHN',1,False,4,4,{'A':('nt2','outp','va','vss'),'B':('nt2','outb','vb','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('TAIL2SW2',1,False,[('T2',2),('S2',2)],{'T2':('nsw2','nt2','pb_t2','vss'),'S2':('vss','nsw2','clk2','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 pair_row('INP',2,True,4,4,{'A':('nt1','va','inp','vdd'),'B':('nt1','vb','inn','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 seq_row('TAIL1',2,True,[('T1',1)],{'T1':('nsw1','nt1','pb_t1','nsw1'),'DUM':('nsw1','nsw1','nsw1','nsw1')},'nsw1'),
 seq_row('LATCHP_PRE_SW1',1,True,[('PA',1),('PB',1),('PA',1),('PB',1),('PA',1),('PB',1),('PREP',1),('PREN',1),('PREP',1),('PREN',1),('S1',2)],
   {'PA':('vdd','outb','outp','vdd'),'PB':('vdd','outp','outb','vdd'),
    'PREP':('vdd','outp','clk2','vdd'),'PREN':('vdd','outb','clk2','vdd'),
    'S1':('vdd','nsw1','clk1n','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
])
# ---- bias049 MOS
BLOCKS['bias']=dict(top='BIAS049_055',rows=[
 seq_row('MBNR',6,False,[('A',2)],{'A':('vss','pb_fold','pb_fold','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('DNB',8,False,[('A',1)],{'A':('vss','nxb','nxb','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('MBPR',1,True,[('A',3)],{'A':('vdd','pb_tail','pb_tail','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 seq_row('SRC_DIODE',2,True,[('SRC',1),('DIO',1)],
   {'SRC':('vdd','nb_cascn','pb_bias','vdd'),'DIO':('vdd','pb_bias','pb_bias','vdd'),
    'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
])
# ---- Bandgap casc22 MOS: servo ota_big_hdrm + bias_gen_lp2 + core mirrors
# servo nets prefixed s_; BG core nets as schematic
bg_rows=[
 # NMOS south
 seq_row('S_NCASC',4,False,[('A',2),('B',2)],{'A':('s_nd1','s_na','nb_cascn','vss'),'B':('s_nd2','pg','nb_cascn','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 pair_row('S_FOLD',2,False,5,5,{'A':('vss','s_nd1','pb_fold','vss'),'B':('vss','s_nd2','pb_fold','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('BG_NOUT',2,False,[('MN0',1),('MN1',2),('MBNR',1),('MBNREF',1)],
   {'MN0':('vss','nn','nn','vss'),'MN1':('vss','ibp','nn','vss'),
    'MBNR':('vss','pb_fold','pb_fold','vss'),'MBNREF':('vss','nx','pb_fold','vss'),
    'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('BG_NCASC_L4',4,False,[('MN2',4),('MBNCS',2)],
   {'MN2':('vss','icp1','nn','vss'),'MBNCS':('nx','nb_cascn','nb_cascn','vss'),
    'DUM':('vss','vss','vss','vss')},'vss'),
 # PMOS north: servo input 48+48 in 4 ABBA rows of 12+12
]
for i in range(4):
    bg_rows.append(pair_row(f'S_INP{i+1}',2,True,12,12,
      {'A':('s_nt','s_nd1','nt2','s_nt'),'B':('s_nt','s_nd2','nt1','s_nt'),
       'DUM':('s_nt','s_nt','s_nt','s_nt')},'s_nt'))
bg_rows += [
 seq_row('S_TAIL_PMIR',2,True,[('TAIL',8),('PMREF',6),('PMOUT',6)],
   {'TAIL':('vdd','s_nt','pb_tail','vdd'),'PMREF':('vdd','s_nb','s_nb','vdd'),
    'PMOUT':('vdd','s_no','s_nb','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 pair_row('S_PCASC1',4,True,12,12,{'A':('s_nb','s_na','s_na','s_nb'),'B':('s_no','pg','s_na','s_no'),'DUM':('s_nb','s_nb','s_nb','s_nb')},'s_nb',split=True),
 pair_row('S_PCASC2',4,True,12,12,{'A':('s_nb','s_na','s_na','s_nb'),'B':('s_no','pg','s_na','s_no'),'DUM':('s_nb','s_nb','s_nb','s_nb')},'s_nb',split=True),
 # BG core PMOS L2: mpd1 mp1 mp2 mp3 mp6 (m1 ea) mp7 m2 mp8 m3, bias mbpr m1
 seq_row('BG_PMIR_L2',2,True,[('MPD',1),('MP1',1),('MP2',1),('MP3',1),('MP6',1),('MP7',2),('MP8',3),('MBPR',1)],
   {'MPD':('vdd','nbref','nbref','vdd'),'MP1':('vdd','d1','pg','vdd'),'MP2':('vdd','d2','pg','vdd'),
    'MP3':('vdd','d3','pg','vdd'),'MP6':('vdd','d6','pg','vdd'),'MP7':('vdd','d7','pg','vdd'),
    'MP8':('vdd','d8','pg','vdd'),'MBPR':('vdd','pb_tail','pb_tail','vdd'),
    'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 # BG core PMOS cascode L4: mcd4 mc1/2/3/6 m4 ea mc7 m8 mc8 m12 (ratio array, sequential)
 seq_row('BG_PCASC_L4a',4,True,[('MCD',4),('MC1',4),('MC2',4),('MC3',4)],
   {'MCD':('nbref','pcb','pcb','nbref'),'MC1':('d1','nt1','pcb','d1'),
    'MC2':('d2','nt2','pcb','d2'),'MC3':('d3','vref','pcb','d3'),
    'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 seq_row('BG_PCASC_L4b',4,True,[('MC6',4),('MC7',8),('MC8',12)],
   {'MC6':('d6','nn','pcb','d6'),'MC7':('d7','ibn','pcb','d7'),'MC8':('d8','icn2','pcb','d8'),
    'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
]
# NOTE BG_PCASC bulk: schematic bulk=d1/d2/... (own nwell per device) but rows share
# one nwell tapped vdd -> bulk discrepancy, LVS schematic uses bulk=vdd (labelled).
# Servo INP gate nets: Xmp1 nd1 inp=nt2, Xmp2 nd2 inn=nt1 (Xservo nt2 nt1 pg)
BLOCKS['bg']=dict(top='BG_CASC22_MOS055',rows=bg_rows)

blk=BLOCKS[A.block]; ROWS=blk['rows']
# collect nets
NETS=[]
for _,_,_,_,assign,devnets,tap,_ in ROWS:
    for k in assign:
        for n in devnets[k][:3]:
            if n not in NETS: NETS.append(n)
    if tap not in NETS: NETS.append(tap)
for n in ('vdd','vss'):
    if n in NETS: NETS.remove(n); NETS.insert(0,n)
# row widths / trunk x
def row_aw(nf,Lg,split):
    return (nf-1)*(Lg+2.6)+Lg+2.0+(6.6 if split else 0.0)
widest=max(row_aw(nf,Lg,sp) for _,nf,Lg,_,_,_,_,sp in ROWS)
trunk_x,x={},widest+5.2
for n in NETS:
    w=1.8 if n in ('vdd','vss') else 0.6
    trunk_x[n]=(x+w/2,w); x+=w+0.9
top=ly.create_cell(blk['top'])
info={'block':A.block,'top':blk['top'],'fill':A.fill,'rows':{},'nets':NETS}
pex={n:0.0 for n in NETS}; bus_ys={n:[] for n in NETS}
y0=5.0
for name,nf,Lg,pmos,assign,devnets,tap,split in ROWS:
    assert len(assign)==nf
    c,aw,fxs=finger_array(name,nf,Lg,pmos,split_at=split)
    top.insert(db.CellInstArray(c.cell_index(),db.Trans(db.Vector(0,round(y0*1000)))))
    terms={}
    for i,(fx,dev) in enumerate(zip(fxs,assign)):
        s,d,g,b=devnets[dev]
        if split and dev=='DUM' and i>0: s=d=g=b=devnets['B'][3]
        terms.setdefault(s,[]).append((fx+0.5,'S'))
        terms.setdefault(d,[]).append((fx+Lg+1.5,'D'))
        terms.setdefault(g,[]).append((fx+1.0+Lg/2,'G'))
    terms.setdefault(tap,[]).append((-1.5,'T'))
    box(top,'M1',-2.0,y0-3.05,2.0,0.7)
    if split:  # B-half tap stub
        bt=devnets['B'][3]; tx=fxs[split]-3.4
        terms.setdefault(bt,[]).append((tx,'T'))
        box(top,'M1',tx-0.5,y0-3.05,fxs[split]-(tx-0.5),0.7)
    nets_row=sorted(terms.keys(),key=lambda n:NETS.index(n))
    for ti,net in enumerate(nets_row):
        by=y0+12.5+ti*1.3; bus_ys[net].append(by)
        xs=[t[0] for t in terms[net]]
        bx0=min(min(xs)-0.5,trunk_x[net][0]-0.3); bx1=max(max(xs)+0.5,trunk_x[net][0]+0.3)
        box(top,'M3',bx0,by-0.3,bx1-bx0,0.6); pex[net]+=(bx1-bx0)*0.6
        via(top,'VIA3',trunk_x[net][0],by)
        for tx,kind in terms[net]:
            if kind in 'SD': vy,stub_y0=y0+8.8,y0+8.55
            elif kind=='G': vy,stub_y0=y0+10.35,y0+10.1
            else: vy,stub_y0=y0-2.7,y0-2.95
            via(top,'VIA1',tx,vy)
            box(top,'M2',tx-0.25,stub_y0,0.5,by+0.25-stub_y0)
            via(top,'VIA2',tx,by); pex[net]+=(by+0.25-stub_y0)*0.5
    info['rows'][name]=dict(fingers=nf,L=Lg,pmos=pmos,w_um=round(aw,1),y=y0,
                            nets=nets_row,assign=''.join(k[0] for k in assign))
    y0 += max(19.0, 12.5+1.3*len(nets_row)+1.5)
for n in NETS:
    cx,w=trunk_x[n]; ylo,yhi=min(bus_ys[n])-0.5,max(bus_ys[n])+0.5
    box(top,'M4',cx-w/2,ylo,w,yhi-ylo); pex[n]+=(yhi-ylo)*w
    top.shapes(L['M4LBL']).insert(db.Text(n.upper(),db.Trans(db.Vector(
        round(cx*1000),round((yhi-0.5)*1000)))))
def region_of(layer):
    r=db.Region(); r.insert(top.begin_shapes_rec(L[layer])); return r.merged()
def coverage():
    bb=top.bbox(); area=(bb.width()/1000)*(bb.height()/1000); cov={}
    for nm,layers in dict(COMP=['COMP','DCOMP'],POLY=['POLY','DPOLY'],M1=['M1','DM1'],
        M2=['M2','DM2'],M3=['M3','DM3'],M4=['M4','DM4'],M5=['DM5'],MT=['DMT']).items():
        a=sum(region_of(l).area() for l in layers)/1e6; cov[nm]=round(100*a/area,2)
    return dict(bbox_um=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000],
                w_um=bb.width()/1000,h_um=bb.height()/1000,area_um2=round(area),cov_pct=cov)
if A.fill:
    bb=top.bbox(); X0,Y0,X1,Y1=bb.left/1000+0.5,bb.bottom/1000+0.5,bb.right/1000-0.5,bb.top/1000-0.5
    def tiles(layer,tile,pitch,keepouts,keep_pct=100,dx=0.0,dy=0.0):
        kos=[region_of(l).sized(int(e*1000)) for l,e in keepouts]
        placed,yy=[],Y0+dy-pitch; tiles.cand=0
        while yy+tile<=Y1:
            xx=X0+dx-pitch
            while xx+tile<=X1:
                tr=db.Region(db.Box(round(xx*1000),round(yy*1000),round((xx+tile)*1000),round((yy+tile)*1000))) if xx>=X0 and yy>=Y0 else None
                if tr is not None and all((tr&ko).is_empty() for ko in kos):
                    i=tiles.cand; tiles.cand+=1
                    if (i+1)*keep_pct//100>i*keep_pct//100:
                        box(top,layer,xx,yy,tile,tile); placed.append((xx,yy))
                xx+=pitch
            yy+=pitch
        return placed
    kos_c=[region_of('COMP').sized(3500),region_of('POLY').sized(1500),region_of('NWELL').sized(1300)]
    kos_p=[region_of('COMP').sized(3200),region_of('POLY').sized(5000),region_of('NWELL').sized(1000)]
    def rect(x,y,w): return db.Region(db.Box(round(x*1000),round(y*1000),round((x+w)*1000),round((y+w)*1000)))
    comp_tiles,npoly,yy=[],0,Y0
    while yy+6.0<=Y1:
        xx=X0
        while xx+6.0<=X1:
            if all((rect(xx+1,yy+1,4)&ko).is_empty() for ko in kos_c):
                box(top,'DCOMP',xx+1,yy+1,4,4); comp_tiles.append((xx,yy))
                if len(comp_tiles)%3==0 and all((rect(xx,yy,6)&ko).is_empty() for ko in kos_p):
                    box(top,'DPOLY',xx,yy,6,6); npoly+=1
            xx+=7.9
        yy+=7.9
    info['fill']=dict(comp_tiles=len(comp_tiles),poly_tiles=npoly)
    for dl,cl,tile,pitch,keep in [('DM1','M1',6,7,100),('DM2','M2',4,5,100),('DM3','M3',5,6,100),('DM4','M4',5,6,58)]:
        info['fill'][dl]=len(tiles(dl,tile,pitch,[(cl,2.0)],keep,dx=2.0 if dl=='DM1' else 0,dy=1.0 if dl=='DM1' else 0))
    for dl in ['DM5','DMT']: info['fill'][dl]=len(tiles(dl,4,6.5,[]))
info['coverage']=coverage()
info['pex_geom_area_um2']={n:round(pex[n],1) for n in NETS}
suffix='_fill' if A.fill else ''
out=M/f'{A.block}055{suffix}.gds'; ly.write(str(out))
(M/f'info_{A.block}{suffix}.json').write_text(json.dumps(info,indent=1))
# augmented LVS schematic (as-laid: dummies included, bulk as laid)
if not A.fill:
    devs=collections.Counter()
    for name,nf,Lg,pmos,assign,devnets,tap,split in ROWS:
        for i,k in enumerate(assign):
            s,d,g,b=devnets[k]
            if split and k=='DUM' and i>0: s=d=g=b=devnets['B'][3]
            # BG cascode rows: shared nwell tap vdd
            if name.startswith('BG_PCASC'): b='vdd'
            devs[(d,g,s,b,'pfet_03v3' if pmos else 'nfet_03v3',Lg)]+=1
    lines=[f"* Mission055 {A.block} as-laid augmented LVS schematic (dummies incl, bulk as laid)",
           f".subckt {blk['top']} "+" ".join(NETS)]
    for i,((d,g,s,b,t,Lg),m) in enumerate(sorted(devs.items())):
        lines.append(f"M{i} {d} {g} {s} {b} {t} w=10u l={Lg:g}u m={m}")
    lines.append(f".ends {blk['top']}")
    (M/f'{A.block}055_schem_augmented.spice').write_text("\n".join(lines)+"\n")
    info['device_groups']=len(devs); info['fingers_total']=sum(devs.values())
    (M/f'info_{A.block}.json').write_text(json.dumps(info,indent=1))
print(out); print(json.dumps(info['coverage'])); print(json.dumps(info.get('fill',{})))
