#!/usr/bin/env python3
"""Summary: DRC/LVS per variant, extracted devices, PEX caps, flat-mag
geometry readback. Writes results/summary.json, prints matrix."""
import collections, json, os, re, sys
HERE = sys.argv[1]; RES = os.path.join(HERE, "results"); MUT = os.path.join(HERE, "mutations")
VARIANTS = ["nominal","X1_missing_via","X2_wrong_net","X3_short",
            "X4_floating_dummy","X5_broken_guard"]

def read(p):
    try:
        with open(p) as fh: return fh.read()
    except OSError: return ""

def variant_info(v, d):
    cell = "ws_cascode_1to4" if v == "nominal" else f"mut_{v}"
    magic = read(os.path.join(d, f"{v}.magic.log"))
    lvs = read(os.path.join(d, f"{v}.lvs.log"))
    spice = read(os.path.join(d, f"{cell}_lvs.spice"))
    pex = read(os.path.join(d, f"{cell}_pex.spice"))
    devs = re.findall(r"^X\S+ (\S+) (\S+) (\S+) (\S+) nfet_03v3 .*w=(\S+) l=(\S+)",
                      spice, re.M)
    caps = re.findall(r"^(C\S+) (\S+) (\S+) ([\d.eE+-]+)f", pex, re.M)
    return dict(
        variant=v,
        magic_drc_zero_lines=magic.count("Total DRC errors found: 0"),
        magic_drc_error_lines=[l for l in magic.splitlines()
                               if "Total DRC errors" in l],
        lvs_pass=("Circuits match uniquely" in lvs
                  and "Property errors were found" not in lvs),
        lvs_match_line=[l.strip() for l in lvs.splitlines()
                        if "match" in l.lower() or "mismatch" in l.lower()][:4],
        devices=[dict(s=a,g=b,d=c,b=dd,w=w,l=l) for a,b,c,dd,w,l in devs],
        device_count=len(devs),
        pex_caps=[dict(name=n,a=a,b=b,fF=float(f)) for n,a,b,f in caps],
        pex_cap_total_fF=round(sum(float(f) for _,_,_,f in caps), 3),
    )

out = {"variants": {}}
for v in VARIANTS:
    d = RES if v == "nominal" else os.path.join(MUT, v)
    out["variants"][v] = variant_info(v, d)
mag = read(os.path.join(RES, "ws_cascode_1to4_flat.mag"))
layer, counts, xs, ys, labels = None, collections.Counter(), [], [], []
for line in mag.splitlines():
    m = re.match(r"<< (\S+) >>", line)
    if m: layer = m.group(1); continue
    m = re.match(r"rect (-?\d+) (-?\d+) (-?\d+) (-?\d+)", line)
    if m and layer != "checkpaint":
        counts[layer] += 1
        x0,y0,x1,y1 = map(int, m.groups()); xs += [x0,x1]; ys += [y0,y1]
    m = re.match(r"rlabel (\S+) (-?\d+) (-?\d+) .* (\S+)$", line)
    if m: labels.append(dict(layer=m.group(1), x_um=int(m.group(2))*0.005,
                             y_um=int(m.group(3))*0.005, name=m.group(4)))
if xs:
    out["geometry_readback"] = dict(
        source="ws_cascode_1to4_flat.mag (internal units, 200/um)",
        rect_counts_by_layer=dict(counts), labels=labels,
        bbox_um=[min(xs)*0.005, min(ys)*0.005, max(xs)*0.005, max(ys)*0.005],
        bbox_area_um2=round((max(xs)-min(xs))*0.005*(max(ys)-min(ys))*0.005, 2))
json.dump(out, open(os.path.join(RES, "summary.json"), "w"), indent=1)
for v in VARIANTS:
    i = out["variants"][v]
    print(f"{v:20s} DRCzero={i['magic_drc_zero_lines']} "
          f"LVS={'PASS' if i['lvs_pass'] else 'FAIL'} devs={i['device_count']} "
          f"pex_caps={len(i['pex_caps'])} ({i['pex_cap_total_fF']}fF)")
print(json.dumps(out.get("geometry_readback", {}), indent=1))
