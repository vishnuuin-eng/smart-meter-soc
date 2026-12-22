#!/usr/bin/env python3
"""Offline10 foundry pack consistency checker. 0 live/ngspice/MC, nothing
sent, no push. Validates corrected pack+annex against mission records:
CURRENT_STATE.json, continuous-policy-c-exec/results.json (policy C),
continuous-offline9-foundry (F1-F6 source). Unverifiable items must stay
OWNER_FILL, never invented."""
import json, math, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MISSION = HERE.parent
PACK = HERE / "FOUNDRY_QUERY_PACK_CORRECTED.md"
ANNEX = HERE / "ANNEX_C1_C2_C4.md"
SHEET = HERE / "SEND_DECISION_SHEET.md"
POLICY_C = MISSION / "continuous-policy-c-exec" / "results.json"
CURRENT = MISSION / "CURRENT_STATE.json"

FORBIDDEN = [r"vishnu", r"gmail", r"github", r"smart-meter-soc", r"ai-analog",
             r"/home/", r"sha256", r"\bcommit\b", r"AEIC", r"DLMS", r"firmware",
             r"relay", r"tariff", r"crypto"]
AMBER = ["smart-meter", "85 dB", "201 mV", "130/1.8", "110/7.9", "30/2",
         "120/4", "40/4", "48 µA", "60 µA", "1.52", "chopping"]
STALE = ["78.8", "3.38", "×5.3", "5.3 PSD", "input 54%,", "fold 34%,",
         "mirror source 11%"]

def redaction_scan(text):
    forb = [p for p in FORBIDDEN if re.search(p, text, re.I)]
    amber = [a for a in AMBER if a in text]
    emails = re.findall(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", text)
    urls = re.findall(r"https?://\S+", text)
    return {"forbidden_hits": forb, "amber_present": amber,
            "emails": emails, "urls": urls,
            "public_safe": not forb and not amber and not emails and not urls}

def owner_fill_items(text):
    return [l.strip()[:120] for l in text.splitlines() if "OWNER_FILL" in l]

def check():
    pack, annex, sheet = PACK.read_text(), ANNEX.read_text(), SHEET.read_text()
    pc = json.loads(POLICY_C.read_text())
    cur = json.loads(CURRENT.read_text())
    c1s, c4s = pc["c1_summary"], pc["c4_summary"]
    tt_ratio = c1s["ratios"]["typical_t27"]
    k_star = c4s["breakeven_k"]
    checks = {}
    def c(name, ok, detail=""):
        checks[name] = {"pass": bool(ok), "detail": str(detail)}
    # F1 stale numbers gone, corrected numbers present & match records
    c("F1_no_stale", not [s for s in STALE if s in pack or s in annex],
      [s for s in STALE if s in pack or s in annex])
    c("F1_ratio_tt", f"{tt_ratio:.3f}" in pack and abs(tt_ratio - 3.374) < 0.001, tt_ratio)
    c("F1_ratio_mean_range", f"{c1s['ratio_mean']:.3f}" in pack
      and f"{c1s['ratio_min']:.3f}" in pack and f"{c1s['ratio_max']:.3f}" in pack)
    c("F1_sndr_78p7", "78.7 dB" in pack and "78.7" in annex)
    g = pc["c2_summary"]["groups"]
    for grp, s1, s2 in [("input", "54.2", "51.9"), ("fold", "34.4", "33.5"),
                        ("mirror_src", "11.4", "11.8")]:
        rec1 = g[grp]["rows"]["tt_f1"]["share1_base"] * 100
        rec2 = g[grp]["rows"]["tt_f1"]["share2"] * 100
        c(f"F1_share_{grp}", s1 in pack and s2 in pack
          and abs(rec1 - float(s1)) < 0.06 and abs(rec2 - float(s2)) < 0.06,
          f"rec {rec1:.2f}/{rec2:.2f}")
    area = (c1s["ratio_mean"] / k_star) ** 2
    c("F1_area_factor", "×4.92" in pack and abs(area - 4.92) < 0.02, round(area, 3))
    c("F1_breakeven", abs(k_star - 1.520) < 0.001 and "1.520" in pack, k_star)
    # F2 bias/OP: fingers, bulk, node V, Idd present; unrecorded flagged
    c("F2_fingers_bulk", all(s in pack for s in
      ["m13", "m11", "m3", "m12", "m4", "bulk", "149.8 µA", "1.458 V"]))
    c("F2_unrecorded_flagged", "Vgs−Vth" in pack and "Not recorded" in pack
      and pack.count("OWNER_FILL") >= 10, pack.count("OWNER_FILL"))
    # F3 provenance + provisional disclaimer
    c("F3_provenance", all(s in pack for s in
      ["gf180mcuD", "sm141064", "fnoimod=1", "ef=0.95", "2× in-band",
       "3.25 µVrms", "provisional", "not** a customer or regulatory"]))
    c("F3_pdk_rev_owner_fill", "PDK revision string approved for disclosure: `OWNER_FILL`" in pack)
    c("F3_current_state_pdk", "gf180mcuD" in cur["smart_meter"]["pdk"])
    c("F3_current_state_retained", "78.5-78.9" in cur["smart_meter"]["adc"]["fnoicor1"]
      and "FAIL" in cur["smart_meter"]["adc"]["amplitude_20mv"]
      and cur["smart_meter"]["adc"]["provisional_amplitude_mvpk"] == 201)
    # F4 new questions Q9-Q14
    c("F4_questions", all(f"{n}. **" in pack for n in range(1, 15))
      and all(s in pack for s in ["Aging / RTS", "Variance split",
      "Geometry binning", "NOIB/NOIC/ef qualification",
      "Statistical model access", "Errata / escalation"]))
    # F5 branches
    c("F5_branches", all(s in pack for s in
      ["Intermediate, 1.52 < k < 3.37", "Partial answer",
       "production PDK but not the open PDK", "No/ambiguous answer"]))
    # F6 send mechanics + annex, no internal report attachment
    c("F6_sender_placeholders", all(s in pack for s in
      ["Sender (person", "Recipient organisation", "Reply deadline",
       "ANNEX_C1_C2_C4.md", "Do **not** attach any internal report"]))
    c("F6_sheet_owner_fill", "OWNER_FILL" in sheet and "NOT SENT" in sheet)
    # Redaction / public_safe=False, private NDA only
    for name, text in [("pack", pack), ("annex", annex)]:
        s = redaction_scan(text)
        c(f"redaction_{name}", s["forbidden_hits"] == [] and s["emails"] == []
          and s["urls"] == [] and s["public_safe"] is False
          and len(s["amber_present"]) >= 6, s)
    c("private_nda_only", "Private / NDA channel only" in pack
      and "public_safe=False" in pack and "public_safe=False" in annex)
    c("not_sent_hold", "NOT SENT" in pack and "Adoption/freeze HOLD" in pack
      and "policy A" in pack)
    # Annex C4 arithmetic spot-check vs policy C records
    for k in ("k1.0", "k1.52", "k3.37"):
        rec = pc["c4"][k]["sndr_201_db"]
        c(f"annex_c4_{k}", f"{rec:.1f}" in annex, round(rec, 2))
    out = {"checks": checks,
           "all_pass": all(v["pass"] for v in checks.values()),
           "n_checks": len(checks),
           "owner_fill_pack": owner_fill_items(pack),
           "owner_fill_annex": owner_fill_items(annex),
           "owner_fill_sheet_count": sheet.count("OWNER_FILL"),
           "public_safe": False, "sent": False,
           "live_spend": {"ngspice": 0, "mc": 0, "behavioural": 0}}
    return out

def main():
    out = check()
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    for n, v in out["checks"].items():
        print(("PASS" if v["pass"] else "FAIL"), n, v["detail"][:100])
    print(f"{sum(v['pass'] for v in out['checks'].values())}/{out['n_checks']} "
          f"all_pass={out['all_pass']} public_safe={out['public_safe']} sent={out['sent']}")
    raise SystemExit(0 if out["all_pass"] else 1)

if __name__ == "__main__":
    main()
