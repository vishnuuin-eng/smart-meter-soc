"""Mission044 v2: aux/CAP layout geometry in restated keepout
153.7x121.6=18,690 um2. Loads ota043_aux_seg.gds, draws device geometry
for chop/trim/bias/CAP from I_merge_GH deck inventory, NO fill.
v2 fixes vs v1 (DRC 477): poly endcaps beyond COMP (PL.6 corners-in-COMP,
PL.4), S/D contacts on COMP (CO.11), NWELL-to-NCOMP spacing (DF.16),
CAP VIA4 M4 landing pads (V4.3b), tap strips (DF.13/14), and TRIM/BIAS
overflow arrays drawn in aux-shelf spare strip (y113.4-122.4) instead of
only counted. Geometry placement proof only: aux nets NOT routed to core,
sel routing not drawn, resistor/CAP values vs schematic need computed.
Marker layer 200/0 retained as outline.
"""
import json, pathlib
import klayout.db as db
M = pathlib.Path(__file__).parent
SRC = M.parent / 'mission043_physical' / 'ota043_aux_seg.gds'
ly = db.Layout(); ly.read(str(SRC))
top = ly.top_cell()
L = {}
def layer(n, v):
    L[n] = ly.layer(*v)
for n, v in dict(COMP=(22,0),NWELL=(21,0),POLY=(30,0),NPLUS=(32,0),PPLUS=(31,0),
    CONT=(33,0),M1=(34,0),VIA1=(35,0),M2=(36,0),M3=(42,0),M4=(46,0),VIA4=(41,0),
    M5=(81,0),MT=(53,0),RES=(62,0),CAPMK=(117,5),MIMMK=(117,10),AUXMK=(200,0)).items():
    layer(n, v)
def box(layer_, x, y, w, h):
    assert w > 0 and h > 0
    top.shapes(L[layer_]).insert(db.Box(round(x*1000), round(y*1000),
                                        round((x+w)*1000), round((y+h)*1000)))
def contact(cx, cy): box('CONT', cx-0.11, cy-0.11, 0.22, 0.22)

info = {'markers_um': {}, 'placed': {}, 'notes': []}

def mos_finger(x, y, w_dev, l_dev, pmos):
    """One finger: COMP (l+2) x w, POLY gate l x (w+0.6), S/D contacts+M1 stubs.
    Returns footprint (fw, fh)."""
    fw, fh = l_dev + 2.0, w_dev + 1.2
    box('COMP', x, y+0.6, fw, w_dev)
    box('PPLUS' if pmos else 'NPLUS', x-0.4, y+0.2, fw+0.8, w_dev+0.8)
    box('POLY', x+1.0, y+0.2, l_dev, w_dev+1.0)
    for cx in (x+0.5, x+l_dev+1.5):
        contact(cx, y+0.6+w_dev/2)
        box('M1', cx-0.25, y+0.8, 0.5, w_dev-0.4)
    contact(x+1.0+l_dev/2, y+w_dev+0.95)  # on poly endcap, CO.3/CO.8
    box('M1', x+0.8, y+w_dev+0.7, l_dev+0.4, 0.5)
    return fw, fh + 1.1

def tap_strip(x, y, w, pcomp):
    """Substrate (PCOMP+PPLUS) or NWELL (NCOMP+NPLUS) tap strip h1.0."""
    box('COMP', x, y, w, 1.0)
    box('PPLUS' if pcomp else 'NPLUS', x-0.4, y-0.4, w+0.8, 1.8)
    box('M1', x, y+0.15, w, 0.7)
    cx = x + 1.0
    while cx < x + w - 0.5:
        contact(cx, y+0.5); cx += 4.0

def chop_half(name, mx, my):
    """Per half: 2 TG (2n W2 + 2p W2, L0.5), 2 branch n W3, 2 clamp n W10.
    v2 row ys: clamp COMP top my+6.1, n row COMP 7.6-10.6, NWELL bottom
    my+11.6 (DF.16 gap 1.0 to NCOMP), p COMP 12.6-14.6, NWELL top 16.0."""
    box('NWELL', mx+0.5, my+11.6, 19.0, 4.4)
    x = mx + 1.5
    for i in range(2):
        fw, _ = mos_finger(x, my+12.0, 2.0, 0.5, True); x += fw + 1.5
    tap_strip(mx+11.0, my+12.6, 7.5, pcomp=False)  # NWELL tap in NWELL
    x = mx + 1.5
    for i in range(2):
        fw, _ = mos_finger(x, my+7.0, 2.0, 0.5, False); x += fw + 1.5
    for i in range(2):
        fw, _ = mos_finger(x, my+7.0, 3.0, 0.5, False); x += fw + 1.5
    x = mx + 1.5
    for i in range(2):  # clamps W10 drawn as W5x2 fingers side by side (folded)
        for j in range(2):
            fw, _ = mos_finger(x, my+0.5, 5.0, 0.5, False); x += fw + 1.3  # NP.2 implant gap
        x += 1.0
    # gate bus stubs M2 (chop/chop_b/chbr) - local only, not routed to core
    for i, yy in enumerate((my+6.55, my+11.05, my+16.2)):
        box('M2', mx+1.0, yy, 18.0, 0.44)
    info['placed'][name] = dict(tg_n=2, tg_p=2, branch_n=2, clamp_n_W10=2,
                                fits_marker=True)

def array_block(x, y, max_w, max_h, nf, w_dev, l_dev, pmos):
    """Shared-diffusion finger array: fingers vertical (W along x, L along y),
    pitch_x=W+0.8, row_h=L+2.6 (S/D rails). Draws as many as fit; returns
    (placed, used_h)."""
    pitch = w_dev + 0.6; row_h = l_dev + 2.6  # v2 pitch: poly gap 0.6
    per_row = max(1, int((max_w + 0.6) // pitch))
    rows = max(0, int((max_h + 1.0) // (row_h + 1.0)))
    placed = 0
    for r in range(rows):
        ry = y + r * (row_h + 1.0)
        n = min(per_row, nf - placed)
        if n <= 0: break
        aw = n * pitch - 0.6
        # NWELL enclosure 1.0 around COMP (COMP ry+0.8..ry+L+1.8)
        if pmos: box('NWELL', x-1.6, ry-0.2, aw+3.2, l_dev+3.0)
        box('COMP', x-0.6, ry+0.8, aw+1.2, l_dev+1.0)  # S/D end overhang x
        box('PPLUS' if pmos else 'NPLUS', x-1.0, ry+0.4, aw+2.0, l_dev+1.8)
        # M1 S/D rails over contacts on COMP (v1 contacts were on field oxide)
        box('M1', x-0.6, ry+0.75, aw+1.2, 0.5); box('M1', x-0.6, ry+l_dev+1.35, aw+1.2, 0.5)
        for i in range(n):
            fx = x + i*pitch
            # poly endcap 0.35 beyond COMP both ends: corners outside COMP
            box('POLY', fx, ry+0.45, w_dev, l_dev+1.7)
            contact(fx+w_dev+0.3, ry+1.0); contact(fx+w_dev+0.3, ry+l_dev+1.6)  # between fingers, not on gate
        placed += n
    used_h = rows*(row_h+1.0)-1.0 if rows else 0
    return placed, used_h

def trim_half(name, mx, my, n_units, n_steer):
    # v2: steer 2 rows (my+0.2, used 7.2), units row my+7.9 (NWELL 7.7-16.7)
    ps, hs = array_block(mx+1.0, my+0.2, 14.0, 7.2, n_steer, 0.6, 0.5, False)
    pu, hu = array_block(mx+1.0, my+7.7, 14.0, 8.8, n_units, 0.6, 6.0, True)
    info['placed'][name] = dict(units_placed=pu, units_needed=n_units,
        steer_placed=ps, steer_needed=n_steer,
        fits_marker=(pu == n_units and ps == n_steer),
        note='shared-diffusion arrays pitch1.2; sel[93] routing/pins NOT drawn; '
             'overflow drawn in spare strip (see strip_overflow)')

def bias_half(name, mx, my):
    pp, hp = array_block(mx+1.0, my+7.7, 12.0, 8.8, 22, 0.6, 6.0, True)
    seg_len, yy = 0.0, my + 0.6
    while yy + 2.0 <= my + 6.8:
        box('POLY', mx+1.0, yy, 13.0, 2.0)
        box('RES', mx+1.0, yy, 13.0, 2.0)
        seg_len += 13.0; yy += 3.5
    info['placed'][name] = dict(pfet_fingers_placed=pp, pfet_fingers_needed_half=22,
        resistor_serpentine_len_um_per_half=seg_len,
        resistor_need_total_um=6618.4+5600.0,
        ccomp_20x20_drawn=False, fits_marker=False,
        note='nfet sinks/diff/tail/ccomp not placed: no room after mirror+serpentine stub')

def cap_half(name, mx, my):
    """MIM plate pair: M5 bottom, MT top, CAPMK/MIMMK markers, via ring stubs."""
    box('M5', mx+1.0, my+1.0, 22.0, 24.0)
    box('MT', mx+2.0, my+2.0, 20.0, 22.0)
    box('CAPMK', mx+1.0, my+1.0, 22.0, 24.0)
    box('MIMMK', mx+2.0, my+2.0, 20.0, 22.0)
    box('M4', mx+1.0, my+1.0, 22.0, 1.2)  # VIA4 landing strip (V4.3b)
    for i in range(6):
        box('VIA4', mx+1.3+i*4.0, my+1.3, 0.26, 0.26)
    plate = 20.0*22.0
    info['placed'][name] = dict(plate_um2=plate,
        cap_pF_at_1f0=round(plate*1.0/1000, 3), cap_pF_at_1f5=round(plate*1.5/1000, 3),
        cap_pF_at_2f0=round(plate*2.0/1000, 3))

MARK = [('CHOPa',107.0,58.4,20,17),('CAPa',1.0,96.4,24,26),('CAPb',26.5,96.4,24,26),
        ('CHOPb',52.0,96.4,20,17),('TRIMa',73.5,96.4,17,17),('TRIMb',92.0,96.4,17,17),
        ('BIASa',110.5,96.4,15,17),('BIASb',127.0,96.4,15,17)]
for nm, x, y, w, h in MARK:
    info['markers_um'][nm] = dict(x=x, y=y, w=w, h=h, area=w*h)
chop_half('CHOPa', 107.0, 58.4); chop_half('CHOPb', 52.0, 96.4)
trim_half('TRIMa', 73.5, 96.4, 16, 47); trim_half('TRIMb', 92.0, 96.4, 15, 46)
bias_half('BIASa', 110.5, 96.4); bias_half('BIASb', 127.0, 96.4)
cap_half('CAPa', 1.0, 96.4); cap_half('CAPb', 26.5, 96.4)

# --- v2 spare-strip overflow: aux shelf strip y113.4-122.4, x52-136.8 ---
# In-marker: TRIM units 12+12=24/31, steer 24+24=48/93, BIAS pfet 10+10=20/44.
# Strip pfet row: 7 trim units + 24 bias pfet = 31 fingers p0.6/6 at ry113.6
# (NWELL 113.4-122.4 exactly strip height). Steer overflow 41 n0.6/0.5 east.
pp_strip, _ = array_block(53.0, 113.6, 37.0, 8.8, 31, 0.6, 6.0, True)
box('NWELL', 89.0, 113.4, 5.4, 9.0)  # bridge to NWELL tap pocket
tap_strip(90.8, 118.0, 2.2, pcomp=False)
box('NWELL', 52.0, 112.4, 84.0, 1.4)  # merge aux NWELLs (NW.2b spacing)
# NWELL tap rail inside bridge over BIAS (DF.13), custom implant clearances
box('COMP', 112.0, 112.65, 22.0, 0.75); box('NPLUS', 111.6, 112.34, 22.8, 1.22)
box('M1', 112.0, 112.7, 22.0, 0.6)
for cx in range(113, 134, 4): contact(float(cx), 113.0)
# substrate tap rails in shelf gaps below aux markers / CHOPa (DF.14)
tap_strip(52.0, 95.0, 84.0, pcomp=True)
tap_strip(107.0, 56.8, 20.0, pcomp=True)
ps_strip, _ = array_block(96.0, 113.6, 40.0, 7.2, 45, 0.6, 0.5, False)
tap_strip(96.0, 120.9, 39.0, pcomp=True)   # substrate tap, strip top
info['placed']['strip_overflow'] = dict(
    pfet_placed=pp_strip, pfet_needed=31, steer_placed=ps_strip,
    steer_needed=45,
    note='trim units 24+7=31/31, bias pfet 20+24=44/44, steer 48+45=93/93 '
         'drawn in keepout; sel/bias routing NOT drawn, taps unrouted')

def region_of(layer_):
    r = db.Region(); r.insert(top.begin_shapes_rec(L[layer_])); return r.merged()
bb = top.bbox(); area = (bb.width()/1000)*(bb.height()/1000)
cov = {}
for nm, layers in dict(COMP=['COMP'],POLY=['POLY'],M1=['M1'],M2=['M2'],M3=['M3'],
                       M4=['M4'],M5=['M5'],MT=['MT']).items():
    a = sum(region_of(l).area() for l in layers)/1e6
    cov[nm] = round(100*a/area, 2)
info['bbox_um'] = [bb.left/1000, bb.bottom/1000, bb.right/1000, bb.top/1000]
info['area_um2'] = round(area); info['coverage_pct'] = cov
# window density (30/50, step5) COMP/POLY
for win in (30, 50):
    out = {}
    for nm in ('COMP', 'POLY'):
        r = region_of(nm); best, bestxy = 0.0, None
        yy = bb.bottom/1000
        while yy + win <= bb.top/1000 + 1e-9:
            xx = bb.left/1000
            while xx + win <= bb.right/1000 + 1e-9:
                clip = db.Region(db.Box(round(xx*1000), round(yy*1000),
                                        round((xx+win)*1000), round((yy+win)*1000)))
                c = 100*(r & clip).area()/1e6/(win*win)
                if c > best: best, bestxy = c, (round(xx,1), round(yy,1))
                xx += 5.0
            yy += 5.0
        out[nm] = dict(max_pct=round(best,1), at=bestxy)
    info[f'window{win}'] = out
out = M / 'ota044_aux_geom.gds'; ly.write(str(out))
(M / 'info_aux_geom.json').write_text(json.dumps(info, indent=1))
print(out); print(json.dumps(info, indent=1))
