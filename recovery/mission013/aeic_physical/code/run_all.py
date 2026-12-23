#!/usr/bin/env python3
"""MISSION013 aeic_physical: regenerates results.json,
BLOCKER_REGISTER_DRAFT.json, knowledge_registry.json deterministically
from mission012 artifacts. 0 sims, no push."""
import json
from pathlib import Path
import agents013 as A

HERE = Path(__file__).resolve().parent.parent          # aeic_physical/
M012 = HERE.parents[1] / "mission012"                   # recovery/mission012


def blocker_draft():
    reg = json.loads((M012 / "BLOCKER_REGISTER.json").read_text())
    by = {b["id"]: b for b in reg["blockers"]}
    upd = {
     "SM-P0-ADC-20MV": (
       "012: PGA gain 8.000 measured; nd est 0.527uV tt / 0.642 ss125, "
       "SNDR20 est 86.6/85.4dB stationary-PSD estimate (011 85.8 rescale "
       "refuted); fnoicor=1 nd 0.714uV SNDR est 84.7 FAIL; digital servo "
       "FAIL as drawn (intrinsic chop drift 514uV/us, correction every "
       "0.19us); MOS chop in PGA drift -44mV/cycle FAIL. "
       "CHOPPED_NOISE_BLOCKED/SNDR_NOT_QUALIFIED retained.",
       "drift compensation / continuous sign-safe servo, cyclostationary "
       "noise method, sensor scaling freeze (owner); 85dB preserved"),
     "SM-P0-FLICKER": (
       "012: PGA tt fnoicor=1 inoise@102.4k 21.79nV/rtHz, nd est 0.714uV "
       ">0.684 max, SNDR20 est 84.7dB FAIL (flicker significant even at "
       "chop frequency). Prior: 78.5-78.7dB, k<=1.320, f1 3.38x.",
       "foundry model query S1 reserved; chop/flicker mitigation if mandated"),
     "SM-P0-CHOP-COLD": (
       "012: MOS TG switches FAIL catastrophic both sizes (tt large "
       "-12.44mV, ff-40 -21.30mV, ss-40 +132.4mV settling collapse, tt "
       "small +19.76mV sign flip) - 011 ideal-switch all-corner PASS NOT "
       "realizable as drawn. Poly-R +-20% worst-direction PASS (assumed "
       "envelope). MC draws PASS but shift 89-169uV > ff-40 margin 66uV, "
       "yield NOT qualified. inI1.5 -18% power PASS 3 corners, ss-40 "
       "margin 26uV binding (< MC shift magnitude).",
       "P0 switch architecture redesign (dummy/bootstrap/bottom-plate/"
       "level-shift/input-only chop/edge-rate) bounded screen; MC n>=30 "
       "ff-40/ss-40; inI1.5 ss125/ff125 completion"),
     "SM-P0-AFE-AREA": (
       "012 Option C 1650x275: total 412.886k (PGAx1 MOS-Cl), usable "
       "margin +7.864k (1.9%), reserve-90% -4.511k FAIL; MIM-Cl usable "
       "-3.136k FAIL; PGAx3 usable -24.136k FAIL. Chopper core drawn "
       "1.269k/ch x3=3.806k inside switches row; remainder 16.194k "
       "level-shift/driver/bootstrap undesigned. Unproven geometry "
       "106.194k = 25.7% of total. Growth budget before usable FAIL "
       "(7.864k) < half the undesigned switches remainder (8.097k). "
       "013 recomputation roll-up consistent. No closure claim.",
       "drawn bandgap/comp/switch-driver cells or keepout renegotiation "
       "(owner); PGA cap technology decision on critical path"),
     "SM-P0-FOUNDRY-DRC": (
       "012: chop_sw_array Magic DRC 0 hier+flat, netgen LVS PASS unique, "
       "PEX cap-only, 1268.8um2/ch, Ron 1.40kohm at stated bias; "
       "KLayout foundry deck BLOCKED again (Heap lost DeepShapeStore "
       "crash, 0.28.16) - cell geometry proven, foundry DRC not.",
       "owner install >=0.30.9 decision (reserved)"),
     "SM-P1-FW-MEM": (
       "012 cap-1 retry RESOLVED integrated size measured 16016B, delta "
       "+1298B, gate margin -1271B FAIL, reserve 368B=2.25% (gate >=10%); "
       "sec_provision 478B measured (011 excluded probe). GET overlay "
       "net est 2224-2294B clears 1271B alone. Exclusions additive: DLMS "
       "glue/session/NOR/bias_valid.",
       "GET-cluster overlay first (own build cap + fail-closed bench), "
       "sec_provision second; crypto overlay only after signing"),
     "SM-P1-SECURITY": (
       "012: sec_provision 478B measured resident cost; crypto cluster "
       "overlay arithmetically clears FW need but DEFERRED (CRC-only "
       "overlay authenticity). Authenticated boot still not built.",
       "ROM RoT / overlay signing plan before crypto relocation"),
     "SM-P1-OFFSET-MC": (
       "012 chop MC: 3 foundry-mismatch draws PASS, shift 89-169uV "
       "exceeds ff-40 nominal margin 66uV and inI1.5 ss-40 margin 26uV; "
       "sigma/yield NOT qualified (n=2 tt). Prior C05 sigma 0.720mV "
       "FAIL retained.",
       "MC n>=30 binding corners after switch redesign; PhaseB HOLD"),
    }
    for bid, (measured, nxt) in upd.items():
        by[bid]["measured"] = measured
        by[bid]["next"] = nxt
    by["SM-P0-CHOP-COLD"]["children"] = [{
        "id": "SM-P0-CHOP-COLD.MOS-SWITCH", "status": "FAIL",
        "discovered": "MISSION012",
        "measured": "MOS TG both sizes FAIL, sign flip with size "
                    "(Ron/settling vs charge injection); ideal-switch "
                    "PASS not realizable as drawn",
        "next": "switch architecture redesign screen (P0)"}]
    by["SM-P0-ADC-20MV"]["children"].append({
        "id": "SM-P0-ADC-20MV.SERVO-DRIFT", "status": "FAIL",
        "discovered": "MISSION012",
        "measured": "intrinsic chop drift 514uV/us tt (385 ff125) "
                    "dominates leakage 10uV/us; servo correction every "
                    "0.19us needed, digital servo FAIL as drawn",
        "next": "drift compensation / continuous servo / larger Cf / "
                "lower fchop"})
    reg["mission"] = "MISSION013-DRAFT"
    reg["workstream"] = "aeic_physical"
    reg["note"] = ("013 draft from 012 register (heads smart 4495f2f / "
                   "AEIC cd2b23a verified remote): MOS chop switch FAIL, "
                   "PGA servo drift FAIL, FW integrated 16016B measured, "
                   "AFE reserve-90% FAIL, chop cell DRC/LVS PASS cell "
                   "only. 12 parents open 0 retired. Reserved preserved. "
                   "DRAFT - parent reconciles parallel 013 workstreams "
                   "before promotion; do not double-count children.")
    reg["counts"] = {
        "start_parents": 12, "new_parents": 0, "retired_parents": 0,
        "open_parents": 12,
        "open_children": 3, "corrected_children": 2,
        "children_detail": "open: PSEUDO-RF (009), MOS-SWITCH (012), "
                           "SERVO-DRIFT (012); corrected: HEX-PAD, "
                           "PACK-TAIL",
        "note": "12 + 0 - 0 = 12 parents; no parent retired in 012/013 "
                "evidence - every 012 result either retained a FAIL or "
                "scoped a PASS to cell/estimate level."}
    return reg


def knowledge():
    reg = json.loads((M012 / "aeic/code/knowledge_registry.json")
                     .read_text())
    by = {e["id"]: e for e in reg["entries"]}
    # invalidation conditions triggered by 012 evidence: lifecycle update
    by["KB-CHOP-001"]["status"] = "INVALIDATED_AS_REALIZABLE_IDEAL_ONLY"
    by["KB-CHOP-001"]["statement"] += (
        " [013: invalidation triggered - MOS TG switches FAIL both "
        "sizes 012; diode-nb result stands only as ideal-switch "
        "schematic evidence, see KB-CHOP-003.]")
    by["KB-PGA-003"]["statement"] += (
        " [013: nd est superseded by 012 measured-gain estimate "
        "0.527uV tt, see KB-PGA-005; SNDR still NOT qualified.]")
    new = [
     {"id": "KB-CHOP-003", "title": "MOS TG chop switches fail both sizes; sign flip = Ron/injection tradeoff",
      "statement": "TG large (n20/p40) D tt -12.44mV ff-40 -21.30 ss-40 +132.4 (settling collapse); small (n5/p10) tt +19.76mV. Sign flip with size, corner spread rules out tt-tuned crossing. 011 all-corner PASS was ideal-switch only.",
      "evidence": "mission012/analog/report.md s1, results_chop_mos*.json",
      "status": "MEASURED_NEGATIVE",
      "applicability_limits": ["assumed TG sizing, bulks to rails, rail-to-rail gates", "no clock driver/dummy/compensation", "integrator SC switches still ideal ron20"],
      "invalidation": "redesigned switch architecture passing |D|<=500uV all corners with MOS switches + MC",
      "reuse": "DiagnosisAgent013 mos_chop_switch; require ideal control + two sizes before any chop PASS claim"},
     {"id": "KB-CHOP-004", "title": "Chop MC shift exceeds nominal margin; favourable draws do not qualify yield",
      "statement": "Foundry mismatch draws PASS (tt +92/+18 vs nominal +187, ff-40 +345 vs +434) but shift 89-169uV > ff-40 margin 66uV and > inI1.5 ss-40 margin 26uV. n=2 tt, sigma/yield not qualified. inI1.5 -18% power PASS 3 corners is Pareto only if MC confirms ss-40.",
      "evidence": "mission012/analog/report.md s3-s4",
      "status": "MEASURED_SENSITIVITY_NOT_YIELD",
      "applicability_limits": ["ideal switches", "3 draws, seeds 12345/777", "poly-R +-20% PASS is assumed envelope, not foundry model"],
      "invalidation": "MC n>=30 at ff-40/ss-40 with sigma + worst-case inside margin",
      "reuse": "DiagnosisAgent013 mc_margin; VerificationAgent013 yield_qualified"},
     {"id": "KB-PGA-004", "title": "Intrinsic chop drift dominates PGA leakage; digital servo interval 0.19us",
      "statement": "Out drift +5.02mV/chop-cycle tt = 514uV/us (514pA equiv into Cf1p, chopped input bias ~Cg*2*Vos*fchop), 385uV/us ff125. Injected leakage 10pA (10uV/us) negligible; 011 leakage framing superseded. Tracking to <100uV needs correction every 0.19us. Reset startup PASS (ideal switch, railed IC recovers cycle 1). MOS chop in PGA: drift -44mV/cycle FAIL.",
      "evidence": "mission012/analog/report.md s6",
      "status": "MEASURED_NEGATIVE",
      "applicability_limits": ["ideal chop/reset switches except MOS variant", "base bias nb 1.231V, not inI2/diode", "102.4kHz chop"],
      "invalidation": "drift-compensated/continuous servo holding disturbance budget at practical update rate in tran",
      "reuse": "DiagnosisAgent013 pga_servo_drift; budget servo interval = disturbance/drift before proposing update rate"},
     {"id": "KB-PGA-005", "title": "PGA gain 8.000 measured; noise rescale refuted; fnoicor=1 still FAILs estimate",
      "statement": "Cs8/Cf1/Csv0.25 gain 8.000 flat 1Hz-5kHz measured. nd est 0.527uV tt (SNDR20 est 86.6dB), 0.642 ss125 (85.4), fnoicor=1 0.714uV (84.7 FAIL >0.684 max). 011 0.603/85.8 rescale refuted: inoise already input-referred, Cf changes noise/signal gain ratio only +2.7%. Stationary PSD estimate; CHOPPED_NOISE_BLOCKED, SNDR_NOT_QUALIFIED.",
      "evidence": "mission012/analog/report.md s5",
      "status": "MEASURED_GAIN_PLUS_ESTIMATE",
      "applicability_limits": ["stationary PSD, not cyclostationary", "Rf 10Tohm DC model", "sv AC ground"],
      "invalidation": "PSS/PNoise or tran-noise contradicting estimate; foundry fnoicor clarification",
      "reuse": "VerificationAgent013 sndr_qualified; never rescale input-referred noise by signal-gain correction"},
     {"id": "KB-AFE-001", "title": "Option C AFE: usable packs 1.9% only for PGAx1 MOS-Cl; reserve FAIL; growth budget < undesigned remainder/2",
      "statement": "Total 412.886k vs usable 420.75k (+7.864k) / reserve90 408.375k (-4.511k FAIL); MIM-Cl usable -3.136k, PGAx3 -24.136k. Unproven geometry 106.194k = 25.7% (bandgap 75 + comp 15 + switches remainder 16.194). Chopper core drawn 3.806k inside switches row. Switches remainder +50% alone breaks usable (-0.233k).",
      "evidence": "mission012/physical_fw/report.md s3, evidence/afe_ledger.json; 013 recomputation",
      "status": "LEDGER_RECOMPUTED_NO_CLOSURE",
      "applicability_limits": ["nominal rows, several [E]/[U]", "routing/guard 25% assumed", "north-edge DRT impact unknown"],
      "invalidation": "drawn cells for bandgap/comp/drivers replacing [U] rows, or owner keepout change",
      "reuse": "agents013.afe_fit_status; VerificationAgent013 fit_claim with unproven-fraction guard"},
     {"id": "KB-FW-001", "title": "FW integrated size measured 16016B; arithmetic shortfall understated excluded cost",
      "statement": "Baseline 14718B + authz/audit/keychange/sec_provision = 16016B measured (delta +1298, sec_provision alone 478B), gate margin -1271B, reserve 2.25% vs >=10%. 011 arithmetic 811B shortfall understated because excluded probe was unmeasured. GET overlay net est 2224-2294B clears alone; crypto overlay deferred (CRC-only authenticity).",
      "evidence": "mission012/physical_fw/report.md s1",
      "status": "MEASURED",
      "applicability_limits": ["clang 23.1.8, production flags incl -flto", "DLMS glue/session/NOR/bias_valid still excluded and additive"],
      "invalidation": "overlay build measuring net recovery + fail-closed bench",
      "reuse": "VerificationAgent013 fw_reserve; measure excluded probes before quoting shortfall arithmetic"},
     {"id": "KB-LAY-001", "title": "Chop switch array cell DRC/LVS clean; geometry proven, chop performance not",
      "statement": "chop_sw_array 4 NMOS x2 W10/L2 + dummies, ABBA centroids asserted: Magic DRC 0 hier+flat, netgen LVS PASS unique, PEX cap-only (12 caps 2.07-10.07fF), 1268.8um2/ch, Ron 1.40kohm at PHI=3.3/INP=1.65/body VSS. KLayout foundry BLOCKED (heap crash). No TG/PMOS, drivers, bootstrap or injection compensation; W10/L2 not Ron-optimized vs a chop spec (none booked).",
      "evidence": "mission012/physical_fw/report.md s2, evidence/layout/",
      "status": "MEASURED_CELL_ONLY",
      "applicability_limits": ["NMOS-only core", "cap-only PEX, no extracted R", "Ron at stated bias only; injection/Ron modulation unmeasured"],
      "invalidation": "redesigned switch cell (012 analog FAIL) superseding geometry; KLayout deck completing",
      "reuse": "VerificationAgent013 drc_pass deck-scope check; cell PASS never promotes block PASS"},
    ]
    reg["entries"].extend(new)
    reg["schema"] = "aeic-knowledge-registry/2"
    return reg


def main():
    diag, ver = A.DiagnosisAgent013(), A.VerificationAgent013()
    seeded_d = []
    for name, kind, ev, expect in A.SEEDED_DIAGNOSIS:
        r = diag.diagnose(kind, ev)
        seeded_d.append({"case": name, "expected": expect,
                         "got": r.label, "match": r.label == expect,
                         "quantities": r.quantities,
                         "next_experiment": r.next_experiment})
    seeded_c = []
    for claim, expect in A.SEEDED_CLAIMS:
        v = ver.verify(claim)
        seeded_c.append({"claim": claim["claim"], "expected": expect,
                         "got": v.status, "match": v.status == expect,
                         "detail": v.detail})
    ledger = json.loads((M012 / "physical_fw/evidence/afe_ledger.json")
                        .read_text())
    afe = A.afe_fit_status(ledger)
    reg = blocker_draft()
    kb = knowledge()
    (HERE / "BLOCKER_REGISTER_DRAFT.json").write_text(
        json.dumps(reg, indent=1))
    (HERE / "code/knowledge_registry.json").write_text(
        json.dumps(kb, indent=1))
    results = {
        "mission": "MISSION013 aeic_physical workstream",
        "sims_run": 0, "push": "none",
        "remote_heads_verified": {
            "smart-meter-soc": "4495f2f089baa2e14c782cf2d1975bcae64aa43d",
            "ai-analog-engineer-research":
                "cd2b23a21e9a715ece992d2d5a90160af579bdcf",
            "method": "GitHub connector list_commits (read-only), "
                      "both Mission012 checkpoint commits, match task"},
        "seeded_diagnosis_012": seeded_d,
        "seeded_claims_012": seeded_c,
        "holdout": A.holdout(),
        "afe_fit": afe,
        "blocker_register_draft": {
            "parents_open": reg["counts"]["open_parents"],
            "retired": reg["counts"]["retired_parents"],
            "open_children": reg["counts"]["open_children"],
            "corrected_children": reg["counts"]["corrected_children"]},
        "knowledge_registry": {
            "entries": len(kb["entries"]),
            "new_013": [e["id"] for e in kb["entries"][7:]],
            "invalidated": ["KB-CHOP-001 (ideal-only)"]},
        "metrics": {"CPA": "UNKNOWN - no cost-per-accepted-outcome "
                            "baseline; unchanged from 011/012",
                    "sims_avoided": "UNKNOWN - seeded cases are "
                                    "retrospective, not savings",
                    "OOD_learning": "FAIL retained; no learning claim",
                    "production": "NOT approved; reserved gates untouched"},
    }
    (HERE / "results.json").write_text(json.dumps(results, indent=1))
    print(json.dumps({k: results[k] for k in
                      ("seeded_diagnosis_012", "holdout", "afe_fit",
                       "blocker_register_draft", "knowledge_registry")},
                     indent=1))
    print("seeded claims:", [(c["claim"], c["got"], c["match"])
                             for c in seeded_c])


if __name__ == "__main__":
    main()
