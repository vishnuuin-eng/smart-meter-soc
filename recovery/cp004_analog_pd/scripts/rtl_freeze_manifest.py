#!/usr/bin/env python3
"""CP004: hash the PnR RTL freeze candidate set from pnr/config.yaml.
Read-only wrt rtl/pnr. Output: logs/rtl_freeze_manifest.json + stdout.
A freeze is only real when parent/owner declares these hashes frozen;
this script just makes the candidate set machine-verifiable."""
import hashlib, json, os, re, datetime
ROOT = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter")
cfg = open(os.path.join(ROOT, "pnr/config.yaml")).read()
files = re.findall(r"-\s+dir::\.\./(rtl/[\w.]+\.v)", cfg)
extra = ["pnr/config.yaml", "pnr/chip_pads.sdc", "pnr/chip_top.sdc", "pnr/pdn_cfg.tcl", "pnr/make_config.py"]
entries = []
for rel in files + extra:
    p = os.path.join(ROOT, rel)
    data = open(p, "rb").read()
    entries.append({"path": rel, "size": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "mtime_utc": datetime.datetime.fromtimestamp(os.path.getmtime(p), datetime.timezone.utc).isoformat()})
out = {"generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "preserved_pnr_run": "pnr/runs/RUN_2026-12-19_20-23-14 (synthesis 2026-12-19, pre overlay-mux + pre CIC saturation fix)",
       "entries": entries}
dst = os.path.join(ROOT, "recovery/cp004_analog_pd/logs/rtl_freeze_manifest.json")
json.dump(out, open(dst, "w"), indent=1)
for e in entries:
    print(f"{e['sha256'][:12]} {e['mtime_utc']} {e['size']:7d} {e['path']}")
print("wrote", dst)
