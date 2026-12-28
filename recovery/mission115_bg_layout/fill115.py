"""Dummy fill for density DRC (Mission034 recipe). Block-level only."""
import json, pathlib, klayout.db as db
M=pathlib.Path(__file__).parent
ly=db.Layout(); ly.dbu=0.001; ly.read(str(M/'bg115_core.gds'))
top=ly.cell('BG115_CORE')
L={n:ly.layer(*v) for n,v in dict(COMP=(22,0),NWELL=(21,0),POLY=(30,0),
 M1=(34,0),M2=(36,0),M3=(42,0),M4=(46,0),DCOMP=(22,4),DPOLY=(30,4),
 RESMK=(110,5),DM1=(34,4),DM2=(36,4),DM3=(42,4),DM4=(46,4),DM5=(81,4),DMT=(53,4)).items()}
def box(layer,x,y,w,h):
    top.shapes(L[layer]).insert(db.Box(round(x*1000),round(y*1000),
                                       round((x+w)*1000),round((y+h)*1000)))
def region(layer):
    r=db.Region(); r.insert(top.begin_shapes_rec(L[layer])); return r.merged()
bb=top.bbox(); area=(bb.width()/1000)*(bb.height()/1000)
X0,Y0=bb.left/1000+0.5,bb.bottom/1000+0.5
X1,Y1=bb.right/1000-0.5,bb.top/1000-0.5
def tiles(layer,tile,pitch,keepouts,keep_pct=100):
    kos=[region(l).sized(int(e*1000)) for l,e in keepouts]
    placed=[]; yy=Y0; cand=0
    while yy+tile<=Y1:
        xx=X0
        while xx+tile<=X1:
            tr=db.Region(db.Box(round(xx*1000),round(yy*1000),
                                round((xx+tile)*1000),round((yy+tile)*1000)))
            if all((tr&ko).is_empty() for ko in kos):
                cand+=1
                if (cand*keep_pct)//100>((cand-1)*keep_pct)//100:
                    box(layer,xx,yy,tile,tile); placed.append((xx,yy))
            xx+=pitch
        yy+=pitch
    return placed
kos_c=[region('COMP').sized(3500),region('POLY').sized(1500),region('NWELL').sized(1300)]
kos_p=[region('COMP').sized(3200),region('POLY').sized(5000),region('NWELL').sized(1000),region('RESMK').sized(19700)]
def rect(x,y,w): return db.Region(db.Box(round(x*1000),round(y*1000),round((x+w)*1000),round((y+w)*1000)))
comp_tiles=[]; npoly=0; yy=Y0
while yy+6.0<=Y1:
    xx=X0
    while xx+6.0<=X1:
        if all((rect(xx+1,yy+1,4)&ko).is_empty() for ko in kos_c):
            box('DCOMP',xx+1,yy+1,4,4); comp_tiles.append((xx,yy))
            if len(comp_tiles)%4==0 and all((rect(xx,yy,6)&ko).is_empty() for ko in kos_p):
                box('DPOLY',xx,yy,6,6); npoly+=1
        xx+=7.9
    yy+=7.9
info={'comp_tiles':len(comp_tiles),'poly_tiles':npoly}
for dl,cl,tile,pitch,keep in [('DM1','M1',3.5,4.5,100),('DM2','M2',4,5,100),
                              ('DM3','M3',5,6,80),('DM4','M4',5,6,58)]:
    info[dl]=len(tiles(dl,tile,pitch,[(cl,2.0)],keep))
for dl in ('DM5','DMT'): info[dl]=len(tiles(dl,4,6.5,[]))
cov={}
for nm,layers in dict(COMP=['COMP','DCOMP'],POLY=['POLY','DPOLY'],M1=['M1','DM1'],
    M2=['M2','DM2'],M3=['M3','DM3'],M4=['M4','DM4'],M5=['DM5'],MT=['DMT']).items():
    cov[nm]=round(100*sum(region(l).area() for l in layers)/1e6/area,2)
info['cov_pct']=cov
ly.write(str(M/'bg115_fill.gds'))
(M/'info_fill.json').write_text(json.dumps(info,indent=1)); print(info)
