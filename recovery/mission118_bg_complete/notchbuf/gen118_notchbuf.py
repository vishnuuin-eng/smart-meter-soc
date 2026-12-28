"""Mission118 sub-block C: BG shared SC-notch + chopped buffer layout cell
BG118_NOTCHBUF, GF180MCU, bottom-up. NO push, production HOLD.

Signal flow left->right: vrefA/B -> SC notch caps (left zone) -> notch TG
bands -> buf104_chop2 (centre MOS bands, ABBA input pair) -> post SC
averaging caps (right zone) -> vout. Bias gen + serpentine resistors in
centre strip; Rnb horizontal bottom-left; Riso beside swap band.

Geometry primitives adapted from mission115 gen115.py (finger_row bands,
M3 bus channel, M4 spine/trunk column; mission115 not modified).
MIM (option B, 4LM): bottom plate M3 = fusetop+0.6 enc, top plate M4 =
fusetop size, fusetop(75,0), cap_mk(117,5)=bottom size, mim_l_mk(117,10)
strip, VIA3 sea on top plate. All cap bottoms = vss (M3 strap to vss
trunk); cap top signal exits on M4 tab -> VIA3/M3 pad -> VIA2 -> M2 strap
(under neighbouring bottom plates) -> channel track -> band bus (cs/cq)
or trunk column (vnotch/vbuf/vout).
Resistors: ppolyf_u_3k = poly+sab+res_mk(110,5)+resistor marker(62,0),
pplus end caps, bulk sub=vss (LVS poly_res=3k); Riso ppolyf_u in nwell
bulk=vdd (gen115 geometry).
Writes bg118_notchbuf.gds, bg118_notchbuf_augmented.spice, info json.
"""
import json, pathlib, itertools
import klayout.db as db

M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), SAB=(49,0), RESMK=(110,5),
    RESISTOR=(62,0), DIODEMK=(115,5), LVPWELL=(204,0), FUSE=(75,0), CAPMK=(117,5), MIMLMK=(117,10),
    M4LBL=(46,10)).items()}
core = ly.create_cell('BG118_NOTCHBUF')

def box(layer, x, y, w, h):
    assert w > 0 and h > 0, (layer, x, y, w, h)
    core.shapes(L[layer]).insert(db.Box(round(x*1000), round(y*1000),
                                         round((x+w)*1000), round((y+h)*1000)))
def contact(cx, cy): box('CONT', cx-0.11, cy-0.11, 0.22, 0.22)
def via(layer, cx, cy): box(layer, cx-0.13, cy-0.13, 0.26, 0.26)

# routing rect registry for same-layer diff-net overlap/spacing self-check
REG = []  # (net, layer, x1, y1, x2, y2)
def rbox(net, layer, x, y, w, h):
    box(layer, x, y, w, h)
    if layer in ('M2', 'M3', 'M4'):
        REG.append((net, layer, x, y, x+w, y+h))

PINS = ['vdd','vss','vrefA','vrefB','vout','vnotch','vbuf',
        'cks1','cks2','cks3','cksb1','cksb2','cksb3','cksh','ckshb',
        'bch','bchb','ckq1','ckq2','ckqb1','ckqb2','ckqh','ckqhb']
INTERNAL = ['csA1','csA2','csA3','csB1','csB2','csB3','cq1','cq2',
            'nt','d1','d2','nd1','nd2','e1','e2','nb','no','na',
            'pb_tail','pb_fold','nb_cascn','nx','vbuf_b']
NETS = PINS + INTERNAL
EXTERNAL = set(PINS)

# ---- finger row (adapted gen115): fingers [(dev,Wf)], devnets dev->(s,d,g),
# taps [(a,b,bulknet)] groups. Returns (width, terms, Wmax). ----
def finger_row(Lg, pmos, x0, y0, fingers, devnets, taps):
    pitch = Lg + 2.35; Wmax = max(w for _, w in fingers)
    goff = [gi*5.2 for gi in range(len(taps))]
    def fx(i):
        gi = max(g for g, (a, b, tn) in enumerate(taps) if a <= i)
        return x0 + i*pitch + goff[gi]
    fxs = [fx(i) for i in range(len(fingers))]
    aw = fxs[-1] + Lg + 2.0 - x0
    for gi, (a, b, tn) in enumerate(taps):
        gx0, gx1 = fxs[a], fxs[b-1] + Lg + 2.0
        if pmos:
            box('NWELL', gx0-2, y0-4.2, (gx1-gx0)+4, Wmax+8.2)
            box('PPLUS', gx0-1, y0-1, (gx1-gx0)+2, Wmax+2)
        else:
            box('NPLUS', gx0-1, y0-1, (gx1-gx0)+2, Wmax+2)
        box('COMP', gx0, y0-3.2, gx1-gx0, 1.0)
        box('NPLUS' if pmos else 'PPLUS', gx0-0.4, y0-3.6, (gx1-gx0)+0.8, 1.8)
        box('M1', gx0, y0-3.05, gx1-gx0, 0.7)
        x = gx0 + 1.0
        while x < gx1 - 0.5:
            contact(x, y0-2.7); x += 4.0
    terms = {}
    for (dev, Wf), fx_ in zip(fingers, fxs):
        s, d, g = devnets[dev]
        if Wf < 2.0:
            # small-W TG finger: compact pads with DRC spacing (M1/CO/V1)
            box('COMP', fx_, y0, Lg+2.0, Wf)
            box('POLY', fx_+1.0, y0-0.6, Lg, Wf+1.5)
            cy = y0 + Wf/2
            contact(fx_+0.5, cy); contact(fx_+Lg+1.5, cy)
            box('M1', fx_+0.25, cy-0.3, 0.5, 0.6)
            box('M1', fx_+Lg+1.25, cy-0.3, 0.5, 0.6)
            contact(fx_+1.0+Lg/2, y0+Wf+0.55)
            box('M1', fx_+1.0+Lg/2-0.25, y0+Wf+0.3, 0.5, 0.5)
            terms.setdefault(s, []).append((fx_+0.5, cy))
            terms.setdefault(d, []).append((fx_+Lg+1.5, cy))
            terms.setdefault(g, []).append((fx_+1.0+Lg/2, y0+Wf+0.55))
            continue
        box('COMP', fx_, y0, Lg+2.0, Wf)
        box('POLY', fx_+1.0, y0-0.6, Lg, Wf+1.2)
        cys = []; cy = y0 + 1.0
        while cy < y0 + Wf - 0.4:
            cys.append(cy); cy += 3.9
        if not cys: cys = [y0 + Wf/2]
        for cy in cys:
            contact(fx_+0.5, cy); contact(fx_+Lg+1.5, cy)
        box('M1', fx_+0.25, y0+0.4, 0.5, Wf-0.8)
        box('M1', fx_+Lg+1.25, y0+0.4, 0.5, Wf-0.8)
        contact(fx_+1.0+Lg/2, y0+Wf+0.36)
        box('M1', fx_+0.8, y0+Wf+0.1, Lg+0.4, 0.5)
        terms.setdefault(s, []).append((fx_+0.5, y0+Wf-1.0))
        terms.setdefault(d, []).append((fx_+Lg+1.5, y0+Wf-1.0))
        terms.setdefault(g, []).append((fx_+1.0+Lg/2, y0+Wf+0.36))
    for gi, (a, b, tn) in enumerate(taps):
        tx = fxs[a] - 1.5
        box('M1', tx-0.5, y0-3.05, fxs[a]-(tx-0.5), 0.7)
        terms.setdefault(tn, []).append((tx, y0-2.7))
    return aw, terms, Wmax

def row_width(Lg, fingers, taps):
    return (len(fingers)-1)*(Lg+2.35) + (len(taps)-1)*5.2 + Lg + 2.0
def rep(dev, n, W): return [(dev, W)]*n

info = {'rows': {}, 'bands': {}, 'caps': {}, 'resistors': {}}
MOS_X = 138.0
bands = []  # dict name,y0,terms,buses,ch_y,top
def place_band(name, y0, rows):
    """rows: [(x_off, Lg, pmos, fingers, devnets, taps-or-None)] shared channel."""
    terms = {}; Wmax = 0
    for ri, (xoff, Lg, pmos, fingers, devnets, taps) in enumerate(rows):
        if taps is None: taps = [(0, len(fingers), devnets['_tap'])]
        aw, t, Wm = finger_row(Lg, pmos, MOS_X+xoff, y0, fingers, devnets, taps)
        Wmax = max(Wmax, Wm)
        for n, ts in t.items(): terms.setdefault(n, []).extend(ts)
        info['rows'][f'{name}.{ri}'] = dict(L=Lg, fingers=len(fingers),
            w_um=round(aw, 1), x=round(MOS_X+xoff, 1), y=round(y0, 1))
    ch_y = y0 + Wmax + 1.6
    nets = sorted(terms, key=lambda n: NETS.index(n))
    buses = {net: ch_y + ti*0.9 for ti, net in enumerate(nets)}
    top = ch_y + len(nets)*0.9 + 1.0
    bands.append(dict(name=name, y0=y0, terms=terms, buses=buses,
                      ch_y=ch_y, top=top, Wmax=Wmax))
    info['bands'][name] = dict(y=round(y0, 1), top=round(top, 1),
                               nets=len(nets), Wmax=Wmax)
    return top + 4.5  # clear next band tap strip / nwell

# ================= MOS bands (bottom -> top) =================
y = 16.0
# FOLD: mnf1/mnf2 ABBA interleave + bias centre, mbnref
fold_f = [('DUM',20)] + [(d,20) for d in
    ['mnf1','mnf2','mnf2','mnf1','mnf1','mbnr','mbnref','mnf2','mnf2','mnf1','mnf1','mnf2']] + [('DUM',20)]
# counts: mnf1 x5? list: mnf1 at 0,3,4,9,10 =5 ; mnf2 at1,2,7,8,11=5 good
y = place_band('FOLD', y, [(0, 4.0, False, fold_f,
    {'mnf1':('vss','d1','pb_fold'), 'mnf2':('vss','d2','pb_fold'),
     'mbnr':('vss','pb_fold','pb_fold'), 'mbnref':('vss','nx','pb_fold'),
     'DUM':('vss','vss','vss'), '_tap':'vss'}, None)])
# CASC A/B: mnc + mbncs half each
for tag, nd, e in (('CASCA','nd1','e1'), ('CASCB','nd2','e2')):
    f = [('DUMa',20),('mnc',20),('DUMa',20),('DUMb',20)] + rep('mbncs',2,20) + [('DUMb',20)]
    y = place_band(tag, y, [(0, 8.0, False, f,
        {'mnc':(nd,e,'nb_cascn'), 'mbncs':('nx','nb_cascn','nb_cascn'),
         'DUMa':('vss','vss','vss'), 'DUMb':('vss','vss','vss')},
        [(0,3,'vss'),(3,7,'vss')])])
# SWAP + POST TG N/P side by side
swap_f = [(d,10) for d in ['cb1','cb2','cb3','cb4','co1','co2','co3','co4']] + \
         [('cbd1',5),('cbd2',5),('DUM',10)]
swap_dev = {'cb1':('nd1','d1','bch'), 'cb2':('nd1','d2','bchb'),
            'cb3':('nd2','d2','bch'), 'cb4':('nd2','d1','bchb'),
            'co1':('na','e1','bch'), 'co2':('na','e2','bchb'),
            'co3':('vbuf_b','e2','bch'), 'co4':('vbuf_b','e1','bchb'),
            'cbd1':('d1','d1','bchb'), 'cbd2':('d2','d2','bchb'),
            'DUM':('vss','vss','vss'), '_tap':'vss'}
def post_row(pmos):
    f = [('DUM', 2 if pmos else 1)]
    dev = {'DUM': ('vdd','vdd','vdd') if pmos else ('vss','vss','vss'),
           '_tap': 'vdd' if pmos else 'vss'}
    for i in (1,2):
        if pmos:
            f += [(f'qs{i}',2),(f'qh{i}',2),(f'qds{i}',1),(f'qdh{i}',1)]
            dev[f'qs{i}'] = ('vbuf',f'cq{i}',f'ckqb{i}')
            dev[f'qh{i}'] = (f'cq{i}','vout','ckqhb')
            dev[f'qds{i}'] = (f'cq{i}',f'cq{i}',f'ckq{i}')
            dev[f'qdh{i}'] = ('vout','vout','ckqh')
        else:
            f += [(f'qs{i}',1),(f'qh{i}',1),(f'qds{i}',0.5),(f'qdh{i}',0.5)]
            dev[f'qs{i}'] = ('vbuf',f'cq{i}',f'ckq{i}')
            dev[f'qh{i}'] = (f'cq{i}','vout','ckqh')
            dev[f'qds{i}'] = (f'cq{i}',f'cq{i}',f'ckqb{i}')
            dev[f'qdh{i}'] = ('vout','vout','ckqhb')
    f += [('DUM', 2 if pmos else 1)]
    return f, dev
pn_f, pn_dev = post_row(False); pp_f, pp_dev = post_row(True)
y = place_band('SWAP_POST', y, [(0,0.5,False,swap_f,swap_dev,None),
                                (36,0.5,False,pn_f,pn_dev,None),
                                (72,0.5,True,pp_f,pp_dev,None)])
# Notch TG per core: N row + P row side by side
def tg_rows(tag):
    nf = [('DUM',2)]; ndev = {'DUM':('vss','vss','vss'), '_tap':'vss'}
    pf = [('DUM',4)]; pdev = {'DUM':('vdd','vdd','vdd'), '_tap':'vdd'}
    for i in (1,2,3):
        cs = f'cs{tag}{i}'; vr = f'vref{tag}'
        nf += [(f's{i}',2),(f'h{i}',2),(f'ds{i}',1),(f'dh{i}',1)]
        ndev[f's{i}'] = (vr,cs,f'cks{i}'); ndev[f'h{i}'] = (cs,'vnotch','cksh')
        ndev[f'ds{i}'] = (cs,cs,f'cksb{i}'); ndev[f'dh{i}'] = ('vnotch','vnotch','ckshb')
        pf += [(f's{i}',4),(f'h{i}',4),(f'ds{i}',2),(f'dh{i}',2)]
        pdev[f's{i}'] = (vr,cs,f'cksb{i}'); pdev[f'h{i}'] = (cs,'vnotch','ckshb')
        pdev[f'ds{i}'] = (cs,cs,f'cks{i}'); pdev[f'dh{i}'] = ('vnotch','vnotch','cksh')
    nf += [('DUM',2)]; pf += [('DUM',4)]
    return nf, ndev, pf, pdev
for tag in ('A','B'):
    nf, ndev, pf, pdev = tg_rows(tag)
    y = place_band(f'TG_{tag}', y, [(0,0.5,False,nf,ndev,None),
                                    (46,0.5,True,pf,pdev,None)])
# Input pair ABBA, two rows mirrored (common centroid between rows)
pair_dev = {'mp1':('nt','d1','vnotch'), 'mp2':('nt','d2','vbuf'),
            'DUM':('nt','nt','nt'), '_tap':'nt'}
seq1 = ['mp1','mp2','mp2','mp1']*3
seq2 = ['mp2','mp1','mp1','mp2']*3
for nm, seq in (('PAIR2',seq2), ('PAIR1',seq1)):
    y = place_band(nm, y, [(0,4.0,True,
        [('DUM',20)]+[(d,20) for d in seq]+[('DUM',20)], pair_dev, None)])
# Tail + mirror ref/out + bias p
tail_f = [('DUM',20)] + rep('mtail',4,20) + [('mpref',20),('mpout',20),('mbpr',20)] \
         + rep('mtail',4,20) + [('DUM',20)]
y = place_band('TAILMIR', y, [(0,4.0,True,tail_f,
    {'mtail':('vdd','nt','pb_tail'), 'mpref':('vdd','nb','nb'),
     'mpout':('vdd','no','nb'), 'mbpr':('vdd','pb_tail','pb_tail'),
     'DUM':('vdd','vdd','vdd'), '_tap':'vdd'}, None)])
# Cascode mirror load L8, split wells nb / no
mpc_f = [('DUMa',20)] + rep('mpc1',3,20) + [('DUMa',20),('DUMb',20)] \
        + rep('mpc2',3,20) + [('DUMb',20)]
y = place_band('MPC', y, [(0,8.0,True,mpc_f,
    {'mpc1':('nb','na','na'), 'mpc2':('no','vbuf_b','na'),
     'DUMa':('nb','nb','nb'), 'DUMb':('no','no','no')},
    [(0,5,'nb'),(5,10,'no')])])
MOS_TOP = y
band_by_name = {b['name']: b for b in bands}

# ================= caps =================
# (name, signal net, x, y, w, h, tab_dir) tab_dir +1 east / -1 west
CAPS = []
# Cs checkerboard A/B, cols x=12,70 rows y=48,102,156 (50x50)
cs_pos = [('csA1',12,48),('csB1',70,48),('csB2',12,102),
          ('csA2',70,102),('csA3',12,156),('csB3',70,156)]
for nm, cx, cy in cs_pos:
    CAPS.append((nm, nm, cx, cy, 50, 50, +1,
                 -9 if cx < 20 else (12 if cy > 150 else 9)))
CAPS.append(('Chold','vnotch',12,214,100,100,+1,0))
# right caps x set after trunk width known; placeholder relative
RCAPS = [('Chold2','vout',0,16,100,100,-1,0),
         ('Cq1','cq1',0,124,50,100,-1,-6),
         ('Cq2','cq2',58,124,50,100,-1,6),
         ('Cdec','vbuf',0,232,100,100,-1,0)]

def draw_cap(name, net, x, y, w, h, tab_dir, off=0):
    # bottom plate M3 +0.6, cap_mk same, fusetop/top M4 exact, mim_l_mk strip
    rbox('vss','M3', x-0.6, y-0.6, w+1.2, h+1.2)
    box('CAPMK', x-0.6, y-0.6, w+1.2, h+1.2)
    box('FUSE', x, y, w, h)
    rbox(net,'M4', x, y, w, h)
    box('MIMLMK', x, y, w, 0.1)
    # VIA3 sea on top plate, pitch 2.5 inset 1.0
    vx = x + 1.0
    while vx < x + w - 0.5:
        vy = y + 1.0
        while vy < y + h - 0.5:
            via('VIA3', vx, vy); vy += 2.5
        vx += 2.5
    cy = y + h/2 + off
    if tab_dir > 0:
        tab_x1 = x + w + 8 if w == 50 and x < 20 else x + w + 8
        # west Cs cap: tab only into col gap (to x+56); east/Chold: +8
        if w == 50 and x < 20: tab_x1 = x + w + 6
        rbox(net,'M4', x+w-1, cy-1, tab_x1-(x+w-1), 2)
        via_x = tab_x1 - 1.5 if w == 50 and x < 20 else x + w + 4
        via('VIA3', via_x, cy)
        rbox(net,'M3', via_x-1.1, cy-0.4, 2.2, 0.8)
        via('VIA2', via_x, cy)
        info['caps'][name] = dict(net=net, x=x, y=y, w=w, h=h,
                                  via=(via_x, cy), tab_dir=tab_dir)
    else:
        tab_x0 = x - 8
        if w == 50 and x > 0 and name == 'Cq2': tab_x0 = x - 6
        rbox(net,'M4', tab_x0, cy-1, (x+1)-tab_x0, 2)
        via_x = tab_x0 + 2.5 if name == 'Cq2' else x - 4
        via('VIA3', via_x, cy)
        rbox(net,'M3', via_x-1.1, cy-0.4, 2.2, 0.8)
        via('VIA2', via_x, cy)
        info['caps'][name] = dict(net=net, x=x, y=y, w=w, h=h,
                                  via=(via_x, cy), tab_dir=tab_dir)
for c in CAPS: draw_cap(*c)

# ================= resistors =================
def res_seg_h(x, y, seg_len, W, kind):
    """Horizontal segment, res_mk x..x+seg_len, y..y+W. Returns pad centres."""
    box('POLY', x-0.64, y, seg_len+1.28, W)
    box('SAB', x-0.1, y-0.28, seg_len+0.2, W+0.56)
    box('RESMK', x, y, seg_len, W)
    if kind == '3k':
        box('RESISTOR', x-1.04, y-0.4, seg_len+2.08, W+0.8)
        for ex in (x-0.64-0.18, x+seg_len+0.64-0.64):
            box('PPLUS', ex, y-0.18, 0.82, W+0.36)
    else:  # ppolyf_u low (gen115 style)
        box('PPLUS', x-2.0, y-0.4, seg_len+4.0, W+0.8)
    pads = []
    for px in (x-0.46, x+seg_len+0.46):
        contact(px, y+W/2)
        box('M1', px-0.45, y+W/2-0.45, 0.9, 0.9)
        pads.append((px, y+W/2))
    return pads

def res_array_h(name, x, y, seg_len, W, nseg, kind, pitch=3.2):
    seg_lens = seg_len if isinstance(seg_len, list) else [seg_len]*nseg
    """Serpentine, seg0 bottom start east. Even nseg -> both ends east.
    Returns (endA_east_bottom, endB_east_top, top_y)."""
    pads = []
    for i in range(nseg):
        pads.append(res_seg_h(x, y+i*pitch, seg_lens[i], W, kind))
    for i in range(nseg-1):
        # U-turn at west if i even (seg i east->west), east if i odd
        px = pads[i][0][0] if i % 2 == 0 else pads[i][1][0]
        y1, y2 = pads[i][0][1], pads[i+1][0][1]
        box('M1', px-0.45, y1-0.45, 0.9, (y2-y1)+0.9)
    info['resistors'][name] = dict(x=x, y=y, seg_len=seg_len, W=W,
                                   nseg=nseg, kind=kind, pitch=pitch)
    return pads[0][1], pads[-1][1], y + nseg*pitch

# Rnb 443 = 6 seg x 73.833 W1, bottom-left, dummy segs below/above tied vss
rnb_a, rnb_b, _ = res_array_h('Rnb', 16, 17.2, [73.8]*5+[74.0], 1, 6, '3k')
for dy in (14.0, 17.2+6*3.2):
    p = res_seg_h(16, dy, 73.8, 1, '3k')
    box('M1', 13.05, p[0][1]-0.45, p[1][0]-13.05+0.45, 0.9)  # dummy short
box('M1', 13.05, 10.65, 1.4, 37.35-10.65)  # dummy tie column to ptap vss
# ptap strip below Rnb array tied vss (substrate), M1 strap east to channel
box('COMP', 14, 10.5, 80, 1.0); box('PPLUS', 13.6, 10.1, 80.8, 1.8)
box('M1', 14, 10.65, 80, 0.7)
xx = 15.0
while xx < 92: contact(xx, 11.0); xx += 6.0

def res_seg_v(x, y, seg_len, W, kind):
    """Vertical segment res_mk x..x+W, y..y+seg_len."""
    box('POLY', x, y-0.64, W, seg_len+1.28)
    box('SAB', x-0.28, y-0.1, W+0.56, seg_len+0.2)
    box('RESMK', x, y, W, seg_len)
    if kind == '3k':
        box('RESISTOR', x-0.4, y-1.04, W+0.8, seg_len+2.08)
        for ey in (y-0.82, y+seg_len-0.0):
            box('PPLUS', x-0.18, ey, W+0.36, 0.82)
    pads = []
    for py in (y-0.46, y+seg_len+0.46):
        contact(x+W/2, py)
        box('M1', x+W/2-0.45, py-0.45, 0.9, 0.9)
        pads.append((x+W/2, py))
    return pads

# Vertical strip: dum | Rpb 4col | dum | Rnb2 4col | dum, seg 212.5 W1 pitch3.0
RES_X = 256.0; RES_Y = 62.0; SEG_V = 212.5
col_pads = {}
cols = [('dumL', None), ('Rpb', 0), ('Rpb', 1), ('Rpb', 2), ('Rpb', 3),
        ('dumM', None), ('Rnb2', 0), ('Rnb2', 1), ('Rnb2', 2), ('Rnb2', 3),
        ('dumR', None)]
for ci, (nm, k) in enumerate(cols):
    cx = RES_X + ci*3.0
    p = res_seg_v(cx, RES_Y, SEG_V, 1, '3k')
    col_pads.setdefault(nm, []).append(p)
    if k is None:  # dummy shorted vss
        box('M1', p[0][0]-0.45, p[0][1]-0.45, 0.9, p[1][1]-p[0][1]+0.9)
for nm in ('Rpb', 'Rnb2'):
    ps = col_pads[nm]
    for i in range(3):
        # serpentine: col0 bottom->top, U-turn top, col1 top->bottom, ...
        py = ps[i][1][1] if i % 2 == 0 else ps[i][0][1]
        x1, x2 = ps[i][0][0], ps[i+1][0][0]
        box('M1', x1-0.45, py-0.45, (x2-x1)+0.9, 0.9)
    info['resistors'][nm] = dict(x=RES_X, y=RES_Y, seg_len=SEG_V, W=1,
                                 nseg=4, kind='3k', pitch=3.0)
# ends (bottom): Rpb col0 bottom = pb_tail, col3 bottom = vss
#                Rnb2 col0 bottom = vdd,  col3 bottom = pb_fold
res_ends = {'pb_tail': col_pads['Rpb'][0][0], 'vss_rpb': col_pads['Rpb'][3][0],
            'vdd_rnb2': col_pads['Rnb2'][0][0], 'pb_fold': col_pads['Rnb2'][3][0]}
# ptap strip below vertical arrays
box('COMP', RES_X-2, RES_Y-8.5, 36, 1.0)
box('PPLUS', RES_X-2.4, RES_Y-8.9, 36.8, 1.8)
box('M1', RES_X-2, RES_Y-8.35, 36, 0.7)
xx = RES_X - 1
while xx < RES_X + 33: contact(xx, RES_Y-8.0); xx += 6.0
# dummy col bottoms strap to ptap (M1 verticals at dummy col x)
for nm in ('dumL', 'dumM', 'dumR'):
    px, py = col_pads[nm][0][0]
    box('M1', px-0.45, RES_Y-8.35, 0.9, py-(RES_Y-8.35)+0.45)

# Riso ppolyf_u W2 L17.1 vertical beside SWAP_POST band, nwell bulk vdd
riso_x = MOS_X + 106.0; riso_y = band_by_name['SWAP_POST']['y0'] + 2.0
box('NWELL', riso_x-4.5, riso_y-4.5, 11, 17.1+9)
# ntap column west in nwell
box('COMP', riso_x-3.5, riso_y-3.5, 1.0, 17.1+7)
box('NPLUS', riso_x-3.9, riso_y-3.9, 1.8, 17.1+7.8)
box('M1', riso_x-3.5, riso_y-3.5, 1.0, 17.1+7)
yy = riso_y - 2.5
while yy < riso_y + 17.1 + 3: contact(riso_x-3.0, yy); yy += 5.0
# active seg + dummy segs east/west tied vdd
def riso_seg(sx, dummy=False):
    box('POLY', sx, riso_y-1.6, 2, 17.1+3.2)
    box('PPLUS', sx-0.4, riso_y-2.0, 2.8, 17.1+4.0)
    box('SAB', sx-0.28, riso_y, 2.56, 17.1)
    box('RESMK', sx, riso_y, 2, 17.1)
    pads = []
    for py in (riso_y-0.8, riso_y+17.1+0.8):
        contact(sx+1, py); box('M1', sx+0.55, py-0.45, 0.9, 0.9)
        pads.append((sx+1, py))
    if dummy:
        box('M1', sx+0.55, riso_y-3.5, 0.9, pads[1][1]-(riso_y-3.5)+0.45)
    return pads
riso_dum1 = riso_seg(riso_x-1.5, dummy=True)
riso_pads = riso_seg(riso_x+3.0)
info['resistors']['Riso'] = dict(x=riso_x+3.0, y=riso_y, seg_len=17.1, W=2,
                                 nseg=1, kind='ppolyf_u', pitch=None)
# dummy + ntap tied vdd: M1 strap bottom
box('M1', riso_x-3.5, riso_y-3.5, 8.5, 0.9)

print('bands top', MOS_TOP, {b['name']: round(b['top'],1) for b in bands})

# ================= routing =================
# dest gap ys (above a band channel, below next band taps): no M2 stubs there
gap_y = {b['name']: b['top'] + 0.2 for b in bands}
# cap/resistor dest definitions: net -> (kind, dest_y, band-or-None)
# cs/cq join band bus; vnotch/vbuf/vout + resistor ends join trunk at gap y
cap_dest = {}
for nm, cx, cy in cs_pos:
    tag = nm[2]
    cap_dest[nm] = ('bus', band_by_name[f'TG_{tag}']['buses'][nm], f'TG_{tag}')
cap_dest['vnotch'] = ('trunk', gap_y['PAIR1'], None)
cap_dest['vbuf'] = ('trunk', gap_y['TAILMIR'], None)
cap_dest['vout'] = ('trunk', gap_y['SWAP_POST']+4.2, None)
cap_dest['cq1'] = ('bus', band_by_name['SWAP_POST']['buses']['cq1'], 'SWAP_POST')
cap_dest['cq2'] = ('bus', band_by_name['SWAP_POST']['buses']['cq2'], 'SWAP_POST')

# trunk nets: external, or in >1 band, or cap/resistor trunk dest
band_count = {}
for b in bands:
    for n in b['terms']: band_count[n] = band_count.get(n, 0) + 1
trunk_nets = set()
for n in NETS:
    if n in EXTERNAL or band_count.get(n, 0) > 1: trunk_nets.add(n)
trunk_nets |= {'vnotch','vbuf','vout','pb_tail','pb_fold','nb_cascn','vdd','vss'}
# spans
TOPY = max(b['top'] for b in bands) + 8.0
spans = {}
for n in trunk_nets:
    ys = [b['buses'][n] for b in bands if n in b['buses']]
    if n in cap_dest and cap_dest[n][0] == 'trunk': ys.append(cap_dest[n][1])
    dest_dy = {'vss':8.6,'nb_cascn':10.0,'vdd':11.4,'pb_tail':47.5,
               'pb_fold':51.7}
    if n in dest_dy: ys.append(dest_dy[n])
    if n in ('vbuf_b','vbuf'): ys.append(gap_y['SWAP_POST']+1.4)  # Riso dest
    lo = min(ys) if ys else gap_y['FOLD']
    hi = max(ys) if ys else gap_y['FOLD']
    if n == 'vss': lo = 6.0  # trunk extension to guard tie
    if n in EXTERNAL: hi = TOPY
    spans[n] = (lo-0.45, hi+0.45)
tracks = []; trunk_track = {}
for n in sorted(spans, key=lambda n: (spans[n][0], NETS.index(n))):
    lo, hi = spans[n]
    for ti, tr in enumerate(tracks):
        if all(hi < o[0] or lo > o[1] for o in tr):
            tr.append((lo, hi)); trunk_track[n] = ti; break
    else:
        tracks.append([(lo, hi)]); trunk_track[n] = len(tracks)-1
NTRACK = len(tracks)
TRUNK_X0 = 296.0
trunk_cx = {n: TRUNK_X0 + 0.5 + trunk_track[n]*1.0 for n in trunk_track}
TRUNK_X1 = TRUNK_X0 + NTRACK*1.0
info['trunk_tracks'] = NTRACK
info['trunk_x'] = [TRUNK_X0, round(TRUNK_X1,1)]

# right caps now placed east of trunk + channel
RCAP_X = TRUNK_X1 + 14.0
for nm, net, rx, ry, w, h, td, off in RCAPS:
    draw_cap(nm, net, RCAP_X+rx, ry, w, h, td, off)
RIGHT_X1 = RCAP_X + 108.0

# band buses + stubs
for b in bands:
    terms, buses = b['terms'], b['buses']
    offsets = {}; byx = {}
    for net, ts in terms.items():
        for tx, ty in ts: byx.setdefault(round(tx,2), []).append((net, tx, ty))
    for gx, grp in byx.items():
        if len({g[0] for g in grp}) > 1:
            for k, (net, tx, ty) in enumerate(sorted(grp, key=lambda g: -g[2])):
                offsets[(net, round(tx,2), round(ty,2))] = \
                    [0, 0.75, -0.75, 1.5, -1.5, 2.25, -2.25][k % 7]
    for net, ts in terms.items():
        by = buses[net]; xs = [t[0] for t in ts]
        bx0 = min(xs) - 2.5; bx1 = max(xs) + 2.5
        if net in trunk_cx:
            bx1 = max(bx1, trunk_cx[net] + 0.3)
        if net.startswith('cs'):
            bx0 = 122.0  # west to left channel via tracks
        if net.startswith('cq'):
            bx1 = max(bx1, TRUNK_X1 + 12.0)  # east to right channel tracks
        rbox(net, 'M3', bx0, by-0.275, bx1-bx0, 0.55)
        if net in trunk_cx:
            via('VIA3', trunk_cx[net], by)
        for tx, ty in ts:
            off = offsets.get((net, round(tx,2), round(ty,2)), 0.0); sx = tx + off
            via('VIA1', sx, ty)
            ylo, yhi = min(ty, by), max(ty, by)
            rbox(net, 'M2', sx-0.2, ylo-0.25, 0.4, (yhi+0.25)-(ylo-0.25))
            via('VIA2', sx, by)
# trunks + pin labels
for n, (lo, hi) in spans.items():
    rbox(n, 'M4', trunk_cx[n]-0.25, lo, 0.5, hi-lo)
    if n in EXTERNAL:
        core.shapes(L['M4LBL']).insert(db.Text(n, db.Trans(
            db.Vector(round(trunk_cx[n]*1000), round((hi-0.5)*1000)))))

# ---- M2 strap routing with channel tracks, crossing-free assignment search
def strap_segments(src, track_x, dest):
    (sx, sy), (dx, dy) = src, dest
    if dx is None:  # bus dest: via at (track_x, dy)
        return [((sx, sy), (track_x, sy)), ((track_x, sy), (track_x, dy))]
    return [((sx, sy), (track_x, sy)), ((track_x, sy), (track_x, dy)),
            ((track_x, dy), (dx, dy))]
def seg_cross(a, b):
    (x1,y1),(x2,y2) = a; (x3,y3),(x4,y4) = b
    # axis-aligned; proper crossing or collinear overlap (diff nets)
    if y1 == y2 and y3 == y4:
        return y1 == y3 and max(min(x1,x2),min(x3,x4)) < min(max(x1,x2),max(x3,x4))
    if x1 == x2 and x3 == x4:
        return x1 == x3 and max(min(y1,y2),min(y3,y4)) < min(max(y1,y2),max(y3,y4))
    if y1 == y2:  # a horiz, b vert
        return min(x1,x2) < x3 < max(x1,x2) and min(y3,y4) < y1 < max(y3,y4)
    return min(x3,x4) < x1 < max(x3,x4) and min(y1,y2) < y3 < max(y1,y2)
def route_group(items, track_xs):
    """items: [(net, src, dest)] assign track_xs permutation, zero crossings
    among group (M2). Returns {net: track_x}. Brute force if <=8 items."""
    best = None
    for perm in itertools.permutations(track_xs, len(items)):
        segs = {net: strap_segments(src, tx, dest)
                for (net, src, dest), tx in zip(items, perm)}
        bad = 0
        for (n1, s1), (n2, s2) in itertools.combinations(segs.items(), 2):
            if n1 == n2: continue
            for a in s1:
                for bb in s2:
                    if seg_cross(a, bb): bad += 1
        if best is None or bad < best[0]:
            best = (bad, {net: tx for (net, _, _), tx in zip(items, perm)})
            if bad == 0: break
    assert best[0] == 0, (items, best)
    return best[1]
def draw_strap(net, src, track_x, dest, dest_via='trunk'):
    (sx, sy), (dx, dy) = src, dest
    if dx is None: dx = track_x
    for (x1,y1),(x2,y2) in strap_segments(src, track_x, dest):
        if x1 == x2 and y1 == y2: continue
        rbox(net,'M2', min(x1,x2)-0.4, min(y1,y2)-0.4,
             abs(x2-x1)+0.8, abs(y2-y1)+0.8)
    if dest_via == 'trunk':
        rbox(net,'M3', dx-0.55, dy-0.4, 1.1, 0.8)
        via('VIA2', dx, dy); via('VIA3', dx, dy)
    elif dest_via == 'bus':
        via('VIA2', dx, dy)

# left cap signal straps: channel tracks x=124..132 step1.4 (7 tracks)
left_items = []
for nm in ['csA1','csB1','csB2','csA2','csA3','csB3']:
    kind, dy, band = cap_dest[nm]
    left_items.append((nm, info['caps'][nm]['via'], (None, dy)))
left_items.append(('vnotch', info['caps']['Chold']['via'],
                   (trunk_cx['vnotch'], cap_dest['vnotch'][1])))
left_tracks = route_group(left_items, [124.0+i*1.4 for i in range(7)])
for net, src, dest in left_items:
    draw_strap(net, src, left_tracks[net], dest,
               'bus' if net.startswith('cs') else 'trunk')
# Rnb ends + ptap vss -> trunk, staggered dest dy slots below resistor slots
left_res_items = [('vss', (92.0, 11.0), (trunk_cx['vss'], 8.6)),
                  ('nb_cascn', rnb_a, (trunk_cx['nb_cascn'], 10.0)),
                  ('vdd', rnb_b, (trunk_cx['vdd'], 11.4))]
via('VIA1', 92.0, 11.0); via('VIA1', rnb_a[0], rnb_a[1]); via('VIA1', rnb_b[0], rnb_b[1])
lr_tracks = route_group(left_res_items, [131.8, 133.4, 134.8])
for net, src, dest in left_res_items:
    draw_strap(net, src, lr_tracks[net], dest, 'trunk')

# right cap signal straps: channel tracks east of trunk
rch = [TRUNK_X1 + 4.0 + i*1.4 for i in range(5)]
right_items = [
    ('vout', info['caps']['Chold2']['via'], (trunk_cx['vout'], cap_dest['vout'][1])),
    ('cq1', info['caps']['Cq1']['via'], (None, cap_dest['cq1'][1])),
    ('cq2', info['caps']['Cq2']['via'], (None, cap_dest['cq2'][1])),
    ('vbuf', info['caps']['Cdec']['via'], (trunk_cx['vbuf'], cap_dest['vbuf'][1])),
]
right_tracks = route_group(right_items, rch)
for net, src, dest in right_items:
    draw_strap(net, src, right_tracks[net], dest,
               'bus' if net.startswith('cq') else 'trunk')

# vertical resistor ends -> trunk at FOLD gap (M2 south then east/west)
# tracks in resistor strip south channel x offsets per end
res_route = [('pb_tail', res_ends['pb_tail']), ('vss', res_ends['vss_rpb']),
             ('vdd', res_ends['vdd_rnb2']), ('pb_fold', res_ends['pb_fold'])]
for k, (net, pad) in enumerate(res_route):
    via('VIA1', pad[0], pad[1])
    # vertical down to dest y in own x column (pad x), then horizontal to trunk:
    # horizontals at staggered y to avoid crossing other verticals
    dy = 47.5 + k*1.4
    rbox(net,'M2', pad[0]-0.4, dy-0.4, 0.8, pad[1]-dy+0.8)
    rbox(net,'M2', min(pad[0], trunk_cx[net])-0.4, dy-0.4,
         abs(trunk_cx[net]-pad[0])+0.8, 0.8)
    rbox(net,'M3', trunk_cx[net]-0.55, dy-0.4, 1.1, 0.8)
    via('VIA2', trunk_cx[net], dy); via('VIA3', trunk_cx[net], dy)
# ptap strip vss tie -> vss trunk at dy slot above resistor slots
via('VIA1', RES_X+32, RES_Y-8.0)
dy = 53.1
rbox('vss','M2', RES_X+32-0.4, dy-0.4, 0.8, (RES_Y-8.0)-dy+0.8)
rbox('vss','M2', min(RES_X+32, trunk_cx['vss'])-0.4, dy-0.4,
     abs(trunk_cx['vss']-(RES_X+32))+0.8, 0.8)
rbox('vss','M3', trunk_cx['vss']-0.55, dy-0.4, 1.1, 0.8)
via('VIA2', trunk_cx['vss'], dy); via('VIA3', trunk_cx['vss'], dy)

# Riso ends + dummy/ntap vdd -> trunk at SWAP_POST gap, staggered columns/dy
riso_route = [('vbuf_b', riso_pads[0], 293.4, gap_y['SWAP_POST']),
              ('vbuf', riso_pads[1], 292.0, gap_y['SWAP_POST']+1.4),
              ('vdd', (riso_x-3.0, riso_y+17.1+2.5), 290.6, gap_y['SWAP_POST']+2.8)]
for net, pad, col_x, dy in riso_route:
    via('VIA1', pad[0], pad[1])
    rbox(net,'M2', pad[0]-0.4, pad[1]-0.4, col_x-pad[0]+0.8, 0.8)
    rbox(net,'M2', col_x-0.4, min(pad[1],dy)-0.4, 0.8, abs(dy-pad[1])+0.8)
    rbox(net,'M2', min(col_x, trunk_cx[net])-0.4, dy-0.4,
         abs(trunk_cx[net]-col_x)+0.8, 0.8)
    rbox(net,'M3', trunk_cx[net]-0.55, dy-0.4, 1.1, 0.8)
    via('VIA2', trunk_cx[net], dy); via('VIA3', trunk_cx[net], dy)

# cap bottom vss straps M3 to vss trunk (y = centre+4, choose -4 if bus clash)
bus_ys = [by for b in bands for by in b['buses'].values()]
def vss_strap(name, x_from, x_to):
    c = info['caps'][name]; cy = c['y'] + c['h']/2
    pad_ys = [cc['via'][1] for cc in info['caps'].values()]
    sy = None
    for off in ({'Cdec': (-4.0,)}.get(name,
                (4.0,-4.0,8.0,-8.0,12.0,-12.0,16.0,-16.0))):
        cand = cy + off
        if all(abs(cand-by) > 1.6 for by in bus_ys) and \
           all(abs(cand-py) > 1.6 for py in pad_ys):
            sy = cand; break
    assert sy is not None, name
    print('vss_strap', name, sy, x_from, x_to)
    rbox('vss','M3', min(x_from,x_to), sy-0.6, abs(x_to-x_from), 1.2)
    via('VIA3', trunk_cx['vss'], sy)
    return sy
for nm, cx, cy in cs_pos:
    vss_strap(nm, cx+50.6, trunk_cx['vss']+0.6)
vss_strap('Chold', 112.6, trunk_cx['vss']+0.6)
for nm in ('Chold2','Cq1','Cq2','Cdec'):
    c = info['caps'][nm]
    vss_strap(nm, c['x']-0.6, trunk_cx['vss']-0.6)

box('LVPWELL', 223, 132.5, 16, 8)  # diode P terminal / ptap well
# antenna diodes on ckq1/ckq2 (ANT.16 M4 trunk ratio; diode_nd2ps_03v3)
# M3 strap at y=143 east to ckq trunk; local ptap strip tied vss (DF.14)
for k, net in enumerate(('ckq1','ckq2')):
    dx = 226.0 + k*6.0; dy = 138.0
    box('COMP', dx, dy, 2, 2); box('NPLUS', dx-0.4, dy-0.4, 2.8, 2.8)
    box('DIODEMK', dx, dy, 2, 2)
    contact(dx+1, dy+1); box('M1', dx+0.5, dy+0.5, 1, 1)
    via('VIA1', dx+1, dy+1)
    sy = 150.6 + k*1.4
    rbox(net,'M2', dx+1-0.4, dy+1-0.4, 0.8, sy-(dy+1)+0.8)
    via('VIA2', dx+1, sy)
    rbox(net,'M3', dx+1-0.4, sy-0.4, trunk_cx[net]-(dx+1)+0.8, 0.8)
    via('VIA3', trunk_cx[net], sy)
    info.setdefault('antenna_diodes', []).append(net)
box('COMP', 224, 134.8, 14, 1.0); box('PPLUS', 223.6, 134.4, 14.8, 1.8)
box('M1', 224, 134.95, 16.5, 0.7)
xx = 225.0
while xx < 237: contact(xx, 135.3); xx += 4.0
via('VIA1', 239.5, 135.3)
vss_bus_y = band_by_name['SWAP_POST']['buses']['vss']
rbox('vss','M2', 239.5-0.4, vss_bus_y-0.4, 0.8, 135.3-vss_bus_y+0.8)
via('VIA2', 239.5, vss_bus_y)

# guard ring frame tied vss
GX0, GY0 = 4.0, 4.0
GX1, GY1 = RIGHT_X1 + 4.0, TOPY + 4.0
for (x0_,y0_,w_,h_) in [(GX0,GY0,GX1-GX0,1.2),(GX0,GY1-1.2,GX1-GX0,1.2),
                        (GX0,GY0,1.2,GY1-GY0),(GX1-1.2,GY0,1.2,GY1-GY0)]:
    box('COMP',x0_,y0_,w_,h_); box('PPLUS',x0_-0.4,y0_-0.4,w_+0.8,h_+0.8)
    box('M1',x0_,y0_,w_,h_)
    if h_ <= 1.2:
        xx = x0_+7.0
        while xx < x0_+w_-6.5: contact(xx, y0_+0.6); xx += 6.0
    else:
        yy = y0_+7.0
        while yy < y0_+h_-6.5: contact(x0_+0.6, yy); yy += 6.0
# guard tie to vss trunk extension at bottom
via('VIA1', trunk_cx['vss'], GY0+0.6)
rbox('vss','M2', trunk_cx['vss']-0.4, GY0+0.6-0.4, 0.8, 6.0-(GY0+0.6)+0.8)
rbox('vss','M3', trunk_cx['vss']-0.55, 6.0-0.4, 1.1, 0.8)
via('VIA2', trunk_cx['vss'], 6.0); via('VIA3', trunk_cx['vss'], 6.0)

# ---- self-check: same-layer diff-net overlaps (routing registry)
bad = []
for (n1,l1,x1,y1,x2,y2),(n2,l2,x3,y3,x4,y4) in itertools.combinations(REG,2):
    if l1 != l2 or n1 == n2: continue
    ox = min(x2,x4)-max(x1,x3); oy = min(y2,y4)-max(y1,y3)
    if ox > 0.001 and oy > 0.001:
        bad.append((l1,n1,n2,round(ox,2),round(oy,2),
                    (round(x1,1),round(y1,1)),(round(x3,1),round(y3,1))))
info['routing_overlaps'] = bad[:40]
info['routing_overlap_count'] = len(bad)
print('routing overlaps', len(bad), bad[:20])

bb = core.bbox()
W = bb.width()/1000; H = bb.height()/1000
info['bbox_um'] = [bb.left/1000, bb.bottom/1000, bb.right/1000, bb.top/1000]
info['width_um'] = round(W,1); info['height_um'] = round(H,1)
info['area_um2'] = round(W*H); info['aspect_ratio'] = round(W/H,3)
info['pins'] = PINS
def region(layer):
    r = db.Region(); r.insert(core.begin_shapes_rec(L[layer])); return r.merged()
for nm in ('COMP','POLY','M1','M2','M3','M4'):
    reg = region(nm)
    info[nm+'_cov_pct'] = round(100*reg.area()/1e6/info['area_um2'],2)
ly.write(str(M/'bg118_notchbuf.gds'))
(M/'info118_notchbuf.json').write_text(json.dumps(info, indent=1, default=str))
print(json.dumps({k: info[k] for k in
    ('bbox_um','width_um','height_um','area_um2','aspect_ratio',
     'trunk_tracks','routing_overlap_count')}, indent=1))

# ================= augmented LVS netlist =================
devs = []
def fet(n, d, g, s, b, t, w, l):
    devs.append(f"M{n} {d} {g} {s} {b} {t} w={w}u l={l}u")
# buffer buf104_chop2 (inp=vnotch inn=vbuf out=vbuf_b)
fet('mtail','nt','pb_tail','vdd','vdd','pfet_03v3',160,4)
fet('mp1','d1','vnotch','nt','nt','pfet_03v3',240,4)
fet('mp2','d2','vbuf','nt','nt','pfet_03v3',240,4)
fet('mnf1','d1','pb_fold','vss','vss','nfet_03v3',100,4)
fet('mnf2','d2','pb_fold','vss','vss','nfet_03v3',100,4)
fet('mnc1','e1','nb_cascn','nd1','vss','nfet_03v3',20,8)  # bulk as-laid vss
fet('mnc2','e2','nb_cascn','nd2','vss','nfet_03v3',20,8)  # bulk as-laid vss
fet('mpref','nb','nb','vdd','vdd','pfet_03v3',20,4)
fet('mpout','no','nb','vdd','vdd','pfet_03v3',20,4)
fet('mpc1','na','na','nb','nb','pfet_03v3',60,8)
fet('mpc2','vbuf_b','na','no','no','pfet_03v3',60,8)
for n,d,g,s in [('cb1','d1','bch','nd1'),('cb2','d2','bchb','nd1'),
                ('cb3','d2','bch','nd2'),('cb4','d1','bchb','nd2'),
                ('co1','e1','bch','na'),('co2','e2','bchb','na'),
                ('co3','e2','bch','vbuf_b'),('co4','e1','bchb','vbuf_b')]:
    fet(n,d,g,s,'vss','nfet_03v3',10,0.5)
fet('cbd1','d1','bchb','d1','vss','nfet_03v3',5,0.5)
fet('cbd2','d2','bchb','d2','vss','nfet_03v3',5,0.5)
# bias gen
fet('mbpr','pb_tail','pb_tail','vdd','vdd','pfet_03v3',20,4)
fet('mbnr','pb_fold','pb_fold','vss','vss','nfet_03v3',20,4)
fet('mbncs','nb_cascn','nb_cascn','nx','vss','nfet_03v3',80,8)
fet('mbnref','nx','pb_fold','vss','vss','nfet_03v3',20,4)
# SC notch TGs + dummies
for tag in ('A','B'):
    for i in (1,2,3):
        cs = f'cs{tag}{i}'; vr = f'vref{tag}'
        fet(f'smp{tag}{i}n',vr,f'cks{i}',cs,'vss','nfet_03v3',2,0.5)
        fet(f'smp{tag}{i}p',vr,f'cksb{i}',cs,'vdd','pfet_03v3',4,0.5)
        fet(f'shr{tag}{i}n',cs,'cksh','vnotch','vss','nfet_03v3',2,0.5)
        fet(f'shr{tag}{i}p',cs,'ckshb','vnotch','vdd','pfet_03v3',4,0.5)
        fet(f'dsmp{tag}{i}n',cs,f'cksb{i}',cs,'vss','nfet_03v3',1,0.5)
        fet(f'dsmp{tag}{i}p',cs,f'cks{i}',cs,'vdd','pfet_03v3',2,0.5)
        pass  # dummy share aggregated below
fet('dshr_n_agg','vnotch','ckshb','vnotch','vss','nfet_03v3',6,0.5)
fet('dshr_p_agg','vnotch','cksh','vnotch','vdd','pfet_03v3',12,0.5)
# post SC averaging TGs + dummies
for i in (1,2):
    cq = f'cq{i}'
    fet(f'qsmp{i}n','vbuf',f'ckq{i}',cq,'vss','nfet_03v3',1,0.5)
    fet(f'qsmp{i}p','vbuf',f'ckqb{i}',cq,'vdd','pfet_03v3',2,0.5)
    fet(f'qshr{i}n',cq,'ckqh','vout','vss','nfet_03v3',1,0.5)
    fet(f'qshr{i}p',cq,'ckqhb','vout','vdd','pfet_03v3',2,0.5)
    fet(f'dqsmp{i}n',cq,f'ckqb{i}',cq,'vss','nfet_03v3',0.5,0.5)
    fet(f'dqsmp{i}p',cq,f'ckq{i}',cq,'vdd','pfet_03v3',1,0.5)
    pass  # dummy share aggregated below
fet('dqshr_n_agg','vout','ckqhb','vout','vss','nfet_03v3',1,0.5)
fet('dqshr_p_agg','vout','ckqh','vout','vdd','pfet_03v3',2,0.5)
# layout dummy fingers (aggregated total-W)
fet('dum_fold','vss','vss','vss','vss','nfet_03v3',40,4)
fet('dum_casc_vss','vss','vss','vss','vss','nfet_03v3',160,8)
fet('dum_l05_n','vss','vss','vss','vss','nfet_03v3',20,0.5)
fet('dum_l05_p','vdd','vdd','vdd','vdd','pfet_03v3',20,0.5)
fet('dum_pair','nt','nt','nt','nt','pfet_03v3',80,4)
fet('dum_tail','vdd','vdd','vdd','vdd','pfet_03v3',40,4)
fet('dum_mpc_nb','nb','nb','nb','nb','pfet_03v3',40,8)
fet('dum_mpc_no','no','no','no','no','pfet_03v3',40,8)
# MIM caps (top signal, bottom vss)
for nm in ('csA1','csA2','csA3','csB1','csB2','csB3'):
    devs.append(f"C{nm} {nm} vss cap_mim_2f0fF l=50u w=50u")
devs.append("CChold vnotch vss cap_mim_2f0fF l=100u w=100u")
devs.append("CCdec vbuf vss cap_mim_2f0fF l=100u w=100u")
devs.append("CCq1 cq1 vss cap_mim_2f0fF l=100u w=50u")
devs.append("CCq2 cq2 vss cap_mim_2f0fF l=100u w=50u")
devs.append("CChold2 vout vss cap_mim_2f0fF l=100u w=100u")
# resistors (ideal -> drawn equiv noted in report)
devs.append("Rnb nb_cascn vdd vss 1329000 ppolyf_u_3k L=443U W=1U")
devs.append("Rpb pb_tail vss vss 2550000 ppolyf_u_3k L=850U W=1U")
devs.append("Rnb2 vdd pb_fold vss 2550000 ppolyf_u_3k L=850U W=1U")
devs.append("Riso vbuf_b vbuf vdd 2992.5 ppolyf_u L=17.1U W=2U")
devs.append("Rrnbdum vss vss vss 110700 ppolyf_u_3k L=73.8U W=2U")
devs.append("Rresdum vss vss vss 212500 ppolyf_u_3k L=212.5U W=3U")
devs.append("Rrisodum vdd vdd vdd 2992.5 ppolyf_u L=17.1U W=2U")
devs.append("Dant_ckq1 vss ckq1 diode_nd2ps_03v3 AREA=4p PJ=8u")
devs.append("Dant_ckq2 vss ckq2 diode_nd2ps_03v3 AREA=4p PJ=8u")
out = ["* Mission118 BG118_NOTCHBUF augmented as-laid netlist (incl dummies)",
       "* buf104_chop2 + bias_gen_buf + SC notch + post SC averaging",
       ".subckt BG118_NOTCHBUF " + " ".join(PINS)] + devs + \
      [".ends BG118_NOTCHBUF", ""]
(M/'bg118_notchbuf_augmented.spice').write_text("\n".join(out))
print(len(devs), 'devices in augmented netlist')
