# Mission 066 — Owner delegated design call

2026-12-25. Owner: "Not my approve, We need to meet design, You are building take your call."
Production HOLD, CONDITIONAL_PASS (evidence gained, no block closed).

## Decision (my call)
**Mux single-chain + cap-sharing/CGA direction adopted; parallel 3-channel rejected.**
Evidence: parallel cap-share 406,926 µm² =123% of 330k keepout (baseline 1.27M);
mux+CGA est 272,926 µm² (82.7%, spare 57,074), floorplan geometry pack
1650×200 µm overlaps 0 (geometry only, not GDS/DRC). Sequential sampling +
digital phase compensation (407ns skew residual sub-µrad to 2kHz after
fractional-delay; analog group-delay mismatch is limit). Maxim/Silergy precedent.
Simultaneous-sampling semantics change accepted by design necessity, recorded.

## Slice results
- CGA per-channel gain/class-AB/dummy: **FAIL 0/126 slots** all variants/corners.
  Per-channel gain fixes 065 slew (570mV→1.4mV V tt dummy Cadc2) but
  single-ended injection floor mV, dummy over-injects at inn, CMS short fights
  AZ-unity, β=1/9 τ~180ns. Buffer drive not limiter. Next: **differential CGA**
  + split-cap CMS/bottom-plate, two-stage Gm1+class-AB Gm2, no CMS short.
  Systematic error cycle≤55µV → background per-channel cal possible.
- BG curvature: analytic fixed-ratio + single trim max err 0.13/0.51/0.54mV,
  box 1.18/5.48/5.35 ppm/K tt/ss/ff — inside Ge 0.15%/25ppm gate.
  Transistor+behavioral Icurv 0.13/1.19/0.96mV box≤6.9. Generator mismatch trap:
  parents must scale ×0.1 / ratio-metric. In-loop notch bolt-on FAIL
  (ripple 135→146-167µVpp tt); true Ge integrator needs servo redesign.
- OTA ks1.10: UGB +5.3-5.5% PVT worst ss105 7.94→8.37MHz PASS≥8, PM51.6-53.8,
  Idd+10% ~136µA, settling ≤257ns<407 slot, noise +2% worse, flicker FAIL retained.
  **Adopt ks1.10 as bandwidth lever, not full qualification.**
- Mux noise est: budget nd≤0.795µVrms, nominal RSS 0.757µVrms SNDR20 85.4dB
  +0.43dB PASS(est) only; en ceiling 9.6nV/√Hz; kT/C Cs32 0.631µVrms.
  Crosstalk binding: alpha<2.2e-6 required, 065 alpha0.0027 → 489µVpk.
  CMS/AZ+state caps+PQ must break memory structurally. fnoicor=1 FAIL retained.

## Retained FAILs / next
Differential CGA redesign (P0), crosstalk alpha proof, BG ratio-metric generator+MC,
servo notch redesign if ripple demands, tran-noise, POR42, sensor/referral freezes,
drawn layout DRC/LVS/RC-PEX. No spec weakened.
