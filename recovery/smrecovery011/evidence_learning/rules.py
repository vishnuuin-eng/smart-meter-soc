#!/usr/bin/env python3
"""AEIC reusable rules extracted SM-RECOVERY-010 from 009 evidence.

Each rule is executable and falsifiable.  Provenance (009 measured values)
is in report.md; these functions encode the *general* rule, not the
009 numbers, so they can be regression-tested on independent variants.
"""
import math

K_B = 1.380649e-23
NOP = b"\x13\x00\x00\x00"  # RISC-V NOP 0x00000013, little-endian

# ---------------------------------------------------------------- R1 chop
def diagnose_chop_error(base_uV, zero_sig_uV, chop_off_uV,
                        ron_variant_uV=None, cl_variant_uV=None,
                        stiff_bias_uV=None, bias2x_uV=None, bias4x_uV=None):
    """Classify a chopper offset/settling error from ablation evidence.

    Rule (009): a chop-created per-cycle charge/settling error is
    signal-independent (zero-signal ~= base), vanishes chop-off, is
    insensitive to switch Ron / load C / bias-node stiffness, and
    shrinks strongly with bias current (gm/internal-node BW).
    Returns (label, evidence dict).  Never diagnose from base alone:
    missing zero-signal or chop-off ablation -> INSUFFICIENT_EVIDENCE.
    """
    if zero_sig_uV is None or chop_off_uV is None:
        return "INSUFFICIENT_EVIDENCE", {"missing": "zero_sig/chop_off ablation"}
    b = abs(base_uV)
    if b == 0:
        return "NO_ERROR", {}
    ev = {
        "signal_independent": abs(zero_sig_uV - base_uV) <= 0.25 * b,
        "chop_created": abs(chop_off_uV) <= 0.15 * b,
        "ron_insensitive": ron_variant_uV is None or abs(ron_variant_uV - base_uV) <= 0.25 * b,
        "cl_insensitive": cl_variant_uV is None or abs(cl_variant_uV - base_uV) <= 0.25 * b,
        "stiff_bias_insensitive": stiff_bias_uV is None or abs(stiff_bias_uV - base_uV) <= 0.25 * b,
        "bias_sensitive": (bias2x_uV is not None and abs(bias2x_uV) <= 0.5 * b)
                          or (bias4x_uV is not None and abs(bias4x_uV) <= 0.5 * b),
    }
    if ev["signal_independent"] and ev["chop_created"] and ev["bias_sensitive"] \
            and ev["ron_insensitive"] and ev["cl_insensitive"] and ev["stiff_bias_insensitive"]:
        return "CHOP_CHARGE_SETTLING", ev
    if not ev["signal_independent"]:
        return "SIGNAL_DEPENDENT_NOT_CHOP_CHARGE", ev
    if not ev["chop_created"]:
        return "PRESENT_WITHOUT_CHOP_NOT_CHOP_CREATED", ev
    return "UNRESOLVED_ABLATION_PATTERN", ev


def chop_settling_residual_uV(step_uV, half_period_s, tau_s):
    """Residual after one chop half-period of exponential settling."""
    return step_uV * math.exp(-half_period_s / tau_s)


def tau_for_residual(step_uV, budget_uV, half_period_s):
    """Max internal-node tau so residual <= budget.  Design rule:
    half_period >= tau * ln(step/budget); budget tau, not just DC gain."""
    if budget_uV <= 0 or step_uV <= budget_uV:
        raise ValueError("need step > budget > 0")
    return half_period_s / math.log(step_uV / budget_uV)


def bias_factor_for_tau(tau_now_s, tau_target_s, gm_exponent=1.0):
    """Bias multiplier to shrink tau (tau ~ 1/gm, gm ~ I**gm_exponent;
    1.0 weak inversion, 0.5 strong inversion).  Power cost must be
    booked with the fix -- 009 bias4x passed but at ~4x scalable power."""
    return (tau_now_s / tau_target_s) ** (1.0 / gm_exponent)

# ------------------------------------------------------------- R2 PGA Rf
def pseudo_rf_input_noise_uV(rf_ohm, cf_F, gain, f_lo_Hz, f_hi_Hz, temp_K=300.0):
    """Input-referred baseband noise of an unchopped feedback pseudo-R.

    Rule (009): noise sources after the chopper / in the feedback path
    are NOT chopped -- budget them in the baseband, not at fchop.
    vout PSD = 4kT*Rf/(1+(2*pi*f*Rf*Cf)^2); input-ref divide by gain^2.
    Exact integral via atan.  (009: 100 Gohm, Cf=1p, gain 8, 40-500 Hz
    -> 1.23 uVrms, which alone busts a 0.684 uV PGA budget.)
    """
    a = 2 * math.pi * rf_ohm * cf_F
    integ = (math.atan(a * f_hi_Hz) - math.atan(a * f_lo_Hz)) / a  # Hz
    var_out = 4 * K_B * temp_K * rf_ohm * integ
    return math.sqrt(var_out) / gain * 1e6


def rf_min_for_budget(budget_uV, cf_F, gain, f_lo_Hz, f_hi_Hz, temp_K=300.0):
    """Minimum Rf meeting a baseband noise budget (bisection; noise
    falls ~1/sqrt(Rf) once Rf*Cf corner is below the band)."""
    # Noise vs Rf is NON-monotonic (small Rf: low 4kTRf PSD, but the
    # Rf*Cf corner enters the band and DC gain collapses).  Search only
    # the design-valid region Rf >> 1/(2*pi*f_lo*Cf); a noise-only
    # solver returning ~Mohm is a false pass (caught by R2 tests).
    lo, hi = 10.0 / (2 * math.pi * f_lo_Hz * cf_F), 1e16
    if pseudo_rf_input_noise_uV(hi, cf_F, gain, f_lo_Hz, f_hi_Hz, temp_K) > budget_uV:
        return None  # no Rf suffices: use servo/reset instead
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if pseudo_rf_input_noise_uV(mid, cf_F, gain, f_lo_Hz, f_hi_Hz, temp_K) > budget_uV:
            lo = mid
        else:
            hi = mid
    return hi

# ---------------------------------------------------------------- R3 HEX
def pad_image(data: bytes, size: int) -> bytes:
    """Rule (009): align the partial final word FIRST with leading NOP
    bytes (13 00..), then append whole NOP words.  Appending whole
    words to an unaligned image byte-rotates every pad word; a single
    repeating byte stream from the unaligned offset does the same."""
    if size % 4 or len(data) > size:
        raise ValueError("size must be word-aligned and >= len(data)")
    img = data + NOP[:(-len(data)) % 4]
    return img + NOP * ((size - len(img)) // 4)


def audit_padded_image(data: bytes, img: bytes, size: int):
    """Flag any padded image whose pad words are not exact NOPs or
    whose length/code region is wrong.  Returns list of defects."""
    defects = []
    if len(img) != size:
        defects.append(f"length {len(img)} != {size}")
    if img[:len(data)] != data:
        defects.append("code region altered")
    aligned = (len(data) + 3) // 4 * 4
    for i in range(aligned, len(img) - 3, 4):
        w = img[i:i + 4]
        if w != NOP:
            defects.append(f"pad word @{i} = {w.hex()} != NOP 13000000")
            break
    if len(data) % 4 and len(img) >= aligned:
        tail = img[len(data):aligned]
        if tail != NOP[:len(tail)]:
            defects.append(f"partial-word tail {tail.hex()} != {NOP[:len(tail)].hex()}")
    return defects

# ------------------------------------------------------------ R4 AFE ledger
def audit_area_ledger(rows_kum2, routing_frac, stated_total_kum2,
                      keepout_kum2, usable_kum2, tol_kum2=1.0):
    """Rule (009): a roll-up must equal sum(rows)*(1+routing_frac);
    no overlap credit without a drawn cell; subsumed cells are never
    additive; if the subtotal alone exceeds usable area, no accounting
    (overlap %) can fit -- only real area removal or a bigger keepout.
    Area lower-bound width = total/usable_height is packing-independent.
    """
    subtotal = sum(rows_kum2)
    computed = subtotal * (1 + routing_frac)
    routing = computed - subtotal
    overlap_to_fit_keepout = None
    if routing > 0:
        overlap_to_fit_keepout = (computed - keepout_kum2) / routing
    return {
        "subtotal_kum2": subtotal,
        "computed_total_kum2": computed,
        "stated_total_kum2": stated_total_kum2,
        "rollup_defect_kum2": computed - stated_total_kum2,
        "rollup_ok": abs(computed - stated_total_kum2) <= tol_kum2,
        "fits_keepout": computed <= keepout_kum2,
        "fits_usable": computed <= usable_kum2,
        "subtotal_exceeds_usable": subtotal > usable_kum2,
        "accounting_can_fit_usable": subtotal <= usable_kum2,
        "overlap_frac_needed_for_keepout": overlap_to_fit_keepout,
    }

# ------------------------------------------------------- R5 blocker counts
def audit_blocker_counts(register):
    """Rule (010): parent and child blockers are counted separately.
    open_parents = start_parents + new_parents - retired_parents;
    children never change the parent count.  Returns defect list."""
    defects, c = [], register["counts"]
    parents = register["blockers"]
    if len(parents) != c["open_parents"]:
        defects.append(f"{len(parents)} parent rows != open_parents {c['open_parents']}")
    expect = c["start_parents"] + c["new_parents"] - c["retired_parents"]
    if expect != c["open_parents"]:
        defects.append(f"parent arithmetic {expect} != {c['open_parents']}")
    children = [ch for p in parents for ch in p.get("children", [])]
    if len(children) != c["open_children"] + c["corrected_children"]:
        defects.append(f"{len(children)} child rows != open+corrected "
                       f"{c['open_children']}+{c['corrected_children']}")
    ids = [p["id"] for p in parents] + [ch["id"] for ch in children]
    if len(ids) != len(set(ids)):
        defects.append("duplicate blocker ids")
    return defects


def rf_dc_ok(rf_ohm, cf_F, f_lo_Hz, margin=10.0):
    """Feedback corner must sit well below the signal band, else the
    capacitive gain Cs/Cf is not realised at f_lo regardless of noise."""
    return rf_ohm >= margin / (2 * math.pi * f_lo_Hz * cf_F)
