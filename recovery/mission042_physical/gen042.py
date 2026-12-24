"""Mission042: GF180 OTA I_merge_GH core layout, gen041 patterns verbatim.
I sizes Wunit10: tail24/L1 in8+8/L2 fold8+8/L6 ncasc6+6/L3 pmir6+6/L2 pcas8+8/L2.
034 finger geometry verbatim (pitch L+2.6, tap strip, exact 220nm contacts, LV=03v3,
no dualgate), ABBA, end dummy fingers, PCASC split nwell (bulk nb/no).
Changes vs 041: I finger counts/L; PCASC 1 row (was 2), FOLD 2 rows; 7 rows total;
row pitch 19um (034:24) PMOS rows north / NMOS south (F3 zoning); trunks east,
trunk length only min..max bus of its net (034: to global top).
Chop/trim/bias/cap NOT laid out: g1/g2 nd1a/2a nd1b/2b nd1c/2c pb_* nb_cascn = pins.
NCASC bulk=vss in layout (I schematic bulk=nd1c/nd2c) - retained discrepancy.
Variants core_lv / fill_lv (034 dummy-fill scheme). Integer nm, 5nm grid asserted.
"""
import argparse, json, pathlib
import klayout.db as db
M = pathlib.Path(__file__).parent
ap = argparse.ArgumentParser(); ap.add_argument('--variant', default='core_lv',
                                               choices=['core_lv', 'fill_lv'])
ap.add_argument('--pitch', type=float, default=19.0)
A = ap.parse_args(); V = A.variant; PITCH = A.pitch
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
# rows north->south assigned y ascending south->north below; list south first
ROWS=[
 ('NCASC_AB',14,3,False,['DUM']+abba(12)+['DUM'],
  {'A':('nd1c','na','nb_cascn'),'B':('nd2c','out','nb_cascn'),'DUM':('vss','vss','vss')},[(-1.5,'vss')],None),
 ('FOLD1_AB',10,6,False,['DUM']+abba(8)+['DUM'],
  {'A':('vss','nd1b','pb_fold'),'B':('vss','nd2b','pb_fold'),'DUM':('vss','vss','vss')},[(-1.5,'vss')],None),
 ('FOLD2_AB',10,6,False,['DUM']+abba(8)+['DUM'],
  {'A':('vss','nd1b','pb_fold'),'B':('vss','nd2b','pb_fold'),'DUM':('vss','vss','vss')},[(-1.5,'vss')],None),
 ('INP_ABBA',18,2,True,['DUM']+abba(16)+['DUM'],
  {'A':('nt','nd1a','g1'),'B':('nt','nd2a','g2'),'DUM':('nt','nt','nt')},[(-1.5,'nt')],None),
 ('TAIL',26,1,True,['DUM']+['A']*24+['DUM'],
  {'A':('vdd','nt','pb_tail'),'DUM':('vdd','vdd','vdd')},[(-1.5,'vdd')],None),
 ('PMIR_AB',14,2,True,['DUM']+abba(12)+['DUM'],
  {'A':('vdd','nb','nb'),'B':('vdd','no','nb'),'DUM':('vdd','vdd','vdd')},[(-1.5,'vdd')],None),
 ('PCASC_AB',18,2,True,['DUM']+['A']*8+['B']*8+['DUM'],
  {'A':('nb','na','na'),'B':('no','out','na')},[(-1.5,'nb'),('BHALF','no')],9),
]
NETS=['vdd','vss','out','na','nb','no','nt','g1','g2','nd1a','nd2a','nd1b','nd2b',
      'nd1c','nd2c','pb_fold','nb_cascn','pb_tail']
# trunk x east of widest array (TAIL aw=25*3.6+3=93.0; 041 gap 5.2 kept)
trunk_x,x={},98.2
for n in NETS:
    w=1.8 if n in ('vdd','vss') else 0.6
    trunk_x[n]=(x+w/2,w); x+=w+0.9
top=ly.create_cell('OTA_I_CORE042')
info={'variant':V,'pitch':PITCH,'rows':{},'trunk_x':{k:v[0] for k,v in trunk_x.items()}}
pex={n:{'M2':[0.0,0.0],'M3':[0.0,0.0],'M4':[0.0,0.0],'vias':0} for n in NETS}
bus_ys={n:[] for n in NETS}
for ri,(name,nf,Lg,pmos,assign,devnets,taps,split) in enumerate(ROWS):
    y0=5.0+ri*PITCH
    assert len(assign)==nf
    c,aw,fxs=finger_array(name,nf,Lg,pmos,split_at=split)
    top.insert(db.CellInstArray(c.cell_index(),db.Trans(db.Vector(0,round(y0*1000)))))
    terms={}
    for i,(fx,dev) in enumerate(zip(fxs,assign)):
        if split and dev=='DUM':
            s=d=g=('nb' if i==0 else 'no')
        else: s,d,g=devnets[dev]
        terms.setdefault(s,[]).append((fx+0.5,'S'))
        terms.setdefault(d,[]).append((fx+Lg+1.5,'D'))
        terms.setdefault(g,[]).append((fx+1.0+Lg/2,'G'))
    for tx,tnet in taps:
        if tx=='BHALF': tx=fxs[split]-3.4  # stub west of B-half tap strap start fxs[split]
        terms.setdefault(tnet,[]).append((tx,'T'))
        if tx<0: box(top,'M1',tx-0.5,y0-3.05,0.5-tx,0.7)
        else: box(top,'M1',tx-0.5,y0-3.05,fxs[split]-(tx-0.5),0.7)
    nets_row=sorted(terms.keys(),key=lambda n:NETS.index(n))
    for ti,net in enumerate(nets_row):
        by=y0+12.5+ti*1.3; bus_ys[net].append(by)
        xs=[t[0] for t in terms[net]]
        bx0=min(min(xs)-0.5,trunk_x[net][0]-0.3); bx1=max(max(xs)+0.5,trunk_x[net][0]+0.3)
        box(top,'M3',bx0,by-0.3,bx1-bx0,0.6)
        pex[net]['M3'][0]+=bx1-bx0; pex[net]['M3'][1]+=(bx1-bx0)*0.6
        via(top,'VIA3',trunk_x[net][0],by); pex[net]['vias']+=1
        for tx,kind in terms[net]:
            if kind in 'SD': vy,stub_y0=y0+8.8,y0+8.55
            elif kind=='G': vy,stub_y0=y0+10.35,y0+10.1
            else: vy,stub_y0=y0-2.7,y0-2.95
            via(top,'VIA1',tx,vy)
            box(top,'M2',tx-0.25,stub_y0,0.5,by+0.25-stub_y0)
            via(top,'VIA2',tx,by); pex[net]['vias']+=2
            ln=by+0.25-stub_y0; pex[net]['M2'][0]+=ln; pex[net]['M2'][1]+=ln*0.5
    info['rows'][name]=dict(fingers=nf,L=Lg,pmos=pmos,w_um=round(aw,1),y=y0,
                            nets=nets_row,assign=''.join(a[0] for a in assign))
for n in NETS:
    cx,w=trunk_x[n]; ylo,yhi=min(bus_ys[n])-0.5,max(bus_ys[n])+0.5
    box(top,'M4',cx-w/2,ylo,w,yhi-ylo)
    pex[n]['M4'][0]+=yhi-ylo; pex[n]['M4'][1]+=(yhi-ylo)*w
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
if V.startswith('fill'):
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
                if len(comp_tiles)%7==0 and all((rect(xx,yy,6)&ko).is_empty() for ko in kos_p):
                    box(top,'DPOLY',xx,yy,6,6); npoly+=1
            xx+=7.9
        yy+=7.9
    info['fill']=dict(comp_tiles=len(comp_tiles),poly_tiles=npoly)
    for dl,cl,tile,pitch,keep in [('DM1','M1',6,7,100),('DM2','M2',4,5,100),('DM3','M3',5,6,100),('DM4','M4',5,6,58)]:
        info['fill'][dl]=len(tiles(dl,tile,pitch,[(cl,2.0)],keep,dx=2.0 if dl=='DM1' else 0,dy=1.0 if dl=='DM1' else 0))  # DM1 6x6 tile pitch7 offset search; ko2.0=DM1.3 rule, M1 cov ~31.0%
    for dl in ['DM5','DMT']: info['fill'][dl]=len(tiles(dl,4,6.5,[]))
info['coverage']=coverage()
info['pex_geom']={n:dict(M2_len=round(pex[n]['M2'][0],1),M2_area=round(pex[n]['M2'][1],1),
    M3_len=round(pex[n]['M3'][0],1),M3_area=round(pex[n]['M3'][1],1),
    M4_len=round(pex[n]['M4'][0],1),M4_area=round(pex[n]['M4'][1],1),vias=pex[n]['vias']) for n in NETS}
out=M/f'ota042_{V}.gds'; ly.write(str(out))
(M/f'info_{V}.json').write_text(json.dumps(info,indent=1))
print(out); print(json.dumps(info['coverage'])); print(json.dumps(info.get('fill',{})))
