"""Mission043: segmented OTA I_merge_GH core layout attempt in F3 width 154.
12 segments (2/cluster, ABBA halves; PCASC A/B separate arrays by bulk),
5 shelves pitch19, dual-layer M4/M5 east trunk street (9+9 nets, 13.5um),
aux/CAP halves as keepout markers (layer 200/0, NOT devices) in spare
shelf space + one aux shelf h26. Finger geometry gen042 verbatim except
NWELL enclosure 2.0->1.0um/side (DF.4e_LV >=0.93 per 042; DRC-checked here)
so PMOS footprint = aw+2. NCASC bulk=vss (substrate) as laid out 042.
Variants: core_seg (no aux markers), aux_seg (markers+bbox incl aux),
fill_seg (034 dummy-fill scheme on core_seg bbox).
Chop/trim/bias/CAP NOT laid out as devices: pins + marker keepouts only.
"""
import argparse, json, pathlib
import klayout.db as db
M = pathlib.Path(__file__).parent
ap = argparse.ArgumentParser(); ap.add_argument('--variant', default='core_seg',
    choices=['core_seg','aux_seg','fill_seg'])
ap.add_argument('--pitch', type=float, default=19.0)
A = ap.parse_args(); V = A.variant; PITCH = A.pitch
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), VIA4=(41,0), M5=(81,0), MT=(53,0),
    M4LBL=(46,10), M5LBL=(81,10), AUXMK=(200,0),
    DCOMP=(22,4), DPOLY=(30,4), DM1=(34,4), DM2=(36,4), DM3=(42,4),
    DM4=(46,4), DM5=(81,4), DMT=(53,4)).items()}
def box(c, layer, x, y, w, h):
    for v in (x,y,w,h): assert abs(v*200-round(v*200))<1e-6, f'off grid {v}'
    assert w>0 and h>0
    c.shapes(L[layer]).insert(db.Box(round(x*1000),round(y*1000),
                                      round((x+w)*1000),round((y+h)*1000)))
def contact(c,cx,cy): box(c,'CONT',cx-0.11,cy-0.11,0.22,0.22)
def via(c,layer,cx,cy): box(c,layer,cx-0.13,cy-0.13,0.26,0.26)

def finger_array(name,nf,Lg,pmos):
    c=ly.create_cell(name); pitch=Lg+2.6; W=10.0
    fxs=[i*pitch for i in range(nf)]; aw=fxs[-1]+Lg+2.0
    x0,x1=0.0,aw
    if pmos:
        box(c,'NWELL',x0-1.0,-4.2,(x1-x0)+2.0,16.2)   # enc 1.0 (042: 2.0)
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
# segment: name, nf incl 2 dum, L, pmos, assign, devnets, tap net
SEG = {
 'NCASC1':(8,3,False,['DUM']+abba(6)+['DUM'],
   {'A':('nd1c','na','nb_cascn'),'B':('nd2c','out','nb_cascn'),'DUM':('vss','vss','vss')},'vss'),
 'NCASC2':(8,3,False,['DUM']+abba(6)+['DUM'],
   {'A':('nd1c','na','nb_cascn'),'B':('nd2c','out','nb_cascn'),'DUM':('vss','vss','vss')},'vss'),
 'PMIR1':(8,2,True,['DUM']+abba(6)+['DUM'],
   {'A':('vdd','nb','nb'),'B':('vdd','no','nb'),'DUM':('vdd','vdd','vdd')},'vdd'),
 'PMIR2':(8,2,True,['DUM']+abba(6)+['DUM'],
   {'A':('vdd','nb','nb'),'B':('vdd','no','nb'),'DUM':('vdd','vdd','vdd')},'vdd'),
 'FOLD1':(10,6,False,['DUM']+abba(8)+['DUM'],
   {'A':('vss','nd1b','pb_fold'),'B':('vss','nd2b','pb_fold'),'DUM':('vss','vss','vss')},'vss'),
 'FOLD2':(10,6,False,['DUM']+abba(8)+['DUM'],
   {'A':('vss','nd1b','pb_fold'),'B':('vss','nd2b','pb_fold'),'DUM':('vss','vss','vss')},'vss'),
 'INP1':(10,2,True,['DUM']+abba(8)+['DUM'],
   {'A':('nt','nd1a','g1'),'B':('nt','nd2a','g2'),'DUM':('nt','nt','nt')},'nt'),
 'INP2':(10,2,True,['DUM']+abba(8)+['DUM'],
   {'A':('nt','nd1a','g1'),'B':('nt','nd2a','g2'),'DUM':('nt','nt','nt')},'nt'),
 'PCASC_A':(10,2,True,['DUM']+['A']*8+['DUM'],
   {'A':('nb','na','na'),'DUM':('nb','nb','nb')},'nb'),
 'PCASC_B':(10,2,True,['DUM']+['B']*8+['DUM'],
   {'B':('no','out','na'),'DUM':('no','no','no')},'no'),
 'TAIL1':(14,1,True,['DUM']+['A']*12+['DUM'],
   {'A':('vdd','nt','pb_tail'),'DUM':('vdd','vdd','vdd')},'vdd'),
 'TAIL2':(14,1,True,['DUM']+['A']*12+['DUM'],
   {'A':('vdd','nt','pb_tail'),'DUM':('vdd','vdd','vdd')},'vdd'),
}
SHELVES = [['NCASC1','NCASC2','PMIR1'],['FOLD1','INP1'],['FOLD2','PCASC_A'],
           ['TAIL1','TAIL2'],['INP2','PMIR2','PCASC_B']]  # v3: PCASC_B was omitted (11 segs)
NETS=['vdd','vss','out','na','nb','no','nt','g1','g2','nd1a','nd2a','nd1b','nd2b',
      'nd1c','nd2c','pb_fold','nb_cascn','pb_tail']
# dual-layer trunk street east: 9 x positions pitch1.5, M4 nets even idx, M5 odd
# 18 positions pitch0.9 alternating M4/M5 (min w/sp 0.28, trunk/pad w0.6,
# gap 0.3). v1 paired M4+M5 same x: M4 pads shorted paired trunk (LVS
# mega-net; logs/lvs_v1short.log, extracted_v1short.cir retained).
STREET_X0 = 137.8
trunk_x, trunk_layer = {}, {}
for i,n in enumerate(NETS):
    trunk_x[n] = STREET_X0 + i*0.9 + 0.3
    trunk_layer[n] = 'M4' if i%2==0 else 'M5'
top=ly.create_cell('OTA_I_SEG043')
info={'variant':V,'pitch':PITCH,'shelves':SHELVES,'segments':{},
      'trunk_x':trunk_x,'trunk_layer':trunk_layer,'street_x0':STREET_X0}
pex={n:{'M2':[0.0,0.0],'M3':[0.0,0.0],'M4':[0.0,0.0],'M5':[0.0,0.0],'vias':0} for n in NETS}
bus_ys={n:[] for n in NETS}
SX=1.5; X0=1.0
for si,shelf in enumerate(SHELVES):
    y0=5.0+si*PITCH; x=X0
    # per-shelf GLOBAL bus slots by net (v2 bug: per-segment ti slots collided
    # across segments in a shelf -> M3 bus shorts; extracted_v2busshort.cir).
    # Bus w0.44 pitch0.75 (M3 min w/sp 0.28), max 9 nets/shelf -> span 6.0.
    shelf_nets=sorted({n for nm in shelf for d in SEG[nm][4].values() for n in d}
                      | {SEG[nm][5] for nm in shelf}, key=lambda n:NETS.index(n))
    slot={n:i for i,n in enumerate(shelf_nets)}
    for name in shelf:
        nf,Lg,pmos,assign,devnets,tap = SEG[name]
        assert len(assign)==nf
        c,aw,fxs=finger_array(name,nf,Lg,pmos)
        # footprint x-1..aw+1; place footprint left edge at x
        ox=x+1.0
        top.insert(db.CellInstArray(c.cell_index(),
                   db.Trans(db.Vector(round(ox*1000),round(y0*1000)))))
        terms={}
        for fx,dev in zip(fxs,assign):
            s,d,g=devnets[dev]
            terms.setdefault(s,[]).append((ox+fx+0.5,'S'))
            terms.setdefault(d,[]).append((ox+fx+Lg+1.5,'D'))
            terms.setdefault(g,[]).append((ox+fx+1.0+Lg/2,'G'))
        terms.setdefault(tap,[]).append((ox-1.5,'T'))
        box(top,'M1',ox-2.0,y0-3.05,2.0,0.7)
        nets_row=sorted(terms.keys(),key=lambda n:NETS.index(n))
        for ti,net in enumerate(nets_row):
            by=y0+12.6+slot[net]*0.75; bus_ys[net].append(by)
            xs=[t[0] for t in terms[net]]
            bx0=min(min(xs)-0.5,trunk_x[net]-0.3); bx1=max(max(xs)+0.5,trunk_x[net]+0.3)
            box(top,'M3',bx0,by-0.22,bx1-bx0,0.44)
            pex[net]['M3'][0]+=bx1-bx0; pex[net]['M3'][1]+=(bx1-bx0)*0.44
            via(top,'VIA3',trunk_x[net],by); pex[net]['vias']+=1
            box(top,'M4',trunk_x[net]-0.3,by-0.45,0.6,0.9)  # landing pad
            if trunk_layer[net]=='M5':
                via(top,'VIA4',trunk_x[net],by); pex[net]['vias']+=1
            for tx,kind in terms[net]:
                if kind in 'SD': vy,stub_y0=y0+8.8,y0+8.55
                elif kind=='G': vy,stub_y0=y0+10.35,y0+10.1
                else: vy,stub_y0=y0-2.7,y0-2.95
                via(top,'VIA1',tx,vy)
                box(top,'M2',tx-0.25,stub_y0,0.5,by+0.22-stub_y0)
                via(top,'VIA2',tx,by); pex[net]['vias']+=2
                ln=by+0.22-stub_y0; pex[net]['M2'][0]+=ln; pex[net]['M2'][1]+=ln*0.5
        info['segments'][name]=dict(fingers=nf,L=Lg,pmos=pmos,aw=round(aw,1),
            footprint_w=round(aw+2,1),x_footprint=round(x,1),y=y0,nets=nets_row,
            assign=''.join(a[0] for a in assign))
        x += (aw+2)+SX
    info.setdefault('shelf_widths',[]).append(round(x-SX-X0,1))
for n in NETS:
    cx=trunk_x[n]; ylo,yhi=min(bus_ys[n])-0.5,max(bus_ys[n])+0.5
    w=1.8 if n in ('vdd','vss') else 0.6
    # vdd/vss wider trunk would collide at pitch1.5: keep 0.6, note EM limit
    w=0.6
    box(top,trunk_layer[n],cx-w/2,ylo,w,yhi-ylo)
    pex[n][trunk_layer[n]][0]+=yhi-ylo; pex[n][trunk_layer[n]][1]+=(yhi-ylo)*w
    top.shapes(L[trunk_layer[n]+'LBL']).insert(db.Text(n.upper(),db.Trans(
        db.Vector(round(cx*1000),round((yhi-0.5)*1000)))))
if V=='aux_seg':
    # aux halves in spare shelf space + aux shelf; markers only
    aux=[('CHOPa',20,17,107.0,5+3*PITCH-3.6)]  # shelf3 spare 31.4 wide
    yaux=5+5*PITCH-3.6; x=X0
    for nm,w,h in [('CAPa',24,26),('CAPb',24,26),('CHOPb',20,17),('TRIMa',17,17),
                   ('TRIMb',17,17),('BIASa',15,17),('BIASb',15,17)]:
        aux.append((nm,w,h,x,yaux)); x+=w+SX
    for nm,w,h,ax,ay in aux:
        box(top,'AUXMK',ax,ay,w,h)
        top.shapes(L['AUXMK']).insert(db.Text(nm,db.Trans(
            db.Vector(round(ax*1000),round(ay*1000)))))
    info['aux_markers']=[dict(name=n,w=w,h=h,x=ax,y=ay) for n,w,h,ax,ay in aux]
def region_of(layer):
    r=db.Region(); r.insert(top.begin_shapes_rec(L[layer])); return r.merged()
def coverage():
    bb=top.bbox(); area=(bb.width()/1000)*(bb.height()/1000); cov={}
    for nm,layers in dict(COMP=['COMP','DCOMP'],POLY=['POLY','DPOLY'],M1=['M1','DM1'],
        M2=['M2','DM2'],M3=['M3','DM3'],M4=['M4','DM4'],M5=['M5','DM5'],MT=['DMT']).items():
        a=sum(region_of(l).area() for l in layers)/1e6; cov[nm]=round(100*a/area,2)
    return dict(bbox_um=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000],
                w_um=bb.width()/1000,h_um=bb.height()/1000,area_um2=round(area),cov_pct=cov)
def windows(win):
    bb=top.bbox(); out={}
    for nm,layer in [('COMP','COMP'),('POLY','POLY')]:
        r=region_of(layer); best=0.0; bestxy=None
        yy=bb.bottom/1000
        while yy+win<=bb.top/1000+1e-9:
            xx=bb.left/1000
            while xx+win<=bb.right/1000+1e-9:
                clip=db.Region(db.Box(round(xx*1000),round(yy*1000),
                                      round((xx+win)*1000),round((yy+win)*1000)))
                cov=100*(r&clip).area()/1e6/(win*win)
                if cov>best: best,bestxy=cov,(round(xx,1),round(yy,1))
                xx+=5.0
            yy+=5.0
        out[nm]=dict(max_pct=round(best,1),at=bestxy)
    return out
if V.startswith('fill'):
    bb=top.bbox(); X0f,Y0f,X1f,Y1f=bb.left/1000+0.5,bb.bottom/1000+0.5,bb.right/1000-0.5,bb.top/1000-0.5
    def tiles(layer,tile,pitch,keepouts,keep_pct=100,dx=0.0,dy=0.0):
        kos=[region_of(l).sized(int(e*1000)) for l,e in keepouts]
        placed,yy=[],Y0f+dy-pitch; tiles.cand=0
        while yy+tile<=Y1f:
            xx=X0f+dx-pitch
            while xx+tile<=X1f:
                tr=db.Region(db.Box(round(xx*1000),round(yy*1000),round((xx+tile)*1000),round((yy+tile)*1000))) if xx>=X0f and yy>=Y0f else None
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
    comp_tiles,npoly,yy=[],0,Y0f
    while yy+6.0<=Y1f:
        xx=X0f
        while xx+6.0<=X1f:
            if all((rect(xx+1,yy+1,4)&ko).is_empty() for ko in kos_c):
                box(top,'DCOMP',xx+1,yy+1,4,4); comp_tiles.append((xx,yy))
                if len(comp_tiles)%7==0 and all((rect(xx,yy,6)&ko).is_empty() for ko in kos_p):
                    box(top,'DPOLY',xx,yy,6,6); npoly+=1
            xx+=7.9
        yy+=7.9
    info['fill']=dict(comp_tiles=len(comp_tiles),poly_tiles=npoly)
    # DM1/DM2: region-difference fill (no dummy max width in deck; DM.3=2um
    # keepout by construction, opening 0.5 removes slivers; DRC judges DM.2b)
    for dl,cl,shrink in [('DM1','M1',1000),('DM2','M2',2600)]:
        clip=db.Region(db.Box(round(X0f*1000),round(Y0f*1000),round(X1f*1000),round(Y1f*1000)))
        dm=(clip-region_of(cl).sized(2000)).sized(-shrink).sized(500).merged()
        n=0
        for poly in dm.each():
            top.shapes(L[dl]).insert(poly); n+=1
        info['fill'][dl]=n
    for dl,cl,tile,pitch,keep in [('DM3','M3',4,5,100),('DM4','M4',5,6,58)]:
        info['fill'][dl]=len(tiles(dl,tile,pitch,[(cl,2.0)],keep))
    info['fill']['DM5']=len(tiles('DM5',4,6.5,[('M5',2.0)]))  # M5 trunks drawn in 043
    info['fill']['DMT']=len(tiles('DMT',4,6.5,[]))
info['coverage']=coverage()
info['window30']=windows(30); info['window50']=windows(50)
info['pex_geom']={n:dict(**{f'{l}_len':round(pex[n][l][0],1) for l in ('M2','M3','M4','M5')},
    **{f'{l}_area':round(pex[n][l][1],1) for l in ('M2','M3','M4','M5')},
    vias=pex[n]['vias']) for n in NETS}
out=M/f'ota043_{V}.gds'; ly.write(str(out))
(M/f'info_{V}.json').write_text(json.dumps(info,indent=1))
print(out); print(json.dumps(info['coverage'])); print('shelf_widths',info['shelf_widths'])
print('win30',info['window30'],'win50',info['window50']); print(json.dumps(info.get('fill',{})))
