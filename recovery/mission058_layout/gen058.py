"""Mission058 remaining layout, real schematics 044-054 (see CHECKPOINT).
Gen framework = gen055 (W10 unit finger, ABBA, dummies, tap rails, M2/M3/M4),
extended W-per-row for small devices. Caps/resistors NOT drawn, bounds in ckpt."""
import argparse, json, pathlib, collections
import klayout.db as db
M = pathlib.Path(__file__).parent
ap = argparse.ArgumentParser(); ap.add_argument('--block', required=True,
    choices=['aux','pga','driver','int','ref','ldo']); ap.add_argument('--fill', action='store_true')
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
def finger_array(name,nf,Lg,pmos,split_at=None,W=10.0):
    c=ly.create_cell(name); pitch=Lg+2.6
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
        cys=(1.0,4.9,8.8) if W>=9 else ((W/2,) if W<3 else (0.8,W-0.8))
        for cy in cys:
            contact(c,fx+0.5,cy); contact(c,fx+Lg+1.5,cy)
        bh=max(W-0.8,0.5); by0=(W-bh)/2
        box(c,'M1',fx+0.25,by0,0.5,bh)
        box(c,'M1',fx+Lg+1.25,by0,0.5,bh)
        contact(c,fx+1.0+Lg/2,W+0.36)
        box(c,'M1',fx+0.8,W+0.2,Lg+0.4,0.5)
    return c,aw,fxs
def abba(n): return ['A' if (i%4) in (0,3) else 'B' for i in range(n)]
def pair_row(name,Lg,pmos,na,nb,devnets,tap,split=False,W=10.0):
    """ABBA paired row; if split, A half then B half (separate nwells)."""
    if split:
        assign=['DUM']+['A']*na+['B']*nb+['DUM']; sp=na+1
    else:
        assert na==nb; assign=['DUM']+abba(na+nb)+['DUM']; sp=None
    return (name,len(assign),Lg,pmos,assign,devnets,tap,sp,W)
def seq_row(name,Lg,pmos,items,devnets,tap,W=10.0):
    """items: list of (key,count) sequential (unpaired / ratio devices)."""
    assign=['DUM']
    for k,n in items: assign += [k]*n
    assign += ['DUM']
    return (name,len(assign),Lg,pmos,assign,devnets,tap,None,W)

# devnets: key -> (S,D,G,bulk) ; DUM handled per-row via devnets['DUM']
BLOCKS={}
# ---- helpers: ota_I core rows (049 sizes, scale k in fingers) ----
def ota_rows(pfx,k=1,inp='inp',inn='inn',out='out'):
    return [
     pair_row(pfx+'NCASC',3,False,6*k,6*k,{'A':('nd1c','na','nb_cascn','vss'),'B':('nd2c',out,'nb_cascn','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
     seq_row(pfx+'FOLD',6,False,[('A',4*k),('B',4*k),('B',4*k),('A',4*k)],{'A':('vss','nd1b','pb_fold','vss'),'B':('vss','nd2b','pb_fold','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
     pair_row(pfx+'INP',2,True,8*k,8*k,{'A':('nt','nd1a',inp,'nt'),'B':('nt','nd2a',inn,'nt'),'DUM':('nt','nt','nt','nt')},'nt'),
     seq_row(pfx+'TAIL',1,True,[('A',24*k)],{'A':('vdd','nt','pb_tail','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
     pair_row(pfx+'PMIR',2,True,6*k,6*k,{'A':('vdd','nb','nb','vdd'),'B':('vdd','no','nb','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
     pair_row(pfx+'PCASC',2,True,8*k,8*k,{'A':('nb','na','na','nb'),'B':('no',out,'na','no'),'DUM':('nb','nb','nb','nb')},'nb',split=True),
    ]
# NOTE ota_rows FOLD single row 16k fingers (055 used 2 rows); NCASC bulk vss as 055.
# Rnf nd1a-nd1b / nd2a-nd2b 0.01ohm links NOT drawn (nets separate, labelled).

# ---- AUX: OTA chop/trim/clamp/gen034c (044 ac_base deck) ----
aux_rows=[
 # input chop TG W2 L0.5: n: inp/inn x chop/chop_b -> g1/g2 ; p complement
 seq_row('CHOPIN_N',0.5,False,[('A',1),('B',1),('C',1),('D',1)],
   {'A':('g1','inp','chop','vss'),'B':('g1','inn','chop_b','vss'),
    'C':('g2','inn','chop','vss'),'D':('g2','inp','chop_b','vss'),
    'DUM':('vss','vss','vss','vss')},'vss',W=2.0),
 seq_row('CHOPIN_P',0.5,True,[('A',1),('B',1),('C',1),('D',1)],
   {'A':('g1','inp','chop_b','vdd'),'B':('g1','inn','chop','vdd'),
    'C':('g2','inn','chop_b','vdd'),'D':('g2','inp','chop','vdd'),
    'DUM':('vdd','vdd','vdd','vdd')},'vdd',W=2.0),
 # branch chop n W3 L0.5 nd1a/nd2a -> nd1c/nd2c
 seq_row('CHOPBR_N',0.5,False,[('A',1),('B',1),('C',1),('D',1)],
   {'A':('nd1c','nd1a','chbr','vss'),'B':('nd2c','nd1a','chbr_b','vss'),
    'C':('nd2c','nd2a','chbr','vss'),'D':('nd1c','nd2a','chbr_b','vss'),
    'DUM':('vss','vss','vss','vss')},'vss',W=3.0),
 # clamps W10 L0.5 diode stacks nd1a/nd2a
 seq_row('CLAMP',0.5,False,[('A',1),('B',1),('C',1),('D',1)],
   {'A':('cla0','nd1a','nd1a','vss'),'B':('vss','cla0','cla0','vss'),
    'C':('clb0','nd2a','nd2a','vss'),'D':('vss','clb0','clb0','vss'),
    'DUM':('vss','vss','vss','vss')},'vss',W=10.0),
 # trim ref + gen034c aux (small devices, W as schematic)
 seq_row('TRIMREF_P',6,True,[('A',16)],{'A':('vdd','pb_trim_p','pb_trim_p','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd',W=0.6),
 seq_row('GEN_P',6,True,[('A',16)],{'A':('vdd','nb_trim_i','pb_mir','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd',W=0.6),
 seq_row('TRIMREF_N',7.9,False,[('A',2),('B',2)],{'A':('vss','pb_trim_p','nb_trim_i','vss'),'B':('vss','nb_trim_i','nb_trim_i','vss'),'DUM':('vss','vss','vss','vss')},'vss',W=2.2),
 seq_row('GEN_SW_P',0.5,True,[('A',1),('B',1),('C',1)],
   {'A':('vdd','pb_trim_p','dis_trim_b','vdd'),'B':('vdd','en_b','dis_trim_b','vdd'),
    'C':('vdd','pb_mir','dis_trim_b','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd',W=2.0),
 seq_row('GEN_SW_N',0.5,False,[('A',1),('B',1),('C',2)],
   {'A':('vss','en_b','dis_trim_b','vss'),'B':('nbias','nbias_r','dis_trim_b','vss'),
    'C':('vss','nb_trim_i','en_b','vss'),'DUM':('vss','vss','vss','vss')},'vss',W=2.0),
]
# trim DAC: 31 units W0.6 L6 (tru0..30) + 93 steer W0.6 L0.5 to tr_busL/R/D.
# selL/R/D per-unit gates bussed to sel_l/sel_r/sel_d (decoder NOT drawn, labelled).
for grp in range(4):
    units=list(range(grp*8,min(grp*8+8,31)))
    items=[(f'U{u}',1) for u in units]
    dn={f'U{u}':('vdd',f'tru{u}','pb_trim_p','vdd') for u in units}
    dn['DUM']=('vdd','vdd','vdd','vdd')
    aux_rows.append(seq_row(f'TRIMU{grp}',6,True,items,dn,'vdd',W=0.6))
    items2=[]; dn2={'DUM':('vss','vss','vss','vss')}
    for u in units:
        for side,bus in [('L','tr_busL'),('R','tr_busR'),('D','tr_busD')]:
            k=f'{side}{u}'; items2.append((k,1))
            dn2[k]=(bus,f'tru{u}',f'sel_{side.lower()}','vss')
    aux_rows.append(seq_row(f'TRIMSW{grp}',0.5,False,items2,dn2,'vss',W=0.6))
# clamp/bus terminations tr_busL->nd1c etc NOT in aux slice (044 clampL/R/D) labelled.
BLOCKS['aux']=dict(top='OTA_CHOP_TRIM_AUX058',rows=aux_rows)

# ---- PGA x8 (044/045): chopped ota_I core + SC canceller sampler TG.
# R1=2k Rf=16k Cfb47p Cmid10p Cs4p x2 series-R12.5k NOT drawn (bounds in ckpt).
# Sampler: 8 TG assumed (n W4 / p W8 L0.5) from 045 'TG w4/w8', count labelled assumed.
pga_rows=ota_rows('',1,inp='g1',inn='g2',out='pga_out')+[
 seq_row('CHOPIN_N',0.5,False,[('A',1),('B',1),('C',1),('D',1)],
   {'A':('g1','inp','chop','vss'),'B':('g1','inn','chop_b','vss'),
    'C':('g2','inn','chop','vss'),'D':('g2','inp','chop_b','vss'),
    'DUM':('vss','vss','vss','vss')},'vss',W=2.0),
 seq_row('CHOPIN_P',0.5,True,[('A',1),('B',1),('C',1),('D',1)],
   {'A':('g1','inp','chop_b','vdd'),'B':('g1','inn','chop','vdd'),
    'C':('g2','inn','chop_b','vdd'),'D':('g2','inp','chop','vdd'),
    'DUM':('vdd','vdd','vdd','vdd')},'vdd',W=2.0),
 seq_row('CHOPBR_N',0.5,False,[('A',1),('B',1),('C',1),('D',1)],
   {'A':('nd1c','nd1a','chbr','vss'),'B':('nd2c','nd1a','chbr_b','vss'),
    'C':('nd2c','nd2a','chbr','vss'),'D':('nd1c','nd2a','chbr_b','vss'),
    'DUM':('vss','vss','vss','vss')},'vss',W=3.0),
 seq_row('SAMP_N',0.5,False,[('A',4),('B',4)],
   {'A':('cs1','pga_out','phi_s1','vss'),'B':('cs2','pga_out','phi_s2','vss'),
    'DUM':('vss','vss','vss','vss')},'vss',W=4.0),
 seq_row('SAMP_P',0.5,True,[('A',4),('B',4)],
   {'A':('cs1','pga_out','phi_s1b','vdd'),'B':('cs2','pga_out','phi_s2b','vdd'),
    'DUM':('vdd','vdd','vdd','vdd')},'vdd',W=8.0),
 seq_row('HOLD_N',0.5,False,[('A',4),('B',4)],
   {'A':('held','cs1','phi_h','vss'),'B':('held','cs2','phi_h','vss'),
    'DUM':('vss','vss','vss','vss')},'vss',W=4.0),
 seq_row('HOLD_P',0.5,True,[('A',4),('B',4)],
   {'A':('held','cs1','phi_hb','vdd'),'B':('held','cs2','phi_hb','vdd'),
    'DUM':('vdd','vdd','vdd','vdd')},'vdd',W=8.0),
]
BLOCKS['pga']=dict(top='PGA058',rows=pga_rows)

# ---- DRIVER x2 (054 ota_drv2_chop_x2, exact m) ----
drv_rows=[
 pair_row('NCASC',4,False,16,16,{'A':('nd1','na','nb_cascn','vss'),'B':('nd2','out','nb_cascn','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('FOLD',4,False,[('A',12),('B',12),('B',12),('A',12)],{'A':('vss','nd1','pb_fold','vss'),'B':('vss','nd2','pb_fold','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
]
for i in range(4):
    drv_rows.append(pair_row(f'INP{i+1}',4,True,24,24,
      {'A':('nt','a1','g1','nt'),'B':('nt','a2','g2','nt'),'DUM':('nt','nt','nt','nt')},'nt'))
drv_rows+=[
 seq_row('TAIL',2,True,[('A',8)],{'A':('vdd','nt','pb_tail','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 pair_row('PMIR',4,True,16,16,{'A':('vdd','nb','nb','vdd'),'B':('vdd','no','nb','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 pair_row('PCASC',4,True,32,32,{'A':('nb','na','na','nb'),'B':('no','out','na','no'),'DUM':('nb','nb','nb','nb')},'nb',split=True),
 # chop TG W40 L1 = 4 fingers W10 each, 8n + 8p
 seq_row('CHOP_N',1,False,[('A',4),('B',4),('C',4),('D',4),('E',4),('F',4),('G',4),('H',4)],
   {'A':('g1','inp','clk','vss'),'B':('g2','inn','clk','vss'),'C':('g2','inp','clkb','vss'),'D':('g1','inn','clkb','vss'),
    'E':('nd1','a1','clk','vss'),'F':('nd2','a2','clk','vss'),'G':('nd2','a1','clkb','vss'),'H':('nd1','a2','clkb','vss'),
    'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('CHOP_P',1,True,[('A',4),('B',4),('C',4),('D',4),('E',4),('F',4),('G',4),('H',4)],
   {'A':('g1','inp','clkb','vdd'),'B':('g2','inn','clkb','vdd'),'C':('g2','inp','clk','vdd'),'D':('g1','inn','clk','vdd'),
    'E':('nd1','a1','clkb','vdd'),'F':('nd2','a2','clkb','vdd'),'G':('nd2','a1','clk','vdd'),'H':('nd1','a2','clk','vdd'),
    'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
]
BLOCKS['driver']=dict(top='DRIVER_X2_058',rows=drv_rows)

# ---- INT caps/switches (049): 14x tg049 (n W2 m2, p W2 m4), caps NOT drawn.
# Int1 Cs=Cd=2p Cf=4p; Int2 0.25/0.25/1p. Switch list exact from run049.
tg_list=[('ns1','vin','phi1'),('ns1','vcm','phi2'),('nd1','vdac','phi1'),('nd1','vcm','phi2'),
 ('nb1','vcm','phi1e'),('nb1','n1','phi2e'),('out1','n1','rst'),
 ('ns2','out1','phi1'),('ns2','vcm','phi2'),('nd2','vdac','phi1'),('nd2','vcm','phi2'),
 ('nb2','vcm','phi1e'),('nb2','n2','phi2e'),('out2','n2','rst')]
int_rows=[]
for half in range(2):
    sub=tg_list[half*7:(half+1)*7]
    items=[]; dn={'DUM':('vss','vss','vss','vss')}
    for j,(a,b,phi) in enumerate(sub):
        k=f'S{j}'; items.append((k,2)); dn[k]=(a,b,phi,'vss')
    int_rows.append(seq_row(f'INTSW_N{half+1}',0.5,False,items,dn,'vss',W=2.0))
    items=[]; dn={'DUM':('vdd','vdd','vdd','vdd')}
    for j,(a,b,phi) in enumerate(sub):
        k=f'S{j}'; items.append((k,4)); dn[k]=(a,b,phi+'b','vdd')
    int_rows.append(seq_row(f'INTSW_P{half+1}',0.5,True,items,dn,'vdd',W=2.0))
BLOCKS['int']=dict(top='INT_SW058',rows=int_rows)

# ---- REF hybrid (051/054 k0.5 no-assist pick): refbuf_b scaled.
# ota core fingers halved (k0.5 assumed scaling), pass m5, sink m1, diode m1.
# Divider 47.2k/47.2k + Cdec10p + Cc2p/Rz2k NOT drawn (bounds in ckpt).
ref_rows=[
 pair_row('NCASC',3,False,3,3,{'A':('nd1c','na','nb_cascn','vss'),'B':('nd2c','gp','nb_cascn','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 seq_row('FOLD',6,False,[('A',2),('B',2),('B',2),('A',2)],{'A':('vss','nd1b','pb_fold','vss'),'B':('vss','nd2b','pb_fold','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
 pair_row('INP',2,True,4,4,{'A':('nt','nd1a','out','nt'),'B':('nt','nd2a','inp','nt'),'DUM':('nt','nt','nt','nt')},'nt'),
 seq_row('TAIL',1,True,[('A',12)],{'A':('vdd','nt','pb_tail','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 pair_row('PMIR',2,True,3,3,{'A':('vdd','nb','nb','vdd'),'B':('vdd','no','nb','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 pair_row('PCASC',2,True,4,4,{'A':('nb','na','na','nb'),'B':('no','gp','na','no'),'DUM':('nb','nb','nb','nb')},'nb',split=True),
 seq_row('PASS',0.5,True,[('A',5)],{'A':('vdd','out','gp','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'),
 seq_row('SINK',2,False,[('A',1),('B',1)],{'A':('vss','out','gn','vss'),'B':('vss','gn','gn','vss'),'DUM':('vss','vss','vss','vss')},'vss'),
]
BLOCKS['ref']=dict(top='REF_HYBRID058',rows=ref_rows)

# ---- LDO (054 ldo054 fp2_cout33: pass200 buf8, err ota_I core) ----
# R1 1.05M R2 1M Cc5p Cfb1p Cff10p Rz5k Rg Ibuf Cout33n ext NOT drawn.
ldo_rows=ota_rows('',1,inp='fb',inn='vref',out='ga')+[
 seq_row('BUF',0.5,True,[('A',8)],{'A':('gp','vss','ga','gp'),'DUM':('gp','gp','gp','gp')},'gp'),
]
for i in range(4):
    ldo_rows.append(seq_row(f'PASS{i+1}',0.5,True,[('A',50)],
      {'A':('vdd','out','gpass','vdd'),'DUM':('vdd','vdd','vdd','vdd')},'vdd'))
BLOCKS['ldo']=dict(top='LDO058',rows=ldo_rows)


blk=BLOCKS[A.block]; ROWS=blk['rows']
# collect nets
NETS=[]
for _,_,_,_,assign,devnets,tap,_,_w in ROWS:
    for k in assign:
        for n in devnets[k][:3]:
            if n not in NETS: NETS.append(n)
    if tap not in NETS: NETS.append(tap)
for n in ('vdd','vss'):
    if n in NETS: NETS.remove(n); NETS.insert(0,n)
# row widths / trunk x
def row_aw(nf,Lg,split):
    return (nf-1)*(Lg+2.6)+Lg+2.0+(6.6 if split else 0.0)
widest=max(row_aw(nf,Lg,sp) for _,nf,Lg,_,_,_,_,sp,_w in ROWS)
trunk_x,x={},widest+5.2
for n in NETS:
    w=1.8 if n in ('vdd','vss') else 0.6
    trunk_x[n]=(x+w/2,w); x+=w+0.9
top=ly.create_cell(blk['top'])
info={'block':A.block,'top':blk['top'],'fill':A.fill,'rows':{},'nets':NETS}
pex={n:0.0 for n in NETS}; bus_ys={n:[] for n in NETS}
y0=5.0
for name,nf,Lg,pmos,assign,devnets,tap,split,W in ROWS:
    assert len(assign)==nf
    c,aw,fxs=finger_array(name,nf,Lg,pmos,split_at=split,W=W)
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
        by=y0+W+2.5+ti*1.3; bus_ys[net].append(by)
        xs=[t[0] for t in terms[net]]
        bx0=min(min(xs)-0.5,trunk_x[net][0]-0.3); bx1=max(max(xs)+0.5,trunk_x[net][0]+0.3)
        box(top,'M3',bx0,by-0.3,bx1-bx0,0.6); pex[net]+=(bx1-bx0)*0.6
        via(top,'VIA3',trunk_x[net][0],by)
        for tx,kind in terms[net]:
            if kind in 'SD': vy,stub_y0=y0+(8.8 if W>=9 else W/2),y0+(8.55 if W>=9 else W/2-0.25)
            elif kind=='G': vy,stub_y0=y0+W+0.35,y0+W+0.1
            else: vy,stub_y0=y0-2.7,y0-2.95
            via(top,'VIA1',tx,vy)
            sw=0.4 if Lg<1 else 0.5; box(top,'M2',tx-sw/2,stub_y0,sw,by+0.25-stub_y0)
            via(top,'VIA2',tx,by); pex[net]+=(by+0.25-stub_y0)*0.5
    info['rows'][name]=dict(fingers=nf,L=Lg,pmos=pmos,w_um=round(aw,1),y=y0,
                            nets=nets_row,assign=''.join(k[0] for k in assign))
    y0 += W+2.5+1.3*len(nets_row)+5.0  # pitch>bus top: M2 stubs must not overlap next row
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
out=M/f'{A.block}058{suffix}.gds'; ly.write(str(out))
(M/f'info_{A.block}{suffix}.json').write_text(json.dumps(info,indent=1))
# augmented LVS schematic (as-laid: dummies included, bulk as laid)
if not A.fill:
    devs=collections.Counter()
    for name,nf,Lg,pmos,assign,devnets,tap,split,W in ROWS:
        for i,k in enumerate(assign):
            s,d,g,b=devnets[k]
            if split and k=='DUM' and i>0: s=d=g=b=devnets['B'][3]
            # BG cascode rows: shared nwell tap vdd
            if name.startswith('BG_PCASC'): b='vdd'
            devs[(d,g,s,b,'pfet_03v3' if pmos else 'nfet_03v3',Lg,W)]+=1
    lines=[f"* Mission058 {A.block} as-laid augmented LVS schematic (dummies incl, bulk as laid)",
           f".subckt {blk['top']} "+" ".join(NETS)]
    for i,((d,g,s,b,t,Lg,W),m) in enumerate(sorted(devs.items())):
        lines.append(f"M{i} {d} {g} {s} {b} {t} w={W:g}u l={Lg:g}u m={m}")
    lines.append(f".ends {blk['top']}")
    (M/f'{A.block}058_schem_augmented.spice').write_text("\n".join(lines)+"\n")
    info['device_groups']=len(devs); info['fingers_total']=sum(devs.values())
    (M/f'info_{A.block}.json').write_text(json.dumps(info,indent=1))
print(out); print(json.dumps(info['coverage'])); print(json.dumps(info.get('fill',{})))
