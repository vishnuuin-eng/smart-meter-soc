"""Offline consistency tests for UG19 proposal. No simulator invocation."""
import json
from pathlib import Path

HERE = Path(__file__).parent
P = json.loads((HERE / "proposal.json").read_text())
R = (HERE / "REPORT.md").read_text()

def check(cond, msg):
    assert cond, msg

# cap arithmetic
check(P["cap"] == 19 and P["planned"] == 19 and P["contingency"] == 0, "cap")
check(len(P["decks_ordered"]) == P["cap"], "deck count == cap")
check(len(set(P["decks_ordered"])) == P["cap"], "deck names unique")

# fail-fast order: gear failing point first, paired gear second
check(P["decks_ordered"][0].endswith("gearT2"), "deck1 gearT2 fail-fast")
check(P["decks_ordered"][1].endswith("gearT1"), "deck2 gearT1")
gear = [d for d in P["decks_ordered"] if "gear" in d]
check(len(gear) == 4, "exactly 4 gear decks (2 bundles x 2 rows)")

# bundles: method=gear sole delta, no itl4/gmin/trtol/maxord
for b in ("UG_T2_primary", "UG_T1_paired"):
    o = P["bundles"][b]["options"]
    check("method=gear" in o, b + " gear")
    for bad in ("itl4", "gmin", "trtol", "maxord", "rshunt"):
        check(bad not in o, b + " must not contain " + bad)
check("method=gear" not in P["bundles"]["TOL1_trap_mandated"]["options"], "trap mandated unchanged")

# limits unchanged, holds retained
check(P["basis"]["limits_uv"] == {"D": 500, "Q": 500, "extraction_budget": 50, "tail": 50}, "limits")
check(P["basis"]["phase_b147"] == "HOLD" and P["basis"]["f6"] == "FAIL retained", "holds")
check(P["live_simulator_runs"] == 0 and P["offline_only"] is True, "offline")
check(P["status"] == "PROPOSAL_ONLY_NOT_APPROVED", "status")

# report/proposal agreement
for token in ("UG19", "cap19", "contingency0", "6178dce", "f560c9a",
              "Phase B147 HOLD", "F6 FAIL", "UG0-stop", "method=gear",
              "damping", "uninterpretable"):
    check(token.lower() in R.lower(), "report missing " + token)
for d in P["decks_ordered"]:
    check(d in R, "deck not in report: " + d)
check(P["approval_wording"].split(":")[0] in R.replace("\n", " ").replace("> ", ""), "approval wording")

print("test_proposal: ALL_PASS (cap/order/bundles/limits/holds/report-agreement)")
