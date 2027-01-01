#!/usr/bin/env python3
"""Classify DRC lyrdb violations by rule and location (inside a block bbox
vs top-level channel), using ../mission163_rebuild_lvs/route163.json placements."""
import json, os, re, collections
HERE = os.path.dirname(os.path.abspath(__file__))
route = json.load(open(f"{HERE}/../mission163_rebuild_lvs/route163.json"))
placements = route["placements"]
txt = open(f"{HERE}/drc164.lyrdb").read()
items = re.findall(r"<item>(.*?)</item>", txt, re.S)
by_rule = collections.Counter()
by_rule_loc = collections.Counter()
for it in items:
    cat = re.search(r"<category>'([^']+)'</category>", it)
    if not cat:
        continue
    rule = cat.group(1)
    by_rule[rule] += 1
    # first coordinate pair in values
    m = re.search(r"\((-?[\d.]+),(-?[\d.]+)[;)]", it)
    loc = "unknown"
    if m:
        x, y = float(m.group(1)), float(m.group(2))
        loc = "channel"
        for name, bb in placements.items():
            if bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3]:
                loc = "inside_block"
                break
    by_rule_loc[(rule, loc)] += 1
total = sum(by_rule.values())
print(f"DRC total {total}")
for rule, n in by_rule.most_common():
    inside = by_rule_loc.get((rule, "inside_block"), 0)
    chan = by_rule_loc.get((rule, "channel"), 0)
    unk = by_rule_loc.get((rule, "unknown"), 0)
    print(f"{rule}: {n} (inside_block {inside}, channel {chan}, unknown {unk})")
density = sum(n for r, n in by_rule.items() if r.startswith("DCF"))
antenna = sum(n for r, n in by_rule.items() if r.startswith("ANT"))
print(f"classes: density {density}, antenna {antenna}, geometry/other {total-density-antenna}")
