"""Mission047C integration proof: AEIC knowledge agents over chip artefacts.
Generates CLOSURE_DASHBOARD.md/.json, KNOWLEDGE_RECORDS.md and a worked
discovery+synthesis example (PSRR-candidate trim failure, Mission046).
Run: python3 run047c.py  (stdlib only, no sims, no spend)"""
import json, sys
from pathlib import Path
HERE = Path(__file__).parent
AEIC = Path.home() / "workspace/analog-ai-research/ai-analog-engineer-research/prototypes/knowledge"
sys.path.insert(0, str(AEIC))
import dashboard as D
from knowledge_records import load_records, render_index
from research_discovery import discover
from solution_synthesis import synthesise

reg = D.load_register(HERE / "BLOCKER_REGISTER.json")
(HERE / "CLOSURE_DASHBOARD.md").write_text(D.render_dashboard(reg))
(HERE / "dashboard.json").write_text(json.dumps(D.dashboard(reg), indent=1) + "\n")
recs = load_records()
(HERE / "KNOWLEDGE_RECORDS.md").write_text(render_index(recs))

# Worked example: failure signature from Mission046 ff trim MC.
disc = discover({"tags": ["trim", "lsb", "clip", "monte-carlo"]}, recs)
synth = synthesise(
    [{"name": "PSRR candidate as-is", "action": "offline MC", "falsifier": "ff MC screen",
      "metrics": {"d_screen_uv": 542, "psrr_db": 60.1}, "scores": {"area": 0.8}},
     {"name": "restored-LSB candidate (nominal only)", "action": "offline MC rerun",
      "falsifier": "ff/ss MC rerun restored LSB",
      "metrics": {"psrr_db": 60.1}, "scores": {"area": 0.8},
      "next_experiment": "trim MC n=11 ff/ss, LSB 74.8/73.7uV nominal (046)"}],
    gates=[{"name": "D screen", "metric": "d_screen_uv", "op": "<=", "threshold": 500},
           {"name": "PSRR@fchop", "metric": "psrr_db", "op": ">=", "threshold": 60}],
    weights={"area": 1.0})
example = {"discovery_top": disc["sources"][0]["record_id"] if disc["sources"] else None,
           "discovery_verdict": disc["verdict"], "synthesis": synth}
(HERE / "worked_example.json").write_text(json.dumps(example, indent=1) + "\n")
print(json.dumps(D.dashboard(reg), indent=1))
print("discovery top:", example["discovery_top"],
      "| synthesis:", synth["verdict"],
      "| excluded:", [(e["name"], e["verdict"]) for e in synth["excluded"]])
