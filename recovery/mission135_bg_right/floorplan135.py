#!/usr/bin/env python3
"""Mission135: evaluate owner floorplan idea vs Mission134.

Owner idea (2026-12-29): move BG to the right, remaining right-side
blocks (LDO/CLK/POR/BIAS) to the middle, so LDO sits near the AFE
(channels west) which consumes the most power.

Placement + routing-length accounting from REAL Mission134 drawn
block bboxes [M]. NOT routed assembly GDS: no assembly DRC/LVS/PEX
claim. Pin positions inside blocks are not exported, so routing
lengths are Manhattan centre/edge estimates [E]. IR-drop numbers use
a labelled illustrative sheet resistance, not a PDK extraction.

Options:
 A134       current: channels | BG | LDO/CLK/POR/BIAS (east stack)
 B135       owner literal swap: channels | east-stack(middle) | BG
 B135_ISO   B135 + spend core-width slack on 35um guard channels
            either side of the middle stack, CLK west-aligned so its
            shield void faces BG, +12um VREF channel between CLK
            and POR/BIAS rows
 C135_CLKE  B135 but CLK as vertical strip east of BG (far-east rule)
 D135_CLKN  B135 but CLK rotated on top of BG (north strip)
"""
import json, itertools, pathlib
HERE = pathlib.Path(__file__).parent
GAP_CH, CORE_W = 8.0, 2540.0
# name, w, h [M] Mission134 drawn bbox
B = {"BG_X2": (1004.9, 796.5), "PGA": (297.5, 340.5),
     "INT1": (201.1, 169.8), "INT2": (145.1, 180.9),
     "COMP": (175.6, 187.3), "LDO": (556.1, 448.4),
     "POR": (225.1, 141.8), "BIAS": (104.9, 143.0),
     "CLK": (92.5, 392.9)}
DRAWN = (1004.9*796.5 + 3*(297.5*340.5 + 201.1*169.8 + 145.1*180.9
         + 175.6*187.3) + 556.1*448.4 + 225.1*141.8 + 104.9*143.0
         + 92.5*392.9)

def channels(P):
    pw, ph = B["PGA"]; i1w, i1h = B["INT1"]
    i2w, i2h = B["INT2"]; cw, ch = B["COMP"]
    mw = i2w + GAP_CH + cw
    mh = ph + GAP_CH + i1h + GAP_CH + max(i2h, ch)
    for i, n in enumerate(["V", "I", "N"]):
        cx = i * (mw + GAP_CH)
        P.append((f"PGA_{n}", cx + (mw-pw)/2, 0, pw, ph))
        y1 = ph + GAP_CH
        P.append((f"INT1_{n}", cx + (mw-i1w)/2, y1, i1w, i1h))
        y2 = y1 + i1h + GAP_CH
        P.append((f"INT2_{n}", cx, y2, i2w, i2h))
        P.append((f"COMP_{n}", cx + i2w + GAP_CH, y2, cw, ch))
    return 3*mw + 2*GAP_CH, mh

def stack(P, x, clk_align="east", vref_gap=0.0, with_clk=True, por_east=False):
    """LDO(rot) bottom, CLK(rot) mid, POR|BIAS top. Returns w,h."""
    lw, lh = B["LDO"][1], B["LDO"][0]
    P.append(("LDO", x, 0, lw, lh))
    y = lh + GAP_CH
    if with_clk:
        kw, kh = B["CLK"][1], B["CLK"][0]
        kx = x + lw - kw if clk_align == "east" else x
        P.append(("CLK", kx, y, kw, kh))
        y += kh + GAP_CH + vref_gap
    pw, ph = B["POR"]; bw, bh = B["BIAS"]
    rh = max(ph, bh)
    if por_east:  # B135_ISO: BIAS west (near channels), POR east (near BG)
        P.append(("BIAS", x, y + rh - bh, bw, bh))
        P.append(("POR", x + lw - pw, y + rh - ph, pw, ph))
    else:
        P.append(("POR", x, y + rh - ph, pw, ph))
        P.append(("BIAS", x + pw + GAP_CH, y + rh - bh, bw, bh))
    return lw, y + rh

def build(option):
    P = []
    chw, chh = channels(P)
    bgw, bgh = B["BG_X2"]
    if option == "A134":
        bgx = chw + 10
        P.append(("BG_X2", bgx, 0, bgw, bgh))
        sw, sh = stack(P, bgx + bgw + 10, clk_align="east")
        W = bgx + bgw + 10 + sw; H = max(chh + 94.0, bgh + 11.1, sh)
    elif option in ("B135", "B135_ISO"):
        gap = 10.0 if option == "B135" else 35.0
        vgap = 0.0 if option == "B135" else 12.0
        align = "east" if option == "B135" else "west"
        sw, sh = stack(P, chw + gap, clk_align=align, vref_gap=vgap, por_east=(option=="B135_ISO"))
        bgx = chw + gap + sw + gap
        P.append(("BG_X2", bgx, 0, bgw, bgh))
        W = bgx + bgw; H = max(chh + 94.0, bgh + 11.1, sh)
    elif option == "C135_CLKE":
        sw, sh = stack(P, chw + 10, with_clk=False)
        bgx = chw + 10 + sw + 10
        P.append(("BG_X2", bgx, 0, bgw, bgh))
        kw, kh = B["CLK"]  # vertical strip east of BG
        P.append(("CLK", bgx + bgw + 10, 0, kw, kh))
        W = bgx + bgw + 10 + kw; H = max(chh + 94.0, bgh + 11.1, sh)
    elif option == "D135_CLKN":
        sw, sh = stack(P, chw + 10, with_clk=False)
        bgx = chw + 10 + sw + 10
        P.append(("BG_X2", bgx, 0, bgw, bgh))
        kw, kh = B["CLK"][1], B["CLK"][0]
        P.append(("CLK", bgx, bgh + GAP_CH, kw, kh))
        W = bgx + bgw; H = max(chh + 94.0, sh, bgh + GAP_CH + kh)
    else:
        raise ValueError(option)
    # overlaps
    ov = []
    for a, b in itertools.combinations(P, 2):
        if (a[1] < b[1]+b[3]-0.01 and b[1] < a[1]+a[3]-0.01
                and a[2] < b[2]+b[4]-0.01 and b[2] < a[2]+a[4]-0.01):
            ov.append([a[0], b[0]])
    d = {p[0]: p for p in P}
    def ctr(n): p = d[n]; return (p[1]+p[3]/2, p[2]+p[4]/2)
    def manh(a, b):
        x1, y1 = ctr(a); x2, y2 = ctr(b)
        return round(abs(x1-x2) + abs(y1-y2))
    def edge_gap(a, b):
        pa, pb = d[a], d[b]
        dx = max(pb[1]-(pa[1]+pa[3]), pa[1]-(pb[1]+pb[3]), 0)
        dy = max(pb[2]-(pa[2]+pa[4]), pa[2]-(pb[2]+pb[4]), 0)
        return round((dx*dx + dy*dy) ** 0.5, 1)
    routes = {
        "LDO_to_PGA_V_far": manh("LDO", "PGA_V"),
        "LDO_to_PGA_I": manh("LDO", "PGA_I"),
        "LDO_to_PGA_N_near": manh("LDO", "PGA_N"),
        "LDO_to_COMP_V_far": manh("LDO", "COMP_V"),
        "VREF_BG_to_COMP_V_far": manh("BG_X2", "COMP_V"),
        "VREF_BG_to_COMP_N_near": manh("BG_X2", "COMP_N"),
        "VREF_BG_to_LDO": manh("BG_X2", "LDO"),
        "VREF_BG_to_POR": manh("BG_X2", "POR"),
        "CLK_to_PGA_V_far": manh("CLK", "PGA_V"),
        "CLK_to_BG": manh("CLK", "BG_X2"),
        "BIAS_to_PGA_V_far": manh("BIAS", "PGA_V"),
        "BIAS_to_BG": manh("BIAS", "BG_X2"),
    }
    gaps = {f"{a}-{b}": edge_gap(a, b) for a, b in
            [("LDO", "PGA_N"), ("LDO", "BG_X2"), ("LDO", "COMP_N"),
             ("CLK", "BG_X2"), ("CLK", "COMP_N"), ("BG_X2", "COMP_N")]}
    env = W * H
    return dict(option=option,
                placements=[dict(name=n, x=round(x,1), y=round(y,1),
                                 w=w, h=h) for n, x, y, w, h in P],
                envelope_um=[round(W,1), round(H,1)],
                envelope_um2=round(env), drawn_um2=round(DRAWN),
                fill_pct=round(100*DRAWN/env, 1),
                fits_core_width=bool(W <= CORE_W),
                core_slack_um=round(CORE_W - W, 1),
                north_um2=round(CORE_W * (CORE_W - H)),
                overlaps=ov, routes_um_E=routes, edge_gaps_um=gaps)

opts = ["A134", "B135", "B135_ISO", "C135_CLKE", "D135_CLKN"]
res = {o: build(o) for o in opts}
for o in opts:
    r = res[o]
    assert not r["overlaps"], (o, r["overlaps"])
    print(o, r["envelope_um"], f'{r["envelope_um2"]/1e6:.3f}mm2',
          "fill", r["fill_pct"], "core_slack", r["core_slack_um"],
          "LDO->PGA far/near", r["routes_um_E"]["LDO_to_PGA_V_far"],
          r["routes_um_E"]["LDO_to_PGA_N_near"],
          "VREF->COMP far", r["routes_um_E"]["VREF_BG_to_COMP_V_far"],
          "CLK->PGA far", r["routes_um_E"]["CLK_to_PGA_V_far"])

# --- power / IR illustrative [E] ---
# LDO dissipation: (3.3-2.493)*Iload + 3.3*Iq, Iq 0.58mA (M097/098)
for iload in (1.5, 5.0):
    print(f"LDO dissipation Iload={iload}mA:",
          round((3.3-2.493)*iload + 3.3*0.58, 2), "mW")
# trunk R = Rsheet*L/W, Rsheet 0.05 ohm/sq ILLUSTRATIVE top metal [E]
for o in ("A134", "B135"):
    L = res[o]["routes_um_E"]["LDO_to_PGA_V_far"]
    for wdt in (10, 20, 40):
        R = 0.05 * L / wdt
        print(o, f"far-PGA trunk L={L}um W={wdt}um R={R:.2f}ohm",
              f"drop@1.5mA={1.5*R:.1f}mV @5mA={5*R:.1f}mV")

with open(HERE / "floorplan135.json", "w") as f:
    json.dump(res, f, indent=1)

# --- drawings: outlines only, no fills (owner rule) ---
from PIL import Image, ImageDraw, ImageFont
def draw(r, title, fname):
    W_um, H_um = r["envelope_um"]; S = 0.62
    W, H = int(W_um*S)+40, int(H_um*S)+100
    img = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
        small = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except Exception:
        font = small = ImageFont.load_default()
    colors = {"BG": "#b00020", "PGA": "#1565c0", "INT": "#2e7d32",
              "COMP": "#6a1b9a", "LDO": "#e65100", "POR": "#00838f",
              "BIAS": "#00838f", "CLK": "#4e342e"}
    def col(n):
        for k, v in colors.items():
            if n.startswith(k): return v
        return "#333"
    for p in r["placements"]:
        x0, x1 = 20+p["x"]*S, 20+(p["x"]+p["w"])*S
        y1, y0 = 50+(H_um-p["y"])*S, 50+(H_um-p["y"]-p["h"])*S
        d.rectangle([x0, y0, x1, y1], outline=col(p["name"]), width=3)
        d.text(((x0+x1)/2, (y0+y1)/2-8), p["name"],
               fill=col(p["name"]), font=font, anchor="ma")
        d.text(((x0+x1)/2, (y0+y1)/2+10), f'{p["w"]:.0f}x{p["h"]:.0f}',
               fill="#333", font=small, anchor="ma")
    d.text((20, 12), title, fill="#000", font=font)
    d.text((20, H-32), "SOUTH pads  NORTH digital  outlines only, "
           "no fills", fill="#000", font=small)
    img.save(HERE / fname); print("PNG", fname, img.size)
    return img

b = res["B135_ISO"]
img = draw(b, f"M135 B135_ISO channels|LDO-CLK-POR/BIAS|BG-right "
           f"{b['envelope_um'][0]:.0f}x{b['envelope_um'][1]:.0f}um = "
           f"{b['envelope_um2']/1e6:.3f}mm2 fill {b['fill_pct']}%",
           "analog135_biso_nofill.png")
img.save(pathlib.Path.home() / "workspace/analog135_biso_nofill.png")
a = res["A134"]
draw(a, f"M135 A134 current channels|BG|LDO-stack "
        f"{a['envelope_um'][0]:.0f}x{a['envelope_um'][1]:.0f}um = "
        f"{a['envelope_um2']/1e6:.3f}mm2 fill {a['fill_pct']}%",
     "analog135_a134_nofill.png")
print("DONE overlaps 0 all options")
