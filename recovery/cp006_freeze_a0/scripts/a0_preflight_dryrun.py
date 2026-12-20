#!/usr/bin/env python3
"""CP006 A0 preflight DRY-RUN. READ-ONLY: launches nothing, writes nothing.

Checks every gate that must hold before an owner-authorized A0 launch and
prints the exact would-run plan. Routing is NOT started by this script;
there is deliberately no --launch flag. Exit 0 = dry-run checks pass
(owner-confirmation gate is reported, not bypassed).
"""
import hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXPECTED_AGGREGATE = "7ed375ae2e6b651b436ae0aad8c34db0b257fd69b939fad5a867ad1f800b166f"
BUDGET = [("preflight+hash verify", 15), ("synth/place/CTS/GRT", 105),
          ("DRT iter0", 60), ("DRT iter1", 45), ("evidence capture", 15)]

def sha256(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main() -> int:
    print("A0 PREFLIGHT DRY-RUN - no routing will be launched")
    problems = []

    # Gate 1: freeze hashes unchanged
    man = json.loads((ROOT / "recovery/cp005_digital/rtl_manifest_cp005.json").read_text())
    agg = hashlib.sha256(); diffs = []
    for e in man["entries"]:
        p = ROOT / e["path"]
        if not p.exists() or sha256(p) != e["sha256"]:
            diffs.append(e["path"])
        if e["group"] != "fw_image_not_in_netlist":
            agg.update(f"{e['sha256']}  {e['path']}\n".encode())
    ok = not diffs and agg.hexdigest() == EXPECTED_AGGREGATE
    print(f"[{'PASS' if ok else 'FAIL'}] freeze candidate {man['candidate_id']} "
          f"aggregate={agg.hexdigest()[:12]}... diffs={diffs}")
    if not ok: problems.append("freeze hashes changed - new candidate required")

    # Gate 2: owner confirmation (reported only; absence blocks launch, not dry-run)
    form = ROOT / "recovery/cp006_freeze_a0/OWNER_CONFIRMATION_FORM.md"
    signed = form.exists() and bool(re.search(r"^OWNER DECISION: CONFIRM$", form.read_text(), re.M))
    print(f"[{'PASS' if signed else 'BLOCKED'}] owner freeze confirmation "
          f"({'recorded in form' if signed else 'not recorded - A0 launch prohibited'})")

    # Gate 3: tools present (presence only; qualify_env.sh functional gate runs at launch)
    for name, path in [("librelane", Path.home() / "workspace/tools/pnr-venv/bin/librelane"),
                       ("qualify_env.sh", ROOT / "recovery/cp005_eda/qualify_env.sh"),
                       ("env_init.sh", ROOT / "recovery/env_init.sh"),
                       ("pnr/config.yaml", ROOT / "pnr/config.yaml")]:
        print(f"[{'PASS' if path.exists() else 'FAIL'}] present: {name} ({path})")
        if not path.exists(): problems.append(f"missing {name}")
    try:
        v = subprocess.run([str(Path.home() / "workspace/tools/pnr-venv/bin/librelane"),
                            "--version"], capture_output=True, text=True, timeout=60)
        print(f"       librelane --version: {v.stdout.splitlines()[0] if v.stdout else v.stderr[:80]}")
    except Exception as ex:
        print(f"       librelane --version failed: {ex}"); problems.append("librelane version")

    # Gate 4: resources (informational snapshot at dry-run time)
    du = shutil.disk_usage(ROOT)
    print(f"[INFO] disk free {du.free/1e9:.1f} GB; require >=20 GB free at launch [proposed]")

    # Would-run plan (printed, never executed)
    total = sum(m for _, m in BUDGET)
    print(f"\nWOULD-RUN A0 (only after owner confirmation + qualify_env PASS):")
    print("  run dir: recovery/cp006_routing/A0-<UTC>/ (created at launch, not now)")
    print("  config: byte-copy of frozen pnr/config.yaml, single recorded diff")
    print("          DRT_OPT_ITERS 12 -> 2 (probe cap); frozen original untouched")
    print("  flow:   librelane --pdk-root ~/workspace/pdk --manual-pdk --flow chip")
    print("          (same invocation family as pnr/run_pnr.sh; exact argv recorded)")
    print(f"  fixed wall-clock budget: {total} min hard cap, no extension without")
    print("          new owner authorization:")
    for stage, mins in BUDGET:
        print(f"    - {stage}: {mins} min")
    print("  early-stop: GRT congestion!=0; iter1>=iter0; stage/total cap; crash/restart")
    print("  evidence: evidence.json per template + hashes of config diff, DRC")
    print("            reports, ODB snapshots (post-GRT, post-iter1), logs")

    print("\nDRY-RUN VERDICT:", "PASS (launch still BLOCKED on owner gate)" if not problems
          else f"FAIL {problems}")
    return 0 if not problems else 1

if __name__ == "__main__":
    sys.exit(main())
