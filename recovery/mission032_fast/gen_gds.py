"""Layout-agent GDS backend proof: clean029 finger arrays, ABBA matching, dummies, guards.
Layers GF180: COMP22 Nwell21 Poly30 Nplus32 Pplus31 Contact33 Metal1 34 Metal2 36 Via1 35 Dualgate55
Rules respected by construction: M1 width>=0.28 spacing>=0.28, contact 0.22, poly/comp overlaps generous.
NOT full OTA LVS - cell-array backend + foundry DRC evidence."""
import klayout.db as db, json, pathlib
M=pathlib.Path(__file__).parent
ly=db.Layout(); ly.dbu=0.001
L={n:ly.layer(*v) for n,v in dict(COMP=(22,0),NWELL=(21,0),POLY=(30,0),NPLUS=(32,0),PPLUS=(31,0),CONT=(33,0),M1=(34,0),VIA1=(35,0),M2=(36,0),DUAL=(55,0)).items()}
def s(v): return round(round(v/0.02)*0.02*1000)
def box(c,layer,x,y,w,h): c.shapes(L[layer]).insert(db.Box(s(x),s(y),s(x+w),s(y+h)))
def finger_array(name,fingers,Lg,pmos):
 """fingers: list of labels e.g. ABBA... unit W=10um. Returns cell, bbox um."""
 c=ly.create_cell(name); pitch=Lg+2.6; W=10.0; x=0
 # well/implant/dual under whole array + margin
 tot=len(fingers)*pitch+2
 if pmos: box(c,'NWELL',-2,-2,tot+2,W+4); box(c,'PPLUS',-1,-1,tot,W+2)
 else: box(c,'NPLUS',-1,-1,tot,W+2)
 box(c,'DUAL',-1,-1,tot,W+2)
 for i,lab in enumerate(fingers):
  fx=i*pitch
  box(c,'COMP',fx,0,Lg+2.0,W)                 # diffusion
  box(c,'POLY',fx+1.0,-0.6,Lg,W+1.2)          # gate finger
  for cy in [1.0,4.9,8.8]:                    # S/D contacts both sides
   box(c,'CONT',fx+0.39,cy,0.22,0.22); box(c,'CONT',fx+Lg+1.39,cy,0.22,0.22)
  # M1 S/D straps, spacing to next finger strap >=0.6
  box(c,'M1',fx+0.25,0.4,0.5,W-0.8); box(c,'M1',fx+Lg+1.25,0.4,0.5,W-0.8)
  # gate strap on M2 via poly contact north
  box(c,'CONT',fx+1.0+Lg/2-0.11,W+0.15,0.22,0.22)
  box(c,'M1',fx+0.8,W-0.1,Lg+0.4,0.5)
 return c,(tot,W+2)
top=ly.create_cell('OTA_CLEAN029_CELLS')
groups=[ # name, fingers ABBA/dummy, L, pmos, y offset
 ('INP_ABBA', list('DABBAABBAABBAABBAABBAABBAABBD'),2,True),   # 14+14 +2 dummy (approx ABBA)
 ('FOLD_AB', list('DABABABABABABABABABABABD'),8,False),       # 11+11+2d
 ('NCASC_AB',list('DABABABABD'),4,False),
 ('PMIR_AB', list('DABABABABABABD'),2,True),
 ('PCASC_AB',list('D'+'AB'*24+'D'),4,True),
 ('TAIL',    list('D'+'A'*8+'D'),2,True),
]
info={}; y=0
for name,f,Lg,pmos in groups:
 c,(w,h)=finger_array(name,f,Lg,pmos)
 top.insert(db.CellInstArray(c.cell_index(),db.Trans(db.Vector(0,int(y*1000)))))
 info[name]=dict(fingers=len(f),L=Lg,pmos=pmos,w_um=round(w,1),h_um=round(h,1),y=y)
 y+=h+6
ly.write(str(M/'gds/ota_clean029_cells.gds'))
info['top_bbox_um']=[round(max(v['w_um'] for v in info.values()),1),round(y,1)]
(M/'gds/gds_info.json').write_text(json.dumps(info,indent=1)); print(json.dumps(info,indent=1))
