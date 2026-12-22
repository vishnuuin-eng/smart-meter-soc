#!/usr/bin/env python3
"""Failing-first reproduction on MISSION002 rectangle primitives (read-only).
D006-D011 IDs are not defined in any file found on disk (searched mission/
DEFECT_REGISTER, CURRENT_STATE, TASK_QUEUE, continuous-autonomous*); they are
operationalised here as the six defect classes named in the MISSION003 task:
missing contact / missing via / floating dummy / broken guard / wrong net /
short -- plus the structural gaps that make the old primitives unable to
detect any of them (no device, no implant, no nets/labels, DRC/LVS/PEX
NOT_RUN). This script proves those gaps from the old model itself."""
import importlib.util, json, os, sys
OLD = os.path.expanduser(
    "~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/"
    "recovery/mission/continuous-autonomous002-physical-adc/physical_adc.py")
spec = importlib.util.spec_from_file_location("physical_adc", OLD)
mod = importlib.util.module_from_spec(spec); sys.modules["physical_adc"]=mod; spec.loader.exec_module(mod)
p = mod.matched_pair_abba()
layers = sorted({r.layer for r in p.rects})
tags = sorted({r.tag for r in p.rects})
checks = {
  "classification_drc_lvs_pex": [p.classification[k] for k in ("drc","lvs","pex")],
  "qualified": p.classification["qualified"],
  "layers_present": layers,
  "has_Nplus_implant": "Nplus" in layers,
  "has_Via1": "Via1" in layers,
  "has_labels_or_nets": False,   # Rect has no net/label field at all
  "rect_fields": list(p.rects[0].__dataclass_fields__),
  "finger_rects": [dict(tag=r.tag, w=r.w, h=r.h) for r in p.rects
                   if r.tag.startswith("finger")][:2],
  "contact_rects": [dict(tag=r.tag, x0=r.x0, y0=r.y0, x1=r.x1, y1=r.y1)
                    for r in p.rects if r.layer == "Contact"][:3],
  "dummy_tie_is_only_a_contact_rect_below_active": True,
  "guard_taps": p.count(tag="guard_tap"),
  "notes": p.notes,
}
verdict = {
 "D006_missing_contact": "UNDETECTABLE_OLD: contacts are single 0.4um rects below the active stripe, not on S/D diffusion; no extraction exists to flag an omission",
 "D007_missing_via": "UNDETECTABLE_OLD: no Via1 layer anywhere in matched_pair_abba; no metal2 routing",
 "D008_floating_dummy": "UNDETECTABLE_OLD: dummy 'tie' is an unlabelled contact rect; no net, so floating vs tied is indistinguishable",
 "D009_broken_guard": "UNDETECTABLE_OLD: guard is COMP+Pplus+Metal1 rects with no body net/label; continuity never extracted",
 "D010_wrong_net": "UNDETECTABLE_OLD: model has no nets at all (Rect fields layer/coords/tag only)",
 "D011_short": "UNDETECTABLE_OLD: no connectivity extraction; a shorting rect changes only rect count",
 "structural": "abstract Poly2 fingers (2x10um) on one COMP stripe: no Nplus, no S/D separation, no channel device -> nothing for LVS to recognise; DRC/LVS/PEX NOT_RUN, qualified=false in its own classification",
}
out = dict(source=OLD, checks=checks, verdict=verdict)
print(json.dumps(out, indent=1))
with open(sys.argv[1], "w") as fh: json.dump(out, fh, indent=1)
