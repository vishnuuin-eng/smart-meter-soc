"""Mission068 slice C: shelf-redesign drawn layout mux+CGA+OTA, 1650x200 frame.
Tall-west zone: switches x8-158, caps shifted west/down (CAP_X0 210->174, rows
58/90->50/82), OTA shifted west (OTA_DX 560->442) so chain bbox width 679->~561um
and east two-shelf zone x575-1650 is freed. OTA 139.2um height sits in tall-west
zone (full 200um height, north strap channel), NOT in a 92um shelf. Same devices/
netlist as 067 (mux TG = tg_big assumption retained); only placement/interconnect
lengths change. East/other blocks are geometry rectangles in pack068.py, NOT drawn.
GF180MCU variant D 5LM MIM-B 2fF/um2. Switches: 066 CGA tg_big (Wn16/Wp32 L0.5,
unit finger W8: n=2,p=4) + mux V/I/N (same TG, assumption labelled) + half dummies
(Wn8/Wp16) on 8 CGA switches as 066 deck. Caps Cin1 2p Cin2 14p Cf 2p = 18x1p MIM
units (062 geometry, pitch 29x32 compacted from 31x30 sparse). OTA = ota055.gds
flattened shapes offset (I_merge_GH core, NCASC bulk=vss as laid, g1=vcm g2=inn).
Interconnect M5 north/south channel tracks + M4 drops. East of x~575 = reserved shelf zone
(other AFE blocks NOT drawn) + dummy fill in frame variant only.
Outputs: muxcgaota068_core.gds (no fill), muxcgaota068_frame.gds (+fill, 1650x200),
muxcgaota068_schem_augmented.spice, info068.json. Integer nm."""
import json, pathlib, collections
import klayout.db as db
M = pathlib.Path(__file__).parent.parent
R = M.parent
LAY = dict(COMP=(22,0),NWELL=(21,0),POLY=(30,0),PPLUS=(31,0),NPLUS=(32,0),
 CONT=(33,0),M1=(34,0),VIA1=(35,0),M2=(36,0),VIA2=(38,0),M3=(42,0),VIA3=(40,0),
 M4=(46,0),VIA4=(41,0),M5=(81,0),MT=(53,0),SAB=(49,0),RESISTOR=(62,0),
 FUSETOP=(75,0),RES_MK=(110,5),CAP_MK=(117,5),MIM_L_MK=(117,10),
 DCOMP=(22,4),DPOLY=(30,4),DM1=(34,4),DM2=(36,4),DM3=(42,4),DM4=(46,4),
 DM5=(81,4),DMT=(53,4),M4LBL=(46,10),M5LBL=(81,10))
ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in LAY.items()}
top = ly.create_cell('MUXCGAOTA068')
def box(layer, x, y, w, h, cell=None):
    assert w > 0 and h > 0, (layer, x, y, w, h)
    (cell or top).shapes(L[layer]).insert(db.Box(round(x*1000), round(y*1000),
                                                 round((x+w)*1000), round((y+h)*1000)))
def via(layer, cx, cy, s=0.26): box(layer, cx-s/2, cy-s/2, s, s)
def contact(cx, cy): box('CONT', cx-0.11, cy-0.11, 0.22, 0.22)
def label(layer, net, x, y):
    top.shapes(L[layer]).insert(db.Text(net.upper(),
        db.Trans(db.Vector(round(x*1000), round(y*1000)))))

# ---------------- switches ----------------
# (name, a, b, clk, dummy_node or None)  TG: NMOS gate clk, PMOS gate clk_b
# dump reversed in 066: Xsw_dump cinBr vcm g8b g8 -> clk=g8b
SW = [('muxV','vinV','vin','selV',None), ('muxI','vinI','vin','selI',None),
      ('muxN','vinN','vin','selN',None),
      ('az_in','vcm','cinL','az','cinL'), ('amp_in','vin','cinL','amp','cinL'),
      ('az_unity','out','inn','az','inn'), ('cms','inn','vcm','az','inn'),
      ('gain8','cinBr','inn','g8','inn'), ('dump','cinBr','vcm','g8b','cinBr'),
      ('pq','out','adc','pq','adc'), ('smp','out','adc','smp','adc')]
def fingers(pmos, swlist):
    """list of (S,D,G,bulk) per finger W8 L0.5, end dummies included."""
    out = []
    dum = ('vdd','vdd','vdd','vdd') if pmos else ('vss','vss','vss','vss')
    out.append(dum)
    for name, a, b, clk, dn in swlist:
        # (nclk,pclk,ndummy,pdummy); dump reversed per 066 (main g8b/g8, dummy g8/g8b)
        comp = 'g8b' if clk=='g8' else clk+'_b'
        gates = ('g8b','g8','g8','g8b') if name=='dump' else (clk,comp,comp,clk)
        g = gates[1] if pmos else gates[0]
        bulk = 'vdd' if pmos else 'vss'
        out += [(a, b, g, bulk)] * (4 if pmos else 2)
        if dn:
            gd = gates[3] if pmos else gates[2]
            out += [(dn, dn, gd, bulk)] * (2 if pmos else 1)
    out.append(dum)
    return out
# NOTE dump dummy: 066 nm os gate g8, pmos g8b. clk='g8b' -> nmos gd='g8b_b' WRONG, fix:
def fix_dump(fl, pmos):
    return [(s,d,('g8' if not pmos else 'g8b') if g=='g8b_b' else g,b) for s,d,g,b in fl]

ROWS = []  # (name, pmos, fingerlist, tap)
ROWS.append(('SW_N', False, fingers(False, SW), 'vss'))
ROWS.append(('SW_P1', True, fingers(True, SW[:6]), 'vdd'))
ROWS.append(('SW_P2', True, fingers(True, SW[6:]), 'vdd'))
NETS = []
for _, _, fl, tap in ROWS:
    for s, d, g, b in fl:
        for n in (s, d, g):
            if n not in NETS: NETS.append(n)
    if tap not in NETS: NETS.append(tap)
for n in ('vdd', 'vss'):
    if n in NETS: NETS.remove(n); NETS.insert(0, n)
LG, WU, PITCH = 0.5, 8.0, 3.1
def row_w(nf): return (nf-1)*PITCH + LG + 2.0
widest = max(row_w(len(fl)) for _, _, fl, _ in ROWS)
SW_X0 = 10.0
trunk_x, x = {}, SW_X0 + widest + 5.2
for n in NETS:
    w = 1.8 if n in ('vdd', 'vss') else 0.6
    trunk_x[n] = (x + w/2, w); x += w + 0.9
sw_trunk_east = x
info = {'switches_main': len(SW), 'switch_nets': NETS, 'rows': {}}
bus_ys = {n: [] for n in NETS}
y0 = 35.0
for name, pmos, fl, tap in ROWS:
    nf = len(fl); fxs = [SW_X0 + i*PITCH for i in range(nf)]
    x0a, x1a = fxs[0], fxs[-1] + LG + 2.0
    if pmos:
        box('NWELL', x0a-2, y0-4.2, (x1a-x0a)+4, WU+6.2)
        box('PPLUS', x0a-1, y0-1, (x1a-x0a)+2, WU+2)
    else:
        box('NPLUS', x0a-1, y0-1, (x1a-x0a)+2, WU+2)
    box('COMP', x0a, y0-3.2, x1a-x0a, 1.0)
    box('NPLUS' if pmos else 'PPLUS', x0a-0.4, y0-3.6, (x1a-x0a)+0.8, 1.8)
    box('M1', x0a, y0-3.05, x1a-x0a, 0.7)
    cx = x0a + 1.0
    while cx < x1a - 0.5: contact(cx, y0-2.7); cx += 4.0
    for fx in fxs:
        box('COMP', fx, y0, LG+2.0, WU)
        box('POLY', fx+1.0, y0-0.6, LG, WU+1.2)
        for cy in (1.0, 4.0, 7.0):
            contact(fx+0.5, y0+cy); contact(fx+LG+1.5, y0+cy)
        box('M1', fx+0.25, y0+0.4, 0.5, WU-0.8)
        box('M1', fx+LG+1.25, y0+0.4, 0.5, WU-0.8)
        contact(fx+1.0+LG/2, y0+WU+0.36)
        box('M1', fx+0.8, y0+WU+0.1, LG+0.4, 0.5)
    terms = {}
    for fx, (s, d, g, b) in zip(fxs, fl):
        terms.setdefault(s, []).append((fx+0.5, 'S'))
        terms.setdefault(d, []).append((fx+LG+1.5, 'D'))
        terms.setdefault(g, []).append((fx+1.0+LG/2, 'G'))
    terms.setdefault(tap, []).append((SW_X0-1.5, 'T'))
    box('M1', SW_X0-2.0, y0-3.05, 2.0, 0.7)
    nets_row = sorted(terms, key=lambda n: NETS.index(n))
    for ti, net in enumerate(nets_row):
        by = y0 + 10.5 + ti*1.3; bus_ys[net].append(by)
        xs = [t[0] for t in terms[net]]
        bx0 = min(min(xs)-0.5, trunk_x[net][0]-0.3)
        bx1 = max(max(xs)+0.5, trunk_x[net][0]+0.3)
        box('M3', bx0, by-0.3, bx1-bx0, 0.6)
        via('VIA3', trunk_x[net][0], by)
        for tx, kind in terms[net]:
            if kind in 'SD': vy, sy = y0+7.0, y0+6.75
            elif kind == 'G': vy, sy = y0+WU+0.35, y0+WU+0.1
            else: vy, sy = y0-2.7, y0-2.95
            via('VIA1', tx, vy)
            box('M2', tx-0.22, sy, 0.44, by+0.25-sy)
            via('VIA2', tx, by)
    info['rows'][name] = dict(fingers=nf, pmos=pmos, y=y0, nets=nets_row)
    y0 += max(19.0, 10.5 + 1.3*len(nets_row) + 1.5)
sw_top = y0
# switch trunks M4 (extend south to y=26 for pin labels / south channel)
for n in NETS:
    cx, w = trunk_x[n]
    ylo, yhi = 26.0, max(bus_ys[n]) + 0.5
    box('M4', cx-w/2, ylo, w, yhi-ylo)
info['switch_block'] = dict(x=[SW_X0-2, sw_trunk_east], y=[26, sw_top],
                            w=round(sw_trunk_east-SW_X0+2, 1), h=round(sw_top-26, 1))

# ---------------- caps ----------------
def cap_unit(x, y, w=25.0, h=20.0):
    box('FUSETOP', x, y, w, h); box('CAP_MK', x, y, w, h); box('MIM_L_MK', x, y, w, h)
    box('M4', x-1, y-1, w+2, h+2)
    cx = x + w/2
    box('M4', cx-2.5, y-7, 5, 6)
    for dx in (-1.2, 0, 1.2): via('VIA4', cx+dx, y-2.6)
    box('M5', cx-2.5, y-4, 5, 2.8)
    via('VIA3', cx, y-6); box('M3', cx-1, y-7, 2, 2)
    box('M5', x+0.5, y+0.5, w-1, h-1)
    box('M5', cx-2.5, y+h-0.5, 5, 3.5)
    vx = x + 2.5
    while vx < x + w - 2:
        vy = y + 2.5
        while vy < y + h - 2:
            via('VIA4', vx, vy); vy += 4.0
        vx += 4.0
    return cx
CAP_X0, PITCHX = 174.0, 29.0
# rowA y=50: Cin2 x9 ; rowB y=82: Cin2 x5, Cin1 x2, Cf x2 (068: -8um)
cap_groups = []  # (topnet, botnet, [(x,y)...])
def cap_row(y, segs):
    i = 0; pads = {}
    for tnet, bnet, n in segs:
        for _ in range(n):
            cx = cap_unit(CAP_X0 + i*PITCHX, y)
            pads.setdefault((tnet, 't'), []).append(cx)
            pads.setdefault((bnet, 'b'), []).append(cx)
            cap_groups.append((tnet, bnet)); i += 1
    for (net, side), cxs in pads.items():
        if side == 't':
            by = y + 24.0
            box('M5', min(cxs)-1, by, max(cxs)-min(cxs)+2, 1.0)
            for px in cxs: box('M5', px-1, y+22.5, 2, by+1-(y+22.5))
        else:
            by = y - 8.0
            box('M3', min(cxs)-1, by, max(cxs)-min(cxs)+2, 1.0)
            for px in cxs: box('M3', px-1, by, 2, (y-5)-by)
    return pads
cap_row(50.0, [('cinL', 'cinBr', 9)])
cap_row(82.0, [('cinL', 'cinBr', 5), ('cinL', 'inn', 2), ('out', 'inn', 2)])
# cap pin straps: cinL west vertical M5 (rowA top bus y82-83 to rowB top bus 114-115, up to pin)
cinL_pin_x = CAP_X0 - 6.0
box('M5', cinL_pin_x-0.5, 74.0, 1.0, 106.5-74.0)
box('M5', cinL_pin_x-0.5, 74.0, (CAP_X0+12.5-1)-(cinL_pin_x-0.5), 1.0)   # to rowA bus
box('M5', cinL_pin_x-0.5, 106.0, (CAP_X0+12.5-1)-(cinL_pin_x-0.5), 1.0) # to rowB bus
# out east vertical M5 from rowB top bus (Cf segment) north
out_pin_x = CAP_X0 + 8*PITCHX + 12.5 + 8.0
box('M5', CAP_X0+7*PITCHX+12.5-1, 106.0, out_pin_x-(CAP_X0+7*PITCHX+12.5-1)+0.5, 1.0)
box('M5', out_pin_x-0.5, 106.0, 1.0, 6.0)
# cinBr west vertical M3 (rowA bot bus y50-51, rowB bot bus y82-83) down to pin pad
cinBr_pin_x = CAP_X0 - 6.0
box('M3', cinBr_pin_x-0.5, 35.5, 1.0, 74.5-35.5)
box('M3', cinBr_pin_x-0.5, 42.0, (CAP_X0+12.5-1)-(cinBr_pin_x-0.5), 1.0)
box('M3', cinBr_pin_x-0.5, 74.0, (CAP_X0+12.5-1)-(cinBr_pin_x-0.5), 1.0)
box('M4', cinBr_pin_x-1, 35.0, 2, 2); via('VIA3', cinBr_pin_x, 36.0)
box('M5', cinBr_pin_x-1, 35.0, 2, 2); via('VIA4', cinBr_pin_x, 36.0)
# inn east vertical M3 from rowB bot bus (y82) down to pin pad (east of plates)
inn_pin_x = CAP_X0 + 8*PITCHX + 12.5 + 8.0
box('M3', CAP_X0+5*PITCHX+12.5-1, 74.0, inn_pin_x-(CAP_X0+5*PITCHX+12.5-1)+0.5, 1.0)
box('M3', inn_pin_x-0.5, 35.5, 1.0, 74.5-35.5)
box('M4', inn_pin_x-1, 35.0, 2, 2); via('VIA3', inn_pin_x, 36.0)
box('M5', inn_pin_x-1, 35.0, 2, 2); via('VIA4', inn_pin_x, 36.0)
cap_east = inn_pin_x + 1
info['cap_block'] = dict(x=[cinL_pin_x-1, cap_east], y=[35, 112],
                         units=len(cap_groups), pitch=[PITCHX, 32])

# ---------------- OTA import (flatten ota055) ----------------
OTA_DX, OTA_DY = 442.0, 30.0
src = db.Layout(); src.read(str(R/'mission055_layout/ota055.gds'))
stop = src.top_cells()[0]
nshapes = 0
for li in src.layer_indexes():
    info_l = src.get_info(li)
    if info_l.layer == 46 and info_l.datatype == 10: continue  # drop labels
    dst = ly.layer(info_l.layer, info_l.datatype)
    for sh in stop.begin_shapes_rec(li):
        s = sh.shape()
        if s.is_text(): continue
        tr = sh.trans()
        p = s.polygon.transformed(tr) if s.is_polygon() or s.is_box() or s.is_path() else None
        if p is None: continue
        p.move(round(OTA_DX*1000), round(OTA_DY*1000))
        top.shapes(dst).insert(p); nshapes += 1
info['ota'] = dict(offset=[OTA_DX, OTA_DY], shapes=nshapes,
                   bbox=[OTA_DX-2, OTA_DY+1.4, OTA_DX+126.7, OTA_DY+140.6])
# OTA trunk x (gen055 formula: widest 93.0, start 98.2, nets order below)
OTA_NETS = ['vss','vdd','nd1c','na','nb_cascn','nd2c','out','nd1b','pb_fold',
            'nd2b','nt','nd1a','g1','nd2a','g2','pb_tail','nb','no']
ota_trunk, x = {}, 93.0 + 5.2
for n in OTA_NETS:
    w = 1.8 if n in ('vdd', 'vss') else 0.6
    ota_trunk[n] = OTA_DX + x + w/2; x += w + 0.9

# ---------------- interconnect channel ----------------
# north M5 tracks, M4 drops; south M5 tracks
def north_track(net, ty, drops):
    """drops: list of (x, y_bottom) M4 vertical from y_bottom to ty, via4 at ty.
       Track spans min..max drop x."""
    xs = [d[0] for d in drops]
    box('M5', min(xs)-0.5, ty-0.5, max(xs)-min(xs)+1.0, 1.0)
    for dx, yb in drops:
        box('M4', dx-0.3, yb, 0.6, ty+0.5-yb)
        via('VIA4', dx, ty)
    label('M5LBL', net, min(xs)+2, ty)
def south_track(net, ty, drops):
    xs = [d[0] for d in drops]
    box('M5', min(xs)-0.5, ty-0.5, max(xs)-min(xs)+1.0, 1.0)
    for dx, yt in drops:
        box('M4', dx-0.3, ty-0.5, 0.6, yt-(ty-0.5))
        via('VIA4', dx, ty)
    label('M5LBL', net, min(xs)+2, ty)
# switch trunk tops: extend M4 drop from trunk top (bus max+0.5) - drop overlaps trunk
def sw_top(n): return max(bus_ys[n]) + 0.5
via('VIA4', cinL_pin_x, 106.0)
via('VIA4', out_pin_x, 111.0)
north_track('cinL', 178.0, [(trunk_x['cinL'][0], sw_top('cinL')-1),
                            (cinL_pin_x, 105.5)])
north_track('out', 183.0, [(trunk_x['out'][0], sw_top('out')-1),
                           (out_pin_x, 110.5), (ota_trunk['out'], 165.0)])
north_track('vcm', 188.0, [(trunk_x['vcm'][0], sw_top('vcm')-1),
                           (ota_trunk['g1'], 109.0)])
north_track('vdd', 193.0, [(trunk_x['vdd'][0], sw_top('vdd')-1),
                           (ota_trunk['vdd'], 140.0)])
# vss north track would exceed frame; route vss south
south_track('vss', 8.0, [(trunk_x['vss'][0], 27.0), (ota_trunk['vss'], 40.0)])
south_track('inn', 14.0, [(trunk_x['inn'][0], 27.0), (inn_pin_x, 36.0),
                          (ota_trunk['g2'], 113.0)])
south_track('cinBr', 20.0, [(trunk_x['cinBr'][0], 27.0), (cinBr_pin_x, 36.0)])
# OTA split-net straps (055/062 retained defect: nd1a/nd1b/nd1c and nd2a/nd2b/nd2c
# not connected in ota055; Rnf/NCASC links were external in 062 sim). Drawn here:
# M4 drops from each trunk to M5 strap tracks north of vdd track.
for nets, ty in [(('nd1c','nd1b','nd1a'), 196.2), (('nd2c','nd2b','nd2a'), 198.2)]:
    xs = [ota_trunk[n] for n in nets]
    box('M5', min(xs)-0.5, ty-0.4, max(xs)-min(xs)+1.0, 0.8)
    for dx in xs:
        box('M4', dx-0.3, 45.0, 0.6, ty+0.4-45.0)
        via('VIA4', dx, ty)
# pin labels on switch trunks (inputs/clocks/adc/vin) + OTA bias trunks
pin_nets = [n for n in NETS if n not in
            ('cinL','out','vcm','vdd','vss','inn','cinBr')]
for n in pin_nets:
    label('M4LBL', n, trunk_x[n][0], 27.0)
for n, ly_ in [('pb_tail',130.8), ('pb_fold',80.0), ('nb_cascn',51.4)]:
    label('M4LBL', n, ota_trunk[n], ly_)
PORTS = pin_nets + ['cinL','out','vcm','vdd','vss','inn','cinBr',
                    'pb_tail','pb_fold','nb_cascn']
info['ports'] = PORTS
info['drawn_bbox'] = [round(v/1000, 1) for v in
                      (top.bbox().left, top.bbox().bottom, top.bbox().right, top.bbox().top)]

info['shelf068'] = dict(
  tall_west_zone=[0,0,575,200], east_zone=[575,0,1650,200],
  east_shelves=dict(E_N=[575,104,1648,198], E_S=[575,2,1648,96], channel=[575,96,1648,104]),
  west_void_bins=dict(W_N_cap=[166,116,430,174], W_N_sw=[8,145,158,174]),
  north_track_channel=[0,176,575,198], south_track_channel=[0,2,575,24],
  note='geometry bins for pack068.py; east/other blocks NOT drawn in this GDS')
def coverage(cell, area):
    cov = {}
    for nm, layers in dict(COMP=['COMP','DCOMP'], POLY=['POLY','DPOLY'],
            M1=['M1','DM1'], M2=['M2','DM2'], M3=['M3','DM3'], M4=['M4','DM4'],
            M5=['M5','DM5'], MT=['MT','DMT'], NWELL=['NWELL']).items():
        a = 0
        for l in layers:
            r = db.Region(); r.insert(cell.begin_shapes_rec(L[l])); a += r.merged().area()
        cov[nm] = round(100*a/1e6/area, 2)
    return cov
bb = top.bbox(); core_area = bb.width()*bb.height()/1e6
info['core'] = dict(bbox_um=info['drawn_bbox'], area_um2=round(core_area),
                    cov_pct=coverage(top, core_area))
ly.write(str(M/'muxcgaota068_core.gds'))

# ---------------- frame + fill ----------------
def region_of(layer):
    r = db.Region(); r.insert(top.begin_shapes_rec(L[layer])); return r.merged()
def grid(tile, pitch, x0, y0, x1, y1, keep_pct=100):
    r = db.Region(); i = 0; yy = y0
    while yy + tile <= y1:
        xx = x0
        while xx + tile <= x1:
            if (i+1)*keep_pct//100 > i*keep_pct//100:
                r.insert(db.Box(round(xx*1000), round(yy*1000),
                                round((xx+tile)*1000), round((yy+tile)*1000)))
            i += 1; xx += pitch
        yy += pitch
    return r
fill_info = {}
def whole_tiles(r, tile):
    out = db.Region()
    for poly in r.each():
        b = poly.bbox()
        if abs(b.width()/1000-tile) < 0.01 and abs(b.height()/1000-tile) < 0.01 \
           and abs(poly.area()/1e6-tile*tile) < 0.01:
            out.insert(poly)
    return out
# FEOL fill
ko_c = region_of('COMP').sized(3500) + region_of('POLY').sized(1500) + region_of('NWELL').sized(1300)
r = whole_tiles(grid(4, 7.9, 1, 1, 1649, 199) - ko_c, 4)
top.shapes(L['DCOMP']).insert(r); fill_info['DCOMP'] = r.count()
ko_p = region_of('COMP').sized(3200) + region_of('POLY').sized(5000) + region_of('NWELL').sized(1000)
r = whole_tiles(grid(6, 7.9, 0.5, 0.5, 1649.5, 199.5) - ko_p, 6)
# thin poly fill to ~1/3 of tiles (055 every-3rd) via checkerboard on tile centers
top.shapes(L['DPOLY']).insert(r); fill_info['DPOLY_all'] = r.count()
for dl, cl, tile, pitch, keep in [('DM1','M1',6,7,100), ('DM2','M2',4,5,100),
        ('DM3','M3',5,6,100), ('DM4','M4',5,6,58), ('DM5','M5',4,6.5,100)]:
    r = whole_tiles(grid(tile, pitch, 0.5, 0.5, 1649.5, 199.5, keep) - region_of(cl).sized(2000) - region_of('FUSETOP').sized(6000), tile)
    top.shapes(L[dl]).insert(r); fill_info[dl] = r.count()
r = grid(4, 6.5, 0.5, 0.5, 1649.5, 199.5)
top.shapes(L['DMT']).insert(r); fill_info['DMT'] = r.count()
# frame boundary marker on MT? use DMT outline to set bbox exactly 1650x200
box('DMT', 0, 0, 1650, 0.5); box('DMT', 0, 199.5, 1650, 0.5)
box('DMT', 0, 0, 0.5, 200); box('DMT', 1649.5, 0, 0.5, 200)
info['fill'] = fill_info
info['frame'] = dict(bbox_um=[0, 0, 1650, 200], area_um2=330000,
                     cov_pct=coverage(top, 330000))
ly.write(str(M/'muxcgaota068_frame.gds'))

# ---------------- augmented schematic ----------------
devs = collections.Counter()
for name, pmos, fl, tap in ROWS:
    for s, d, g, b in fl:
        devs[(d, g, s, b, 'pfet_03v3' if pmos else 'nfet_03v3')] += 1
lines = ["* Mission068 mux+CGA+OTA as-laid augmented LVS schematic (same netlist as 067, compacted placement)",
         "* dummies incl; OTA NCASC bulk=vss; g1=vcm g2=inn; mux TG = tg_big size (assumption)",
         ".subckt MUXCGAOTA068 " + " ".join(PORTS)]
i = 0
for (d, g, s, b, t), m in sorted(devs.items()):
    lines.append(f"M{i} {d} {g} {s} {b} {t} w=8u l=0.5u m={m}"); i += 1
for j, (tnet, bnet) in enumerate(cap_groups):
    lines.append(f"C{j} {tnet} {bnet} cap_mim_2f0fF l=25u w=20u")
# OTA devices from 055 augmented, rename g1->vcm g2->inn
ota_sch = (R/'mission055_layout/ota055_schem_augmented.spice').read_text().splitlines()
for ln in ota_sch:
    if ln.startswith('M'):
        parts = ln.split()
        ren = {'g1':'vcm','g2':'inn','nd1b':'nd1a','nd1c':'nd1a','nd2b':'nd2a','nd2c':'nd2a'}
        parts = [ren.get(p, p) for p in parts]
        parts[0] = f"M{i}"; i += 1
        lines.append(" ".join(parts))
lines.append(".ends MUXCGAOTA068")
(M/'muxcgaota068_schem_augmented.spice').write_text("\n".join(lines) + "\n")
info['device_lines'] = i; info['cap_units'] = len(cap_groups)
(M/'info068.json').write_text(json.dumps(info, indent=1))
print(json.dumps(info, indent=1))
print('GEN068_DONE')
