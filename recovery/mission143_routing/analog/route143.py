import math
#!/usr/bin/env python3
"""Mission143B analog assembly top-level routing (candidate, no fill, no push).

B137 BG-right placement (core-local um, die offset +380,+380).
Blocks instantiated from existing GDS (BG140/LDO140/PGA-INT1-INT2-COMP134/
POR-BIAS-CLK134); LDO/CLK rotated 90CW as assumed in Mission142 render.
Pin escape: M5 stub east from each east-spine M4 trunk label (M5 east strip
verified empty on PGA/INT1/INT2/COMP/BIAS; POR has no M5; LDO/CLK stubs east
in rotated south/east strip; BG south/north M5 trunks extended).
Top-level routing: grid A* (0.5um) on M4/M5 in inter-block channels +
interface (y810-850) + east strip + south perimeter channel (y<0, core-to-pad
channel, flagged). Block bboxes are keepouts for both layers.
Outputs analog143_routed.gds + analog143_augmented.spice + route143.json.
Run: ~/workspace/tools/klayout030-venv/bin/python route143.py
"""
import klayout.db as db
import numpy as np, heapq, json, os, re, collections, math, time

HOME = os.path.expanduser("~")
REC = f"{HOME}/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT = os.path.dirname(os.path.abspath(__file__))

BLOCKS = {  # key -> (gds, augmented spice)
 "BG":   (f"{REC}/mission140_bg_shield/bg140_x2.gds", f"{REC}/mission140_bg_shield/bg140_x2_augmented.spice"),
 "LDO":  (f"{REC}/mission140_ldo_fix/ldo140.gds", f"{REC}/mission140_ldo_fix/ldo140_augmented.spice"),
 "PGA":  (f"{REC}/mission134b_pga_adc/pga/pga134.gds", f"{REC}/mission134b_pga_adc/pga/pga134_augmented.spice"),
 "INT1": (f"{REC}/mission134b_pga_adc/int1/int1_134.gds", f"{REC}/mission134b_pga_adc/int1/int1_134_augmented.spice"),
 "INT2": (f"{REC}/mission134b_pga_adc/int2/int2_134.gds", f"{REC}/mission134b_pga_adc/int2/int2_134_augmented.spice"),
 "COMP": (f"{REC}/mission134b_pga_adc/comp/comp134.gds", f"{REC}/mission134b_pga_adc/comp/comp134_augmented.spice"),
 "POR":  (f"{REC}/mission134c_shared_floorplan/por/por134.gds", f"{REC}/mission134c_shared_floorplan/por/por134_augmented.spice"),
 "BIAS": (f"{REC}/mission134c_shared_floorplan/bias/bias134.gds", f"{REC}/mission134c_shared_floorplan/bias/bias134_augmented.spice"),
 "CLK":  (f"{REC}/mission134c_shared_floorplan/clock/clk134.gds", f"{REC}/mission134c_shared_floorplan/clock/clk134_augmented.spice"),
}
# instance -> (block, x, y, rotCW)  B137 core-local
INST = {}
for ch, dx in [("V",0.0),("I",336.7),("N",673.4)]:
    INST[f"PGA_{ch}"]  = ("PGA", 15.6+dx, 0.0, False)
    INST[f"INT1_{ch}"] = ("INT1", 63.8+dx, 348.5, False)
    INST[f"INT2_{ch}"] = ("INT2", 0.0+dx, 526.3, False)
    INST[f"COMP_{ch}"] = ("COMP", 153.1+dx, 526.3, False)
INST["LDO"]  = ("LDO", 1037.1, 0.0, True)
INST["CLK"]  = ("CLK", 1037.1, 330.1, True)
INST["BIAS"] = ("BIAS", 1037.1, 442.6, False)
INST["POR"]  = ("POR", 1204.9, 442.6, False)
INST["BG"]   = ("BG", 1465.0, 0.0, False)

# ---- load block info: top cell, bbox, labels, ports ----
blk = {}
for k,(gds,sp) in BLOCKS.items():
    ly = db.Layout(); ly.read(gds); top = ly.top_cell(); bb = top.bbox()
    labels = {}
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        if info.datatype != 10: continue
        for sh in top.shapes(li):
            if sh.is_text():
                p = sh.text_trans.disp
                labels[sh.text_string.upper()] = (info.layer, p.x/1000.0, p.y/1000.0)
    ports = None
    for ln in open(sp):
        if ln.startswith(".subckt"):
            ports = ln.split()[2:]; break
    m4shapes=[]
    li46 = ly.layer(46,0)
    for sh in top.shapes(li46):
        b=sh.bbox(); m4shapes.append((b.left/1000,b.bottom/1000,b.right/1000,b.top/1000))
    blk[k] = dict(gds=gds, spice=sp, top=top.name,
                  bbox=[bb.left/1000, bb.bottom/1000, bb.right/1000, bb.top/1000],
                  labels=labels, ports=ports, m4=m4shapes)
    print(k, top.name, blk[k]["bbox"], "ports", len(ports))

def inst_bbox(inst):
    b,x,y,rot = INST[inst]; bb = blk[b]["bbox"]
    w,h = bb[2]-bb[0], bb[3]-bb[1]
    if rot: w,h = h,w
    return [x,y,x+w,y+h]

def pin_global(inst, port):
    """label position in core-local coords"""
    b,x,y,rot = INST[inst]; bb = blk[b]["bbox"]
    lay,lx,ly_ = blk[b]["labels"][port.upper()]
    if not rot:
        return (x + lx - bb[0], y + ly_ - bb[1])
    else:  # CW: (lx,ly)->(ly,-lx); dx=x-bb[1], dy=y+bb[2]
        return (x + ly_ - bb[1], y + bb[2] - lx)

# ---- net definitions ----
# terminal = ("pin",inst,port) | ("pt",x,y,label)
def P(inst,port): return ("pin",inst,port)
def T(x,y): return ("pt",float(x),float(y))
CH = ["V","I","N"]
nets = []  # (name, width, class, [terminals], note)
def net(name,w,cls,terms,note=""): nets.append(dict(name=name,w=w,cls=cls,terms=terms,note=note))

net("VREF",1.2,"sensitive",
    [P("BG","vout"),T(2400,300),T(2400,835),T(1500,835),T(700,835),T(1008,522),T(672,522),T(335,522)] + [P(f"COMP_{c}","vrefcm") for c in CH] + [P("POR","vref"),P("LDO","vref")]
    + [P(f"INT1_{c}","vdac") for c in CH] + [P(f"INT2_{c}","vdac") for c in CH],
    "VDAC=VREF assumed")
net("VCM",1.2,"sensitive",
    [P("BG","vbuf"),T(2430,200),T(2430,820),T(800,820),T(1012,520),T(676,520),T(339,520)] + [P(f"INT1_{c}","vcm") for c in CH] + [P(f"INT2_{c}","vcm") for c in CH]
    + [P(f"COMP_{c}","inn") for c in CH], "COMP inn=VCM, vbuf=VCM assumed")
for c in CH:
    net(f"CH{c}_PGA_INT1",0.7,"signal",[P(f"PGA_{c}","out"),P(f"INT1_{c}","vin")])
    net(f"CH{c}_INT1_INT2",0.7,"signal",[P(f"INT1_{c}","out"),P(f"INT2_{c}","vx1")])
    net(f"CH{c}_INT2_COMP",0.7,"signal",[P(f"INT2_{c}","out"),P(f"COMP_{c}","inp")])
net("PB_TAIL",0.6,"bias",[P("BIAS","pb_tail"),T(1210,755),T(1015,755),P("LDO","pb_tail")]
    +[P(f"PGA_{c}","pb_tail") for c in CH]+[P(f"INT1_{c}","pb_tail") for c in CH]
    +[P(f"INT2_{c}","pb_tail") for c in CH]
    +[P(f"COMP_{c}","pb_t1") for c in CH]+[P(f"COMP_{c}","pb_t2") for c in CH]
    +[P(f"PGA_{c}","bpb_tail") for c in CH], "COMP pb_t1/t2 + PGA bpb_tail tied to pb_tail ASSUMED")
net("PB_FOLD",0.6,"bias",[P("BIAS","pb_fold"),T(1210,755),T(1015,755),P("LDO","pb_fold")]
    +[P(f"PGA_{c}","pb_fold") for c in CH]+[P(f"INT1_{c}","pb_fold") for c in CH]
    +[P(f"INT2_{c}","pb_fold") for c in CH]+[P(f"PGA_{c}","bpb_fold") for c in CH],
    "PGA bpb_fold tied ASSUMED")
net("PB_BIAS",0.6,"bias",[P("BIAS","pb_bias"),T(1210,755),T(1015,755),P("CLK","pb")]
    +[P(f"PGA_{c}","pb_bias") for c in CH]+[P(f"PGA_{c}","bpb_bias") for c in CH],
    "CLK pb + PGA bpb_bias tied ASSUMED")
net("NB_CASCN",0.6,"bias",[P("BIAS","nb_cascn"),T(1210,755),T(1015,755),P("LDO","nb_cascn"),P("CLK","nb")]
    +[P(f"PGA_{c}","nb_cascn") for c in CH]+[P(f"INT1_{c}","nb_cascn") for c in CH]
    +[P(f"INT2_{c}","nb_cascn") for c in CH], "CLK nb tied ASSUMED")
# clocks (mapping ASSUMED, clockgen spec confirm owed)
net("CHBR",0.7,"clock",[P("CLK","chbr"),T(1445,760),T(1210,760),T(1015,760)]+[P(f"PGA_{c}","chbr") for c in CH])
net("CHBR_B",0.7,"clock",[P("CLK","chbr_b"),T(1450,762.5),T(1210,762.5),T(1015,762.5)]+[P(f"PGA_{c}","chbr_b") for c in CH])
for _i,(nm,src,dst) in enumerate([("PHI1","cmdA","phi1"),("PHI1B","cmdA_b","phi1b"),
                   ("PHI2","cmdB","phi2"),("PHI2B","cmdB_b","phi2b"),
                   ("RST","divA","rst"),("RSTB","divA_b","rstb")]):
    _wy=341.5+_i*1.1
    net(nm,0.7,"clock",[P("CLK",src),T(1015,_wy),T(678,_wy),T(341,_wy)]+[P(f"INT1_{c}",dst) for c in CH]+[P(f"INT2_{c}",dst) for c in CH],
        "clock mapping ASSUMED")
net("COMP_CLK2",0.7,"clock",[P("CLK","divB"),T(1015,768)]+[P(f"COMP_{c}","clk2") for c in CH],"mapping ASSUMED")
net("COMP_CLK1N",0.7,"clock",[P("CLK","divB_b"),T(1020,773)]+[P(f"COMP_{c}","clk1n") for c in CH],"mapping ASSUMED")
# supplies
net("AVSS",1.0,"supply",[P("BG","vss"),P("LDO","vss"),P("BIAS","vss"),P("POR","vss"),P("CLK","vss")]
    +[P(f"{b}_{c}","vss") for c in CH for b in ("PGA","INT1","INT2","COMP")]+[T(60,-15),T(2380,-15)])
net("AVDD",1.0,"supply",[P("BG","vdd"),P("LDO","vdd"),P("BIAS","vdd"),P("POR","vdd"),P("CLK","vdd")]
    +[T(140,-15),T(2460,-15)], "3.3V analog rail, separate from digital")
net("AVDD_AFE",1.0,"supply",[P("LDO","out"),T(1445,-12),T(1015,-12),T(340,-12)]
    +[P(f"{b}_{c}","vdd") for c in CH for b in ("PGA","INT1","INT2","COMP")],
    "LDO 2.493V -> AFE VDD; rail freeze UNCONFIRMED (AFE decks 3.3V)")
# interface / escapes
for c in CH:
    cx = INST[f"COMP_{c}"][1]
    net(f"COMP_{c}_OUTP",0.6,"iface",[P(f"COMP_{c}","outp"),T(cx+60,845)])
    net(f"COMP_{c}_OUTB",0.6,"iface",[P(f"COMP_{c}","outb"),T(cx+80,845)])
    px = INST[f"PGA_{c}"][1]
    net(f"PGA_{c}_INP_PAD",0.8,"iface",[P(f"PGA_{c}","inp"),T(px+40,-15)],"sense pad escape")
    net(f"PGA_{c}_VIN_PAD",0.8,"iface",[P(f"PGA_{c}","vin"),T(px+70,-15)],"sense pad escape, VIN meaning confirm")
net("POR_OUT",0.6,"iface",[P("POR","por_out"),T(1250,845)])
net("BO_VALID",0.6,"iface",[P("POR","bo_valid"),T(1280,845)],"bias_valid to digital")
net("POR_NT1",0.6,"iface",[P("POR","nt1"),T(1310,845)])
net("CLK_EN",0.6,"iface",[P("CLK","en"),T(1445,760),T(1100,845)])
net("CLK_M",0.6,"iface",[P("CLK","m"),T(1450,780),T(1130,845)])
net("CLK_V16",0.6,"iface",[P("CLK","v16"),T(1445,800),T(1160,845)],"v16 source confirm owed")
net("BG_VNOTCH_TP",0.6,"iface",[P("BG","vnotch"),T(2420,120)],"test point east strip")

# BG interface bundle: stub-only terminals (trim/clock/bias), not routed north
bg_iface_ports = [p for p in blk["BG"]["ports"] if p not in ("vdd","vss","vout","vbuf","vnotch")]

# ---- escape stubs ----
# stub: dict(net, layer(1=M5), x1,y1,x2,y2,width, via_at or None, term_xy)
stubs = []
pin_stub_end = {}
ESCAPE_Y = {}
NORTH_RANK = {}
def add_stub(netname,x1,y1,x2,y2,w,via=None,layer=1):
    stubs.append(dict(net=netname,x1=x1,y1=y1,x2=x2,y2=y2,w=w,via=via,layer=layer))
    return (x2,y2)

# which pins are used by nets
used_pins = set()
for n in nets:
    for t in n["terms"]:
        if t[0]=="pin": used_pins.add((t[1],t[2].lower(),n["name"]))

for inst,port,netname in sorted(used_pins):
    b = INST[inst][0]; bb = inst_bbox(inst); lx,ly_ = pin_global(inst,port)
    if inst=="BG" and port in ("vout","vbuf","vnotch"):
        end = add_stub(netname,lx,2.0,lx,-9.0,0.44)
    elif inst=="BG" and port in ("vdd","vss"):
        yy = 694.0 if port=="vdd" else 682.0
        end = add_stub(netname,lx,yy,1442.0,yy,1.6)
    elif b in ("LDO","CLK"):
        end = add_stub(netname,lx,ly_,1438.0,ly_,0.44,via=(lx,ly_))
    elif b in ("COMP","INT2") or (b=="INT1" and port in ("vdac","vcm")):
        # north escape: M4 spine-trunk extension to open bay above channels
        # (east gap to next block is only ~8um, stub bundle blocks routing)
        _rank=NORTH_RANK.get(inst,0); NORTH_RANK[inst]=_rank+1
        _ext = 10.0+_rank*1.4
        end = add_stub(netname,lx,ly_,lx,bb[3]+_ext,0.38,via=(lx,bb[3]+_ext),layer=0)
    else:
        # unique escape y per inst: same-row labels would collinearly short.
        # via lands on the port's vertical M4 trunk at escape_y (trunk range checked)
        w = 1.2 if port in ("vdd","vss") else 0.44
        _b=blk[b]; _lay,_llx,_lly=_b["labels"][port.upper()]
        _tr=[t for t in _b["m4"] if t[0]-0.01<=_llx<=t[2]+0.01 and t[1]-0.01<=_lly<=t[3]+0.01]
        _yoff=INST[inst][2]-_b["bbox"][1]
        _lo=max([t[1]+_yoff for t in _tr]+[bb[1]+1.0]); _hi=min([t[3]+_yoff for t in _tr]+[bb[3]-1.0])
        _used=ESCAPE_Y.setdefault(inst,[])
        ey=None
        for _k in range(0,80):
            for _sgn in ((1,) if _k==0 else (1,-1)):
                _cand=ly_+_sgn*_k*0.8
                if _cand<_lo+0.3 or _cand>_hi-0.3: continue
                if all(abs(_cand-_uy)>=(w+_uw)/2+0.3 for _uy,_uw in _used):
                    ey=_cand; break
            if ey is not None: break
        assert ey is not None, (inst,port,ly_,_lo,_hi)
        _used.append((ey,w))
        end = add_stub(netname,lx,ey,bb[2]+3.0,ey,w,via=(lx,ey))
    pin_stub_end[(inst,port,netname)] = end

# BG iface stubs (south trim/clock to y=-9, north to y=818)
bg_stub_terms = []
for port in bg_iface_ports:
    lx,ly_ = pin_global("BG",port)
    if ly_ < 100:
        add_stub(f"BGIF_{port}",lx,2.0,lx,-9.0,0.44); bg_stub_terms.append((port,lx,-9.0))
    else:
        add_stub(f"BGIF_{port}",lx,809.3,lx,818.0,0.44); bg_stub_terms.append((port,lx,818.0))

# ---- grid router ----
PITCH=0.4; X0,Y0=-25.0,-25.0; NX=int((2565-X0)/PITCH); NY=int((875-Y0)/PITCH)
def cell(x,y): return (int(round((x-X0)/PITCH)), int(round((y-Y0)/PITCH)))
def xy(c): return (X0+c[0]*PITCH, Y0+c[1]*PITCH)
print("grid",NX,NY)

base_block = [np.zeros((NY,NX),bool), np.zeros((NY,NX),bool)]  # M4,M5
for inst in INST:
    bb = inst_bbox(inst)
    for L in (0,1):
        x1,y1 = cell(bb[0]-1.0,bb[1]-1.0); x2,y2 = cell(bb[2]+1.0,bb[3]+1.0)
        base_block[L][max(y1,0):y2+1, max(x1,0):x2+1] = True
_cb = (base_block[0] & base_block[1])
COARSE_BLOCK = np.zeros(((NY+7)//8,(NX+7)//8),bool)
for _cy in range(COARSE_BLOCK.shape[0]):
    for _cx in range(COARSE_BLOCK.shape[1]):
        COARSE_BLOCK[_cy,_cx] = _cb[_cy*8:(_cy+1)*8,_cx*8:(_cx+1)*8].all()
# south perimeter / interface / east strip are open (outside bboxes)

occ = [np.zeros((NY,NX),bool), np.zeros((NY,NX),bool)]  # routed+stub metal (actual width/2)
def raster_seg(grid,x1,y1,x2,y2,half):
    cx1,cy1 = cell(x1,y1); cx2,cy2 = cell(x2,y2)
    r = int(half/PITCH)
    steps = max(abs(cx2-cx1),abs(cy2-cy1),1)
    for i in range(steps+1):
        cx = round(cx1+(cx2-cx1)*i/steps); cy = round(cy1+(cy2-cy1)*i/steps)
        grid[max(cy-r,0):cy+r+1, max(cx-r,0):cx+r+1] = True

for s in stubs:
    raster_seg(occ[s.get("layer",1)],s["x1"],s["y1"],s["x2"],s["y2"],s["w"]/2)
    if s.get("via"):
        _cx,_cy=cell(*s["via"])
        for _L in (0,1): occ[_L][max(_cy-1,0):_cy+2,max(_cx-1,0):_cx+2]=True

def dilate(grid,r):
    if r<=0: return grid.copy()
    g = grid.copy()
    for _ in range(r):
        g2 = g.copy()
        g2[1:,:] |= g[:-1,:]; g2[:-1,:] |= g[1:,:]
        g2[:,1:] |= g[:,:-1]; g2[:,:-1] |= g[:,1:]
        g = g2
    return g

# sensitive/clock proximity cost grids (updated after sensitive/clock nets)
prox_cost = np.zeros((NY,NX),np.float32)   # penalty for clock nets near sensitive
def add_proximity(tree_cells, radius_um, val):
    g = np.zeros((NY,NX),bool)
    for (cx,cy) in tree_cells: g[cy,cx]=True
    d = dilate(g,int(radius_um/PITCH))
    prox_cost[d] = np.maximum(prox_cost[d], val)
    globals()['_prox_rows']=None

routed = {}   # name -> dict(paths=[(layer,[(x,y)...])], vias=[(x,y)], length)
tree_cells = {}  # name -> set of (cx,cy) both layers (for goal test per layer dict)
tree_by_layer = {}

_gscore=None; _stamp=None; _pdir=None; _cur_stamp=0
HFACTOR=[20.0]
_gs=None; _st=None; _pd=None; _cur_stamp=0; _prox_rows=None
def astar(start, goal_set, blocked, cls, hgrid=None, cap=600000):
    global _gs,_st,_pd,_cur_stamp,_prox_rows
    from array import array
    if _gs is None:
        _gs=[[array('f',[0.0])*NX for _ in range(NY)] for _ in range(2)]
        _st=[[array('i',[0])*NX for _ in range(NY)] for _ in range(2)]
        _pd=[[bytearray(NX) for _ in range(NY)] for _ in range(2)]
    if _prox_rows is None:
        _prox_rows=[array('f',prox_cost[y].tolist()) for y in range(NY)]
    _cur_stamp+=1; st=_cur_stamp
    sx,sy,sl=start
    blk=[[bytearray(blocked[L][y].tobytes()) for y in range(NY)] for L in range(2)]
    goal=[[bytearray(NX) for _ in range(NY)] for _ in range(2)]
    for a,b,l in goal_set: goal[l][b][a]=1
    hg=hgrid; hf=HFACTOR[0]
    def h(cx,cy):
        return float(hg[cy//8,cx//8])*hf if hg is not None else 0.0
    _st[sl][sy][sx]=st; _gs[sl][sy][sx]=0.0; _pd[sl][sy][sx]=5
    heap=[(h(sx,sy),0.0,sx,sy,sl)]
    use_prox=(cls=="clock"); expansions=0
    DIRS=((1,0),(-1,0),(0,1),(0,-1))
    while heap:
        expansions+=1
        if expansions>cap: return None
        f,g,cx,cy,L=heapq.heappop(heap)
        if _st[L][cy][cx]!=st or g>_gs[L][cy][cx]+1e-6: continue
        if goal[L][cy][cx] and g>0:
            path=[]; cur=(cx,cy,L)
            while True:
                path.append(cur)
                d=_pd[cur[2]][cur[1]][cur[0]]
                if d==5: break
                if d==4: cur=(cur[0],cur[1],1-cur[2])
                else:
                    dx,dy=DIRS[d]; cur=(cur[0]-dx,cur[1]-dy,cur[2])
            return path[::-1]
        ng=g+10.0; oL=1-L
        if not blk[oL][cy][cx] and (_st[oL][cy][cx]!=st or ng<_gs[oL][cy][cx]):
            _st[oL][cy][cx]=st; _gs[oL][cy][cx]=ng; _pd[oL][cy][cx]=4
            heapq.heappush(heap,(ng+h(cx,cy),ng,cx,cy,oL))
        brow=blk[L][cy]; grow=goal[L][cy]
        for di,(dx,dy) in enumerate(DIRS):
            nx,ny=cx+dx,cy+dy
            if nx<0 or ny<0 or nx>=NX or ny>=NY: continue
            if blk[L][ny][nx] and not goal[L][ny][nx]: continue
            step=1.0
            if L==1 and dy!=0: step=1.7
            elif L==0 and dx!=0: step=1.7
            if use_prox: step+=_prox_rows[ny][nx]
            ng=g+step
            if _st[L][ny][nx]!=st or ng<_gs[L][ny][nx]:
                _st[L][ny][nx]=st; _gs[L][ny][nx]=ng; _pd[L][ny][nx]=di
                heapq.heappush(heap,(ng+h(nx,ny),ng,nx,ny,L))
    return None

def route_net(n, extra_terms=None):
    name,w,cls = n["name"],n["w"],n["cls"]
    terms = []; term_stub = []
    for t in n["terms"]:
        if t[0]=="pin":
            terms.append(pin_stub_end[(t[1],t[2].lower(),name)])
            term_stub.append(next(s for s in stubs if s["net"]==name and (s["x2"],s["y2"])==terms[-1]))
        else:
            terms.append((t[1],t[2])); term_stub.append(None)
    if extra_terms:
        terms += extra_terms; term_stub += [None]*len(extra_terms)
    # blocked = base + dilate(occ, clearance) ; own stubs/tree cleared later per segment
    r = max(1,int(math.ceil((w/2+0.28)/PITCH)))
    blocked = [base_block[L] | dilate(occ[L],r) for L in (0,1)]
    # seed tree with stub centerlines of this net (M5) + first terminal
    tree = set()
    def add_stub_cells(s):
        if s is None: return
        cx1,cy1=cell(s["x1"],s["y1"]); cx2,cy2=cell(s["x2"],s["y2"])
        steps=max(abs(cx2-cx1),abs(cy2-cy1),1)
        for i in range(steps+1):
            tree.add((round(cx1+(cx2-cx1)*i/steps),round(cy1+(cy2-cy1)*i/steps),s.get("layer",1)))
        tree.add((cx2,cy2,1))
    add_stub_cells(term_stub[0])
    spine_paths=[]
    if name in ("PHI1","PHI1B","PHI2","PHI2B","RST","RSTB"):
        _wy = [t for t in n["terms"] if t[0]=="pt"][0][2]
        _si=("PHI1","PHI1B","PHI2","PHI2B","RST","RSTB").index(name)
        _x1,_x2,_x3=332.0+_si*1.2,667.0+_si*1.2,1005.0+_si*1.2
        _by=745.0+_si*1.2
        spine_paths=[(1,[(341.0,_wy),(1015.0,_wy)]),
                     (0,[(_x1,_wy),(_x1,_by)]),
                     (0,[(_x2,_wy),(_x2,_by)]),
                     (0,[(_x3,_wy),(_x3,_by)]),
                     (1,[(120.0,_by),(_x3,_by)])]
    if name in ("CHBR","CHBR_B","PB_TAIL","PB_FOLD","PB_BIAS","NB_CASCN"):
        _si=("CHBR","CHBR_B","PB_TAIL","PB_FOLD","PB_BIAS","NB_CASCN").index(name)
        _by=760.0 if name=="CHBR" else 762.5 if name=="CHBR_B" else 753.0+(_si-2)*1.2
        _x1,_x2,_x3=343.0+_si*1.2,678.0+_si*1.2,1016.0+_si*1.2
        _bot=328.0 if name in ("CHBR","CHBR_B") else 140.0
        spine_paths=[(1,[(120.0,_by),(1445.0,_by)]),
                     (0,[(_x1,_by),(_x1,_bot)]),
                     (0,[(_x2,_by),(_x2,_bot)]),
                     (0,[(_x3,_by),(_x3,_bot)])]
        _wy=_by
    if name=="VREF":
        spine_paths=[(0,[(120.0,740.5),(120.0,835.0)]),(1,[(120.0,740.5),(340.0,740.5)])]
        _wy=740.5; _by=835.0; _x1,_x2,_x3=120.0,340.0,120.0
    if name=="VCM":
        spine_paths=[(0,[(116.0,743.0),(116.0,820.0)]),(1,[(116.0,743.0),(340.0,743.0)])]
        _wy=743.0; _by=820.0; _x1,_x2,_x3=116.0,340.0,116.0
    if name in ("AVSS","AVDD","AVDD_AFE"):
        _cfg={"AVSS":(-12.0,1,788.0),"AVDD":(-17.0,1,793.0),"AVDD_AFE":(-7.0,0,798.0)}[name]
        _ty,_tl,_by=_cfg
        _gaps=[(205.0,245.0),(328.0,355.0),(540.0,580.0),(663.0,690.0),(878.0,918.0),(1000.0,1030.0)]
        spine_paths=[(_tl,[(40.0,_ty),(2480.0,_ty)])]
        _edges=[40.0]+[g for pair in _gaps for g in pair]+[1425.0]
        for _i in range(0,len(_edges)-1,2):
            spine_paths.append((0,[(_edges[_i],_by),(_edges[_i+1],_by)]))
        for _g1,_g2 in _gaps:
            spine_paths.append((1,[(_g1,_by),(_g2,_by)]))
        _drops={"AVSS":[321.5,658.2,994.9,1028.0],"AVDD":[325.0,661.7,998.4,1031.5,1150.0],
                "AVDD_AFE":[318.0,654.7,991.4,1024.5]}[name]
        for _dx in _drops:
            _y0=571.5 if _dx==1150.0 else _ty
            spine_paths.append((0,[(_dx,_y0),(_dx,_by)]))
        _wy=_ty; _x1,_x2,_x3=_gaps[0][0],_gaps[1][0],_gaps[2][0]
    if spine_paths:
        for _L,_pts in spine_paths:
            raster_seg(occ[_L],_pts[0][0],_pts[0][1],_pts[1][0],_pts[1][1],w/2)
            _cx1,_cy1=cell(*_pts[0]); _cx2,_cy2=cell(*_pts[1])
            _steps=max(abs(_cx2-_cx1),abs(_cy2-_cy1),1)
            for _i in range(_steps+1):
                tree.add((round(_cx1+(_cx2-_cx1)*_i/_steps),round(_cy1+(_cy2-_cy1)*_i/_steps),_L))
            tree.add((_cx1,_cy1,1-_L)); tree.add((_cx2,_cy2,1-_L))
    paths=list(spine_paths); vias=[(_x1,_by),(_x2,_by),(_x3,_by),(_x1,_wy),(_x2,_wy),(_x3,_wy)] if spine_paths else []
    if spine_paths:
        _ends={}
        for _L,_pts in spine_paths:
            for _p in _pts: _ends.setdefault(_p,set()).add(_L)
        vias += [_p for _p,_ls in _ends.items() if len(_ls)>1]
    total_len=0.0; fails=[]
    # order terminals: start from first, then nearest-to-tree greedy
    remaining = list(zip(terms,term_stub))
    if not tree:
        t0,_ = remaining.pop(0); c=cell(*t0); tree.add((c[0],c[1],1))
    else:
        remaining.pop(0)  # first terminal is the seed
    retry_round=0; deferred=[]
    while remaining or deferred:
        if not remaining:
            retry_round+=1; remaining=deferred; deferred=[]
            print(f"  {name} retry round {retry_round}: {len(remaining)} terms")
        # pick terminal nearest to tree bbox centre approx: min manhattan to any tree sample
        tsample = list(tree)[::max(1,len(tree)//200)]
        def dist(tt):
            c=cell(*tt[0]); return min(abs(c[0]-a)+abs(c[1]-b) for a,b,_ in tsample)
        remaining.sort(key=dist)
        t,tstub = remaining.pop(0); c=cell(*t)
        if (c[0],c[1],1) in tree or (c[0],c[1],0) in tree:
            add_stub_cells(tstub); continue
        blk = [blocked[0].copy(),blocked[1].copy()]
        for L in (0,1):
            tm = np.zeros((NY,NX),bool)
            cells=[(a,b) for a,b,l in tree if l==L]
            if cells:
                tm[[b for a,b in cells],[a for a,b in cells]]=True
                blk[L] &= ~dilate(tm,3)
            blk[L][max(c[1]-3,0):c[1]+4, max(c[0]-3,0):c[0]+4]=False
        if tstub is not None:
            sm=np.zeros((NY,NX),bool)
            raster_seg(sm,tstub["x1"],tstub["y1"],tstub["x2"],tstub["y2"],0.6)
            blk[tstub.get("layer",1)] &= ~sm
        # coarse BFS distance-to-tree heuristic, obstacle-aware (block bboxes)
        from collections import deque
        hg = np.full(((NY+7)//8,(NX+7)//8),-1,np.int32)
        dq=deque()
        for a,b,_ in tree:
            if hg[b//8,a//8]<0: hg[b//8,a//8]=0; dq.append((a//8,b//8))
        while dq:
            a,b=dq.popleft()
            for da,db_ in ((1,0),(-1,0),(0,1),(0,-1)):
                na,nb=a+da,b+db_
                if 0<=na<hg.shape[1] and 0<=nb<hg.shape[0] and hg[nb,na]<0 and not COARSE_BLOCK[nb,na]:
                    hg[nb,na]=hg[b,a]+1; dq.append((na,nb))
        hg[hg<0]=9999
        _t0=time.time(); path=None
        for hf,cap in ((20.0,300000),(8.0,700000),(3.0,1500000)):
            HFACTOR[0]=hf
            path = astar((c[0],c[1],1), tree, blk, cls, hg, cap)
            if path is not None: break
        print(f"    {name} term {t} astar {time.time()-_t0:.1f}s ok={path is not None}",flush=True)
        if path is None:
            if retry_round<(0 if cls=='iface' else 3):
                deferred.append((t,tstub)); continue
            fails.append(t); print(f"  FAIL {name} term {t}"); continue
        # record segments
        seg_layer=path[0][2]; seg_pts=[xy(path[0][:2])]
        for prev,cur in zip(path,path[1:]):
            if cur[2]!=prev[2]:
                seg_pts.append(xy(prev[:2])); paths.append((seg_layer,seg_pts))
                vias.append(xy(cur[:2])); seg_layer=cur[2]; seg_pts=[xy(cur[:2])]
                for _L in (0,1): occ[_L][max(cur[1]-1,0):cur[1]+2,max(cur[0]-1,0):cur[0]+2]=True
            else:
                seg_pts.append(xy(cur[:2]))
        paths.append((seg_layer,seg_pts))
        add_stub_cells(tstub)
        for (cx,cy,L) in path:
            tree.add((cx,cy,L))
            occ[L][max(cy-int(w/2/PITCH),0):cy+int(w/2/PITCH)+1,
                   max(cx-int(w/2/PITCH),0):cx+int(w/2/PITCH)+1]=True
        total_len += sum(abs(a[0]-b[0])+abs(a[1]-b[1]) for a,b in zip(path,path[1:]))*PITCH
    routed[name]=dict(paths=paths,vias=vias,length_um=round(total_len,1),fails=fails,w=w,cls=cls)
    tree_by_layer[name]=tree
    print(f"{name}: len={total_len:.0f}um vias={len(vias)} fails={len(fails)}")
    return fails

# route order: sensitive, links, bias, clocks, then shields->AVSS, supplies, iface
order = ([n["name"] for n in nets if n["cls"]=="signal"]
         +["PHI1","PHI1B","PHI2","PHI2B","RST","RSTB","COMP_CLK2","COMP_CLK1N","CHBR","CHBR_B"]
         +[n["name"] for n in nets if n["cls"]=="bias"]+["VREF","VCM"])
byname = {n["name"]:n for n in nets}
for nm in order:
    route_net(byname[nm])
for n in nets:
    if n["cls"]=="iface" and n["name"]!="BG_VNOTCH_TP":
        route_net(n)

    if byname[nm]["cls"]=="sensitive":
        add_proximity([(a,b) for a,b,_ in tree_by_layer[nm]], 5.0, 0.0)
    if byname[nm]["cls"]=="clock":
        pass

# ---- shields for VREF/VCM/clock long segments ----
shield_segs=[]  # (x1,y1,x2,y2,layer)
def simplify(pts):
    if len(pts)<3: return pts
    out=[pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        if not ((a[0]==b[0]==c[0]) or (a[1]==b[1]==c[1])): out.append(b)
    out.append(pts[-1]); return out

for nm in ["VREF","VCM"]+[n["name"] for n in nets if n["cls"]=="clock"]:
    w = byname[nm]["w"]; off = w/2+1.15
    for layer,pts in routed[nm]["paths"]:
        sp = simplify(pts)
        for a,b in zip(sp,sp[1:]):
            seglen = abs(a[0]-b[0])+abs(a[1]-b[1])
            if seglen < 25: continue
            for sgn in (1,-1):
                if a[1]==b[1]:  # horizontal
                    s=(a[0],a[1]+sgn*off,b[0],b[1]+sgn*off,layer)
                else:
                    s=(a[0]+sgn*off,a[1],b[0]+sgn*off,b[1],layer)
                # clearance check vs occ (other metal) + base block
                cx1,cy1=cell(s[0],s[1]); cx2,cy2=cell(s[2],s[3])
                steps=max(abs(cx2-cx1),abs(cy2-cy1),1); ok=True
                for i in range(steps+1):
                    cx=round(cx1+(cx2-cx1)*i/steps); cy=round(cy1+(cy2-cy1)*i/steps)
                    if base_block[layer][cy,cx] or occ[layer][max(cy-1,0):cy+2,max(cx-1,0):cx+2].any():
                        # occ includes the net itself at off distance: 1 cell=0.5, off>=1.45 so ok check is strict
                        ok=False; break
                if ok: shield_segs.append(s)
print("shield segments",len(shield_segs))
for s in shield_segs:
    raster_seg(occ[s[4]],s[0],s[1],s[2],s[3],0.3)
shield_terms=[(s[0],s[1]) for s in shield_segs[::2]]  # tie every other seg start to AVSS

for nm in ["AVSS","AVDD","AVDD_AFE"]:
    route_net(byname[nm], extra_terms=shield_terms if nm=="AVSS" else None)

# iface: deterministic manual escape segments (A* iface routing removed after
# repeated congestion fails + service restart; geometry checked by DRC/LVS)
for n in nets:
    if n["cls"]!="iface" or n["name"] in routed: continue
    nm=n["name"]; t0=n["terms"][0]
    sx,sy=pin_stub_end[(t0[1],t0[2].lower(),nm)]
    paths=[]; vias=[]; fails=[]
    if nm.startswith("COMP_"):  # north M4 stub -> vertical M4 to interface y845
        paths=[(0,[(sx,sy),(sx,845.0)])]
    elif nm.startswith("PGA_"):  # east M5 stub -> west jog -> south M4, M5 hop over AVDD_AFE M4 trunk
        dx={"V":0.0,"I":336.7,"N":673.4}[nm.split("_")[1]]
        xo=(310.0 if "INP" in nm else 306.0)+dx
        paths=[(1,[(sx,sy),(xo,sy)]),(0,[(xo,sy),(xo,-4.0)]),
               (1,[(xo,-4.0),(xo,-10.0)]),(0,[(xo,-10.0),(xo,-15.0)])]
        vias=[(xo,sy),(xo,-4.0),(xo,-10.0)]
    elif nm in ("POR_OUT","BO_VALID","POR_NT1","CLK_EN","CLK_M","CLK_V16"):
        xo={"POR_OUT":1432.6,"BO_VALID":1436.0,"POR_NT1":1439.4,
            "CLK_EN":1442.8,"CLK_M":1446.2,"CLK_V16":1449.6}[nm]
        paths=[(1,[(sx,sy),(xo,sy)]),(0,[(xo,sy),(xo,845.0)])]
        vias=[(xo,sy)]
    else:  # BG_VNOTCH_TP stub-only
        fails=[(2420.0,120.0)]
    ln=sum(abs(a[0]-b[0])+abs(a[1]-b[1]) for _,pts in paths for a,b in zip(pts,pts[1:]))
    routed[nm]=dict(paths=paths,vias=vias,length_um=round(ln,1),fails=fails,w=n["w"],cls="iface_manual")
    print(f"{nm}: manual len={ln:.0f}um vias={len(vias)} fails={len(fails)}",flush=True)

json.dump({k:dict(length_um=v["length_um"],vias=len(v["vias"]),fails=v["fails"],w=v["w"],cls=v["cls"])
           for k,v in routed.items()}, open(f"{OUT}/route143.json","w"), indent=1)
json.dump(dict(shield_segs=shield_segs,bg_iface=bg_stub_terms,
               placements={k:inst_bbox(k) for k in INST}), open(f"{OUT}/route143_aux.json","w"),indent=1)

# ---- build GDS ----
ly = db.Layout(); ly.dbu=0.001
top = ly.create_cell("ANALOG143")
cellmap={}
for k,(gds,sp) in BLOCKS.items():
    src=db.Layout(); src.read(gds)
    # copy all cells
    for c in src.each_cell():
        if c.name in cellmap: continue
        nc = ly.create_cell(c.name); cellmap[c.name]=nc
    for c in src.each_cell():
        nc = cellmap[c.name]
        for li in src.layer_indexes():
            info=src.get_info(li); dst=ly.layer(info.layer,info.datatype)
            for sh in c.shapes(li):
                nc.shapes(dst).insert(sh)
        for inst in c.each_inst():
            nc.insert(db.CellInstArray(cellmap[inst.cell.name], inst.trans))
for inst,(b,x,y,rot) in INST.items():
    bb=blk[b]["bbox"]
    if not rot:
        trans=db.Trans(db.Vector(round((x-bb[0])*1000),round((y-bb[1])*1000)))
    else:
        # CW rotation: angle -90 => Trans(3?) klayout: rot 0,90,180,270 CCW; mirror flag separate
        # CW = 270 CCW. point (lx,ly)->(ly,-lx) then +(dx,dy), dx=x-bb[1], dy=y+bb[2]
        trans=db.Trans(3,False,db.Vector(round((x-bb[1])*1000),round((y+bb[2])*1000)))
    top.insert(db.CellInstArray(cellmap[blk[b]["top"]],trans))

M4=ly.layer(46,0); M5=ly.layer(81,0); VIA4=ly.layer(41,0)
M4TXT=ly.layer(46,10); M5TXT=ly.layer(81,10)
def box(layer,x1,y1,x2,y2):
    top.shapes(layer).insert(db.Box(round(min(x1,x2)*1000),round(min(y1,y2)*1000),
                                    round(max(x1,x2)*1000),round(max(y1,y2)*1000)))
def seg(layer,x1,y1,x2,y2,w):
    if x1==x2: box(layer,x1-w/2,y1,x1+w/2,y2)
    elif y1==y2: box(layer,x1,y1-w/2,x2,y1+w/2)
    else: raise ValueError((x1,y1,x2,y2))
def via(x,y):
    box(VIA4,x-0.13,y-0.13,x+0.13,y+0.13)
    box(M4,x-0.19,y-0.25,x+0.19,y+0.25)
    box(M5,x-0.25,y-0.25,x+0.25,y+0.25)
for s in stubs:
    seg(M5 if s.get("layer",1)==1 else M4,s["x1"],s["y1"],s["x2"],s["y2"],s["w"])
    if s["via"]: via(*s["via"])
for name,v in routed.items():
    for layer,pts in v["paths"]:
        sp=simplify(pts)
        for a,b in zip(sp,sp[1:]):
            if a!=b: seg(M5 if layer==1 else M4,a[0],a[1],b[0],b[1],v["w"])
    for (x,y) in v["vias"]: via(x,y)
for s in shield_segs:
    seg(M5 if s[4]==1 else M4,s[0],s[1],s[2],s[3],0.6)
# labels: net name at first terminal; iface/bg terminals
for n in nets:
    t=n["terms"][0]
    if t[0]=="pin": xy_=pin_stub_end[(t[1],t[2].lower(),n["name"])]
    else: xy_=(t[1],t[2])
    _lt=M5TXT
    if t[0]=="pin" and (INST[t[1]][0] in ("COMP","INT2") or (INST[t[1]][0]=="INT1" and t[2] in ("vdac","vcm"))):
        _lt=M4TXT
    top.shapes(_lt).insert(db.Text(n["name"],db.Trans(db.Vector(round(xy_[0]*1000),round(xy_[1]*1000)))))
for port,x,y in bg_stub_terms:
    top.shapes(M5TXT).insert(db.Text(f"BG_{port}",db.Trans(db.Vector(round(x*1000),round(y*1000)))))
json.dump(dict(stubs=stubs,routed={k:dict(paths=v["paths"],vias=v["vias"],w=v["w"]) for k,v in routed.items()},
               shields=shield_segs),open(f"{OUT}/geometry143.json","w"))
ly.write(f"{OUT}/analog143_routed.gds")
print("wrote GDS")

# ---- augmented netlist ----
# node rename: connected pin -> net name; other ports -> INST_port (top port); vdd/vss handled by nets
pin_net={}
for n in nets:
    for t in n["terms"]:
        if t[0]=="pin": pin_net[(t[1],t[2].lower())]=n["name"]
top_ports=[]
inst_lines=[]
for inst,(b,x,y,rot) in INST.items():
    nodes=[]
    for p in blk[b]["ports"]:
        if (inst,p.lower()) in pin_net: nodes.append(pin_net[(inst,p.lower())])
        else:
            nm=f"{inst}_{p}"; nodes.append(nm)
            if nm not in top_ports: top_ports.append(nm)
    inst_lines.append(f"X{inst} {' '.join(nodes)} {blk[b]['top']}")
# shield/iface terminal nets already in nets; add net names as top ports where terminal pt exists
for n in nets:
    if any(t[0]=="pt" for t in n["terms"]) and n["name"] not in top_ports:
        top_ports.append(n["name"])
with open(f"{OUT}/analog143_augmented.spice","w") as f:
    f.write("* Mission143B analog assembly augmented (candidate routing, assumptions in REPORT)\n")
    f.write(".subckt ANALOG143 "+" ".join(top_ports)+"\n")
    for ln in inst_lines: f.write(ln+"\n")
    f.write(".ends ANALOG143\n")
    seen=set()
    for k,(gds,sp) in BLOCKS.items():
        txt=open(sp).read()
        # append subckt definitions not already seen
        for m in re.finditer(r"(?ms)^\.subckt\s+(\S+).*?^\.ends.*?$",txt):
            if m.group(1) in seen: continue
            seen.add(m.group(1)); f.write(m.group(0)+"\n")
print("top ports",len(top_ports),top_ports[:20])
print("DONE")
