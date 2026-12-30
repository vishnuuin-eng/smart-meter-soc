#!/usr/bin/env python3
"""Mission143 PDN-only harness: rerun LibreLane GeneratePDN step on the
Mission138 pre-PDN odb (step19 tap/endcap output, read-only) with a
candidate pdn_cfg + PDN obstructions, without touching mission138 run.
Usage: pdn_harness.py <tag> <pdn_cfg.tcl> [obs|noobs]
"""
import os, re, sys, json, collections, subprocess
import odb

HERE = os.path.dirname(os.path.abspath(__file__))
R138 = os.path.join(HERE, "../../mission138_fullchip_pnr/trial/pnr/runs/RUN138_B137")
VENV = os.path.expanduser("~/workspace/tools/pnr-venv")
SCRIPTS = os.path.join(VENV, "lib/python3.12/site-packages/librelane/scripts")

ANALOG = (380.0, 380.0, 2726.1, 1190.0)
EFUSE = (1780.0, 2530.0, 2244.46, 2895.82)
MACROS = [(380 + 313.3 * c, 1230 + 555.81 * r) for c in range(6) for r in range(2)]

def pdn_obstructions():
    """(layer, llx, lly, urx, ury) um. Analog+eFuse: rail/vert/horiz layers.
    SRAM: Metal1 only over full macro (clip rail fragments; M4/M5 macro
    straps and M3 edge tabs must stay)."""
    obs = []
    for layer in ("Metal1", "Metal4", "Metal5"):
        obs.append((layer, *ANALOG))
        obs.append((layer, *EFUSE))
    # No SRAM obstructions: rows/straps are already trimmed over
    # macros, and PSM counts VSS Metal1 pin shapes overlapping an
    # obstruction as shorts (measured iter3, 90 entries).
    return obs

def region(x, y):
    if ANALOG[0] <= x <= ANALOG[2] and ANALOG[1] <= y <= ANALOG[3]:
        return "analog_env"
    if EFUSE[0] <= x <= EFUSE[2] and EFUSE[1] <= y <= EFUSE[3]:
        return "efuse"
    for mx, my in MACROS:
        if mx <= x <= mx + 301.3 and my <= y <= my + 515.81:
            return "sram_macro"
    if x < 380 or x > 2920 or y < 380 or y > 2920:
        return "pad_ring"
    if 1230 <= y <= 2301.62 and 380 <= x <= 2247.8:
        return "sram_channel"
    return "digital_open"

def parse_rpt(path):
    txt = open(path).read()
    entries = re.findall(
        r"violation type: (.+)\n\tsrcs: (.+)\n\tbbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\) on Layer (\S+)",
        txt)
    c = collections.Counter()
    for typ, srcs, x1, y1, x2, y2, layer in entries:
        c[(typ, region(float(x1), float(y1)), layer)] += 1
    return entries, c

def main():
    tag, cfg = sys.argv[1], os.path.abspath(sys.argv[2])
    use_obs = len(sys.argv) < 4 or sys.argv[3] != "noobs"
    out = os.path.join(HERE, "pdn_trial", tag)
    os.makedirs(out, exist_ok=True)
    # input odb = step19 + obstructions
    db = odb.dbDatabase.create()
    odb.read_db(db, os.path.join(R138, "19-openroad-tapendcapinsertion/chip_pads.odb"))
    block, tech = db.getChip().getBlock(), db.getTech()
    dbu = tech.getDbUnitsPerMicron()
    if use_obs:
        for layer, x1, y1, x2, y2 in pdn_obstructions():
            odb.dbObstruction_create(block, tech.findLayer(layer),
                                     int(x1 * dbu), int(y1 * dbu), int(x2 * dbu), int(y2 * dbu))
    in_odb = os.path.join(out, "in.odb")
    odb.write_db(db, in_odb)
    # env from mission138 step21, redirected
    env_tcl = open(os.path.join(R138, "21-openroad-generatepdn/_env.tcl")).read()
    env_tcl = re.sub(r"set ::env\(CURRENT_ODB\) .*", f"set ::env(CURRENT_ODB) {in_odb}", env_tcl)
    env_tcl = re.sub(r"set ::env\(PDN_CFG\) .*", f"set ::env(PDN_CFG) {cfg}", env_tcl)
    for var, fn in [("SAVE_ODB", "chip_pads.odb"), ("SAVE_DEF", "chip_pads.def"),
                    ("SAVE_SDC", "chip_pads.sdc"), ("SAVE_NL", "chip_pads.nl.v"),
                    ("SAVE_PNL", "chip_pads.pnl.v")]:
        env_tcl = re.sub(rf"set ::env\({var}\) .*", f"set ::env({var}) {out}/{fn}", env_tcl)
    env_path = os.path.join(out, "_env.tcl")
    open(env_path, "w").write(env_tcl)
    env = dict(os.environ, _TCL_ENV_IN=env_path, SCRIPTS_DIR=SCRIPTS, STEP_DIR=out)
    cmd = [os.path.join(VENV, "bin/openroad"), "-exit", "-no_splash",
           os.path.join(HERE, "pdn_trial.tcl")]
    print("CMD:", " ".join(cmd), f"(_TCL_ENV_IN={env_path} STEP_DIR={out})")
    with open(os.path.join(out, "pdn.log"), "w") as log:
        rc = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    print("openroad rc", rc)
    summary = {}
    for net in ("VDD", "VSS", "AVDD", "AVSS"):
        p = os.path.join(out, f"{net}-grid-errors.rpt")
        if not os.path.exists(p):
            continue
        entries, c = parse_rpt(p)
        summary[net] = {"entries_capped": len(entries),
                        "by_type_region_layer": {str(k): v for k, v in sorted(c.items())}}
        print(net, "entries(capped 10k/type)", len(entries))
        for k, v in c.most_common():
            print("  ", k, v)
    # sbox census + AVDD separation check on output odb
    db2 = odb.dbDatabase.create()
    odb.read_db(db2, os.path.join(out, "chip_pads.odb"))
    b2, t2 = db2.getChip().getBlock(), db2.getTech()
    dbu2 = t2.getDbUnitsPerMicron()
    for netname in ("VDD", "VSS", "AVDD", "AVSS"):
        net = b2.findNet(netname)
        if not net:
            print(netname, "MISSING"); summary[netname + "_net"] = None; continue
        lc = collections.Counter(); in_analog = collections.Counter(); in_efuse = 0
        for sw in net.getSWires():
            for b in sw.getWires():
                l = b.getTechLayer()
                if not l:
                    continue
                lc[l.getName()] += 1
                cx, cy = (b.xMin() + b.xMax()) / 2 / dbu2, (b.yMin() + b.yMax()) / 2 / dbu2
                if ANALOG[0] < cx < ANALOG[2] and ANALOG[1] < cy < ANALOG[3]:
                    in_analog[l.getName()] += 1
                if EFUSE[0] < cx < EFUSE[2] and EFUSE[1] < cy < EFUSE[3]:
                    in_efuse += 1
        info = {"iterms": len(net.getITerms()), "sboxes_by_layer": dict(lc),
                "sbox_centres_in_analog": dict(in_analog), "sbox_centres_in_efuse": in_efuse}
        summary[netname + "_net"] = info
        print(netname, info)
    for instname in ("u_pad_avdd", "u_pad_avss"):
        inst = b2.findInst(instname)
        terms = {it.getMTerm().getName(): (it.getNet().getName() if it.getNet() else None)
                 for it in inst.getITerms()}
        summary[instname] = terms
        print(instname, terms)
    json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1)
    print("wrote", out)

if __name__ == "__main__":
    main()
