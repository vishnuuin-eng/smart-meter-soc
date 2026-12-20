#!/usr/bin/env python3
"""CP002-05: parse preserved DRT evidence only. No routing launched.
Baseline: iter4=259 preserved; 231@iter5 UNVERIFIED (not in any file)."""
import collections, hashlib, json, os, re, sys
METER = os.path.expanduser(
    "~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter")
RUN = os.path.join(METER, "pnr/runs/RUN_2026-12-19_20-23-14")
DRT = os.path.join(RUN, "44-openroad-detailedrouting")

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def parse_rpt(path):
    txt = open(path, errors="replace").read()
    blocks = re.findall(
        r"violation type: (.+)\n\s+srcs: (.+)\n\s+bbox = \(([\d.]+), ([\d.]+)\) - "
        r"\(([\d.]+), ([\d.]+)\) on Layer (\w+)", txt)
    types, layers, zones, nets = (collections.Counter() for _ in range(4))
    vddvss = obstruction = 0
    for typ, srcs, x1, y1, x2, y2, layer in blocks:
        types[typ.strip()] += 1; layers[layer] += 1
        cx, cy = (float(x1)+float(x2))/2, (float(y1)+float(y2))/2
        if cy < 600: zones["south_y<600"] += 1
        if 575 <= cy <= 590: zones["keepout_edge_y575-590"] += 1
        if cx > 2669: zones["east_x>2669"] += 1
        if cx > 2666 and cy > 2666: zones["NE_tile"] += 1
        if cy >= 600 and cx <= 2669: zones["interior/other"] += 1
        if "VDD" in srcs or "VSS" in srcs: vddvss += 1
        if "obstruction" in srcs: obstruction += 1
        for n in re.findall(r"net:([^\s]+)", srcs): nets[n] += 1
    return {"count": len(blocks), "types": dict(types), "layers": dict(layers),
            "zones": dict(zones), "vdd_vss": vddvss, "obstruction_src": obstruction,
            "unique_nets": len(nets), "top_nets": nets.most_common(12)}

log = open(os.path.join(DRT, "openroad-detailedrouting.log"), errors="replace").read()
ends = [int(x) for x in re.findall(r"\[INFO DRT-0199\]\s+Number of violations = (\d+)", log)]
env = open(os.path.join(DRT, "_env.tcl")).read()
def envv(k):
    m = re.search(rf"set ::env\({k}\) (.+)", env); return m.group(1).strip() if m else None
drt_tcl = open(os.path.expanduser(
    "~/workspace/tools/pnr-venv/lib/python3.12/site-packages/librelane/scripts/openroad/drt.tcl")).read()
seed = re.search(r"-or_seed (\d+)", drt_tcl)
out = {
 "run": "RUN_2026-12-19_20-23-14", "step": "44-openroad-detailedrouting",
 "verified_trajectory_drt0199": ends,   # iter0 recheck,1,2,3,4
 "iter4_verified": ends[-1] if ends else None,
 "iter5_231": "UNVERIFIED - absent from preserved log/reports, do not cite as verified",
 "seed_or_seed": int(seed.group(1)) if seed else None,
 "seed_source": "librelane drt.tcl hardcodes -or_seed 42 (M2 'no seed' corrected CP002-05)",
 "drt_threads": envv("DRT_THREADS"), "drt_opt_iters": envv("DRT_OPT_ITERS"),
 "drt_save_snapshots": envv("DRT_SAVE_SNAPSHOTS"),
 "drt_save_drc_report_iters": envv("DRT_SAVE_DRC_REPORT_ITERS"),
 "current_odb": envv("CURRENT_ODB"),
 "netlist_note": "pre-overlay-fetch-mux (5bd) historical; floorplan/density evidence only, not final netlist",
 "hashes_sha256": {os.path.relpath(os.path.join(RUN, p), METER): sha256(os.path.join(RUN, p))
   for p in ["resolved.json", "44-openroad-detailedrouting/config.json",
             "44-openroad-detailedrouting/state_in.json",
             "44-openroad-detailedrouting/openroad-detailedrouting.log",
             "37-openroad-globalrouting/after_grt.guide",
             "40-openroad-repairantennas/1-openroad-diodeinsertion/chip_pads.odb"]},
 "config_yaml_sha256": sha256(os.path.join(METER, "pnr/config.yaml")),
 "reports": {f"iter{i}": parse_rpt(os.path.join(DRT, f"drt-run-0/chip_pads.drc-{i}.rpt"))
             for i in (1, 2, 3, 4)},
}
print(json.dumps(out, indent=1))
