#!/usr/bin/env python3
"""CP006 dry-run freeze verification. READ-ONLY: writes nothing.

Verifies CP005-FREEZE-CANDIDATE-1 manifest hashes against the live tree,
recomputes the aggregate freeze hash, checks the CP005 checkpoint manifest,
and prints the RTL inventory. Exit 0 = all hashes unchanged.
Run from project/meter/:  python3 recovery/cp006_freeze_a0/scripts/verify_freeze.py
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # project/meter
EXPECTED_AGGREGATE = "7ed375ae2e6b651b436ae0aad8c34db0b257fd69b939fad5a867ad1f800b166f"
EXPECTED_CANDIDATE = "CP005-FREEZE-CANDIDATE-1"

def sha256(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()

def main() -> int:
    fails = []
    man_path = ROOT / "recovery/cp005_digital/rtl_manifest_cp005.json"
    man = json.loads(man_path.read_text())
    print(f"candidate_id: {man['candidate_id']}  status: {man['status']}")
    print(f"manifest generated_utc: {man['generated_utc']}  pdk: {man['pdk']}")
    if man["candidate_id"] != EXPECTED_CANDIDATE:
        fails.append("candidate_id mismatch")

    agg = hashlib.sha256()
    groups = {}
    for e in man["entries"]:
        p = ROOT / e["path"]
        groups[e["group"]] = groups.get(e["group"], 0) + 1
        if not p.exists():
            print(f"MISSING {e['path']}"); fails.append(e["path"]); continue
        actual, size = sha256(p), p.stat().st_size
        ok = (actual == e["sha256"] and size == e["size"])
        print(f"{'OK  ' if ok else 'DIFF'} {e['path']} group={e['group']} size={size}")
        if not ok:
            fails.append(e["path"])
        if e["group"] != "fw_image_not_in_netlist":
            agg.update(f"{e['sha256']}  {e['path']}\n".encode())
    print(f"entries: {len(man['entries'])} groups={groups}")
    print(f"aggregate (excl fw image): {agg.hexdigest()}")
    print(f"expected aggregate:        {EXPECTED_AGGREGATE}")
    if agg.hexdigest() != EXPECTED_AGGREGATE:
        fails.append("aggregate mismatch")

    # CP005 checkpoint manifest (67 entries)
    cp5 = ROOT / "recovery/cp005_manifest.sha256"
    n_ok = n_tot = 0
    for line in cp5.read_text().splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        rel = rel.strip().lstrip("*")
        n_tot += 1
        p = ROOT / rel
        if p.exists() and sha256(p) == digest:
            n_ok += 1
        else:
            print(f"CP005-MANIFEST DIFF/MISSING {rel}"); fails.append(rel)
    print(f"cp005_manifest.sha256: {n_ok}/{n_tot} OK")

    # RTL inventory (live tree vs manifest coverage)
    rtl_files = sorted((ROOT / "rtl").glob("*.v"))
    man_rtl = {e["path"] for e in man["entries"] if e["path"].startswith("rtl/")}
    print(f"\nRTL inventory: {len(rtl_files)} files in rtl/, {len(man_rtl)} in manifest")
    for p in rtl_files:
        rel = f"rtl/{p.name}"
        mods = re.findall(r"^module\s+([A-Za-z0-9_]+)", p.read_text(errors="ignore"), re.M)
        grp = next((e["group"] for e in man["entries"] if e["path"] == rel), "NOT_IN_MANIFEST")
        print(f"  {rel:32s} {p.stat().st_size:6d}B {grp:24s} modules={','.join(mods)}")
        if rel not in man_rtl:
            fails.append(f"unmanifested {rel}")

    # Frozen config key values (must match A0 plan; hash above is authoritative)
    cfg = (ROOT / "pnr/config.yaml").read_text()
    for key in ["DESIGN_NAME", "CLOCK_PERIOD", "DIE_AREA", "CORE_AREA",
                "PL_TARGET_DENSITY_PCT", "DESIGN_REPAIR_MAX_SLEW_PCT",
                "DESIGN_REPAIR_MAX_CAP_PCT", "MAX_FANOUT_CONSTRAINT",
                "CTS_APPLY_NDR", "GRT_LAYER_ADJUSTMENTS",
                "GRT_ALLOW_CONGESTION", "DRT_OPT_ITERS",
                "DRT_SAVE_DRC_REPORT_ITERS", "PDK"]:
        m = re.search(rf"^{key}:\s*(.+)$", cfg, re.M)
        print(f"config {key} = {m.group(1).strip() if m else 'NOT FOUND'}")
    print(f"config SRAM macro instances (location: lines): {cfg.count('location:')}")

    print("\nVERDICT:", "PASS - freeze candidate unchanged" if not fails
          else f"FAIL - {len(fails)} problem(s): {fails}")
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main())
