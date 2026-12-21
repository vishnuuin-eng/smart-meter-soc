#!/usr/bin/env python3
"""Generate results.json + physical_constraints_v1p1.example.json."""
import json, os
import shelf_model as s

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "results.json"), "w") as fh:
    json.dump(s.summary(), fh, indent=1)
with open(os.path.join(here, "physical_constraints_v1p1.example.json"), "w") as fh:
    json.dump(s.example_constraints(), fh, indent=1)
print("wrote results.json, physical_constraints_v1p1.example.json; "
      f"violations={s.validate_constraints(s.example_constraints())}")
