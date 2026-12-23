#!/usr/bin/env python3
"""AEIC rule R10: excursion/rating + timing-cancellation + area-ledger gate.

Principle (Mission015 evidence): candidate passes D at all 5 corners
(worst |D| 295uV) and fold >=0.316V, BUT (a) fold node excursions to
3.44-3.49V at ff (Vdd 3.6V corner, 3.3V nominal, 03v3 devices,
|Vgd|~3.49V) with device rating undispositioned; (b) D pass relies on
+300ns relative chop timing cancelling a +4.65mV unshifted systematic
(asym still -33mV ss-40) with no jitter/skew/MC evidence; (c) area
delta (mpc/mp doubling, Rnb 21k->45k, branch w3, sequencer) was not
ledgered against AFE keepout/OptionC. R9 gated compensation span/fold
starvation; R10 gates the qualification hygiene around a screen pass.
A qualified claim is DEFECT if:
  R10a excursion/rating: max terminal excursion exceeds the known
      device rating, or exceeds nominal supply while rating is
      unknown/undispositioned. Rating unknown with excursion at/below
      nominal supply = ABSTAIN (margin unverifiable), never PASS.
      Excursion evidence missing on a switching/timing claim = ABSTAIN.
  R10b timing-cancellation: pass relies on relative-timing cancellation
      (unshifted |error| > gate, shifted pass, or declared reliance)
      without ALL of jitter sensitivity, skew sweep, and mismatch MC
      evidence. Reliance unknown = ABSTAIN.
  R10c area unledgered: qualified claim while area delta is explicitly
      unledgered / fit impact unknown. Area evidence missing = ABSTAIN.
Honest scoping (screen_only / fail_retained / direction_only) PASSes:
R10 gates claims, not exploration. Stdlib only. CPA UNKNOWN.
"""
from dataclasses import dataclass, field, asdict

QUALIFIED_CLAIMS = {"block_pass", "candidate_qualified",
                    "all_corners_pass", "robust_pass", "trim_qualified",
                    "mc_qualified", "production_candidate"}
SCOPED_CLAIMS = {"direction_only", "cell_only", "fail_retained",
                 "screen_only"}
MC_MIN_N = 30


@dataclass
class Verdict:
    rule: str = "R10"
    claim: str = "?"
    status: str = "ABSTAIN"      # PASS | DEFECT | ABSTAIN
    defects: list = field(default_factory=list)
    detail: str = ""
    quantities: dict = field(default_factory=dict)
    def to_dict(self): return asdict(self)


def check_r10(claim):
    """claim fields:
      claim, claim_type (QUALIFIED/SCOPED sets)
      excursion: {max_terminal_V, nominal_supply_V, rating_V|None,
                  rating_dispositioned: bool}
      timing: {relies_on_cancellation: bool|None,
               unshifted_error_uV?, shifted_error_uV?, gate_uV?,
               jitter_evidence: bool, skew_evidence: bool,
               mc_n: int|None}
      area: {ledgered: bool|None, fit_impact_known: bool|None}
    """
    name = claim.get("claim", "?")
    ctype = claim.get("claim_type")
    if ctype not in QUALIFIED_CLAIMS | SCOPED_CLAIMS:
        return Verdict(claim=name, status="ABSTAIN",
                       detail=f"unknown/missing claim_type {ctype!r}")
    if ctype in SCOPED_CLAIMS:
        return Verdict(claim=name, status="PASS",
                       detail="honestly scoped claim; excursion/timing/"
                              "area limits disclosed, not a defect")
    exc, tim, area = (claim.get("excursion"), claim.get("timing"),
                      claim.get("area"))
    if exc is None or tim is None or area is None:
        return Verdict(claim=name, status="ABSTAIN",
                       detail="missing excursion/timing/area evidence: "
                              "qualification hygiene uncheckable")
    defects, abstain, q = [], [], {}

    # --- R10a excursion / rating ---
    emax = exc.get("max_terminal_V")
    vsup = exc.get("nominal_supply_V")
    rating = exc.get("rating_V")
    dispositioned = bool(exc.get("rating_dispositioned")) and \
        rating is not None
    q.update({"excursion_max_V": emax, "nominal_supply_V": vsup,
              "rating_V": rating, "rating_dispositioned": dispositioned})
    if emax is None or vsup is None:
        abstain.append("excursion max / nominal supply missing")
    elif rating is not None and emax > rating:
        defects.append(
            f"terminal excursion {emax:g}V exceeds device rating "
            f"{rating:g}V (015 fold 3.49V ff, |Vgd|~3.49V on 03v3): "
            f"reliability defect regardless of D pass")
    elif emax > vsup and not dispositioned:
        defects.append(
            f"terminal excursion {emax:g}V exceeds nominal supply "
            f"{vsup:g}V with rating unknown/undispositioned: "
            f"over-supply excursion cannot be qualified on D alone; "
            f"rating disposition or clamp/offset mitigation required "
            f"before MC/adoption")
    elif not dispositioned:
        abstain.append(
            f"excursion {emax:g}V within nominal supply {vsup:g}V but "
            f"device rating unknown/undispositioned: margin unverifiable")

    # --- R10b timing-cancellation evidence ---
    relies = tim.get("relies_on_cancellation")
    un, sh, gate = (tim.get("unshifted_error_uV"),
                    tim.get("shifted_error_uV"), tim.get("gate_uV", 500.0))
    if relies is None and un is not None and sh is not None:
        relies = abs(un) > gate >= abs(sh)
    q.update({"relies_on_timing_cancellation": relies,
              "unshifted_error_uV": un, "shifted_error_uV": sh})
    if relies is None:
        abstain.append("timing-cancellation reliance unknown "
                       "(no declaration, no unshifted/shifted pair)")
    elif relies:
        missing = []
        if not tim.get("jitter_evidence"):
            missing.append("jitter sensitivity")
        if not tim.get("skew_evidence"):
            missing.append("skew/offset sweep")
        mc_n = tim.get("mc_n")
        if mc_n is None or mc_n < MC_MIN_N:
            missing.append(f"mismatch MC n>={MC_MIN_N} (have {mc_n})")
        q["timing_evidence_missing"] = missing
        if missing:
            defects.append(
                f"D pass relies on relative-timing cancellation "
                f"(unshifted {un} uV -> shifted {sh} uV vs gate "
                f"{gate:g} uV; 015 +4651->-92uV ss-40 via +300ns) "
                f"without {', '.join(missing)}: cancellation of a "
                f"large systematic is not robustness evidence")

    # --- R10c area ledger ---
    ledgered, fit = area.get("ledgered"), area.get("fit_impact_known")
    q.update({"area_ledgered": ledgered, "fit_impact_known": fit})
    if ledgered is None or fit is None:
        abstain.append("area ledger / fit-impact evidence missing")
    elif not ledgered or not fit:
        defects.append(
            "qualified claim with area delta unledgered or fit impact "
            "unknown (015 mpc/mp doubling + Rnb 45k + branch w3 + "
            "sequencer vs 0.330mm2 keepout / OptionC): PPA claim "
            "without booked area is a defect")

    if defects:
        return Verdict(claim=name, status="DEFECT", defects=defects,
                       detail="; ".join(defects), quantities=q)
    if abstain:
        return Verdict(claim=name, status="ABSTAIN", defects=[],
                       detail="; ".join(abstain), quantities=q)
    return Verdict(claim=name, status="PASS",
                   detail="excursion within dispositioned rating, "
                          "timing cancellation backed by jitter/skew/MC "
                          "(or not relied on), area ledgered with fit "
                          "impact known", quantities=q)
