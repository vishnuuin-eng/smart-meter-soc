#!/usr/bin/env python3
"""Mission140B: BG shield fix (from Mission136 shrink -- symmetry-constrained repack found by
search136.py: PTAT instances rotated 90deg (spine north, A pin-ends
west / B mirrored pin-ends east), all other blocks byte-identical,
plus channel/margin squeeze vs Mission134. GF180MCU variant D 5LM.
  bottom: constA | notch | constB(mir)   (width bottleneck)
  mid:    coreA | coreB(mir)
  top:    auxA | ptatA(rot90) | ptatB(rot90+mir) | auxB(mir)
PTAT pin access: via4/M5 taps staggered along the (now horizontal)
M4 spine tracks; trim/power north, pg/vbc/vref south. PTAT has no
M5/caps, so M5 verticals over its body are safe.
Routing: M4 pin stubs into channels, M3 horizontal channel buses,
M5 verticals (incl. buried core snd/ssc escape taps, edge escapes),
M4 power trunks in channels/margins + M5 power verticals in
margins/centre, perimeter p+ guard ring tied vss, centre ptap strips.
Mission140B changes (owner: "Shield the bg to vss strong and avoid
from clock routes"; M139 FAIL2 bch/bchb->vout ~19fF, 3.30mVpp):
bch/bchb south escapes rerouted west (M3 jogs y312.0/312.9 in free
band over NOTCH, right-angle crossings under M5 escapes) to south
columns x481.0/484.2, >14um from vout x499.11, no parallel adjacency;
wide VSS M5 shield lines between west clocks and vnotch/vbuf/vout
(x482.6/485.8/487.4 w0.6), flanking vout both sides (x498.19 west,
x500.03 east, w0.44 pitch-limited) and east of remaining clock
bundle (x516.2 w0.6), tied to bot+ch1 vss trunks (east vout shield
south-tied, north end stops below vrefA vertical). Explicit Cout
2.03pF MIM (12x84.67um plate) in empty top-centre gap x424.5-436.5
y590-674.67, bottom plate tied x3 to centre vss vertical, top plate
via shielded M5 stub x430.5 (shields x428.7/432.3 tied ch1+ch2 vss
trunks + north M4 strap) and M4 jog in ch1 y317.9 to vout pin.
Zero bbox growth vs M136. NOTE vout already has Chold2 20pF in
NOTCH; Cout adds only ~10% shunt -- shield/reroute is the fix,
Cout is margin/defence-in-depth (M139 "cap-less vout" was wrong).
Production HOLD, no push. DAC gp/vr are internal servo nodes of the
const DAC (not pins) and are deliberately NOT routed externally.
"""
import json, pathlib, re
import klayout.db as db

M = pathlib.Path(__file__).parent
REC = M.parent
SOURCES = {
 "BG115_CORE": REC/"mission115_bg_layout/bg115_core.gds",
 "BG119_AUX": REC/"mission121_bg_5lm/aux/bg121_aux.gds",
 "BG119_DAC_CONST": REC/"mission121_bg_5lm/dac/bg121_dac.gds",
 "BG119_DAC_PTAT": REC/"mission121_bg_5lm/dac/bg121_dac.gds",
 "BG119_NOTCHBUF": REC/"mission121_bg_5lm/notchbuf/bg121_notchbuf.gds",
}
AUG = {
 "BG115_CORE": REC/"mission115_bg_layout/bg115_schem_augmented.spice",
 "BG119_AUX": REC/"mission121_bg_5lm/aux/bg121_aux_augmented.spice",
 "BG119_DAC_CONST": REC/"mission121_bg_5lm/dac/bg121_dac_const_augmented.spice",
 "BG119_DAC_PTAT": REC/"mission121_bg_5lm/dac/bg121_dac_ptat_augmented.spice",
 "BG119_NOTCHBUF": REC/"mission121_bg_5lm/notchbuf/bg121_notchbuf_augmented.spice",
}
# pin escape direction per block (spine edge): +1 north, -1 south
PINDIR = {"BG115_CORE":1,"BG119_AUX":-1,"BG119_DAC_CONST":1,
          "BG119_DAC_PTAT":1,"BG119_NOTCHBUF":1}
# buried core nets tapped on their M4 spine segment via via4/M5
BURIED = {"snd1","snd2","ssc1","ssc2"}

ly = db.Layout(); ly.dbu = 0.001
L = {n: ly.layer(*v) for n, v in dict(
    COMP=(22,0), NWELL=(21,0), PPLUS=(31,0), NPLUS=(32,0), CONT=(33,0), M1=(34,0),
    VIA1=(35,0), M2=(36,0), VIA2=(38,0), M3=(42,0), VIA3=(40,0),
    M4=(46,0), VIA4=(41,0), M5=(81,0), M5LBL=(81,10),
    DIODEMK=(115,5), LVPWELL=(204,0), FUSE=(75,0), CAPMK=(117,5), MIMLMK=(117,10)).items()}

cells, pins, bboxes = {}, {}, {}
for name, path in SOURCES.items():
    src = db.Layout(); src.read(str(path)); sc = src.cell(name)
    c = ly.create_cell(name); c.copy_tree(sc); cells[name] = c
    bb = sc.bbox(); bboxes[name] = [bb.left/1000, bb.bottom/1000,
                                    bb.right/1000, bb.top/1000]
    # pin label positions + M4 track width at label
    m4 = [s.box for s in sc.shapes(src.layer(46,0)) if s.is_box()]
    p = {}
    for s in sc.shapes(src.layer(46,10)):
        if not s.is_text(): continue
        x = s.text.trans.disp.x/1000; y = s.text.trans.disp.y/1000
        hits = [b for b in m4 if b.left/1000-0.01 <= x <= b.right/1000+0.01
                and b.bottom/1000-0.01 <= y <= b.top/1000+0.01]
        assert hits, (name, s.text.string)
        b = hits[0]
        p[s.text.string.lower()] = dict(x=x, y=y, w=(b.right-b.left)/1000,
            track=[b.left/1000, b.bottom/1000, b.right/1000, b.top/1000])
    pins[name] = p

W = {k: v[2]-v[0] for k, v in bboxes.items()}
H = {k: v[3]-v[1] for k, v in bboxes.items()}

# ---- placement (bbox bottom-left), mirrored B, PTAT rotated 90 ----
# PTAT rotated footprint: w=H_ptat=146.68, h=W_ptat=221.74
PW, PH = H["BG119_DAC_PTAT"], W["BG119_DAC_PTAT"]
MX, MBOT, MTOP = 5.0, 7.6, 11.4       # 136 (134: 5/9/13, MTOP from PTAT top)
CH1, CH2, GAP = 8.6, 14.1, 4.0        # 136 (134: 10.5/15/7)
bot_w = 2*W["BG119_DAC_CONST"] + GAP + W["BG119_NOTCHBUF"]
TOTW = 2*MX + bot_w                    # bottom row is width bottleneck
y_bot = MBOT
y_ch1 = y_bot + H["BG119_DAC_CONST"]; y_core = y_ch1 + CH1
y_ch2 = y_core + H["BG115_CORE"];     y_top = y_ch2 + CH2
TOTH = y_top + PH + MTOP               # PTAT taller than AUX by 19.34
bx = (TOTW-bot_w)/2
PL = {}  # label -> (cell, x, y, mirror)  [PTAT x,y = rotated bbox BL]
PL["CONST_A"] = ("BG119_DAC_CONST", bx, y_bot, False)
PL["NOTCH"]   = ("BG119_NOTCHBUF", bx+W["BG119_DAC_CONST"]+GAP, y_bot, False)
PL["CONST_B"] = ("BG119_DAC_CONST", TOTW-bx-W["BG119_DAC_CONST"], y_bot, True)
CORE_X = 14.0  # escape columns rel AUX 210-218, clear of cap term pads
for side, mir in (("A", False), ("B", True)):
    aux_x = MX if not mir else TOTW-MX-W["BG119_AUX"]
    ptat_x = MX+W["BG119_AUX"]+GAP if not mir else TOTW-MX-W["BG119_AUX"]-GAP-PW
    core_x = CORE_X if not mir else TOTW-CORE_X-W["BG115_CORE"]
    PL[f"AUX_{side}"]  = ("BG119_AUX", aux_x, y_top, mir)
    PL[f"PTAT_{side}"] = ("BG119_DAC_PTAT", ptat_x, y_top, mir)
    PL[f"CORE_{side}"] = ("BG115_CORE", core_x, y_core, mir)

top = ly.create_cell("BG140_X2")
for label, (name, x, y, mir) in PL.items():
    bb = bboxes[name]
    if name == "BG119_DAC_PTAT":
        # rot90: A Trans(1,False) spine north/pin-ends west;
        # B Trans(1,True) spine north/pin-ends east (mirror pair).
        # bbox orig [1.6,1.6,223.34,148.28] -> footprint PW x PH.
        if mir:
            tr = db.Trans(1, True, db.Vector(round((x-bb[1])*1000),
                                             round((y-bb[0])*1000)))
        else:
            tr = db.Trans(1, False, db.Vector(round((x+bb[3])*1000),
                                              round((y-bb[0])*1000)))
    elif mir:
        tr = db.Trans(2, True, db.Vector(round((x+bb[2])*1000),
                                         round((y-bb[1])*1000)))
    else:
        tr = db.Trans(db.Vector(round((x-bb[0])*1000),
                                round((y-bb[1])*1000)))
    top.insert(db.CellInstArray(cells[name].cell_index(), tr))

def pin_xy(label, pin):
    name, x, y, mir = PL[label]; bb = bboxes[name]; p = pins[name][pin]
    gx = x + (bb[2]-p["x"]) if mir else x + (p["x"]-bb[0])
    gy = y + (p["y"]-bb[1])
    # track end on escape edge
    t = p["track"]
    edge_y = y + ((t[3]-bb[1]) if PINDIR[name] > 0 else (t[1]-bb[1]))
    return gx, gy, edge_y, p["w"]

# ---- routing shape registry for self-check + length accounting ----
shapes = []   # (net, layer, x0,y0,x1,y1)
def box(net, layer, x0, y0, x1, y1):
    if x1 < x0: x0, x1 = x1, x0
    if y1 < y0: y0, y1 = y1, y0
    assert x1-x0 > 0.1 and y1-y0 > 0.1, (net, layer, x0, y0, x1, y1)
    top.shapes(L[layer]).insert(db.Box(round(x0*1000), round(y0*1000),
                                       round(x1*1000), round(y1*1000)))
    shapes.append((net, layer, x0, y0, x1, y1))
def via(net, layer, cx, cy, s=0.26):
    box(net, layer, cx-s/2, cy-s/2, cx+s/2, cy+s/2)
def label(net, x, y):
    top.shapes(L["M5LBL"]).insert(db.Text(net, db.Trans(
        db.Vector(round(x*1000), round(y*1000)))))

netlen = {}
def addlen(net, layer, length):
    netlen.setdefault(net, {})[layer] = \
        netlen.setdefault(net, {}).get(layer, 0) + length

STUB = 3.0
def pin_access(net, label_, pin):
    """M4 stub from pin track into channel + via4; returns (x, y_via)."""
    name = PL[label_][0]; d = PINDIR[name]
    x, gy, edge_y, w = pin_xy(label_, pin)
    if pin in BURIED and name == "BG115_CORE":
        # tap buried M4 spine segment via4/M5; spine column reused by
        # pg/vbc above and cluster is dense, so jog east (west if mir)
        # to free x east of cluster, staggered jog heights
        box(net, "M5", x-0.3, gy-0.3, x+0.3, gy+0.3)
        via(net, "VIA4", x, gy)
        off, rise = {"snd1":(15,16),"snd2":(16,10),
                     "ssc1":(5,16),"ssc2":(6,10)}[pin]
        dx = -off if PL[label_][3] else off
        jy = gy + rise
        box(net, "M5", x-0.22, gy, x+0.22, jy)
        box(net, "M5", x, jy-0.22, x+dx, jy+0.22)
        box(net, "M5", x-0.32, jy-0.32, x+0.32, jy+0.32)
        box(net, "M5", x+dx-0.32, jy-0.32, x+dx+0.32, jy+0.32)
        addlen(net, "M5jog", abs(dx)+rise)
        return x+dx, jy
    y1 = edge_y + d*STUB
    box(net, "M4", x-w/2, min(edge_y, y1)-0.0, x+w/2, max(edge_y, y1))
    # overlap pin track end by construction (stub starts at track end);
    # extend 0.5 back over track for solid merge
    box(net, "M4", x-w/2, edge_y-d*0.5 if d > 0 else edge_y,
        x+w/2, edge_y if d > 0 else edge_y-d*0.5)
    yv = edge_y + d*(STUB-0.8)
    via(net, "VIA4", x, yv)
    addlen(net, "M4stub", STUB)
    return x, yv

# PTAT rotated spine taps: tap x offset rel rotated bbox (A side),
# staggered pitch 1.0 along horizontal M4 tracks (track x-ranges:
# vref<=10.2, pg<=121.9, vbc<=73.5, trim<=64.5..72.8, pwr<=123).
PTAT_TAP = {"vref":6.0, "pg":12.0, "vbc":18.0,
            **{f"t{i}":24.0+i for i in range(6)},
            **{f"tb{i}":30.0+i for i in range(6)},
            "vdd":36.0, "vss":37.0}
def ptat_access(net, label_, pin):
    """via4/M5 tap on rotated PTAT spine track; returns (x, y_tap)."""
    name, x, y, mir = PL[label_]
    p = pins[name][pin]          # orig pin label: x=track col, y~144.9
    ty = y + (p["x"] - bboxes[name][0])   # track row in rotated cell
    tx = x + (PW - PTAT_TAP[pin] if mir else PTAT_TAP[pin])
    box(net, "M5", tx-0.3, ty-0.3, tx+0.3, ty+0.3)
    via(net, "VIA4", tx, ty)
    addlen(net, "M5tap", 0.6)
    return tx, ty
def access(net, label_, pin):
    if PL[label_][0] == "BG119_DAC_PTAT":
        return ptat_access(net, label_, pin)
    return pin_access(net, label_, pin)

def v_m5(net, x, y0, y1, w=0.44):
    if abs(y1-y0) < 0.5: return
    lo, hi = min(y0, y1)-0.35, max(y0, y1)+0.35  # via enclosure at ends
    # Mission121: AUX MIM top plates are now M5 (cap zone y~684-789);
    # escapes crossing the AUX row drop to M3 over the cap zone
    # (M3 is free there: bottom plates moved to M4), M5 below/above.
    aux_x = any(PL[k][1]-3 < x < PL[k][1]+W["BG119_AUX"]+3
                for k in ("AUX_A", "AUX_B"))
    if aux_x and lo < y_top+79.0 and hi > y_top+199.0:
        # 134A: net-based transition (was absolute x/y in 121)
        ty = y_top + (86.6 if net in ("stA","stbA","stB","stbB","sch","schb")
                      else 81.6)
        dx = {"ibnA":0.15, "icp1B":-0.15, "stbA":-0.25, "stbB":0.25,
              "ibnB":-0.15}.get(net, 0.0)
        top_y = y_top + 203.4
        box(net, "M5", x-w/2, lo, x+w/2, ty+0.35)
        box(net, "M4", min(x, x+dx)-0.25, ty-0.35, max(x, x+dx)+0.25, ty+0.35)
        box(net, "M3", x+dx-0.25, ty-0.35, x+dx+0.25, ty+0.35)
        via(net, "VIA3", x+dx, ty); via(net, "VIA4", x, ty)
        box(net, "M3", x+dx-0.18, ty-0.35, x+dx+0.18, top_y+0.35)
        box(net, "M4", min(x, x+dx)-0.25, top_y-0.35, max(x, x+dx)+0.25, top_y+0.35)
        box(net, "M3", x+dx-0.25, top_y-0.35, x+dx+0.25, top_y+0.35)
        via(net, "VIA3", x+dx, top_y); via(net, "VIA4", x, top_y)
        box(net, "M5", x-w/2, top_y-0.35, x+w/2, hi)
        esc = top_y - ty
        addlen(net, "M5", abs(y1-y0)-esc); addlen(net, "M3esc", esc)
        return
    box(net, "M5", x-w/2, lo, x+w/2, hi); addlen(net, "M5", abs(y1-y0))
def h_m3(net, y, x0, x1, w=0.5):
    if abs(x1-x0) < 0.5: return
    box(net, "M3", min(x0,x1)-0.35, y-w/2, max(x0,x1)+0.35, y+w/2)
    addlen(net, "M3", abs(x1-x0))
def transition(net, x, y):
    """M5 vertical <-> M3 horizontal via M4 pad + via3 + via4."""
    box(net, "M4", x-0.35, y-0.35, x+0.35, y+0.35)
    via(net, "VIA3", x, y); via(net, "VIA4", x, y)
    box(net, "M5", x-0.22, y-0.32, x+0.22, y+0.32)

def route_net(net, accesses, y_h, w=0.5):
    """accesses: list of (x,y_via). M5 verticals to y_h, M3 horizontal."""
    xs = [a[0] for a in accesses]
    for x, yv in accesses:
        v_m5(net, x, yv, y_h); transition(net, x, y_h)
    h_m3(net, y_h, min(xs), max(xs), w=w)

# ---- channel track assignment ----
# channel2: 11 core<->aux nets/side, M3 tracks pitch 1.05 from y_ch2+2
CH2_NETS = ["nt1","nt2","pg","nb","vbc","gsin1","gsin2",
            "snd1","snd2","ssc1","ssc2"]
ch2_y = {n: y_ch2+1.8+i*0.72 for i, n in enumerate(CH2_NETS)}  # 136 pitch0.72
# power trunks (M4) in channels, above M3 tracks
PWR = {  # 136 trunk width 1.8 (134: 2.0), centres tightened
 "ch1": {"vdd": y_ch1+5.15, "vss": y_ch1+7.25},
 "ch2": {"vdd": y_ch2+10.65, "vss": y_ch2+12.75},
 "bot": {"vss": 3.9, "vdd": 6.0},
 "top": {"vss": TOTH-5.7, "vdd": TOTH-3.6},
}
for ch, nets in PWR.items():
    for net, y in nets.items():
        box(net, "M4", 3.0, y-0.9, TOTW-3.0, y+0.9)
        addlen(net, "M4trunk", TOTW-6.0)
# M5 power verticals: side margins + centre, connecting trunks
pwr_vx = {"vss": [2.6, TOTW/2-2.0, TOTW-2.6],
          "vdd": [4.3, TOTW/2+2.0, TOTW-4.3]}  # 134A w1.0 side / 1.2 centre
for net, xs in pwr_vx.items():
    for x in xs:
        # Mission121: centre verticals would cross NOTCH M5 cap plates
        # in the bottom row; run centre pair only from ch1 up, and a
        # west-gap pair (const|notch gap) for bot<->ch1.
        centre = abs(x-TOTW/2) < 10
        ylo = y_ch1 if centre else 3.0
        hw = 0.6 if centre else 0.5
        box(net, "M5", x-hw, ylo, x+hw, TOTH-3.0)
        addlen(net, "M5trunk", TOTH-3.0-ylo)
        for ch in PWR:
            if centre and ch == "bot": continue
            y = PWR[ch][net]
            box(net, "M4", x-hw, y-0.9, x+hw, y+0.9)
            for dy in (-0.45, 0.45): via(net, "VIA4", x, y+dy)
    gap_c = (PL["CONST_A"][1]+W["BG119_DAC_CONST"]+PL["NOTCH"][1])/2
    gx = gap_c-1.1 if net == "vss" else gap_c+1.1
    box(net, "M5", gx-0.5, 3.0, gx+0.5, y_ch1+CH1)
    addlen(net, "M5trunk", y_ch1+CH1-3.0)
    for ch in ("bot", "ch1"):
        y = PWR[ch][net]
        box(net, "M4", gx-0.5, y-0.9, gx+0.5, y+0.9)
        for dy in (-0.45, 0.45): via(net, "VIA4", gx, y+dy)

def power_tap(label_, pin, ch):
    x, yv = access(pin, label_, pin)
    y = PWR[ch][pin]
    v_m5(pin, x, yv, y, w=0.44)
    box(pin, "M4", x-0.45, y-0.9, x+0.45, y+0.9)
    via(pin, "VIA4", x, y)

# ---- per-side nets ----
for side in "AB":
    S = side
    # core<->aux (+ptat pg/vbc) in channel2
    for n in CH2_NETS:
        acc = [pin_access(f"{n}{S}", f"CORE_{S}", n),
               pin_access(f"{n}{S}", f"AUX_{S}", n)]
        if n in ("pg", "vbc"):
            acc.append(access(f"{n}{S}", f"PTAT_{S}", n))
        route_net(f"{n}{S}", acc, ch2_y[n], w=0.44)
    # vref: const+notch in ch1, core/aux/ptat verticals down to ch1
    acc = [pin_access(f"vref{S}", f"CONST_{S}", "vref"),
           pin_access(f"vref{S}", "NOTCH", f"vref{side.lower()}"),
           pin_access(f"vref{S}", f"CORE_{S}", "vref"),
           pin_access(f"vref{S}", f"AUX_{S}", "vref"),
           access(f"vref{S}", f"PTAT_{S}", "vref")]
    route_net(f"vref{S}", acc, y_ch1 + (2.4 if S == "A" else 3.5))
    # power taps
    for pin in ("vdd", "vss"):
        power_tap(f"CORE_{S}", pin, "ch2")
        power_tap(f"AUX_{S}", pin, "ch2")
        power_tap(f"CONST_{S}", pin, "ch1")
        power_tap(f"PTAT_{S}", pin, "top")
    # trim escapes: const south to bottom edge, ptat north to top edge
    for i in range(8):
        for pre in ("s", "sb"):
            net = f"{pre}{S}{i}"
            x, yv = pin_access(net, f"CONST_{S}", f"{pre}{i}")
            v_m5(net, x, yv, 1.0); label(net, x, 2.0)
    for i in range(6):
        for pre in ("t", "tb"):
            net = f"{pre}{S}{i}"
            x, yv = access(net, f"PTAT_{S}", f"{pre}{i}")
            v_m5(net, x, yv, TOTH-1.0); label(net, x, TOTH-2.0)
    # bias outputs + startup status north to top edge
    for pin in ("ibp", "ibn", "icp1", "icn2"):
        net = f"{pin}{S}"
        x, yv = pin_access(net, f"CORE_{S}", pin)
        v_m5(net, x, yv, TOTH-1.0); label(net, x, TOTH-2.0)
    for pin in ("st", "stb"):
        net = f"{pin}{S}"
        x, yv = pin_access(net, f"AUX_{S}", pin)
        v_m5(net, x, yv, TOTH-1.0); label(net, x, TOTH-2.0)

for pin in ("vdd", "vss"):
    power_tap("NOTCH", pin, "ch1")
label("vdd", 4.3, TOTH-4.0); label("vss", 2.6, TOTH-4.0)

# shared clocks ph1-3 (cores) + sch/schb (aux ch/chb): M3 in top margin
top_tracks = {"ph1":0,"ph2":1,"ph3":2,"sch":3,"schb":4}
for net, i in top_tracks.items():
    y_h = y_top + PH + 1.3 + i*0.68  # 136: above rotated PTAT top
    if net.startswith("ph"):
        acc = [pin_access(net, "CORE_A", net),
               pin_access(net, "CORE_B", net)]
    else:
        pin = "ch" if net == "sch" else "chb"
        acc = [pin_access(net, "AUX_A", pin),
               pin_access(net, "AUX_B", pin)]
    route_net(net, acc, y_h, w=0.4)
    # escape north, staggered x in free top-margin window
    ex = TOTW/2 - 21.0 + i*3.0
    v_m5(net, ex, y_h, TOTH-1.0); transition(net, ex, y_h)
    label(net, ex, TOTH-2.0)

# notch clocks + outputs south to bottom edge (140: bch/bchb rerouted)
for pin in ("cks1","cks2","cks3","cksb1","cksb2","cksb3","cksh","ckshb",
            "ckq1","ckq2","ckqb1","ckqb2","ckqh","ckqhb",
            "vout","vbuf","vnotch"):
    x, yv = pin_access(pin, "NOTCH", pin)
    v_m5(pin, x, yv, 1.0); label(pin, x, 2.0)
    if pin in ("ckqb1", "ckqb2"):  # north stub to antenna diode strap
        v_m5(pin, x, yv, y_ch1-5.3)
    if pin == "vout":
        VOUT_X, VOUT_YV = x, yv

# ---- Mission140B: bch/bchb reroute west, away from vout ----
# M5 north from pin stub to jog y, M4 pad+via3, M3 jog west (right-
# angle crossings under M5 escapes/shields), via stack, M5 south
# column in free corridor west of vnotch (no M5 cap plates x476-488).
BCH_ROUTE = {"bch": (312.0, 481.0), "bchb": (312.9, 484.2)}
for pin, (jy, cx) in BCH_ROUTE.items():
    x, yv = pin_access(pin, "NOTCH", pin)
    box(pin, "M5", x-0.22, yv-0.35, x+0.22, jy+0.35)
    box(pin, "M4", x-0.35, jy-0.35, x+0.35, jy+0.35)
    via(pin, "VIA3", x, jy); via(pin, "VIA4", x, jy)
    box(pin, "M3", cx-0.35, jy-0.22, x+0.35, jy+0.22)
    box(pin, "M4", cx-0.35, jy-0.35, cx+0.35, jy+0.35)
    via(pin, "VIA3", cx, jy); via(pin, "VIA4", cx, jy)
    box(pin, "M5", cx-0.22, 0.65, cx+0.22, jy+0.35)
    label(pin, cx, 2.0)
    addlen(pin, "M3jogW", x-cx); addlen(pin, "M5southW", jy-1.0)

# ---- Mission140B: strong VSS shielding ----
# (x, width, y0, y1, tie trunk ys) M5 shield lines, multiple via ties
SHIELDS = [
    (482.6, 0.6, 1.0, PWR["ch1"]["vss"]+0.8, ["bot", "ch1"]),   # bch|bchb
    (485.8, 0.6, 1.0, PWR["ch1"]["vss"]+0.8, ["bot", "ch1"]),   # bchb|vnotch
    (487.4, 0.6, 1.0, PWR["ch1"]["vss"]+0.8, ["bot", "ch1"]),   # 2nd shield
    (498.19, 0.44, 1.0, PWR["ch1"]["vss"]+0.8, ["bot", "ch1"]), # vout west
    (500.03, 0.44, 1.0, 301.4, ["bot"]),                    # vout east
    (516.2, 0.6, 1.0, PWR["ch1"]["vss"]+0.8, ["bot", "ch1"]),   # bundle east
    (428.7, 0.6, 318.0, 588.0, ["ch1", "ch2"]),             # Cout stub W
    (432.3, 0.6, 318.0, 588.0, ["ch1", "ch2"]),             # Cout stub E
]
for sx, sw, sy0, sy1, ties in SHIELDS:
    box("vss", "M5", sx-sw/2, sy0, sx+sw/2, sy1)
    addlen("vss", "M5shield140", sy1-sy0)
    for ch in ties:
        ty = PWR[ch]["vss"]
        for dy in (-0.45, 0.45):
            via("vss", "VIA4", sx, ty+dy)
# north tie strap for Cout-stub shields -> centre vss vertical
box("vss", "M4", 428.35, 587.2, TOTW/2-1.65, 587.8)
for sx in (428.7, 432.3, TOTW/2-2.0):
    via("vss", "VIA4", sx, 587.5)

# ---- Mission140B: explicit Cout ~2pF MIM vout-vss, top-centre gap ----
COUT = dict(x=424.5, y=590.0, w=12.0, h=84.67)  # 1016um2 x2fF = 2.03pF
cx0, cy0, cw, chh = COUT["x"], COUT["y"], COUT["w"], COUT["h"]
box("vss", "M4", cx0-0.6, cy0-0.6, cx0+cw+0.6, cy0+chh+0.6)   # bottom
box("vss", "CAPMK", cx0-0.6, cy0-0.6, cx0+cw+0.6, cy0+chh+0.6)
box("vout", "FUSE", cx0, cy0, cx0+cw, cy0+chh)
box("vout", "M5", cx0, cy0, cx0+cw, cy0+chh)                  # top plate
box("vout", "MIMLMK", cx0, cy0, cx0+cw, cy0+0.1)
_vx = cx0+1.0
while _vx < cx0+cw-0.5:
    _vy = cy0+1.0
    while _vy < cy0+chh-0.5:
        via("vout", "VIA4", _vx, _vy); _vy += 2.5
    _vx += 2.5
# bottom-plate ties x3: M4 tabs east under centre vss M5 vertical + via4
for ty in (cy0+10.0, cy0+chh/2, cy0+chh-10.0):
    box("vss", "M4", cx0+cw-1.0, ty-0.6, TOTW/2-1.8, ty+0.6)
    via("vss", "VIA4", TOTW/2-2.0, ty)
# top-plate connection: shielded M5 stub south + M4 jog in ch1 to vout
STUB_X = cx0+cw/2  # 430.5
box("vout", "M5", STUB_X-0.3, 317.55, STUB_X+0.3, cy0+1.0)
addlen("vout", "M5cout_stub", cy0-317.9)
box("vout", "M4", STUB_X, 317.68, VOUT_X, 318.12)
box("vout", "M4", STUB_X-0.35, 317.55, STUB_X+0.35, 318.25)
box("vout", "M4", VOUT_X-0.35, 317.55, VOUT_X+0.35, 318.25)
via("vout", "VIA4", STUB_X, 317.9); via("vout", "VIA4", VOUT_X, 317.9)
box("vout", "M5", VOUT_X-0.22, VOUT_YV-0.35, VOUT_X+0.22, 318.25)
addlen("vout", "M4cout_jog", VOUT_X-STUB_X)

# antenna diodes ckqb1/ckqb2 (ANT.16 in first DRC: ratio 583, gate
# 1.25um2; ckq1/ckq2 already have diodes inside notchbuf)
ANT = {}
for k, pin in enumerate(("ckqb1", "ckqb2")):
    x, _ = pin_xy("NOTCH", pin)[0], None
    dx, dy, sy = x+10.0+k*8.0, y_ch1-11.3, y_ch1-8.3+k*2.5  # 134A relative
    ANT[pin] = (dx, dy)
    box(pin, "COMP", dx, dy, dx+2, dy+2)
    box(pin, "NPLUS", dx-0.4, dy-0.4, dx+2.8, dy+2.8)
    # NPLUS layer not in L dict routing set: add via COMP-adjacent box
    box(pin, "DIODEMK", dx, dy, dx+2, dy+2)
    box(pin, "CONT", dx+0.89, dy+0.89, dx+1.11, dy+1.11)
    box(pin, "M1", dx+0.5, dy+0.5, dx+1.5, dy+1.5)
    via(pin, "VIA1", dx+1, dy+1)
    box(pin, "M2", dx+0.6, dy+0.6, dx+1.4, sy+0.4)
    via(pin, "VIA2", dx+1, sy)
    box(pin, "M3", x-0.35, sy-0.25, dx+1.4, sy+0.25)
    via(pin, "VIA3", x, sy)
    box(pin, "M4", x-0.35, sy-0.35, x+0.35, sy+0.35)
    via(pin, "VIA4", x, sy)
    addlen(pin, "ANTdiode", dx+1-x)
_ax = pin_xy("NOTCH", "ckqb1")[0]  # 134A antenna ptap relative to pin
box("vss", "LVPWELL", _ax+7.4, y_ch1-12.3, _ax+31.4, y_ch1-3.3)
box("vss", "COMP", _ax+8.4, y_ch1-4.8, _ax+28.4, y_ch1-3.6)
box("vss", "PPLUS", _ax+8.0, y_ch1-5.2, _ax+28.8, y_ch1-3.2)
box("vss", "M1", _ax+8.4, y_ch1-4.8, _ax+28.4, y_ch1-3.6)
for _dx in range(11, 28, 4):
    box("vss", "CONT", _ax+_dx+0.29, y_ch1-4.3, _ax+_dx+0.51, y_ch1-4.08)
for lay in ("M2", "M3", "M4"):
    box("vss", lay, _ax+23.8, y_ch1-4.8, _ax+25.0, y_ch1-3.6)
via("vss", "VIA1", _ax+24.4, y_ch1-4.2); via("vss", "VIA2", _ax+24.4, y_ch1-4.2)
via("vss", "VIA3", _ax+24.4, y_ch1-4.2); via("vss", "VIA4", _ax+24.4, y_ch1-4.2)
v_m5("vss", _ax+24.4, y_ch1-4.2, PWR["ch1"]["vss"], w=1.2)
box("vss", "M4", _ax+23.8, PWR["ch1"]["vss"]-0.9, _ax+25.0, PWR["ch1"]["vss"]+0.9)
via("vss", "VIA4", _ax+24.4, PWR["ch1"]["vss"])

# ---- perimeter p+ guard ring tied vss + centre ptap strips ----
def guard_seg(x0, y0, x1, y1):
    box("vss", "COMP", x0, y0, x1, y1)
    box("vss", "PPLUS", x0-0.4, y0-0.4, x1+0.4, y1+0.4)
    box("vss", "M1", x0, y0, x1, y1)
    horiz = (x1-x0) > (y1-y0)
    t = (x0+3 if horiz else y0+3)
    end = (x1-1 if horiz else y1-1)
    while t < end:
        cx, cy = (t, (y0+y1)/2) if horiz else ((x0+x1)/2, t)
        box("vss", "CONT", cx-0.11, cy-0.11, cx+0.11, cy+0.11)
        t += 6.0
guard_seg(1.2, 1.2, TOTW-1.2, 2.4); guard_seg(1.2, TOTH-2.4, TOTW-1.2, TOTH-1.2)
guard_seg(1.2, 1.2, 2.4, TOTH-1.2); guard_seg(TOTW-2.4, 1.2, TOTW-1.2, TOTH-1.2)
# centre A/B separation ptap strips in gaps (not over blocks)
for (ya, yb) in [(y_ch1, y_core), (y_core, y_ch2),
                  (y_ch2, y_top), (y_top, y_top+PH)]:
    if yb-ya > 4:
        guard_seg(TOTW/2-0.4, ya+1.0, TOTW/2+0.4, yb-1.0)  # 134A narrow
# guard via stacks to vss trunks/verticals
def guard_tie(x, y, target_y=None):
    for lay in ("M2", "M3", "M4"):
        box("vss", lay, x-0.6, y-0.6, x+0.6, y+0.6)
    via("vss", "VIA1", x, y); via("vss", "VIA2", x, y)
    via("vss", "VIA3", x, y); via("vss", "VIA4", x, y)
    box("vss", "M5", x-0.6, y-0.6, x+0.6, y+0.6)
    if target_y is not None and abs(y-target_y) > 0.6:
        box("vss", "M5", x-0.6, min(y, target_y)-0.35, x+0.6,
            max(y, target_y)+0.35)
        box("vss", "M4", x-0.6, target_y-0.9, x+0.6, target_y+0.9)
        via("vss", "VIA4", x, target_y)
for x in (60, 200, TOTW-200, TOTW-60):
    guard_tie(x, 1.8, PWR["bot"]["vss"])
    guard_tie(x, TOTH-1.8, PWR["top"]["vss"])
guard_tie(TOTW/2, PWR["ch1"]["vss"], PWR["ch1"]["vss"])
guard_tie(TOTW/2, PWR["ch2"]["vss"], PWR["ch2"]["vss"])

# ---- self-check: same-layer different-net overlap / spacing ----
viol = []
by_layer = {}
for s in shapes: by_layer.setdefault(s[1], []).append(s)
for lay, ss in by_layer.items():
    if lay in ("COMP", "PPLUS", "CONT"): continue
    ss = sorted(ss, key=lambda s: s[2])
    for i, a in enumerate(ss):
        for b in ss[i+1:]:
            if b[2] > a[4]+0.45: break
            if a[0] == b[0]: continue
            dx = max(b[2]-a[4], a[2]-b[4]); dy = max(b[3]-a[5], a[3]-b[5])
            if dx < 0 and dy < 0:
                viol.append((lay, a[0], b[0], "OVERLAP",
                             [round(v,1) for v in a[2:]], [round(v,1) for v in b[2:]]))
            elif (dx*dx+dy*dy)**0.5 < (0.46 if lay == "M5" else 0.28):
                viol.append((lay, a[0], b[0], f"space {(dx*dx+dy*dy)**0.5:.2f}",
                             [round(v,1) for v in a[2:]], [round(v,1) for v in b[2:]]))
print(f"self-check routing violations: {len(viol)}")
for v in viol[:40]: print(" ", v)

ly.write(str(M/"bg140_x2.gds"))

# ---- combined augmented netlist ----
ports = {}
for name, path in AUG.items():
    txt = path.read_text()
    m = re.search(r"\.subckt\s+(\S+)\s+([^\n]*(?:\n\+[^\n]*)*)", txt, re.I)
    ports[name] = m.group(2).replace("\n+", " ").split()

def inst_map(label_):
    name = PL[label_][0]; side = label_[-1]
    mp = {}
    for p in ports[name]:
        pl = p.lower()
        if pl in ("vdd", "vss"): mp[p] = pl
        elif label_ == "NOTCH": mp[p] = p if pl.startswith("vref") else pl
        elif name == "BG115_CORE" and pl in (
                "pg","vbc","nb","nt1","nt2","vref","gsin1","gsin2",
                "snd1","snd2","ssc1","ssc2","ibp","ibn","icp1","icn2"):
            mp[p] = f"{pl}{side}"
        elif name == "BG115_CORE" and pl in ("ph1","ph2","ph3"):
            mp[p] = pl
        elif name == "BG119_AUX" and pl in (
                "vref","nt1","nt2","pg","nb","vbc","gsin1","gsin2",
                "snd1","snd2","ssc1","ssc2","st","stb"):
            mp[p] = f"{pl}{side}"
        elif name == "BG119_AUX" and pl == "ch": mp[p] = "sch"
        elif name == "BG119_AUX" and pl == "chb": mp[p] = "schb"
        elif name == "BG119_DAC_CONST" and (pl == "vref" or
                re.fullmatch(r"sb?\d", pl)):
            mp[p] = f"{pl}{side}" if pl != "vref" else f"vref{side}"
            if re.fullmatch(r"sb?\d", pl):
                mp[p] = f"{pl[:-1]}{side}{pl[-1]}"
        elif name == "BG119_DAC_PTAT" and (pl in ("vref","pg","vbc") or
                re.fullmatch(r"tb?\d", pl)):
            if re.fullmatch(r"tb?\d", pl):
                mp[p] = f"{pl[:-1]}{side}{pl[-1]}"
            else:
                mp[p] = f"{pl}{side}"
        else:
            mp[p] = f"{label_.lower()}_{pl}"
    return mp

top_ports = (["vdd","vss"] +
    [f"{p}{s}" for s in "AB" for p in ("ibp","ibn","icp1","icn2","st","stb")] +
    ["ph1","ph2","ph3","sch","schb"] +
    [f"{pre}{s}{i}" for s in "AB" for pre in ("s","sb") for i in range(8)] +
    [f"{pre}{s}{i}" for s in "AB" for pre in ("t","tb") for i in range(6)] +
    ["cks1","cks2","cks3","cksb1","cksb2","cksb3","cksh","ckshb",
     "bch","bchb","ckq1","ckq2","ckqb1","ckqb2","ckqh","ckqhb",
     "vout","vbuf","vnotch"])
out = ["* Mission140B BG x2 shield fix augmented as-laid netlist (from M136)",
       "* hierarchy: block augmented subckts verbatim + top instances",
       "* DAC gp/vr internal (const DAC servo), not top ports",
       ".subckt BG140_X2 " + " ".join(top_ports)]
for label_ in PL:
    name = PL[label_][0]; mp = inst_map(label_)
    out.append(f"X{label_} " + " ".join(mp[p] for p in ports[name]) +
               f" {name}")
out.append("Dant_ckqb1 vss ckqb1 diode_nd2ps_03v3 AREA=4p PJ=8u")
out.append("Dant_ckqb2 vss ckqb2 diode_nd2ps_03v3 AREA=4p PJ=8u")
out.append("Ccout140 vout vss cap_mim_2f0fF l=84.67u w=12u")
out.append(".ends BG140_X2")
for name, path in AUG.items():
    out.append(f"* ---- {name} ----")
    out.append(path.read_text().strip())
(M/"bg140_x2_augmented.spice").write_text("\n".join(out)+"\n")

bb = top.bbox()
info = dict(
  cell="BG140_X2", stack="variant D 5LM mim-B 11K (M5=81 VIA4=41)",
  bbox_um=[bb.left/1000, bb.bottom/1000, bb.right/1000, bb.top/1000],
  width_um=round(bb.width()/1000, 2), height_um=round(bb.height()/1000, 2),
  area_um2=round(bb.width()/1000*bb.height()/1000),
  aspect_ratio=round(bb.width()/bb.height(), 3),
  placement={k: dict(cell=v[0], x=round(v[1],2), y=round(v[2],2),
                     mirrored=v[3],
                     rotated90=(v[0]=="BG119_DAC_PTAT"),
                     w_um=round(PW if v[0]=="BG119_DAC_PTAT" else W[v[0]],2),
                     h_um=round(PH if v[0]=="BG119_DAC_PTAT" else H[v[0]],2))
             for k, v in PL.items()},
  block_sum_um2=round(sum(W[v[0]]*H[v[0]] for v in PL.values())),
  channels=dict(ch1_um=CH1, ch2_um=CH2, gap_um=GAP),
  top_ports=top_ports,
  net_lengths_um={k: {l: round(v,1) for l, v in d.items()}
                  for k, d in sorted(netlen.items())},
  selfcheck_violations=[list(map(str, v)) for v in viol],
)
info["mission140"] = dict(
  bch_route={k: dict(jog_y=v[0], south_col_x=v[1]) for k, v in BCH_ROUTE.items()},
  vout_x=VOUT_X, shields=[dict(x=a, w=b, y0=c, y1=round(d,2), ties=e)
                          for a, b, c, d, e in SHIELDS],
  cout=dict(plate_um=[COUT["w"], COUT["h"]], x=COUT["x"], y=COUT["y"],
            area_um2=round(COUT["w"]*COUT["h"],1),
            cap_pF_est=round(COUT["w"]*COUT["h"]*2/1000,3),
            stub_x=STUB_X),
  area_vs_136_um2=info["area_um2"]-713763)
info["fill_pct"] = round(100*info["block_sum_um2"]/info["area_um2"], 1)
(M/"info140_bg.json").write_text(json.dumps(info, indent=1))
print(json.dumps({k: info[k] for k in
      ("bbox_um","width_um","height_um","area_um2","aspect_ratio",
       "block_sum_um2","fill_pct")}, indent=1))
print("nets routed:", len(netlen), "top ports:", len(top_ports))
