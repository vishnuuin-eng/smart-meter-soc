# CP003-08 — Product definition: owner decision document
Date 2026-12-20. Stream C. Basis: CP002 spec report + traceability
(`recovery/cp002/spec/`), ADC_SPEC.md, CP002 checkpoint. **No regulatory
limit is asserted anywhere in this document** — every numeric limit in
the applicable standards is in licensed text not in the workspace and
stays BLOCKED/TBD-verify until purchased (list in §3). Internal targets
are labelled [internal]; derived requirements [derived]; everything
else is an owner decision with options, recommendation, cost/risk.

## 0. What the silicon already implies (facts, not decisions)
- 3 AFE channels (V, I-phase, I-neutral) + neutral anti-tamper, relay/
  load-switch driver, LCD, UART/SPI, DLMS/COSEM firmware, AES/TRNG:
  the design as built is a **single-phase direct-connected smart meter
  SoC with load switch and bidirectional comms** [measured, repo].
- Die 3.3×3.3 mm GF180MCU, logic ~1.03 mm², AFE keepout 0.33 mm²,
  AFE 4.77 mW tt, firmware 14,462 B / 16 KB imem + SPI overlay [CP002].
- Energy accuracy evidence is strong (R-EN budget 0.454% worst-case
  conditional vs proposed [internal] 0.5%); ADC SNDR ≥85 dB/500 Hz
  [internal] FAILS (4.9% of trials, median 68.8 dB) and standalone
  chopping does not fix it [CP002]. No SNDR requirement was found in
  official standards *scope* text; absence in scope text does not prove
  absence in clauses or customer specs — that check is BLOCKED (§3).

## 1. Decisions required (options + recommendation + cost/risk)
### D1. Direct-connected vs transformer-operated (CT)
- A. Direct-connected (shunt or internal CT sensor, load current through
  meter): matches IS 16444 Pt1 scope [official preview], matches built
  design. Sensor choice inside A is D5.
- B. Transformer-operated (external CT/VT, IS 16444 Pt2 class
  0.2S/0.5S/1.0S scope): different standard, different accuracy classes,
  no internal load-switch assumption, 3-phase industrial market.
  **Not** the same as using a CT sensor inside a direct meter — do not
  conflate (CP002).
- Recommendation: **A**. B is a different product (new AFE gain/phase
  budget, new standard set, likely 3-phase) and invalidates most
  current evidence. Cost of A: sensor/isolation/thermal design (D5).
  Risk of deferring: sensor, PSU, enclosure and BIS route all hang on D1.

### D2. Single-phase vs three-phase
- A. Single-phase (1 V + phase/neutral I): as built; IS 16444 Pt1 covers
  1φ and 3φ, so the standard does not force this choice — the market does.
- B. Three-phase: needs 6–7 channels (3V+3I[+neutral]), ~2× AFE area/
  power (est. from 3ch 4.77 mW / 0.33 mm² keepout), more pads (pad ring
  is already the die-size driver), firmware/metrology rework.
- Recommendation: **A for first product**; keep RTL process-portable for
  a later 3φ variant. Cost of B now: schedule reset on AFE+pads+PnR.
  Risk: if the target utility tender is 3φ-only, A has no market —
  owner must confirm target segment (utility/consumer class) explicitly.

### D3. Accuracy class
- Options in IS 16444 Pt1 scope: class 1 or class 2 [official preview;
  limit tables BLOCKED]. Internal design target is "class 1 with
  margin", proposed R-EN ≤0.5% [internal, unconfirmed].
- Recommendation: **class 1**, conditional on licensed limit tables
  confirming the 0.454% conditional budget actually fits with margin
  under the standard's test points/influence quantities. Class 2 would
  relax the sensor/PSU/cal burden (D5/D6) but likely loses smart-meter
  tenders. Risk: budget margin is only 0.046% and collapses if supply
  regulation (±~11 mV [derived]) or sensor phase residual (≤0.02°
  [derived]) assumptions fail — class claim must wait for §3 texts +
  sensor/PSU selection. Do not print a class on any datasheet yet.

### D4. Current / voltage ratings (Un, Ib, Imax) — currently inconsistent
Repo scaling is inconsistent (behavioural Ib=10 A/Imax=60 A vs firmware
10 Arms scaling vs no frozen rating [CP002]). Owner must freeze:
Un (e.g. 230 V vs 240 V nominal — value is owner's, limits BLOCKED),
Ib, Imax, starting-current and creep policy (creep threshold is
currently disabled=0 in firmware — must become an explicit policy).
- Trade-off: higher Imax → shunt heating (illustrative 60 A × 200 µΩ =
  0.72 W) or CT saturation/burden design; lower Imax → smaller sensor,
  less thermal drift, narrower market. Dynamic range evidence covers
  0.05Ib–Imax and starting detection 0.004Ib [internal proposed].
- Recommendation: freeze one rating set before sensor procurement;
  keep gain scaling programmable so a second rating is a cal/BOM
  variant, not a silicon change. Cost of deferring: D5 cannot close.

### D5. Current sensor: shunt vs CT (inside direct-connected product)
- Shunt: no saturation, DC-capable, low phase; but I²R heating at Imax
  drives gain drift + isolation/thermal design; neutral channel may
  still force CT for tamper/isolation reasons [CP002 analysis].
- CT: isolation, low burden; but phase 0.1–0.3° raw and current-
  dependent [manufacturer literature], saturation under DC-in-AC,
  magnetic-tamper shielding.
- Derived procurement spec either way [derived, CP002 §2.1]: gain drift
  (sensor+divider+burden over temp/aging/self-heating) ≤0.10% total,
  specified as ratio TC; residual phase variation after 1-point cal
  ≤0.02° over current/temperature/PF; raw phase within firmware ±2°
  cal range. Voltage divider ratio TC is inside the same 0.10%.
- Recommendation: decide with D4 + isolation architecture together;
  prototype both only if Imax is high. Cost: CT+shielding vs shunt+
  thermal/isolation engineering. Risk: picking on unit price alone
  breaks the R-EN budget (phase residual 0.05° instead of 0.02° alone
  pushes budget to 0.54% > proposed 0.5%).

### D6. Supply, clock, calibration (system budget owners)
- AFE rail must hold ±~11 mV over line/load/temp for ≤0.03% supply row
  (bandgap line sensitivity ⇒ 0.28% energy error per 100 mV [derived]);
  ripple spectrum + transistor PSRR still unverified.
- Crystal/PLL ≤50 ppm incl. temperature [derived allocation]; part not
  selected. RTC/time-keeping accuracy limit BLOCKED (§3).
- Calibration: gain+phase persistence is **not wired** (gain hardcoded
  1.0, phase default-only, no cal fields in sec_store [CP002]) — no
  accuracy claim of any kind until wired+tested; factory cal fixture
  uncertainty must be allocated (0.020% placeholder [assumption]).
- Recommendation: treat PSU/crystal/cal-fixture as product-definition
  items with named owners, not board-level afterthoughts. Cost is
  small vs silicon; risk of skipping is failing type test on influence
  quantities despite good ADC energy numbers.

### D7. Harmonic, reactive, and what is billed/claimed
- Harmonic energy accuracy to 2.5 kHz is an [internal] target; droop
  residual ≤1.6%/channel at 2.45 kHz means harmonic-power error ≈3.2%
  of harmonic power [measured/derived]. Whether that passes depends on
  the standard's harmonic influence test profile — BLOCKED (§3).
  Internal wording "amplitude error <0.1% over 2000:1" conflicts with
  droop at 2.45 kHz and must be reworded to fundamental-band amplitude
  + harmonic *energy* error at the owner gate (CP002).
- Reactive/apparent: Q/Vrms/Irms/S implemented, Q frequency-corrected
  (5bc), but Q is not gain-scaled in firmware [CP002] and the reactive
  claim basis is TBD (IS 16444 Pt1 is watthour/active; var-hour is Pt2;
  IEC 62053-23/24 TBD). Owner decides: active-only billing claim, or
  reactive claim with its standard/test cost.
- Recommendation: claim active energy + ToU + load profile first;
  report Q/S as informative until reactive standard route is bought
  and verified. Cost of reactive claim: extra standard + type tests.

### D8. Contractual ADC specification (the 85 dB question)
- A/A+ (retain ADC, R-EN gating, SNDR reported-not-gating): zero
  silicon change, best energy evidence, C remains fallback until AFE
  layout freeze. Requires formal disposition of 85 dB + confirmation
  (licensed texts + utility/customer spec) that no SNDR/THD/harmonic-
  amplitude requirement exists beyond meter-level limits.
- C (loop redesign; CP002 screening: multibit-4b is the only fix-class,
  96.9% spec behavioural at M=32, DEM/R-EN/power unverified): only
  plausible path if 85 dB is contractual/datasheet. Analog schedule
  reset; A+ system work (D5/D6) still required in parallel.
- Recommendation (conditional, CP002): **A+ if** §3 texts + customer
  spec confirm no SNDR/THD claim; **C if** any contractual/datasheet
  SNDR/THD claim exists or is planned. Never market an SNDR number the
  silicon does not meet. Cost of deciding late: AFE layout freeze is
  the point of no return for C.

### D9. Environment, enclosure, comms, load switch
- Indoor vs outdoor (IS 16444 Pt1 scope covers both; ranges BLOCKED),
  temperature range (−10..60 °C is [internal assumption] only; bandgap
  TC row ±0.203% P over that range is the largest budget row),
  humidity/EMC/insulation levels BLOCKED (§3).
- Load switch: IS 16444 Pt1 scope **excludes** meters without internal
  load switch — relay driver exists, switch rating/safety TBD. If the
  product drops the load switch, Pt1 applicability itself changes.
- Comms: built-in vs plug-in bidirectional module (Pt1 scope allows
  both); physical layer (RF/PLC/cellular/NB-IoT etc.) still open;
  DLMS profile/security/conformance BLOCKED on IS 15959 texts.
- Display content, prepaid, events, anti-tamper set: utility/CEA spec
  may impose beyond BIS — no authoritative text retrieved, BLOCKED.
- Recommendation: freeze indoor/outdoor + comms module strategy with
  D1/D2 (they drive enclosure, PSU, antenna, certification cost).
  Risk: EMC/insulation/climatic type-test failure is a board/enclosure
  redesign, not a firmware fix.

## 2. Recommended baseline product (for owner approval, not approved)
Single-phase, direct-connected, class 1 (conditional on §3), internal
load switch, DLMS/COSEM per IS 15959 Pt2, active-energy billing claim,
Q/S informative, A+ ADC disposition (conditional on D8 check), sensor/
PSU/crystal/cal per D5/D6 derived specs, ratings frozen per D4.
Any deviation reopens the linked decisions above.

## 3. Exact licensed standards to buy (why each; no limits invented)
Buy current editions **with all amendments**; confirm amendment set at
purchase (BIS programme-of-work counts are CP002 observations, not a
substitute for the purchased text).
1. **IS 16444 (Part 1):2015, reaffirmed 2020 + amendments** — primary
   product standard if D1=A/D2=A: accuracy limits, starting/creep,
   influence quantities, load switch, comms, type/routine/acceptance
   tests. Without it: no class claim, no BIS route, D3/D4/D9 unclosable.
2. **IS 15959 (Part 1):2011 + amendments** — DLMS/COSEM companion spec:
   object list, security, conformance. Without it: DLMS claim unverified.
3. **IS 15959 (Part 2):2016 + amendments** — smart-meter companion spec
   (additional to Pt1): smart-meter profile/events/security. Same reason.
4. **IS 13779** (referenced by IS 16444 Pt1) — referenced requirements
   may be normative via Pt1 clauses; buy to avoid missing invoked limits.
5. **IEC 62052-11:2020** — general requirements/tests/EMC/climatic/
   time-keeping for AC meters; needed if customer/export invokes IEC,
   and to judge whether IS route diverges. (CHF 405 list, CP002.)
6. **IEC 62053-21:2020** — static AC active-energy classes 0.5/1/2,
   accuracy tables (starting/minimum current, % error, influence
   variation — values BLOCKED). Needed for IEC class claim/export.
   (CHF 115 list, CP002.)
Conditional (buy only if claim/product triggers):
7. **IS 16444 (Part 2):2017 + amendment** and **IS 15959 Part 3**
   (verify edition from BIS) — only if transformer-operated variant (D1=B).
8. **IEC 62053-23 / 62053-24** — only if reactive billing claimed (D7).
9. **IEC 62052-31** — safety, only if safety certification claimed.
10. **IEC 62056 series** — DLMS/COSEM base standards referenced via
    IS 15959/IS-IEC 62056; buy parts actually invoked by purchased
    IS 15959 text. **IEC 62059** — dependability, only if claimed.
Also obtain (not standards purchase, owner inputs): BIS QCO/
certification route primary text (Gazette/BIS — CP002 secondary claim
of mandatory BIS under Smart Meters QCO 2023 is TBD-verify), CEA
functional/technical specification, and the target utility/customer
tender spec. These may impose comms/prepaid/event/SNDR requirements
beyond BIS and decide D8.

## 4. Cost / risk summary
- Cheapest next step with highest information: buy §3 items 1–4 (+5–6
  if IEC/export plausible) and freeze D1/D2/D4/D8. That converts every
  BLOCKED limit into a checkable requirement and decides A+ vs C.
- Biggest schedule risks, in order: (1) contractual SNDR discovered
  late → C redesign after AFE layout; (2) sensor/PSU/cal system budget
  (margin 0.046%) failing influence-quantity type tests; (3) routing
  convergence unproven on a stale netlist (259@iter4 historical);
  (4) comms/enclosure/EMC certification scope undefined.
- PPA anchor unchanged by product-definition choices A/A+: die
  3.3×3.3 mm, AFE 4.77 mW tt, logic ~1.03 mm². 3-phase or C each break
  this anchor (estimates in D2/D8, labelled as estimates).
- No-regret work while owner decides: CP003-07 primitives/cap array
  (done), accumulator/creep/cal-persistence fixes, bit-true HPF,
  RTL freeze then routing campaign. Full AFE layout stays gated.
