#!/usr/bin/env python3
"""Run the AEIC closed-loop demo and emit registry + artifacts + manifest."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from aeic_loop import agents as A
from aeic_loop.loop import run_loop, manifest

ROOT = Path(__file__).parent
if __name__ == "__main__":
    errs = A.validate_registry()
    assert not errs, errs
    (ROOT / "registry.json").write_text(json.dumps(A.registry_json(), indent=2) + "\n")
    r = run_loop(ROOT / "artifacts")
    checkpoint = {"schema": "aeic-checkpoint/v1", "workstream": "MISSION002-D",
                  "agents": len(A.REGISTRY), "registry_errors": errs,
                  "circuit": r["circuit"], "final_sizing": r["final"],
                  "ngspice_final_status": r["ngspice_final"]["status"],
                  "ngspice_final": r["ngspice_final"]["metrics"],
                  "independent_verify": r["independent_verify"]["verdict"],
                  "physver": r["physver"], "promotion_status": r["promotion"]["status"],
                  "promotion_blockers": r["promotion"]["promotion_blockers"],
                  "sim_budget": r["sim_budget"], "knowledge": r["knowledge"],
                  "stages": [t["stage"] for t in r["trace"]]}
    (ROOT / "artifacts" / "checkpoint.json").write_text(json.dumps(checkpoint, indent=2) + "\n")
    print(json.dumps(checkpoint, indent=2))
    manifest(ROOT)
