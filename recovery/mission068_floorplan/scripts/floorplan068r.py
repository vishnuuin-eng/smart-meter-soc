#!/usr/bin/env python3
"""Mission068R slice2: trial floorplan, parallel AFE + imem 16KB->8KB.

GEOMETRY ONLY (this script). Macro size / logic cell area / current
density are measured inputs from pnr/config.yaml + pnr/PNR_RESULTS.md;
AFE areas are the Mission064-066 estimates handed to this slice.
Also emits the LibreLane trial config (AFE 1.5 mm2 variant) + trial
RTL copy so placement/global-route can be attempted for real.
"""
import json, math, os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
METER = os.path.dirname(os.path.dirname(OUT))

CORE = (380.0, 380.0, 2920.0, 2920.0)          # um, config.yaml
DIE = (0.0, 0.0, 3300.0, 3300.0)
MW, MH = 301.30, 515.81                        # sram1024x8 macro, LEF/PNR_RESULTS
MACRO_AREA = MW * MH                           # 155,424.6 um2
LOGIC_CELL = 1.191e6                           # measured cell area, PNR_RESULTS 5ao
LOGIC_NOMINAL = 1.037e6                        # task-brief logic estimate
# reported free area 2.847 vs geometric 3.013 mm2 (halos/row cuts):
HAIRCUT = 2.847e6 / (2540.0**2 - 20*MACRO_AREA - 330e3)
AFE_EST = {"baseline_parallel": 1.270e6, "cap_share": 406_926,
           "ccia": 513_426, "mux_single_chain_066": 272_926}

def rect_area(r): return (r[2]-r[0])*(r[3]-r[1])
def overlap(a, b):
    dx = min(a[2], b[2]) - max(a[0], b[0])
    dy = min(a[3], b[3]) - max(a[1], b[1])
    return max(0.0, dx) * max(0.0, dy)

def variant(afe_target):
    W = CORE[2]-CORE[0]
    H = math.ceil(afe_target / W)
    afe = (CORE[0], CORE[1], CORE[2], CORE[1]+H)
    y0 = afe[3] + 40.0                          # channel AFE->macro row0
    hn = CORE[3] - (afe[3])
    pitch_x = 600.0                             # channel 298.7 (5at spread lesson)
    pitch_y = (hn - 40.0 - 160.0 - MH) / 2.0   # 160 um north logic strip
    macros = []                                 # (name, rect)
    for lane in range(4):
        x = CORE[0] + pitch_x*lane
        for bank in range(2):                   # imem 8KB = 2 banks x 4 lanes
            y = y0 + pitch_y*bank
            macros.append((f"imem_lane{lane}_b{bank}", (x, y, x+MW, y+MH)))
        y = y0 + pitch_y*2                      # dmem top row, lane columns
        macros.append((f"dmem_lane{lane}", (x, y, x+MW, y+MH)))
    # checks
    rects = [("AFE", afe)] + macros
    ov = [(a[0], b[0], overlap(a[1], b[1]))
          for i, a in enumerate(rects) for b in rects[i+1:]]
    oob = [n for n, r in rects
           if r[0] < CORE[0] or r[1] < CORE[1] or r[2] > CORE[2] or r[3] > CORE[3]]
    north_area = W * hn
    free = north_area - 12*MACRO_AREA           # logic region (channels+strips)
    dens = LOGIC_CELL / free
    dens_gpl_est = LOGIC_CELL / (free * HAIRCUT)
    # density windows: 8x8 over core, logic assumed uniform in free area
    win = W/8.0; occ = []
    for i in range(8):
        for j in range(8):
            w = (CORE[0]+i*win, CORE[1]+j*win, CORE[0]+(i+1)*win, CORE[1]+(j+1)*win)
            hard = sum(overlap(w, r) for _, r in rects)
            # free part of window that is in north region gets logic at dens
            north_part = overlap(w, (CORE[0], afe[3], CORE[2], CORE[3]))
            logic = dens * max(0.0, north_part - sum(overlap(w, r) for _, r in macros))
            if north_part > 0.25*win*win:      # logic-bearing windows only
                occ.append((hard + logic) / (win*win))
    return {
        "afe_target_um2": afe_target, "afe_rect": afe, "afe_area_um2": rect_area(afe),
        "afe_h_um": H, "north_h_um": hn, "pitch_x_um": pitch_x,
        "pitch_y_um": round(pitch_y, 2), "chan_x_um": round(pitch_x-MW, 2),
        "chan_y_um": round(pitch_y-MH, 2),
        "east_strip_um": round(CORE[2]-(CORE[0]+3*pitch_x+MW), 2),
        "north_strip_um": 160.0, "afe_to_macro_um": 40.0,
        "macros": [{"name": n, "rect": [round(v, 2) for v in r]} for n, r in macros],
        "sram_area_um2": 12*MACRO_AREA, "logic_region_um2": free,
        "logic_density_geom": round(dens, 4),
        "logic_density_gpl_est": round(dens_gpl_est, 4),
        "core_occupancy_hard": round((rect_area(afe)+12*MACRO_AREA)/W**2, 4),
        "overlaps_nonzero": [o for o in ov if o[2] > 0], "oob": oob,
        "window_occ_max_logic_bearing": round(max(occ), 4),
        "window_occ_mean_logic_bearing": round(sum(occ)/len(occ), 4),
        "window_um": win, "window_note": "8x8 core grid, uniform-logic assumption; "
        "windows fully inside AFE/macro excluded (trivially 100%)",
        "afe_margin_vs_est": {k: round(rect_area(afe)-v) for k, v in AFE_EST.items()},
        # placeholder AFE partition: V/I/N zones west (under sense pads), shared east
        "afe_partition_placeholder": {
            "V_I_N_zones_each_um": [550, H], "shared_zone_um": [890, H],
            "note": "zone placeholder only, no block placement"},
    }

def svg(v, path, title):
    S = 0.24                                    # px per um
    def X(x): return x*S
    def Y(y): return (3300-y)*S
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{3300*S:.0f}" height="{3300*S+30:.0f}">',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<text x="8" y="18" font-family="monospace" font-size="13">{title}</text>']
    def box(r, fill, label="", dash=""):
        p.append(f'<rect x="{X(r[0]):.1f}" y="{Y(r[3]):.1f}" width="{(r[2]-r[0])*S:.1f}" '
                 f'height="{(r[3]-r[1])*S:.1f}" fill="{fill}" stroke="black" '
                 f'stroke-width="0.7" {dash}/>')
        if label:
            p.append(f'<text x="{X(r[0])+3:.1f}" y="{Y(r[3])+13:.1f}" '
                     f'font-family="monospace" font-size="10">{label}</text>')
    box(DIE, "#eeeeee", "die 3.3x3.3 pad ring")
    box(CORE, "#fdf6e3", "core [380,380]-[2920,2920] logic region (channels/strips)")
    a = v["afe_rect"]
    box(a, "#f4b8c1", f'AFE parallel keepout {v["afe_area_um2"]/1e6:.3f} mm2 (no fill)')
    for i, nm in enumerate(["V ch", "I ch", "N ch"]):   # placeholder zones
        z = (380+550*i, a[1], 380+550*(i+1), a[3])
        box(z, "none", nm, 'stroke-dasharray="4 3" fill-opacity="0"')
    box((2030, a[1], 2920, a[3]), "none", "shared BG/LDO/ref (placeholder)",
        'stroke-dasharray="4 3" fill-opacity="0"')
    for m in v["macros"]:
        box(m["rect"], "#a8c8ec" if m["name"].startswith("imem") else "#b8e0b8",
            m["name"].replace("_lane", " L"))
    p.append(f'<text x="8" y="{3300*S+24:.0f}" font-family="monospace" font-size="11">'
             f'logic density geom {v["logic_density_geom"]*100:.1f}% / GPL est '
             f'{v["logic_density_gpl_est"]*100:.1f}%  chan {v["chan_x_um"]}x{v["chan_y_um"]} um'
             f'  GEOMETRY ONLY</text></svg>')
    open(path, "w").write("\n".join(p))

def trial_files(v):
    """Trial RTL (imem 2 banks, addr[13] aliased - PnR trial only) + config."""
    rtl_src, rtl_dst = os.path.join(METER, "rtl"), os.path.join(OUT, "trial", "rtl")
    for f in os.listdir(rtl_src):
        if f.endswith(".v"):
            shutil.copy(os.path.join(rtl_src, f), os.path.join(rtl_dst, f))
    sm = open(os.path.join(rtl_dst, "soc_mem.v")).read()
    sm = sm.replace("wire [31:0] q_bank0, q_bank1, q_bank2, q_bank3;",
                    "wire [31:0] q_bank0, q_bank1;  // TRIAL 8KB imem")
    sm = sm.replace("bank_sel <= addr[13:12];", "bank_sel <= {1'b0, addr[12]};")
    sm = re.sub(r"\s*gf180mcu_ocd_ip_sram__sram1024x8m8wm1 u_b[23] \(.*?\);\n",
                "\n", sm, flags=re.S)
    sm = sm.replace("wr_addr[13:12] == 2'b00", "wr_addr[12] == 1'b0")
    sm = sm.replace("wr_addr[13:12] == 2'b01", "wr_addr[12] == 1'b1")
    sm = sm.replace("""    assign rdata = (bank_sel == 2'b00) ? q_bank0 :
                   (bank_sel == 2'b01) ? q_bank1 :
                   (bank_sel == 2'b10) ? q_bank2 : q_bank3;""",
                    "    assign rdata = bank_sel[0] ? q_bank1 : q_bank0;  // addr[13] aliased, TRIAL")
    assert "u_b2" not in sm and "q_bank2" not in sm, "trial RTL edit failed"
    open(os.path.join(rtl_dst, "soc_mem.v"), "w").write(sm)

    cfg = open(os.path.join(METER, "pnr", "config.yaml")).read().splitlines()
    loc = {}
    for m in v["macros"]:
        n, r = m["name"], m["rect"]
        if n.startswith("imem"):
            lane, bank = n.split("_lane")[1].split("_b")
            loc[f"u_core.u_soc.u_imem.g_lane[{lane}].u_b{bank}"] = (r[0], r[1])
        else:
            lane = n.split("_lane")[1]
            loc[f"u_core.u_soc.u_dmem.g_lane[{lane}].u_lane"] = (r[0], r[1])
    out, i = [], 0
    afe = v["afe_rect"]
    while i < len(cfg):
        ln = cfg[i]
        if ln.strip() == "- [380, 380, 2030, 580]":
            out.append(f"  - [{afe[0]:.0f}, {afe[1]:.0f}, {afe[2]:.0f}, {afe[3]:.0f}]")
        elif re.match(r'\s+"u_core\.u_soc\.u_(imem|dmem)\.', ln):
            inst = ln.strip().strip('":')
            if inst in loc:                     # keep, new location next line
                out.append(ln)
                out.append(f"        location: [{loc[inst][0]:.2f}, {loc[inst][1]:.2f}]")
                i += 1                          # skip old location line
            else:                               # u_b2/u_b3: drop 3 lines
                i += 2
        elif ln.startswith("ROUTING_OBSTRUCTIONS:"):
            out.append(ln)
            for m in v["macros"]:
                r = m["rect"]
                for layer in ("Metal2", "Metal3"):
                    out.append(f'  - ["{layer}", {r[0]:.2f}, {r[1]+3:.2f}, '
                               f'{r[2]:.2f}, {r[3]:.2f}]')
            for layer in ("Metal2", "Metal3"):
                out.append(f'  - ["{layer}", {afe[0]:.0f}, {afe[1]:.0f}, '
                           f'{afe[2]:.0f}, {afe[3]:.0f}]')
            break                               # obstructions are last in config
        else:
            out.append(ln)
        i += 1
    hdr = ("# TRIAL Mission068R: parallel AFE 1.5mm2 south strip + imem 8KB\n"
           "# (12 macros). Generated by scripts/floorplan068r.py from pnr/config.yaml.\n")
    pnr_dst = os.path.join(OUT, "trial", "pnr")
    open(os.path.join(pnr_dst, "config_trial.yaml"), "w").write(hdr + "\n".join(out) + "\n")
    for f in ("chip_pads.sdc", "pdn_cfg.tcl"):
        shutil.copy(os.path.join(METER, "pnr", f), os.path.join(pnr_dst, f))
    return loc

def main():
    res = {"inputs": {"macro_um": [MW, MH], "macro_area_um2": MACRO_AREA,
                      "sram_20_um2": 20*MACRO_AREA, "sram_12_um2": 12*MACRO_AREA,
                      "freed_by_halving_imem_um2": 8*MACRO_AREA,
                      "logic_cell_measured_um2": LOGIC_CELL,
                      "logic_nominal_um2": LOGIC_NOMINAL, "haircut": round(HAIRCUT, 4),
                      "afe_estimates_um2": AFE_EST},
           "current_mux": {"afe_um2": 330e3, "sram_um2": 20*MACRO_AREA,
                           "free_geom_um2": 2540.0**2-20*MACRO_AREA-330e3,
                           "free_reported_um2": 2.847e6, "gpl_density_reported": 0.47,
                           "drt_violations_iter4_verified": 259},
           "variants": {}}
    for t in (1.20e6, 1.35e6, 1.50e6):
        v = variant(t)
        key = f"afe_{t/1e6:.2f}mm2"
        res["variants"][key] = v
        svg(v, os.path.join(OUT, f"floorplan_{key}.svg"),
            f"Mission068R parallel AFE {t/1e6:.2f}mm2 + imem 8KB (12 macros)")
        print(key, "H", v["afe_h_um"], "dens", v["logic_density_geom"],
              "gpl_est", v["logic_density_gpl_est"], "ov", v["overlaps_nonzero"],
              "oob", v["oob"], "winmax", v["window_occ_max_logic_bearing"])
    if not os.environ.get("SKIP_TRIAL"):
        trial_files(res["variants"]["afe_1.50mm2"])
    json.dump(res, open(os.path.join(OUT, "floorplan068r.json"), "w"), indent=1)
    print("trial config + RTL written")

if __name__ == "__main__":
    main()
