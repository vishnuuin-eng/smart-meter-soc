#!/usr/bin/env python3
"""Mission133 total-analog floorplan from REAL drawn block sizes.
Placement + routing-channel/trunk reservation only. NOT routed GDS,
no DRC/LVS/PEX claim for the assembly. Block sizes are measured [M]
from Missions 121/124/128/131/132 info JSONs (hard-coded here with
source tags so the bundle reruns standalone)."""
import json, itertools

# name, w, h, count, source
BLOCKS = {
 "BG_X2":   (1025.88, 813.0, 1, "M121 info121.json"),
 "PGA":     (310.6, 369.8, 3, "M124 info124.json"),
 "INT1":    (240.8, 186.3, 3, "M128 int1/info128.json"),
 "INT2":    (153.6, 188.4, 3, "M128 int2/info128.json"),
 "COMP":    (184.2, 197.1, 3, "M128 comp/info128.json"),
 "LDO":     (568.6, 506.9, 1, "M131 info131.json (placed rotated 90)"),
 "POR":     (229.6, 162.0, 1, "M132 por/info132.json"),
 "BIAS":    (128.4, 134.5, 1, "M132 bias/info132.json"),
 "CLK":     (96.0, 410.1, 1, "M132 clock/info132.json"),
}
GAP_CH = 16.0      # between channel columns / stacked channel blocks
GAP_ZONE = 20.0    # guard+routing channel between major zones

placements = []  # name,x,y,w,h,rotated,note
def place(name,x,y,w,h,rot=False,note=""):
    placements.append(dict(name=name,x=round(x,2),y=round(y,2),w=w,h=h,rotated=rot,note=note))

# --- 3 channel columns, west. Signal south(pads)->north(digital):
# PGA bottom, INT1, INT2, COMP top. Identical orientation all channels.
ch_w = BLOCKS["PGA"][0]
stack = [("PGA",369.8),("INT1",186.3),("INT2",188.4),("COMP",197.1)]
ch_h = sum(h for _,h in stack) + GAP_CH*(len(stack)-1)
widths = {"PGA":310.6,"INT1":240.8,"INT2":153.6,"COMP":184.2}
for i,ch in enumerate(["V","I","N"]):
    cx = i*(ch_w+GAP_CH)
    y = 0.0
    for nm,h in stack:
        w = widths[nm]
        place(f"{nm}_{ch}", cx+(ch_w-w)/2, y, w, h, note="channel column, centred; side space=driver/decap/route reserve")
        y += h + GAP_CH
channels_w = 3*ch_w + 2*GAP_CH

# --- BG x2 centre column, reserve strip on top (trim regs/clock drv/decap)
bg_x = channels_w + GAP_ZONE
bg_w,bg_h = BLOCKS["BG_X2"][0], BLOCKS["BG_X2"][1]
place("BG_X2", bg_x, 0.0, bg_w, bg_h, note="quiet centre; VREF trunk west to channels, east to LDO/POR")
bg_reserve_h = ch_h - bg_h - GAP_CH
place("RESERVE_BG_TOP", bg_x, bg_h+GAP_CH, bg_w, round(bg_reserve_h,2),
      note="RESERVE [E] trim registers, BG clock drivers, decap, north trunk channel")

# --- East column: LDO rotated 90 at south-east (supply pads, heat corner),
# POR+BIAS+CLK row on top; CLK far east = shielded digital edge (north-east)
east_x = bg_x + bg_w + GAP_ZONE
ldo_w,ldo_h = 506.9,568.6  # rotated
place("LDO", east_x, 0.0, ldo_w, ldo_h, rot=True, note="rotated 90; SE heat/supply corner, away from BG core")
top_y = ldo_h + GAP_CH
place("POR", east_x, top_y+410.1-162.0, 229.6,162.0, note="near BG vref/nt1, top row")
place("BIAS", east_x+229.6+GAP_CH, top_y+410.1-134.5, 128.4,134.5, note="bias trunks west along north channel")
place("CLK", east_x+229.6+GAP_CH+128.4+GAP_CH, top_y, 96.0,410.1,
      note="far east, shielded digital edge; NOT between quiet blocks (owner rule M117)")

total_w = east_x + ldo_w
total_h = max(ch_h, bg_h+GAP_CH+bg_reserve_h, top_y+410.1)
drawn = sum(w*h*c for w,h,c,_ in BLOCKS.values())
envelope = total_w*total_h

# overlap check (reserves excluded)
real=[p for p in placements if not p["name"].startswith("RESERVE")]
overlaps=[]
for a,b in itertools.combinations(real,2):
    if a["x"]<b["x"]+b["w"] and b["x"]<a["x"]+a["w"] and a["y"]<b["y"]+b["h"] and b["y"]<a["y"]+a["h"]:
        overlaps.append([a["name"],b["name"]])

core_w=core_h=2540.0; core=core_w*core_h
sram12=12*155414; logic=1037000
north_h=core_h-total_h; north=core_w*north_h
result=dict(
 placements=placements, overlaps=overlaps,
 envelope_um=[round(total_w,2),round(total_h,2)], envelope_um2=round(envelope),
 drawn_um2=round(drawn), fill_pct=round(100*drawn/envelope,1),
 free_um2=round(envelope-drawn),
 core_um=[core_w,core_h], fits_core_width=bool(total_w<=core_w),
 north_region_um=[core_w,round(north_h,2)], north_um2=round(north),
 sram12_um2=sram12, logic_um2=logic,
 north_fill_pct=round(100*(sram12+logic)/north,1),
 analog_plus_sram_logic_um2=round(envelope+sram12+logic),
 core_fill_pct=round(100*(envelope+sram12+logic)/core,1),
 trial_keepout_um2=1500000, keepout_excess_um2=round(envelope-1500000),
 channel_column_um=[ch_w,round(ch_h,2)],
 routing_estimates_um={
  "VREF_BG_west_to_far_COMP": round(bg_x-184.2,0),
  "CLK_east_to_far_PGA": round(total_w-310.6,0),
  "BIAS_to_far_channel": round(east_x+229.6+GAP_CH-155,0),
  "COMP_out_to_digital_north": 0,
  "note":"Manhattan edge-to-edge [E]; shielded clock/bias in north channel + zone channels, no clock over PGA input/BG core"},
 sources={k:v[3] for k,v in BLOCKS.items()},
)
print(json.dumps(result,indent=1))
assert not overlaps, overlaps
assert total_w<=core_w, total_w
with open("floorplan133.json","w") as f: json.dump(result,f,indent=1)

# ---- drawing: outlines only, no fills (owner rule), reserves dashed
from PIL import Image, ImageDraw, ImageFont
S=0.62; W,H=int(total_w*S)+40,int(total_h*S)+90
img=Image.new("RGB",(W,H),"white"); d=ImageDraw.Draw(img)
try: font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",15)
except Exception: font=ImageFont.load_default()
try: small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",12)
except Exception: small=font
colors={"BG":"#b00020","PGA":"#1565c0","INT":"#2e7d32","COMP":"#6a1b9a","LDO":"#e65100",
        "POR":"#00838f","BIAS":"#00838f","CLK":"#4e342e","RESERVE":"#9e9e9e"}
def col(n):
    for k,v in colors.items():
        if n.startswith(k): return v
    return "#333333"
for p in placements:
    x0=20+p["x"]*S; y1=50+(total_h-p["y"])*S; x1=20+(p["x"]+p["w"])*S; y0=50+(total_h-p["y"]-p["h"])*S
    dash = p["name"].startswith("RESERVE")
    if dash:
        for t in range(int(x0),int(x1),10): d.line([t,y0,min(t+5,x1),y0],fill=col(p["name"]),width=2); d.line([t,y1,min(t+5,x1),y1],fill=col(p["name"]),width=2)
        for t in range(int(y0),int(y1),10): d.line([x0,t,x0,min(t+5,y1)],fill=col(p["name"]),width=2); d.line([x1,t,x1,min(t+5,y1)],fill=col(p["name"]),width=2)
    else:
        d.rectangle([x0,y0,x1,y1],outline=col(p["name"]),width=3)
    label=p["name"]+(" (rot)" if p["rotated"] else "")
    d.text(((x0+x1)/2,(y0+y1)/2-8),label,fill=col(p["name"]),font=font,anchor="ma")
    d.text(((x0+x1)/2,(y0+y1)/2+10),f'{p["w"]:.0f}x{p["h"]:.0f}',fill="#333333",font=small,anchor="ma")
d.text((20,12),f'M133 TOTAL ANALOG {total_w:.0f} x {total_h:.0f} um = {envelope/1e6:.3f} mm2 envelope, drawn {drawn/1e6:.3f} mm2, fill {100*drawn/envelope:.1f}%  (outlines only, no fills)',fill="#000000",font=font)
d.text((20,H-32),"SOUTH: input/supply pads -> PGA/LDO   NORTH: COMP out + CLK/BIAS/POR -> digital/SRAM   CLK far-east shielded",fill="#000000",font=small)
img.save("analog133_nofill.png")
print("PNG analog133_nofill.png",img.size)
