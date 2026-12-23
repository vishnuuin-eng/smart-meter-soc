#!/usr/bin/env python3
"""Failing-first probe: +250uV on hot rows vs mission018 replay018.
Consistent pair_avg/D/flag mutation must NOT pass -- but on replay018 it
returns PASS/qualified True with identical provenance (defect). Offline."""
import copy, hashlib, importlib.util, json
from pathlib import Path
REC = Path(__file__).resolve().parents[2]
p = REC / "mission018" / "replay" / "replay018.py"
print("module_path:", p)
print("module_sha256:", hashlib.sha256(p.read_bytes()).hexdigest())
spec = importlib.util.spec_from_file_location("replay018", p)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
led, res, decks, logs = m.load_frozen()
kw = dict(permission={"disposition": "cleared"}, evidence_complete=True)
base = m.replay(copy.deepcopy(led), copy.deepcopy(res), dict(decks), dict(logs), **kw)
print("frozen verdict:", base["verdict"], "qualified:", base["qualified"],
      "errors:", base["errors"])
print("frozen ff125:", base["per_corner"]["ff125"])
mut = copy.deepcopy(res)
for r in mut:
    if r.get("kind") == "paired_mc" and r.get("corner") == "ff125":
        r["pair_avg_uv"] = [x + 250.0 for x in r["pair_avg_uv"]]
        r["D_pair_mean_uv"] = round(sum(r["pair_avg_uv"]) / 4.0, 2)
        r["gate500_pass"] = abs(r["D_pair_mean_uv"]) <= 500
rep = m.replay(copy.deepcopy(led), mut, dict(decks), dict(logs), **kw)
print("mutated +250uV hot verdict:", rep["verdict"], "qualified:",
      rep["qualified"], "errors:", rep["errors"])
print("mutated ff125:", rep["per_corner"]["ff125"])
print("mutated ffm40:", rep["per_corner"]["ffm40"])
print("provenance identical to frozen run:",
      rep["provenance"] == base["provenance"])
print("provenance inputs:", json.dumps(rep["provenance"]["inputs"], indent=1))
print("DEFECT REPRODUCED:",
      rep["verdict"] == "PASS" and rep["qualified"] is True
      and rep["errors"] == [])
