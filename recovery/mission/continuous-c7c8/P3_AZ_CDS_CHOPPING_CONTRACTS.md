# P3 — AZ/CDS + branch-chopping design contracts (prep only)

**Status: contracts only. No architecture approved (A4 policy / A5
spec owner gates), no RTL change, no live budget, nothing pushed.
Source: ../day2-prep/FLICKER_CHOP_AZ_FEASIBILITY.md. 85 dB retained;
20 mV FAIL is NOT closable by either technique (budget 0.80 µVrms
total < 3.25 µVrms non-flicker alone [E]) — separate disposition.**

## Common contract (both techniques)
- Goal: residual in-band ND at fnoicor=1, 201 mVpk: total ≤7.99
  µVrms bare-pass, ≤~4.8 µVrms design target [E derived]; technique
  residual (flicker+injection+folding+ripple) budget ≤~3.5 µVrms.
- Topology fact: single-ended OTA ⇒ input-gate chopping useless;
  only branch-chop (nd1↔nd2 swap), AZ/CDS, ping-pong, or full
  differential redesign (not recommended, PPA) are candidates.
- Dependencies: D-27 switches undesigned (both techniques blocked
  on them); any technique = RTL timing change ⇒ invalidates freeze
  candidate (owner sequencing vs A2); D-30 corner policy first —
  if f1 need not be met by design, neither technique is justified.
- Verification contract: per-device flicker re-measure, behavioural
  residual model with injection sweeps, transistor SC-loop sim,
  identical-condition A/B vs F5, dual-report f0/f1 + 20 mV FAIL.
  Proposed bounded study cap [P]: ≤60 evals, ≤3 h, owner-approved.

## Contract AZ/CDS (preferred on current estimates [E])
- Variants: CDS in SC integrator; dedicated AZ phase + Caz;
  ping-pong (area +0.03–0.05 mm² [E], not preferred).
- Interface: Caz ≥1–2 pF [P] (Int2 0.25 pF caps too small);
  cap area ~9–15 kµm²/6 OTAs [E]; AZ phase inside phi timing,
  bottom-plate/dummy switches, feedthrough into n1 (Cp 733 fF [M]).
- Budget [E]: residual flicker ≪1, injection 0.25–2.5 static,
  kT/C ~1.6, aliasing +0.2–0.8 ⇒ total ND ~3.9–4.6 µVrms.
- Binding risk: dead time — AZ settle est. 150–250 ns [E] vs phi2
  window/ff settling; acceptance must prove SC err ≤500 µV at ff
  with AZ phase inserted, PM ≥28°, no SNDR f0 regression.
- Deliverable if commissioned: measured injection + dead-time
  settling table; go/no-go vs budget; RTL timing delta spec.

## Contract branch-chopping (contingent)
- Interface: switches on nd1/nd2 (internal, sensor Zin untouched);
  fchop candidates fs/8=102.4 / fs/4=204.8 kHz [P]; demod sign in
  RTL/CIC path; decimation notch placement currently [U].
- Budget [E/U]: residual flicker ≪1 only if demod rejection ≥40 dB;
  ripple 0.3–1.1 mVpk 1σ at output ⇒ needs ≥~55 dB rejection to
  meet target (40 dB ⇒ 10 µV in-band, over budget); injection
  ΔQ/Cf 0.25–2.5 µV/event; white folding +0.3–1.3; total 3.6–10.6.
- Binding risk: ripple rejection + CIC nulls unmeasured [U];
  switch caps on nd nodes shift PM/headroom (Day2 model fences).
- Acceptance if commissioned: measured CIC rejection at fchop,
  ripple-reduction requirement quantified, PM/headroom re-verify
  with switch parasitics; stop if rejection cannot be bounded.

## Owner gates
A4 flicker policy/foundry query first; then A5 architecture +
bounded-study budget; freeze sequencing explicit. No implementation
before all three.
