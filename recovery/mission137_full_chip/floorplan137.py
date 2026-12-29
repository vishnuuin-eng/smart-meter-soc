#!/usr/bin/env python3
"""Mission137 full-chip floorplan fit: analog + digital + SRAM + pads.

Placement accounting from real drawn analog bboxes (M134/M136),
real SRAM LEF size, real pad plan/LEF. NOT routed assembly GDS,
no DRC/LVS/PEX/DRT claim. Logic cell area is [U] from PNR_RESULTS
(~1.037 mm2 incl droop; synth 0.992; placed-cell 1.191 in one run)
so density is reported as a sensitivity band, never a single PASS.
Coordinates: core-local um, origin at core SW [380,380] die coords.
Die 3300x3300, core 2540x2540 unless die table says otherwise.
"""
import json, pathlib
HERE = pathlib.Path(__file__).parent
CORE = 2540.0
# analog drawn bboxes [M]
BG = (881.1, 810.0)          # M136
LDO = (322.1, 377.7)         # M136 (placed rotated: 377.7 x 322.1)
PGA = (297.5, 340.5); INT1 = (201.1, 169.8)
INT2 = (145.1, 180.9); COMP = (175.6, 187.3)   # M134
POR = (225.1, 141.8); BIAS = (104.9, 143.0); CLK = (92.5, 392.9)  # M134
SRAM = (301.3, 515.81)       # LEF gf180mcu_ocd_ip_sram__sram1024x8m8wm1
EFUSE = (464.46, 365.825)    # 128x8 macro bbox [E reserve, M075]
LOGIC = {"synth_0.992": 992_000, "base_1.037": 1_037_000, "placed_1.191": 1_191_000}
DRAWN_ANALOG = 1_502_446     # M136 measured sum

def rect(name, x, y, w, h, kind):
    return dict(name=name, x=round(x,2), y=round(y,2), w=round(w,2), h=round(h,2),
                area_um2=round(w*h), kind=kind)

def channels(P):
    mw = INT2[0] + 8 + COMP[0]           # 328.7
    mh = PGA[1] + 8 + INT1[1] + 8 + max(INT2[1], COMP[1])  # 713.6
    for i, n in enumerate("VIN"):
        cx = i * (mw + 8)
        P.append(rect(f"PGA_{n}", cx+(mw-PGA[0])/2, 0, *PGA, "analog"))
        P.append(rect(f"INT1_{n}", cx+(mw-INT1[0])/2, PGA[1]+8, *INT1, "analog"))
        y2 = PGA[1]+8+INT1[1]+8
        P.append(rect(f"INT2_{n}", cx, y2, *INT2, "analog"))
        P.append(rect(f"COMP_{n}", cx+INT2[0]+8, y2, *COMP, "analog"))
    return 3*mw + 16, mh                  # 1002.1 x 713.6

def stack(P, x):
    """LDO(rot) south, CLK(rot), 20um VREF channel, BIAS west|POR east.
    Returns (w,h_top_of_por_row)."""
    P.append(rect("LDO", x, 0, LDO[1], LDO[0], "analog"))
    y = LDO[0] + 8
    P.append(rect("CLK", x, y, CLK[1], CLK[0], "analog"))   # west-aligned
    y += CLK[0] + 20                                        # VREF channel
    P.append(rect("BIAS", x, y, *BIAS, "analog"))
    P.append(rect("POR", x+CLK[1]-POR[0], y, *POR, "analog"))
    return CLK[1], y + max(BIAS[1], POR[1])                 # 392.9 x 585.6

def analog(option):
    P = []; chw, chh = channels(P)
    if option == "B137_BG_RIGHT":       # owner M135 direction, M136 sizes
        sx = chw + 35; sw, sh = stack(P, sx)
        bgx = sx + sw + 35
        P.append(rect("BG_X2", bgx, 0, *BG, "analog"))
        env = (bgx + BG[0], BG[1])
    else:                               # A137 BG centre, LDO east
        bgx = chw + 10
        P.append(rect("BG_X2", bgx, 0, *BG, "analog"))
        sx = bgx + BG[0] + 10; sw, sh = stack(P, sx)
        env = (sx + sw, BG[1])
    return P, env, chw, chh

def sram_s2(P, y0=850.0):
    """6 cols x 2 rows, all orientation N (proven), pins south edge.
    40um interface channel below south row, 40um pin channel between rows."""
    names = [f"IMEM_B0_L{i}" for i in range(4)] + ["DMEM_L0", "DMEM_L1",
             ] + [f"IMEM_B1_L{i}" for i in range(4)] + ["DMEM_L2", "DMEM_L3"]
    for i, nm in enumerate(names):
        r, c = divmod(i, 6)
        P.append(rect(nm, c*(SRAM[0]+12), y0 + r*(SRAM[1]+40), *SRAM, "sram"))
    return 6*SRAM[0]+5*12, y0 + 2*SRAM[1] + 40   # width, top

def overlaps(P):
    out = []
    for i, a in enumerate(P):
        for b in P[i+1:]:
            if (a["x"] < b["x"]+b["w"]-1e-6 and b["x"] < a["x"]+a["w"]-1e-6
                    and a["y"] < b["y"]+b["h"]-1e-6 and b["y"] < a["y"]+a["h"]-1e-6):
                out.append([a["name"], b["name"]])
    return out

def build(option):
    P, env, chw, chh = analog(option)
    sw, stop = sram_s2(P)
    # eFuse/OTP reserve in north logic region, NE of SRAM
    P.append(rect("EFUSE_OTP_RESERVE", 1400, 2150, *EFUSE, "reserve"))
    # logic regions (rectangles, not placed cells)
    logic = [rect("LOGIC_EAST", sw+20, 850, CORE-(sw+20), CORE-850, "logic_region"),
             rect("LOGIC_NORTH", 0, stop+20, sw+20, CORE-(stop+20), "logic_region")]
    spill = [rect("SPILL_EAST_STRIP", env[0]+20, 0, CORE-(env[0]+20), 810, "spill_conditional"),
             rect("SPILL_ABOVE_STACK", chw+35 if option.startswith("B") else env[0]-392.9,
                  585.6, 392.9, 810-585.6, "spill_conditional")]
    allr = P + logic
    ov = overlaps([r for r in allr if r["kind"] != "logic_region"])
    # logic regions must not overlap sram/efuse/analog envelope top
    for L in logic:
        for r in P:
            if r["kind"] == "sram" and overlaps([L, r]):  # eFuse reserve sits inside logic region, subtracted below
                ov.append([L["name"], r["name"]])
    logic_free = sum(L["area_um2"] for L in logic) - round(EFUSE[0]*EFUSE[1])
    spill_area = sum(s["area_um2"] for s in spill)
    dens = {k: {"logic_region_only_pct": round(100*v/logic_free, 1),
                "with_conditional_spill_pct": round(100*v/(logic_free+spill_area), 1)}
            for k, v in LOGIC.items()}
    return dict(option=option, placements=P, logic_regions=logic, spill=spill,
                analog_envelope_um=[round(env[0],1), env[1]],
                analog_envelope_mm2=round(env[0]*env[1]/1e6, 3),
                analog_drawn_um2=DRAWN_ANALOG,
                analog_fill_pct=round(100*DRAWN_ANALOG/(env[0]*env[1]), 1),
                core_slack_east_um=round(CORE-env[0],1),
                sram_bbox_um=[round(sw,1), round(stop-850,1)], sram_top_um=round(stop,1),
                sram_area_um2=round(12*SRAM[0]*SRAM[1]),
                logic_free_um2=logic_free, spill_um2=spill_area,
                logic_density=dens, overlaps=ov)

PADS = {  # pad_plan.json counts [M]; cell 75x350, brk5 5 wide, corner 355 [M LEF]
    "S": dict(count=18, width_um=16*75+2*5), "W": dict(count=18, width_um=18*75),
    "N": dict(count=25, width_um=25*75), "E": dict(count=28, width_um=28*75)}
for s in PADS.values():
    s["avail_um_at_3p3"] = 3300 - 2*355
    s["slack_um"] = s["avail_um_at_3p3"] - s["width_um"]
    s["min_die_um_by_this_side"] = s["width_um"] + 2*355

def die_table():
    """Sensitivity: core = die-760 (380 inset/side). Analog B env fixed,
    SRAM S2 fixed; logic free approx = core - analog_env - sram_bbox
    - efuse - interface/pin channels already inside sram bbox height.
    Approximation labelled [E]; 3.3 row cross-checked vs build()."""
    rows = []
    _, env, _, _ = analog("B137_BG_RIGHT")
    sram_bbox = (6*SRAM[0]+60) * (2*SRAM[1]+40)
    for die in (3000, 3100, 3200, 3300, 3400, 3500):
        core = die - 760
        free = core*core - env[0]*env[1] - sram_bbox - EFUSE[0]*EFUSE[1]
        rows.append(dict(die_um=die, core_um=core,
                         analog_width_fits=env[0] <= core,
                         logic_free_mm2_E=round(free/1e6, 3),
                         logic_density_base_pct_E=round(100*LOGIC["base_1.037"]/free, 1)
                         if free > 0 else None))
    return rows

def main():
    out = dict(core_um=CORE, die_um=3300, pads=PADS,
               B137=build("B137_BG_RIGHT"), A137=build("A137_BG_CENTRE"),
               die_table_E=die_table())
    for k in ("B137", "A137"):
        assert out[k]["overlaps"] == [], (k, out[k]["overlaps"])
        assert out[k]["analog_envelope_um"][0] <= CORE
    (HERE/"floorplan137.json").write_text(json.dumps(out, indent=1))
    for k in ("B137", "A137"):
        o = out[k]
        print(k, "analog", o["analog_envelope_um"], o["analog_envelope_mm2"], "mm2 fill",
              o["analog_fill_pct"], "% slackE", o["core_slack_east_um"],
              "logic_free", o["logic_free_um2"], "spill", o["spill_um2"],
              "density", o["logic_density"]["base_1.037"], "overlaps", o["overlaps"])
    print("pads", PADS)
    print("die_table", out["die_table_E"])
    draw(out["B137"])

def draw(o):
    from PIL import Image, ImageDraw
    S = 0.32; W = int(3300*S); img = Image.new("RGB", (W, W), "white")
    d = ImageDraw.Draw(img)
    def R(x, y, w, h, col, label=None):
        # die coords, y up -> image y down; core origin 380
        x0, y1 = (380+x)*S, W-(380+y)*S; x1, y0 = (380+x+w)*S, W-(380+y+h)*S
        d.rectangle([x0, y0, x1, y1], outline=col, width=2)
        if label and w*S > 34 and h*S > 12:
            d.text((x0+3, y0+3), label, fill=col)
    d.rectangle([0, 0, W-1, W-1], outline="black", width=3)          # die
    d.rectangle([380*S, W-2920*S, 2920*S, W-380*S], outline="gray", width=2)  # core
    # pad ring schematic slots (not to exact pad order): ticks per side
    for side, n in (("S",18),("W",18),("N",25),("E",28)):
        for i in range(n):
            t = 355 + (i+0.5)*(3300-710)/n
            if side=="S": d.rectangle([t*S-8, W-350*S, t*S+8, W-26*S], outline="darkorange")
            if side=="N": d.rectangle([t*S-8, 26*S, t*S+8, 350*S], outline="darkorange")
            if side=="W": d.rectangle([26*S, W-t*S-8, 350*S, W-t*S+8], outline="darkorange")
            if side=="E": d.rectangle([W-350*S, W-t*S-8, W-26*S, W-t*S+8], outline="darkorange")
    cols = {"analog":"crimson", "sram":"royalblue", "reserve":"purple"}
    for r in o["placements"]:
        R(r["x"], r["y"], r["w"], r["h"], cols[r["kind"]],
          r["name"].replace("_L0","").replace("_L1","").replace("_L2","").replace("_L3",""))
    for r in o["logic_regions"]:
        R(r["x"], r["y"], r["w"], r["h"], "seagreen", r["name"])
    for r in o["spill"]:
        R(r["x"], r["y"], r["w"], r["h"], "goldenrod", "spill?")
    d.text((10, 10), "M137 B137 full chip 3.3mm die / core 2.54mm - NO FILLS, pad ticks schematic", fill="black")
    d.text((10, 26), "red analog  blue SRAM12  green logic region  purple eFuse reserve  orange pads89", fill="black")
    img.save(HERE/"fullchip137_nofill.png")
    img.save(pathlib.Path.home()/"workspace/fullchip137_nofill.png")

if __name__ == "__main__":
    main()
