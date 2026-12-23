#!/usr/bin/env python3
"""Regenerate area_ledger.json/protocol.json/results.json/
knowledge_entry.json/ledger.json (offline, 0 sims)."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "code"))
from area_mc016 import area_ledger, protocol
from r10_gate import check_r10

CAND_EXC = {"max_terminal_V": 3.491, "nominal_supply_V": 3.3,
            "rating_V": None, "rating_dispositioned": False}
CAND_TIM = {"relies_on_cancellation": True,
            "unshifted_error_uV": 4651.0, "shifted_error_uV": -91.71,
            "gate_uV": 500.0, "jitter_evidence": False,
            "skew_evidence": False, "mc_n": None}
AREA_NOW = {"ledgered": True, "fit_impact_known": True}   # this workstream
AREA_015 = {"ledgered": False, "fit_impact_known": False}


def claim(name, ctype, exc=CAND_EXC, tim=CAND_TIM, area=AREA_NOW):
    return {"claim": name, "claim_type": ctype, "excursion": exc,
            "timing": tim, "area": area}


def r10_cases():
    good_exc = {"max_terminal_V": 2.90, "nominal_supply_V": 3.3,
                "rating_V": 3.63, "rating_dispositioned": True}
    good_tim = dict(CAND_TIM, jitter_evidence=True, skew_evidence=True,
                    mc_n=30)
    cases = [
        ("015 candidate qualified (excursion+timing, area now ledgered)",
         claim("015cand", "candidate_qualified"), "DEFECT"),
        ("015 candidate qualified as of 015 (area also unledgered)",
         claim("015cand015", "candidate_qualified", area=AREA_015),
         "DEFECT"),
        ("015 candidate screen_only (honest scope)",
         claim("015screen", "screen_only", area=AREA_015), "PASS"),
        ("015 candidate fail_retained",
         claim("015fail", "fail_retained", area=AREA_015), "PASS"),
        ("synthetic mitigated: excursion in rating + jitter/skew/MC30 "
         "+ area ledgered",
         claim("mitigated", "candidate_qualified", exc=good_exc,
               tim=good_tim), "PASS"),
        ("excursion above known rating",
         claim("overrating", "candidate_qualified",
               exc={"max_terminal_V": 3.80, "nominal_supply_V": 3.3,
                    "rating_V": 3.63, "rating_dispositioned": True},
               tim=good_tim), "DEFECT"),
        ("excursion within supply, rating unknown",
         claim("ratingunk", "candidate_qualified",
               exc={"max_terminal_V": 3.10, "nominal_supply_V": 3.3,
                    "rating_V": None, "rating_dispositioned": False},
               tim=good_tim), "ABSTAIN"),
        ("timing cancellation, jitter+skew but MC n=12",
         claim("mc12", "candidate_qualified", exc=good_exc,
               tim=dict(good_tim, mc_n=12)), "DEFECT"),
        ("timing cancellation inferred from unshifted/shifted pair",
         claim("inferred", "candidate_qualified", exc=good_exc,
               tim={"relies_on_cancellation": None,
                    "unshifted_error_uV": 4651.0,
                    "shifted_error_uV": -91.71, "gate_uV": 500.0,
                    "jitter_evidence": True, "skew_evidence": False,
                    "mc_n": 30}), "DEFECT"),
        ("no timing reliance, all else clean",
         claim("norely", "candidate_qualified", exc=good_exc,
               tim={"relies_on_cancellation": False,
                    "unshifted_error_uV": -200.0,
                    "shifted_error_uV": -200.0, "gate_uV": 500.0,
                    "jitter_evidence": False, "skew_evidence": False,
                    "mc_n": None}), "PASS"),
        ("area unledgered alone",
         claim("areaonly", "candidate_qualified", exc=good_exc,
               tim=good_tim, area=AREA_015), "DEFECT"),
        ("missing excursion evidence",
         {"claim": "noexc", "claim_type": "candidate_qualified",
          "timing": good_tim, "area": AREA_NOW}, "ABSTAIN"),
        ("timing reliance unknown",
         claim("timunk", "candidate_qualified", exc=good_exc,
               tim={"relies_on_cancellation": None,
                    "jitter_evidence": True, "skew_evidence": True,
                    "mc_n": 30}), "ABSTAIN"),
    ]
    out = []
    for name, c, expected in cases:
        v = check_r10(c)
        out.append({"case": name, "expected": expected,
                    "status": v.status, "ok": v.status == expected,
                    "defects": v.defects, "detail": v.detail,
                    "quantities": v.quantities})
    return out


def main():
    area, proto, cases = area_ledger(), protocol(), r10_cases()
    (HERE / "area_ledger.json").write_text(json.dumps(area, indent=1))
    (HERE / "protocol.json").write_text(json.dumps(proto, indent=1))
    results = {
        "mission": "MISSION016 workstream C (area + MC prep + AEIC R10)",
        "sims_run": 0, "mc_run": False,
        "area_headline": area["headline_nominal_incl_resistor_sequencer"],
        "gate_delta_per_OTA_um2": area["gate_delta_per_OTA_um2"],
        "mc_gate": proto["gate"],
        "r10_seeded": cases,
        "r10_seeded_pass": f"{sum(c['ok'] for c in cases)}/{len(cases)}",
        "cpa": "UNKNOWN",
        "blockers": "12 parents open / 0 retired (unchanged)",
        "production_approved": False}
    (HERE / "results.json").write_text(json.dumps(results, indent=1))
    kb = {
        "registry_delta": "16 entries (mission015 KB-CHOP-006) -> 17 "
                          "with KB-CHOP-007; prior registry files NOT "
                          "modified in place",
        "entries": [{
            "id": "KB-CHOP-007",
            "title": "Screen pass bought by over-supply excursion, "
                     "timing cancellation, or unledgered area is not "
                     "qualification (rule R10)",
            "statement": "015 candidate: D worst 295uV all corners, "
                "fold>=0.316V, but fold excursion 3.44-3.49V ff "
                "(3.3V nominal, 03v3, rating undispositioned), D pass "
                "via +300ns relative timing cancelling +4.65mV "
                "unshifted systematic with no jitter/skew/MC, and "
                "area delta +1084.8um2 gate/OTA (+28.8% of ledger OTA "
                "gate; x3 nominal total +14.3kum2 incl Rnb/sequencer/"
                "routing) unledgered vs OptionC usable margin "
                "+7.864k. Qualified claims under any of the three are "
                "DEFECT under R10; screen/fail-retained scoping is not. "
                "MC n30 stays blocked until excursion disposition "
                "fixes a numeric limit and candidate freezes, despite "
                "D precondition (295<=350) being met.",
            "evidence": "mission015 chopper README/results.json, "
                "CHECKPOINT.md; mission016/mc_aeic_area area_ledger."
                "json, protocol.json, code/r10_gate.py seeded cases",
            "status": "MEASURED_NEGATIVE_PLUS_EXECUTABLE_GATE",
            "applicability_limits": [
                "rating_V must come from foundry/PDK disposition, "
                "not assumed 3.63V; synthetic PASS proves gate logic",
                "MC n>=30 + jitter + skew are necessary under R10b, "
                "not sufficient for production qualification",
                "area multiplier 3.25/routing 25% are 009 estimates; "
                "sequencer/1.6V rail/Cnb remain [U]"],
            "invalidation": "excursion mitigated/dispositioned with "
                "numeric limit, jitter+skew+MC n30 per 016 protocol "
                "pass, area ledgered (done 016) with fit decision",
            "reuse": "r10_gate.check_r10 preclaim; area_mc016.mc_gate "
                     "before spending MC decks"}]}
    (HERE / "knowledge_entry.json").write_text(json.dumps(kb, indent=1))
    ledger = {"workstream": "mission016/mc_aeic_area", "sim_cap": 0,
              "sims_used": 0, "mc_decks_used": 0,
              "mc_planned_not_run": 60,
              "files": ["README.md", "area_ledger.json", "protocol.json",
                        "results.json", "knowledge_entry.json",
                        "ledger.json", "code/area_mc016.py",
                        "code/r10_gate.py", "code/run_all.py",
                        "tests/test_mc_aeic_area016.py"],
              "push": False, "zip": False}
    (HERE / "ledger.json").write_text(json.dumps(ledger, indent=1))
    print(f"R10 seeded {results['r10_seeded_pass']}; MC allowed "
          f"{proto['gate']['mc_allowed']}; headline "
          f"{area['headline_nominal_incl_resistor_sequencer']}")


if __name__ == "__main__":
    main()
