#!/usr/bin/env python3
"""Mission134C total-analog floorplan compaction (from Mission133).

Placement + routing-channel/reserve accounting using REAL drawn block
bounding boxes [M]. NOT routed assembly GDS: no assembly DRC/LVS/PEX
claim. Two topologies are computed from the same BLOCKS table so the
parent can re-run with Mission134A/B block sizes by editing BLOCKS:

  TARGET_B : INT2|COMP side-by-side channel macro (height 769.2),
             east stack LDO(rot) -> CLK(rot, far-east) -> POR|BIAS.
             Fill >82% but width exceeds the 2540um core: the exact
             overhang and the shrink needed to fit are reported.
  FITS_A   : Mission133 stacked channel macro, gaps tightened
             16/20 -> 8/10um, same east stack. Fits core width now.

Also TARGET_B_134C: TARGET_B with the Mission134C-compacted
POR/BIAS/CLK sizes measured in this directory (por/bias/clock
info134.json). Headline numbers use current (Mission132) sizes for
POR/BIAS/CLK per task; parent adjusts with 134A/B results.

Rules kept: PGA/LDO pads south, COMP/CLK/POR/BIAS to digital north,
clockgen far-east shielded (never between quiet blocks, owner rule
M117), identical channel macro/orientation x3 for matching, BG quiet
centre, LDO south-east heat/supply corner.
"""
import json, itertools, pathlib

HERE = pathlib.Path(__file__).parent
GAP_CH = 8.0     # between channel macros / stacked channel blocks
GAP_ZONE = 10.0  # guard+routing channel between major zones
CORE_W = 2540.0  # 3.3mm die core [380,380]-[2920,2920] (M133)

# name, w, h, count, source  [M] measured drawn bbox
BLOCKS = {
 "BG_X2": (1025.88, 813.0, 1, "M121"),
 "PGA":   (310.6, 369.8, 3, "M124"),
 "INT1":  (240.8, 186.3, 3, "M128"),
 "INT2":  (153.6, 188.4, 3, "M128"),
 "COMP":  (184.2, 197.1, 3, "M128"),
 "LDO":   (568.6, 506.9, 1, "M131 (placed rotated 90)"),
 "POR":   (229.6, 162.0, 1, "M132"),
 "BIAS":  (128.4, 134.5, 1, "M132"),
 "CLK":   (96.0, 410.1, 1, "M132 (placed rotated 90 in east stack)"),
}
# Mission134C compacted sizes measured here (info134.json each)
BLOCKS_134C = dict(BLOCKS)
BLOCKS_134C.update({
 "POR":  (225.1, 141.8, 1, "M134C por/info134.json"),
 "BIAS": (104.9, 143.0, 1, "M134C bias/info134.json"),
 "CLK":  (92.5, 392.9, 1, "M134C clock/info134.json (rotated in stack)"),
})


def build(blocks, channel="B"):
    """Return placements [(name,x,y,w,h,rot,note)], voids, dims."""
    P, V = [], []
    def place(name, x, y, w, h, rot=False, note=""):
        P.append(dict(name=name, x=round(x, 2), y=round(y, 2),
                      w=w, h=h, rotated=rot, note=note))
    def void(name, x, y, w, h, use):
        if w > 0 and h > 0:
            V.append(dict(name=name, x=round(x, 2), y=round(y, 2),
                          w=round(w, 2), h=round(h, 2),
                          area_um2=round(w * h), use=use))
    pw, ph = blocks["PGA"][:2]; i1w, i1h = blocks["INT1"][:2]
    i2w, i2h = blocks["INT2"][:2]; cw_, ch_ = blocks["COMP"][:2]
    if channel == "B":
        # INT2|COMP side-by-side top row; PGA/INT1 centred below.
        macro_w = i2w + GAP_CH + cw_
        macro_h = ph + GAP_CH + i1h + GAP_CH + max(i2h, ch_)
    else:
        macro_w = pw
        macro_h = ph + GAP_CH + i1h + GAP_CH + i2h + GAP_CH + ch_
    for i, chn in enumerate(["V", "I", "N"]):
        cx = i * (macro_w + GAP_CH)
        place(f"PGA_{chn}", cx + (macro_w - pw) / 2, 0, pw, ph,
              note="input pads south")
        y1 = ph + GAP_CH
        place(f"INT1_{chn}", cx + (macro_w - i1w) / 2, y1, i1w, i1h)
        y2 = y1 + i1h + GAP_CH
        if channel == "B":
            place(f"INT2_{chn}", cx, y2, i2w, i2h)
            place(f"COMP_{chn}", cx + i2w + GAP_CH, y2, cw_, ch_,
                  note="output north to digital")
            void(f"CH{chn}_PGA_SIDE", cx, 0, (macro_w - pw) / 2, ph,
                 "per-channel bootstrap/decap reserve [E]")
            void(f"CH{chn}_INT1_SIDE", cx, y1, (macro_w - i1w) / 2, i1h,
                 "per-channel Cmid/clock-driver reserve [E]")
        else:
            place(f"INT2_{chn}", cx + (macro_w - i2w) / 2, y2, i2w, i2h)
            place(f"COMP_{chn}", cx + (macro_w - cw_) / 2,
                  y2 + i2h + GAP_CH, cw_, ch_,
                  note="output north to digital")
            void(f"CH{chn}_ADC_SIDE", cx, y1, (macro_w - i1w) / 2,
                 macro_h - y1, "per-channel driver/decap reserve [E]")
    channels_w = 3 * macro_w + 2 * GAP_CH
    bg_x = channels_w + GAP_ZONE
    bg_w, bg_h = blocks["BG_X2"][:2]
    place("BG_X2", bg_x, 0, bg_w, bg_h, note="quiet centre")
    east_x = bg_x + bg_w + GAP_ZONE
    ldo_w, ldo_h = blocks["LDO"][1], blocks["LDO"][0]  # rotated
    place("LDO", east_x, 0, ldo_w, ldo_h, rot=True,
          note="rotated 90; SE heat/supply corner, pads south")
    clk_w, clk_h = blocks["CLK"][1], blocks["CLK"][0]  # rotated: spine north
    clk_y = ldo_h + GAP_CH
    place("CLK", east_x + ldo_w - clk_w, clk_y, clk_w, clk_h, rot=True,
          note="rotated 90, far-east shielded, spine north to digital; "
               "NOT between quiet blocks (M117)")
    void("EAST_CLK_WEST", east_x, clk_y, ldo_w - clk_w, clk_h,
         "clock guard/decap shield space [E]")
    por_w, por_h = blocks["POR"][:2]; bias_w, bias_h = blocks["BIAS"][:2]
    top_y = clk_y + clk_h + GAP_CH
    row_h = max(por_h, bias_h)
    place("POR", east_x, top_y + row_h - por_h, por_w, por_h,
          note="west in top row, near BG vref/nt1")
    place("BIAS", east_x + por_w + GAP_CH, top_y + row_h - bias_h,
          bias_w, bias_h, note="bias trunks west along north channel")
    void("EAST_TOP_EAST", east_x + por_w + GAP_CH + bias_w, top_y,
         ldo_w - por_w - GAP_CH - bias_w, row_h,
         "trim/Vcm/decap reserve [E]")
    total_w = east_x + ldo_w
    total_h = max(macro_h, bg_h, top_y + row_h)
    void("BG_TOP", bg_x, bg_h, bg_w, total_h - bg_h,
         "north trunk channel + trim/decap reserve [E]")
    void("CH_TOP", 0, macro_h, channels_w, total_h - macro_h,
         "north trunk channel above COMP [E]")
    void("EAST_TOP", east_x, top_y + row_h, ldo_w,
         total_h - top_y - row_h, "north interface reserve [E]")
    # overlap check: blocks vs blocks, voids vs blocks
    def ov(a, b):
        eps = 0.01  # touching edges are not overlaps
        return (a["x"] + eps < b["x"] + b["w"] and b["x"] + eps < a["x"] + a["w"]
                and a["y"] + eps < b["y"] + b["h"] and b["y"] + eps < a["y"] + a["h"])
    overlaps = [[a["name"], b["name"]]
                for a, b in itertools.combinations(P, 2) if ov(a, b)]
    void_overlaps = [[v["name"], p["name"]] for v in V for p in P
                     if ov(v, p)]
    drawn = sum(w * h * c for w, h, c, _ in blocks.values())
    env = total_w * total_h
    return dict(
        placements=P, voids=V, overlaps=overlaps,
        void_block_overlaps=void_overlaps,
        channel_macro_um=[round(macro_w, 2), round(macro_h, 2)],
        envelope_um=[round(total_w, 2), round(total_h, 2)],
        envelope_um2=round(env), drawn_um2=round(drawn),
        fill_pct=round(100 * drawn / env, 1),
        free_um2=round(env - drawn),
        fits_core_width=bool(total_w <= CORE_W),
        core_width_overhang_um=round(max(0.0, total_w - CORE_W), 2),
        north_region_um=[CORE_W, round(CORE_W - total_h, 2)],
        north_um2=round(CORE_W * (CORE_W - total_h)),
        routing_estimates_um={
            "CLK_east_to_far_PGA": round(total_w - pw, 0),
            "BIAS_to_far_channel": round(east_x + por_w - pw / 2, 0),
            "VREF_BG_west_to_far_COMP": round(bg_x - cw_, 0),
            "note": "Manhattan edge-to-edge [E]; shielded clock/bias "
                    "in north channel, no clock over PGA input/BG core"},
    )


result = {
 "gap_ch_um": GAP_CH, "gap_zone_um": GAP_ZONE, "core_w_um": CORE_W,
 "mission133_reference": dict(envelope_um=[2536.58, 994.7],
     envelope_um2=2523136, drawn_um2=1890993, fill_pct=74.9),
 "TARGET_B": build(BLOCKS, "B"),
 "FITS_A": build(BLOCKS, "A"),
 "TARGET_B_134C": build(BLOCKS_134C, "B"),
 "sources": {k: v[3] for k, v in BLOCKS.items()},
 "sources_134c": {k: BLOCKS_134C[k][3] for k in ("POR", "BIAS", "CLK")},
}
for name in ("TARGET_B", "FITS_A", "TARGET_B_134C"):
    r = result[name]
    assert not r["overlaps"], (name, r["overlaps"])
    assert not r["void_block_overlaps"], (name, r["void_block_overlaps"])
    print(name, r["envelope_um"], r["envelope_um2"],
          "fill", r["fill_pct"], "fits_core", r["fits_core_width"],
          "overhang", r["core_width_overhang_um"], "overlaps 0")
with open(HERE / "floorplan134.json", "w") as f:
    json.dump(result, f, indent=1)

# ---- drawings: outlines only, no fills (owner rule), voids dashed ----
from PIL import Image, ImageDraw, ImageFont
def draw(r, title, fname):
    W_um, H_um = r["envelope_um"]
    S = 0.62
    W, H = int(W_um * S) + 40, int(H_um * S) + 100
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
            if n.startswith(k):
                return v
        return "#333333"
    def rect(x, y, w, h, colour, width=3, dash=False):
        x0, x1 = 20 + x * S, 20 + (x + w) * S
        y1, y0 = 50 + (H_um - y) * S, 50 + (H_um - y - h) * S
        if dash:
            for t in range(int(x0), int(x1), 10):
                d.line([t, y0, min(t + 5, x1), y0], fill=colour, width=2)
                d.line([t, y1, min(t + 5, x1), y1], fill=colour, width=2)
            for t in range(int(y0), int(y1), 10):
                d.line([x0, t, x0, min(t + 5, y1)], fill=colour, width=2)
                d.line([x1, t, x1, min(t + 5, y1)], fill=colour, width=2)
        else:
            d.rectangle([x0, y0, x1, y1], outline=colour, width=width)
        return (x0 + x1) / 2, (y0 + y1) / 2
    for v in r["voids"]:
        if v["area_um2"] >= 8000:
            rect(v["x"], v["y"], v["w"], v["h"], "#9e9e9e", dash=True)
    for p in r["placements"]:
        cx, cy = rect(p["x"], p["y"], p["w"], p["h"], col(p["name"]))
        label = p["name"] + (" (rot)" if p["rotated"] else "")
        d.text((cx, cy - 8), label, fill=col(p["name"]),
               font=font, anchor="ma")
        d.text((cx, cy + 10), f'{p["w"]:.0f}x{p["h"]:.0f}',
               fill="#333333", font=small, anchor="ma")
    # core width boundary
    if W_um > CORE_W:
        x = 20 + CORE_W * S
        for t in range(50, int(50 + H_um * S), 12):
            d.line([x, t, x, t + 6], fill="#b00020", width=3)
        d.text((x - 4, 52), f"core {CORE_W:.0f} -> overhang "
               f"{r['core_width_overhang_um']:.0f}um", fill="#b00020",
               font=small, anchor="ra")
    d.text((20, 12), title, fill="#000000", font=font)
    d.text((20, H - 32), "SOUTH: PGA/LDO pads   NORTH: COMP/CLK/POR/"
           "BIAS -> digital   CLK far-east shielded   dashed = reserve "
           "voids (no fills)", fill="#000000", font=small)
    img.save(HERE / fname)
    print("PNG", fname, img.size)
    return img

b = result["TARGET_B"]; a = result["FITS_A"]
img = draw(b, f"M134C TARGET_B {b['envelope_um'][0]:.0f} x "
           f"{b['envelope_um'][1]:.0f} um = {b['envelope_um2']/1e6:.3f} "
           f"mm2, drawn {b['drawn_um2']/1e6:.3f} mm2, fill "
           f"{b['fill_pct']}% (outlines only)",
           "analog134_nofill.png")
img.save(pathlib.Path.home() / "workspace/analog134_nofill.png")
draw(a, f"M134C FITS_A {a['envelope_um'][0]:.0f} x "
     f"{a['envelope_um'][1]:.0f} um = {a['envelope_um2']/1e6:.3f} mm2, "
     f"drawn {a['drawn_um2']/1e6:.3f} mm2, fill {a['fill_pct']}% "
     f"(outlines only)", "analog134_fitscore_nofill.png")
