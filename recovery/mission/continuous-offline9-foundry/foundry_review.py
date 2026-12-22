#!/usr/bin/env python3
"""Offline9 Task B: foundry query pack review arithmetic + redaction scan.
0 live/ngspice/MC, nothing sent. Labels [M] recorded policy-C, [D] derived,
[P] proposed template, [U] unknown/vendor-quote input. No prices invented:
costing is parametric in owner/vendor-supplied unit costs."""
import json, math, re
from pathlib import Path

MISSION = Path(__file__).resolve().parent.parent
PACK = MISSION / "continuous-policy-c-exec" / "FOUNDRY_QUERY_PACK.md"

# [M] policy-C recorded values (REPORT.md / results.json c1/c4 summaries)
F0_ND, F1_ND, NONFLICKER, TOTAL_BUDGET = 4.803, 16.206, 3.25, 7.99  # uVrms
RATIO_TT, RATIO_MEAN = 3.374, 3.371

def breakeven():
    allow = math.sqrt(TOTAL_BUDGET**2 - NONFLICKER**2)
    return {"flicker_allow_uv": allow, "k_star": allow / F0_ND}

def guardband_area(k_assumed):
    """[D] If true flicker = k x f0 and ALL dominant flicker area scales by G
    at const W/L+Id (PSD~1/area, policy-C C3 e_n x0.484-0.493 for x4 [M]),
    ND scales 1/sqrt(G); G needed to restore k*=breakeven. Lower bound only:
    mirror/cascode/bias shares, caps, settling, matching not scaled."""
    ks = breakeven()["k_star"]
    return (k_assumed / ks) ** 2 if k_assumed > ks else 1.0

def sndr_db(k, mvpk=201.0):
    nd = math.hypot(k * F0_ND, NONFLICKER) * 1e-6
    return 20 * math.log10((mvpk * 1e-3 / math.sqrt(2)) / nd)

def n_for_percentile_bound(p, conf=0.95):
    """[D] Nonparametric: n iid dies so sample max >= true p-quantile w.p. conf.
    P(max<q_p)=p^n <= 1-conf."""
    return math.ceil(math.log(1 - conf) / math.log(p))

def n_for_mean_relerr(cv, relerr, z=1.96):
    """[D] n to estimate mean flicker PSD/ND to +-relerr (normal approx), cv=sigma/mean [U]."""
    return math.ceil((z * cv / relerr) ** 2)

# Redaction scan: tokens that must NOT appear in any externally sent text.
FORBIDDEN = [r"vishnu", r"gmail", r"github", r"smart-meter-soc", r"ai-analog",
             r"/home/", r"sha256", r"\bcommit\b", r"AEIC", r"DLMS", r"firmware",
             r"relay", r"tariff", r"crypto"]  # "No RTL/layout/IP" in pack = absence claim, benign
# Amber = present in pack, private/NDA channel only (product/sizing disclosure)
AMBER = ["smart-meter", "85 dB", "201 mV", "130/1.8", "110/7.9", "30/2",
         "120/4", "40/4", "48 µA", "60 µA", "1.52", "chopping"]

def redaction_scan(text):
    forb = [p for p in FORBIDDEN if re.search(p, text, re.I)]
    amber = [a for a in AMBER if a in text]
    emails = re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    urls = re.findall(r"https?://\S+", text)
    return {"forbidden_hits": forb, "amber_present": amber,
            "emails": emails, "urls": urls,
            "public_safe_as_is": not forb and not amber and not emails}

def test_structure_matrix():
    """[P] Minimum DUT set to answer Q1/Q2/Q3/Q6/Q8 on silicon if foundry silent.
    Geometries [M] pack; area ladder tests 1/WL law + percentile at use geom."""
    dut = []
    for dev, geom, id_ua in [("pfet_03v3 input", "130/1.8", 48),
                             ("nfet_03v3 fold", "110/7.9", 60),
                             ("pfet_03v3 mirror_src", "30/2", None),
                             ("pfet_03v3 mirror_casc", "120/4", None),
                             ("nfet_03v3 cascode", "40/4", None)]:
        for area in (0.25, 1.0, 4.0):
            dut.append({"device": dev, "geom_um": geom, "area_scale": area,
                        "id_ua_nom": id_ua})
    return dut

def costing_template(unit):
    """[P/U] Parametric total. unit = dict of vendor/owner quotes (currency-
    agnostic). Missing keys => reported, never defaulted to invented prices."""
    lines = {  # price key -> qty key (None = fixed x1)
        "mpw_or_mask_share": None, "wafer_lot_share": None,
        "package_per_die": "n_die", "pcb_and_fixture": None,
        "lab_rate_per_hour": "lab_hours", "lna_psd_analyser_access": None,
        "design_rate_per_hour": "design_hours", "respins_or_remeasure": None,
    }
    total, missing = 0.0, []
    for name, qty_key in lines.items():
        price = unit.get(name)
        qty = 1 if qty_key is None else unit.get(qty_key)
        if price is None or qty is None:
            missing.append(name if price is None else qty_key)
        else:
            total += price * qty
    return {"known_subtotal": total, "missing_inputs": missing,
            "complete": not missing}

def main():
    pack = PACK.read_text()
    out = {
        "labels": "M=recorded policy-C, D=derived here, P=proposed, U=unknown/quote",
        "breakeven": breakeven(),
        "ratio_check": {"f1_over_f0": F1_ND / F0_ND, "recorded_tt": RATIO_TT,
                        "recorded_mean_pvt": RATIO_MEAN,
                        "pack_claims_3p38": True},
        "sndr_at_k": {str(k): round(sndr_db(k), 2) for k in (1, 1.52, 2, 2.5, 3.371)},
        "guardband_area_factor": {str(k): round(guardband_area(k), 3)
                                  for k in (1.52, 1.75, 2, 2.5, 3, 3.371)},
        "sample_size_percentile_bound_95conf": {f"p{p}": n_for_percentile_bound(p)
                                                for p in (0.90, 0.95, 0.99, 0.999)},
        "sample_size_mean_10pct": {f"cv{cv}": n_for_mean_relerr(cv, 0.10)
                                   for cv in (0.3, 0.5, 1.0)},
        "redaction_scan_pack": redaction_scan(pack),
        "pack_words": len(pack.split()),
        "test_structure_dut_count": len(test_structure_matrix()),
        "test_structure_duts": test_structure_matrix(),
        "costing_no_quotes": costing_template({}),
        "sent": False, "live_spend": {"ngspice": 0, "mc": 0, "behavioural": 0},
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("breakeven", "sndr_at_k",
          "guardband_area_factor", "sample_size_percentile_bound_95conf",
          "redaction_scan_pack", "costing_no_quotes")}, indent=1))

if __name__ == "__main__":
    main()
