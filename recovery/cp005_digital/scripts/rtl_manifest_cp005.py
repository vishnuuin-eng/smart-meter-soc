#!/usr/bin/env python3
"""CP005 RTL freeze-candidate manifest: SHA256 per file.
Covers every rtl/*.v (flagging config.yaml VERILOG_FILES membership),
PnR config/constraints, and (separately labelled) fw image.
Diff vs CP004 manifest included. Writes JSON + .sha256 in cp005_digital/."""
import hashlib, json, os, datetime, glob
ROOT = os.path.expanduser(
    "~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter")
OUT = os.path.join(ROOT, "recovery/cp005_digital")

config_rtl = []
for line in open(os.path.join(ROOT, "pnr/config.yaml")):
    line = line.strip()
    if line.startswith("- dir::../rtl/"):
        config_rtl.append("rtl/" + line.split("/")[-1])

def entry(path, group):
    full = os.path.join(ROOT, path)
    data = open(full, "rb").read()
    return {"path": path, "group": group, "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "mtime_utc": datetime.datetime.fromtimestamp(
                os.path.getmtime(full), datetime.timezone.utc).isoformat()}

entries = []
for p in sorted(glob.glob(os.path.join(ROOT, "rtl/*.v"))):
    rel = "rtl/" + os.path.basename(p)
    entries.append(entry(rel, "rtl_in_pnr_config" if rel in config_rtl
                         else "rtl_not_in_pnr_config"))
for p in ["pnr/config.yaml", "pnr/chip_pads.sdc", "pnr/chip_top.sdc",
          "pnr/pdn_cfg.tcl", "pnr/make_config.py"]:
    entries.append(entry(p, "pnr_config_constraints"))
entries.append(entry("fw/soc_fw.bin", "fw_image_not_in_netlist"))

cp004 = {e["path"]: e["sha256"] for e in json.load(open(os.path.join(
    ROOT, "recovery/cp004_analog_pd/logs/rtl_freeze_manifest.json")))["entries"]}
diff = [{"path": e["path"],
         "status": "SAME" if cp004.get(e["path"]) == e["sha256"]
                   else ("NEW" if e["path"] not in cp004 else "DIFF")}
        for e in entries]

manifest = {
    "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "candidate_id": "CP005-FREEZE-CANDIDATE-1",
    "status": "CANDIDATE ONLY - freeze confirmation is owner gate, not declared",
    "pdk": "gf180mcuD rev 354ca965b3ea7bc881dc849e27f00d1e1d7a2376",
    "design_name": "chip_pads (pnr/config.yaml), synth smoke top chip_top",
    "entries": entries,
    "diff_vs_cp004_manifest": diff,
}
with open(os.path.join(OUT, "rtl_manifest_cp005.json"), "w") as f:
    json.dump(manifest, f, indent=1)
with open(os.path.join(OUT, "rtl_manifest_cp005.sha256"), "w") as f:
    for e in entries:
        f.write(f"{e['sha256']}  {e['path']}\n")
# Aggregate hash over sorted "sha256 path" lines of freeze-relevant set
agg = hashlib.sha256("".join(
    f"{e['sha256']}  {e['path']}\n" for e in entries
    if e["group"] != "fw_image_not_in_netlist").encode()).hexdigest()
print(f"entries={len(entries)} config_rtl={len(config_rtl)}")
print("diff vs CP004:", [d for d in diff if d["status"] != "SAME"])
print("aggregate_freeze_hash:", agg)
with open(os.path.join(OUT, "logs/rtl_manifest_cp005.log"), "w") as f:
    f.write(f"entries={len(entries)} config_rtl={len(config_rtl)}\n")
    f.write(f"diff_vs_cp004={[d for d in diff if d['status']!='SAME']}\n")
    f.write(f"aggregate_freeze_hash={agg}\n")
