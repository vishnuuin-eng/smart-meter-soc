#!/usr/bin/env python3
"""Mission037B final variants: hand-built symmetric bands (see floorplan037.py header).
Aux split into mirrored halves: BIAS 2x15x17, TRIM 2x17x17, CHOP 2x20x17, CAP 48x26 centred.
Matched pairs mirrored about common axis; INP/FOLD ABBA segment order where split x4.
"""
import json, os, shutil
from floorplan037 import segw, metrics, ORDER

def S(block,label,w,h=17.0,nf=None,pmos=None):
    return dict(block=block,label=label,w=w,h=h,nf=nf,pmos=pmos,idx=label)
# core segment widths
TAIL=S('TAIL','TAIL m6',segw(6,2),nf=6,pmos=1)
PMa=S('PMIR','PMIRa m4',segw(4,2),nf=4,pmos=1); PMb=S('PMIR','PMIRb m4',segw(4,2),nf=4,pmos=1)
PC=lambda t:S('PCASC',f'PCASC{t} m8',segw(8,3),nf=8,pmos=1)
IN2=lambda t:S('INP',f'INP{t} m10',segw(10,2),nf=10,pmos=1)
IN4=lambda t:S('INP',f'INP{t} m5',segw(5,2),nf=5,pmos=1)
NC=S('NCASC','NCASC m3+3',segw(6,4),nf=6,pmos=0)
FO2=lambda t:S('FOLD',f'FOLD{t} m8',segw(8,6),nf=8,pmos=0)
FO4=lambda t:S('FOLD',f'FOLD{t} m4',segw(4,6),nf=4,pmos=0)
BIa=S('BIAS','BIASa',15); BIb=S('BIAS','BIASb',15)
TRa=S('TRIM','TRIMa',17); TRb=S('TRIM','TRIMb',17)
CHa=S('CHOP','CHOPa',20); CHb=S('CHOP','CHOPb',20)
CAP=S('CAP','CAP allow',48,h=26)

VARIANTS={
 # D-faithful tall: strict north->south signal flow, nd stack INP/NCASC/FOLD centred
 'D1_tall':[
   [BIa,PMa,TAIL,PMb,BIb],
   [PC('a1'),PC('b1')],
   [PC('b2'),CAP,PC('a2')],
   [CHa,IN2('a'),IN2('b'),CHb],
   [TRa,NC,TRb],
   [FO4('a1'),FO4('b1'),FO4('b2'),FO4('a2')],
 ],
 # compact wide: 4 bands, min area/route, aspect departs from D
 'D2_compact':[
   [PMa,PC('a1'),TAIL,PC('b1'),PMb],
   [BIa,PC('b2'),CAP,PC('a2'),BIb],
   [IN2('a'),CHa,NC,CHb,IN2('b')],
   [TRa,FO2('a'),FO2('b'),TRb],
 ],
 # medium: 5 bands, ABBA x4 INP/FOLD contiguous, PCASC pair2 flanks NCASC (out/na short)
 'D3_medium':[
   [TRa,BIa,PMa,TAIL,PMb,BIb,TRb],
   [PC('a1'),CAP,PC('b1')],
   [CHa,IN4('a1'),IN4('b1'),IN4('b2'),IN4('a2'),CHb],
   [PC('b2'),NC,PC('a2')],
   [FO4('a1'),FO4('b1'),FO4('b2'),FO4('a2')],
 ],
}
NOTES={
 'D1_tall':'Strict D signal-flow stack; nd1c/nd2c vertical INP->NCASC->FOLD on axis; tallest, most channel/ragged empty.',
 'D2_compact':'Min area+route; INP pair split around CHOP/NCASC (common-centroid about axis, wide pair separation); aspect 2.08 departs from D 1.09.',
 'D3_medium':'Pick: near-min area at aspect 1.40, INP/FOLD ABBA x4 contiguous, PCASC b2/a2 flank NCASC so na/out short, CAP centred between PCASC a1/b1. PCASC pair2 sits south of INP (VDD via side rails), still north of FOLD/VSS.',
}

def build(bands):
    bw=[sum(s['w'] for s in b)+4*(len(b)-1) for b in bands]
    W=max(bw); placed=[]; y=0.0
    for b,width in zip(bands,bw):
        bh=max(s['h'] for s in b); x=(W-width)/2
        for s in b:
            placed.append({**s,'x':round(x,1),'y':round(y+(bh-s['h'])/2,1)})
            x+=s['w']+4
        y+=bh+6
    return placed, round(W,1), round(y-6,1)

COLORS={'TAIL':'#7b2d8b','PMIR':'#b565d8','PCASC':'#5b5bd6','INP':'#d64545','NCASC':'#2e9e5b',
        'FOLD':'#1f7a4d','BIAS':'#888','TRIM':'#e08a00','CHOP':'#c2185b','CAP':'#00838f'}

def svg(name,placed,W,H,m):
    sc=3.2; ox,oy=70,86
    iw,ih=W*sc,H*sc
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{iw+140:.0f}" height="{ih+150:.0f}" font-family="sans-serif">',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<text x="20" y="30" font-size="19" font-weight="bold">037B {name}  {W} x {H} um  area {m["area"]} um2  empty {m["empty_pct"]}%  route {m["route_um"]} um</text>',
         '<text x="20" y="54" font-size="13">FC-mid D signalflow, no dummy fill, floorplan only (no DRC/LVS/sim). North=VDD/PMOS, South=VSS/NMOS.</text>',
         f'<rect x="{ox}" y="{oy}" width="{iw}" height="{ih}" fill="none" stroke="#333" stroke-dasharray="6 4"/>',
         f'<line x1="{ox+iw/2}" y1="{oy-8}" x2="{ox+iw/2}" y2="{oy+ih+8}" stroke="#999" stroke-dasharray="3 4"/>',
         f'<text x="{ox+iw/2-14}" y="{oy-14}" font-size="13" font-weight="bold">VDD</text>',
         f'<text x="{ox+iw/2-14}" y="{oy+ih+24}" font-size="13" font-weight="bold">VSS</text>']
    for s in placed:
        x,y,w,h=ox+s['x']*sc,oy+s['y']*sc,s['w']*sc,s['h']*sc
        c=COLORS[s['block']]
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="white" stroke="{c}" stroke-width="2.2"/>')
        if s['nf']:
            for i in range(1,s['nf']):
                fx=x+w*i/s['nf']
                out.append(f'<line x1="{fx:.1f}" y1="{y+3}" x2="{fx:.1f}" y2="{y+h-3}" stroke="{c}" stroke-opacity="0.35"/>')
        fs=11 if w>86 else 9
        out.append(f'<text x="{x+w/2:.1f}" y="{y+h/2+4:.1f}" font-size="{fs}" text-anchor="middle" fill="#111">{s["label"]}</text>')
    out.append(f'<text x="20" y="{oy+ih+48}" font-size="12">axis = mirror/common-centroid; INP/FOLD ABBA where x4; nd1c/nd2c symmetric about axis, short INP-NCASC-FOLD.</text>')
    out.append('</svg>')
    return '\n'.join(out)

if __name__=='__main__':
    here=os.path.dirname(os.path.abspath(__file__))
    result={'mission':'037B','basis':'D_signalflow 168.4x155um clean029 -> FC-mid redraw',
      'fc_mid':'tail6/L2 in10/side/L2 fold8/side/L6 ncasc3/side/L4 pmir4/side/L2 pcas16/side/L3, Wunit10um, gate+bias 3100um2 (gate sum 2840 + bias refs 140 = 2980)',
      'model':'035 model: pitch=L+2.6um, seg w=nf*pitch+3.4, h=17, x-gap4, channel6; aux BIAS 2x15x17, TRIM 2x17x17, CHOP 2x20x17, CAP 48x26 allowance; route=weighted Manhattan centroid (more nets than 035, not comparable)',
      'variants':{}}
    for name,bands in VARIANTS.items():
        placed,W,H=build(bands); m=metrics(placed,W,H)
        # pair symmetry: outermost segment centroids of each matched block about axis
        sym={}
        for b in ['PMIR','PCASC','INP','FOLD']:
            ps=sorted([s for s in placed if s['block']==b],key=lambda s:s['x']+s['w']/2)
            sym[b]=round(abs((ps[0]['x']+ps[0]['w']/2)+(ps[-1]['x']+ps[-1]['w']/2)-W),1)
        m['pair_sym_err_um']=sym
        result['variants'][name]={**m,'note':NOTES[name],
            'bands':[[s['label'] for s in b] for b in bands],'placed':placed}
        txt=svg(name,placed,W,H,m)
        for p in [os.path.join(here,f'floorplan037_{name}.svg'),
                  os.path.expanduser(f'~/workspace/floorplan037_{name}.svg')]:
            open(p,'w').write(txt)
        print(name,m)
    result['pick']='D3_medium'
    json.dump(result,open(os.path.join(here,'floorplan037.json'),'w'),indent=1)
    print('wrote json + svgs')
