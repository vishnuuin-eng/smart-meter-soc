import json,pathlib
p=json.loads(pathlib.Path(__file__).with_name("proposal.json").read_text())
r=pathlib.Path(__file__).with_name("REPORT.md").read_text()
def test_cap(): assert p["cap"]==p["planned"]+p["contingency"]==18
def test_decks(): assert len(p["decks_ordered"])==18 and len(set(p["decks_ordered"]))==18
def test_bundles(): assert "itl4=50" in p["bundles"]["U_R_primary"]["options"] and "itl4=50" in p["bundles"]["U_M_contingency"]["options"]
def test_gates(): assert "3.5" in p["gates"]["U1"] and "5uV" in p["gates"]["U1"]
def test_hold(): assert p["basis"]["phase_b147"]=="HOLD" and "Phase B147 HOLD" in r
def test_no_live(): assert p["live_simulator_runs"]==0 and p["status"]=="PROPOSAL_ONLY_NOT_APPROVED"
def test_limits(): assert p["basis"]["limits_uv"]=={"Q":500,"D":500,"tail":50,"extraction_budget":50}
def test_trigger(): assert "timestep-too-small" in p["bundles"]["U_M_contingency"]["trigger"]
if __name__=="__main__":
 for n,f in sorted(globals().items()):
  if n.startswith("test_"): f(); print(n,"PASS")
