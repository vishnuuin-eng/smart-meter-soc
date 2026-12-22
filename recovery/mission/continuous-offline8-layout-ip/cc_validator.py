"""Matching / common-centroid geometric constraint contract v0.1 (offline).
Extends physical_constraints v1.1 (field validation) with GEOMETRY checks on an
abstract unit placement: list of dicts {group,x,y,orientation,finger_um,dummy,
tie} in unit pitches. Thresholds are caller-declared [P]; None => ABSTAIN
(never invent a PDK/matching rule). No layout drawn, no DRC/LVS claim."""
import math
def _centroid(us): return (sum(u["x"] for u in us)/len(us),sum(u["y"] for u in us)/len(us))
def _moments(us,c):
    n=len(us)
    return {"m1x":sum(u["x"]-c[0] for u in us)/n,"m1y":sum(u["y"]-c[1] for u in us)/n,
            "m2x":sum((u["x"]-c[0])**2 for u in us)/n,"m2y":sum((u["y"]-c[1])**2 for u in us)/n,
            "mxy":sum((u["x"]-c[0])*(u["y"]-c[1]) for u in us)/n}
def check_cc(units,groups,max_centroid_offset=None,max_m2_mismatch=None,
             expected_counts=None):
    """groups: matched group ids to compare. Returns rule rows PASS/FAIL/ABSTAIN.
    CC-01 centroid coincidence (linear-gradient cancellation), CC-02 second-
    moment match (quadratic gradient), CC-03 orientation uniformity,
    CC-04 finger-width uniformity (catches 11 vs 10 um class defect),
    CC-05 exact unit counts/ratio, CC-06 dummy ring completeness,
    CC-07 dummy tie single-net."""
    rows=[]; live=[u for u in units if not u.get("dummy")]
    cents={g:_centroid([u for u in live if u["group"]==g]) for g in groups}
    if max_centroid_offset is None:
        rows.append(("CC-01","ABSTAIN","threshold [U]/undeclared",cents))
    else:
        d=max(math.dist(cents[groups[0]],cents[g]) for g in groups[1:]) if len(groups)>1 else 0.0
        rows.append(("CC-01","PASS" if d<=max_centroid_offset else "FAIL",
                     f"max centroid offset {d:.4f} pitch vs {max_centroid_offset}",cents))
    if max_m2_mismatch is None:
        rows.append(("CC-02","ABSTAIN","threshold [U]/undeclared",None))
    else:
        ms={g:_moments([u for u in live if u["group"]==g],cents[g]) for g in groups}
        d=max(abs(ms[groups[0]][k]-ms[g][k]) for g in groups[1:] for k in ("m2x","m2y","mxy")) if len(groups)>1 else 0.0
        rows.append(("CC-02","PASS" if d<=max_m2_mismatch else "FAIL",
                     f"max 2nd-moment mismatch {d:.4f} pitch^2 vs {max_m2_mismatch}",ms))
    for g in groups:
        us=[u for u in live if u["group"]==g]
        rows.append((f"CC-03[{g}]","PASS" if len({u.get('orientation') for u in us})==1 else "FAIL",
                     f"orientations {sorted({str(u.get('orientation')) for u in us})}",None))
        rows.append((f"CC-04[{g}]","PASS" if len({u.get('finger_um') for u in us})==1 else "FAIL",
                     f"finger_um {sorted({str(u.get('finger_um')) for u in us})}",None))
        if expected_counts and g in expected_counts:
            rows.append((f"CC-05[{g}]","PASS" if len(us)==expected_counts[g] else "FAIL",
                         f"count {len(us)} vs {expected_counts[g]}",None))
    xs=[u["x"] for u in units]; ys=[u["y"] for u in units]
    ring={(x,y) for x in range(min(xs),max(xs)+1) for y in (min(ys),max(ys))}|\
         {(x,y) for y in range(min(ys),max(ys)+1) for x in (min(xs),max(xs))}
    dummy_pos={(u["x"],u["y"]) for u in units if u.get("dummy")}
    live_pos={(u["x"],u["y"]) for u in live}
    rows.append(("CC-06","PASS" if ring<=dummy_pos and not (ring&live_pos) else "FAIL",
                 f"perimeter {len(ring)} positions, dummy-covered {len(ring&dummy_pos)}",None))
    ties={u.get("tie") for u in units if u.get("dummy")}
    rows.append(("CC-07","PASS" if len(ties)==1 and None not in ties else "FAIL",
                 f"dummy tie nets {sorted(str(t) for t in ties)}",None))
    return [{"rule":r,"status":s,"detail":d,"data":data} for r,s,d,data in rows]
def _seg_intersect(p1,p2,p3,p4):
    def cr(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    d1,d2,d3,d4=cr(p3,p4,p1),cr(p3,p4,p2),cr(p1,p2,p3),cr(p1,p2,p4)
    return ((d1>0)!=(d2>0)) and ((d3>0)!=(d4>0))
def check_forbidden_crossing(aggressor_segs,victim_segs,label="phi-over-n1"):
    """CC-08: no aggressor segment may cross a victim segment (abstract 2-D;
    layer/shielding disposition is [U] - a crossing flags for review, and
    absence here is not a coupling signoff)."""
    hits=[(a,v) for a in aggressor_segs for v in victim_segs
          if _seg_intersect(a[0],a[1],v[0],v[1])]
    return {"rule":"CC-08","status":"FAIL" if hits else "PASS",
            "detail":f"{label}: {len(hits)} crossing(s)","data":hits}
def good_example():
    """ABBA/BAAB 2-group CC array inside a dummy ring (known-good fixture)."""
    pat=[["A","B","B","A"],["B","A","A","B"],["B","A","A","B"],["A","B","B","A"]]
    units=[{"group":pat[y][x],"x":x+1,"y":y+1,"orientation":"N","finger_um":10.0,
            "dummy":False,"tie":None} for y in range(4) for x in range(4)]
    units+=[{"group":"D","x":x,"y":y,"orientation":"N","finger_um":10.0,
             "dummy":True,"tie":"VCM"} for x in range(6) for y in range(6)
            if x in (0,5) or y in (0,5)]
    return units
