# Offline slice B — AEIC IP/math (2026-12-21)

**Verdict: CONDITIONAL_PASS (offline prototype).** Context smart
`f2a62ec`, AEIC `4f0782b` per task; cold/MC not approved and not spent.
No registry mutated, no live/ngspice deck run, nothing pushed, no
adoption claim. All numbers below are synthetic sanity [E], not measured.

## What was built

AEIC prototype `prototypes/continuous_offline2/`:
- `unregistered_evaluators.py` — dimension-typed quantity layer
  (SI exponents L,M,T,I,Θ; add/sub dimension-checked, exp/log
  dimensionless-only, fractional powers must stay on the integer
  lattice) + 10 UNREGISTERED evaluators for the GAP subset whose
  inputs are actually specifiable offline:
  GAP-BG-01 (ΔVeb term), BG-02 (servo-offset gain), BG-04 (DC line dB),
  GAP-CMP-01 (regen delay), CMP-02 (metastability, band not point),
  CMP-03 (probit + σ split), CMP-04 (kickback ΔV),
  GAP-SW-02 (Ron budget), SW-03 (charge injection), SW-04
  (feedthrough + droop). Every result carries
  `status=UNREGISTERED`, `evidence=SYNTHETIC_SANITY_ONLY`, fence text
  and warnings (e.g. SW-02 "must never certify SC ≤500 µV").
- Abstention (`Abstain` + reason code NONFINITE/MISSING/DIMENSION/
  OUT_OF_FENCE/REGIME/UNKNOWN_GAP) on NaN/inf/bool/string, missing
  args, wrong dimensions, and out-of-fence inputs — fences transcribed
  from `continuous-layout-ip/REGISTRY_GAPS.md` (BG T −40..85 °C so
  125 °C abstains; CMP Vid 0.1–50 mV; Cs classes {2 pF, 0.25 pF};
  Cf2=1 pF; dVclk 3.0–3.6 V; SW Vin 1.05–2.25 V labelled [E]-derived).
- Deliberately NOT implemented, abstain-by-absence with reasons:
  GAP-SW-01/05 (no switch/level-shifter designed), BG-03 (fs [U]),
  BG-05 (layout/MC inputs [U]), CMP-05 (fs [U]). Prior analytic models
  in `continuous-d27`/`continuous-bg-comp` not duplicated; this slice
  adds the dimensional + fence + envelope layer they lack.
- `test_unregistered_evaluators.py` — failing-first: written and run
  before implementation (FAILED, module missing), then 24/26, the 2
  failures being test arithmetic (√F correctly abstains on odd
  exponent; 50 fC/1 pF = 50 mV), fixed in tests → **26/26 OK**
  (Python 3.12.3, unittest).
- `run_synthetic_sanity.py` + `synthetic_sanity_results.json` —
  labelled synthetic points incl. abstention demos. Spot values [E]:
  ΔVeb(300 K, ×8)=53.76 mV; BG-04 17 mV/V → −35.39 dB; SW-02 Ron
  budget 30.14 kΩ Int1 / 241.1 kΩ Int2 (corrected arithmetic);
  CMP-02 band spans ~200× for ±20 % τ — why point estimates abstain.

Mission side: `IP_CONTRACTS_LDO_POR_RTC.md` — prioritized
POR/brown-out > LDO/PSU > RTC-oscillator contracts (within P1; P0
switches/comparator/bandgap-PSRR still outrank), each with interface,
unregistered equation candidates, [P] acceptance, failing-first
holdout, PPA notes, and [U] blockers (supply spec, D-24 budget,
crystal/backup decisions). No limits invented where licensed spec
text is missing.

## Limits / next gate

Evaluators are arithmetic forms only — τ/A_pre, α, Qkick, σ_noise,
σ_Vref remain unmeasured [U]; registration still needs measured-vs-
model error + blind holdout under an owner live budget. Vin fence and
CMP-02 band are [E] constructions for owner review. Next authorized
offline step candidates: extend dimensional layer to GAP-BG-03/05
once fs/layout inputs exist on paper; POR threshold arithmetic once
supply spec is decided. Live work remains owner-gated.
