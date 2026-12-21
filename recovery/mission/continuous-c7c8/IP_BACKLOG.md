# Broader analog IP backlog — prioritized product blocks (2026-12-21)

Expands mission/verification-backlog.md §3. Product blocks first;
each item: failing-first tests, identical-condition verification,
PPA table, PASS/FAIL/BLOCKED, owner gate before adoption.
Gate key: [prep]=authorized prep/design contract, [live]=needs owner
live budget, [owner]=owner decision/architecture, [ext]=external dep.

## P0 — product-critical (smart-meter AFE cannot close without)
1. OTA Int1/Int2 adoption path: F5 preferred research vs candB
   fallback; regulated/replica bias (C1, ≤84-eval proposal ready)
   replaces Rnb tolerance FAIL. [owner adoption][live C1]
   Dep: none for prep; blocks AFE layout freeze.
2. Sampling switches + level shifters (D-27): today ideal ron=20 Ω
   in every sim. Contract: Ron/charge-injection/clock-feedthrough
   vs SC error budget (≤500 µV), PVT, layout. [prep contract][live]
   Dep: OTA candidate geometry (injection vs Cp ~0.73 pF).
3. Comparator noise/metastability/offset qualification: decision
   tran PASS, offset/noise MC not re-run under F5 (bias unchanged).
   Contract: input-referred noise vs 20 mV/201 mV budgets, regen
   time vs phi window. [prep][live]
4. Bandgap + bias distribution noise/PSRR (D-31): DAC divider on
   VDD ~1.0× input-referred; supply spectrum unknown. Contract:
   PSRR(f) decks + spectrum assumption register. [prep][live]
5. Vcm/DAC reference buffer decision: rejected once on PPA/ringing,
   revisit only if D-31 spectrum demands. [owner if revived]
6. Flicker architecture (D-30): AZ/CDS preferred estimates,
   branch-chop contingent; fnoicor=1 policy/foundry query.
   [owner architecture+policy] Blocks SNDR claim at f1.

## P1 — product completion
7. Cap/resistor array matching + PEX signoff flow (cap array
   DRC/LVS/PEX nominal done; mismatch-qualified layout open).
8. Temperature sensor; RTC crystal oscillator (32.768 kHz) +
   backup supply domain.
9. LCD driver, relay driver (isolation/creepage interface),
   tamper inputs (neutral-current, magnetic, cover).
10. POR/brown-out, LDO/PSU interface, supply supervision vs
    power-fail save trigger (D-24).
11. ESD/pad ring + IO cells for GF180MCU product pins (TT wrapper
    pads do not transfer); latch-up/EM rules in layout plan (C5).

## P2 — AEIC platform (reusable, Master Plan v1.1 unchanged)
12. C2: corrected Day2 evaluator wired into router margins +
    abstention acceptance test; regime-dependent LUT uncertainty
    (triode p95 1.18% vs sat 0.32%, see REPORT.md). [prep/research]
13. Two-stage Miller adapter completion (SMIC180 MVP; RD-012 HOLD
    gates its next sprint, not this prep).
14. LUT extension: temperature, Vsb, fs/sf corners, noise/mismatch
    characterization. [live, owner budget]
15. Equation sets in RD-009 order: bandgap, comparator, SC
    integrator, sigma-delta loop, reference buffer, switches.
    Each: registry + domain fences + failing-first holdout.
16. Layout-aware sizing: parasitic-aware evaluator (OTA layout/PEX
    data first — P1 item 7 / C5 physical plan).
17. CPA telemetry capture in every harness (schema delivered in
    cpa_telemetry.py) so headline CPA becomes statable once a
    verified-valid design exists and human time is logged.

## P3 — variants (parked until product closes; do not pivot)
18. Edge-AI sensing / robotics-control variants on same platform.
19. Agriculture-drone sensor SoC (explored 2026-12-18, no decision):
    GF180 sensor-fusion/spray-control, external camera/radio,
    lidar only via external VCSEL/APD + GF180 ToF electronics.
20. TSMC180 port study at crore scale (RTL process-portable rule);
    only on owner direction.

Priority rationale: P0 items 2–4 are the largest unmodelled error
terms in the AFE (ideal switches, unquantified comparator noise,
unquantified supply path) — each can invalidate the 88 dB-class
SNDR estimate independently of OTA choice, so their contracts come
before P2 platform breadth. Item 1 gates layout; item 6 gates the
flicker-corner claim. Nothing here authorizes live spend.
