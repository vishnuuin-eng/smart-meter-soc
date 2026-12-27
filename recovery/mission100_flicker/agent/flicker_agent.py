#!/usr/bin/env python3
"""Flicker-aware design agent (Mission100). Reusable, simulator-agnostic.

Rules encoded (each falsified/confirmed in smart-meter missions):
R1 Rank contributors before resizing; only dominant WL matters.
R2 Flicker PSD ~ K/(Cox*W*L*f): scale W AND L by s (W/L, gm/ID, OP kept)
   => WL x s^2, flicker var /s^2. Scaling m or W alone changes current/gm
   and INVALIDATES decomposition (Mission099 chopx4/mirx4: noise rose).
R3 Variant validity gate: |dOP| and |dIdd| bounded, else reject variant
   as evidence (not as design).
R4 Technique by location: input-pair flicker -> chop/CDS (shifts to fchop,
   residual = white+fold+injection); mirror flicker -> DEM (shifts to
   fDEM, needs filtering) or WL; load/fold -> WL (gm-ratio weighted).
   Chopping a block whose dominant flicker is OUTSIDE the chopper loop
   buys little (BG Mission099: -24% rms only, DROP decided).
R5 fnoicor is a model question: report f0 and f1, design to f1, seek
   foundry validation; never silently pick favourable setting.
R6 Budget must be derived from system spec, labelled provisional vs
   regulatory; a provisional budget stricter than product spec must be
   flagged, not silently treated as tapeout gate.
R7 Double-paying: chop + brute WL on same contributor is waste; pick
   mix by area/power/ripple cost per dB.
"""
import math, json

def budget_adc(vpk=0.020, sndr_db=85.0):
    """Total in-band noise+dist allowed at input [Vrms]."""
    return vpk/math.sqrt(2)/10**(sndr_db/20)

def budget_bg_from_sndr(vpk=0.020, sndr_db=85.0, vref=1.216, power_frac=0.25):
    """BG vref noise is multiplicative: sig-referred = vpk*vn/vref (peak
    approx). vn budget for given share of total noise power."""
    return budget_adc(vpk, sndr_db)*math.sqrt(power_frac)*vref/vpk

def budget_bg_from_energy(rel_alloc=0.001, vref=1.216):
    """Energy-accuracy allocation: rel gain error rms -> vn."""
    return rel_alloc*vref

def shares(base_var, off_vars):
    return {k: (base_var-v)/base_var for k, v in off_vars.items()}

def valid_variant(op, op0, idd, idd0, dop_max=0.005, didd_frac=0.10):
    return abs(op-op0) <= dop_max and abs(idd-idd0) <= didd_frac*abs(idd0)

def wl_scale_needed(var_now, var_target, share):
    """s (W&L scale) on contributor with variance share to hit target.
    var(s)=var_now*((1-share)+share/s^2). inf if share too small."""
    r = var_target/var_now
    if r <= 1-share: return math.inf
    return math.sqrt(share/(r-(1-share)))

def predict(var_now, share, s):
    return math.sqrt(var_now*((1-share)+share/s**2))

def technique(block, dominant, inside_chop_loop, area_budget_x=4.0):
    if dominant == "input_pair" and inside_chop_loop:
        return "chop/CDS primary; WL only for white/fold residual"
    if dominant == "mirror":
        return "DEM (shift to fDEM+filter) and/or WL s<=2; chop only if mirror inside loop"
    if dominant in ("fold", "load", "cascode"):
        return "WL scale W&L (gm-ratio weighted); chop does not reach it"
    return "WL scale dominant group; re-rank after each step"

def decide(name, vn_f1, vn_f0, budget, budget_label):
    return dict(block=name, vn_f1_uV=vn_f1, vn_f0_uV=vn_f0,
                budget_uV=budget, budget_label=budget_label,
                f1_pass=vn_f1 <= budget, f0_pass=vn_f0 <= budget,
                reduction_needed_x=vn_f1/budget,
                note="design to f1; f0 pass is NOT a fix (R5)")

if __name__ == "__main__":
    print(json.dumps(dict(
        adc_total_noise_uV_20mV_85dB=budget_adc()*1e6,
        bg_budget_sndr_alloc25_uV=budget_bg_from_sndr(power_frac=0.25)*1e6,
        bg_budget_sndr_alloc100_uV=budget_bg_from_sndr(power_frac=1.0)*1e6,
        bg_budget_energy_0p1pct_uV=budget_bg_from_energy(0.001)*1e6,
        bg_budget_energy_0p01pct_uV=budget_bg_from_energy(0.0001)*1e6), indent=1))
