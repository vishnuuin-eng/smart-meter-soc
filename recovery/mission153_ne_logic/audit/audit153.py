#!/usr/bin/env python3
"""Mission153 slice A: NE logic audit of Mission151 placed DB.

NE = bbox centre x>=2247um, y>=1785um (Mission152 definition).
Headline logic universe = placed insts excluding tap/fill/sram/IO-pad
masters (reproduces Mission152: 15159 cells / 445215um2 at DPL step30).
Hierarchy: instance names are flat (_NNNN_); module identity survives only
on preserved net names. Attribution = label propagation backward through
combinational fanin cones from preserved nets and flop D pins, stopping at
flops/clock/reset pins. Cells reached by >1 module = shared/ambiguous,
never forced. Run via: openroad -python audit153.py
"""
import odb, re, csv, json, os
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.abspath(os.path.join(HERE, "..", ".."))
M151 = os.path.join(REC, "mission151_floorplan_routing")
STAGES = [
    ("packed151_preplace", os.path.join(M151, "packed151.odb")),
    ("24_GPL", os.path.join(M151, "runs/RUN151/24-openroad-globalplacement/chip_pads.odb")),
    ("28_repair_postGPL", os.path.join(M151, "runs/RUN151/28-openroad-repairdesignpostgpl/chip_pads.odb")),
    ("30_DPL", os.path.join(M151, "runs/RUN151/30-openroad-detailedplacement/chip_pads.odb")),
    ("31_CTS", os.path.join(M151, "runs/RUN151/31-openroad-cts/chip_pads.odb")),
    ("33_resize_hold_postCTS", os.path.join(M151, "runs/RUN151/33-openroad-resizertimingpostcts/chip_pads.odb")),
    ("38_antenna_diode", os.path.join(M151, "runs/RUN151/38-openroad-repairantennas/1-openroad-diodeinsertion/chip_pads.odb")),
]
NE_X, NE_Y, NE_AREA = 2247.0, 1785.0, (2920-2247)*(2920-1785)

def short(master): return master.split("__")[-1]

def master_class(mn):
    s = short(mn); fam = re.sub(r"_\d+$", "", s)
    if mn.startswith("gf180mcu_ocd_ip_sram"): return "sram_macro"
    if mn.startswith("gf180mcu_ocd_io__fill") or s in ("brk5", "cor"): return "io_fill_spacer"
    if mn.startswith("gf180mcu_ocd_io"): return "io_pad"
    if fam in ("dfxtp", "dfsrtp"): return "flop"
    if fam == "dlxtn": return "latch"
    if fam == "buff": return "buffer"
    if fam == "clkbuff": return "clock_buffer"
    if fam == "inv": return "inverter"
    if fam == "dlybuff": return "delay_buffer"
    if fam in ("tieh", "tiel"): return "tie"
    if fam == "tap": return "tap_endcap"
    if fam == "diode": return "antenna_diode"
    if fam in ("mux2", "mux4"): return "mux"
    if fam in ("xor2", "xor3", "xnor2", "maj3"): return "xor_maj"
    if re.match(r"(ao|oa|aoi|oai)", fam): return "complex_ao_oa"
    if re.match(r"(and|or|nand|nor)\d", fam): return "simple_gate"
    return "other:" + fam

def origin(name, mn):
    if re.fullmatch(r"_\d+_", name): return "synth_flat"
    if re.fullmatch(r"_\d+__\d+", name): return "renamed_tie_inserted"
    for p, lab in [("fanout", "repair_fanout"), ("wire", "repair_wire"),
                   ("load_slew", "repair_load_slew"), ("max_cap", "repair_max_cap"),
                   ("clkbuf_leaf_", "cts_clkbuf_leaf"), ("clkbuf_regs_", "cts_clkbuf"),
                   ("clkbuf_", "cts_clkbuf"), ("clkload", "cts_clkload"),
                   ("delaybuf_", "cts_delaybuf"), ("hold", "hold_delay"),
                   ("ANTENNA_", "antenna_diode"), ("TAP_", "tap"),
                   ("PHY_EDGE", "endcap_phy_edge"), ("IO_FILL", "io_fill"),
                   ("IO_CORNER", "io_corner")]:
        if name.startswith(p): return lab
    if name.startswith("u_pad_"):
        return "pad_tie_clone" if short(mn).startswith("tie") else "io_pad_inst"
    if "." in name:
        return "sram_hier" if "sram" in mn else "hier_tie_clone"
    return "other"

def is_logic(mn):
    return not ("tap" in mn or "fill" in mn or "sram" in mn
                or mn.startswith("gf180mcu_ocd_io"))

def load(path):
    db = odb.dbDatabase.create(); odb.read_db(db, path)
    block = db.getChip().getBlock(); u = block.getDefUnits()
    insts = {}
    for i in block.getInsts():
        m = i.getMaster(); bb = i.getBBox()
        cx = (bb.xMin()+bb.xMax())/2.0/u; cy = (bb.yMin()+bb.yMax())/2.0/u
        insts[i.getName()] = dict(
            name=i.getName(), master=m.getName(), mtype=m.getType(),
            area=m.getWidth()*m.getHeight()/(u*u), placed=i.isPlaced(),
            status=str(i.getPlacementStatus()), cx=cx, cy=cy,
            ne=bool(i.isPlaced() and cx >= NE_X and cy >= NE_Y),
            cls=master_class(m.getName()), org=origin(i.getName(), m.getName()),
            logic=is_logic(m.getName()))
    return db, block, insts

def agg(rows, key):
    """rows: inst dicts (logic, placed). Returns {key: [tot_n, tot_a, ne_n, ne_a]}"""
    d = defaultdict(lambda: [0, 0.0, 0, 0.0])
    for r in rows:
        k = key(r); d[k][0] += 1; d[k][1] += r["area"]
        if r["ne"]: d[k][2] += 1; d[k][3] += r["area"]
    return d

def write_csv(fname, header, rows):
    with open(os.path.join(HERE, fname), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    print("wrote", fname, len(rows), "rows")

# ---------- stage / repair overhead ----------
stage_rows, prev = [], None
dbs = {}
for label, path in STAGES:
    db, block, insts = load(path); dbs[label] = (db, block, insts)
    logic_placed = [r for r in insts.values() if r["logic"] and r["placed"]]
    logic_all = [r for r in insts.values() if r["logic"]]
    ne = [r for r in logic_placed if r["ne"]]
    by_org = agg(logic_placed, lambda r: r["org"])
    def org_area(prefixes, ne_only=False):
        return sum(v[3 if ne_only else 1] for k, v in by_org.items()
                   if any(k.startswith(p) for p in prefixes))
    def org_n(prefixes, ne_only=False):
        return sum(v[2 if ne_only else 0] for k, v in by_org.items()
                   if any(k.startswith(p) for p in prefixes))
    tap_ne = [r for r in insts.values() if r["cls"] == "tap_endcap" and r["ne"]]
    resize_delta = new_area = removed_area = None
    if prev is not None:
        common = set(insts) & set(prev)
        resize_delta = sum(insts[n]["area"]-prev[n]["area"] for n in common
                           if insts[n]["logic"])
        new_area = sum(insts[n]["area"] for n in set(insts)-set(prev) if insts[n]["logic"])
        removed_area = sum(prev[n]["area"] for n in set(prev)-set(insts) if prev[n]["logic"])
    stage_rows.append(dict(
        stage=label, insts=len(insts),
        logic_all_n=len(logic_all), logic_all_area=round(sum(r["area"] for r in logic_all), 1),
        logic_placed_area=round(sum(r["area"] for r in logic_placed), 1),
        ne_n=len(ne), ne_area=round(sum(r["area"] for r in ne), 1),
        ne_occ_pct=round(100*sum(r["area"] for r in ne)/NE_AREA, 2),
        synth_flat_ne_area=round(org_area(["synth_flat"], True), 1),
        repair_buf_ne_n=org_n(["repair_"], True),
        repair_buf_ne_area=round(org_area(["repair_"], True), 1),
        repair_buf_tot_area=round(org_area(["repair_"]), 1),
        cts_ne_n=org_n(["cts_"], True), cts_ne_area=round(org_area(["cts_"], True), 1),
        cts_tot_n=org_n(["cts_"]), hold_tot_n=org_n(["hold"]),
        antenna_tot_n=org_n(["antenna"]),
        cts_tot_area=round(org_area(["cts_"]), 1),
        hold_ne_area=round(org_area(["hold"], True), 1),
        antenna_ne_n=org_n(["antenna"], True),
        antenna_ne_area=round(org_area(["antenna"], True), 1),
        tie_ne_area=round(sum(r["area"] for r in ne if r["cls"] == "tie"), 1),
        tie_tot_area=round(sum(r["area"] for r in logic_placed if r["cls"] == "tie"), 1),
        tap_ne_n=len(tap_ne), tap_ne_area=round(sum(r["area"] for r in tap_ne), 1),
        delta_vs_prev_resize_common=None if resize_delta is None else round(resize_delta, 1),
        delta_vs_prev_new_names=None if new_area is None else round(new_area, 1),
        delta_vs_prev_removed_names=None if removed_area is None else round(removed_area, 1)))
    prev = insts
write_csv("repair_overhead_by_stage.csv", list(stage_rows[0].keys()),
          [list(r.values()) for r in stage_rows])

# ---------- DPL30 deep audit ----------
db, block, insts = dbs["30_DPL"]
logic = [r for r in insts.values() if r["logic"] and r["placed"]]
assert len([r for r in logic if r["ne"]]) == 15159, len([r for r in logic if r["ne"]])
ne_area = sum(r["area"] for r in logic if r["ne"])
assert abs(ne_area - 445215.1) < 1.0, ne_area
print("DPL30 NE reproduced:", len([r for r in logic if r["ne"]]), round(ne_area, 1))

for fname, key in [("instance_prefix_ne_vs_total.csv", lambda r: r["org"]),
                   ("master_class_ne_vs_total.csv", lambda r: r["cls"]),
                   ("master_detail_ne_vs_total.csv", lambda r: short(r["master"]))]:
    d = agg(logic, key)
    rows = [[k, v[0], round(v[1], 1), v[2], round(v[3], 1),
             round(100*v[3]/ne_area, 2), round(100*v[3]/v[1], 1) if v[1] else 0]
            for k, v in sorted(d.items(), key=lambda kv: -kv[1][3])]
    write_csv(fname, ["key", "total_n", "total_area_um2", "ne_n", "ne_area_um2",
                      "ne_share_pct", "pct_of_key_area_in_ne"], rows)

# excluded (non-logic) placed in NE
excl = [r for r in insts.values() if not r["logic"] and r["placed"]]
d = agg(excl, lambda r: r["cls"] + "/" + r["org"])
write_csv("excluded_from_headline_ne_vs_total.csv",
          ["key", "total_n", "total_area_um2", "ne_n", "ne_area_um2"],
          [[k, v[0], round(v[1], 1), v[2], round(v[3], 1)]
           for k, v in sorted(d.items(), key=lambda kv: -kv[1][3])])

# drive-strength premium vs _2 version of same family
fam_area = {}
for r in insts.values():
    s = short(r["master"]); fam = re.sub(r"_\d+$", "", s)
    if s.endswith("_2"): fam_area[fam] = r["area"]
prem = defaultdict(lambda: [0, 0.0, 0, 0.0])
for r in logic:
    s = short(r["master"]); fam = re.sub(r"_\d+$", "", s)
    if fam in fam_area and not s.endswith("_2"):
        p = r["area"] - fam_area[fam]
        prem[s][0] += 1; prem[s][1] += p
        if r["ne"]: prem[s][2] += 1; prem[s][3] += p
write_csv("drive_strength_premium_vs_x2.csv",
          ["master", "total_n", "total_premium_um2", "ne_n", "ne_premium_um2"],
          [[k, v[0], round(v[1], 1), v[2], round(v[3], 1)]
           for k, v in sorted(prem.items(), key=lambda kv: -kv[1][3])])

# ---------- hierarchy attribution ----------
def net_module(name):
    if re.fullmatch(r"_\d+_", name) or re.fullmatch(r"net\d+", name): return None
    p = name.split(".")
    if len(p) >= 3 and p[0] == "u_core" and p[1] == "u_soc":
        known = {"u_meter","u_cpu","u_aes","u_trng","g_boot","u_uart","u_spi",
                 "u_lcd","u_rtc","u_relay","u_imem","u_ro"}
        return p[2] if p[2] in known else "u_soc_glue"
    if len(p) >= 3 and p[0] == "u_core" and p[1] in ("u_droop", "cic_v", "cic_i", "cic_n", "u_adc_timing"):
        return p[1]
    if len(p) >= 2 and p[0] == "u_core": return "u_core_io"
    return "top_pad"

# graph: net -> driver inst, sink insts (data pins); inst -> in/out nets
net_label, net_driver, inst_out, inst_in, inst_d = {}, {}, defaultdict(list), defaultdict(list), {}
seed_driver_cls = defaultdict(Counter)
for net in block.getNets():
    nm = net.getName(); mod = net_module(nm)
    net_label[nm] = {mod} if mod else set()
    for it in net.getITerms():
        mt = it.getMTerm(); pin, io, sig = mt.getName(), mt.getIoType(), mt.getSigType()
        if sig in ("POWER", "GROUND"): continue
        iname = it.getInst().getName()
        if io == "OUTPUT":
            net_driver[nm] = iname; inst_out[iname].append(nm)
            if mod and iname in insts:
                seed_driver_cls[mod][insts[iname]["cls"] + "/" + insts[iname]["org"]] += 1
        elif io == "INPUT":
            if pin in ("CLK", "ENA", "RN", "SN"): continue
            inst_in[iname].append(nm)
            if pin == "D": inst_d[iname] = nm
SEQ = {"flop", "latch"}
cell_label = {n: set() for n in insts}
for it in range(200):
    changed = False
    for n, r in insts.items():
        if r["cls"] in ("tap_endcap", "antenna_diode", "io_fill_spacer", "io_pad", "sram_macro"):
            continue
        new = set()
        for nm in inst_out.get(n, []): new |= net_label.get(nm, set())
        if not new <= cell_label[n]:
            cell_label[n] |= new; changed = True
    for n, r in insts.items():
        if len(cell_label[n]) != 1: continue
        lab = next(iter(cell_label[n]))
        targets = [inst_d[n]] if (r["cls"] in SEQ and n in inst_d) else \
                  ([] if r["cls"] in SEQ else inst_in.get(n, []))
        for nm in targets:
            if lab not in net_label.get(nm, set()):
                # never override a preserved seed net of another module:
                # record as shared only if net is anonymous
                if net_module(nm) is None:
                    net_label[nm].add(lab); changed = True
    if not changed:
        print("attribution fixpoint iterations:", it + 1); break

def bucket(n):
    s = cell_label[n]
    return next(iter(s)) if len(s) == 1 else ("shared_multi_module" if s else "unlabelled")
for r in logic: r["module"] = bucket(r["name"])
d = agg(logic, lambda r: r["module"])
rows = [[k, v[0], round(v[1], 1), v[2], round(v[3], 1), round(100*v[3]/ne_area, 2),
         round(100*v[3]/v[1], 1) if v[1] else 0]
        for k, v in sorted(d.items(), key=lambda kv: -kv[1][3])]
write_csv("hierarchy_cone_attribution_ne_vs_total.csv",
          ["module", "total_n", "total_area_um2", "ne_n", "ne_area_um2",
           "ne_share_pct", "pct_of_module_area_in_ne"], rows)

# direct-driver attribution (Mission152 method, for comparison)
direct = {}
for nm, drv in net_driver.items():
    mod = net_module(nm)
    if drv not in direct: direct[drv] = mod if mod else "flat"
for r in logic: r["direct"] = direct.get(r["name"], "no_output_net")
d = agg(logic, lambda r: r["direct"])
write_csv("hierarchy_direct_driver_ne_vs_total.csv",
          ["module_direct_driver_only", "total_n", "total_area_um2", "ne_n", "ne_area_um2",
           "ne_share_pct", "pct_of_module_area_in_ne"],
          [[k, v[0], round(v[1], 1), v[2], round(v[3], 1), round(100*v[3]/ne_area, 2),
            round(100*v[3]/v[1], 1) if v[1] else 0]
           for k, v in sorted(d.items(), key=lambda kv: -kv[1][3])])

# cross-tabs for NE: module x master class, module x origin
for fname, key in [("ne_module_x_master_class.csv", lambda r: (r["module"], r["cls"])),
                   ("ne_module_x_origin.csv", lambda r: (r["module"], r["org"]))]:
    dd = defaultdict(lambda: [0, 0.0, 0, 0.0])
    for r in logic:
        k = key(r); dd[k][0] += 1; dd[k][1] += r["area"]
        if r["ne"]: dd[k][2] += 1; dd[k][3] += r["area"]
    write_csv(fname, ["module", "class_or_origin", "total_n", "total_area_um2", "ne_n", "ne_area_um2"],
              [[k[0], k[1], v[0], round(v[1], 1), v[2], round(v[3], 1)]
               for k, v in sorted(dd.items(), key=lambda kv: -kv[1][3]) if v[3] > 0])

# flop register banks: Q-net leaf stem (deeper than module)
bank = defaultdict(lambda: [0, 0.0, 0, 0.0])
for r in logic:
    if r["cls"] not in SEQ: continue
    qnets = inst_out.get(r["name"], [])
    q = qnets[0] if qnets else "?"
    stem = re.sub(r"\\?\[\d+\\?\]$", "", q)
    k = (r["module"], stem)
    bank[k][0] += 1; bank[k][1] += r["area"]
    if r["ne"]: bank[k][2] += 1; bank[k][3] += r["area"]
write_csv("flop_register_banks_ne_vs_total.csv",
          ["module", "q_net_stem", "total_n", "total_area_um2", "ne_n", "ne_area_um2"],
          [[k[0], k[1], v[0], round(v[1], 1), v[2], round(v[3], 1)]
           for k, v in sorted(bank.items(), key=lambda kv: -kv[1][3]) if v[2] > 0])

# meter sub-hierarchy (only module with depth-4 preserved nets besides boot)
sub = defaultdict(lambda: [0, 0.0, 0, 0.0])
for nm, drv in net_driver.items():
    p = nm.split(".")
    if len(p) >= 5 and p[2] in ("u_meter", "g_boot") and drv in insts and insts[drv]["logic"]:
        r = insts[drv]; k = ".".join(p[:4])
        sub[k][0] += 1; sub[k][1] += r["area"]
        if r["ne"]: sub[k][2] += 1; sub[k][3] += r["area"]
write_csv("meter_boot_subhierarchy_direct_driver.csv",
          ["submodule", "total_n", "total_area_um2", "ne_n", "ne_area_um2"],
          [[k, v[0], round(v[1], 1), v[2], round(v[3], 1)]
           for k, v in sorted(sub.items(), key=lambda kv: -kv[1][3])])

summary = dict(
    ne_area_dpl30=round(ne_area, 1), ne_n_dpl30=len([r for r in logic if r["ne"]]),
    ne_region_area=NE_AREA, ne_occ_pct=round(100*ne_area/NE_AREA, 2),
    target_remove_um2=63400, ne_after_target=round(ne_area-63400, 1),
    occ_after_target_pct=round(100*(ne_area-63400)/NE_AREA, 2),
    logic_total_area=round(sum(r["area"] for r in logic), 1),
    seed_driver_classes={k: dict(v) for k, v in sorted(seed_driver_cls.items())},
    stages=stage_rows)
with open(os.path.join(HERE, "summary.json"), "w") as f:
    json.dump(summary, f, indent=1)
print(json.dumps({k: v for k, v in summary.items() if k not in ("stages", "seed_driver_classes")}, indent=1))
for s in stage_rows: print(s)
