# Autonomous startup/POR + flicker/low-amp — soft-start screen (18/18 decks, NOT POR42)

**POR42 execution RESERVED for explicit owner auth — not executed, no POR42
decks used.** This is an exploratory analog-fix screen under the autonomous
mission cap: **18/18 ngspice decks spent** (all rc=0, ngspice-42,
abstol=1e-9/vntol=1e-5/reltol=1e-3 as CHV26), 0 contingency left.
Thresholds preserved: raw nb overshoot ≤50 mV, SNDR ≥85 dB @201 mVpk/500 Hz,
flicker closure k≤1.320, 20 mV FAIL retained. No push, no production/RTL/FW
mutation, adoption/freeze/Phase B147/foundry/screen14 HOLD.
Labels: [M] measured here/record · [E] estimate · [S] scenario arithmetic ·
[U] unknown/abstain.

## 1. Vehicle and anchor

CHV26 root cause [M]: bandgap startup/servo transient on fast ramp coupled
via ibp/ibn into chV bias_gen; nb overshoot 332.2/406.7/374.6 mV
typ/ss/ff @1 µs (AFE3), vref peaks 2.32–2.73 V (final 1.216 V), ideal feed
removes 88–97%. Screen vehicle = CHV26 bandgap-alone + chV-equivalent load
deck (cheaper, isolates the feed; CHV26 measured 403.3/395.0/371.1 mV there).
Anchor replica typ/1 µs reproduced **403.3 mV exactly** [M] — vehicle valid.
Caveat: AFE3 finals/loading differ slightly; a candidate passing here still
needs AFE3 + all-six-feed + 100 µs/10 ms + temperature evidence (POR42 or a
separately approved campaign) before any raw-acceptance claim.

Deck plan (declared in `scripts/screen.py` before running): anchor typ +
8 candidates × typ/ss @1 µs ramp (17), 18th = best-by-ss candidate @ff/1 µs.
Metrics: nb/vref/ibp/ibn overshoot (max−final), finals, last t nb>final+50 mV,
settle-to-±10 mV time, final Idd (vehicle total, ~230 µA).

## 2. Results [M] — nb overshoot mV @1 µs (limit ≤50)

| Candidate | typ | ss | ff | vref peak typ/ss (V) | nb final shift | settle±10 mV µs | Verdict |
|---|---:|---:|---:|---|---:|---:|---|
| Base (anchor typ only) | 403.3 | (395.0 CHV26) | (371.1 CHV26) | 2.56 / — | — | 1.76 | FAIL |
| **Cpg 20 pF (pg→vdd)** | **0.0** | **0.7** | — | **1.216 / 1.219** | 0 | 4.26/4.71 | **PASS screen, root fix** |
| Cpg 5 pF | 39.5 | 43.9 | — | 1.359/1.386 | 0 | 1.78/1.93 | PASS nb, thin margin, vref still +143/+170 mV |
| Feed RC 10 kΩ+10 pF ×2 | 0.2 | 0.0 | — | 2.45/2.66 | ~0 | 1.61/1.82 | PASS nb only; vref/comp tails unfixed |
| nb decap 10 pF | 0.0 | 0.0 | 0.0 | 2.56/2.74/2.34 | 0 | 3.38/3.84/2.94 | PASS nb only; vref unfixed |
| Output-mirror degeneration 15 kΩ (ibp/ibn) | 121.7 | 111.8 | — | 2.51/2.76 | −133 mV | 1.57/1.66 | FAIL + ratio broken |
| Servo-bias decap 5 pF×2 | 572.0 | 670.8 | — | 3.12/3.14 | 0 | 2.83/2.77 | FAIL, worsens (negative result) |
| vref diode clamp ×2 | 406.2 | 370.8 | — | 1.64/1.88 | 0 (vref final −46/−6 mV) | 1.85/1.87 | FAIL nb; corrupts vref final |
| pg diode clamp W2/L20 | 321.6 | 331.9 | — | 2.45/2.54 | −2 mV (vref −6 mV) | 1.63/1.71 | FAIL, too weak + DC fight |

Finals for Cpg/feed-RC/nb-decap: vref 1.2162 V and nb 1.459/1.683/1.235 V
unchanged, Idd unchanged (~230–235 µA vehicle) [M] — no DC/PPA-power cost
in-screen. Note ibp *voltage* overshoot grows under Cpg (620–744 mV):
that node is the PMOS-diode/starved-sink node — voltage high = tail current
still ramping up (safe direction), not a current surge; nb/vref are the
acceptance nodes. It must still be checked that no OTA state latches with
pb_tail near vdd during the ~5 µs ramp [U].

## 3. Candidate comparison / recommendation

1. **Cpg soft-start (recommended for next approved screen).** One shared cap
   on the bandgap mirror gate pg slews all mirror branches together: fixes
   nb, vref (peak ≈ final at 20 pF), and by construction icp/icn comparator
   feeds and any all-six bias feed — the only candidate that fixes the root
   rather than one victim node. Settle 4.7 µs worst ≪ POR42 ≤1 ms fast-ramp
   limit; the 20 µs dwell then dominates time-to-valid. Costs/risks [E/U]:
   cap area — density not in record [U]; at an assumed MOS-cap ~5 fF/µm²,
   20 pF ≈ 4,000 µm², at MIM ~1 fF/µm² ≈ 20,000 µm² (0.02 mm², ~6% of the
   0.33 mm² AFE keepout) — fit ABSTAIN until cap type/density is pinned.
   Servo-loop stability with 5–20 pF on its output (likely dominant-pole,
   may help PM, unmeasured), supply-noise coupling pg↔vdd (keeps Vsg
   constant — plausibly good for mirror PSRR, unmeasured), MOS-cap voltage
   dependence/leakage, slow-ramp (10 ms) and brownout-recovery behaviour,
   temperature corners: all [U]. **Cpg 10 pF is the obvious sweet-spot
   candidate** (5 pF margin only 6.1 mV at ss and vref +170 mV; 20 pF is
   over-margined) but it was not measured — interpolation is [E], do not
   claim it. Next screen proposal (separate approval): Cpg 10/15 pF ×
   typ/ss/ff × 1 µs/100 µs/10 ms in AFE3 all-six-feed topology + servo
   AC/PSRR + brownout dip, ~18–24 decks.
2. **Feed RC (10 kΩ + 10 pF per feed node).** Excellent nb result, τ=100 ns
   suffices because the diode-node impedance does most of the work [M/E].
   But vref still peaks 2.45–2.66 V (POR42 provisional 1.156–1.276 V band
   FAIL retained) and comparator tails are unfiltered; cost scales per
   bias_gen (×6 if all-six feed: 12 caps/12 resistors) vs one shared Cpg.
   Viable as belt-and-braces on top of Cpg, not as the sole fix if the vref
   band is retained.
3. **nb decap 10 pF.** CHV26's 100 pF probe was area-unrealistic; 10 pF
   already suppresses nb fully with settle ≤3.84 µs [M] — the node is very
   sensitive. Same scaling/vref caveats as feed RC (×6 = 60 pF total).
   Cheapest per-node insurance; does not cure vref.
4. Rejected with evidence: degeneration (FAIL + −133 mV final shift; retrim
   would surrender part of the benefit), servo-bias decap (worsens 1.7× —
   delaying servo bias delays pg correction), vref clamp (nb untouched,
   vref final corrupted), weak pg clamp (FAIL + DC fight; a stronger clamp
   converges to fighting the servo permanently — Cpg slew is the clean form).

**Gating interaction:** even with Cpg20, bias_valid gating + 20 µs dwell
(POR42 amended plan) remains necessary — Cpg makes raw ≤50 mV and the vref
band *achievable* (option (a) gating+analog-fix in the POR report), it does
not replace validity gating for brownout/slow-ramp cases [U]. Acceptance
interpretation, topology T, P1/6E owner fills unchanged and still required
before POR42 execution approval.

## 4. Flicker k≤1.320 — what it means [S, `scripts/flicker_gain.py`]

Anchors: corrected noise grid closure needs flicker ND multiplier
k≤1.320 vs the fnoicor=0 model, min k_max=1.319582 at ss/125 °C;
fnoicor=1 is k≈3.38. ND budget for 85 dB @201 mVpk = 7.99 µVrms [S];
F5 f0 SNDR 88.11 dB ⇒ total ND 5.59 µV [S]. tt illustration with candB
decomposition (flicker 4.76 µV, non-flicker 3.29 µV): k=1→87.8 dB,
k=1.32→86.0 dB, k=2→83.0 dB, k=3.38→78.8 dB — the ss/125 corner is binding,
hence k_max 1.32 not the tt ~1.5. Excess at f1: 3.38/1.32 = 2.56× in ND
(8.2 dB), 6.56× in flicker PSD. Sizing-only closure would need ~6.6× fold
device area beyond current (PSD ∝ 1/area) — consistent with the earlier
×5.3 estimate and PPA-implausible in the overflowing AFE strip. Therefore
k is a *foundry/silicon-correlation* question (policy C), not a sizing
question: if true silicon flicker is within 1.32× of as-extracted, current
candidates pass; at the f1 worst-case model they fail by ~6–7 dB and only
chopping-class architecture (owner-gated, branch-chop G1 already FAILed
cold) or a signed corner-policy decision closes it. No threshold moved.

## 5. 20 mV ceiling 72.77 dB and gain-ranging options [S]

20 mVpk budget for 85 dB = 0.795 µVrms total ND; current ND 5.59 µV ⇒
67.9 dB [M/S]; zero-flicker ceiling 72.77 dB ⇒ non-flicker ND floor
3.25 µV [S]. Gap: +17.1 dB from current, +12.2 dB even from the ceiling.
Gain ranging must shrink ADC-referred noise; options scored in
`flicker_gain.json`:

- **In-modulator Cs/Cd ranging** (programmable Cs↑, Cd↓): OTA-noise
  input-referred factor (Cs+Cd+Cf)/Cs improves 4.0→1.375 for Cs16p/Cd2p
  (+9.3 dB OTA-noise), FS shrinks ×8 (Cd/Cs), quantization/DAC-referred
  noise improves toward ×8, kT/C improves with Cs. Bounded total gain is
  between the OTA-asymptote limit (~+9–11 dB, Cs32p/Cd0.25p) and the
  FS-shrink limit — **not** the full +17.1 dB on OTA noise alone, and
  FS must stay above 20 mV with modulator headroom (shrink ≲×8–10).
  Costs [E/U]: cap-array area ×8 on Cs, integrator coefficient a=4 swing/
  settling/slew re-qualification, loop stability/NTF redesign, input
  kickback ×8, range-switch charge injection/offset per range, gain
  calibration per range. Needs behavioural modulator sim to resolve where
  in the bound the total ND lands — proposal only, 0 decks spent here.
- **Chopped PGA preamp ×8–×10 before ADC:** ideal-gain arithmetic passes
  (G8 + preamp ND 0.3 µV ⇒ 85.4 dB; G8 + 0.5 µV ⇒ 84.3 dB FAIL; G10 +
  0.5 µV ⇒ 85.5 dB) [S] — preamp input ND must be ≲0.3–0.5 µVrms in
  500 Hz, i.e. chopped (flicker-free) with white density ≲15–20 nV/√Hz.
  Costs: new block ×3 channels, power/area [E/U], chop ripple/aliasing,
  input impedance vs sensor divider/CT burden. Only option that closes
  20 mV arithmetically with margin, at highest design cost.
- **Sensor-side ratio change** (divider attenuation↓ / CT burden↑):
  cheapest if the 20 mV is defined at ADC pins under a low-load condition
  rather than as a terminal spec — but it moves full-scale/surge/phase
  trade-offs to the system; spec-definition question for owner [U].
- **Spec disposition:** 85 dB SNDR at 20 mVpk in 500 Hz may not be the
  metering requirement (energy accuracy at Imin averages over seconds;
  HPF already protects energy error). Retained as FAIL until owner signs
  amplitude/spec freeze — no silent redefinition here.

Recommendation: do not chase 20 mV/85 dB by OTA sizing (disproved);
if owner confirms it as a hard spec, commission (i) behavioural
Cs/Cd-ranging modulator study (cheap, resolves the bound) and in parallel
(ii) chopped-PGA feasibility budget; if it is a dynamic-range definition
issue, sign the amplitude freeze at the 201 mV provisional point.

## 6. PPA / state

Die 3.3×3.3 mm, logic 1.037 mm², SRAM 3.109 mm², AFE 4.77 mW, FW 14,718 B
unchanged [M record]; candidate cap/resistor areas [E/U] above, fit
ABSTAIN (AFE strip already overflows). CPA headline UNKNOWN (+18 evals).
F5 preferred research / candB fallback / production adoption HOLD unchanged.
Replay: `python3 scripts/screen.py` (18 decks) · `python3
scripts/flicker_gain.py` (offline checks). Evidence: `results.json`,
`flicker_gain.json`, `decks/`, `logs/`, `bandgap_*.spice` variant sources.
