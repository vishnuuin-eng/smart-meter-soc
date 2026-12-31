#!/usr/bin/env python3
"""Parse DRT DRC reports: violations by type/layer/region."""
import re, sys, json, collections, pathlib
def parse(path):
    txt = pathlib.Path(path).read_text(errors="ignore")
    blocks = re.split(r"\n(?=violation type:)", txt)
    types, layers, regions = collections.Counter(), collections.Counter(), collections.Counter()
    nets = collections.Counter(); total = 0
    for b in blocks:
        m = re.search(r"violation type:\s*(\S+)", b)
        if not m: continue
        total += 1; types[m.group(1)] += 1
        lm = re.search(r"Metal(\d)", b)
        if lm: layers["Metal"+lm.group(1)] += 1
        coords = re.findall(r"\((-?[\d.]+)um,\s*(-?[\d.]+)um\)", b)
        if coords:
            x, y = float(coords[0][0]), float(coords[0][1])
            if y < 1190: regions["south_analog"] += 1
            elif x >= 2247 and y >= 1785: regions["north_east"] += 1
            elif x < 2247 and y >= 2301: regions["north_west_strip"] += 1
            elif x >= 2247: regions["east_logic"] += 1
            else: regions["sram_central"] += 1
        for nm in re.findall(r"Net\s+(\S+)", b): nets[nm] += 1
    return {"file": str(path), "total": total, "types": dict(types),
            "layers": dict(layers), "regions": dict(regions),
            "top_nets": nets.most_common(10)}
if __name__ == "__main__":
    print(json.dumps([parse(p) for p in sys.argv[1:]], indent=1))
