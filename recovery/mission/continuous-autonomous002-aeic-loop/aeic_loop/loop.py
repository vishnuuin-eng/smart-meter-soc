"""Closed-loop demo: requirements -> architecture -> equation -> characterization
-> sizing -> simulation -> diagnosis -> optimization -> layout geometry ->
DRC/LVS status -> PEX status -> independent verification -> knowledge.

Circuit: NMOS current mirror, generic Level-1 model (NOT PDK). Each stage
records agent, verdict, evidence label. Failures are written to the failure
DB before fixes. Holdout is hidden from the first optimization; after it
fails, it is disclosed (becomes regression) and a fresh holdout guards the
final candidate. Promotion stays blocked: DRC/LVS/PEX NOT_RUN (no PDK deck).
"""
from __future__ import annotations
import hashlib, json, math, re
from datetime import datetime, timedelta, timezone
from datetime import datetime, timedelta, timezone
from pathlib import Path
from . import agents as A
from .circuit import (PARAMS, REQ, analytic, check, holdout_cases, characterize_lut,
                      layout_geometry, run_ngspice)
from .knowledge import KnowledgeBase
from .promotion import evaluate_candidate, fresh_holdout
from . import execution_control as EC

SIM_BUDGET_CAP = 4  # ngspice runs for the whole demo; unspent expires

def _ngspice_tool(W_um, L_um, outdir, tag):
    metrics, status = run_ngspice(W_um, L_um, outdir, tag)
    return {"metrics": metrics, "status": status}

def _run_ngspice_typed(ctl, binding, W_um, L_um, outdir, tag):
    """MISSION005: sole ngspice path = typed dispatch (durable budget/replay).
    Legacy A.dispatch is proposal-only and must never gate execution."""
    now = datetime.now(timezone.utc)
    req = EC.ActionRequest(
        EC.ActionId.ROUTINE_SIMULATION, EC.Mode.EXECUTION, "aeic-loop-demo",
        frozenset({"aeic_loop_demo"}), SIM_BUDGET_CAP, 1,
        now + timedelta(hours=1), tool_id="run_ngspice",
        tool_fingerprint=binding["tool_fingerprint"],
        artifact_sha256=binding["artifact_sha256"],
        args=(("W_um", W_um), ("L_um", L_um),
              ("outdir", str(outdir)), ("tag", tag)))
    out = ctl.dispatch(req, now=now)["result"]
    return out["metrics"], out["status"]


def _stage(trace, stage, agent, verdict, detail, label):
    trace.append({"stage": stage, "agent": agent, "verdict": verdict,
                  "detail": detail, "evidence_label": label})


def optimize(require_holdout=False):
    """Grid search minimising device area s.t. train (+ optionally disclosed
    holdout) constraints. Returns (best, n_evaluated, n_feasible)."""
    best, n, feas = None, 0, 0
    for L in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0):
        for wl in (12.0, 16.0, 20.0, 25.0, 32.0, 40.0):
            W = wl * L; n += 1
            m = analytic(W, L)
            if check(m, REQ["iout_tol_pct_train"]):
                continue
            if require_holdout and any(v["fails"] for v in holdout_cases(W, L).values()):
                continue
            feas += 1
            if best is None or m["area_um2"] < best["area_um2"]:
                best = m
    return best, n, feas


def independent_verify(log_path, claimed):
    """Independent path: re-parse raw ngspice log, recompute Iout/Rout with
    different extraction points than circuit.run_ngspice, compare to claim.
    Tolerance stated up front: Iout within 1.0 uA, Rout within 20%."""
    text = Path(log_path).read_text(errors="ignore")
    rows = [(float(a), float(b)) for a, b in
            re.findall(r"^\s*\d+\s+([0-9.eE+-]+)\s+(-?[0-9.eE+-]+)\s*$", text, re.M)]
    if len(rows) < 10:
        return {"verdict": "ABSTAIN", "reason": "raw log unparseable [U]"}
    near = lambda v: min(rows, key=lambda x: abs(x[0] - v))[1]
    iout = -near(1.65) * 1e6
    rout = 0.6 / ((-near(1.95) + near(1.35))) / 1000.0
    ok = abs(iout - claimed["iout_uA"]) <= 1.0 and abs(rout / claimed["rout_kohm"] - 1) <= 0.20
    return {"verdict": "PASS" if ok else "FAIL",
            "recomputed_iout_uA": round(iout, 3), "recomputed_rout_kohm": round(rout, 1),
            "claimed_iout_uA": claimed["iout_uA"], "claimed_rout_kohm": claimed["rout_kohm"],
            "tolerance": "Iout 1.0uA, Rout 20% (stated before comparison)",
            "label": "[M] recomputed from raw ngspice log, independent extraction"}


def run_loop(outdir):
    out = Path(outdir); (out / "ngspice").mkdir(parents=True, exist_ok=True)
    trace, kb = [], KnowledgeBase(out / "knowledge")
    sims_spent = 0
    ctl = EC.ExecutionControl(
        out / "auth_store.sqlite", mission_id="aeic-loop-demo",
        mission_scope={"aeic_loop_demo"},
        routine_budget_caps={EC.ActionId.ROUTINE_SIMULATION: SIM_BUDGET_CAP})
    binding = ctl.register_tool(
        "run_ngspice", _ngspice_tool,
        allowed_actions={EC.ActionId.ROUTINE_SIMULATION},
        artifact_path=Path(__file__).parent / "circuit.py")

    # 1 requirements / 2 architecture / 3 equation
    _stage(trace, "requirements", "chief", "INFO",
           {"req": REQ, "note": "demo spec set by workstream, not a customer/regulatory spec [P]"}, "[P]")
    _stage(trace, "architecture", "architecture", "INFO",
           {"chosen": "simple NMOS current mirror",
            "rejected": {"cascode": "higher Rout but headroom/complexity not needed if L scaling meets Rout [E]",
                         "wilson": "extra device, no requirement driving it [E]"}}, "[E]")
    _stage(trace, "equation", "analog", "INFO",
           {"equations": ["Id=0.5*kp*(W/L)*Vov^2*(1+lambda_eff*Vds)",
                          "lambda_eff=lambda0*(1um/L) [P]", "Rout=1/(lambda_eff*Iout)",
                          "dVth_mismatch=Avth/sqrt(W*L) [P]", "gm/ID=2/Vov"],
            "params": PARAMS}, "[P]")
    kb.add({"id": "EQ-MIRROR-001", "kind": "equation", "title": "Square-law mirror + lambda(L) + Pelgrom mismatch",
            "body": {"validity": "strong inversion, generic Level-1 only"},
            "source": "aeic_loop/circuit.py", "evidence_label": "[P]", "status": "active",
            "tags": ["current-mirror", "sizing"], "created_by": "analog"})
    kb.add({"id": "TOPO-MIRROR-001", "kind": "topology", "title": "Simple NMOS current mirror",
            "body": {"devices": 2, "risk": "Rout/mismatch set by L and area"},
            "source": "loop architecture stage", "evidence_label": "[E]", "status": "active",
            "tags": ["current-mirror"], "created_by": "architecture"})

    # 4 characterization
    lut = characterize_lut(out)
    _stage(trace, "characterization", "device", "INFO",
           {"lut_points": len(lut["points"]), "valid_vgs_V": lut["valid_vgs_V"],
            "label": lut["label"]}, "[E]")
    kb.add({"id": "LUT-GMID-001", "kind": "lut", "title": "gm/ID vs Vgs (generic square-law)",
            "body": lut, "source": "aeic_loop/circuit.py characterize_lut",
            "evidence_label": "[E]", "status": "active", "tags": ["gmid"], "created_by": "device"})

    # 5 initial sizing (Vov=0.2 target, L=1) -> 6 sim -> 7 diagnosis
    W0, L0 = 25.0, 1.0
    m0 = analytic(W0, L0)
    _stage(trace, "sizing_initial", "analog", "INFO", m0, "[E]")
    sim0, status0 = _run_ngspice_typed(ctl, binding, W0, L0, out / "ngspice", "initial")
    sims_spent += 1 if status0 == "RAN" else 0
    _stage(trace, "simulation_initial", "sim", "INFO" if status0 == "RAN" else "NOT_RUN",
           {"status": status0, "metrics": sim0}, "[M]" if status0 == "RAN" else "[U]")
    fails0 = check(m0, REQ["iout_tol_pct_train"])
    diag0 = ("lambda_eff too large at L=1um: Rout and Vds-mismatch error both fail; "
             "fix direction = increase L (and area for mismatch), keep W/L near target")
    _stage(trace, "diagnosis_initial", "failure", "FAIL" if fails0 else "PASS",
           {"fails": fails0, "diagnosis": diag0}, "[E]")
    kb.add({"id": "FAIL-MIRROR-L1-001", "kind": "failure",
            "title": "Initial L=1um mirror fails Iout accuracy and Rout",
            "body": {"metrics": m0, "fails": fails0, "diagnosis": diag0,
                     "ngspice": sim0, "ngspice_status": status0},
            "source": "loop initial sizing+sim", "evidence_label": "[M]" if status0 == "RAN" else "[E]",
            "status": "failed", "tags": ["current-mirror", "lambda", "rout"], "created_by": "failure"})

    # 8 optimization round 1 (train only; holdout hidden) -> holdout regression
    best1, n1, feas1 = optimize(require_holdout=False)
    _stage(trace, "optimization_round1_train_only", "opt", "INFO",
           {"best": best1, "candidates_evaluated": n1, "feasible_train": feas1,
            "holdout_shown_to_optimizer": False}, "[E]")
    promo1 = evaluate_candidate(best1["W_um"], best1["L_um"], independent_verdict="ABSTAIN")
    _stage(trace, "holdout_regression_round1", "verify",
           "PASS" if not promo1["holdout_fails"] else "FAIL",
           {"holdout_fails": promo1["holdout_fails"], "status": promo1["status"],
            "note": "promotion blocked by holdout even though train passes"}, "[E]")
    if promo1["holdout_fails"]:
        kb.add({"id": "FAIL-MIRROR-HOLDOUT-001", "kind": "failure",
                "title": "Train-optimal mirror fails hidden holdout (mismatch/lambda)",
                "body": {"candidate": best1, "holdout_fails": promo1["holdout_fails"],
                         "diagnosis": "area too small for Pelgrom mismatch; L too short for lambda corner"},
                "source": "holdout regression", "evidence_label": "[E]", "status": "failed",
                "tags": ["holdout", "mismatch"], "created_by": "failure"})

    # 8b optimization round 2 (holdout disclosed -> regression set)
    best2, n2, feas2 = optimize(require_holdout=True)
    _stage(trace, "optimization_round2_holdout_disclosed", "opt", "INFO",
           {"best": best2, "candidates_evaluated": n2, "feasible_train_plus_disclosed_holdout": feas2,
            "note": "disclosed holdout is now regression, no longer unseen; fresh holdout guards final"}, "[E]")

    # 6b final sim + 12 independent verify
    sim2, status2 = _run_ngspice_typed(ctl, binding, best2["W_um"], best2["L_um"], out / "ngspice", "final")
    sims_spent += 1 if status2 == "RAN" else 0
    _stage(trace, "simulation_final", "sim", "INFO" if status2 == "RAN" else "NOT_RUN",
           {"status": status2, "metrics": sim2, "analytic": best2}, "[M]" if status2 == "RAN" else "[U]")
    if status2 == "RAN":
        iv = independent_verify(out / "ngspice" / sim2["log"], sim2)
    else:
        iv = {"verdict": "ABSTAIN", "reason": f"ngspice {status2}; behavioural analytic only [E]"}
    _stage(trace, "independent_verify", "verify", iv["verdict"], iv, "[M]" if status2 == "RAN" else "[U]")

    # 9 layout geometry / 10-11 physver honest status
    geom = layout_geometry(best2["W_um"], best2["L_um"])
    (out / "layout.json").write_text(json.dumps(geom, indent=2) + "\n")
    _stage(trace, "layout_geometry", "layout", "CONDITIONAL",
           {k: geom[k] for k in ("pattern", "bbox_um", "bbox_area_um2", "toy_spacing_check")}, "[E]")
    kb.add({"id": "LAYOUT-ABBA-001", "kind": "layout_pattern", "title": "ABBA common-centroid mirror fingers (toy)",
            "body": {"bbox_um": geom["bbox_um"], "toy_spacing_check": geom["toy_spacing_check"]},
            "source": "aeic_loop/circuit.py layout_geometry", "evidence_label": "[E]",
            "status": "active", "tags": ["common-centroid", "matching"], "created_by": "layout"})
    physver = {k: geom[k] for k in ("drc_status", "lvs_status", "pex_status")}
    _stage(trace, "drc_lvs", "physver", "NOT_RUN",
           {"drc_status": geom["drc_status"], "lvs_status": geom["lvs_status"],
            "reason": "no PDK deck in this demo; toy spacing check is not DRC"}, "[U]")
    _stage(trace, "pex", "physver", "NOT_RUN",
           {"pex_status": geom["pex_status"], "reason": "no extracted layout / PDK deck"}, "[U]")

    # 13 promotion gate + knowledge
    promo = evaluate_candidate(best2["W_um"], best2["L_um"], physver=physver,
                               independent_verdict=iv["verdict"])
    _stage(trace, "promotion_gate", "audit", "BLOCKED" if not promo["promotable"] else "PASS",
           {"status": promo["status"], "blockers": promo["promotion_blockers"],
            "fresh_holdout_fails": promo["fresh_holdout_fails"]}, "[E]")
    kb.add({"id": "LESSON-MIRROR-001", "kind": "lesson",
            "title": "Train-optimal sizing failed holdout; L+area, not W/L, was the fix",
            "body": {"initial": m0, "round1": best1, "final": best2,
                     "final_status": promo["status"], "blockers": promo["promotion_blockers"]},
            "source": "closed loop demo", "evidence_label": "[E]", "status": "active",
            "tags": ["holdout", "current-mirror"], "created_by": "learning"})
    kb_summary = kb.write()
    _stage(trace, "knowledge", "knowledge", "INFO", kb_summary, "[M]")

    result = {"circuit": "NMOS simple current mirror (generic Level-1, NOT PDK)",
              "requirements": REQ, "params": PARAMS, "trace": trace,
              "initial": m0, "round1_best": best1, "final": best2,
              "ngspice_initial": {"status": status0, "metrics": sim0},
              "ngspice_final": {"status": status2, "metrics": sim2},
              "independent_verify": iv, "layout": {k: v for k, v in geom.items() if k != "rectangles"},
              "physver": physver, "promotion": promo,
              "sim_budget": {"cap": SIM_BUDGET_CAP, "spent": sims_spent,
                             "unspent_expires": SIM_BUDGET_CAP - sims_spent},
              "knowledge": kb_summary}
    (out / "loop_trace.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def manifest(root):
    root = Path(root)
    lines = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.name != "MANIFEST.sha256":
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}")
    (root / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    return lines
