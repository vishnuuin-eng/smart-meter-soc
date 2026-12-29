"""Mission121: BG119_NOTCHBUF redrawn 5LM MIM-B (owner option (a):
5LM + MIM caps M4/M5), GF180MCU. NO push, production HOLD.
Same cell name/placement/devices/pins/plate sizes as Mission119;
only the MIM stack moves up one level: bottom plate M3->M4,
top FUSETOP+M4->FUSETOP+M5, VIA3 sea->VIA4 sea. Top terminal:
M5 tab -> VIA4 -> M4 pad -> VIA3 -> M3 pad -> VIA2 at the same
terminal point as 119. Bottom (vss) plate connects ONLY via VIA4:
M4 plate tab (at the existing vss-strap y) -> VIA4 -> M5 stub ->
VIA4 -> isolated M4 pad (>=1.3um from virtual bottom) -> VIA3 ->
existing M3 vss strap -> vss trunk. No VIA3 touches a bottom
plate (MIMTM.10); no other M4 within 1.2um of a virtual bottom
(MIMTM.1) -- tightest is east-Cs bottom pad to Cdec plate, 1.3um.
Mission119 original below for reference.

Floorplan (signal flow left->right, see REPORT_NOTCHBUF119.md for the
layout-agent plan): left cap column (Rnb + Cs checkerboard + Chold) |
M2 channel | centre MOS bands (FOLD/CASC/SWAP_POST/TG_A/TG_B/PAIR2/
PAIR1/TAILMIR/MPC) with Cdec distributed as 6 unit caps over the W20
rows (vss bottom plate = shield) | M4 trunk column (sensitive tracks
west, clock tracks east, adjacency-scored) | right column (Chold2 +
Cq pair + bias resistor bank Rpb/Rnb2/Riso in the pocket above Cq).
Resistors ppolyf_u_3k (LVS poly_res=3k) as Mission119.
Writes bg121_notchbuf.gds, bg121_notchbuf_augmented.spice, info121 json.
"""
import json, pathlib, itertools
import klayout.db as db

M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0), PPLUS=(31,0),
    CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0), VIA2=(38,0),
    M3=(42,0), VIA3=(40,0), M4=(46,0), VIA4=(41,0), M5=(81,0),
    SAB=(49,0), RESMK=(110,5),
    RESISTOR=(62,0), DIODEMK=(115,5), LVPWELL=(204,0), FUSE=(75,0), CAPMK=(117,5), MIMLMK=(117,10),
    M4LBL=(46,10)).items()}
core = ly.create_cell('BG119_NOTCHBUF')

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
    if layer in ('M2', 'M3', 'M4', 'M5'):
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
MOS_X = 128.0
BUS_P = 0.72
CLOCKS = {'cks1','cks2','cks3','cksb1','cksb2','cksb3','cksh','ckshb','bch','bchb','ckq1','ckq2','ckqb1','ckqb2','ckqh','ckqhb'}
SENS = {'vnotch','vbuf','vout','csA1','csA2','csA3','csB1','csB2','csB3','cq1','cq2','d1','d2','nd1','nd2','e1','e2','na','nt','nb','no','vbuf_b'}
def bus_key(n):
    grp = 0 if n in SENS else (1 if n=='vss' else (2 if n in CLOCKS else 3))
    return (grp, NETS.index(n))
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
    ch_y = y0 + Wmax + 1.2
    nets = sorted(terms, key=bus_key)
    buses = {net: ch_y + ti*BUS_P for ti, net in enumerate(nets)}
    top = ch_y + len(nets)*BUS_P + 0.8
    bands.append(dict(name=name, y0=y0, terms=terms, buses=buses,
                      ch_y=ch_y, top=top, Wmax=Wmax))
    info['bands'][name] = dict(y=round(y0, 1), top=round(top, 1),
                               nets=len(nets), Wmax=Wmax)
    return top + 4.0  # clear next band tap strip / nwell

# ================= MOS bands (bottom -> top) =================
y = 12.0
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
                                (33,0.5,False,pn_f,pn_dev,None),
                                (68,0.5,True,pp_f,pp_dev,None)])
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
cs_pos = [('csA1',9,34),('csB1',67,34),('csB2',9,88),
          ('csA2',67,88),('csA3',9,142),('csB3',67,142)]
for nm, cx, cy in cs_pos:
    CAPS.append((nm, nm, cx, cy, 50, 50, +1,
                 -9 if (cx < 20 or nm == 'csB3') else 9))
CAPS.append(('Chold','vnotch',9,196.5,100,100,+1,0))
# right caps x set after trunk width known; placeholder relative
RCAPS = [('Chold2','vout',0,20,100,100,-1,0),
         ('Cq1','cq1',0,124.5,50,100,-1,-6),
         ('Cq2','cq2',58,124.5,50,100,-1,6)]
# Cdec 20pF distributed as 6 identical 100x16.667 unit caps over the six
# W20 MOS rows (vss bottom plate = shield over active; see report)

def draw_cap(name, net, x, y, w, h, tab_dir, off=0):
    # 5LM MIM-B: bottom plate M4 +0.6, cap_mk same extent,
    # fusetop/top M5 exact plate, mim_l_mk strip (as 119, one level up)
    rbox('vss','M4', x-0.6, y-0.6, w+1.2, h+1.2)
    box('CAPMK', x-0.6, y-0.6, w+1.2, h+1.2)
    box('FUSE', x, y, w, h)
    rbox(net,'M5', x, y, w, h)
    box('MIMLMK', x, y, w, 0.1)
    # VIA4 sea on top plate, pitch 2.5 inset 1.0 (encl >=0.4 in fusetop
    # and in M4 bottom plate, which extends 0.6 beyond fusetop)
    vx = x + 1.0
    while vx < x + w - 0.5:
        vy = y + 1.0
        while vy < y + h - 0.5:
            via('VIA4', vx, vy); vy += 2.5
        vx += 2.5
    cy = y + h/2 + off
    # top terminal transition at the 119 terminal point (via_x, cy):
    # M5 tab -> VIA4 -> M4 pad -> VIA3 -> M3 pad -> VIA2 (to M2 strap).
    # M4 pad edge is >=1.8um from every virtual bottom (MIMTM.1).
    if tab_dir > 0:
        tab_x1 = x + w + 6
        rbox(net,'M5', x+w-1, cy-1, tab_x1-(x+w-1), 2)
        via_x = x + w + 4
    else:
        tab_x0 = x - 6
        rbox(net,'M5', tab_x0, cy-1, (x+1)-tab_x0, 2)
        via_x = tab_x0 + 2.5 if name == 'Cq2' else x - 4
    via('VIA4', via_x, cy)
    rbox(net,'M4', via_x-1.1, cy-0.4, 2.2, 0.8)
    via('VIA3', via_x, cy)
    rbox(net,'M3', via_x-1.1, cy-0.4, 2.2, 0.8)
    via('VIA2', via_x, cy)
    info['caps'][name] = dict(net=net, x=x, y=y, w=w, h=h,
                              via=(via_x, cy), tab_dir=tab_dir)
for c in CAPS: draw_cap(*c)
CDEC_BANDS = ['FOLD','CASCA','CASCB','PAIR2','PAIR1','TAILMIR']
for i, bn in enumerate(CDEC_BANDS):
    draw_cap(f'Cdec{i+1}', 'vbuf', MOS_X-6, band_by_name[bn]['y0']+1.665,
             100, 16.67, +1, 4.0)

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

# Rnb 443 = 6 seg x 73.833 W1, bottom-left under Cs checkerboard,
# dummy segs below/above tied vss, pitch 2.6 (SAB gap 1.04)
rnb_a, rnb_b, _ = res_array_h('Rnb', 13, 15.6, [73.8]*5+[74.0], 1, 6, '3k', pitch=2.6)
for dy in (13.0, 31.2):
    pp = res_seg_h(13, dy, 73.8, 1, '3k')
    box('M1', 10.05, pp[0][1]-0.45, pp[1][0]-10.05+0.45, 0.9)  # dummy short
box('M1', 10.05, 9.65, 1.4, 31.65-9.65)  # dummy tie column to ptap vss
# ptap strip below Rnb array tied vss (substrate)
box('COMP', 11, 9.5, 80, 1.0); box('PPLUS', 10.6, 9.1, 80.8, 1.8)
box('M1', 11, 9.65, 80, 0.7)
xx = 12.0
while xx < 89: contact(xx, 10.0); xx += 6.0
RNB_PTAP = (89.0, 10.0)

# Bias resistor bank in right-column pocket above Cq pair (was vertical
# strip east of MOS): Rpb/Rnb2 horizontal serpentines 10 seg x 85 W1
# (L850, 2.55M), dummy segs below/between/above tied vss, ptap column
# west, substrate-tap column east, Riso vertical in nwell at east.
RES_X = 274.0; RES_PITCH = 2.6
def dummy_seg_h(x, y, seg_len):
    pp = res_seg_h(x, y, seg_len, 1, '3k')
    box('M1', 269.2, pp[0][1]-0.45, pp[1][0]-269.2+0.45, 0.9)  # tie to ptap column
    return pp
dummy_seg_h(RES_X, 226.1, 85)
rpb_a, rpb_b, _ = res_array_h('Rpb', RES_X, 228.7, 85, 1, 10, '3k', pitch=RES_PITCH)
dummy_seg_h(RES_X, 254.8, 85)
rnb2_a, rnb2_b, _ = res_array_h('Rnb2', RES_X, 257.4, 85, 1, 10, '3k', pitch=RES_PITCH)
dummy_seg_h(RES_X, 283.5, 85)
# ends (east): Rpb bottom=pb_tail top=vss ; Rnb2 bottom=vdd top=pb_fold
res_ends = {'pb_tail': rpb_a, 'vss_rpb': rpb_b,
            'vdd_rnb2': rnb2_a, 'pb_fold': rnb2_b}
# ptap column west of bank tied vss (dummy segs tie into it on M1)
box('COMP', 269.2, 220.0, 1.0, 68.0); box('PPLUS', 268.8, 219.6, 1.8, 68.8)
box('M1', 269.2, 220.0, 1.0, 68.0)
yy = 226.0
while yy < 287: contact(269.7, yy); yy += 6.0
# substrate tap column east of bank (latchup / pocket fill, tied vss
# through dummy-seg M1 bars extended east at dummy rows)
for dy in (226.6, 255.3):
    box('M1', 359.0, dy-0.45, 371.0-359.0, 0.9)
# substrate tap array east of Rpb (pocket fill / latchup, tied vss)
for tx in (364.0, 368.0, 372.0, 376.0):
    box('COMP', tx, 226.0, 1.0, 24.0); box('PPLUS', tx-0.4, 225.6, 1.8, 24.8)
    box('M1', tx, 226.0, 1.0, 24.0)
    yy = 228.0
    while yy < 250: contact(tx+0.5, yy); yy += 6.0
box('M1', 364.0, 226.15, 14.0, 0.9); box('M1', 364.0, 249.0, 14.0, 0.9)
# substrate tap row below right cap column (tied vss in routing section)
box('COMP', 280.0, 10.0, 100.0, 1.0); box('PPLUS', 279.6, 9.6, 100.8, 1.8)
box('M1', 280.0, 10.15, 100.0, 0.7)
xx = 282.0
while xx < 378: contact(xx, 10.5); xx += 6.0

# Riso ppolyf_u W2 L17.1 vertical in nwell (bulk vdd), east of Rnb2
riso_x = 366.5; riso_y = 260.0
box('NWELL', riso_x-4.5, riso_y-4.5, 11, 17.1+9)
box('COMP', riso_x-3.5, riso_y-3.5, 1.0, 17.1+7)
box('NPLUS', riso_x-3.9, riso_y-3.9, 1.8, 17.1+7.8)
box('M1', riso_x-3.5, riso_y-3.5, 1.0, 17.1+7)
yy = riso_y - 2.5
while yy < riso_y + 17.1 + 3: contact(riso_x-3.0, yy); yy += 5.0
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
box('M1', riso_x-3.5, riso_y-3.5, 8.5, 0.9)  # dummy + ntap tied vdd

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
cap_dest['vnotch'] = ('bus', band_by_name['PAIR1']['buses']['vnotch'], 'PAIR1')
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
    dest_dy = {'vss':5.8,'nb_cascn':7.0,'vdd':8.2,'pb_tail':229.2,
               'pb_fold':281.3}
    if n in dest_dy: ys.append(dest_dy[n])
    if n in ('vbuf_b','vbuf'): ys += [259.2, 278.0, gap_y['TAILMIR']]  # Riso/Cdec dest
    lo = min(ys) if ys else gap_y['FOLD']
    hi = max(ys) if ys else gap_y['FOLD']
    if n == 'vss': lo = 6.0  # trunk extension to guard tie
    if n in EXTERNAL: hi = TOPY
    spans[n] = (lo-0.45, hi+0.45)
# trunk track assignment: interval colouring, then permute track order
# to minimise adjacency penalty (clock-sensitive >> clock-clock;
# adjacency to vss/vdd shield rewarded). Permutation preserves validity.
tracks = []; trunk_track = {}; track_nets = []
for n in sorted(spans, key=lambda n: (spans[n][0], NETS.index(n))):
    lo, hi = spans[n]
    for ti, tr in enumerate(tracks):
        if all(hi < o[0] or lo > o[1] for o in tr):
            tr.append((lo, hi)); track_nets[ti].append((n, (lo, hi)))
            trunk_track[n] = ti; break
    else:
        tracks.append([(lo, hi)]); track_nets.append([(n, (lo, hi))])
        trunk_track[n] = len(tracks)-1
def adj_penalty(n, m, ov):
    if ov <= 0: return 0.0
    cn, cm = n in CLOCKS, m in CLOCKS
    sn, sm = n in SENS, m in SENS
    if (cn and sm) or (cm and sn): return 10.0*ov
    if cn and cm: return 3.0*ov
    if sn and sm: return 1.0*ov
    if (cn or sn) and m in ('vss','vdd'): return -1.0*ov
    if (cm or sm) and n in ('vss','vdd'): return -1.0*ov
    return 0.0
def col_penalty(i, j):
    return sum(adj_penalty(a, b, min(ahi,bhi)-max(alo,blo))
               for a,(alo,ahi) in track_nets[i] for b,(blo,bhi) in track_nets[j])
NC = len(tracks)
PEN = [[col_penalty(i,j) for j in range(NC)] for i in range(NC)]
start_col = trunk_track['vss']
order = [start_col]; rest = set(range(NC)) - {start_col}
while rest:
    nxt = min(rest, key=lambda j: PEN[order[-1]][j])
    order.append(nxt); rest.remove(nxt)
def total_pen(o): return sum(PEN[o[i]][o[i+1]] for i in range(len(o)-1))
improved = True
while improved:
    improved = False
    for i in range(NC):
        for j in range(i+1, NC):
            o2 = order[:]; o2[i], o2[j] = o2[j], o2[i]
            if total_pen(o2) < total_pen(order) - 1e-9:
                order = o2; improved = True
tracks = [tracks[i] for i in order]; track_nets = [track_nets[i] for i in order]
trunk_track = {n: ti for ti, col in enumerate(track_nets) for n, _ in col}
info['trunk_adjacency'] = {}
for label, pred in [('clock_sensitive', lambda a,b: (a in CLOCKS and b in SENS) or (b in CLOCKS and a in SENS)),
                    ('clock_clock', lambda a,b: a in CLOCKS and b in CLOCKS),
                    ('clock_shield', lambda a,b: (a in CLOCKS and b in ('vss','vdd')) or (b in CLOCKS and a in ('vss','vdd')))]:
    tot = 0.0
    for ti in range(len(tracks)-1):
        for a,(alo,ahi) in track_nets[ti]:
            for b,(blo,bhi) in track_nets[ti+1]:
                if pred(a,b): tot += max(0.0, min(ahi,bhi)-max(alo,blo))
    info['trunk_adjacency'][label+'_um'] = round(tot,1)
info['trunk_track_nets'] = {n: trunk_track[n] for n in sorted(trunk_track)}
NTRACK = len(tracks)
TRUNK_X0 = 242.0; TRUNK_P = 0.92  # MT.2a 11K top-metal spacing 0.46
assert NTRACK <= 31, NTRACK
trunk_cx = {n: TRUNK_X0 + 0.46 + trunk_track[n]*TRUNK_P for n in trunk_track}
TRUNK_X1 = TRUNK_X0 + NTRACK*TRUNK_P
info['trunk_tracks'] = NTRACK
info['trunk_x'] = [TRUNK_X0, round(TRUNK_X1,1)]

# right caps now placed east of trunk + channel
RCAP_X = TRUNK_X1 + 9.0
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
        if net.startswith('cs') or (net == 'vnotch' and b['name'] == 'PAIR1'):
            bx0 = 119.3  # west to left channel via tracks (MIMTM.1)
        if net.startswith('cq'):
            bx1 = max(bx1, TRUNK_X1 + 5.6)  # east to right channel tracks
        rbox(net, 'M3', bx0, by-0.22, bx1-bx0, 0.44)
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
    rbox(n, 'M4', trunk_cx[n]-0.22, lo, 0.44, hi-lo)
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
    # width-aware: M2 straps are 0.8 wide (rect = segment expanded 0.4)
    ax1,ax2,ay1,ay2 = min(x1,x2)-0.3,max(x1,x2)+0.3,min(y1,y2)-0.3,max(y1,y2)+0.3
    bx1,bx2,by1,by2 = min(x3,x4)-0.3,max(x3,x4)+0.3,min(y3,y4)-0.3,max(y3,y4)+0.3
    return min(ax2,bx2) > max(ax1,bx1) + 0.001 and min(ay2,by2) > max(ay1,by1) + 0.001
def seg_cross_old(a, b):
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
        rbox(net,'M2', min(x1,x2)-0.3, min(y1,y2)-0.3,
             abs(x2-x1)+0.6, abs(y2-y1)+0.6)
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
                   (None, cap_dest['vnotch'][1])))
left_tracks = route_group(left_items, [119.6+i*0.95 for i in range(7)])
for net, src, dest in left_items:
    draw_strap(net, src, left_tracks[net], dest,
               'bus')
# Rnb ends + ptap vss -> trunk, staggered dest dy slots below resistor slots
left_res_items = [('vss', RNB_PTAP, (trunk_cx['vss'], 5.8)),
                  ('nb_cascn', rnb_a, (trunk_cx['nb_cascn'], 7.0)),
                  ('vdd', rnb_b, (trunk_cx['vdd'], 8.2))]
via('VIA1', RNB_PTAP[0], RNB_PTAP[1]); via('VIA1', rnb_a[0], rnb_a[1]); via('VIA1', rnb_b[0], rnb_b[1])
lr_tracks = route_group(left_res_items, [121.5, 123.0, 124.5])
for net, src, dest in left_res_items:
    draw_strap(net, src, lr_tracks[net], dest, 'trunk')

# right cap signal straps: channel tracks east of trunk
rch = [TRUNK_X1 + 2.2 + i*0.95 for i in range(4)]
right_items = [
    ('vout', info['caps']['Chold2']['via'], (trunk_cx['vout'], cap_dest['vout'][1])),
    ('cq1', info['caps']['Cq1']['via'], (None, cap_dest['cq1'][1])),
    ('cq2', info['caps']['Cq2']['via'], (None, cap_dest['cq2'][1])),
]
right_tracks = route_group(right_items, rch)
for net, src, dest in right_items:
    draw_strap(net, src, right_tracks[net], dest,
               'bus' if net.startswith('cq') else 'trunk')

# resistor bank ends + Riso ends: M2 horizontal west to trunk track
def west_strap(net, pad):
    via('VIA1', pad[0], pad[1])
    rbox(net,'M2', trunk_cx[net]-0.4, pad[1]-0.4,
         pad[0]-trunk_cx[net]+0.8, 0.8)
    rbox(net,'M3', trunk_cx[net]-0.55, pad[1]-0.4, 1.1, 0.8)
    via('VIA2', trunk_cx[net], pad[1]); via('VIA3', trunk_cx[net], pad[1])
for net, pad in [('pb_tail', res_ends['pb_tail']), ('vss', res_ends['vss_rpb']),
                 ('pb_fold', res_ends['pb_fold']),
                 ('vbuf_b', riso_pads[0]), ('vbuf', riso_pads[1]),
                 ('vdd', (riso_x-3.0, riso_y+17.1+2.5))]:
    west_strap(net, pad)
pad = res_ends['vdd_rnb2']; via('VIA1', pad[0], pad[1])
rbox('vdd','M2', pad[0]-0.4, pad[1]-0.4, 372.0-pad[0]+0.8, 0.8)
rbox('vdd','M2', 372.0-0.4, pad[1]-0.4, 0.8, 260.6-pad[1]+0.8)
rbox('vdd','M2', trunk_cx['vdd']-0.4, 260.6-0.4, 372.0-trunk_cx['vdd']+0.8, 0.8)
rbox('vdd','M3', trunk_cx['vdd']-0.55, 260.6-0.4, 1.1, 0.8)
via('VIA2', trunk_cx['vdd'], 260.6); via('VIA3', trunk_cx['vdd'], 260.6)
# resistor-bank ptap column vss tie -> vss trunk (below bank)
via('VIA1', 269.7, 222.0)
rbox('vss','M2', trunk_cx['vss']-0.4, 222.0-0.4, 269.7-trunk_cx['vss']+0.8, 0.8)
rbox('vss','M3', trunk_cx['vss']-0.55, 222.0-0.4, 1.1, 0.8)
via('VIA2', trunk_cx['vss'], 222.0); via('VIA3', trunk_cx['vss'], 222.0)

via('VIA1', 282.0, 10.5)
rbox('vss','M2', trunk_cx['vss']-0.4, 10.5-0.4, 282.0-trunk_cx['vss']+0.8, 0.8)
rbox('vss','M3', trunk_cx['vss']-0.55, 10.5-0.4, 1.1, 0.8)
via('VIA2', trunk_cx['vss'], 10.5); via('VIA3', trunk_cx['vss'], 10.5)
# Cdec unit top plates: M2 east to common vertical track x=230, north to
# TAILMIR gap, east under trunk to vbuf track
CDEC_TRACK_X = 230.0
cdec_dest_y = gap_y['TAILMIR'] + 2.8
for i in range(1, 7):
    vx, vy = info['caps'][f'Cdec{i}']['via']
    rbox('vbuf','M2', vx-0.4, vy-0.4, CDEC_TRACK_X-vx+0.8, 0.8)
lo_vy = info['caps']['Cdec1']['via'][1]
rbox('vbuf','M2', CDEC_TRACK_X-0.4, lo_vy-0.4, 0.8, cdec_dest_y-lo_vy+0.8)
rbox('vbuf','M2', CDEC_TRACK_X-0.4, cdec_dest_y-0.4,
     trunk_cx['vbuf']-CDEC_TRACK_X+0.8, 0.8)
rbox('vbuf','M3', trunk_cx['vbuf']-0.55, cdec_dest_y-0.4, 1.1, 0.8)
via('VIA2', trunk_cx['vbuf'], cdec_dest_y); via('VIA3', trunk_cx['vbuf'], cdec_dest_y)

# cap bottom vss: M3 strap to vss trunk + VIA4 jog from M4 bottom
# plate (above). Strap y chosen to avoid bus/pad ys as in 119.
bus_ys = [by for b in bands for by in b['buses'].values()]
def vss_strap(name, x_from, x_to):
    c = info['caps'][name]; cy = c['y'] + c['h']/2
    pad_ys = [cc['via'][1] for cc in info['caps'].values()
              if min(x_from,x_to)-2 < cc['via'][0] < max(x_from,x_to)+2]
    sy = None
    for off in ((-4.0,) if name.startswith('Cdec') else
                (8.0,4.0,-4.0,-8.0,12.0,-12.0,16.0,-16.0)
                if name in ('csA3','csB3') else
                (-16.0,4.0,-4.0,8.0,-8.0,12.0,-12.0,16.0)
                if name == 'Chold' else
                (-8.0,4.0,-4.0,8.0,-12.0,12.0,-16.0,16.0)
                if name == 'csA1' else
                (4.0,-4.0,8.0,-8.0,12.0,-12.0,16.0,-16.0)):
        cand = cy + off
        if all(abs(cand-by) > 1.6 for by in bus_ys) and \
           all(abs(cand-py) > 1.6 for py in pad_ys):
            sy = cand; break
    assert sy is not None, name
    print('vss_strap', name, sy, x_from, x_to)
    rbox('vss','M3', min(x_from,x_to), sy-0.6, abs(x_to-x_from), 1.2)
    via('VIA3', trunk_cx['vss'], sy)
    # Bottom-plate connection, VIA4 only (MIMTM.5/.10): M4 tab off the
    # plate edge at strap y -> VIA4a -> M5 stub (0.8 wide, 0.6 clear of
    # the M5 top plate, MT.2b) -> VIA4b -> isolated M4 pad (0.7x1.2;
    # near edge 1.34um from the virtual bottom, which extends 1.06um
    # past fusetop over the tab, >=1.3um from neighbouring virtual
    # bottoms, MIMTM.1) -> VIA3 onto the M3 strap
    # above. VIA4a overlaps the virtual bottom sliver, so the tab
    # encloses it by >=0.42um (MIMTM.2); VIA4a is 0.82um clear of
    # fusetop (MIMTM.5). Jog side = top-tab side.
    if c['tab_dir'] > 0:
        xe = c['x'] + c['w']
        rbox('vss','M4', xe-1, sy-0.6, 2.5, 1.2)          # tab to xe+1.5
        via('VIA4', xe+0.95, sy)
        rbox('vss','M5', xe+0.6, sy-0.4, 2.5, 0.8)        # stub
        via('VIA4', xe+2.75, sy)
        rbox('vss','M4', xe+2.4, sy-0.6, 0.7, 1.2)        # pad
        via('VIA3', xe+2.75, sy)
        c['bot_jog'] = (xe+2.75, sy)
    else:
        xw = c['x']
        rbox('vss','M4', xw-1.5, sy-0.6, 2.5, 1.2)        # tab from xw-1.5
        via('VIA4', xw-0.95, sy)
        rbox('vss','M5', xw-3.1, sy-0.4, 2.5, 0.8)        # stub
        via('VIA4', xw-2.75, sy)
        rbox('vss','M4', xw-3.1, sy-0.6, 0.7, 1.2)        # pad
        via('VIA3', xw-2.75, sy)
        c['bot_jog'] = (xw-2.75, sy)
    return sy
for nm, cx, cy in cs_pos:
    vss_strap(nm, cx+50.6, trunk_cx['vss']+0.6)
vss_strap('Chold', 109.6, trunk_cx['vss']+0.6)
for nm in ('Chold2','Cq1','Cq2'):
    c = info['caps'][nm]
    vss_strap(nm, c['x']-0.6, trunk_cx['vss']-0.6)
for i in range(1, 7):
    c = info['caps'][f'Cdec{i}']
    vss_strap(f'Cdec{i}', c['x']+c['w']+0.6, trunk_cx['vss']+0.6)

box('LVPWELL', 219, 151.0, 16, 9)  # diode P terminal / ptap well
# antenna diodes on ckq1/ckq2 (ANT.16 M4 trunk ratio; diode_nd2ps_03v3)
# M3 strap at y=143 east to ckq trunk; local ptap strip tied vss (DF.14)
for k, net in enumerate(('ckq1','ckq2')):
    dx = 221.0 + k*6.0; dy = 156.0
    box('COMP', dx, dy, 2, 2); box('NPLUS', dx-0.4, dy-0.4, 2.8, 2.8)
    box('DIODEMK', dx, dy, 2, 2)
    contact(dx+1, dy+1); box('M1', dx+0.5, dy+0.5, 1, 1)
    via('VIA1', dx+1, dy+1)
    sy = 170.6 + k*1.4
    rbox(net,'M2', dx+1-0.4, dy+1-0.4, 0.8, sy-(dy+1)+0.8)
    via('VIA2', dx+1, sy)
    rbox(net,'M3', dx+1-0.4, sy-0.4, trunk_cx[net]-(dx+1)+0.8, 0.8)
    via('VIA3', trunk_cx[net], sy)
    info.setdefault('antenna_diodes', []).append(net)
box('COMP', 220, 152.8, 14, 1.0); box('PPLUS', 219.6, 152.4, 14.8, 1.8)
box('M1', 220, 152.95, 13.0, 0.7)
xx = 221.0
while xx < 233: contact(xx, 153.3); xx += 4.0
via('VIA1', 232.0, 153.3)
vss_bus_y = band_by_name['SWAP_POST']['buses']['vss']
rbox('vss','M2', 232.0-0.4, vss_bus_y-0.4, 0.8, 153.3-vss_bus_y+0.8)
via('VIA2', 232.0, vss_bus_y)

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
rbox('vss','M2', trunk_cx['vss']-0.4, GY0+0.6-0.4, 0.8, 5.8-(GY0+0.6)+0.8)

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

info['floorplan_zones_um'] = {
 'left_cap_column_x': [4, 118], 'left_channel_x': [118, 128],
 'mos_bands_x': [128, 242], 'trunk_x': [242, round(TRUNK_X1,1)],
 'right_channel_x': [round(TRUNK_X1,1), round(RCAP_X,1)],
 'right_column_x': [round(RCAP_X,1), round(RIGHT_X1,1)]}
def centroid(names):
    xs=[info['caps'][n]['x']+info['caps'][n]['w']/2 for n in names]
    ys=[info['caps'][n]['y']+info['caps'][n]['h']/2 for n in names]
    return [round(sum(xs)/len(xs),2), round(sum(ys)/len(ys),2)]
info['cap_centroids_um'] = {'csA': centroid(['csA1','csA2','csA3']),
 'csB': centroid(['csB1','csB2','csB3']),
 'cq1': centroid(['Cq1']), 'cq2': centroid(['Cq2']),
 'cdec_units': centroid([f'Cdec{i}' for i in range(1,7)])}
info['cdec'] = dict(units=6, unit_um=[100,16.67], total_area_um2=10002,
                    total_pF=20.004, bands=CDEC_BANDS)
bb = core.bbox()
W = bb.width()/1000; H = bb.height()/1000
info['bbox_um'] = [bb.left/1000, bb.bottom/1000, bb.right/1000, bb.top/1000]
info['width_um'] = round(W,1); info['height_um'] = round(H,1)
info['area_um2'] = round(W*H); info['aspect_ratio'] = round(W/H,3)
info['pins'] = PINS
def region(layer):
    r = db.Region(); r.insert(core.begin_shapes_rec(L[layer])); return r.merged()
info['stack'] = '5LM MIM-B: bottom M4, top FUSETOP+M5, VIA4 sea'
for nm in ('COMP','POLY','M1','M2','M3','M4','M5'):
    reg = region(nm)
    info[nm+'_cov_pct'] = round(100*reg.area()/1e6/info['area_um2'],2)
ly.write(str(M/'bg121_notchbuf.gds'))
(M/'info121_notchbuf.json').write_text(json.dumps(info, indent=1, default=str))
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
# 6 unit caps 100x16.67 combine in extraction to one A=10002P P=1400.04U
# device; l/w below are the area/perimeter-equivalent single device
devs.append("CCdec vbuf vss cap_mim_2f0fF l=685.42765u w=14.59235u")
devs.append("CCq1 cq1 vss cap_mim_2f0fF l=100u w=50u")
devs.append("CCq2 cq2 vss cap_mim_2f0fF l=100u w=50u")
devs.append("CChold2 vout vss cap_mim_2f0fF l=100u w=100u")
# resistors (ideal -> drawn equiv noted in report)
devs.append("Rnb nb_cascn vdd vss 1329000 ppolyf_u_3k L=443U W=1U")
devs.append("Rpb pb_tail vss vss 2550000 ppolyf_u_3k L=850U W=1U")
devs.append("Rnb2 vdd pb_fold vss 2550000 ppolyf_u_3k L=850U W=1U")
devs.append("Riso vbuf_b vbuf vdd 2992.5 ppolyf_u L=17.1U W=2U")
# dummy segs (2x73.8 Rnb + 3x85 bank) combine in extraction to one
# parallel-equivalent device W=5 L=5/(2/73.8+3/85)=80.137
devs.append("Rresdum vss vss vss 48081.25 ppolyf_u_3k L=80.13541U W=5U")
devs.append("Rrisodum vdd vdd vdd 2992.5 ppolyf_u L=17.1U W=2U")
devs.append("Dant_ckq1 vss ckq1 diode_nd2ps_03v3 AREA=4p PJ=8u")
devs.append("Dant_ckq2 vss ckq2 diode_nd2ps_03v3 AREA=4p PJ=8u")
out = ["* Mission121 BG119_NOTCHBUF augmented as-laid netlist (incl dummies)",
       "* 5LM MIM-B redraw (bottom M4 / top M5); cap lines unchanged from 119",
       "* buf104_chop2 + bias_gen_buf + SC notch + post SC averaging",
       ".subckt BG119_NOTCHBUF " + " ".join(PINS)] + devs + \
      [".ends BG119_NOTCHBUF", ""]
(M/'bg121_notchbuf_augmented.spice').write_text("\n".join(out))
print(len(devs), 'devices in augmented netlist')
