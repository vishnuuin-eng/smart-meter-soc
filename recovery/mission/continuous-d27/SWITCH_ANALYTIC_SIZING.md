# D-27 switch analytic sizing (offline, no simulator)

**Status: ANALYTIC ONLY.** No ngspice/live deck run, no PDK data read, no
design adopted, nothing pushed. F5 remains preferred research candidate,
REG conditional HOLD; proposals REG248/AZ60/blind18 NOT approved and not
executed. All process parameters are assumed ranges **[E/U]**, explicitly
**not PDK-measured**. Contract inputs [M] from
`continuous-prep/C3_SWITCHES_CONTRACT.md`: Int1 Cs=2 pF, Int2 Cs=0.25 pF,
Vcm=1.650 V, Vin range 0.97–2.33 V (|x1|≤680 mV), ε_req=2.5e-4 [E],
t_phase≈500 ns [E].

Files: `switch_model.py` (model), `test_switch_model.py` (28 tests),
`results.json` (machine-readable tables). **Tests: 28/28 PASS** (monotonicity,
flat-ratio Vin-independence, limits, both-off abstain, NaN/inf/non-physical
abstain, finite-difference slope check, driver inversion).

Assumed corners [E/U]: k′n/k′p = 80/30 (ss), 130/50 (tt), 180/70 (ff) µA/V²;
Vthn=|Vthp| = 0.85/0.70/0.55 V; Cox=4.9 fF/µm²; Cov=0.30 fF/µm; L=0.35 µm.
Hot [E]: k′∝T^−1.5, dVth/dT=−1.5 mV/K ⇒ ss/125 °C: k′n=52.4, k′p=19.6 µA/V²,
Vth=0.703 V.

**Correction applied 2026-12-21:** contract §3/§4 and REGISTRY_GAPS
GAP-SW-01/02 arithmetic corrected to 30.1 kΩ/241 kΩ, flagged to
owner; acceptance freeze and any live characterisation remain
gated. Historical 30 Ω analysis below preserved as superseded.

## 1. Headline finding — contract Ron acceptance is 1000× off its own formula

**FAIL / BLOCKED (owner correction of the [P] acceptance number).**
Contract §3/§4 states Ron ≤ ~30 Ω from Ron ≤ t_phase/(Cs·ln(1/ε_req)).
Arithmetic: 500 ns/(2 pF × ln 4000) = **30.1 kΩ**, not 30 Ω (ratio 1005×;
τ=30 Ω×2 pF=60 ps). The failing-first test pinned the correct arithmetic.
This report does **not** silently change the acceptance number — both are
carried below; correcting §4 is an owner decision. Consequences invert the
sizing problem: Ron is *not* the sizing driver; injection/feedthrough
(which grow with width) are, so switches want to be **small**, and the
ideal ron=20 Ω used in sims [M] is ~1500× inside the corrected budget.

Caveats before relaxing anything [U]: number of switches in series per path;
switch pole inside the OTA charge-transfer loop (τ=8.4 ns ⇒ pole ≈19 MHz,
comparable to OTA GBW class — harness sim under approved budget must confirm
no settling/PM degradation); DAC/reference switches into Cf are a separate
path. Corrected budget is switch-only settling, OTA settling in series [M].

## 2. Ron(Vin) sensitivity

TG: Ron=1/[k′n(Wn/L)(Vdd−Vin−Vthn)+k′p(Wp/L)(Vin−|Vthp|)], overdrives clipped
at 0 (subthreshold not modelled — model abstains if both off).
Flat-Ron ratio Wp/Wn=k′n/k′p = 2.67/2.60/2.57 (ss/tt/ff) [E/U] makes
G=k′n(Wn/L)(Vdd−Vthn−|Vthp|) Vin-independent where both devices are on
(verified: tt Ron of ss/hot-sized switch 9.92–10.10 Ω over Vin 0.97–2.33 V,
±1%). Off-ratio ⇒ worst Ron at a Vin extreme (test-pinned).

Settling budget Ron ≤ t/(Cs·ln(1/ε)), ε=2.5e-4:

| t_phase [E] | Int1 (2 pF) | Int2 (0.25 pF) |
|---|---|---|
| 250 ns | 15.1 kΩ | 121 kΩ |
| 500 ns | **30.1 kΩ** | **241 kΩ** |
| 1000 ns | 60.3 kΩ | 482 kΩ |
| 1700 ns | 102 kΩ | 820 kΩ |

Widths for the contract-stated 30 Ω (flat ratio) — shown to expose the cost:

| Corner [E/U] | Wn | Wp | Gate load |
|---|---|---|---|
| tt 27 °C 3.3 V | 47 µm | 123 µm | 343 fF |
| ss 27 °C 3.0 V | 112 µm | 299 µm | 829 fF |
| ss 125 °C 3.0 V | **140 µm** | **373 µm** | **1.03 pF** |
| ff 125 °C 3.6 V | 35 µm | 91 µm | 255 fF |

Widths for corrected 30.1 kΩ at ss/125 °C/3.0 V: Wn=0.14 µm, Wp=0.37 µm —
below any plausible minimum/matching width [U], confirming Ron does not size
the switch. Practical-width sensitivity (ss/125 °C/3.0 V, flat ratio, Int1):

| Wn/Wp (µm) | Ron | τ=Ron·Cs | Resid. @500 ns | Inj. slope equiv. raw / 1% resid. (µVrms @201 mVpk) | Feedthr. raw | Gate load |
|---|---|---|---|---|---|---|
| 1 / 2.7 | 4.19 kΩ | 8.4 ns | 1.3e-26 | 223 / 2.23 | 0.75 mV | 7.4 fF |
| 2 / 5.3 | 2.10 kΩ | 4.2 ns | 1.6e-52 | 447 / 4.47 | 1.50 mV | 14.8 fF |
| 5 / 13.3 | 839 Ω | 1.7 ns | ~0 | 1117 / 11.2 | 3.74 mV | 36.9 fF |
| 10 / 26.7 | 419 Ω | 0.84 ns | ~0 | 2234 / 22.3 | 7.46 mV | 73.9 fF |
| 20 / 53.3 | 210 Ω | 0.42 ns | 0 | 4469 / 44.7 | 14.8 mV | 148 fF |

Even Wn=1 µm settles to ε≈1e-26 in 500 ns [E model]. Sizing floor will be
set by minimum width, matching, leakage and the OTA-loop pole [U], not Ron.

## 3. Charge injection / feedthrough budgets

ΔV=α·Qch/Cs, Qch=W·L·Cox·Vov, α=0.5 [E]; distortion slope
dΔV/dVin=α·L·Cox·(Wn+Wp)/Cs (always >0; NMOS/PMOS terms add in slope even
where net ΔV cancels).

- **30 Ω-sized switch: FAIL by orders of magnitude.** Net ΔV at Vcm
  +113 mV (NMOS −38.8 mV, PMOS +151 mV), slope 0.220 V/V ⇒ 31,231 µVrms
  equiv. @201 mVpk vs ≤2 µVrms budget [P] — 15,600× over raw; even a 0.01%
  cancellation residual gives 3.12 µVrms > budget. Feedthrough raw 97.3 mV.
- **Practical Wn=2 µm: marginal.** Net ΔV at Vcm +1.61 mV (mostly constant ⇒
  offset, differential-cancellable), slope equiv. 447 µVrms raw; 1% residual
  (dummy/differential mismatch [E]) = 4.47 µVrms > 2 µVrms budget **FAIL**;
  0.45% residual would just meet it. Wn=1 µm: 1% residual 2.23 µVrms, still
  marginally over. Feedthrough raw 1.50 mV; 1% differential residual 15 µV
  (budget TBD owner [U]).
- **Int2 scaled /8 width on Cs/8: identical ΔV, slope and feedthrough**
  (test-pinned) — Int2 is not automatically safer; its saving grace is
  loop shaping/referral [U], not switch physics.
- **Bottom-plate sampling is the required mechanism**, not dummy alone:
  first-opening switch sees fixed Vin ⇒ signal-dependent slope removed to
  first order; residual is second-order (finite node impedance, clock skew
  vs 76 ns dead time [M], mismatch) and is **BLOCKED — must be measured**
  (contract §5.3/5.7), not assumed. Dummy (Qdummy≈Qch/2 [P]) only scales
  residual by mismatch fraction; it also adds gate load/feedthrough of its
  own and must track PVT. Tradeoff: BP costs timing complexity (staggered
  phi, already 76 ns stagger [M]) and one extra switch in path; dummy costs
  area/load and gives only ~20–40 dB [E]. Recommendation for the approved
  characterisation (not a design adoption): BP primary + dummy ablation.

## 4. kT/C and leakage

- kT/C [E arithmetic]: Int1 45.5 µVrms/sample single, 64.4 differential;
  in-band ÷√OSR [E, OSR unknown U]: 8.04/5.69/4.02 µVrms at OSR 64/128/256.
  At OSR 128, RSS with OTA ND 4.72 µVrms [M] = 7.39 µVrms vs ~8 µVrms total
  for 85 dB @201 mVpk [E] — **tight, itemise in ND budget** (contract §3).
  Int2: 128.7 single / 182 differential µVrms/sample; input-referred value
  depends on integrator gain + shaping [U], do not RSS directly.
- Leakage droop ΔV=I·t_hold/Cs; budget for ≤100 µV [P] over 500 ns:
  Int1 **400 pA**, Int2 **50 pA** (over 2 µs: 100/12.5 pA; 10 µs: 20/2.5 pA).
  1 nA leakage ⇒ 250 µV (Int1) / 2.0 mV (Int2) droop @500 ns — **FAIL** vs
  100 µV. Per-µm junction+subthreshold leakage at 60/125 °C is [U] —
  **BLOCKED, measure** (contract §5.4). Small widths help linearly.

## 5. Level-shifter / driver sizing equations

- Gate load per TG: Cg=Cox·L·(Wn+Wp)+Cov·(Wn+Wp)+routing. Practical
  Wn=2 µm: 14.8 fF; 30 Ω-sized: 1.03 pF (70× — another cost of §4 as written).
- Driver delay [E]: t≈C·Vdd/Iavg, Iavg≈½k′(W/L)(Vdd−|Vth|)² ⇒
  W=2·L·C·Vdd/(t·k′·(Vdd−|Vth|)²). For t=50 ns [E, ≪76 ns dead time M] into
  one 30 Ω-sized switch at ss/hot: Wn,drv=0.14 µm, Wp,drv=0.36 µm; ×12
  switches/phase [U count]: 1.62/4.32 µm. Into practical switches the driver
  is minimum-size class — skew budget is comfortable [E], crowbar/sequencing
  dominate LS design, not drive strength.
- Cross-coupled PMOS LS flip condition [E]: k′n(W/L)n(1.8−Vthn)² >
  k′p(W/L)p(3.3−|Vthp|)² ⇒ min (Wn/L)/(Wp/L) = **2.49 ss / 2.15 tt / 1.88 ff**
  [E/U]. Crowbar energy/flip ≈ Vdd,hi·Ikeeper·tflip [E]; keeper weak enough
  to flip at ss yet strong enough for noise/sequencing is the trade.
  Default-OFF with either rail absent [P]: explicit gate pull-downs required;
  startup transient **BLOCKED — simulate under approved budget** (§5.4/5.5).
- Dynamic power P=Cg·Vdd²·fs, fs [U] (take from adc_timing deck at execution):
  per practical switch @fs=256 kHz [E assumed] 0.041 µW; per 30 Ω-sized
  switch 2.88 µW. Switch count/phase [U] ⇒ total BLOCKED, per-switch only.

## 6. Verdicts vs contract §4 [P]

| Metric | Verdict |
|---|---|
| Model tests (monotonicity/limits/NaN-abstain) | **PASS** 28/28 |
| Ron ≤30 Ω acceptance as written | **FAIL/BLOCKED** — 1005× arithmetic discrepancy; owner must correct §3/§4 (formula gives 30.1 kΩ Int1) |
| Settling at practical widths (corrected budget) | **PASS [E model]** — Wn≥1 µm, residual ≤1.3e-26 @500 ns ss/hot; OTA-loop pole caveat [U] |
| Signal-dep. injection ≤2 µVrms | **FAIL** raw & dummy-only (1% resid. 2.2–4.5 µVrms at Wn=1–2 µm); **BLOCKED** on bottom-plate residual measurement |
| Feedthrough residual | **BLOCKED** — raw 0.75–1.50 mV (Wn=1–2 µm), budget TBD owner [U] |
| Leakage droop ≤100 µV | **BLOCKED** — budget 400 pA Int1 / 50 pA Int2 @500 ns; per-µm leakage [U] unmeasured |
| kT/C in ND budget | **PASS arithmetic / tight** — 5.69 µVrms in-band @OSR128 [E]; OSR [U] |
| LS delay/skew | **PASS [E]** equations + ratio ≥2.49 ss; crowbar/sequencing **BLOCKED** |
| Power/area | **BLOCKED** — fs and switch count [U]; per-switch numbers above |

No switch is designed or adopted by this slice. Next step remains the
contract §6 bounded characterisation **only under separate owner approval**
(live budget), now with corrected Ron arithmetic to freeze first, BP-vs-dummy
ablation, and leakage/LS-sequencing measurements. AEIC registry: equations
remain prep, not registry claims, until measured-vs-model error is reported.
