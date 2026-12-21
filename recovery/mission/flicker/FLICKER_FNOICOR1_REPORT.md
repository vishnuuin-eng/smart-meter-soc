# Flicker research — fnoicor=1 (analysis only, 2026-12-21)

Scope: PDK semantics, device contribution, geometry/bias, SC transfer,
chopping/auto-zero alternatives analysis. NO implementation authorized
or performed; no sizing adopted; 85 dB retained; both fnoicor settings
reported; 20 mV FAIL retained. Sources: cp005_adc, cp006_flicker,
cp007_adc, cp008-integration/compare, GF180MCU PDK files (below).
SNDR figures are ESTIMATED (behavioural, from measured ngspice noise
density ND); ND/power/settling/offset are MEASURED ngspice (PDK models).
No silicon correlation exists.

## 1. PDK semantics (verified in workspace PDK 2026-12-21)
`gf180mcuD/libs.tech/ngspice/design.ngspice` lines 52–71 (open_pdks rev
354ca965…): "fnoicor switch … select between the best- or worst-case
flicker noise simulation options; fnoicor=0 (default) as-extracted
simulation; fnoicor=1 worst case simulation", `.param fnoicor=0`.
`sm141064.ngspice` `.lib noise_corner` (lines 675–691) sets per-device
NOIA/NOIB/NOIC: nfet_03v3 NOIA 3.2e41→3.5e42 (×10.9), pfet_03v3
3.2e41→4.0e42 (×12.5), NOIB unchanged (03v3), NOIC pfet ×2 only;
06v0 devices differ again (pfet_06v0 NOIA ×333). BSIM4 level 54,
fnoimod=1 (unified ΔN–Δμ Hung–Ko–Hu), tnoimod=0, ef=0.95 nfet_03v3 /
1.12 pfet_03v3. One parameter set per device type for all geometry bins
and all process corners (tt/ss/ff share noise_corner; corner spread
enters only via operating point).
NOT stated anywhere in the open PDK: percentile/σ, lots, geometry, bias
or temperature qualification, whether as-extracted is mean or median.
Identical n/p NOIA as-extracted is suspicious of shared/placeholder
extraction → device-type flicker ranking is low-confidence. fnoicor is
not a correlation coefficient and neither setting converts to a yield.
Closure routes (owner/foundry): foundry definition of fnoicor=1;
silicon flicker test structures at actual geometries; or explicit
product decision to size to as-extracted with stated residual risk.

## 2. Device contribution & transfer (measured, CP006/CP007/CP008)
SC integrator transfer: dx = a·vin + b·vdac + NG·e2 − e1,
NG=(Cs+Cd+Cf)/Cf; flicker ND ≈ 2× in-band (25–500 Hz) input-referred
e_n; aliasing of flicker through H_dx negligible (0.1% variance, CP006).
85 dB @201 mVpk/500 Hz needs total ND ≤7.99 µVrms.
Dominant source is the NMOS fold current sources (50/2, 60 µA/side),
not the PMOS input pair (pair ≈1.77 of 6.55 µV in-band baseline);
cascode/mirror/tail/bias scaling ≤0.3 µV effect. Flicker ND (µVrms):
A baseline 13.09 (f0) / 43.29 (f1); cand fold 200/8 4.98 / 16.75;
candB 4.76 / 16.03; Candidate C 4.78 / 16.09. Estimated SNDR @201 mV:
f0 80.5 / 87.5 / 87.8 / 88.0 dB; f1 70.3 / 78.5 / 78.9 / 78.8 dB — all
FAIL f1, ND alone >2× total budget. PVT/temp/supply spread (≤~0.9 dB)
is dwarfed by fnoicor (×3.37 ND tt). 20 mV: 60.5–67.9 dB f0, ~58 dB f1
— FAIL everywhere; closing 85 dB at 20 mV needs ND ≈0.8 µV total
(≈17 dB below Candidate C), not reachable by OTA sizing; it is a
dynamic-range/spec-amplitude definition issue, retained as FAIL.

## 3. Geometry/bias scaling limits (analysis)
In-model, flicker PSD ∝ NOIA/(W·L)-like area scaling at constant W/L
and current (fold ×4 area → ND 13.09→7.20; ×16 → 4.98, CP006), and
input-referred fold noise falls with gm_in. To pass f1 by sizing alone
needs flicker ND 16.1→≲7 µV (allowing white/other budget): ×2.3 voltage
= ×5.3 PSD reduction beyond Candidate C — e.g. fold area ×~5 more
(≈2500 µm²/side gate, nd-node capacitance ↑, PM/settling re-check,
matching/layout/PEX unevaluated) and/or gm_in ↑ (current ↑ power, or
Win↑ breaking SC settling as measured CP006: input W×2 settling error
1–3 mV). Diminishing, area/power-expensive, and still unquantified
against real die-to-die flicker spread (no statistical model). Bias
current alone is weak (CP006 ib sweeps; NOIB/NOIC bias terms).
Conclusion: sizing-only closure at f1 is not credible within PPA;
sizing to f0 (candB/C) + stated f1 residual risk, or an architecture
technique (§4), or foundry/silicon data, are the real options.

## 4. Chopping / auto-zero alternatives (analysis only)
IMPORTANT CORRECTION OF RECORD: CP002 "standalone chopping rejected"
(ideal 53.1%, residual sweep to 6.2%) was measured on the raw-bit FFT
metric under the estimator defect (CP003) for offset/idle-tone locking.
It is NOT evidence about chopping for flicker-noise suppression and
must not be cited as such.
- Chopping (OTA input/output commutators at f_chop ≫ 500 Hz, e.g.
  50–200 kHz, below/related to modulator sampling): translates OTA
  flicker+offset to f_chop, demodulation + CIC/decimation rejects it;
  in-band residual set by charge-injection mismatch, clock feedthrough,
  ripple intermodulation, and white-noise folding (sampled systems:
  aliasing raises effective white ND; SC integrator already samples).
  Physically the standard cure for 1/f in metering AFEs and the only
  technique that addresses f1 magnitude without ×5 area. Costs: switch
  design (D-27 not started), ripple/notch filtering interaction with
  50 Hz harmonics, input impedance/charge kickback to sensor divider,
  EM/PSRR re-qualification, full re-verification. Requires owner
  architecture approval — not authorized here.
- Auto-zero / CDS: sample offset+flicker in one phase, subtract in the
  next; SC integrator can embed CDS. High-pass corner ~f_s/2π style
  suppression of low-f flicker, but kT/C sampled noise adds (cap sizing),
  white-noise aliasing ↑, charge injection residual, settling budget in
  610 ns half-cycle already tight at ff (Candidate C 596 µV FAIL).
  Partial flicker suppression only (flicker between samples decorrelates
  weakly at low f — actually CDS is effective at low f; residual set by
  sampling aperture and injection). Also owner-gated.
- Larger devices + chopping combined, or ping-pong auto-zero OTA:
  best noise, worst area/power/complexity.
- Digital correction: flicker is random, not calibratable like offset;
  HPF already protects energy accuracy (P error sd 0.0003%); no digital
  fix for in-band SNDR.
Tradeoff summary: f0 sizing (done, candB/C) = lowest risk if corner
policy accepts as-extracted; chopping = only credible f1 closure,
major redesign + requalification; auto-zero/CDS = intermediate,
settling/kT-C risk; ×5 area = PPA-implausible. Recommendation for
owner: decide corner policy first (foundry query is cheapest evidence);
only if f1 must be met by design, commission a bounded chopping study
(behavioural + transistor, residual/ripple/aliasing budget) before any
implementation. No action taken here.

## Verdict
PASS: semantics/contribution/transfer documented from PDK + measured
evidence. FAIL retained: fnoicor=1 SNDR all candidates; 20 mV all.
BLOCKED: corner-policy/foundry definition, silicon correlation,
architecture-change approval.
