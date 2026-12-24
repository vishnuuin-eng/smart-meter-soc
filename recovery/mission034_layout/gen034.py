"""Mission034 loop B: OTA clean029 interconnect + dummy-fill test (OTA only).

Base: mission033 gen_gds.py finger arrays (exact 220nm contacts, tap strips,
DRC 10 density-only). This generator keeps those arrays and adds:
 - finger-to-device assignment (ends = dummy fingers, ABBA interleaving),
 - PCASC regrouped into A/B halves with SPLIT nwell/tap so bulk(mpc1)=nb and
   bulk(mpc2)=no per clean029 (single shared nwell in 033 cannot do both;
   matching tradeoff noted in CHECKPOINT),
 - full core interconnect: M1 straps -> via1 -> M2 vertical stubs -> via2 ->
   M3 horizontal row buses (channel above gate pads) -> via3 -> M4 vertical
   trunks (x~310..334) with net labels on M4 label layer (46,10),
 - tap straps tied to well/substrate nets (INP ntap=nt, PMIR/TAIL ntap=vdd,
   PCASC ntaps=nb/no, FOLD/NCASC ptap=vss),
 - dummy fingers S/D/G tied to their well/supply net.
Chopper switches/clamps are NOT in clean029 core netlist and NOT laid out:
g1/g2, nd1a/nd2a, nd1b/nd2b, nd1c/nd2c are brought to labelled trunks (pins).
NCASC bulk: clean029 ties bulk to source (nd1c/nd2c); plain substrate NMOS
cannot - layout bulk = vss. Retained as explicit LVS discrepancy (DNWELL
triple-well variant not attempted this loop).
Variants: core (no fill, for LVS/PEX) and fill (core + dummy COMP/poly/metal
on datatype-4 dummy layers, for density DRC test).
All coords integer nm / 5nm grid asserted. Vias exact 260x260 (V*.1).
"""
import argparse, json, pathlib
import klayout.db as db

M = pathlib.Path(__file__).parent
ap = argparse.ArgumentParser(); ap.add_argument('--variant', default='core',
                                               choices=['core', 'fill', 'core_lv', 'fill_lv'])
V = ap.parse_args().variant
LV = V.endswith('_lv')  # no dualgate => 03v3 device class in LVS deck

ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22, 0), NWELL=(21, 0), POLY=(30, 0), NPLUS=(32, 0), PPLUS=(31, 0),
    CONT=(33, 0), M1=(34, 0), VIA1=(35, 0), M2=(36, 0), VIA2=(38, 0),
    M3=(42, 0), VIA3=(40, 0), M4=(46, 0), M5=(81, 0), MT=(53, 0),
    DUAL=(55, 0), M4LBL=(46, 10),
    DCOMP=(22, 4), DPOLY=(30, 4), DM1=(34, 4), DM2=(36, 4), DM3=(42, 4),
    DM4=(46, 4), DM5=(81, 4), DMT=(53, 4)).items()}

def box(c, layer, x, y, w, h):
    for v in (x, y, w, h):
        assert abs(v * 200 - round(v * 200)) < 1e-6, f'off 5nm grid: {v} {layer}'
    assert w > 0 and h > 0, (layer, x, y, w, h)
    c.shapes(L[layer]).insert(db.Box(round(x * 1000), round(y * 1000),
                                      round((x + w) * 1000), round((y + h) * 1000)))

def contact(c, cx, cy):
    box(c, 'CONT', cx - 0.11, cy - 0.11, 0.22, 0.22)

def via(c, layer, cx, cy):
    box(c, layer, cx - 0.13, cy - 0.13, 0.26, 0.26)

# ---- finger array (033 geometry; optional split into two well halves) ----
def finger_array(name, nf, Lg, pmos, split_at=None):
    """Returns cell, aw, finger x list. split_at=i: fingers >=i in second
    nwell/tap half, shifted +gap. Only used for PCASC."""
    c = ly.create_cell(name); pitch = Lg + 2.6; W = 10.0
    gap = 6.6 if split_at else 0.0
    fxs = [i * pitch + (gap if split_at and i >= split_at else 0.0)
           for i in range(nf)]
    aw = fxs[-1] + Lg + 2.0
    halves = [(0, split_at)] if split_at else [(0, nf)]
    if split_at:
        halves = [(0, split_at), (split_at, nf)]
    for a, b in halves:
        x0, x1 = fxs[a], fxs[b - 1] + Lg + 2.0
        if pmos:
            box(c, 'NWELL', x0 - 2, -4.2, (x1 - x0) + 4, 16.2)
            box(c, 'PPLUS', x0 - 1, -1, (x1 - x0) + 2, W + 2)
        else:
            box(c, 'NPLUS', x0 - 1, -1, (x1 - x0) + 2, W + 2)
        if not LV:
            dy0 = -3.6 if pmos else -1.0
            box(c, 'DUAL', x0 - 1, dy0, (x1 - x0) + 2, 11.4 - dy0)
        # tap strip
        box(c, 'COMP', x0, -3.2, x1 - x0, 1.0)
        box(c, 'NPLUS' if pmos else 'PPLUS', x0 - 0.4, -3.6, (x1 - x0) + 0.8, 1.8)
        box(c, 'M1', x0, -3.05, x1 - x0, 0.7)
        x = x0 + 1.0
        while x < x1 - 0.5:
            contact(c, x, -2.7); x += 4.0
    for fx in fxs:
        box(c, 'COMP', fx, 0, Lg + 2.0, W)
        box(c, 'POLY', fx + 1.0, -0.6, Lg, W + 1.2)
        for cy in (1.0, 4.9, 8.8):
            contact(c, fx + 0.5, cy)
            contact(c, fx + Lg + 1.5, cy)
        box(c, 'M1', fx + 0.25, 0.4, 0.5, W - 0.8)
        box(c, 'M1', fx + Lg + 1.25, 0.4, 0.5, W - 0.8)
        contact(c, fx + 1.0 + Lg / 2, W + 0.36)
        box(c, 'M1', fx + 0.8, W + 0.1, Lg + 0.4, 0.5)
    return c, aw, fxs

def abba(n):
    return ['A' if (i % 4) in (0, 3) else 'B' for i in range(n)]

# device terminal nets: dev -> (S, D, G); left strap=S, right strap=D
ROWS = [
    # name, nf, Lg, pmos, y0, assignment(list per finger: dev or 'DUM'), devnets, tapnets[(x_stub_local,net,strap_extend)]
    ('INP_ABBA', 30, 2, True, 5.0, ['DUM'] + abba(28) + ['DUM'],
     {'A': ('nt', 'nd1a', 'g1'), 'B': ('nt', 'nd2a', 'g2'), 'DUM': ('nt', 'nt', 'nt')},
     [(-1.5, 'nt')]),
    ('FOLD_AB', 24, 8, False, 29.0, ['DUM'] + abba(22) + ['DUM'],
     {'A': ('vss', 'nd1b', 'pb_fold'), 'B': ('vss', 'nd2b', 'pb_fold'),
      'DUM': ('vss', 'vss', 'vss')},
     [(-1.5, 'vss')]),
    ('NCASC_AB', 10, 4, False, 53.0, ['DUM'] + abba(8) + ['DUM'],
     {'A': ('nd1c', 'na', 'nb_cascn'), 'B': ('nd2c', 'out', 'nb_cascn'),
      'DUM': ('vss', 'vss', 'vss')},
     [(-1.5, 'vss')]),
    ('PMIR_AB', 14, 2, True, 77.0, ['DUM'] + abba(12) + ['DUM'],
     {'A': ('vdd', 'nb', 'nb'), 'B': ('vdd', 'no', 'nb'),
      'DUM': ('vdd', 'vdd', 'vdd')},
     [(-1.5, 'vdd')]),
    ('PCASC_AB', 50, 4, True, 101.0,
     ['DUM'] + ['A'] * 24 + ['B'] * 24 + ['DUM'],
     {'A': ('nb', 'na', 'na'), 'B': ('no', 'out', 'na')},
     [(-1.5, 'nb'), (168.2, 'no')]),   # DUM handled per-half below
    ('TAIL', 10, 2, True, 125.0, ['DUM'] + ['A'] * 8 + ['DUM'],
     {'A': ('vdd', 'nt', 'pb_tail'), 'DUM': ('vdd', 'vdd', 'vdd')},
     [(-1.5, 'vdd')]),
]
NETS = ['vdd', 'vss', 'out', 'na', 'nb', 'no', 'nt', 'g1', 'g2', 'nd1a', 'nd2a',
        'nd1b', 'nd2b', 'nd1c', 'nd2c', 'pb_fold', 'nb_cascn', 'pb_tail']
# M4 trunks at right, vdd/vss wider
trunk_x, x = {}, 308.0
for n in NETS:
    w = 1.8 if n in ('vdd', 'vss') else 0.6
    trunk_x[n] = (x + w / 2, w); x += w + 0.9
TRUNK_TOP = 143.5

top = ly.create_cell('OTA_CLEAN029_CORE034')
info = {'variant': V, 'rows': {}, 'trunk_x': {k: v[0] for k, v in trunk_x.items()}}
# per-net routed geometry bookkeeping for PEX estimate: layer -> [len_um, area_um2, vias]
pex = {n: {'M2': [0.0, 0.0], 'M3': [0.0, 0.0], 'M4': [0.0, 0.0], 'vias': 0}
       for n in NETS}
bus_ys = {n: [] for n in NETS}   # (bus_y) per row for via3/trunk extent

for name, nf, Lg, pmos, y0, assign, devnets, taps in ROWS:
    assert len(assign) == nf, (name, len(assign), nf)
    split = 25 if name == 'PCASC_AB' else None
    c, aw, fxs = finger_array(name, nf, Lg, pmos, split_at=split)
    top.insert(db.CellInstArray(c.cell_index(), db.Trans(db.Vector(0, round(y0 * 1000)))))
    # collect terminals per net: (x, kind) kind S/D/G/T(tap)
    terms = {}
    for i, (fx, dev) in enumerate(zip(fxs, assign)):
        if name == 'PCASC_AB' and dev == 'DUM':
            net = 'nb' if i == 0 else 'no'
            s = d = g = net
        else:
            s, d, g = devnets[dev]
        terms.setdefault(s, []).append((fx + 0.5, 'S'))
        terms.setdefault(d, []).append((fx + Lg + 1.5, 'D'))
        terms.setdefault(g, []).append((fx + 1.0 + Lg / 2, 'G'))
    for tx, tnet in taps:
        terms.setdefault(tnet, []).append((tx, 'T'))
        # extend tap M1 strap to stub x
        if tx < 0:
            box(top, 'M1', tx - 0.5, y0 - 3.05, 0.5 - tx, 0.7)
        else:  # PCASC B-half tap strap starts at fxs[25]=171.6
            box(top, 'M1', tx - 0.5, y0 - 3.05, 171.6 - (tx - 0.5), 0.7)
    # M3 bus tracks in channel above gate pads
    nets_row = sorted(terms.keys(), key=lambda n: NETS.index(n))
    for ti, net in enumerate(nets_row):
        by = y0 + 12.5 + ti * 1.3
        bus_ys[net].append(by)
        xs = [t[0] for t in terms[net]]
        bx0, bx1 = min(min(xs) - 0.5, trunk_x[net][0] - 0.3), \
                   max(max(xs) + 0.5, trunk_x[net][0] + 0.3)
        box(top, 'M3', bx0, by - 0.3, bx1 - bx0, 0.6)
        pex[net]['M3'][0] += bx1 - bx0; pex[net]['M3'][1] += (bx1 - bx0) * 0.6
        via(top, 'VIA3', trunk_x[net][0], by); pex[net]['vias'] += 1
        for tx, kind in terms[net]:
            if kind in 'SD':
                vy, stub_y0 = y0 + 8.8, y0 + 8.55
            elif kind == 'G':
                vy, stub_y0 = y0 + 10.35, y0 + 10.1
            else:  # tap
                vy, stub_y0 = y0 - 2.7, y0 - 2.95
            via(top, 'VIA1', tx, vy)
            box(top, 'M2', tx - 0.25, stub_y0, 0.5, by + 0.25 - stub_y0)
            via(top, 'VIA2', tx, by)
            pex[net]['vias'] += 2
            ln = by + 0.25 - stub_y0
            pex[net]['M2'][0] += ln; pex[net]['M2'][1] += ln * 0.5
    info['rows'][name] = dict(fingers=nf, L=Lg, pmos=pmos, w_um=round(aw, 1),
                              y=y0, nets=nets_row,
                              assign=''.join(a[0] for a in assign))

# M4 trunks + labels
for n in NETS:
    cx, w = trunk_x[n]
    ylo = min(bus_ys[n]) - 0.5
    box(top, 'M4', cx - w / 2, ylo, w, TRUNK_TOP - ylo)
    pex[n]['M4'][0] += TRUNK_TOP - ylo; pex[n]['M4'][1] += (TRUNK_TOP - ylo) * w
    # label uppercase: SPICE reader uppercases schematic net names
    top.shapes(L['M4LBL']).insert(db.Text(n.upper(), db.Trans(db.Vector(
        round(cx * 1000), round((TRUNK_TOP - 0.5) * 1000)))))

# ---- dummy fill (fill variant only) ----
def region_of(layer):
    r = db.Region()
    r.insert(top.begin_shapes_rec(L[layer]))
    return r.merged()

def coverage():
    bb = top.bbox()
    area = (bb.width() / 1000) * (bb.height() / 1000)
    cov = {}
    for nm, layers in dict(COMP=['COMP', 'DCOMP'], POLY=['POLY', 'DPOLY'],
                           M1=['M1', 'DM1'], M2=['M2', 'DM2'], M3=['M3', 'DM3'],
                           M4=['M4', 'DM4'], M5=['DM5'], MT=['DMT']).items():
        a = sum(region_of(l).area() for l in layers) / 1e6
        cov[nm] = round(100 * a / area, 2)
    return dict(bbox_um=[bb.left / 1000, bb.bottom / 1000, bb.right / 1000,
                         bb.top / 1000], area_um2=round(area), cov_pct=cov)

if V.startswith('fill'):
    bb = top.bbox()
    X0, Y0, X1, Y1 = bb.left / 1000 + 0.5, bb.bottom / 1000 + 0.5, \
        bb.right / 1000 - 0.5, bb.top / 1000 - 0.5
    def tiles(layer, tile, pitch, keepouts, keep_pct=100):
        """keepouts: list of (layer, expand_um). Place tile grid where tile
        avoids all expanded keepouts. Returns placed (x,y) list."""
        kos = [region_of(l).sized(int(e * 1000)) for l, e in keepouts]
        placed, yy = [], Y0; tiles.cand = 0
        while yy + tile <= Y1:
            xx = X0
            while xx + tile <= X1:
                tr = db.Region(db.Box(round(xx * 1000), round(yy * 1000),
                                      round((xx + tile) * 1000),
                                      round((yy + tile) * 1000)))
                if all((tr & ko).is_empty() for ko in kos):
                    i = tiles.cand; tiles.cand += 1
                    if (i + 1) * keep_pct // 100 > i * keep_pct // 100:
                        box(top, layer, xx, yy, tile, tile); placed.append((xx, yy))
                xx += pitch
            yy += pitch
        return placed
    # COMP+POLY dummy: DPF.1 poly dummy must COVER a comp dummy polygon
    # (not_covering check) -> comp tile 4x4 inset in poly tile 6x6.
    # DCF.4 >=3.5 comp-dummy to COMP, DCF.5 >=1.5 to poly; DPF.4 >=3.2
    # poly-dummy to COMP, DPF.5 >=5 to poly; outside nwell/dualgate+1.3.
    # Poly placed on ~1/7 of tiles (density target, not max fill).
    kos_c = [region_of('COMP').sized(3500), region_of('POLY').sized(1500),
             region_of('NWELL').sized(1300), region_of('DUAL').sized(1300)]
    kos_p = [region_of('COMP').sized(3200), region_of('POLY').sized(5000),
             region_of('NWELL').sized(1000), region_of('DUAL').sized(1000)]
    def rect(x, y, w):
        return db.Region(db.Box(round(x*1000), round(y*1000),
                                round((x+w)*1000), round((y+w)*1000)))
    comp_tiles, npoly, yy = [], 0, Y0
    while yy + 6.0 <= Y1:
        xx = X0
        while xx + 6.0 <= X1:
            cr = rect(xx + 1.0, yy + 1.0, 4.0)
            if all((cr & ko).is_empty() for ko in kos_c):
                box(top, 'DCOMP', xx + 1.0, yy + 1.0, 4.0, 4.0)
                comp_tiles.append((xx, yy))
                if len(comp_tiles) % 7 == 0:
                    pr = rect(xx, yy, 6.0)
                    if all((pr & ko).is_empty() for ko in kos_p):
                        box(top, 'DPOLY', xx, yy, 6.0, 6.0); npoly += 1
            xx += 7.9
        yy += 7.9
    info['fill'] = dict(comp_tiles=len(comp_tiles), poly_tiles=npoly)
    # Metal dummy: DM.2b space>=0.98 (pitch), DM.3 >=2.0 to circuit metal
    for dl, cl, tile, pitch, keep in [('DM1', 'M1', 4.0, 5.0, 80),
                                       ('DM2', 'M2', 4.0, 5.0, 80),
                                       ('DM3', 'M3', 5.0, 6.0, 80),
                                       ('DM4', 'M4', 5.0, 6.0, 58)]:
        p = tiles(dl, tile, pitch, [(cl, 2.0)], keep_pct=keep)
        info['fill'][dl] = len(p)
    # M5/MT: no circuit metal drawn; sparse tiles to just clear 30%
    for dl in ['DM5', 'DMT']:
        p = tiles(dl, 4.0, 6.5, [])
        info['fill'][dl] = len(p)

info['coverage'] = coverage()
info['pex_geom'] = {n: dict(M2_len=round(pex[n]['M2'][0], 1),
                            M2_area=round(pex[n]['M2'][1], 1),
                            M3_len=round(pex[n]['M3'][0], 1),
                            M3_area=round(pex[n]['M3'][1], 1),
                            M4_len=round(pex[n]['M4'][0], 1),
                            M4_area=round(pex[n]['M4'][1], 1),
                            vias=pex[n]['vias']) for n in NETS}
out = M / f'ota034_{V}.gds'
ly.write(str(out))
(M / f'info_{V}.json').write_text(json.dumps(info, indent=1))
print(out)
print(json.dumps(info['coverage']))
print(json.dumps(info.get('fill', {})))
