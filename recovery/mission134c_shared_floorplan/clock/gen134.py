"""Mission134C CLOCKGEN (compacted from Mission132c) bottom-up layout, GF180MCU 5LM.
Schematic exact: mission093 clockgen093 expanded. Cell CLK134 ports
m en vdd vss v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b
chbr chbr_b pb nb (pb/nb bias diode nodes, iref fixtures external;
v16 rail fixture external; schematic ground = vss).
Craft: W2 unit fingers (nfet W1 exact, diodes W2.2/W0.92 exact),
shared-diffusion islands, dummy fingers both ends + between units,
gate strap merging per device, 10 identical delay units in 5 strips
of 2 (same orientation L->R), tap buffers in strips adjacent to
taps 3/7/9/10, MIM caps east column bottom-plate vss (quiet),
east M4 spine with pb/nb shielded between vdd/vss trunks, guard
ring. Clockgen sits at shielded digital edge (Mission117 owner
correction), never between quiet analog blocks. NO PUSH, HOLD.
Framework adapted from mission131 gen131.py primitives.
"""
import json, pathlib, klayout.db as db
M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), VIA4=(41,0), M5=(81,0),
    FUSETOP=(75,0), CAPMK=(117,5), MIMLMK=(117,10), M4LBL=(46,10)).items()}
core = ly.create_cell('CLK134')
def box(layer,x,y,w,h):
    for v in (x,y,w,h): assert abs(v*200-round(v*200))<1e-6,(v,layer)
    assert w>0 and h>0,(layer,x,y,w,h)
    core.shapes(L[layer]).insert(db.Box(round(x*1000),round(y*1000),
                                     round((x+w)*1000),round((y+h)*1000)))
def contact(cx,cy): box('CONT',cx-0.11,cy-0.11,0.22,0.22)
def via(layer,cx,cy): box(layer,cx-0.13,cy-0.13,0.26,0.26)

# ---- device table: dev -> (typ,W,Lg,s,d,g,bulk) schematic exact ----
DEV={}
def dev(name,typ,W,Lg,s,d,g,bulk):
    assert name not in DEV; DEV[name]=(typ,W,Lg,s,d,g,bulk)
# bias diodes + en inverter
dev('bp','pfet_03v3',2.2,1.0,'pb','vdd','pb','vdd')
dev('bn','nfet_03v3',0.92,1.0,'vss','nb','nb','vss')
dev('enb_p','pfet_03v3',4,0.5,'vdd','enb','en','vdd')
dev('enb_n','nfet_03v3',2,0.5,'vss','enb','en','vss')
def buf(inst,a,y):
    dev(inst+'_invp','pfet_03v3',4,0.5,'vdd',inst+'_x',a,'vdd')
    dev(inst+'_invn','nfet_03v3',2,0.5,'vss',inst+'_x',a,'vss')
    dev(inst+'_p','pfet_03v3',2,0.5,inst+'_vp',y,inst+'_x',inst+'_vp')
    dev(inst+'_pen','pfet_03v3',2,0.5,'vdd',inst+'_vp','enb','vdd')
    dev(inst+'_n','nfet_03v3',1,0.5,'vss',y,inst+'_x','vss')
    dev(inst+'_en','nfet_03v3',1,0.5,'vss',y,'enb','vss')
def comp(inst,a,y):
    dev(inst+'_p','pfet_03v3',2,0.5,inst+'_vp',y,a,inst+'_vp')
    dev(inst+'_pen','pfet_03v3',2,0.5,'vdd',inst+'_vp','enb','vdd')
    dev(inst+'_n','nfet_03v3',1,0.5,'vss',y,a,'vss')
    dev(inst+'_en','nfet_03v3',1,0.5,'vss',y,'enb','vss')
def inv16(inst,a,y):
    dev(inst+'_p','pfet_03v3',8,0.5,inst+'_vp',y,a,inst+'_vp')
    dev(inst+'_pen','pfet_03v3',8,0.5,'v16',inst+'_vp','enb','v16')
    dev(inst+'_n','nfet_03v3',4,0.5,'vss',y,a,'vss')
    dev(inst+'_en','nfet_03v3',4,0.5,'vss',y,'enb','vss')
buf('bufA','m','cmdA'); comp('compA','m','cmdA_b')
for i in range(1,11):
    a='cmdA' if i==1 else f'n{i-1}'; y=f'n{i}'
    dev(f'u{i}_pb','pfet_03v3',8,1.0,'vdd',f'u{i}_xp','pb','vdd')
    dev(f'u{i}_p','pfet_03v3',4,0.5,f'u{i}_xp',f'u{i}_x',a,'vdd')
    dev(f'u{i}_n','nfet_03v3',2,0.5,f'u{i}_xn',f'u{i}_x',a,'vss')
    dev(f'u{i}_nb','nfet_03v3',4,1.0,'vss',f'u{i}_xn','nb','vss')
    dev(f'u{i}_invp','pfet_03v3',4,0.5,'vdd',y,f'u{i}_x','vdd')
    dev(f'u{i}_invn','nfet_03v3',2,0.5,'vss',y,f'u{i}_x','vss')
buf('divA','n3','divA'); comp('divAb','n3','divA_b')
comp('cmdB','n7','cmdB'); buf('cmdBb','n7','cmdB_b')
comp('divB','n10','divB'); buf('divBb','n10','divB_b')
comp('chbrpre','n9','chbrpre'); inv16('chbr','chbrpre','chbr')
buf('chbrbpre','n10','chbrbpre'); inv16('chbrb','chbrbpre','chbr_b')
assert len(DEV)==122, len(DEV)

REG={}
def reg(devname,typ,W,Lg,s,d,g,bulk):
    if devname in REG:
        r=REG[devname]; assert r[0]==typ and r[2]==Lg and r[3:]==(s,d,g,bulk),(devname,r)
        REG[devname]=(typ,r[1]+W,Lg,s,d,g,bulk)
    else: REG[devname]=(typ,W,Lg,s,d,g,bulk)

def _is_dummy(devname,devnets):
    s,d,g=devnets[devname]; return s==d==g
def _positions(Lg,fingers,devnets,taps):
    pitch=Lg+2.0; fxs=[]; orient=[]; island=[]
    def group(i):
        return max(gi for gi,(a,b,tn) in enumerate(taps) if a<=i)
    x=0.0; prev_right=None; prev=None
    for i,(devname,Wf) in enumerate(fingers):
        s,d,g=devnets[devname]
        share=False
        if prev is not None:
            pdev,pW=prev
            share=(Wf==pW and group(i)==group(i-1)
                   and not _is_dummy(devname,devnets)
                   and not _is_dummy(pdev,devnets)
                   and prev_right in (s,d))
        if share:
            left=prev_right; right=d if left==s else s
            x+=pitch
        else:
            if i>0: x+=pitch+1.0
            left,right=s,d
            if i+1<len(fingers) and not _is_dummy(devname,devnets):
                nd=devnets[fingers[i+1][0]]
                if d not in nd[:2] and s in nd[:2]: left,right=d,s
                elif s not in nd[:2] and d in nd[:2]: left,right=s,d
                elif devnets[devname][0]==devnets[devname][1]: left,right=s,d
                else: left,right=d,s
        fxs.append(x); orient.append((left,right))
        island.append(island[-1] if share else (island[-1]+1 if island else 0))
        prev_right=right; prev=(devname,Wf)
    return fxs,orient,island

def finger_row(Lg,pmos,x0,y0,fingers,devnets,taps,level=0):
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
        for devname,Wf in fingers[a:b]:
            s,d,g=devnets[devname]
            reg(devname,'pfet_03v3' if pmos else 'nfet_03v3',Wf,Lg,s,d,g,tn)
    terms={}
    islands={}
    for i,isl in enumerate(island): islands.setdefault(isl,[]).append(i)
    for isl,idxs in islands.items():
        Wf=fingers[idxs[0]][1]
        ix0=fxs[idxs[0]]; ix1=fxs[idxs[-1]]+Lg+2.0
        box('COMP',ix0,y0,ix1-ix0,Wf)
        regions=[(fxs[idxs[0]]+0.5,orient[idxs[0]][0])]
        for k in idxs[:-1]:
            regions.append((fxs[k]+Lg+2.0,orient[k][1]))
        regions.append((fxs[idxs[-1]]+Lg+1.5,orient[idxs[-1]][1]))
        for cx,net in regions:
            cys=[]; cy=y0+1.0
            while cy<y0+Wf-0.4: cys.append(cy); cy+=3.9
            if not cys: cys=[y0+Wf/2]
            for cy in cys: contact(cx,cy)
            if Wf>=3: box('M1',cx-0.25,y0+0.4,0.5,Wf-1.4)
            else: box('M1',cx-0.25,y0+0.15,0.5,0.5 if Wf<1 else (0.7 if Wf<=1 else 1.0))
            ty=y0+max(Wf-1.0,Wf/2)
            terms.setdefault(net,[]).append((cx,ty,f'reg{level}',Wf,Lg))
    for fi,((devname,Wf),fx_) in enumerate(zip(fingers,fxs)):
        box('POLY',fx_+1.0,y0-0.6,Lg,Wf+1.2)
        gcx=fx_+1.0+Lg/2
        contact(gcx,y0+Wf+0.36); contact(gcx,y0-0.36)
        box('M1',fx_+0.8,y0+Wf+0.1,Lg+0.4,0.5)
        box('M1',fx_+0.8,y0-0.6,Lg+0.4,0.5)
    # gate strap merge per contiguous device run: one terminal/device
    fi=0
    while fi<len(fingers):
        devname,Wf=fingers[fi]; fj=fi
        while fj+1<len(fingers) and fingers[fj+1][0]==devname: fj+=1
        if fj>fi:
            box('M1',fxs[fi]+0.8,y0+Wf+0.1,(fxs[fj]+0.8+Lg+0.4)-(fxs[fi]+0.8),0.5)
        g=devnets[devname][2]
        terms.setdefault(g,[]).append((fxs[fi]+1.0+Lg/2,y0+Wf+0.36,f'gate{level}',Wf,Lg))
        fi=fj+1
    for fi,((devname,Wf),fx_) in enumerate(zip(fingers,fxs)):
        if not _is_dummy(devname,devnets): continue
        for lst in terms.values():
            lst[:]=[t_ for t_ in lst if not (abs(t_[0]-(fx_+0.5))<0.01 or
                    abs(t_[0]-(fx_+Lg+1.5))<0.01 or
                    (abs(t_[0]-(fx_+1.0+Lg/2))<0.01 and t_[2].startswith('gate')))]
        box('M1',fx_+0.25,y0+Wf+0.1,Lg+1.5,0.5)
        _dy=y0+max(Wf-1.2,0.2)
        box('M1',fx_+0.25,_dy,0.5,(y0+Wf+0.6)-_dy)
        box('M1',fx_+Lg+1.25,_dy,0.5,(y0+Wf+0.6)-_dy)
        box('M1',fx_+0.83+Lg/2,y0-3.05,0.34,Wf+3.65)
    for gi,(a,b,tn) in enumerate(taps):
        tx=fxs[a]-1.5
        box('M1',tx-0.5,y0-3.05,fxs[a]-(tx-0.5),0.7)
        terms.setdefault(tn,[]).append((tx,y0-2.7,'tap',Wmax,Lg))
    return aw,terms,Wmax

def row_width(Lg,fingers,taps,devnets):
    fxs,_,_=_positions(Lg,fingers,devnets,taps)
    return fxs[-1]+Lg+2.0

# ---- row builder from device list (None = dummy finger) ----
def make_row(Lg,pmos,devlist,tap,dumW=2.0):
    fingers=[]; devnets={'_tap':tap}
    dum=f'DUM_{tap}_{Lg:g}'
    devnets[dum]=(tap,tap,tap)
    for dn in devlist:
        if dn is None:
            fingers.append((dum,dumW))
        else:
            typ,W,Lg2,s,d,g,bulk=DEV[dn]
            assert Lg2==Lg and bulk==tap,(dn,bulk,tap)
            assert typ==('pfet_03v3' if pmos else 'nfet_03v3'),dn
            devnets[dn]=(s,d,g)
            if W>=4 and W%2==0:
                fingers += [(dn,2.0)]*int(W//2)
            else:
                fingers.append((dn,float(W)))
    return (Lg,pmos,fingers,devnets,None)

PITCH=0.8; SPINE_L=72.0; CAP_X=58.0
info={'rows':{},'bands':{}}; pending=[]
def place_strip(name,y,rows):
    """rows: list of (x0,y_offset,rowtuple). Returns strip top y."""
    terms={}; top_off=0
    for li,(x0,yoff,row) in enumerate(rows):
        Lg,pmos,fingers,devnets,taps=row
        if taps is None: taps=[(0,len(fingers),devnets['_tap'])]
        ry=y+yoff
        aw=row_width(Lg,fingers,taps,devnets)
        _,t,Wm=finger_row(Lg,pmos,x0,ry,fingers,devnets,taps,level=li)
        top_off=max(top_off,yoff)
        for n,ts in t.items(): terms.setdefault(n,[]).extend(ts)
        info['rows'].setdefault(name,[]).append(
            dict(L=Lg,fingers=len(fingers),w_um=round(aw,1),x=round(x0,1),y=round(ry,1)))
    ch_y=y+top_off+4.0
    # 134C: reserve exact bus tracks (132 reserved len(terms),
    # over-reserving 3 tracks/unit strip; tracks_used from 132 info)
    NT={'IN':12,'U12':10,'U34':10,'TAP3':8,'U56':10,'U78':10,
        'TAP7':8,'U910':10,'TAP9':9,'TAP10a':8,'TAP10b':9}
    nt=NT[name]
    top=ch_y+nt*PITCH+1.5
    pending.append([name,terms,ch_y,nt])
    info['bands'][name]=dict(y=round(y,1),h_um=round(top-y,1),nets=nt)
    return top

def vp_segs(insts,yoff,xbase):
    """isolated vp-well pfet segments side by side (well gap >=5.4)"""
    rows=[]; x=xbase
    for inst in insts:
        row=make_row(0.5,True,[None,inst+'_p',None],inst+'_vp')
        rows.append((x,yoff,row))
        x+=row_width(0.5,row[2],[(0,len(row[2]),inst+'_vp')],row[3])+5.6
    return rows

y=6.0
# IN strip: diodes, en inverter, cmdA buf/comp
y=place_strip('IN',y,[
 (5.0,0.0,make_row(1.0,False,[None,'bn',None],'vss',dumW=0.92)),
 (8.2,7.5,make_row(0.5,False,[None,'enb_n',None,'bufA_invn',None,'bufA_n','bufA_en',None,None,'compA_n','compA_en',None],'vss')),
 (11.4,15.0,make_row(0.5,True,[None,'enb_p',None,'bufA_invp',None,'bufA_pen',None,None,'compA_pen',None],'vdd')),
 ]+vp_segs(['bufA','compA'],23.6,14.6)+[
 (17.8,32.2,make_row(1.0,True,[None,'bp',None],'vdd',dumW=2.2)),
])
def unit_strip(name,y,i,j):
    return place_strip(name,y,[
     (5.0,0.0,make_row(1.0,False,[None,f'u{i}_nb',None,None,f'u{j}_nb',None],'vss')),
     (8.2,7.5,make_row(0.5,False,[None,f'u{i}_n',None,f'u{i}_invn',None,None,f'u{j}_n',None,f'u{j}_invn',None],'vss')),
     (11.4,15.0,make_row(0.5,True,[None,f'u{i}_p',None,f'u{i}_invp',None,None,f'u{j}_p',None,f'u{j}_invp',None],'vdd')),
     (14.6,22.5,make_row(1.0,True,[None,f'u{i}_pb',None,None,f'u{j}_pb',None],'vdd')),
    ])
def tap_strip(name,y,buf_inst,comp_inst):
    # buf + comp pair (order as given: buf first in rows)
    nrow=[None]
    prow=[None]
    for inst,isbuf in [(buf_inst,True),(comp_inst,False)]:
        if isbuf: nrow+=[inst+'_invn',None]; prow+=[inst+'_invp',None]
        nrow+=[inst+'_n',inst+'_en',None]; prow+=[inst+'_pen',None]
    return place_strip(name,y,[
     (5.0,0.0,make_row(0.5,False,nrow,'vss')),
     (8.2,7.5,make_row(0.5,True,prow,'vdd')),
     ]+vp_segs([buf_inst,comp_inst],16.1,11.4))
y=unit_strip('U12',y,1,2)
y=unit_strip('U34',y,3,4)
y=tap_strip('TAP3',y,'divA','divAb')
y=unit_strip('U56',y,5,6)
y=unit_strip('U78',y,7,8)
y=tap_strip('TAP7',y,'cmdBb','cmdB')
y=unit_strip('U910',y,9,10)
# TAP9: chbrpre comp + chbr inv16
y=place_strip('TAP9',y,[
 (5.0,0.0,make_row(0.5,False,[None,'chbrpre_n','chbrpre_en',None,'chbr_n','chbr_en',None],'vss')),
 (8.2,7.5,make_row(0.5,True,[None,'chbrpre_pen',None],'vdd')),
 ]+vp_segs(['chbrpre','chbr'],16.1,11.4)+[
 (14.6,24.7,make_row(0.5,True,[None,'chbr_pen',None],'v16')),
])
y=tap_strip('TAP10a',y,'divBb','divB')
# TAP10b: chbrbpre buf + chbrb inv16
y=place_strip('TAP10b',y,[
 (5.0,0.0,make_row(0.5,False,[None,'chbrbpre_invn',None,'chbrbpre_n','chbrbpre_en',None,'chbrb_n','chbrb_en',None],'vss')),
 (8.2,7.5,make_row(0.5,True,[None,'chbrbpre_invp',None,'chbrbpre_pen',None],'vdd')),
 ]+vp_segs(['chbrbpre','chbrb'],16.1,11.4)+[
 (14.6,24.7,make_row(0.5,True,[None,'chbrb_pen',None],'v16')),
])
TOPY=y
print('strips',info['bands'],'TOPY',round(TOPY,1))
for nm,rows in info['rows'].items():
    print(nm,'row right edges',[round(r['x']+r['w_um'],1) for r in rows])

# ---- MIM caps east column, bottom plate vss (quiet) ----
cap_list=[]; cap_direct=[]
def mim_cap_direct(name,x,yy,w,h,top_net,bot_net,top_drop_x,bot_drop_x):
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
    tab_x=bot_drop_x+2.5
    box('M4',tab_x-0.6,yy-3.4,1.2,4.0); via('VIA4',tab_x,yy-2.8)
    box('M5',bot_drop_x-0.6,yy-3.4,(tab_x+0.6)-(bot_drop_x-0.6),1.2)
    cap_list.append(dict(name=name,top=top_net,bot=bot_net,w=w,h=h,
                         x=x,y=round(yy,1),pf=round(w*h*0.002,3)))
    cap_direct.append((top_net,top_drop_x,yy-0.9,bot_net,bot_drop_x,yy-3.0))
# (name, top net, w, h, owner strip)
CAPDEF=[('CcmdAb','cmdA_b',7.5,10,'IN')]
for i in range(1,11):
    CAPDEF.append((f'Cx{i}',f'u{i}_x',9,10,f'U{2*((i-1)//2)+1}{2*((i-1)//2)+2}'))
    if i==4: CAPDEF.append(('CdivAb','divA_b',7.5,10,'TAP3'))
    if i==8: CAPDEF.append(('CcmdB','cmdB',7.5,10,'TAP7'))
CAPDEF += [('Cchbrpre','chbrpre',5,5,'TAP9'),('CdivB','divB',7.5,10,'TAP10a')]
assert len(CAPDEF)==15
desired=[]
for nm,tn,w,h,owner in CAPDEF:
    b=info['bands'][owner]; desired.append((b['y']+b['h_um']/2-5,nm,tn,w,h,owner))
desired.sort(key=lambda d:(d[0],CAPDEF.index(next(c for c in CAPDEF if c[0]==d[1]))))
prev=-100
for dy,nm,tn,w,h,owner in desired:
    yy=max(dy,prev+16.0,10.0); prev=yy
    mim_cap_direct(nm,CAP_X,yy,w,h,tn,'vss',CAP_X+1.5,CAP_X+w-1.0)
    cap_list[-1]['owner']=owner
info['caps']=cap_list
print('caps',[(c['name'],c['y']) for c in cap_list])

# ---- routing: east spine, x-interval track sharing ----
PORTS=['m','en','vdd','vss','v16','cmdA','cmdA_b','cmdB','cmdB_b',
       'divA','divA_b','divB','divB_b','chbr','chbr_b','pb','nb']
EXTERNAL=set(PORTS)
NETS=[]
for _,terms,_,_ in pending:
    for n in terms:
        if n not in NETS: NETS.append(n)
strip_count={n:sum(1 for _,t,_,_ in pending if n in t) for n in NETS}
cap_tops={c['top'] for c in cap_list}
LOCAL={n for n in NETS if strip_count[n]==1 and n not in EXTERNAL and n not in cap_tops}
info['local_nets']=sorted(LOCAL)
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
# shielded spine: vdd | pb | vss | nb first four trunks
SHIELD=['vdd','pb','vss','nb']
tracks=[]; trunk_x={}
for n in SHIELD:
    trunk_x[n]=len(tracks); tracks.append([spans[n]])
for n in sorted((n for n in spans if n not in SHIELD),
                key=lambda n:(spans[n][0],NETS.index(n))):
    lo,hi=spans[n]
    for ti in range(len(SHIELD),len(tracks)):
        if all(hi<o[0] or lo>o[1] for o in tracks[ti]):
            tracks[ti].append((lo,hi)); trunk_x[n]=ti; break
    else:
        tracks.append([(lo,hi)]); trunk_x[n]=len(tracks)-1
ntracks=len(tracks)
trunk_cx={n:SPINE_L+0.5+trunk_x[n]*PITCH for n in trunk_x}
info['trunk_cx']={k:round(v,1) for k,v in trunk_cx.items()}
info['spine_tracks']=ntracks; info['nets']=len(NETS)
PRIO={'vdd':0,'pb':1,'vss':2,'nb':3}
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
    for net in sorted(terms,key=lambda n:(PRIO.get(n,4),intervals[n][0],NETS.index(n))):
        lo,hi=intervals[net]
        for ti,ivs in enumerate(track_iv):
            if all(hi+1.0<o[0] or lo-1.0>o[1] for o in ivs):
                ivs.append((lo,hi)); track_of[net]=ti; break
        else:
            track_iv.append([(lo,hi)]); track_of[net]=len(track_iv)-1
    assert len(track_iv)<=nt,(name,len(track_iv),nt)
    info['bands'][name]['tracks_used']=len(track_iv)
    flat=[(net,term) for net,ts in terms.items() for term in ts]
    flat.sort(key=lambda e:e[1][0])
    placed=[]; rects=[]; vias=[]; assign={}
    def dfs(i):
        net,(tx,ty,kind,Wf,Lg)=flat[i]
        by=ch_y+track_of[net]*PITCH
        cand=[]
        reuse=[s2 for n2,s2,_,_ in placed if n2==net and abs(s2-tx)<=1.2]
        if reuse: cand.append(reuse[-1])
        _last=max([s2 for _,s2,_,_ in placed if s2<=tx+0.5],default=tx-1.9)
        cand.append(max(tx-1.2,_last+0.7))
        cand+=[tx-1.2+k*0.1 for k in range(25)]
        cand=list(dict.fromkeys(round(c,3) for c in cand if abs(c-tx)<=1.2))
        for cx in cand:
            vy=ty
            newrects=[(net,min(tx,cx)-0.25,ty-0.25,max(tx,cx)+0.25,ty+0.25)]
            ok=True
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
        print('GREEDYFAIL',name,i,net,round(tx,2),round(ty,2),kind,
              'placed near',[(n,round(s,2)) for n,s,_,_ in placed if abs(s-tx)<3])
        return False
    for i in range(len(flat)):
        assert dfs(i),(name,'no vertical assignment',i,flat[i][0])
    info['bands'][name]['terminals']=len(flat)
    for net,ts in terms.items():
        by=ch_y+track_of[net]*PITCH
        bx0,bx1=intervals[net]
        box('M3',bx0,by-0.22,bx1-bx0,0.44)
        if net not in LOCAL: via('VIA3',trunk_cx[net],by)
    for net,lst in assign.items():
        for tx,ty,kind,Wf,sx,by in lst:
            if sx!=tx: box('M1',min(tx,sx)-0.25,ty-0.25,abs(sx-tx)+0.5,0.5)
            via('VIA1',sx,ty)
            ylo,yhi=min(ty,by),max(ty,by)
            box('M2',sx-0.19,ylo-0.25,0.38,(yhi+0.25)-(ylo-0.25))
            via('VIA2',sx,by)
for ei,(n,(lo,hi)) in enumerate(spans.items()):
    box('M4',trunk_cx[n]-0.22,lo,0.44,hi-lo)
    if n in EXTERNAL:
        ly_=hi-0.5-(ei%5)*2.0
        core.shapes(L['M4LBL']).insert(db.Text(n.upper(),db.Trans(
            db.Vector(round(trunk_cx[n]*1000),round(ly_*1000)))))
for top_net,tdx,ty_,bot_net,bdx,by_ in cap_direct:
    box('M5',tdx-0.6,ty_-0.6,trunk_cx[top_net]+0.6-(tdx-0.6),1.2)
    via('VIA4',trunk_cx[top_net],ty_)
    box('M5',bdx-0.6,by_-0.6,trunk_cx[bot_net]+0.6-(bdx-0.6),1.2)
    via('VIA4',trunk_cx[bot_net],by_)
# guard ring (vss), shielded digital-edge placement note in REPORT
gx0,gy0=0.0,2.0
gx1=SPINE_L+ntracks*PITCH+4.5; gy1=TOPY+2.0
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

# verify REG == schematic DEV (dummies excluded)
for dn,(typ,W,Lg,s,d,g,bulk) in DEV.items():
    r=REG[dn]
    assert r==(typ,float(W),Lg,s,d,g,bulk),(dn,r,(typ,W,Lg,s,d,g,bulk))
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
ly.write(str(M/'clk134.gds'))
lines=['* Mission134C CLK134 augmented as-laid (dummies incl), 5LM',
 '.subckt CLK134 '+' '.join(PORTS)]
dumagg={}
for devname,(typ,W,Lg,s,d,g,bulk) in sorted(REG.items()):
    if s==d==g==bulk:
        dumagg[(typ,Lg,s)]=dumagg.get((typ,Lg,s),0)+W; continue
    lines.append(f'M{devname} {d} {g} {s} {bulk} {typ} w={W:g}u l={Lg:g}u')
for (typ,Lg,net),W in sorted(dumagg.items()):
    lines.append(f'MDUM_{typ}_{Lg:g}_{net} {net} {net} {net} {net} {typ} w={W:g}u l={Lg:g}u')
for c in cap_list:
    lines.append(f"C{c['name']} {c['bot']} {c['top']} cap_mim_2f0fF W={c['w']:g}u L={c['h']:g}u")
lines.append('.ends CLK134')
(M/'clk134_augmented.spice').write_text('\n'.join(lines)+'\n')
info['devices']=len(DEV); info['ports']=PORTS
info['strip_order']=[p[0] for p in pending]
(M/'info134.json').write_text(json.dumps(info,indent=1))
print(json.dumps({k:info[k] for k in ('w_um','h_um','area_um2','spine_tracks','nets','devices')},indent=1))
print('local',info['local_nets'])
