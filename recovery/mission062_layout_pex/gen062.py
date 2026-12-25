"""Mission062 slice C: passive cells/banks GF180MCU variant D, 5LM, MIM-B 2fF/um2,
ppolyf_u_1k (1k/sq). Unit MIM 1pF = 25x20um FuseTop (500um2). Unit poly-R W=2um.
Banks: integrator caps (Cs=Cd=2p Cf=4p Cs2=Cd2=0.25p Cf2=1p), PGA caps
(Cfb47p Cmid10p Cs4px2), resistor bank (PGA R1/Rf/Rser/Rz, ref div 47.2k x2,
LDO div 1.05M/1M as 50k units, bias Rnb90k). Geometry from KLayout DRC/LVS
deck rules MIMTM.1-11 / HRES.1-12 (see CHECKPOINT). Integer nm."""
import json, pathlib
import klayout.db as db
M = pathlib.Path(__file__).parent
LAY = dict(COMP=(22,0),NWELL=(21,0),POLY=(30,0),PPLUS=(31,0),NPLUS=(32,0),
 CONT=(33,0),M1=(34,0),VIA1=(35,0),M2=(36,0),VIA2=(38,0),M3=(42,0),VIA3=(40,0),
 M4=(46,0),VIA4=(41,0),M5=(81,0),SAB=(49,0),RESISTOR=(62,0),FUSETOP=(75,0),
 RES_MK=(110,5),CAP_MK=(117,5),MIM_L_MK=(117,10),
 DCOMP=(22,4),DPOLY=(30,4),DM1=(34,4),DM2=(36,4),DM3=(42,4),
 M1LBL=(34,10),M3LBL=(42,10),M5LBL=(81,10))

class Cell:
    def __init__(self, name):
        self.ly = db.Layout(); self.ly.dbu = 0.001
        self.L = {n: self.ly.layer(*v) for n, v in LAY.items()}
        self.top = self.ly.create_cell(name); self.name = name
        self.devs = []   # schematic lines
        self.nets = []
    def box(self, layer, x, y, w, h):
        assert w > 0 and h > 0, (layer, x, y, w, h)
        self.top.shapes(self.L[layer]).insert(db.Box(
            round(x*1000), round(y*1000), round((x+w)*1000), round((y+h)*1000)))
    def label(self, layer, net, x, y):
        if net not in self.nets: self.nets.append(net)
        self.top.shapes(self.L[layer]).insert(
            db.Text(net.upper(), db.Trans(db.Vector(round(x*1000), round(y*1000)))))
    def via(self, layer, cx, cy, s=0.26):
        self.box(layer, cx-s/2, cy-s/2, s, s)
    def cap_unit(self, x, y, w=25.0, h=20.0):
        """MIM-B unit, FuseTop (x,y,w,h). Top pad M5 north, bottom pad M5 south
        via M4 tab. Returns (top_pad_cx, top_pad_top_y, bot_cx, bot_pad_bot_y)."""
        self.box('FUSETOP', x, y, w, h); self.box('CAP_MK', x, y, w, h)
        self.box('MIM_L_MK', x, y, w, h)
        self.box('M4', x-1, y-1, w+2, h+2)                 # bottom plate, 1.0 overlap
        cx = x + w/2
        self.box('M4', cx-2.5, y-7, 5, 6)                  # south tab (to y-1)
        for dx in (-1.2, 0, 1.2): self.via('VIA4', cx+dx, y-2.6)
        self.box('M5', cx-2.5, y-4, 5, 2.8)                # bottom pad M5
        self.via('VIA3', cx, y-6)                          # down to M3 bus pad
        self.box('M3', cx-1, y-7, 2, 2)
        self.box('M5', x+0.5, y+0.5, w-1, h-1)             # top plate strap
        self.box('M5', cx-2.5, y+h-0.5, 5, 3.5)            # north pad to y+h+3
        vx = x + 2.5
        while vx < x + w - 2:
            vy = y + 2.5
            while vy < y + h - 2:
                self.via('VIA4', vx, vy); vy += 4.0
            vx += 4.0
        return cx, y+h+3, cx, y-6
    def res_unit(self, x, y, length, w=2.0):
        """ppolyf_u_1k horizontal, body length L (RES_MK), heads 2um each end.
        Returns (west_cx, east_cx, cy)."""
        self.box('POLY', x, y, length+4, w)
        self.box('RES_MK', x+2, y, length, w)
        self.box('SAB', x+1.9, y-0.4, length+0.2, w+0.8)
        self.box('RESISTOR', x-0.4, y-0.4, length+4.8, w+0.8)
        self.box('PPLUS', x-0.3, y-0.3, 2.3, w+0.6)        # overlap SAB 0.1
        self.box('PPLUS', x+2+length, y-0.3, 2.3, w+0.6)
        for cx in (x+1, x+3+length):
            self.box('CONT', cx-0.11, y+w/2-0.11, 0.22, 0.22)
            self.box('M1', cx-0.6, y+0.4, 1.2, w-0.8)
        return x+1, x+3+length, y+w/2
    def sub_tap(self, x, y, net='vss'):
        self.box('COMP', x, y, 4, 1.0); self.box('PPLUS', x-0.4, y-0.4, 4.8, 1.8)
        self.box('M1', x, y+0.15, 4, 0.7)
        for dx in (0.7, 2.0, 3.3): self.box('CONT', x+dx-0.11, y+0.39, 0.22, 0.22)
        self.label('M1LBL', net, x+2, y+0.5)
    def fill_feol(self, x0, y0, x1, y1):
        yy = y0
        while yy + 6 <= y1:
            xx = x0
            while xx + 6 <= x1:
                self.box('DCOMP', xx+1, yy+1, 4, 4)
                if (round((xx-x0)/7.9) + round((yy-y0)/7.9)) % 3 == 0:
                    self.box('DPOLY', xx, yy, 6, 6)
                xx += 7.9
            yy += 7.9
    def write(self, fname):
        bb = self.top.bbox()
        info = dict(top=self.name, bbox_um=[bb.left/1000, bb.bottom/1000,
                    bb.right/1000, bb.top/1000],
                    w_um=bb.width()/1000, h_um=bb.height()/1000,
                    area_um2=round(bb.width()*bb.height()/1e6),
                    nets=self.nets, ndev=len(self.devs))
        self.ly.write(str(M/fname))
        (M/(fname.replace('.gds', '_info.json'))).write_text(json.dumps(info, indent=1))
        sch = [f"* Mission062 {self.name} as-laid LVS schematic",
               f".subckt {self.name} " + " ".join(self.nets)] + self.devs + \
              [f".ends {self.name}"]
        (M/(fname.replace('.gds', '_schem.spice'))).write_text("\n".join(sch)+"\n")
        print(fname, info)
        return info

# ---------- 1. unit cell ----------
c = Cell('PASSIVE_UNIT062')
c.cap_unit(5, 12)
c.label('M5LBL', 'ctop', 17.5, 34); c.label('M5LBL', 'cbot', 17.5, 9)
c.devs.append("C0 ctop cbot cap_mim_2f0fF l=25u w=20u")
wx, ex, cy = c.res_unit(5, 2, 20)      # 10k body
c.label('M1LBL', 'r1', wx, cy); c.label('M1LBL', 'r2', ex, cy)
c.devs.append("R0 r1 r2 vss ppolyf_u_1k l=20u w=2u r=10k")
c.sub_tap(38, 2)
c.write('unit062.gds')

# ---------- generic cap bank: groups, each group own row(s) ----------
def cap_bank(name, groups, fname, cols=13):
    """groups: list of (net_top, net_bot, n_units) or (..., (w,h)) small cap.
    Top bus M5 north of each row -> stub/trunk; bottom bus M3 south."""
    c = Cell(name); pitch_x, pitch_y = 31.0, 30.0
    y = 10.0; dev = 0; trunks = {}
    for g in groups:
        nt, nb, n = g[0], g[1], g[2]
        w, h = g[3] if len(g) > 3 else (25.0, 20.0)
        rows = [min(cols, n-i*cols) for i in range((n+cols-1)//cols)]
        for ri, rn in enumerate(rows):
            pads_t, pads_b = [], []
            for i in range(rn):
                x = 10 + i*pitch_x
                tcx, tty, bcx, bby = c.cap_unit(x, y, w, h)
                pads_t.append((tcx, tty)); pads_b.append((bcx, bby))
                c.devs.append(f"C{dev} {nt} {nb} cap_mim_2f0fF l={w:g}u w={h:g}u"); dev += 1
            # top bus M5
            by = y + h + 4.0
            x0 = min(p[0] for p in pads_t) - 1; x1 = max(p[0] for p in pads_t) + 1
            c.box('M5', x0, by, x1-x0, 1.0)
            for px, py in pads_t: c.box('M5', px-1, py-0.5, 2, by+1-(py-0.5))
            # bottom bus M3
            byb = y - 8.0
            c.box('M3', x0, byb, x1-x0, 1.0)
            for px, py in pads_b: c.box('M3', px-1, byb, 2, py+1-byb)
            trunks.setdefault(nt, []).append((x1, by+0.5, 'M5'))
            trunks.setdefault(nb, []).append((x1, byb+0.5, 'M3'))
            y += pitch_y
        y += 4
    # trunks east: staggered x per net, vertical spanning its rows only
    nets_sorted = sorted(trunks, key=lambda n: min(p[1] for p in trunks[n]))
    for i, net in enumerate(nets_sorted):
        pts = trunks[net]; layer = pts[0][2]
        tx = 10 + cols*pitch_x + 4 + i*3.0
        ys = [p[1] for p in pts]
        for px, py, _ in pts:
            c.box(layer, px, py-0.5, tx+0.5-px, 1.0)
        c.box(layer, tx-0.5, min(ys)-0.5, 1.0, max(ys)-min(ys)+1.0)
        c.label('M5LBL' if layer == 'M5' else 'M3LBL', net, tx, max(ys))
    bb_w = 10 + cols*pitch_x + 4 + len(nets_sorted)*3.0
    c.fill_feol(2, 2, bb_w, y)
    return c.write(fname)

# integrator caps: Cs=Cd=2p Cf=4p (1p units), Cs2=Cd2=0.25p (12.5x10), Cf2=1p
cap_bank('INT_CAPS062', [
    ('cs_t','cs_b',2), ('cd_t','cd_b',2), ('cf_t','cf_b',4),
    ('cs2_t','cs2_b',1,(12.5,10.0)), ('cd2_t','cd2_b',1,(12.5,10.0)),
    ('cf2_t','cf2_b',1)], 'intcaps062.gds', cols=4)
# PGA caps: Cfb47p Cmid10p Cs4p x2 ; also Cnb10p bank row group
cap_bank('PGA_CAPS062', [
    ('cfb_t','cfb_b',47), ('cmid_t','cmid_b',10),
    ('csa_t','csa_b',4), ('csb_t','csb_b',4), ('cnb_t','cnb_b',10)],
    'pgacaps062.gds', cols=13)

# ---------- resistor bank: series chains of units ----------
c = Cell('RES_BANK062'); dev = 0; y = 6.0
def chain(net_a, net_b, units):
    """units: list of body lengths (W=2). Serpentine M1 links, rows pitch 6."""
    global dev, y
    nodes = [net_a] + [f"{net_a}_{net_b}_n{i}" for i in range(len(units)-1)] + [net_b]
    ends = []
    for i, L in enumerate(units):
        wx, ex, cy = c.res_unit(6, y, L)
        ends.append((wx, ex, cy))
        c.devs.append(f"R{dev} {nodes[i]} {nodes[i+1]} vss ppolyf_u_1k l={L:g}u w=2u r={L/2:g}k")
        dev += 1; y += 6.0
    for i in range(len(units)-1):
        # link alternating east/west ends
        x = ends[i][1] if i % 2 == 0 else ends[i][0]
        c.box('M1', x-0.6, ends[i][2]-0.4, 1.2, ends[i+1][2]-ends[i][2]+0.8)
    # terminal stubs + labels (west of first, end of last)
    c.box('M1', 3.4, ends[0][2]-0.4, ends[0][0]-3.4+0.6, 0.8)
    c.label('M1LBL', net_a, 3.9, ends[0][2])
    last_x = ends[-1][1] if (len(units)-1) % 2 == 0 else ends[-1][0]
    # last free end: opposite of link side (or east if single)
    if len(units) == 1: last_x = ends[-1][1]
    elif (len(units)-2) % 2 == 0: last_x = ends[-1][0]   # linked at east
    else: last_x = ends[-1][1]
    c.box('M1', last_x-0.6, ends[-1][2]-0.4, 3.2, 0.8)
    c.label('M1LBL', net_b, last_x+1.6, ends[-1][2])
    y += 4
# PGA: R1 2k, Rf 16k, series 12.5k, Rz(ref) 2k, Rz(ldo) 5k -- single units
chain('pga_r1_a','pga_r1_b',[4]); chain('pga_rf_a','pga_rf_b',[32])
chain('pga_rser_a','pga_rser_b',[25]); chain('ref_rz_a','ref_rz_b',[4])
chain('ldo_rz_a','ldo_rz_b',[10])
# bias Rnb 90k = 9x10k ; ref divider 47.2k = 8x5.9k (L=11.8,W=2) x2
chain('rnb_a','rnb_b',[20]*9)
chain('refdiv_a','refdiv_m',[11.8]*8)
chain('refdiv_m2','refdiv_b',[11.8]*8)
# LDO divider 1.05M = 21x50k (L=100), 1M = 20x50k
chain('ldodiv_a','ldodiv_m',[100]*21)
chain('ldodiv_m2','ldodiv_b',[100]*20)
c.sub_tap(6, y+2); y += 8
c.write('resbank062.gds')
print('GEN062_DONE')
