#!/usr/bin/env python3
"""Run MISSION012 AEIC workstream; write ../results.json. 0 sims."""
import itertools, json, math, pathlib, sys
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from agent_contracts import (FailureDiagnosisAgent, ArchitectureAgent,
                            SizingAgent, forward_mirror_id)
import prospective_gate

def holdout():
    """Independent variation: parameter grid disjoint from examples in
    report (muCox/Id/Vov/L/ratio combos never used to tune anything --
    formulas are closed-form; this checks inversion + abstention +
    spec-meet vs a naive fixed-W baseline)."""
    sa = SizingAgent()
    cases = list(itertools.product(
        [3e-6, 17e-6, 55e-6, 210e-6],      # Iout A
        [0.5, 1, 3, 7],                     # ratio
        [0.11, 0.17, 0.26, 0.35],           # Vov
        [0.5, 1.3, 2.7],                    # L um
        [90e-6, 170e-6, 260e-6]))           # muCox
    ok = abst = base_ok = 0
    worst_err = 0.0
    for i_out, ratio, vov, length, mu in cases:
        s = sa.mirror(i_out, ratio, vov, length, mu, lam_per_V=0.04,
                      avt_mV_um=4.0)
        if s.abstain:
            abst += 1; continue
        i_fwd = forward_mirror_id(s.params["W_out_um"], length, vov, mu)
        err = abs(i_fwd - i_out) / i_out
        worst_err = max(worst_err, err)
        ok += err < 0.01                      # rounding of W only
        # naive baseline: fixed W=10um/L=1um device at same Vov
        i_naive = forward_mirror_id(10.0, 1.0, vov, mu)
        base_ok += abs(i_naive - i_out) / i_out < 0.01
    # abstention probes (outside applicability must refuse, not extrapolate)
    probes = [sa.mirror(10e-6, 1, 0.05, 1.0, 170e-6, 0.04, 4.0),   # weak inv
              sa.mirror(10e-6, 1, 0.2, 0.18, 170e-6, 0.04, 4.0),   # L floor
              sa.mirror(10e-6, 1, 0.2, 1.0, 170e-6, 0.04, 4.0, vds_V=0.2),
              sa.diffpair(20e-6, 0.5, 1.0, 170e-6, 4.0)]          # Vov high
    dp = sa.diffpair(36e-6, 0.19, 1.7, 140e-6, 3.5)
    return {"mirror_holdout_cases": len(cases), "agent_spec_meet": ok,
            "naive_fixedW_spec_meet": base_ok, "abstained_in_grid": abst,
            "worst_forward_err_frac": round(worst_err, 6),
            "abstention_probes_refused": f"{sum(p.abstain for p in probes)}/4",
            "diffpair_example": dp.to_dict(),
            "note": "analytic square-law inversion check; NOT transistor "
                    "sim, NOT learning/OOD evidence"}

def main():
    findings, metrics = prospective_gate.run()
    diag = FailureDiagnosisAgent(); arch = ArchitectureAgent()
    reg = json.loads((HERE / "knowledge_registry.json").read_text())
    results = {
        "mission": "MISSION012 AEIC learning workstream",
        "sims_run": 0, "push": "none",
        "context_011": "gate 6/6 defects, 7/7 controls, 0/9 FP; "
                       "learning interpolation significant, OOD FAIL (retained)",
        "prospective_gate": {"findings": findings, "metrics": metrics},
        "diagnosis_examples": {
            "chop_bias_tracking": diag.diagnose("chop_offset", {
                "base_uV": -1157, "zero_sig_uV": -1100, "chop_off_uV": -50,
                "stiff_bias_uV": -318}).to_dict(),
            "servo_ldc": diag.diagnose("servo_gain", {
                "loop_sign_measured": 1, "dc_path_model": "Ldc",
                "peaking": True}).to_dict(),
            "startup_undefined": diag.diagnose("startup_rail", {
                "reset_state_known": False,
                "leakage_injected_A": 1e-12}).to_dict(),
            "abstain_missing_ablation": diag.diagnose(
                "chop_offset", {"base_uV": 400}).to_dict()},
        "architecture": {
            "pga": arch.pga(0.795271, 3.25).to_dict(),
            "nb": arch.nb_strategy({"tt": (1.05, 1.25), "ff-40": (1.163, 1.30),
                                    "ss-40": (0.95, 1.168)}).to_dict()},
        "sizing_holdout": holdout(),
        "knowledge_registry": {"entries": len(reg["entries"]),
                               "ids": [e["id"] for e in reg["entries"]],
                               "all_have_limits": all(
                                   e["applicability_limits"] and e["invalidation"]
                                   for e in reg["entries"])},
        "metrics": {"CPA": "UNKNOWN", "sims_avoided": "UNKNOWN",
                    "OOD_learning": "FAIL retained from 008/011 context; "
                                    "no new learning claim this mission",
                    "production": "NOT approved; reserved gates untouched"},
    }
    out = HERE.parent / "results.json"
    out.write_text(json.dumps(results, indent=1) + "\n")
    print("wrote", out)
    print(json.dumps(metrics, indent=1))
    print(json.dumps(results["sizing_holdout"], indent=1)[:800])

if __name__ == "__main__":
    main()
