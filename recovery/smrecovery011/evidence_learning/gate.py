#!/usr/bin/env python3
"""SM-RECOVERY-011 pre-sim / pre-commit gate integrating rules R1-R5.

Usage:
  gate.py --presim  plan.json     # check a planned sim/claim before running
  gate.py --precommit file...     # check artifacts about to be committed
  gate.py --artifacts             # retrospective run on 009/010/011 artifacts
                                  # + new negative/clean controls (metrics)

Exit 0 = PASS (skips allowed, reported), 1 = DEFECT, 2 = usage/IO error.
A check with no applicable input is SKIP, never PASS-by-silence in the
metrics: skips are counted separately so coverage cannot be inflated.

presim plan.json schema (all fields optional, unknown keys ignored):
 {"chop_claim": {"label": "...", "base_uV":..,"zero_sig_uV":..,
                 "chop_off_uV":.., "ron_variant_uV":..,"cl_variant_uV":..,
                 "stiff_bias_uV":..,"bias2x_uV":..,"bias4x_uV":..},
  "pga_rf": {"rf_ohm":..,"cf_F":..,"gain":..,"f_lo_Hz":..,"f_hi_Hz":..,
             "budget_uV":0.683679},
  "area_ledger": {"rows_kum2":[..],"routing_frac":..,
                  "stated_total_kum2":..,"keepout_kum2":..,"usable_kum2":..,
                  "fit_claimed":false},
  "blocker_register": {...} or "blocker_register_path": "...",
  "image": {"data_path":..,"image_path":..,"size":16384}}  # .hex or raw

precommit: dispatches by filename/content: BLOCKER_REGISTER.json -> R5,
*ledger*.json with ledgers/rows -> R4, adc_budget.json -> R2 budget
arithmetic, *.hex with sibling .bin -> R3.  Anything else SKIP.
"""
import argparse, json, math, pathlib, sys
import rules

HERE = pathlib.Path(__file__).parent
METER = HERE.parents[2]          # recovery/smrecovery011/evidence_learning -> meter/
REC = METER / "recovery"
PGA_BUDGET_UV = 0.683679


def finding(rule, status, detail, kind="check"):
    return {"rule": rule, "status": status, "detail": detail, "kind": kind}


# ------------------------------------------------------------------ checks
def check_r1(claim, kind="check"):
    if not claim:
        return finding("R1", "SKIP", "no chop claim in input", kind)
    label, ev = rules.diagnose_chop_error(
        claim["base_uV"], claim.get("zero_sig_uV"), claim.get("chop_off_uV"),
        claim.get("ron_variant_uV"), claim.get("cl_variant_uV"),
        claim.get("stiff_bias_uV"), claim.get("bias2x_uV"),
        claim.get("bias4x_uV"))
    claimed = claim.get("label")
    if label == "INSUFFICIENT_EVIDENCE" and claimed:
        return finding("R1", "DEFECT",
                       f"root-cause claim {claimed!r} without zero-sig/"
                       f"chop-off ablation", kind)
    if claimed and claimed != label:
        return finding("R1", "DEFECT",
                       f"claimed {claimed!r} != diagnosed {label!r} ev={ev}", kind)
    return finding("R1", "PASS", f"diagnosis {label}", kind)


def check_r2(pga, kind="check"):
    if not pga:
        return finding("R2", "SKIP", "no PGA Rf parameters in input", kind)
    budget = pga.get("budget_uV", PGA_BUDGET_UV)
    nd = rules.pseudo_rf_input_noise_uV(pga["rf_ohm"], pga["cf_F"],
                                       pga["gain"], pga["f_lo_Hz"],
                                       pga["f_hi_Hz"],
                                       pga.get("temp_K", 300.0))
    dc_ok = rules.rf_dc_ok(pga["rf_ohm"], pga["cf_F"], pga["f_lo_Hz"])
    if not dc_ok:
        return finding("R2", "DEFECT",
                       f"Rf={pga['rf_ohm']:.3g}ohm corner in/near band: DC "
                       f"gain not realised (noise {nd:.3f}uV is a false "
                       f"pass if quoted alone)", kind)
    if nd > budget:
        rf_min = rules.rf_min_for_budget(budget, pga["cf_F"], pga["gain"],
                                         pga["f_lo_Hz"], pga["f_hi_Hz"])
        return finding("R2", "DEFECT",
                       f"unchopped Rf noise {nd:.3f}uVrms > budget "
                       f"{budget}uVrms; need Rf>={rf_min:.3g}ohm or "
                       f"servo/reset" if rf_min else
                       f"unchopped Rf noise {nd:.3f}uVrms > budget "
                       f"{budget}uVrms; no Rf suffices, servo/reset", kind)
    return finding("R2", "PASS", f"Rf noise {nd:.3f}uVrms <= {budget}uVrms, "
                                 f"DC corner ok", kind)


def check_r3(data: bytes, img: bytes, size: int, kind="check", name="image"):
    defects = rules.audit_padded_image(data, img, size)
    if defects:
        return finding("R3", "DEFECT", f"{name}: {defects}", kind)
    return finding("R3", "PASS", f"{name}: {size}B pads exact NOP", kind)


def check_r4(led, kind="check", name="ledger"):
    if not led:
        return finding("R4", "SKIP", "no area ledger in input", kind)
    a = rules.audit_area_ledger(led["rows_kum2"], led["routing_frac"],
                                led["stated_total_kum2"], led["keepout_kum2"],
                                led["usable_kum2"])
    problems = []
    if not a["rollup_ok"]:
        problems.append(f"roll-up defect {a['rollup_defect_kum2']:+.3f}kum2 "
                        f"(computed {a['computed_total_kum2']:.3f} vs stated "
                        f"{led['stated_total_kum2']})")
    if led.get("fit_claimed") and not a["fits_keepout"]:
        problems.append(f"fit claimed but computed "
                        f"{a['computed_total_kum2']:.1f} > keepout "
                        f"{led['keepout_kum2']}kum2")
    if problems:
        return finding("R4", "DEFECT", f"{name}: " + "; ".join(problems), kind)
    return finding("R4", "PASS",
                   f"{name}: roll-up ok, computed "
                   f"{a['computed_total_kum2']:.1f}kum2 fits_keepout="
                   f"{a['fits_keepout']} (no fit claimed)", kind)


def check_r5(reg, kind="check", name="register"):
    if not reg:
        return finding("R5", "SKIP", "no blocker register in input", kind)
    if "counts" not in reg or "open_parents" not in reg.get("counts", {}):
        return finding("R5", "DEFECT",
                       f"{name}: counts schema lacks parent/child split "
                       f"(009-style mixed-level counts)", kind)
    defects = rules.audit_blocker_counts(reg)
    if defects:
        return finding("R5", "DEFECT", f"{name}: {defects}", kind)
    return finding("R5", "PASS",
                   f"{name}: parents {reg['counts']['open_parents']} open, "
                   f"children {reg['counts']['open_children']} open + "
                   f"{reg['counts']['corrected_children']} corrected", kind)


def read_hex(path):
    """Parse whitespace hex byte/word tokens (tb/soc_fw.hex format) or raw."""
    raw = pathlib.Path(path).read_bytes()
    try:
        toks = raw.decode().split()
        if toks and all(all(c in "0123456789abcdefABCDEF" for c in t)
                        and len(t) % 2 == 0 for t in toks):
            if all(len(t) == 8 for t in toks):
                # $readmemh word image: token is the 32-bit word value,
                # stored little-endian in the image (NOP 00000013 ->
                # bytes 13 00 00 00).  Byte-wise parsing here was a
                # gate false-positive caught on the post-fix hex.
                return b"".join(int(t, 16).to_bytes(4, "little")
                                for t in toks)
            return b"".join(bytes.fromhex(t) for t in toks)
    except UnicodeDecodeError:
        pass
    return raw


# ------------------------------------------------------------------- modes
def presim(plan):
    out = [check_r1(plan.get("chop_claim")), check_r2(plan.get("pga_rf")),
           check_r4(plan.get("area_ledger"))]
    reg = plan.get("blocker_register")
    if reg is None and plan.get("blocker_register_path"):
        reg = json.loads(pathlib.Path(plan["blocker_register_path"]).read_text())
    out.append(check_r5(reg))
    img = plan.get("image")
    if img:
        out.append(check_r3(pathlib.Path(img["data_path"]).read_bytes(),
                            read_hex(img["image_path"]), img["size"],
                            name=img["image_path"]))
    else:
        out.append(finding("R3", "SKIP", "no image in input"))
    return out


def precommit(paths):
    out = []
    for p in paths:
        p = pathlib.Path(p)
        if p.name == "BLOCKER_REGISTER.json":
            out.append(check_r5(json.loads(p.read_text()), name=str(p)))
        elif "ledger" in p.name and p.suffix == ".json":
            out += ledger_findings(json.loads(p.read_text()), "check", str(p))
        elif p.name == "adc_budget.json":
            out.append(budget_finding(json.loads(p.read_text()), str(p)))
        elif p.suffix == ".hex":
            bins = list(p.parent.glob("*.bin")) + \
                   list((METER / "fw").glob("soc_fw.bin"))
            if bins:
                out.append(check_r3(bins[0].read_bytes(), read_hex(p),
                                    16384, name=str(p)))
            else:
                out.append(finding("R3", "SKIP", f"{p}: no sibling .bin"))
        else:
            out.append(finding("-", "SKIP", f"{p}: no gate rule applies"))
    return out


def ledger_findings(doc, kind, name):
    """009 physical ledger format, or a flat presim-style ledger."""
    if "ledgers" in doc:
        return [check_r4({"rows_kum2": [r["area_kum2"] for r in v["rows"]],
                          "routing_frac": v["routing_frac_of_subtotal"],
                          "stated_total_kum2": v["stated_rollup_kum2"],
                          "keepout_kum2": v["keepout_kum2"],
                          "usable_kum2": v["usable_kum2"],
                          "fit_claimed": v.get("fit_claimed", False)},
                         kind, f"{name}:{k}")
                for k, v in doc["ledgers"].items()]
    if "rows_kum2" in doc:
        return [check_r4(doc, kind, name)]
    return [finding("R4", "SKIP", f"{name}: not an area ledger", kind)]


def budget_finding(doc, name):
    """R2-adjacent arithmetic: PGA max must satisfy hypot(max,3.25/8)=total
    and 0.69uV must fail (no rounding to pass)."""
    acc, asm = doc["acceptance"], doc["assumptions"]
    total = acc["total_nd_max_20mV_uVrms"]
    expect = math.sqrt(total**2 - (asm["downstream_nd_uVrms"] /
                                   asm["pga_gain"])**2)
    if abs(expect - acc["pga_input_noise_max_uVrms"]) > 1e-6:
        return finding("R2", "DEFECT",
                       f"{name}: PGA max {acc['pga_input_noise_max_uVrms']} "
                       f"!= derived {expect:.6f}uV")
    return finding("R2", "PASS",
                   f"{name}: PGA max {expect:.6f}uV consistent, "
                   f"0.69uV correctly fails")


def artifacts():
    """Retrospective gate run.  kind tags drive honest metrics:
    known_defect = defect already documented in 009/010 (detection,
    not a new save); clean = must PASS (a DEFECT here is a false
    positive); negative_control = new injected defect, must be caught."""
    out = []
    # --- 009 artifacts
    out.append(check_r5(json.loads(
        (REC / "smrecovery009/BLOCKER_REGISTER.json").read_text()),
        "known_defect", "009 BLOCKER_REGISTER"))
    out += ledger_findings(json.loads(
        (REC / "smrecovery009/physical/ledger.json").read_text()),
        "known_defect", "009 physical ledger")
    out.append(budget_finding(json.loads(
        (REC / "smrecovery009/adc_budget.json").read_text()),
        "009 adc_budget"))
    out[-1]["kind"] = "clean"
    data = (METER / "fw/soc_fw.bin").read_bytes()
    out.append(check_r3(data, read_hex(
        REC / "smrecovery009/fw/original/soc_fw.hex"), 16384,
        "known_defect", "009 original soc_fw.hex (pre-fix)"))
    out.append(check_r2({"rf_ohm": 100e9, "cf_F": 1e-12, "gain": 8,
                         "f_lo_Hz": 40, "f_hi_Hz": 500},
                        "known_defect"))   # 009 pseudo-Rf blocker
    out.append(check_r1({"label": "CHOP_CHARGE_SETTLING", "base_uV": 664.5,
                         "zero_sig_uV": 653.5, "chop_off_uV": 15.3,
                         "ron_variant_uV": 684.6, "cl_variant_uV": 661.0,
                         "stiff_bias_uV": 654.6, "bias2x_uV": 157.3,
                         "bias4x_uV": -58.9}, "clean"))
    # --- 010 artifacts
    out.append(check_r5(json.loads(
        (REC / "smrecovery010/evidence_learning/BLOCKER_REGISTER.json")
        .read_text()), "clean", "010 BLOCKER_REGISTER"))
    # --- 011 artifacts (this workstream)
    out.append(check_r5(json.loads((HERE / "BLOCKER_REGISTER.json").read_text()),
                        "clean", "011 BLOCKER_REGISTER"))
    out.append(check_r3(data, read_hex(METER / "tb/soc_fw.hex"), 16384,
                        "clean", "current tb/soc_fw.hex (post-fix)"))
    # --- new negative controls (one+ per rule, values not in 009/010)
    out.append(check_r1({"label": "CHOP_CHARGE_SETTLING", "base_uV": 900,
                         "zero_sig_uV": 30, "chop_off_uV": 10,
                         "bias2x_uV": 200}, "negative_control"))
    out.append(check_r1({"label": "CHOP_CHARGE_SETTLING", "base_uV": 900},
                        "negative_control"))  # claim without ablation
    out.append(check_r2({"rf_ohm": 1e6, "cf_F": 1e-12, "gain": 8,
                         "f_lo_Hz": 40, "f_hi_Hz": 500},
                        "negative_control"))  # small-Rf false-pass trap
    out.append(check_r2({"rf_ohm": 500e9, "cf_F": 0.5e-12, "gain": 8,
                         "f_lo_Hz": 40, "f_hi_Hz": 500, "budget_uV": 0.25},
                        "negative_control"))
    bad_data = bytes(range(256)) * 39 + b"\x01\x02\x03"   # 9987 B, 3 mod 4
    bad_img = bad_data + rules.NOP * ((16384 - len(bad_data)) // 4)
    out.append(check_r3(bad_data, bad_img, 16384, "negative_control",
                        "synthetic rotated-pad image len=9987"))
    out.append(check_r4({"rows_kum2": [40, 30, 20, 19.548],
                         "routing_frac": 0.20, "stated_total_kum2": 108.0,
                         "keepout_kum2": 150.0, "usable_kum2": 135.0,
                         "fit_claimed": True}, "negative_control",
                        "synthetic double-count ledger"))
    reg = json.loads((HERE / "BLOCKER_REGISTER.json").read_text())
    reg["counts"]["open_parents"] = 11      # silently retire a parent
    out.append(check_r5(reg, "negative_control",
                        "011 register with open_parents corrupted 12->11"))
    # --- new clean controls (false-positive check)
    out.append(check_r2({"rf_ohm": 3e12, "cf_F": 1e-12, "gain": 8,
                         "f_lo_Hz": 40, "f_hi_Hz": 500, "budget_uV": 0.25},
                        "clean"))
    out.append(check_r4({"rows_kum2": [40, 30, 20], "routing_frac": 0.20,
                         "stated_total_kum2": 108.0, "keepout_kum2": 150.0,
                         "usable_kum2": 135.0, "fit_claimed": True}, "clean",
                        "synthetic honest-fit ledger"))
    good_data = bytes(range(256)) * 40 + b"\x07"          # 10241 B
    out.append(check_r3(good_data, rules.pad_image(good_data, 16384), 16384,
                        "clean", "synthetic correct image len=10241"))
    out.append(check_r1({"label": "SIGNAL_DEPENDENT_NOT_CHOP_CHARGE",
                         "base_uV": 500, "zero_sig_uV": 10,
                         "chop_off_uV": 5, "bias2x_uV": 100}, "clean"))
    return out


def metrics(findings):
    def sel(kind, status=None):
        return [f for f in findings if f["kind"] == kind
                and (status is None or f["status"] == status)]
    neg, clean, known = (sel("negative_control"), sel("clean"),
                         sel("known_defect"))
    return {
        "checks_total": len(findings),
        "pass": len([f for f in findings if f["status"] == "PASS"]),
        "defect": len([f for f in findings if f["status"] == "DEFECT"]),
        "skip": len([f for f in findings if f["status"] == "SKIP"]),
        "known_defects_detected": f"{len(sel('known_defect','DEFECT'))}/{len(known)}",
        "negative_controls_caught": f"{len(sel('negative_control','DEFECT'))}/{len(neg)}",
        "false_positives_on_clean": f"{len(sel('clean','DEFECT'))}/{len(clean)}",
        "sims_run_by_gate": 0,
        "sims_avoided": "UNKNOWN - retrospective detection only; no "
                        "prospective trial yet, no saving claimed",
        "CPA": "UNKNOWN - no cost-per-accepted-outcome baseline exists; "
               "gate wall time is seconds of CPU, but engineer-time "
               "saved per defect class is unmeasured",
        "prospective_protocol": "run gate.py --presim on every planned "
            "sim batch and --precommit on every staged artifact next "
            "mission; count (a) defects caught pre-sim/pre-commit, "
            "(b) same-class defects found late (target 0), (c) false "
            "positives blocking clean work, (d) sims in batches the "
            "gate stopped. Only then estimate sims avoided / CPA.",
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--presim", metavar="PLAN.json")
    ap.add_argument("--precommit", nargs="+", metavar="FILE")
    ap.add_argument("--artifacts", action="store_true")
    ap.add_argument("--json", metavar="OUT.json")
    a = ap.parse_args(argv)
    if a.presim:
        findings = presim(json.loads(pathlib.Path(a.presim).read_text()))
    elif a.precommit:
        findings = precommit(a.precommit)
    elif a.artifacts:
        findings = artifacts()
    else:
        ap.print_help()
        return 2
    for f in findings:
        print(f"[{f['status']:6}] {f['rule']:3} ({f['kind']}) {f['detail']}")
    m = metrics(findings) if a.artifacts else None
    if m:
        print("\nMETRICS " + json.dumps(m, indent=1))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(
            {"findings": findings, "metrics": m}, indent=1) + "\n")
    # In --artifacts mode DEFECTs are expected (known/negative controls);
    # exit 1 only if a clean control false-positives or a control is missed.
    if a.artifacts:
        bad = [f for f in findings
               if (f["kind"] == "clean" and f["status"] == "DEFECT")
               or (f["kind"] in ("known_defect", "negative_control")
                   and f["status"] != "DEFECT")]
        print(f"\nGATE SELF-CHECK: {'FAIL ' + str(bad) if bad else 'OK'}")
        return 1 if bad else 0
    return 1 if any(f["status"] == "DEFECT" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
