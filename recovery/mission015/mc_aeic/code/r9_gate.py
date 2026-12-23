#!/usr/bin/env python3
"""AEIC rule R9: opposite-corner / sign-flip compensation gate.

Principle (Mission014 evidence, two independent blocks):
  * Chopper: swing-up helped ff-40 (+1445->+1203uV) but worsened ss-40
    (3050->3971-5332uV); shrink w0.6/TG2/2 passes tt-53/ff125-265/
    ss125-76/ss-40+241 but ff-40+793uV FAIL, D sign flips cold+/warm-,
    and ss fold plateau is starved (0.121V ss-40, 0.191V ss125 vs
    0.30V target). A fixed 1.6V rail / fixed sizing cannot close
    corners whose error moves in opposite directions; the stated fix
    class is a process/temperature-tracking branch rail and/or
    nb_cascn fold restoration, then re-tune charge at restored bias.
  * PGA packet trim: fixed tt packet residual -372 ss125 / -72 ff-40 /
    -653 ss-40 uV/us; required packet Q_req spans -1.27..+5.11 fC/cyc
    (sign flip at ss-40). A unipolar / room-temperature-only trim
    cannot cover a bipolar, temperature-moving requirement; bipolar
    temperature-tracking (sampled servo) trim is mandatory.

R9 therefore gates the COMPENSATION MECHANISM, where R8 gated element
realization + cold headroom. A qualified claim is DEFECT if:
  R9a sign-flip: required compensation (or residual error) changes sign
      across corners and the mechanism is fixed/unipolar/none, or its
      range does not cover both signs;
  R9b span coverage: compensation range does not cover the measured
      required span with >=SPAN_MARGIN_FRAC of span headroom each side
      (stated heuristic), or trim resolution is too coarse for the
      stated residual allowance (step/2 * sensitivity > allowance);
  R9c starvation-bought pass: D passes at a corner only with fold
      plateau < FOLD_MIN_V (any corner, not only cold -- extends R8)
      and no fold-restoration / tracking-rail evidence at that corner;
  R9d tracking claimed, not shown: tracking/bipolar/servo mechanism
      claimed qualified but measured at <2 corners, or at no cold
      corner, or fold still < FOLD_MIN_V after claimed restoration.
Missing evidence is ABSTAIN, never PASS. Honest scoping
(fail_retained / direction_only / screen_only) PASSes: R9 gates
claims, not exploration. Thresholds are stated heuristics.
Stdlib only. CPA UNKNOWN (unchanged).
"""
import math
from dataclasses import dataclass, field, asdict

FOLD_MIN_V = 0.30
SPAN_MARGIN_FRAC = 0.20      # headroom each side, fraction of required span
COLD_TEMP_C = -40
QUALIFIED_CLAIMS = {"block_pass", "candidate_qualified",
                    "all_corners_pass", "robust_pass", "trim_qualified"}
SCOPED_CLAIMS = {"direction_only", "cell_only", "fail_retained",
                 "screen_only"}
FIXED_KINDS = {"fixed_rail", "fixed_trim", "unipolar_trim",
               "fixed_sizing", "none"}
TRACKING_KINDS = {"tracking_rail", "bipolar_trim", "sampled_servo",
                  "fold_restoration", "tracking_rail+fold_restoration",
                  "bipolar_tracking_trim"}


@dataclass
class Verdict:
    rule: str = "R9"
    claim: str = "?"
    status: str = "ABSTAIN"      # PASS | DEFECT | ABSTAIN
    defects: list = field(default_factory=list)
    detail: str = ""
    quantities: dict = field(default_factory=dict)
    def to_dict(self): return asdict(self)


def required_bits(span, step):
    """Bits to cover span at given step (ceil log2 of steps+1)."""
    if span <= 0 or step <= 0:
        return None
    return math.ceil(math.log2(span / step + 1))


def check_r9(claim):
    """claim fields:
      claim, claim_type (QUALIFIED/SCOPED sets)
      corners: {name: {temp_C, D_uV?, gate_uV?, fold_node_V?,
                        required_comp?, residual?}}
        required_comp: signed compensation required at that corner
          (e.g. PGA Q_req fC/cyc; chopper signed D as error to cancel)
        residual: signed residual after applied compensation
      compensation: {kind, range_min?, range_max?, trim_step?,
                     sensitivity?, residual_allowance?, trim_bits?,
                     measured_corners? [names], fold_restored? bool}
    """
    name = claim.get("claim", "?")
    ctype = claim.get("claim_type")
    if ctype not in QUALIFIED_CLAIMS | SCOPED_CLAIMS:
        return Verdict(claim=name, status="ABSTAIN",
                       detail=f"unknown/missing claim_type {ctype!r}")
    corners = claim.get("corners")
    comp = claim.get("compensation")
    if corners is None or comp is None:
        return Verdict(claim=name, status="ABSTAIN",
                       detail="missing corners and/or compensation evidence")
    kind = comp.get("kind")
    if kind not in FIXED_KINDS | TRACKING_KINDS:
        return Verdict(claim=name, status="ABSTAIN",
                       detail=f"unknown/missing compensation kind {kind!r}")
    defects, q = [], {"compensation_kind": kind}
    qualified = ctype in QUALIFIED_CLAIMS

    # --- required-compensation span / sign flip (R9a/R9b) ---
    req = {k: v["required_comp"] for k, v in corners.items()
           if v.get("required_comp") is not None}
    resid = {k: v["residual"] for k, v in corners.items()
             if v.get("residual") is not None}
    sign_src = req or resid
    if sign_src:
        vals = list(sign_src.values())
        q["required_span"] = [min(vals), max(vals)]
        q["sign_flip"] = min(vals) < 0 < max(vals)
        q["sign_source"] = "required_comp" if req else "residual"
    else:
        q["sign_flip"] = None

    if qualified and q["sign_flip"] and kind in FIXED_KINDS:
        defects.append(
            f"sign-flipping required compensation {q['required_span']} "
            f"across corners closed by {kind}: fixed/unipolar mechanism "
            f"cannot cover both signs (014 chopper cold+/warm- D; PGA "
            f"Q_req -1.27..+5.11 fC) -- tracking rail / bipolar trim "
            f"evidence required")

    rmin, rmax = comp.get("range_min"), comp.get("range_max")
    if req and qualified:
        if rmin is None or rmax is None:
            if kind in TRACKING_KINDS or kind == "unipolar_trim":
                return Verdict(claim=name, status="ABSTAIN", defects=defects,
                               detail="compensation range_min/range_max "
                                      "missing: span coverage uncheckable",
                               quantities=q)
        else:
            lo, hi = q["required_span"]; span = hi - lo
            need_lo, need_hi = lo - SPAN_MARGIN_FRAC * span, \
                hi + SPAN_MARGIN_FRAC * span
            q["range"] = [rmin, rmax]
            q["range_needed_with_margin"] = [round(need_lo, 4),
                                             round(need_hi, 4)]
            if rmin > need_lo or rmax < need_hi:
                defects.append(
                    f"compensation range [{rmin:g},{rmax:g}] does not "
                    f"cover required span [{lo:g},{hi:g}] with "
                    f"{SPAN_MARGIN_FRAC:.0%} headroom each side "
                    f"(need [{need_lo:.3g},{need_hi:.3g}]); corner/MC "
                    f"excursion beyond measured span is unbudgeted")

    # --- trim resolution (R9b, when fields supplied) ---
    step, sens, allow = (comp.get("trim_step"), comp.get("sensitivity"),
                         comp.get("residual_allowance"))
    if qualified and step is not None and sens is not None \
            and allow is not None:
        q["quant_residual_worst"] = round(step / 2 * sens, 4)
        if step / 2 * sens > allow:
            defects.append(
                f"trim step {step:g} x sensitivity {sens:g}: worst "
                f"quantisation residual {step/2*sens:.3g} > allowance "
                f"{allow:g}")
    if qualified and req and step is not None \
            and comp.get("trim_bits") is not None:
        need = required_bits(q["required_span"][1] - q["required_span"][0],
                             step)
        q["trim_bits_needed_for_span"] = need
        if comp["trim_bits"] < need:
            defects.append(
                f"trim_bits {comp['trim_bits']} < {need} needed to cover "
                f"required span at step {step:g}")

    # --- starvation-bought pass / fold restoration (R9c/R9d) ---
    fold = {k: v["fold_node_V"] for k, v in corners.items()
            if v.get("fold_node_V") is not None}
    if fold:
        q["fold_min_V"] = min(fold.values())
        q["fold_starved_corners"] = sorted(
            k for k, v in fold.items() if v < FOLD_MIN_V)
    restored = bool(comp.get("fold_restored")) or \
        "fold_restoration" in kind
    if qualified and fold and q.get("fold_starved_corners"):
        dpass_starved = [k for k in q["fold_starved_corners"]
                         if corners[k].get("D_uV") is not None
                         and abs(corners[k]["D_uV"])
                         <= corners[k].get("gate_uV", 500.0)]
        if dpass_starved and not restored:
            defects.append(
                f"D PASS at {dpass_starved} bought with fold plateau "
                f"<{FOLD_MIN_V}V (min {q['fold_min_V']:g}V): starvation, "
                f"not headroom (014 shrink ss-40 fold 0.121V); fold "
                f"restoration (nb_cascn raise) / tracking rail + gain/"
                f"settling re-verify required before qualified claim")
        if restored:
            defects.append(
                f"fold restoration claimed but fold still "
                f"<{FOLD_MIN_V}V at {q['fold_starved_corners']} "
                f"(min {q['fold_min_V']:g}V): restoration not shown")

    # --- tracking claimed, not shown (R9d) ---
    if qualified and kind in TRACKING_KINDS:
        measured = comp.get("measured_corners")
        if measured is None:
            return Verdict(claim=name, status="ABSTAIN", defects=defects,
                           detail="tracking mechanism claimed but "
                                  "measured_corners missing",
                           quantities=q)
        q["measured_corners"] = list(measured)
        cold_measured = [k for k in measured
                         if corners.get(k, {}).get("temp_C") is not None
                         and corners[k]["temp_C"] <= COLD_TEMP_C]
        if len(measured) < 2 or not cold_measured:
            defects.append(
                f"tracking/bipolar mechanism qualified on measured "
                f"corners {list(measured)}: need >=2 corners incl. a "
                f"cold (<={COLD_TEMP_C}C) corner -- single-point (tt) "
                f"trim evidence is exactly the 014 PGA failure mode")

    if defects:
        return Verdict(claim=name, status="DEFECT", defects=defects,
                       detail="; ".join(defects), quantities=q)
    scope = ("honestly scoped claim; opposite-corner/sign-flip limits "
             "disclosed, not a defect" if not qualified else
             "compensation covers sign-flip span with margin, fold "
             "restored/tracked, cold evidence present")
    return Verdict(claim=name, status="PASS", detail=scope, quantities=q)
