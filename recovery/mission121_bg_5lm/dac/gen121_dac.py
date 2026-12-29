"""Mission121 DAC 5LM redraw (from Mission119): BG per-core trim DAC layout
cells (const + PTAT), GF180MCU, bottom-up. Production HOLD, no push.
Owner approved option (a): 5LM + redraw MIM caps M4/M5.
Only change vs Mission119: cap_item MIM stack M3/M4 -> M4/M5
(cap_mim_2f0_m4m5), 5LM, mim_option B. Plate sizes/values, devices,
placement, pins, cap terminal positions/kinds unchanged. PTAT has no
caps: geometry identical to Mission119, regenerated for 5LM verify.
poly_res=3k for ppolyf_u_3k extraction.
Outputs: bg121_dac.gds (BG119_DAC_CONST, BG119_DAC_PTAT,
BG119_DAC_COMBINED stacked), augmented LVS netlists, info121_dac.json.
"""
import json, pathlib, collections
import klayout.db as db

M = pathlib.Path(__file__).parent
ly = db.Layout(); ly.dbu = 0.001
LAYERS = dict(COMP=(22,0), NWELL=(21,0), POLY=(30,0), NPLUS=(32,0),
    PPLUS=(31,0), CONT=(33,0), M1=(34,0), VIA1=(35,0), M2=(36,0),
    VIA2=(38,0), M3=(42,0), VIA3=(40,0), M4=(46,0), VIA4=(41,0),
    M5=(81,0), SAB=(49,0),
    RESISTOR=(62,0), FUSETOP=(75,0), RESMK=(110,5), CAPMK=(117,5),
    MIMLMK=(117,10), M4LBL=(46,10))
L = {n: ly.layer(*v) for n, v in LAYERS.items()}

def box(cell, layer, x, y, w, h):
    for v in (x, y, w, h):
        assert abs(v*200 - round(v*200)) < 1e-6, (v, layer, x, y, w, h)
    assert w > 0 and h > 0, (layer, x, y, w, h)
    cell.shapes(L[layer]).insert(db.Box(round(x*1000), round(y*1000),
                                        round((x+w)*1000), round((y+h)*1000)))
def contact(cell, cx, cy): box(cell, 'CONT', cx-0.11, cy-0.11, 0.22, 0.22)
def via(cell, layer, cx, cy): box(cell, layer, cx-0.13, cy-0.13, 0.26, 0.26)

# ---------------------------------------------------------------- items
# An item: name, w, h, rel_terms [(net,dx,dy,kind)], draw(cell,x,y,builder)
# kind: terminal metal for stub via: 'M1' via1, 'M2' none, 'M3' via2.
class Item:
    def __init__(self, name, w, h, rel_terms, draw):
        self.name, self.w, self.h = name, w, h
        self.rel_terms, self.draw = rel_terms, draw

def finger_item(name, Lg, pmos, fingers, devnets, taps=None):
    """fingers [(dev,Wf)]; devnets dev->(s,d,g); taps [(a,b,tapnet)]
    bulk=tapnet of group. Geometry = gen115 finger_row."""
    if taps is None:
        taps = [(0, len(fingers), devnets['_tap'])]
    pitch = Lg + 2.35
    Wmax = max(w for _, w in fingers)
    goff = [gi*5.2 for gi in range(len(taps))]  # 118 value; 3.7/4.5 caused LVS well shorts (measured)
    def fx(i):
        gi = max(g for g, (a, b, tn) in enumerate(taps) if a <= i)
        return i*pitch + goff[gi]
    fxs = [fx(i) for i in range(len(fingers))]
    aw = fxs[-1] + Lg + 2.0
    rel = []
    for (dev, Wf), fx_ in zip(fingers, fxs):
        s, d, g = devnets[dev]
        ty = Wf-1.0 if Wf >= 2 else Wf/2
        rel += [(s, fx_+0.5, ty, 'M1'), (d, fx_+Lg+1.5, ty, 'M1'),
                (g, fx_+1.0+Lg/2, Wf+0.36, 'M1')]
    for a, b, tn in taps:
        rel.append((tn, fxs[a]-1.5, 0.5, 'M1'))  # via on M1 tap jog
    def draw(cell, x0, y0, bld):
        for gi, (a, b, tn) in enumerate(taps):
            gx0, gx1 = x0+fxs[a], x0+fxs[b-1]+Lg+2.0
            if pmos:
                # NWELL: PCOMP overlap 1.2 sides (>0.43), top Wmax+1.7,
                # bottom -3.7 (tap NCOMP overlap 0.5 >0.12)
                box(cell, 'NWELL', gx0-1.2, y0-3.7, (gx1-gx0)+2.4, Wmax+5.4)
                box(cell, 'PPLUS', gx0-0.5, y0-0.5, (gx1-gx0)+1.0, Wmax+1.0)
            else:
                box(cell, 'NPLUS', gx0-0.5, y0-0.5, (gx1-gx0)+1.0, Wmax+1.0)
            box(cell, 'COMP', gx0, y0-3.2, gx1-gx0, 1.0)
            box(cell, 'NPLUS' if pmos else 'PPLUS', gx0-0.4, y0-3.5,
                (gx1-gx0)+0.8, 1.7)
            box(cell, 'M1', gx0, y0-3.05, gx1-gx0, 0.7)
            x = gx0 + 1.0
            while x < gx1 - 0.5:
                contact(cell, x, y0-2.7); x += 4.0
            tx = x0 + fxs[a] - 1.5
            box(cell, 'M1', tx-0.5, y0-3.05, fxs[a]-(tx-x0-0.5), 0.7)
            box(cell, 'M1', tx-0.25, y0-3.05, 0.5, 3.8)  # tap jog up
        for (dev, Wf), fx_ in zip(fingers, fxs):
            X = x0 + fx_
            box(cell, 'COMP', X, y0, Lg+2.0, Wf)
            box(cell, 'POLY', X+1.0, y0-0.6, Lg, Wf+1.2)
            cys = []; cy = y0 + 1.0
            while cy <= y0 + Wf - 1.0:
                cys.append(cy); cy += 3.9
            if not cys:
                cys = [y0 + Wf/2]
            for cy in cys:
                contact(cell, X+0.5, cy); contact(cell, X+Lg+1.5, cy)
            if Wf > 1.6:
                box(cell, 'M1', X+0.25, y0+0.4, 0.5, Wf-0.8)
                box(cell, 'M1', X+Lg+1.25, y0+0.4, 0.5, Wf-0.8)
            else:
                box(cell, 'M1', X+0.25, y0+Wf/2-0.25, 0.5, 0.5)
                box(cell, 'M1', X+Lg+1.25, y0+Wf/2-0.25, 0.5, 0.5)
            contact(cell, X+1.0+Lg/2, y0+Wf+0.36)
            box(cell, 'M1', X+0.8, y0+Wf+0.1, Lg+0.4, 0.5)
        # registry (bulk = tap of containing group)
        idx = 0
        for a, b, tn in taps:
            for i in range(a, b):
                dev, Wf = fingers[i]
                s, d, g = devnets[dev]
                bld.add_fet(dev, d, g, s, tn,
                            'pfet_03v3' if pmos else 'nfet_03v3', Wf, Lg)
    return Item(name, aw, Wmax, rel, draw)

def rep(dev, n, W): return [(dev, W)]*n
def dum(tap, W): return (f'DUM_{tap}', W)
def dumnet(tap): return (tap, tap, tap)

# ------------------------------------------------------------- resistors
def resistor_item(name, kind, seg_len, cols, pitch, bulk_net,
                  end_nets, dummy=True, entry_dx=0.0, exit_dx=0.0):
    """Serpentine array. kind 'u' = ppolyf_u in NWELL (bulk=bulk_net,
    ntap columns), '3k' = ppolyf_u_3k in substrate (bulk=vss, dummy
    rail to bulk_net). cols = [n_active per column]; chain enters
    col0 bottom-left, links column tops (M3), exits last col
    bottom-left (even counts) . Dummy segment at both ends of each
    column, ends strapped to bulk. end_nets=(entry, exit)."""
    W = 1.0
    nrows = max(cols) + (2 if dummy else 0)
    ah = nrows * pitch
    if kind == 'u':
        col_w = seg_len + 15.2; left_m = 7.6; col_gap = 2.0  # same-pot NWELL gap 2.0
    else:
        col_w = seg_len + 9.0; left_m = 5.5; col_gap = 3.0
    total_w = len(cols)*col_w + (len(cols)-1)*col_gap
    rel = []
    # terminal positions (relative): entry/exit pads, bulk rail/ntaps
    def col_x(ci): return ci*(col_w+col_gap) + left_m
    def pad_x(ci, side):
        x0 = col_x(ci)
        off = 0.8 if kind == 'u' else 0.46
        return x0-off if side == 'L' else x0+seg_len+off
    def row_y(ri): return ri*pitch + W/2
    first_active = 1 if dummy else 0
    rel.append((end_nets[0], pad_x(0, 'L')+entry_dx,
                row_y(first_active), 'M1'))
    last = cols[-1]
    # single column: chain exits at top segment; side L if count even
    exit_row = first_active + last - 1
    exit_side = 'L' if last % 2 == 0 else 'R'
    if len(cols) > 1:
        # chain goes up col0, link at top, down col1, ... exit bottom
        # of last col if even number of cols handled by caller parity:
        # here cols all even => exit bottom-left of last column.
        exit_row, exit_side = first_active, 'L'
    rel.append((end_nets[1], pad_x(len(cols)-1, exit_side)+exit_dx,
                row_y(exit_row), 'M1'))
    if kind == 'u':
        for ci in range(len(cols)):
            rel.append((bulk_net, col_x(ci)-6.1, -1.0, 'M1'))
    else:
        rel.append((bulk_net, col_x(0)-4.5, ah/2, 'M1'))
    def draw(cell, X0, Y0, bld):
        for ci, nact in enumerate(cols):
            x0 = X0 + col_x(ci)
            seq = (['dum'] if dummy else []) + ['act']*nact + \
                  (['dum'] if dummy else [])
            for ri, tag in enumerate(seq):
                sy = Y0 + ri*pitch
                if kind == 'u':
                    box(cell, 'POLY', x0-1.6, sy, seg_len+3.2, W)
                    box(cell, 'PPLUS', x0-2.0, sy-0.4, seg_len+4.0, W+0.8)
                    box(cell, 'SAB', x0, sy-0.28, seg_len, W+0.56)
                    box(cell, 'RESMK', x0, sy, seg_len, W)
                    pads = (x0-0.8, x0+seg_len+0.8)
                    for ex in pads:
                        contact(cell, ex, sy+W/2)
                        box(cell, 'M1', ex-1.8, sy+W/2-0.45, 3.6, 0.9)
                else:
                    box(cell, 'POLY', x0-0.64, sy, seg_len+1.28, W)
                    for px in (x0-0.82, x0+seg_len):
                        box(cell, 'PPLUS', px, sy-0.18, 0.82, W+0.36)
                    sab_h = max(W+0.56, 1.7 if seg_len < 2 else 0)
                    box(cell, 'SAB', x0-0.1, sy+W/2-sab_h/2,
                        seg_len+0.2, sab_h)
                    box(cell, 'RESMK', x0, sy, seg_len, W)
                    box(cell, 'RESISTOR', x0-1.04, sy-0.4,
                        seg_len+2.08, W+0.8)
                    pads = (x0-0.46, x0+seg_len+0.46)
                    for ex in pads:
                        contact(cell, ex, sy+W/2)
                        box(cell, 'M1', ex-0.45, sy+W/2-0.45, 0.9, 0.9)
                if tag == 'dum':
                    bld.add_res(f'{name}_dum{ci}_{ri}', bulk_net, bulk_net,
                                'vdd' if kind == 'u' else 'vss',
                                'ppolyf_u' if kind == 'u' else 'ppolyf_u_3k',
                                seg_len, W)
                    # strap dummy pads to bulk columns/rail
                    if kind == 'u':
                        box(cell, 'M1', x0-6.6, sy+W/2-0.45,
                            (pads[0]-1.8)-(x0-6.6)+3.6, 0.9)
                        box(cell, 'M1', pads[1]-1.8, sy+W/2-0.45,
                            (x0+seg_len+6.6)-(pads[1]-1.8), 0.9)
                    else:
                        box(cell, 'M1', X0+col_x(0)-4.95, sy+W/2-0.45,
                            pads[1]+0.45-(X0+col_x(0)-4.95), 0.9)
            # U-turn straps between consecutive active segments.
            # Column direction: even ci bottom->top, odd ci top->bottom
            # (chain order); geometry same either way.
            act_rows = list(range(first_active, first_active+nact))
            for k in range(nact-1):
                ri, rj = act_rows[k], act_rows[k+1]
                sy, sy2 = Y0+ri*pitch+W/2, Y0+rj*pitch+W/2
                # seg k exit side: even k -> right (entry left)
                side = 'R' if k % 2 == 0 else 'L'
                if kind == 'u':
                    if side == 'R':
                        sx = x0+seg_len+3.2
                        box(cell, 'M1', sx, sy-0.45, 0.9, (sy2-sy)+0.9)
                        box(cell, 'M1', x0+seg_len+0.35, sy-0.45, 3.75, 0.9)
                        box(cell, 'M1', x0+seg_len+0.35, sy2-0.45, 3.75, 0.9)
                    else:
                        sx = x0-4.1
                        box(cell, 'M1', sx, sy-0.45, 0.9, (sy2-sy)+0.9)
                        box(cell, 'M1', sx, sy-0.45, 3.75, 0.9)
                        box(cell, 'M1', sx, sy2-0.45, 3.75, 0.9)
                else:
                    if side == 'R':
                        sx = x0+seg_len+2.2
                        box(cell, 'M1', sx, sy-0.45, 0.9, (sy2-sy)+0.9)
                        box(cell, 'M1', x0+seg_len+0.01, sy-0.45, 3.09, 0.9)
                        box(cell, 'M1', x0+seg_len+0.01, sy2-0.45, 3.09, 0.9)
                    else:
                        sx = x0-3.1
                        box(cell, 'M1', sx, sy-0.45, 0.9, (sy2-sy)+0.9)
                        box(cell, 'M1', sx, sy-0.45, 3.09, 0.9)
                        box(cell, 'M1', sx, sy2-0.45, 3.09, 0.9)
            if kind == 'u':
                box(cell, 'NWELL', x0-7.6, Y0-3.0, seg_len+15.2, ah+6.0)
                for tx in (x0-6.6, x0+seg_len+5.6):
                    box(cell, 'COMP', tx, Y0-2.0, 1.0, ah+4.0)
                    box(cell, 'NPLUS', tx-0.4, Y0-2.4, 1.8, ah+4.8)
                    box(cell, 'M1', tx, Y0-2.0, 1.0, ah+4.0)
                    cy = Y0-1.0
                    while cy < Y0+ah+1.5:
                        contact(cell, tx+0.5, cy); cy += 6.0
        if kind == '3k':
            rx = X0 + col_x(0) - 4.95
            box(cell, 'M1', rx, Y0-1.0, 0.9, ah+2.0)  # bulk rail
        # inter-column top link on M3 (pads at top active row, left)
        for ci in range(len(cols)-1):
            top_row = first_active + cols[ci] - 1
            py = Y0 + top_row*pitch + W/2
            xa = X0 + pad_x(ci, 'L'); xb = X0 + pad_x(ci+1, 'L')
            # via stacks offset +2.2 from pad centres so they do not
            # land on the entry/exit M2 stubs in the pad columns
            for px in (xa, xb):
                box(cell, 'M1', px-0.45, py-0.45, 3.1, 0.9)
                box(cell, 'M2', px+2.2-0.45, py-0.45, 0.9, 0.9)
                via(cell, 'VIA1', px+2.2, py); via(cell, 'VIA2', px+2.2, py)
            box(cell, 'M3', xa+2.2-0.45, py-0.45, (xb-xa)+0.9, 0.9)
        for (px, py, dx) in [(X0+pad_x(0, 'L'), Y0+row_y(first_active),
                              entry_dx),
                             (X0+pad_x(len(cols)-1, exit_side),
                              Y0+row_y(exit_row), exit_dx)]:
            if dx:
                lx = min(px, px+dx)-0.45
                box(cell, 'M1', lx, py-0.45, abs(dx)+0.9, 0.9)
        total_len = sum(cols)*seg_len
        bld.add_res(name, end_nets[0], end_nets[1],
                    'vdd' if kind == 'u' else 'vss',
                    'ppolyf_u' if kind == 'u' else 'ppolyf_u_3k',
                    total_len, W)
    return Item(name, total_w, ah, rel, draw)

# ------------------------------------------------------------------ caps
def cap_item(name, w, h, top_net, bot_net):
    """Mission121 5LM MIM-B: bottom M4 (+0.6 enc) / top FUSETOP+M5,
    CAPMK=bottom extent, MIMLMK 0.1 strip at fusetop bottom edge,
    VIA4 sea inside fusetop (same grid as 119 VIA3 sea).
    Terminals/positions/kinds identical to Mission119.
    Bottom (left, kind M2): M4 tab extension to x-2.0 -> VIA4 at
    x-1.3 (1.17 from fusetop edge, outside virtual bottom x-1.06)
    -> M5 stub (right edge x-0.8, 0.8 clear of top plate) -> VIA4
    at terminal x-4.0 -> separate M4 pad (right edge x-3.5, 2.44
    from virtual bottom, MIMTM.1 >=1.2) -> VIA3 -> M3 pad -> VIA2
    -> M2 terminal pad. Bottom plate connects only through VIA4
    (MIMTM.10: no VIA3 on bottom M4).
    Top (right, kind M3): M5 tab -> VIA4 at terminal x+w+3.9 ->
    M4 pad (left edge x+w+3.4, 2.8 from virtual bottom) -> VIA3 ->
    M3 terminal pad (route adds VIA2 stub as in 119)."""
    iw, ih = w+9.0, h+1.2
    tx, ty = 4.5, 0.6          # top plate origin in item coords
    mid = ty + h/2
    rel = [(bot_net, tx-4.0, mid, 'M2'), (top_net, tx+w+3.9, mid, 'M3')]
    def draw(cell, X0, Y0, bld):
        x, y = X0+tx, Y0+ty
        my = Y0+mid
        box(cell, 'M4', x-0.6, y-0.6, w+1.2, h+1.2)   # bottom plate
        box(cell, 'CAPMK', x-0.6, y-0.6, w+1.2, h+1.2)
        box(cell, 'M5', x, y, w, h)                   # top plate
        box(cell, 'FUSETOP', x, y, w, h)
        box(cell, 'MIMLMK', x, y, w, 0.1)
        if h <= 2.5:
            vx = x+2.0
            while vx < x+w-0.6:
                via(cell, 'VIA4', vx, y+h/2); vx += 4.0
        else:
            vx = x+2.0
            while vx < x+w-0.6:
                vy = y+2.0
                while vy < y+h-0.6:
                    via(cell, 'VIA4', vx, vy); vy += 4.0
                vx += 4.0
        # bottom tab left: M4 extension + VIA4 up to M5 stub, back
        # down VIA4 to isolated M4 pad, then VIA3/M3/VIA2/M2 stack
        box(cell, 'M4', x-2.0, my-0.5, 2.0, 1.0)
        via(cell, 'VIA4', x-1.3, my)
        box(cell, 'M5', x-4.5, my-0.5, 3.7, 1.0)
        box(cell, 'M4', x-4.5, my-0.5, 1.0, 1.0)
        via(cell, 'VIA4', x-4.0, my)
        box(cell, 'M3', x-4.5, my-0.5, 1.0, 1.0)
        via(cell, 'VIA3', x-4.0, my)
        box(cell, 'M2', x-4.5, my-0.5, 1.0, 1.0)
        via(cell, 'VIA2', x-4.0, my)
        # top tab right: M5 tab, VIA4 down to M4 pad, VIA3 to M3 pad
        box(cell, 'M5', x+w, my-0.5, 4.4, 1.0)
        px = x+w+3.9
        box(cell, 'M4', px-0.5, my-0.5, 1.0, 1.0)
        via(cell, 'VIA4', px, my)
        box(cell, 'M3', px-0.5, my-0.5, 1.0, 1.0)
        via(cell, 'VIA3', px, my)
        bld.add_cap(name, top_net, bot_net, w, h)
    return Item(name, iw, ih, rel, draw)

def composite_item(name, sub_items, auto_dx=False):
    """sub_items [(item, dx, dy)] stacked/placed in one item.
    auto_dx: search extra dx per sub-item so M2 stub x of different
    nets are >=0.72 apart (stacked items otherwise short stubs)."""
    if auto_dx:
        placed = []; out = []
        for it, dx, dy in sub_items:
            best = None
            for cand in [dx + k*0.05 for k in range(0, 161)]:
                xs = [(n, cand+rx) for n, rx, ry, kd in it.rel_terms]
                ms = min([abs(x1-x2) for n1, x1 in xs for n2, x2 in placed
                          if n1 != n2] + [99.0])
                if ms >= 0.72:
                    best = cand; break
                if best is None or ms > best[1]:
                    best = (cand, ms)
            cand = best if isinstance(best, float) else best[0]
            out.append((it, cand, dy))
            placed += [(n, cand+rx) for n, rx, ry, kd in it.rel_terms]
        sub_items = out
    w = max(dx+it.w for it, dx, dy in sub_items)
    h = max(dy+it.h for it, dx, dy in sub_items)
    rel = []
    for it, dx, dy in sub_items:
        rel += [(n, dx+x, dy+y, k) for n, x, y, k in it.rel_terms]
    def draw(cell, X0, Y0, bld):
        for it, dx, dy in sub_items:
            it.draw(cell, X0+dx, Y0+dy, bld)
    return Item(name, w, h, rel, draw)


def dummy_poly_item(name, w, h):
    """Dummy poly field: salicided poly stripes pitch2.3 tied to vss
    rail (density/matching environment, no resistor device markers,
    so nothing extracts). One vss terminal at rail."""
    rel = [('vss', 1.0, h/2, 'M1')]
    def draw(cell, X0, Y0, bld):
        box(cell, 'M1', X0+0.55, Y0, 0.9, h)
        y = Y0 + 0.65
        while y + 1.0 <= Y0 + h:
            box(cell, 'POLY', X0+1.0, y, w-2.0, 1.0)
            box(cell, 'M1', X0+0.55, y+0.05, 2.9, 0.9)
            contact(cell, X0+2.0, y+0.5)
            y += 2.3
    return Item(name, w, h, rel, draw)

# --------------------------------------------------------------- builder
class Builder:
    def __init__(self, cell_name, nets, external):
        self.cell = ly.create_cell(cell_name)
        self.name = cell_name
        self.nets = nets                # ordered, for bus/trunk order
        self.external = external
        self.bands = []                 # (name, terms, ch_y, y, h)
        self.y = 8.0
        self.x0 = 7.0
        self.fets = {}                  # (d,g,s,b,type,L) -> [W, {devs}]
        self.res = []                   # (name,a,b,bulk,type,L,W)
        self.caps = []                  # (name,top,bot,w,h)
        self.info = {'bands': {}, 'items': {}}
        self.warnings = []
    def add_fet(self, dev, d, g, s, b, typ, W, Lg):
        e = self.fets.setdefault((d, g, s, b, typ, Lg), [0.0, set()])
        e[0] += W; e[1].add(dev)
    def add_res(self, name, a, b, bulk, typ, length, W):
        self.res.append((name, a, b, bulk, typ, length, W))
    def add_cap(self, name, top, bot, w, h):
        self.caps.append((name, top, bot, w, h))
    def place_band(self, name, items, gap=3.9, gaps=None, min_channel=0.0,
                   ch_offset=1.0, top_pad=1.4):
        """items side by side; auto-shift dx (0..4, 0.05 step) so stub
        x of different nets in band are >=0.72 apart."""
        y = self.y
        placed = []                     # (net, abs_x)
        terms = {}
        cursor = self.x0
        band_h = 0.0
        for ii, it in enumerate(items):
            best = None
            for dx in [0.0] + sorted([k*0.05 for k in range(-40, 81)],
                                     key=abs):
                xs = [(n, cursor+dx+rx) for n, rx, ry, kd in it.rel_terms]
                ok = True; minsep = 99.0
                for n1, x1 in xs:
                    for n2, x2 in placed:
                        if n1 != n2:
                            minsep = min(minsep, abs(x1-x2))
                            if abs(x1-x2) < 0.72:
                                ok = False
                    for n2, x2 in xs:
                        if n1 != n2 and (x1, n1) != (x2, n2):
                            minsep = min(minsep, abs(x1-x2))
                            if abs(x1-x2) < 0.72:
                                ok = False
                if ok:
                    best = (dx, minsep); break
                if best is None or minsep > best[1]:
                    best = (dx, minsep)
            dx, minsep = best
            if minsep < 0.72:
                self.warnings.append(
                    f'{self.name}/{name}/{it.name} stub minsep {minsep:.2f}')
            it.draw(self.cell, cursor+dx, y, self)
            for n, rx, ry, kd in it.rel_terms:
                terms.setdefault(n, []).append((cursor+dx+rx, y+ry, kd))
                placed.append((n, cursor+dx+rx))
            self.info['items'][it.name] = dict(
                band=name, x=round(cursor+dx, 2), y=round(y, 2),
                w_um=round(it.w, 2), h_um=round(it.h, 2))
            cursor += dx + it.w + (gaps[ii] if gaps and ii < len(gaps) else gap)
            band_h = max(band_h, it.h)
        row_w = cursor - (gaps[-1] if gaps else gap) - self.x0
        ch_y = y + band_h + ch_offset
        n_nets = len(terms)
        # M3 bus pitch 0.75 (w0.44, space0.31>0.28), no padding;
        # min_channel enforces NWELL/implant clearance to next band
        top = max(ch_y + (n_nets-1)*0.75 + top_pad,
                  y + band_h + min_channel)
        self.bands.append((name, terms, ch_y))
        self.info['bands'][name] = dict(y=round(y, 2),
            h_um=round(top-y, 2), row_w_um=round(row_w, 2), nets=n_nets)
        self.y = top
        return top
    def route(self):
        cell = self.cell
        bus_ys = {n: [] for n in self.nets}
        band_buses = []
        self._bus_um = {}; self._stub_um = {}
        for name, terms, ch_y in self.bands:
            nets = sorted(terms, key=lambda n: self.nets.index(n))
            buses = {}
            for ti, net in enumerate(nets):
                by = ch_y + ti*0.75
                buses[net] = by; bus_ys[net].append(by)
            band_buses.append((name, terms, buses))
        top_y = self.y + 2.0
        spans = {}
        for n in self.nets:
            if not bus_ys[n]:
                self.warnings.append(f'{self.name} net {n} no terminal')
                continue
            lo, hi = min(bus_ys[n]), max(bus_ys[n])
            if n in self.external:
                hi = top_y
            lo, hi = lo-0.5, hi+0.5
            if hi-lo < 1.8:
                mid = (lo+hi)/2; lo, hi = mid-0.9, mid+0.9
            spans[n] = (lo, hi)
        tracks = []; trunk_x = {}
        for n in sorted(spans, key=lambda n: (spans[n][0],
                                              self.nets.index(n))):
            lo, hi = spans[n]
            for ti, tr in enumerate(tracks):
                if all(hi + 0.5 < o[0] or lo - 0.5 > o[1] for o in tr):
                    tr.append((lo, hi)); trunk_x[n] = ti; break
            else:
                tracks.append([(lo, hi)]); trunk_x[n] = len(tracks)-1
        row_right = max(v['x']+v['w_um'] for v in self.info['items'].values())
        spine_l = row_right + 2.8
        pitch_t = 0.92  # M4 top w0.44 space0.48>0.46 (11K)
        trunk_cx = {n: spine_l + 0.22 + trunk_x[n]*pitch_t for n in trunk_x}
        spine_r = spine_l + len(tracks)*pitch_t
        for name, terms, buses in band_buses:
            for net, ts in terms.items():
                by = buses[net]
                xs = [t[0] for t in ts]
                bx0 = min(min(xs)-2.5, trunk_cx[net]-0.3)
                bx1 = max(max(xs)+2.5, trunk_cx[net]+0.3)
                self._bus_um[net] = self._bus_um.get(net,0)+(bx1-bx0)
                self._stub_um[net] = self._stub_um.get(net,0)+sum(abs(by-t[1]) for t in ts)
                box(cell, 'M3', bx0, by-0.22, bx1-bx0, 0.44)
                via(cell, 'VIA3', trunk_cx[net], by)
                for tx, ty, kd in ts:
                    if kd == 'M1':
                        via(cell, 'VIA1', tx, ty)
                    elif kd == 'M3':
                        via(cell, 'VIA2', tx, ty)
                    ylo, yhi = min(ty, by), max(ty, by)
                    box(cell, 'M2', tx-0.2, ylo-0.25, 0.4,
                        (yhi+0.25)-(ylo-0.25))
                    via(cell, 'VIA2', tx, by)
        for n, (lo, hi) in spans.items():
            box(cell, 'M4', trunk_cx[n]-0.22, lo, 0.44, hi-lo)
            cell.shapes(L['M4LBL']).insert(db.Text(
                n.upper(), db.Trans(db.Vector(round(trunk_cx[n]*1000),
                                              round((hi-0.5)*1000)))))
        # guard ring frame tied to vss trunk
        gx0, gy0, gx1, gy1 = 2.0, 2.0, spine_r+2.8, top_y+1.4
        for (x0_, y0_, w_, h_) in [(gx0, gy0, gx1-gx0, 1.2),
                                   (gx0, gy1-1.2, gx1-gx0, 1.2),
                                   (gx0, gy0, 1.2, gy1-gy0),
                                   (gx1-1.2, gy0, 1.2, gy1-gy0)]:
            box(cell, 'COMP', x0_, y0_, w_, h_)
            box(cell, 'PPLUS', x0_-0.4, y0_-0.4, w_+0.8, h_+0.8)
            box(cell, 'M1', x0_, y0_, w_, h_)
            xx = x0_ + 1.0
            while xx < x0_ + w_ - 0.5 and h_ <= 1.2:
                contact(cell, xx, y0_+0.6); xx += 6.0
        via(cell, 'VIA1', trunk_cx['vss'], 2.6)
        box(cell, 'M2', trunk_cx['vss']-0.25, 2.35, 0.5, 3.0)
        via(cell, 'VIA2', trunk_cx['vss'], 5.1)
        box(cell, 'M3', trunk_cx['vss']-0.3, 4.8, 0.6, 0.6)
        via(cell, 'VIA3', trunk_cx['vss'], 5.1)
        if spans['vss'][0] > 4.8:
            box(cell, 'M4', trunk_cx['vss']-0.22, 4.8, 0.44,
                spans['vss'][0]-4.8)
        self.info['route_um'] = {
            n: dict(bus_um=round(self._bus_um.get(n,0),1),
                    stub_um=round(self._stub_um.get(n,0),1),
                    trunk_um=round(spans[n][1]-spans[n][0],1),
                    n_buses=len(bus_ys[n])) for n in spans}
        bb = cell.bbox()
        self.info.update(
            bbox_um=[bb.left/1000, bb.bottom/1000, bb.right/1000,
                     bb.top/1000],
            w_um=round(bb.width()/1000, 2), h_um=round(bb.height()/1000, 2),
            area_um2=round(bb.width()/1000*bb.height()/1000),
            aspect_w_h=round(bb.width()/bb.height(), 3),
            spine_tracks=len(tracks),
            spine_w_um=round(len(tracks)*pitch_t, 2),
            warnings=self.warnings)
        return self.info
    def augmented(self, header):
        lines = [header, f".subckt {self.name} " + " ".join(self.nets)]
        for i, ((d, g, s, b, typ, Lg), (W, devs)) in enumerate(
                sorted(self.fets.items())):
            lines.append(f"M{sorted(devs)[0]}_{i} {d} {g} {s} {b} {typ} "
                         f"w={W:g}u l={Lg:g}u")
        sheet = {'ppolyf_u': 350, 'ppolyf_u_3k': 3000}
        for name, a, b, bulk, typ, length, W in self.res:
            r = sheet[typ]*length/W
            lines.append(f"R{name} {a} {b} {bulk} {r:g} {typ} "
                         f"L={length:g}U W={W:g}U")
        for name, top, bot, w, h in self.caps:
            lines.append(f"C{name} {top} {bot} cap_mim_2f0fF "
                         f"l={w:g}u w={h:g}u")
        lines += [f".ends {self.name}", ""]
        return "\n".join(lines)

# ------------------------------------------------------------ const DAC
def seg_seq_const():
    half = [7, 6, 7, 5, 7, 6, 7, 4, 7, 6, 7, 5, 7, 6, 7]
    S = half + [2, 0, 3, 1] + half[::-1]
    assert len(S) == 34
    cnt = collections.Counter(S)
    assert [cnt[k] for k in range(8)] == [1, 1, 1, 1, 2, 4, 8, 16], cnt
    # paired segments k4..k7 palindromic => coincident centroid;
    # fold rowA=S[:17], rowB=reverse(S[17:]) => 2D centroid centre.
    for k in range(4, 8):
        pos = [i for i, v in enumerate(S) if v == k]
        assert sum(pos)/len(pos) == 16.5, (k, pos)
    return S

def build_const():
    nets = (['vdd', 'vss', 'vref'] + [f's{k}' for k in range(8)] +
            [f'sb{k}' for k in range(8)] +
            ['dl', 'vr', 'tail', 'nbias', 'gp', 'gpcap', 'gpd', 'prd',
             'gpcm', 'gpc', 'std'] + [f'd{k}' for k in range(8)] +
            [f'c{k}' for k in range(8)] +
            ['na', 'nb', 'gn', 'gnb', 'nbc', 'nbd', 'yb', 'yo'])
    ext = set(nets[:19])
    b = Builder('BG119_DAC_CONST', nets, ext)
    amp_dev = {'a1': ('tail', 'dl', 'vr'), 'a2': ('tail', 'gp', 'vref'),
               'atail': ('vss', 'tail', 'nbias'),
               'abias': ('vss', 'nbias', 'nbias'),
               'DUM_vss': dumnet('vss'), '_tap': 'vss'}
    ref_dev = {'pref': ('vdd', 'prd', 'gp'),
               'pgpc1': ('vdd', 'gpcm', 'gpcm'),
               'pgpc2': ('gpcm', 'gpc', 'gpc'),
               'DUM_vdd': dumnet('vdd'), 'DUM_gpcm': dumnet('gpcm')}
    # Dummy poly field fills strip beside tall Rref/Rbias field:
    # density + matching environment, tied vss, same 2.3 pitch.
    b.place_band('RREF_RBIAS_DUM', [
        resistor_item('Rref', 'u', 56.425, [40, 40], 2.3, 'vdd',
                      ('vr', 'vss')),
        resistor_item('Rbias', '3k', 20.0, [36], 2.3, 'vss',
                      ('vdd', 'nbias'), exit_dx=-1.6),
        dummy_poly_item('DumField', 21, 96.6)], min_channel=8.2)
    # band 2: servo amp + ref branch + nbc NMOS bias
    b.place_band('AMP_REF', [
        finger_item('Xnnbc', 1.0, False,
                    [dum('vss', 3), ('nnbc', 3), dum('vss', 3)],
                    {'nnbc': ('yb', 'nbc', 'nbc'), 'DUM_vss': dumnet('vss'),
                     '_tap': 'vss'}),
        finger_item('Xnnb', 2.0, False,
                    [dum('vss', 3), ('nnb', 3), dum('vss', 3)],
                    {'nnb': ('vss', 'yb', 'yb'), 'DUM_vss': dumnet('vss'),
                     '_tap': 'vss'}),
        finger_item('AMP_N', 2.0, False,
                    [dum('vss', 10), ('a1', 10), ('a2', 10), ('a2', 10),
                     ('a1', 10), ('atail', 10), ('abias', 10),
                     dum('vss', 10)], amp_dev),
        finger_item('AMP_P', 2.0, True,
                    [dum('vdd', 10), ('alp1', 10), ('alp2', 10),
                     dum('vdd', 10)],
                    {'alp1': ('vdd', 'dl', 'dl'), 'alp2': ('vdd', 'gp', 'dl'),
                     'DUM_vdd': dumnet('vdd'), '_tap': 'vdd'}),
        finger_item('REF_P', 2.0, True,
                    [dum('vdd', 6)] + rep('pref', 4, 6) + [dum('vdd', 6),
                     dum('vdd', 3), ('pgpc1', 3), dum('vdd', 3),
                     dum('gpcm', 3), ('pgpc2', 3), dum('gpcm', 3)],
                    ref_dev, taps=[(0, 6, 'vdd'), (6, 9, 'vdd'),
                                   (9, 12, 'gpcm')]),
        finger_item('Xprec', 1.0, True,
                    [dum('prd', 6)] + rep('prec', 2, 6) + [dum('prd', 6)],
                    {'prec': ('prd', 'vr', 'gpc'), 'DUM_prd': dumnet('prd'),
                     '_tap': 'prd'}),
        finger_item('Xngpc', 2.0, False,
                    [dum('vss', 1), ('ngpc', 1), dum('vss', 1)],
                    {'ngpc': ('vss', 'gpc', 'nbias'),
                     'DUM_vss': dumnet('vss'), '_tap': 'vss'})],
        min_channel=5.2)
    # band 2b: standing source + nbc PMOS bias (gp/gpc nodes)
    b.place_band('STAND_BIAS', [
        finger_item('Xpstand', 6.0, True,
                    [dum('vdd', 14.705)] + rep('pstand', 6, 14.705)
                    + [dum('vdd', 14.705)],
                    {'pstand': ('vdd', 'std', 'gp'),
                     'DUM_vdd': dumnet('vdd'), '_tap': 'vdd'}),
        finger_item('Xpstandc', 3.0, True,
                    [dum('std', 9)] + rep('pstandc', 2, 9) + [dum('std', 9)],
                    {'pstandc': ('std', 'vref', 'gpc'),
                     'DUM_std': dumnet('std'), '_tap': 'std'}),
        finger_item('Xpnb', 2.0, True,
                    [dum('vdd', 6)] + rep('pnb', 2, 6) + [dum('vdd', 6)],
                    {'pnb': ('vdd', 'nbd', 'gp'), 'DUM_vdd': dumnet('vdd'),
                     '_tap': 'vdd'}),
        finger_item('Xpbnbc', 1.0, True,
                    [dum('nbd', 6), ('pbnbc', 6), dum('nbd', 6)],
                    {'pbnbc': ('nbd', 'nbc', 'gpc'),
                     'DUM_nbd': dumnet('nbd'), '_tap': 'nbd'}),
        dummy_poly_item('DumStand', 65, 13.8)],
        min_channel=5.2, top_pad=1.7)
    # band 3: XCgp MIM 160x25 (shape preserved)
    b.place_band('XCGP', [cap_item('XCgp', 160.0, 25.0, 'vdd', 'gpcap'),
        dummy_poly_item('DumCap', 29, 23.0)], min_channel=3.2, ch_offset=1.7)
    S = seg_seq_const()
    segW = [1.5, 3, 6, 12, 12, 12, 12, 12]
    seg_dev = {f'pd{k}': ('vdd', f'd{k}', 'gpd') for k in range(8)}
    seg_dev.update({'DUM_vdd': dumnet('vdd'), '_tap': 'vdd'})
    # band 4: output sink beside segment row A (vref node, fills width)
    b.place_band('OUT_SEG_A', [
        finger_item('Xnout', 6.0, False,
                    [dum('vss', 9)] + rep('nout', 2, 9) + [dum('vss', 9)],
                    {'nout': ('vss', 'yo', 'gn'), 'DUM_vss': dumnet('vss'),
                     '_tap': 'vss'}),
        finger_item('Xnoutc', 3.0, False,
                    [dum('vss', 9)] + rep('noutc', 2, 9) + [dum('vss', 9)],
                    {'noutc': ('yo', 'vref', 'nbc'),
                     'DUM_vss': dumnet('vss'), '_tap': 'vss'}),
        finger_item('SEG_A', 4.0, True,
                    [dum('vdd', 12)] + [(f'pd{k}', segW[k]) for k in S[:17]]
                    + [dum('vdd', 12)], seg_dev)],
        gaps=[2.5, 3.9], min_channel=7.4, top_pad=1.7)
    # band 5: segment row B + compact compensation (Rz / XCmil / Rgpd)
    comp = composite_item('COMP', [
        (cap_item('XCmil', 12.5, 2.0, 'vr', 'gp'), 0, 0),
        (resistor_item('Rgpd', '3k', 1.0, [1], 3.0, 'vss',
                       ('gp', 'gpd')), 31, 0.5),
        (resistor_item('Rz', '3k', 33.0, [1], 3.0, 'vss',
                       ('gp', 'gpcap')), 2, 5)])
    b.place_band('SEG_B_COMP', [
        finger_item('SEG_B', 4.0, True,
                    [dum('vdd', 12)]
                    + [(f'pd{k}', segW[k]) for k in S[17:][::-1]]
                    + [dum('vdd', 12)], seg_dev),
        comp], min_channel=7.4)
    # band 6: segment cascodes grouped by segment (own NWELL, bulk=dk)
    order = [1, 3, 5, 7, 6, 4, 2, 0]
    counts = [1, 1, 1, 1, 2, 4, 8, 16]
    fingers = []; taps = []; casc_dev = {}
    for gi, k in enumerate(order):
        a = len(fingers)
        if gi == 0:
            fingers.append(dum(f'd{k}', segW[k]))
            casc_dev[f'DUM_d{k}'] = dumnet(f'd{k}')
        fingers += rep(f'pdc{k}', counts[k], segW[k])
        if gi == len(order)-1:
            fingers.append(dum(f'd{k}', segW[k]))
            casc_dev[f'DUM_d{k}'] = dumnet(f'd{k}')
        taps.append((a, len(fingers), f'd{k}'))
        casc_dev[f'pdc{k}'] = (f'd{k}', f'c{k}', 'gpc')
    b.place_band('SEG_CASC', [
        finger_item('SEG_CASC', 1.0, True, fingers, casc_dev, taps=taps),
        dummy_poly_item('DumCasc', 29, 13.8)], min_channel=6.7)
    # band 7: attenuation/dump ABBA + switches (NMOS gaps 2.5)
    abba = ['na_d', 'nb_d', 'nb_d', 'na_d', 'na_d', 'nb_d', 'nb_d', 'na_d']
    abba_c = ['na_c', 'nb_c', 'nb_c', 'na_c', 'na_c', 'nb_c', 'nb_c', 'na_c']
    sw_f = [dum('vss', 8)]
    sw_dev = {'DUM_vss': dumnet('vss'), '_tap': 'vss'}
    for k in range(8):
        w = 2 if k < 4 else (4 if k < 6 else 8)
        sw_f += [(f'sw{k}a', w), (f'sw{k}b', w)]
        sw_dev[f'sw{k}a'] = ('na', f'c{k}', f's{k}')
        sw_dev[f'sw{k}b'] = ('nb', f'c{k}', f'sb{k}')
    sw_f += [dum('vss', 8)]
    b.place_band('ATT_SW', [
        finger_item('ATT_DIODE', 6.0, False,
                    [dum('vss', 18)] + [(d, 18) for d in abba]
                    + [dum('vss', 18)],
                    {'na_d': ('vss', 'gn', 'gn'), 'nb_d': ('vss', 'gnb', 'gnb'),
                     'DUM_vss': dumnet('vss'), '_tap': 'vss'}),
        finger_item('ATT_CASC', 3.0, False,
                    [dum('vss', 18)] + [(d, 18) for d in abba_c]
                    + [dum('vss', 18)],
                    {'na_c': ('gn', 'na', 'nbc'), 'nb_c': ('gnb', 'nb', 'nbc'),
                     'DUM_vss': dumnet('vss'), '_tap': 'vss'}),
        finger_item('SWITCH', 1.0, False, sw_f, sw_dev)],
        gaps=[2.5, 2.5])
    b.info['seg_order_S'] = S
    b.info['seg_casc_group_order'] = order
    return b


# ------------------------------------------------------------- PTAT DAC
def build_ptat():
    nets = (['vdd', 'vss', 'vref', 'pg', 'vbc'] +
            [f't{k}' for k in range(6)] + [f'tb{k}' for k in range(6)] +
            ['std'] + [f'd{k}' for k in range(6)] +
            [f'c{k}' for k in range(6)] +
            ['na', 'nb', 'gn', 'gnb', 'nbc', 'nbd', 'yb', 'yo'])
    ext = set(nets[:17])
    b = Builder('BG119_DAC_PTAT', nets, ext)
    S = [5, 4, 5, 2, 0, 3, 1, 5, 4, 5]
    cnt = collections.Counter(S)
    assert [cnt[k] for k in range(6)] == [1, 1, 1, 1, 2, 4], cnt
    for k in (4, 5):
        pos = [i for i, v in enumerate(S) if v == k]
        assert sum(pos)/len(pos) == 4.5, (k, pos)
    segW = [2.05, 4.1, 8.2, 16.4, 16.4, 16.4]
    seg_dev = {f'pd{k}': ('vdd', f'd{k}', 'pg') for k in range(6)}
    seg_dev.update({'DUM_vdd': dumnet('vdd'), '_tap': 'vdd'})
    b.place_band('SEG_A', [
        finger_item('SEG_A', 20.0, True,
                    [dum('vdd', 16.4)] + [(f'pd{k}', segW[k]) for k in S[:5]]
                    + [dum('vdd', 16.4)], seg_dev),
        dummy_poly_item('DumSegA', 29, 16.1)], min_channel=7.4)
    b.place_band('SEG_B', [
        finger_item('SEG_B', 20.0, True,
                    [dum('vdd', 16.4)]
                    + [(f'pd{k}', segW[k]) for k in S[5:][::-1]]
                    + [dum('vdd', 16.4)], seg_dev),
        dummy_poly_item('DumSegB', 29, 16.1)], min_channel=7.4)
    # cascodes grouped (bulk=dk) + switches + nbc PMOS bias (top band:
    # t/tb external spans short)
    order = [1, 3, 5, 4, 2, 0]
    counts = [1, 1, 1, 1, 2, 4]
    fingers = []; taps = []; casc_dev = {}
    for gi, k in enumerate(order):
        a = len(fingers)
        if gi == 0:
            fingers.append(dum(f'd{k}', segW[k]))
            casc_dev[f'DUM_d{k}'] = dumnet(f'd{k}')
        fingers += rep(f'pdc{k}', counts[k], segW[k])
        if gi == len(order)-1:
            fingers.append(dum(f'd{k}', segW[k]))
            casc_dev[f'DUM_d{k}'] = dumnet(f'd{k}')
        taps.append((a, len(fingers), f'd{k}'))
        casc_dev[f'pdc{k}'] = (f'd{k}', f'c{k}', 'vbc')
    sw_f = [dum('vss', 8)]
    sw_dev = {'DUM_vss': dumnet('vss'), '_tap': 'vss'}
    for k in range(6):
        w = 2 if k < 3 else (4 if k < 5 else 8)
        sw_f += [(f'sw{k}a', w), (f'sw{k}b', w)]
        sw_dev[f'sw{k}a'] = ('na', f'c{k}', f't{k}')
        sw_dev[f'sw{k}b'] = ('nb', f'c{k}', f'tb{k}')
    sw_f += [dum('vss', 8)]
    b.place_band('CASC_SW', [
        finger_item('SEG_CASC', 1.0, True, fingers, casc_dev, taps=taps),
        finger_item('SWITCH', 1.0, False, sw_f, sw_dev),
        finger_item('Xpnb', 2.0, True,
                    [dum('vdd', 1.7), ('pnb', 1.7), dum('vdd', 1.7)],
                    {'pnb': ('vdd', 'nbd', 'pg'), 'DUM_vdd': dumnet('vdd'),
                     '_tap': 'vdd'}),
        finger_item('Xpbnbc', 1.0, True,
                    [dum('nbd', 1.7), ('pbnbc', 1.7), dum('nbd', 1.7)],
                    {'pbnbc': ('nbd', 'nbc', 'vbc'),
                     'DUM_nbd': dumnet('nbd'), '_tap': 'nbd'}),
        dummy_poly_item('DumCasc', 41, 16.1)],
        gaps=[3.9, 2.5, 3.9, 3.9], min_channel=6.7)
    # attenuation/dump ABBA (NMOS bias moved to SEG_A strip)
    abba = ['na_d', 'nb_d', 'nb_d', 'na_d', 'na_d', 'nb_d', 'nb_d', 'na_d']
    abba_c = ['na_c', 'nb_c', 'nb_c', 'na_c', 'na_c', 'nb_c', 'nb_c', 'na_c']
    b.place_band('ATT', [
        finger_item('ATT_DIODE', 6.0, False,
                    [dum('vss', 18)] + [(d, 18) for d in abba]
                    + [dum('vss', 18)],
                    {'na_d': ('vss', 'gn', 'gn'), 'nb_d': ('vss', 'gnb', 'gnb'),
                     'DUM_vss': dumnet('vss'), '_tap': 'vss'}),
        finger_item('ATT_CASC', 3.0, False,
                    [dum('vss', 18)] + [(d, 18) for d in abba_c]
                    + [dum('vss', 18)],
                    {'na_c': ('gn', 'na', 'nbc'), 'nb_c': ('gnb', 'nb', 'nbc'),
                     'DUM_vss': dumnet('vss'), '_tap': 'vss'}),
        finger_item('Xnnbc', 1.0, False,
                    [dum('vss', 3), ('nnbc', 3), dum('vss', 3)],
                    {'nnbc': ('yb', 'nbc', 'nbc'), 'DUM_vss': dumnet('vss'),
                     '_tap': 'vss'}),
        finger_item('Xnnb', 2.0, False,
                    [dum('vss', 3), ('nnb', 3), dum('vss', 3)],
                    {'nnb': ('vss', 'yb', 'yb'), 'DUM_vss': dumnet('vss'),
                     '_tap': 'vss'}),
        dummy_poly_item('DumAtt', 21, 18.4)],
        gaps=[2.5, 2.5, 2.5, 2.5], min_channel=5.2)
    # standing source (L40) + cascode + output sink
    b.place_band('STAND_OUT', [
        finger_item('Xpstand', 40.0, True,
                    [dum('vdd', 13.13), ('pstand', 13.13), dum('vdd', 13.13)],
                    {'pstand': ('vdd', 'std', 'pg'),
                     'DUM_vdd': dumnet('vdd'), '_tap': 'vdd'}),
        finger_item('Xpstandc', 2.0, True,
                    [dum('std', 13.13), ('pstandc', 13.13),
                     dum('std', 13.13)],
                    {'pstandc': ('std', 'vref', 'vbc'),
                     'DUM_std': dumnet('std'), '_tap': 'std'}),
        finger_item('Xnout', 6.0, False,
                    [dum('vss', 9), ('nout', 9), dum('vss', 9)],
                    {'nout': ('vss', 'yo', 'gn'), 'DUM_vss': dumnet('vss'),
                     '_tap': 'vss'}),
        finger_item('Xnoutc', 3.0, False,
                    [dum('vss', 9), ('noutc', 9), dum('vss', 9)],
                    {'noutc': ('yo', 'vref', 'nbc'),
                     'DUM_vss': dumnet('vss'), '_tap': 'vss'})],
        gaps=[3.9, 3.9, 2.5])
    b.info['seg_order_S'] = S
    b.info['seg_casc_group_order'] = order
    return b

def main():
    bc = build_const(); ic = bc.route()
    bp = build_ptat(); ip = bp.route()
    # combined stacked placement: const bottom, PTAT above, 10um gap
    comb = ly.create_cell('BG119_DAC_COMBINED')
    comb.insert(db.CellInstArray(bc.cell.cell_index(),
                                 db.Trans(db.Vector(0, 0))))
    dy = round((ic['h_um'] + 10.0)*1000)
    comb.insert(db.CellInstArray(bp.cell.cell_index(),
                                 db.Trans(db.Vector(0, dy))))
    bb = comb.bbox()
    info = {'const': ic, 'ptat': ip,
            'combined_stacked': dict(
                order='const bottom, ptat top, 10um gap',
                bbox_um=[bb.left/1000, bb.bottom/1000, bb.right/1000,
                         bb.top/1000],
                w_um=round(bb.width()/1000, 2),
                h_um=round(bb.height()/1000, 2),
                area_um2=round(bb.width()/1000*bb.height()/1000),
                aspect_w_h=round(bb.width()/bb.height(), 3))}
    ly.write(str(M/'bg121_dac.gds'))
    (M/'bg121_dac_const_augmented.spice').write_text(bc.augmented(
        "* Mission121 BG const trim DAC as-laid augmented LVS netlist (5LM)\n"
        "* MIM caps redrawn cap_mim_2f0_m4m5 (was m3m4 in Mission119)\n"
        "* bg109_dac_attstandwl3 standw=14.705u outw=6u rzlen=33u "
        "cgplen=160u\n* Rz drawn ppolyf_u_3k L33 W1 = 99k = ideal Rz\n"
        "* XCmil drawn 12.5x2 (area 25um2, 50fF) not 1x25: via4 "
        "enclosure\n* NMOS cascode bulk=vss as-laid (schematic gn/yo)"))
    (M/'bg121_dac_ptat_augmented.spice').write_text(bp.augmented(
        "* Mission121 BG PTAT trim DAC as-laid augmented LVS netlist (5LM)\n"
        "* PTAT has no MIM caps; geometry unchanged from Mission119\n"
        "* bg109_ptat_att3stand2 uw=2.05u standk=6.405\n"
        "* NMOS cascode bulk=vss as-laid (schematic gn/yo)"))
    (M/'info121_dac.json').write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))

if __name__ == '__main__':
    main()
