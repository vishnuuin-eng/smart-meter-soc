#!/usr/bin/env python3
"""Mission141 cautious density fill for analog blocks (GF180MCU variant D, 5LM).

Policy (owner: fill cautiously on analog side and clock signals):
- Dummy layers only (datatype 4): COMP 22/4, POLY 30/4, M1-M5 34/36/42/46/81 /4.
  No circuit geometry/device/net changed. Original GDS untouched; *_fill141.gds out.
- Minimum fill: subsample tiles to just above die-density targets used as
  per-block proxy (COMP>=27%, POLY>=15.5%, M1-M5>=32%; deck minima
  25/14/30). COMP tiles are NOT subsampled (DCF.1a gap rule needs coverage).
- Enlarged keepouts vs deck: metal dummy >=2.5um to same-layer circuit metal
  (deck DM.3 = 2um; CLK block 3.5um + >=0.5um to adjacent-layer circuit
  metal, zero vertical overlap in CLK; other blocks adjacent overlap
  measured and reported),
  >=6um to FuseTop/MIM plate layer 75 (DM.8), >=2um to CAP_MK/RES_MK.
- COMP dummy >=4um to circuit COMP (deck 3.5), >=2um to POLY (deck 1.5),
  well-boundary ring exclusion +-2um (PDK fill script method), >=4um RES_MK,
  >=3um CAP_MK/BJT/diode markers.
- POLY dummy 6x6 only covering a selected 4x4 COMP dummy (DPF.1, Mission034
  proven geometry), >=4.5um COMP, >=6.5um POLY, >=21um RES_MK (deck 19.7),
  >=3um to M1/M2 circuit metal.
- No fill within 10um of clock-net labels, 7um of sensitive-analog labels,
  3um of block bbox edge (assembly neighbour spacing).
- Small staggered tiles (metal 2.6x2.6, per-layer origin offset) to limit
  floating-plate coupling area and vertical alignment.
Density is finally a DIE-level rule; per-block fill is a proxy and final
fill must be rebalanced at assembly (digital/SRAM/pads contribute).
ROUTING FIRST (owner correction 2026-12-29): top-level routing is done
before fill. This fill therefore RESERVES routing channels and must not
block them: 12um perimeter channel inside every block bbox (15um CLK),
pin-escape corridors (8um, clock nets 10um) from every top-level label to
the nearest bbox edge, all excluded from fill and drawn as M1-M5 BLK
(datatype 5) fill-blockage markers. Fill GDS are candidates to be
regenerated after assembly routing with routed nets added as keepouts;
do not merge fill into a block before its top-level routes are frozen.
"""
import json, pathlib, re, sys
import klayout.db as db

BASE = pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT = pathlib.Path(__file__).parent
BLOCKS = {
 "BG":   ("mission140_bg_shield/bg140_x2.gds", "bg140_x2_fill141.gds"),
 "LDO":  ("mission140_ldo_fix/ldo140.gds", "ldo140_fill141.gds"),
 "PGA":  ("mission134b_pga_adc/pga/pga134.gds", "pga134_fill141.gds"),
 "INT1": ("mission134b_pga_adc/int1/int1_134.gds", "int1_134_fill141.gds"),
 "INT2": ("mission134b_pga_adc/int2/int2_134.gds", "int2_134_fill141.gds"),
 "COMP": ("mission134b_pga_adc/comp/comp134.gds", "comp134_fill141.gds"),
 "POR":  ("mission134c_shared_floorplan/por/por134.gds", "por134_fill141.gds"),
 "BIAS": ("mission134c_shared_floorplan/bias/bias134.gds", "bias134_fill141.gds"),
 "CLK":  ("mission134c_shared_floorplan/clock/clk134.gds", "clk134_fill141.gds"),
}
LAY = dict(COMP=(22,0),NWELL=(21,0),LVPWELL=(204,0),DUAL=(55,0),POLY=(30,0),
  RES_MK=(110,5),CAP_MK=(117,5),DIODE_MK=(115,5),BJT_MK=(127,5),LVS_BJT=(118,5),
  FUSE=(75,0),M1=(34,0),M2=(36,0),M3=(42,0),M4=(46,0),M5=(81,0),
  DCOMP=(22,4),DPOLY=(30,4),DM1=(34,4),DM2=(36,4),DM3=(42,4),DM4=(46,4),DM5=(81,4))
CLOCK_RE = re.compile(r'(CLK|PHI|CHBR|CHN|BCH|DIV|CMD|_CH|CH_|S[AB][0-9]|T[AB][0-9])', re.I)
SENS_RE = re.compile(r'(VREF|VOUT|FB|INP|INN|VIN|VCM|NT1|POR_OUT|BO_VALID)', re.I)
TARGET = dict(COMP=27.0, POLY=15.5, M1=32.0, M2=32.0, M3=32.0, M4=32.0, M5=32.0)

def region(top, ly, name):
    if name not in LAY: return db.Region()
    li = ly.find_layer(*LAY[name])
    if li is None: return db.Region()
    r = db.Region(); r.insert(top.begin_shapes_rec(li)); return r.merged()

def sized(r, um): return r.sized(int(round(um*1000))) if not r.is_empty() else r

def tiles_in(ly, top, allowed, tile_um, pitch_um, skew_um, origin_um, tag):
    """Use fill_region into a temp cell; return list of (x,y) lower-left um."""
    fc = ly.create_cell(f"F141_TILE_{tag}")
    t = int(round(tile_um*1000))
    # fill cell shape is dummy-layer agnostic here; use a scratch layer 999/0
    li = ly.layer(999,0)
    fc.shapes(li).insert(db.Box(0,0,t,t))
    holder = ly.create_cell(f"F141_HOLD_{tag}")
    p = int(round(pitch_um*1000)); s = int(round(skew_um*1000))
    ox, oy = int(round(origin_um[0]*1000)), int(round(origin_um[1]*1000))
    holder.fill_region(allowed, fc.cell_index(), db.Box(0,0,t,t),
                       db.Vector(p,s), db.Vector(s,p), db.Point(ox,oy))
    pts = []
    for inst in holder.each_inst():
        tr = inst.trans; pts.append((tr.disp.x/1000.0, tr.disp.y/1000.0))
    ly.delete_cell(holder.cell_index()); ly.delete_cell(fc.cell_index())
    return sorted(pts, key=lambda q:(q[1],q[0]))

def subsample(pts, need_area, tile_area):
    if need_area <= 0: return []
    n = min(len(pts), int(need_area/tile_area)+1)
    if n >= len(pts): return pts
    # evenly spaced in row-major order -> spatially interleaved, deterministic
    return [pts[int(i*len(pts)/n)] for i in range(n)]

def insert_tiles(top, ly, layer, pts, tile_um):
    li = ly.layer(*LAY[layer]); t = int(round(tile_um*1000))
    for x,y in pts:
        xi, yi = int(round(x*1000)), int(round(y*1000))
        top.shapes(li).insert(db.Box(xi,yi,xi+t,yi+t))

def coverage(top, ly, bbox_area):
    cov = {}
    for nm, layers in dict(COMP=['COMP','DCOMP'],POLY=['POLY','DPOLY'],
            M1=['M1','DM1'],M2=['M2','DM2'],M3=['M3','DM3'],M4=['M4','DM4'],
            M5=['M5','DM5']).items():
        a = sum(region(top,ly,l).area() for l in layers)/1e6
        cov[nm] = round(100*a/bbox_area,2)
    return cov

def label_keepouts(top, ly, bb=None):
    """Boxes around clock (15um) / sensitive (10um) net label points, top cell."""
    ko = db.Region(); found = []
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        if info.datatype != 10: continue
        for s in top.each_shape(li):
            if not s.is_text(): continue
            nm = s.text.string; rad = None
            if CLOCK_RE.search(nm): rad = 10.0
            elif SENS_RE.search(nm): rad = 7.0
            p = s.text.trans.disp
            if rad:
                r = int(rad*1000)
                ko.insert(db.Box(p.x-r,p.y-r,p.x+r,p.y+r)); found.append(nm)
            if bb is not None:  # pin-escape corridor to nearest edge (routing reserve)
                w = int((10.0 if CLOCK_RE.search(nm) else 8.0)*500)
                d = [(p.x-bb.left,'L'),(bb.right-p.x,'R'),(p.y-bb.bottom,'B'),(bb.top-p.y,'T')]
                edge = min(d)[1]
                if edge=='L': ko.insert(db.Box(bb.left,p.y-w,p.x+w,p.y+w))
                elif edge=='R': ko.insert(db.Box(p.x-w,p.y-w,bb.right,p.y+w))
                elif edge=='B': ko.insert(db.Box(p.x-w,bb.bottom,p.x+w,p.y+w))
                else: ko.insert(db.Box(p.x-w,p.y-w,p.x+w,bb.top))
    return ko.merged(), sorted(set(found))

def process(name):
    src_rel, out_name = BLOCKS[name]
    ly = db.Layout(); ly.read(str(BASE/src_rel)); top = ly.top_cell()
    bb = top.bbox(); W,H = bb.width()/1000, bb.height()/1000; area = W*H
    cov0 = coverage(top, ly, area)
    perim = 15000 if name=='CLK' else 12000  # routing channel reserve (um x1000)
    frame = db.Region(db.Box(bb.left+perim, bb.bottom+perim, bb.right-perim, bb.top-perim))
    lab_ko, lab_names = label_keepouts(top, ly, bb)
    R = {n: region(top,ly,n) for n in LAY}
    info = dict(block=name, topcell=top.name, bbox_um=[bb.left/1000,bb.bottom/1000,bb.right/1000,bb.top/1000],
                area_um2=round(area), cov_before_pct=cov0, label_keepout_nets=lab_names, fill={})
    # ---- COMP dummy (all allowed tiles; DCF.1a) ----
    ko = db.Region()
    for n,um in [('COMP',4.0),('POLY',2.0),
                 ('RES_MK',4.0),('CAP_MK',3.0),('DIODE_MK',3.0),('BJT_MK',3.0),('LVS_BJT',3.0)]:
        ko += sized(R[n], um)
    for n in ('NWELL','DUAL','LVPWELL'):  # boundary ring only (PDK fill script), +2um cautious
        if not R[n].is_empty(): ko += sized(R[n],2.0) - sized(R[n],-2.0)
    allowed = frame - ko.merged() - lab_ko
    comp_pts = tiles_in(ly, top, allowed, 4.0, 6.8, 1.45, (bb.left/1000+perim/1000, bb.bottom/1000+perim/1000), name+"C")
    insert_tiles(top, ly, 'DCOMP', comp_pts, 4.0)
    info['fill']['DCOMP'] = dict(tiles=len(comp_pts), tile_um=4.0, pitch_um=6.8)
    # ---- POLY dummy covering subset of comp tiles ----
    ko = db.Region()
    for n,um in [('COMP',4.5),('POLY',6.5),
                 ('RES_MK',21.0),('CAP_MK',6.0),('M1',3.0),('M2',3.0)]:
        ko += sized(R[n], um)
    for n in ('NWELL','DUAL','LVPWELL'):
        if not R[n].is_empty(): ko += sized(R[n],2.0) - sized(R[n],-2.0)
    ko = ko.merged() + lab_ko
    cand = []
    for x,y in comp_pts:
        px, py = x-1.0, y-1.0
        tr = db.Region(db.Box(int(px*1000),int(py*1000),int((px+6)*1000),int((py+6)*1000)))
        if (tr & ko).is_empty() and px >= bb.left/1000+perim/1000 and py >= bb.bottom/1000+perim/1000 \
           and px+6 <= bb.right/1000-perim/1000 and py+6 <= bb.top/1000-perim/1000:
            cand.append((px,py))
    # spacing between poly dummies >=1.1 (DPF.2b): comp pitch 6.8 skew -> poly
    # tiles on adjacent comp tiles can be <1.1 apart; greedily enforce >=7.2 pitch
    spaced = []
    for p in cand:
        if all(abs(p[0]-q[0])>=7.2 or abs(p[1]-q[1])>=7.2 for q in spaced):
            spaced.append(p)
    need = TARGET['POLY']/100*area - cov0['POLY']/100*area
    poly_pts = subsample(spaced, need, 36.0)
    insert_tiles(top, ly, 'DPOLY', poly_pts, 6.0)
    info['fill']['DPOLY'] = dict(tiles=len(poly_pts), candidates=len(spaced), tile_um=6.0)
    # ---- Metal dummy M1-M5 ----
    same_ko = 3.5 if name=="CLK" else 2.5
    metals = ['M1','M2','M3','M4','M5']
    for i,m in enumerate(metals):
        ko = sized(R[m], same_ko)
        if i>0: ko += sized(R[metals[i-1]], 0.5)
        if i<4: ko += sized(R[metals[i+1]], 0.5)
        if m=='M1': ko += sized(R['POLY'], 1.5)
        ko += sized(R['FUSE'], 6.0) + sized(R['CAP_MK'], 2.0) + sized(R['RES_MK'], 2.0)
        allowed = frame - ko.merged() - lab_ko
        off = 0.9*i
        pts = tiles_in(ly, top, allowed, 2.6, 4.2, 0.9,
                       (bb.left/1000+perim/1000+off, bb.bottom/1000+perim/1000+off), name+m)
        need = TARGET[m]/100*area - cov0[m]/100*area
        sel = subsample(pts, need, 6.76)
        insert_tiles(top, ly, 'D'+m, sel, 2.6)
        info['fill']['D'+m] = dict(tiles=len(sel), candidates=len(pts), tile_um=2.6,
                                   pitch_um=4.2, same_layer_keepout_um=same_ko)
    info['cov_after_pct'] = coverage(top, ly, area)
    # vertical overlap of fill vs adjacent circuit metal (coupling proxy, um2)
    ov = {}
    for i,m in enumerate(metals):
        f = region(top,ly,'D'+m); tot = 0.0
        for j in (i-1,i+1):
            if 0<=j<5: tot += (f & R[metals[j]]).area()/1e6
        ov[m] = round(tot,2)
    info['fill_adjacent_overlap_um2'] = ov
    # routing-reserve BLK markers: perimeter ring + escape corridors (lab_ko)
    ring = db.Region(db.Box(bb.left,bb.bottom,bb.right,bb.top)) - frame
    reserve = (ring + lab_ko).merged()
    for lay in [(34,5),(36,5),(42,5),(46,5),(81,5)]:
        li = ly.layer(*lay)
        for poly in reserve.each():
            top.shapes(li).insert(poly)
    info['routing_reserve'] = dict(perimeter_um=perim/1000, pin_escape_width_um='8 (clock 10)',
        reserve_area_um2=round(reserve.area()/1e6), reserve_pct_of_bbox=round(100*reserve.area()/1e6/area,1),
        blk_layers='M1-M5 datatype5', note='fill excluded from reserve; regenerate after top-level routing')
    ly.write(str(OUT/out_name))
    info['out'] = out_name
    print(json.dumps(info))
    return info

if __name__ == '__main__':
    names = sys.argv[1:] or list(BLOCKS)
    res = [process(n) for n in names]
    (OUT/'fill141_results.json').write_text(json.dumps(res,indent=1))
