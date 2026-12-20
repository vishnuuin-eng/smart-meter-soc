#!/usr/bin/env python3
"""Holdout validation vs direct ngspice (off-grid points, seed 20261220).
Predeclared tolerances (p95): id 3%, gm_id 2%, gds_id 10%, cgg_per_w 5%,
vdsat 15mV abs; inverse vgs 10mV, id_per_w 3%. Report, don't relax."""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from characterize import deck, run_deck, DEVICES, CORNERS
from lut_eval import Gf180GmIdLut, EVALUATOR_ID

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(20261220); N = 240
lut = Gf180GmIdLut(); recs = []
for n in range(N):
    dev = DEVICES[rng.integers(2)]; corner = CORNERS[rng.integers(3)]
    l_um = float(10**rng.uniform(np.log10(0.5), np.log10(8.0)))
    vds = float(rng.uniform(0.2, 3.3)); vgs = float(rng.uniform(0.35, 1.95))
    w_um = float(10**rng.uniform(np.log10(2.0), np.log10(1000.0)))
    pts, _, rc = run_deck(deck(dev, corner, round(l_um, 4), round(vds, 4),
                               [round(vgs, 4)], w_um=round(w_um, 3)))
    if not pts:
        print("EMPTY", n, dev, corner, l_um, vds, vgs, w_um, rc); print(_[-1500:]); raise SystemExit(1)
    q = list(pts.values())[0]; id_a = abs(q["id"])
    direct = dict(id_a=id_a, gm_id_per_v=q["gm"]/id_a,
                  gds_id_per_v=q["gds"]/id_a, cgg_per_w_f_um=q["cgg"]/w_um,
                  vdsat_or_v=abs(q["vdsat"]))
    r = lut.predict(dev, corner, l_um=l_um, vds_or_v=vds, vgs_or_v=vgs,
                    w_um=w_um)
    assert r["status"] == "ok", r
    p = r["values"]
    rec = dict(device=dev, corner=corner, l_um=l_um, vds_or_v=vds,
               vgs_or_v=vgs, w_um=w_um, direct=direct,
               err_pct={k: 100*(p[k]-direct[k])/direct[k]
                        for k in direct if k != "vdsat_or_v"},
               vdsat_err_mv=1000*(p["vdsat_or_v"]-direct["vdsat_or_v"]),
               saturation=bool(vds >= direct["vdsat_or_v"]+0.1))
    if n < 60:  # inverse check from direct gm/id
        inv = lut.inverse_gm_id(dev, corner,
                gm_id_target_per_v=direct["gm_id_per_v"], l_um=l_um,
                vds_or_v=vds)
        rec["inverse"] = (dict(status="abstain", reason=inv["reason"])
            if inv["status"] != "ok" else dict(
                status="ok",
                vgs_err_mv=1000*(inv["values"]["vgs_or_v"]-vgs),
                id_per_w_err_pct=100*(inv["values"]["id_per_w_a_um"]
                                      -id_a/w_um)/(id_a/w_um)))
    recs.append(rec)
    if (n+1) % 60 == 0: print(n+1, "done", flush=True)

def stats(vals):
    a = np.abs(np.array(vals, dtype=float))
    return dict(n=len(a), median=float(np.median(a)),
                p95=float(np.percentile(a, 95)), max=float(a.max()))
summary = {"evaluator": EVALUATOR_ID, "seed": 20261220, "n_holdout": N,
           "forward_abs_err_pct": {}, "by_regime": {}}
for k in ("id_a", "gm_id_per_v", "gds_id_per_v", "cgg_per_w_f_um"):
    summary["forward_abs_err_pct"][k] = stats([r["err_pct"][k] for r in recs])
summary["vdsat_abs_err_mv"] = stats([r["vdsat_err_mv"] for r in recs])
for regime, sel in (("saturation", [r for r in recs if r["saturation"]]),
                    ("triode_or_edge", [r for r in recs if not r["saturation"]])):
    summary["by_regime"][regime] = dict(n=len(sel), **{
        k: stats([r["err_pct"][k] for r in sel])
        for k in ("id_a", "gm_id_per_v", "gds_id_per_v")})
inv = [r["inverse"] for r in recs if "inverse" in r]
summary["inverse"] = dict(n=len(inv),
    abstentions=sum(1 for i in inv if i["status"] != "ok"),
    vgs_abs_err_mv=stats([i["vgs_err_mv"] for i in inv if i["status"] == "ok"]),
    id_per_w_abs_err_pct=stats([i["id_per_w_err_pct"] for i in inv
                                if i["status"] == "ok"]))
# abstention probes (must all abstain, typed)
probes = [
    lut.predict("nfet_03v3", "typical", l_um=0.28, vds_or_v=1.0, vgs_or_v=1.0),
    lut.predict("nfet_03v3", "typical", l_um=2, vds_or_v=0.1, vgs_or_v=1.0),
    lut.predict("nfet_03v3", "typical", l_um=2, vds_or_v=1.0, vgs_or_v=2.5),
    lut.predict("nfet_03v3", "fs", l_um=2, vds_or_v=1.0, vgs_or_v=1.0),
    lut.predict("nfet_03v3", "typical", l_um=2, vds_or_v=1.0, vgs_or_v=1.0,
                vsb_v=0.5),
    lut.predict("nfet_03v3", "typical", l_um=2, vds_or_v=1.0, vgs_or_v=1.0,
                temp_c=85.0),
    lut.predict("nfet_03v3", "typical", l_um=2, vds_or_v=1.0, vgs_or_v=1.0,
                quantities=("flicker_noise_psd",)),
    lut.predict("nfet_03v3", "typical", l_um=float("nan"), vds_or_v=1.0,
                vgs_or_v=1.0),
    lut.inverse_gm_id("pfet_03v3", "typical", gm_id_target_per_v=30.0,
                      l_um=2, vds_or_v=1.0),
    lut.inverse_gm_id("pfet_03v3", "typical", gm_id_target_per_v=0.5,
                      l_um=2, vds_or_v=1.0)]
summary["abstention_probes"] = [p.get("reason", p["status"]) for p in probes]
summary["abstention_all_typed"] = all(p["status"] == "abstain" for p in probes)
worst = sorted(recs, key=lambda r: -abs(r["err_pct"]["gm_id_per_v"]))[:5]
summary["worst_gm_id_points"] = [
    {k: r[k] for k in ("device", "corner", "l_um", "vds_or_v", "vgs_or_v",
                       "w_um", "saturation")} | {"err_pct": r["err_pct"]}
    for r in worst]
json.dump(dict(summary=summary, records=recs),
          open(f"{ROOT}/data/holdout.json", "w"), indent=1)
print(json.dumps(summary, indent=1))
