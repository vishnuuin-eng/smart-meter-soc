import re, collections, json, hashlib, pathlib, math
ROOT=pathlib.Path(__file__).resolve().parent.parent
RUN=ROOT/"project/meter/recovery/mission069_floorplan_gates/trial/pnr/runs/RUN_2026-12-25_08-08-32"
drc=RUN/"43-openroad-detailedrouting/drt-run-0/chip_pads.drc-1.rpt"
macros=[(x,y,x+301.3,y+515.81) for x in (380,980,1580,2180) for y in (1011,1627.6,2244.19)]
# note order cols x rows; names imem b0,b1,dmem per col
names=[f"col{ci}_{r}" for ci in range(4) for r in ("imem_b0","imem_b1","dmem")]
viol=[]; cur={}
for line in drc.read_text(errors='ignore').splitlines():
    if line.startswith("violation type:"): cur={"type":line.split(":",1)[1].strip()}
    elif "srcs:" in line: cur["srcs"]=line.split("srcs:",1)[1].strip()
    elif "bbox" in line:
        m=re.search(r"\(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\) on Layer (\S+)",line)
        if m:
            x0,y0,x1,y1=map(float,m.groups()[:4]); cur.update(cx=(x0+x1)/2,cy=(y0+y1)/2,layer=m.group(5)); viol.append(cur); cur={}
def region(v):
    x,y=v["cx"],v["cy"]
    if y<971: return "AFE_keepout(y<971)"
    for (a,b,c,d),n in zip(macros,names):
        if a<=x<=c and b<=y<=d: return "inside_macro_footprint"
    if x>2481.3: return "east_strip(x>2481)"
    if y>2760: return "north_strip(y>2760)"
    # horizontal channels between rows / afe-macro
    if 971<=y<1011: return "AFE-macro_gap40um"
    if 1526.81<y<1627.6 or 2143.41<y<2244.19: return "horiz_macro_channel~101um"
    return "vert_macro_channel~299um"
for v in viol:
    v["region"]=region(v)
    # distance to nearest macro rect
    v["d_macro"]=min(math.hypot(max(a-v["cx"],0,v["cx"]-c),max(b-v["cy"],0,v["cy"]-d)) for a,b,c,d in macros)
    v["d_core_edge"]=min(v["cx"]-380,2920-v["cx"],v["cy"]-380,2920-v["cy"])
out={}
out["n_viol_iter1"]=len(viol)
out["by_type"]=collections.Counter(v["type"] for v in viol)
out["by_layer"]=collections.Counter(v["layer"] for v in viol)
out["by_type_layer"]=collections.Counter(f'{v["type"]}|{v["layer"]}' for v in viol)
out["by_region"]=collections.Counter(v["region"] for v in viol)
out["by_region_layer"]=collections.Counter(f'{v["region"]}|{v["layer"]}' for v in viol)
out["within_5um_macro"]=sum(v["d_macro"]<=5 for v in viol)
out["within_20um_macro"]=sum(v["d_macro"]<=20 for v in viol)
out["within_30um_core_edge"]=sum(v["d_core_edge"]<=30 for v in viol)
# y bands 200um, x bands
out["y_band_254um"]=collections.Counter(int((v["cy"]-380)//254) for v in viol)
out["x_band_254um"]=collections.Counter(int((v["cx"]-380)//254) for v in viol)
# nets: extract net: tokens
nets=collections.Counter(); inst_src=0
for v in viol:
    toks=re.findall(r"net:(\S+)",v.get("srcs","")); nets.update(set(toks))
    if "inst:" in v.get("srcs",""): inst_src+=1
out["viol_with_inst_src"]=inst_src
out["distinct_nets"]=len(nets); out["top_nets"]=nets.most_common(20)
out["nets_in_ge10_viol"]=sum(1 for k,c in nets.items() if c>=10)
out["viol_touching_top20_nets_share"]=None
# PSM classification
psm={}
for net in ("VDD","VSS"):
    p=RUN/f"21-openroad-generatepdn/{net}-grid-errors.rpt"; txt=p.read_text(errors='ignore')
    shapes=re.findall(r"bbox = \(([\d.]+), ([\d.]+)\) - \(([\d.]+), ([\d.]+)\) on Layer (\S+)",txt)
    inside=0; layers=collections.Counter()
    for x0,y0,x1,y1,lay in shapes:
        cx,cy=(float(x0)+float(x1))/2,(float(y0)+float(y1))/2; layers[lay]+=1
        if any(a<=cx<=c and b<=cy<=d for a,b,c,d in macros): inside+=1
    psm[net]={"unconnected_shapes_listed":len(shapes),"centre_inside_12macro_footprints":inside,"by_layer":dict(layers),
              "unconnected_instance_lines":txt.count("violation type: Unconnected instance")}
out["psm_step21"]=psm
# geometry margins
afe_w,afe_h=2540,591; afe=afe_w*afe_h
out["geometry"]={"afe_um2":afe,"baseline_parallel_um2":1270000,"margin_um2":afe-1270000,"margin_pct_of_baseline":100*(afe/1270000-1),
 "cap_share_margin_um2":afe-406926,"ccia_margin_um2":afe-513426,
 "afe_to_macro_row0_um":1011-971,"afe_to_west_east_core_edge_um":0,"afe_south_to_core_edge_um":0,
 "vert_channel_um":600-301.3,"horiz_channel_um":1627.6-1526.81,"east_strip_um":2920-2481.3,"north_strip_um":2920-2760,
 "macro_area_12_um2":12*301.3*515.81}
for guard in (10,20,30,40):
    eff=(afe_w-2*guard)*(afe_h-guard)  # south edge is pad side, reserve N/E/W only - labelled scenario
    out["geometry"][f"eff_afe_guard{guard}um_NEW_um2"]=eff
    out["geometry"][f"eff_margin_vs_baseline_guard{guard}_um2"]=eff-1270000
# hashes
def h(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
out["hashes"]={str(p.relative_to(ROOT)):h(p) for p in [drc,ROOT/"AEIC-AUTONOMY068-2026-12-25.zip",ROOT/"AEIC-AUTONOMY069-2026-12-25.zip",
 RUN.parent.parent/"config_trial.yaml",RUN.parent.parent/"pdn_cfg.tcl",RUN.parent.parent/"drt069_resume.log",RUN.parent.parent/"drt069.log"]}
# convert counters
def conv(o):
    if isinstance(o,collections.Counter): return dict(o.most_common())
    raise TypeError
pathlib.Path(__file__).with_name("analysis085.json").write_text(json.dumps(out,indent=1,default=conv))
print(json.dumps(out,indent=1,default=conv))
