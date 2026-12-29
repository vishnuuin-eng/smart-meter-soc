"""Mission121: BG119_AUX redrawn for 5LM MIM-B (owner option (a)).
Identical to Mission119 AUX except MIM caps move M3/M4 -> M4/M5:
bottom plate M4 (= top plate +1.2, CAPMK = bottom extent), top plate
FUSETOP+M5, VIA4 sea inside fusetop. Terminal escapes (south, drop
x/y and channel routing unchanged):
 top: M5 tab -> VIA4 -> M4 pad (top edge 1.3um clear of virtual
      bottom plate, MIMTM.1 >=1.2) -> VIA3/M3/VIA2 at original drop.
 bot: M4 tab extension at drop_x+2.5 -> VIA4 (outside fusetop) ->
      M5 stub -> VIA4 -> separate M4 pad (1.3um clear of virtual
      bottom) -> VIA3/M3/VIA2 at original drop. No VIA3 touches the
      bottom plate (MIMTM.10); bottom connects only through VIA4.
Cell name kept BG119_AUX for integration. Production HOLD, no push.
Retained as-laid discrepancy: Xseedd bulk is p-substrate vss in layout
(schematic seedm; no deep-nwell in this cell), same class as Mission115
SNC bulk. Augmented netlist records bulk=vss for Xseedd.
"""
import json, pathlib, klayout.db as db
M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), VIA4=(41,0), M5=(81,0),
    SAB=(49,0), RESMK=(110,5),
    RESISTOR=(62,0), FUSETOP=(75,0), CAPMK=(117,5), MIMLMK=(117,10),
    M4LBL=(46,10)).items()}
core = ly.create_cell('BG119_AUX')
def box(layer,x,y,w,h):
    for v in (x,y,w,h): assert abs(v*200-round(v*200))<1e-6,(v,layer)
    assert w>0 and h>0,(layer,x,y,w,h)
    core.shapes(L[layer]).insert(db.Box(round(x*1000),round(y*1000),
                                     round((x+w)*1000),round((y+h)*1000)))
def contact(cx,cy): box('CONT',cx-0.11,cy-0.11,0.22,0.22)
def via(layer,cx,cy): box(layer,cx-0.13,cy-0.13,0.26,0.26)

PINS=['vdd','vss','vref','nt1','nt2','pg','nb','vbc','gsin1','gsin2',
      'snd1','snd2','ssc1','ssc2','ch','chb','st','stb']
INTERNAL=['ddet','seedp','seedm','seedA','seedB','seedC','clm','rpgm']
NETS=PINS+INTERNAL
EXTERNAL=set(PINS)

registry=[]   # augmented-netlist device lines data
cap_list=[]
info={'cell':'BG119_AUX','bands':{},'groups':{},'caps':{}}
bands=[]      # (name, terms{net:[(x,y,kind)]}, channel_base_y, dir) dir=+1 ch above, -1 ch below

# ---- finger row (gen115 adapted for W<2) ----
def finger_row(Lg,pmos,x0,y0,fingers,devnets,taps):
    pitch=Lg+2.35; Wmax=max(w for _,w in fingers)
    goff=[gi*5.2 for gi in range(len(taps))]
    def fx(i):
        gi=max(g for g,(a,b,tn) in enumerate(taps) if a<=i)
        return x0+i*pitch+goff[gi]
    fxs=[fx(i) for i in range(len(fingers))]
    aw=fxs[-1]+Lg+2.0-x0
    bulk_of={}
    for gi,(a,b,tn) in enumerate(taps):
        gx0,gx1=fxs[a],fxs[b-1]+Lg+2.0
        for i in range(a,b): bulk_of[fingers[i][0]]=tn
        gW=max(w for _,w in fingers[a:b])
        if pmos:
            box('NWELL',gx0-2,y0-4.2,(gx1-gx0)+4,gW+6.2)
            box('PPLUS',gx0-1,y0-1,(gx1-gx0)+2,gW+2)
        else:
            box('NPLUS',gx0-1,y0-1,(gx1-gx0)+2,gW+2)
        box('COMP',gx0,y0-3.2,gx1-gx0,1.0)
        box('NPLUS' if pmos else 'PPLUS',gx0-0.4,y0-3.6,(gx1-gx0)+0.8,1.8)
        box('M1',gx0,y0-3.05,gx1-gx0,0.7)
        x=gx0+1.0
        while x<gx1-0.5: contact(x,y0-2.7); x+=4.0
    terms={}
    for (dev,Wf),fx_ in zip(fingers,fxs):
        box('COMP',fx_,y0,Lg+2.0,Wf)
        if Wf>=2:
            box('POLY',fx_+1.0,y0-0.6,Lg,Wf+1.2)
            gcy=y0+Wf+0.36; box('M1',fx_+0.8,y0+Wf+0.1,Lg+0.4,0.5)
            box('M1',fx_+0.25,y0+0.4,0.5,Wf-0.8)
            box('M1',fx_+Lg+1.25,y0+0.4,0.5,Wf-0.8)
            sty=y0+Wf-1.0
        else:
            box('POLY',fx_+1.0,y0-0.6,Lg,Wf+2.0)
            gcy=y0+Wf+0.9; box('M1',fx_+0.8,y0+Wf+0.65,Lg+0.4,0.5)
            box('M1',fx_+0.25,y0+Wf/2-0.25,0.5,0.5)
            box('M1',fx_+Lg+1.25,y0+Wf/2-0.25,0.5,0.5)
            sty=y0+Wf/2
        cys=[]; cy=y0+1.0
        while cy<y0+Wf-0.4: cys.append(cy); cy+=3.9
        if not cys: cys=[y0+Wf/2]
        for cy in cys:
            contact(fx_+0.5,cy); contact(fx_+Lg+1.5,cy)
        contact(fx_+1.0+Lg/2,gcy)
        s,d,g=devnets[dev]
        terms.setdefault(s,[]).append((fx_+0.5,sty,'mos'))
        terms.setdefault(d,[]).append((fx_+Lg+1.5,sty,'mos'))
        terms.setdefault(g,[]).append((fx_+1.0+Lg/2,gcy,'mos'))
    for gi,(a,b,tn) in enumerate(taps):
        tx=fxs[a]-1.5
        box('M1',tx-0.5,y0-3.05,fxs[a]-(tx-0.5),0.7)
        terms.setdefault(tn,[]).append((tx,y0-2.7,'mos'))
    # registry: total W per device in this row
    from collections import defaultdict
    tot=defaultdict(float)
    for dev,Wf in fingers: tot[dev]+=Wf
    for dev,Wt in tot.items():
        s,d,g=devnets[dev]
        registry.append(dict(kind='mos',name=dev,d=d,g=g,s=s,b=bulk_of[dev],
                             typ='pfet_03v3' if pmos else 'nfet_03v3',
                             w=round(Wt,3),l=Lg,dummy=dev.startswith('DUM')))
    return aw,terms,Wmax

def row_width(Lg,fingers,taps):
    return (len(fingers)-1)*(Lg+2.35)+(len(taps)-1)*5.2+Lg+2.0
def rep(dev,n,W): return [(dev,W)]*n

def mos_group(name,Lg,pmos,x0,y0,fingers,devnets,taps=None):
    if taps is None: taps=[(0,len(fingers),devnets['_tap'])]
    aw,t,Wm=finger_row(Lg,pmos,x0,y0,fingers,devnets,taps)
    info['groups'][name]=dict(L=Lg,pmos=pmos,fingers=len(fingers),
                              w_um=round(aw,2),x=x0,y=y0,Wmax=Wm)
    return t,Wm

# ---- ppolyf_u_3k serpentine block (W=1, substrate bulk vss) ----
def resistor_block(name,x0,y0,seq,seg_len,entry_net,exit_net,reg_name=None,
                   total_len=None):
    """seq: list of tag = 'R' active segment or 'DUM'. One active chain."""
    pitch_y=2.3; W=1.0; terms={}
    act=[i for i,t in enumerate(seq) if t=='R']
    for i,tag in enumerate(seq):
        sy=y0+i*pitch_y
        # PDK high-Rs PCell geometry (draw_ppolyf_u_high_Rs_res):
        # res_mk seg x W; poly ext 0.64 ends; Pplus end blocks (space=seg);
        # SAB ext (0.1,0.28); RESISTOR marker enc (1.04,0.4).
        box('POLY',x0-0.64,sy,seg_len+1.28,W)
        box('PPLUS',x0-0.82,sy-0.18,0.82,W+0.36)
        box('PPLUS',x0+seg_len,sy-0.18,0.82,W+0.36)
        box('SAB',x0-0.1,sy-0.28,seg_len+0.2,W+0.56)
        box('RESMK',x0,sy,seg_len,W)
        box('RESISTOR',x0-1.04,sy-0.4,seg_len+2.08,W+0.8)
        for ex in (x0-0.46,x0+seg_len+0.46):
            contact(ex,sy+W/2); box('M1',ex-1.8,sy+W/2-0.45,3.6,0.9)
        if tag=='DUM':
            terms.setdefault('vss',[]).append((x0-0.46,sy+W/2,'res'))
            terms.setdefault('vss',[]).append((x0+seg_len+0.46,sy+W/2,'res'))
            registry.append(dict(kind='res',name=f'{name}dum{i}',a='vss',b='vss',
                                 bulk='vss',l=seg_len,w=1.0,dummy=True))
    for k in range(len(act)-1):
        i,j=act[k],act[k+1]
        sy=y0+i*pitch_y+W/2; sy2=y0+j*pitch_y+W/2
        if k%2==0:  # right strap
            box('M1',x0+seg_len+3.2,sy-0.45,0.9,(sy2-sy)+0.9)
            box('M1',x0+seg_len,sy-0.45,4.1,0.9)
            box('M1',x0+seg_len,sy2-0.45,4.1,0.9)
        else:       # left strap
            box('M1',x0-4.1,sy-0.45,0.9,(sy2-sy)+0.9)
            box('M1',x0-4.1,sy-0.45,4.1,0.9)
            box('M1',x0-4.1,sy2-0.45,4.1,0.9)
    # chain ends: entry left of first; exit right if odd count else left
    terms.setdefault(entry_net,[]).append((x0-0.46,y0+act[0]*pitch_y+W/2,'res'))
    ex=x0+seg_len+0.46 if len(act)%2==1 else x0-0.46
    terms.setdefault(exit_net,[]).append((ex,y0+act[-1]*pitch_y+W/2,'res'))
    if reg_name:
        registry.append(dict(kind='res',name=reg_name,a=entry_net,b=exit_net,
                             bulk='vss',l=total_len,w=1.0,dummy=False))
    h=len(seq)*pitch_y
    info['groups'][name]=dict(seg_len=seg_len,rows=len(seq),x=x0,y=y0,
                              h_um=round(h,2),active_segs=len(act))
    return terms,h

def merge(dst,src):
    for n,ts in src.items(): dst.setdefault(n,[]).extend(ts)
    return dst

# ================= MOS band A: chop + Xmvbn + RseedB + Rddet =================
yA=9.5; termsA={}; WmA=0
t,Wm=mos_group('CHB',0.5,False,7.0,yA,
    [('DUMchb',5)]+rep('chb1',2,5)+rep('chb2',2,5)+[('DUMchb',5),('DUMchb',5)]
    +rep('chb4',2,5)+rep('chb3',2,5)+[('DUMchb',5)],
    {'chb1':('ssc1','snd1','ch'),'chb2':('ssc1','snd2','chb'),
     'chb3':('ssc2','snd2','ch'),'chb4':('ssc2','snd1','chb'),
     'DUMchb':('vss','vss','vss'),'_tap':'vss'})
merge(termsA,t); WmA=max(WmA,Wm)
t,Wm=mos_group('CHIN',0.5,False,44.35,yA,
    [('DUMchin',1),('chi1n',1),('chi2n',1),('chd1',0.5),('chd2',0.5),
     ('chi4n',1),('chi3n',1),('DUMchin',1)],
    {'chi1n':('gsin1','nt2','ch'),'chi2n':('gsin1','nt1','chb'),
     'chi3n':('gsin2','nt1','ch'),'chi4n':('gsin2','nt2','chb'),
     'chd1':('gsin1','gsin1','chb'),'chd2':('gsin2','gsin2','chb'),
     'DUMchin':('vss','vss','vss'),'_tap':'vss'})
merge(termsA,t); WmA=max(WmA,Wm)
t,Wm=mos_group('CHIP',0.5,True,70.3,yA,
    [('DUMchip',2),('chi1p',2),('chi2p',2),('DUMchip',2),('DUMchip',2),
     ('chi4p',2),('chi3p',2),('DUMchip',2)],
    {'chi1p':('gsin1','nt2','chb'),'chi2p':('gsin1','nt1','ch'),
     'chi3p':('gsin2','nt1','chb'),'chi4p':('gsin2','nt2','ch'),
     'DUMchip':('vdd','vdd','vdd'),'_tap':'vdd'})
merge(termsA,t); WmA=max(WmA,Wm)
t,Wm=mos_group('MVBN',30.0,False,96.25,yA,
    [('DUMmvbn',0.5),('mvbn',0.5),('DUMmvbn',0.5)],
    {'mvbn':('vss','vbc','vdd'),'DUMmvbn':('vss','vss','vss'),'_tap':'vss'})
merge(termsA,t); WmA=max(WmA,Wm)
# RseedB (vdd->seedB, 5x25) + Rddet (ddet->vss, 1x10) in band-A spare width
t,h=resistor_block('RSEEDB',201.2,yA-3.5,['DUM']+['R']*5+['DUM'],25.0,
                   'vdd','seedB',reg_name='RseedB',total_len=125.0)
merge(termsA,t)
t,h=resistor_block('RDDET',247.2,yA-3.5,['DUM','R','DUM'],10.0,
                   'ddet','vss',reg_name='Rddet',total_len=10.0)
merge(termsA,t)

# ================= MOS band B: startup MOS + RseedA =================
yB=40.0; termsB={}; termsB_up={}; WmB=0
t,Wm=mos_group('NMOS1',1.0,False,7.7,yB,
    [('DUMn1',5)]+rep('sdet',4,5)+rep('seedd',2,5)+[('invn',1),('DUMn1',5)],
    {'sdet':('ddet','st','vref'),'seedd':('seedm','seedp','seedp'),
     'invn':('vss','stb','st'),'DUMn1':('vss','vss','vss'),'_tap':'vss'})
merge(termsB,t); WmB=max(WmB,Wm)
# PMOS L1: bulk groups [vdd: dum,clamp1,invp][seedA][seedB][seedC][clm: clamp2,dum]
p1_f=[('DUMp1',2),('clamp1',0.5),('invp',2),
      ('seedA',2),('seedA',2),('seedB',2),('seedB',2),
      ('seedC',2),('seedC',2),('clamp2',0.5),('DUMp1c',2)]
p1_dev={'clamp1':('vdd','clm','clm'),'invp':('vdd','stb','st'),
        'seedA':('seedA','nt1','stb'),'seedB':('seedB','nt2','stb'),
        'seedC':('seedC','vref','stb'),'clamp2':('clm','pg','pg'),
        'DUMp1':('vdd','vdd','vdd'),'DUMp1c':('clm','clm','clm')}
p1_taps=[(0,3,'vdd'),(3,5,'seedA'),(5,7,'seedB'),(7,9,'seedC'),(9,11,'clm')]
t,Wm=mos_group('PMOS1',1.0,True,40.8,yB,p1_f,p1_dev,p1_taps)
merge(termsB,t); WmB=max(WmB,Wm)
t,Wm=mos_group('SUP',20.0,True,103.6,yB,
    [('DUMsup',0.5),('sup',0.5),('DUMsup',0.5)],
    {'sup':('vdd','st','vss'),'DUMsup':('vdd','vdd','vdd'),'_tap':'vdd'})
merge(termsB,t); WmB=max(WmB,Wm)
t,Wm=mos_group('SSEED',8.0,False,174.3,yB,
    [('DUMsseed',0.5),('sseed',0.5),('DUMsseed',0.5)],
    {'sseed':('vss','seedm','st'),'DUMsseed':('vss','vss','vss'),'_tap':'vss'})
merge(termsB,t); WmB=max(WmB,Wm)
t,h=resistor_block('RSEEDA',231.2,yB-5.5,['DUM']+['R']*5+['DUM'],25.0,
                   'vdd','seedA',reg_name='RseedA',total_len=125.0)
merge(termsB,t)
# Merged MOS channel between A (below) and B (above): bus order
# A-only bottom, shared middle, B-only top, so same-x A/B M2 stubs
# are disjoint. pg/vref B-terminals move to resistor/cap channel
# (nets already there; saves 2 bus lines here).
termsAB={}
for src in (termsA,termsB):
    for n,ts in src.items():
        if n in ('pg','vref') and src is termsB:
            termsB_up.setdefault(n,[]).extend(ts)
        else:
            termsAB.setdefault(n,[]).extend(ts)
orderAB=(['ch','chb','gsin1','gsin2','snd1','snd2','ssc1','ssc2','vbc']
         +['vss','vdd','ddet','seedB','nt1','nt2']
         +['seedm','seedp','seedA','seedC','clm','st','stb'])
assert set(orderAB)==set(termsAB),(set(orderAB)^set(termsAB))
chAB=yA+WmA+1.7
bands.append(('MOS_AB',termsAB,chAB,+1,orderAB))
info['bands']['MOS_AB']=dict(y=yA,channel_y=chAB,nets=len(termsAB))

# ================= Resistor band: Rseedpg(split) RseedC Rseed2 =================
yR=47.5; termsR={}
t,hR=resistor_block('RSEEDPG_A',11.1,yR,['DUM']+['R']*10+['DUM'],50.0,
                    'pg','rpgm')
merge(termsR,t)
t,h=resistor_block('RSEEDPG_B',74.3,yR,['DUM']+['R']*10+['DUM'],50.0,
                   'rpgm','seedp')
merge(termsR,t)
registry.append(dict(kind='res',name='Rseedpg',a='pg',b='seedp',bulk='vss',
                     l=1000.0,w=1.0,dummy=False))
t,h=resistor_block('RSEEDC',142.5,yR,['DUM']+['R']*10+['DUM'],37.5,
                   'vdd','seedC',reg_name='RseedC',total_len=375.0)
merge(termsR,t)
t,h=resistor_block('RSEED2',189.2,yR,['DUM']+['R']*10+['DUM'],34.5,
                   'vref','nt1',reg_name='Rseed2',total_len=345.0)
merge(termsR,t)
info['bands']['RESISTORS']=dict(y=yR,nets=len(termsR))

# ================= Cap band (channel below caps) =================
cap_terms={}
def mim_cap(name,x,y,w,h,top_net,bot_net,top_drop_x,bot_drop_x):
    """5LM MIM-B. x,y = bottom-plate lower-left; w,h = top-plate size.
    Bottom M4 = top+1.2, CAPMK = bottom size, top = FUSETOP+M5,
    mim_l_mk strip at top-plate bottom edge, VIA4 sea inside fusetop.
    Virtual bottom plate (fusetop sized 1.06 and bottom M4) = bottom
    plate plus tab stub down to y-0.46; every other M4 polygon below
    is kept >=1.3um from it (MIMTM.1 >=1.2)."""
    box('M4',x,y,w+1.2,h+1.2)
    box('CAPMK',x,y,w+1.2,h+1.2)
    box('M5',x+0.6,y+0.6,w,h)
    box('FUSETOP',x+0.6,y+0.6,w,h)
    box('MIMLMK',x+0.6,y+0.6,w,0.1)
    # VIA4 sea inside top plate (fusetop enclosure >=0.4, MIMTM.4)
    vx=x+3.1
    while vx<x+0.6+w-2.0:
        vy=y+3.1
        while vy<y+0.6+h-2.0:
            via('VIA4',vx,vy); vy+=6.0
        if h<8: via('VIA4',vx,y+0.6+h/2)
        vx+=6.0
    # top terminal: M5 tab south, VIA4 to M4 pad clear of virtual
    # bottom, VIA3/M3/VIA2 stack at the original drop point
    box('M5',top_drop_x-0.6,y-2.3,1.2,3.5)
    via('VIA4',top_drop_x,y-1.7)
    box('M4',top_drop_x-0.5,y-2.3,1.0,1.0)
    via('VIA3',top_drop_x,y-1.7)
    box('M3',top_drop_x-0.5,y-2.3,1.0,1.0)
    via('VIA2',top_drop_x,y-1.7)
    cap_terms.setdefault(top_net,[]).append((top_drop_x,y-1.7,'cap'))
    # bottom terminal: M4 tab extension (same polygon as bottom
    # plate) at bot_drop_x+2.5, VIA4 up to M5 stub, VIA4 down to a
    # separate M4 pad clear of the virtual bottom, then VIA3/M3/VIA2
    # at the original drop point. Bottom connects only through VIA4.
    tab_x=bot_drop_x+2.5
    box('M4',tab_x-0.6,y-2.2,1.2,2.8)
    via('VIA4',tab_x,y-1.6)
    box('M5',bot_drop_x-0.6,y-2.2,(tab_x+0.6)-(bot_drop_x-0.6),1.2)
    via('VIA4',bot_drop_x,y-1.6)
    box('M4',bot_drop_x-0.5,y-2.5,1.0,1.2)
    via('VIA3',bot_drop_x,y-2.0)
    box('M3',bot_drop_x-0.5,y-2.5,1.0,1.0)
    via('VIA2',bot_drop_x,y-2.0)
    cap_terms.setdefault(bot_net,[]).append((bot_drop_x,y-2.0,'cap'))
    cap_list.append(dict(name=name,top_net=top_net,bot_net=bot_net,
                         w_um=w,h_um=h,area_um2=w*h,cap_pf=round(w*h*0.002,3),
                         x=x,y=y))
    registry.append(dict(kind='cap',name=name,a=top_net,b=bot_net,w=w,h=h,
                         dummy=False))
    info['caps'][name]=dict(x=x,y=y,w_um=w,h_um=h,top=top_net,bot=bot_net)

yC=88.7
mim_cap('Cnb', 7.0,yC,        100,5,  'nb','vss', 30.0,80.0)
mim_cap('Cst',110.7,yC,        25,5,  'st','vss',118.0,130.0)
mim_cap('Cpg',214.4,yC,        50,30, 'pg','vdd',228.0,248.0)
mim_cap('Cnt1',7.0,yC+10.2,   100,100,'nt1','vss',40.0,90.0)
mim_cap('Cnt2',110.7,yC+10.2, 100,100,'nt2','vss',150.0,200.0)
mim_cap('Cvref',214.4,yC+35.2,50,70,'vref','vss',234.0,258.0)
cap_top=yC+10.2+101.2
# Merged resistor+cap channel between resistor band (below) and caps
# (above): R-only bottom, shared middle, cap-only top; plus pg/vref
# B-terminals routed up through resistor band to this channel.
termsRC={}
for src in (termsR,cap_terms,termsB_up):
    for n,ts in src.items(): termsRC.setdefault(n,[]).extend(ts)
orderRC=(['rpgm','seedp','seedC']
         +['vss','vdd','pg','vref','nt1']
         +['nb','st','nt2'])
assert set(orderRC)==set(termsRC),(set(orderRC)^set(termsRC))
chRC=yR+hR+1.2
bands.append(('RES_CAP',termsRC,chRC,+1,orderRC))
info['bands']['RES_CAP']=dict(y=yC,channel_y=chRC,nets=len(termsRC))

# ================= Routing: M3 buses + M4 spine trunks =================
bus_ys={n:[] for n in NETS}; band_buses=[]
for name,terms,ch_y,direction,order in bands:
    nets=order
    buses={net:ch_y+ti*0.9 for ti,net in enumerate(nets)}
    for net,by in buses.items(): bus_ys[net].append(by)
    band_buses.append((name,terms,buses))
PIN_Y=5.0
spans={}
for n in NETS:
    if not bus_ys[n]: continue
    lo,hi=min(bus_ys[n])-0.5,max(bus_ys[n])+0.5
    if n in EXTERNAL: lo=PIN_Y
    spans[n]=(lo,hi)
tracks=[]; trunk_x={}
for n in sorted(spans,key=lambda n:(spans[n][0],NETS.index(n))):
    lo,hi=spans[n]
    for ti,tr in enumerate(tracks):
        if all(hi<o[0] or lo>o[1] for o in tr):
            tr.append((lo,hi)); trunk_x[n]=ti; break
    else:
        tracks.append([(lo,hi)]); trunk_x[n]=len(tracks)-1
SPINE_L=130.0
trunk_cx={n:SPINE_L+0.55+trunk_x[n]*1.1 for n in trunk_x}  # MT.2a spacing 0.5
info['spine_tracks']=len(tracks); info['spine_x']=[SPINE_L,round(SPINE_L+len(tracks)*1.1,2)]

via2_drawn={}
pex={n:dict(M2_len=0.0,M2_area=0.0,M3_len=0.0,M3_area=0.0,M4_len=0.0,M4_area=0.0,vias=0) for n in NETS}
for name,terms,buses in band_buses:
    if name=='RES_CAP':
        drops=[(tx,net) for net,ts in terms.items() for tx,ty,k in ts if k=='cap']
        for i,(x1,n1) in enumerate(drops):
            for x2,n2 in drops[i+1:]:
                assert n1==n2 or abs(x1-x2)>=0.9,(x1,n1,x2,n2)
    # Stub-x assignment with collision avoidance: M2 stub centre spacing
    # >=0.7 where spans overlap (M2 space 0.28, stub w 0.4); same-net
    # same-bus stubs either coincident or >=0.8 (via2 size/spacing);
    # stub must not cross another net's via1; jog must not cross
    # another net's stub. Cap drops fixed, others may jog on M2.
    all_terms=[(net,tx,ty,kind) for net,ts in terms.items() for tx,ty,kind in ts]
    all_terms.sort(key=lambda t:{'cap':0,'mos':1,'res':2}[t[3]])
    placed=[]  # (net,sx,ylo,yhi,by)
    stub_x={}
    import sys as _sys; _sys.setrecursionlimit(10000)
    nodes=[0]
    def assign(i):
        if i==len(all_terms): return True
        nodes[0]+=1
        if nodes[0]>300000: raise AssertionError(('stub search',name))
        net,tx,ty,kind=all_terms[i]
        by=buses[net]; ylo,yhi=min(ty,by)-0.25,max(ty,by)+0.25
        cands=[tx] if kind=='cap' else [tx]+[q[1] for q in placed
               if q[0]==net and q[4]==by and abs(q[1]-tx)<=2.8]+[tx+d for d in
               (0.7,-0.7,1.4,-1.4,2.1,-2.1,2.8,-2.8)]
        seen=set()
        for sx in cands:
            if round(sx,2) in seen: continue
            seen.add(round(sx,2)); ok=True
            for (n2,sx2,lo2,hi2,by2,tx2,ty2) in placed:
                if min(yhi,hi2)-max(ylo,lo2)>0:
                    if n2!=net and abs(sx-sx2)<0.7: ok=False; break
                    if n2==net and by2==by and 0<abs(sx-sx2)<0.8: ok=False; break
                if n2!=net and lo2-0.2<ty<hi2+0.2 and min(tx,sx)-0.35<sx2<max(tx,sx)+0.35:
                    ok=False; break
                # candidate stub crossing placed jog
                if n2!=net and ylo-0.2<ty2<yhi+0.2 and min(tx2,sx2)-0.35<sx<max(tx2,sx2)+0.35:
                    ok=False; break
                # stub crossing another net's via2 / via2 on another stub
                if n2!=net and ylo<by2<yhi and abs(sx-sx2)<0.4:
                    ok=False; break
                if n2!=net and lo2<by<hi2 and abs(sx-sx2)<0.4:
                    ok=False; break
                if n2!=net and abs(by2-ty)<0.4 and min(tx,sx)-0.35<sx2<max(tx,sx)+0.35:
                    ok=False; break
            if ok:
                for (n2,tx2,ty2,k2) in all_terms:
                    if n2!=net and ylo<ty2<yhi and abs(sx-tx2)<0.4:
                        ok=False; break
                    # jog crossing another net's via1
                    if n2!=net and abs(ty2-ty)<0.4 and min(tx,sx)-0.35<tx2<max(tx,sx)+0.35:
                        ok=False; break
            if not ok: continue
            stub_x[(net,round(tx,2),round(ty,2))]=sx
            placed.append((net,sx,ylo,yhi,by,tx,ty))
            if assign(i+1): return True
            placed.pop(); del stub_x[(net,round(tx,2),round(ty,2))]
        return False
    assert assign(0),(name,'stub assignment failed')
    for net,ts in terms.items():
        by=buses[net]
        xs=[stub_x[(net,round(tx,2),round(ty,2))] for tx,ty,k in ts]
        bx0=min(min(xs)-2.5,trunk_cx[net]-0.3)
        bx1=max(max(xs)+2.5,trunk_cx[net]+0.3)
        box('M3',bx0,by-0.3,bx1-bx0,0.6)
        pex[net]['M3_len']+=bx1-bx0; pex[net]['M3_area']+=0.6*(bx1-bx0)
        pex[net]['vias']+=1
        via('VIA3',trunk_cx[net],by)
        for tx,ty,kind in ts:
            sx=stub_x[(net,round(tx,2),round(ty,2))]
            if kind in ('mos','res'): via('VIA1',tx,ty)
            ylo,yhi=min(ty,by),max(ty,by)
            box('M2',sx-0.2,ylo-0.25,0.4,(yhi+0.25)-(ylo-0.25))
            pex[net]['M2_len']+=(yhi-ylo+0.5); pex[net]['M2_area']+=0.4*(yhi-ylo+0.5)
            if abs(sx-tx)>0.01:
                box('M2',min(tx,sx)-0.2,ty-0.2,abs(sx-tx)+0.4,0.4)
                pex[net]['M2_len']+=abs(sx-tx)+0.4; pex[net]['M2_area']+=0.4*(abs(sx-tx)+0.4)
            if not any(abs(sx-vx)<0.8 for vx in via2_drawn.get((net,by),[])):
                via('VIA2',sx,by); via2_drawn.setdefault((net,by),[]).append(sx)
for n,(lo,hi) in spans.items():
    box('M4',trunk_cx[n]-0.3,lo,0.6,hi-lo)
    pex[n]['M4_len']+=hi-lo; pex[n]['M4_area']+=0.6*(hi-lo)
    if n in EXTERNAL:
        core.shapes(L['M4LBL']).insert(db.Text(n.upper(),db.Trans(
            db.Vector(round(trunk_cx[n]*1000),round((PIN_Y+0.6)*1000)))))

# guard ring frame tied vss
gx0,gy0,gx1,gy1=3.5,2.0,268.6,cap_top+3.5
for (x0_,y0_,w_,h_) in [(gx0,gy0,gx1-gx0,1.2),(gx0,gy1-1.2,gx1-gx0,1.2),
                        (gx0,gy0,1.2,gy1-gy0),(gx1-1.2,gy0,1.2,gy1-gy0)]:
    box('COMP',x0_,y0_,w_,h_); box('PPLUS',x0_-0.4,y0_-0.4,w_+0.8,h_+0.8)
    box('M1',x0_,y0_,w_,h_)
    xx=x0_+1.0
    while xx<x0_+w_-0.5 and h_<=1.2: contact(xx,y0_+0.6); xx+=6.0
    yy=y0_+1.0
    while yy<y0_+h_-0.5 and w_<=1.2: contact(x0_+0.6,yy); yy+=6.0
via('VIA1',trunk_cx['vss'],2.6)
box('M2',trunk_cx['vss']-0.25,2.35,0.5,3.0)
via('VIA2',trunk_cx['vss'],5.1); box('M3',trunk_cx['vss']-0.3,4.8,0.6,0.6)
via('VIA3',trunk_cx['vss'],5.1)
# Mission121: extend vss M4 trunk 0.3 south so it fully overlaps the
# guard-ring VIA3 (pre-existing Mission119 V3.4a sliver at y4.97-5.0;
# pin label/track end unchanged, extension box does not contain label)
box('M4',trunk_cx['vss']-0.3,4.7,0.6,0.5)

bb=core.bbox()
info['bbox_um']=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000]
info['width_um']=round(bb.width()/1000,2); info['height_um']=round(bb.height()/1000,2)
info['area_um2']=round((bb.width()/1000)*(bb.height()/1000))
info['aspect_ratio']=round(info['width_um']/info['height_um'],3)
info['cap_list']=cap_list
info['pex_geom']={n:{k:round(v,2) for k,v in g.items()} for n,g in pex.items() if g['M2_len']+g['M3_len']+g['M4_len']>0}
info['device_count']=len(registry)
info['active_device_count']=sum(1 for r in registry if not r['dummy'])
info['dummy_device_count']=sum(1 for r in registry if r['dummy'])
info['pins']=PINS
def region(layer):
    r=db.Region(); r.insert(core.begin_shapes_rec(L[layer])); return r.merged()
for nm in ('COMP','POLY','M1','M2','M3','M4','M5'):
    info[nm+'_cov_pct']=round(100*region(nm).area()/1e6/info['area_um2'],2)
ly.write(str(M/'bg121_aux.gds'))
(M/'info121_aux.json').write_text(json.dumps(info,indent=1))

# ---- augmented as-laid LVS netlist ----
lines=["* Mission121 BG119_AUX augmented as-laid netlist (same devices as Mission119)",
       "* Xseedd bulk=vss as laid (schematic seedm, retained). Rseedpg split",
       "* serpentine halves joined via internal net rpgm (bus). Caps drawn as",
       "* cap_mim_2f0_m4m5_noshield (c_length/c_width = top-plate dims in info",
       "* json); deck extracts cap_mim_2f0fF A/P, recorded below bot top.",
       ".subckt BG119_AUX "+" ".join(PINS)]
for r in registry:
    if r['kind']=='mos':
        lines.append(f"M{r['name']} {r['d']} {r['g']} {r['s']} {r['b']} "
                     f"{r['typ']} w={r['w']}u l={r['l']}u")
    elif r['kind']=='res':
        ohms=int(round(3000*r['l']/r['w']))
        lines.append(f"R{r['name']} {r['a']} {r['b']} {r['bulk']} {ohms} "
                     f"ppolyf_u_3k L={r['l']}U W={r['w']}U")
    else:
        lines.append(f"C{r['name']} {r['b']} {r['a']} cap_mim_2f0fF "
                     f"W={r['w']}u L={r['h']}u")
lines+=[".ends BG119_AUX",""]
(M/'bg121_aux_augmented.spice').write_text("\n".join(lines))
print(json.dumps({k:info[k] for k in ('bbox_um','width_um','height_um',
      'area_um2','aspect_ratio','spine_tracks','device_count',
      'active_device_count','dummy_device_count')},indent=1))
