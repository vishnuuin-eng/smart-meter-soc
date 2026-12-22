#!/usr/bin/env python3
"""Geometry readback (KLayout pya via batch is separate; here parse .mag
flat cell + extracted spice + LVS/DRC logs) and mutation matrix."""
import collections, json, os, re, sys
import xml.etree.ElementTree as ET
HERE = sys.argv[1]; RES = os.path.join(HERE, "results"); MUT = os.path.join(HERE, "mutations")
VARIANTS = ["nominal","D006_missing_contact","D007_missing_via",
            "D008_floating_dummy","D009_broken_guard","D010_wrong_net","D011_short"]

def read(p):
    try:
        with open(p) as fh: return fh.read()
    except OSError: return ""

def variant_info(v, d):
    cell = "nmos_mirror_abba" if v == "nominal" else f"mut_{v}"
    magic = read(os.path.join(d, f"{v}.magic.log"))
    lvs = read(os.path.join(d, f"{v}.lvs.log"))
    spice = read(os.path.join(d, f"{cell}_lvs.spice"))
    pex = read(os.path.join(d, f"{cell}_pex.spice"))
    devs = re.findall(r"^X\S+ (\S+) (\S+) (\S+) (\S+) nfet_03v3 .*w=(\S+) l=(\S+)",
                      spice, re.M)
    return dict(
        variant=v,
        magic_drc_zero_lines=magic.count("Total DRC errors found: 0"),
        magic_drc_error_lines=[l for l in magic.splitlines()
                               if "Total DRC errors" in l],
        lvs_pass=("Circuits match uniquely" in lvs
                  and "Property errors were found" not in lvs),
        lvs_match_line=[l.strip() for l in lvs.splitlines()
                        if "match" in l.lower() or "mismatch" in l.lower()][:4],
        devices=[dict(d=a,g=b,s=c,b=dd,w=w,l=l) for a,b,c,dd,w,l in devs],
        device_count=len(devs),
        pex_caps=len(re.findall(r"^C\S+ ", pex, re.M)),
        pex_cap_total_fF=round(sum(float(x) for x in
            re.findall(r"^C\S+ \S+ \S+ ([\d.eE+-]+)f", pex, re.M)), 3),
    )

out = {"variants": {}}
for v in VARIANTS:
    d = RES if v == "nominal" else os.path.join(MUT, v)
    out["variants"][v] = variant_info(v, d)
# flat .mag geometry readback: layer rect counts + bbox (internal units, 200/um)
mag = read(os.path.join(RES, "nmos_mirror_abba_flat.mag"))
layer, counts, xs, ys = None, collections.Counter(), [], []
labels = []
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
        source="nmos_mirror_abba_flat.mag (Magic flat cell, internal units, 200/um)",
        rect_counts_by_layer=dict(counts), labels=labels,
        bbox_um=[min(xs)*0.005, min(ys)*0.005, max(xs)*0.005, max(ys)*0.005],
        bbox_area_um2=round((max(xs)-min(xs))*0.005*(max(ys)-min(ys))*0.005, 2))
# KLayout DRC report
lyr = os.path.join(RES, "nmos_mirror_abba.lyrdb")
if os.path.exists(lyr):
    try:
        root = ET.parse(lyr).getroot(); cats = collections.Counter()
        for item in root.iter("item"):
            cats[(item.findtext("category") or "?").strip("'")] += 1
        klog = read(os.path.join(RES, "nominal.klayout.log"))
        out["klayout_drc"] = dict(total=sum(cats.values()), by_rule=dict(cats),
            deck_error=("Heap lost" in klog or "ERROR:" in klog),
            verdict="BLOCKED_KLAYOUT_0.28_HEAP_LOST" if "Heap lost" in klog else "RAN")
    except Exception as e:
        out["klayout_drc"] = dict(parse_error=str(e))
with open(os.path.join(RES, "summary.json"), "w") as fh:
    json.dump(out, fh, indent=1)
for v in VARIANTS:
    i = out["variants"][v]
    print(f"{v:24s} DRCzero={i['magic_drc_zero_lines']} LVS={'PASS' if i['lvs_pass'] else 'FAIL'} "
          f"devs={i['device_count']} pex_caps={i['pex_caps']} ({i['pex_cap_total_fF']}fF)")
print(json.dumps(out.get("geometry_readback", {}), indent=1))
print("klayout_drc", out.get("klayout_drc"))
