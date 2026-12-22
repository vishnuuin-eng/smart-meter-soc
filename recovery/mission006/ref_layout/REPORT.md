# Mission006 slice C — reference accuracy budget + layout robustness + reliability

**Verdict: direct reuse of the smart-meter bandgap *current* to feed the exact
W40/L1.5 cascode 1:4 mirror FAILS absolute ±2% by an order of magnitude
(−34.6…+63.3% centred, full corner/temp) — do not claim it. Ratio and Rout
track well when Iref/Igen come from the same bandgap (ratio err
+0.152…+0.273%, Rout secant 930–1270 kΩ at all 9 corner/temp points in new
simulation). The bandgap *voltage* is the accurate quantity
(1.2111–1.2276 V over all sim points); a Vref/Rset servo + one-point trim is
the credible ±2% path, not PTAT-current trim. Two-row layout is preferred on
measured evidence; alternatives below are geometry/estimate only until
DRC/LVS/PEX rerun. No push/install/reserved action taken.**

Evidence base: `adc/bandgap.spice` + BANDGAP_LP_RESULTS (5w),
mission005 elec (exact W40 qual) + physical (two-row/R-PEX/KLayout subsets),
mission004 layout (single-row). New bounded experiment in this directory:
`run_ref_layout.py`, 12 bandgap-reuse decks + 9 resistor-corner decks,
decks/logs retained, `sim_results.json` raw, `results.json` curated.

## 1. Bounded experiment — direct bandgap-current reuse (new simulation)

Unmodified bandgap; two added PMOS outputs (W10/L2, m=16, unit ≈ Icore)
tapped from its internal `pg` mirror gate feed TOP (Iref) and the VB diode
(Igen) of the exact mission005 mirror. Power-up tran (20 µs VDD ramp; plain
.op is the degenerate zero state), Vout stepped 1.4/1.65/1.9 V after settle
for Rout secant (±250 mV). m=17 tt check centres nominal
(Iref 99.12 µA, Iout 397.28 µA, −0.68%) — centring is a width choice, the
spread below is not.

| corner/T | Vref V | Iref µA | Igen µA | Iout µA | err vs 400 % | ratio err % | Rout kΩ |
|---|---|---|---|---|---|---|---|
| tt −40 | 1.2153 | 72.65 | 72.57 | 291.36 | −27.16 | +0.263 | 1045 |
| tt 27 | 1.2162 | 93.30 | 93.17 | 373.96 | −6.51 | +0.207 | 1068 |
| tt 125 | 1.2132 | 122.93 | 122.71 | 492.58 | +23.14 | +0.173 | 1084 |
| ss −40 | 1.2221 | 61.38 | 61.31 | 246.09 | −38.48 | +0.238 | 1124 |
| ss 27 | 1.2202 | 78.04 | 77.94 | 312.75 | −21.81 | +0.189 | 1270 |
| ss 125 | 1.2276 | 103.88 | 103.69 | 416.16 | +4.04 | +0.152 | 1247 |
| ff −40 | 1.2175 | 90.79 | 90.69 | 364.14 | −8.96 | +0.273 | 930 |
| ff 27 | 1.2179 | 116.60 | 116.44 | 467.41 | +16.85 | +0.218 | 959 |
| ff 125 | 1.2132 | 153.40 | 153.11 | 614.80 | +53.70 | +0.194 | 967 |
| tt 27, 3.0 V | 1.2111 | 92.48 | 92.35 | 370.71 | −7.32 | +0.209 | 1152 |
| tt 27, 3.6 V | 1.2210 | 94.08 | 93.95 | 377.08 | −5.73 | +0.206 | 1084 |

Key readings:

- **Absolute current is PTAT + resistor-corner dominated**: corner at 27 °C
  −16.4% (ss) / +25.0% (ff) vs tt; temp slope +0.319 %/K (log, tt
  −40…125 °C); supply only −0.88/+0.84% (3.0/3.6 V). Centred at m=17 the
  full-range Iout error is −34.6…+63.3%; even the meter range
  (−10…60 °C, estimated by slope interpolation) is ≈ −26…+39%.
- **Correlated Igen rescues Rout**: mission005's cliff (Igen=75 µA alone →
  Rout 494 kΩ tt / 411 kΩ ff−40, FAIL) does not appear when Igen tracks
  Iref — Rout ≥930 kΩ even at Igen=61 µA (ss−40), because Vb scales with the
  same current. The ≥90 µA floor applies to *independent* generator error,
  not common-mode reference scaling. Ratio err stays +0.15…+0.27%.
- **Vref is accurate, Vref drive is not**: Vref span −0.42…+0.94% vs tt27
  across all points, tempco ±29 ppm/K (−40…85 °C, prior), line +17 mV/V.
  But source impedance ≈ R2 = 93.8 kΩ (hi-Z node): ≈ −7.7% per µA of load
  (analytic, ESTIMATED) — any Vref reuse needs a buffer/servo, and the prior
  buffered-Vcm attempt failed transiently (REF_BUF_RESULTS).
- Resistor corners (new, 9 decks): ppolyf_u ±19.9% corner, −1.14%
  (−40…125 °C, tt); ppolyf_u_1k ±20.0% corner, −13.1% over temp. So
  Vref/Rset with an *untrimmed on-chip* resistor is still ±20% — trim or
  external R is mandatory; choose ppolyf_u for TC, never _1k/_3k for a
  precision set resistor.

## 2. Accuracy budget (absolute Iout = 400 µA target)

| Term | Magnitude | Class |
|---|---|---|
| Vref absolute / TC / line | −0.42…+0.94% / ±29 ppm/K / ±0.42% | VERIFIED |
| Bandgap current corner (27 °C) | −16.4 / +25.0% | VERIFIED |
| Bandgap current temp (PTAT) | +0.319 %/K | VERIFIED |
| Bandgap current supply (3.0–3.6 V) | −0.88 / +0.84% | VERIFIED |
| **Direct-reuse absolute Iout** | **−34.6…+63.3% centred** | **FAILED** |
| Mirror ratio systematic PVT | +0.155…+0.254% | VERIFIED |
| Mirror ratio, bg-correlated feed | +0.152…+0.273% | VERIFIED |
| Mirror mismatch | σ0.495% tt (n50), mean+3σ +1.69% | VERIFIED |
| Igen starvation alone (75 µA) | Rout 494/411 kΩ | FAILED |
| Igen correlated (61–153 µA) | Rout 930–1270 kΩ | VERIFIED |
| Routing-R parasitic, two-row / single tt | +0.101 / −0.204 pp | VERIFIED |
| Cap parasitic at DC | 0 | VERIFIED |
| Vout dependence | +0.48% @2.5 V, +2.93% @3.3 V; Rout≥500k only Vout≥0.60–0.75 V | VERIFIED |
| On-chip R corner / TC (ppolyf_u) | ±19.9% / −1.14% full temp | VERIFIED |
| Bandgap mismatch MC; post-layout PVT/MC; noise/PSRR; aging | unknown | NOT_RUN |

**±2% claim discipline:** absolute ±2% with direct current reuse is FAILED —
never claim. Ratio-only at tt: worst stack mean+3σ+parasitic = +1.78%
(ESTIMATED stack of VERIFIED terms) is inside ±2%, but post-layout PVT/MC
is NOT_RUN, so no across-PVT ±2% claim either. RSS is not used for
corner/temp systematics (they are not independent random terms).

**Credible path to ±2% absolute (proposal, not adopted):** Vref/Rset servo
(opamp forces Vref across ppolyf_u Rset, mirror the result; Igen from same
trimmed reference to keep correlation) + one-point trim absorbing the ±20%
resistor corner (trim factor range ≈0.83–1.25, step ≤0.25%). Residual TC
estimate: Vref ±29 ppm/K + R −69 ppm/K avg ⇒ ≈±0.6% over −40…125 °C
(ESTIMATED; servo offset/mismatch NOT_RUN). PTAT-current trim alone cannot
work: ±2% is only ±6 K of temp range; full-range trim factor would be
0.61–1.53 and still fail over temperature. External precision R removes the
trim need but adds pin/ESD/package unknowns (NOT_RUN).

## 3. Layout robustness — single-row (mission004) vs two-row (mission005)

Measured (mission005 physical) + new offline geometry/moment/routing
analysis of the two-row model rects and single-row sequence (`sim_results.json`):

| Metric | Single-row | Two-row |
|---|---|---|
| Area / bbox | 4,449 µm², 227×19.6 | **3,560 µm² (−20.0%), 108.2×32.9** |
| Magic DRC / LVS | 0 / PASS 45 dev | 0 / PASS 46 dev |
| KLayout BEOL+via subsets | **995 items (M1.2a 765, M2.2a 230)** | **0 items, exit 0** |
| Cap-PEX total | 318.5 fF (MIDO–VSS 51.2) | 271.3 fF (MIDO–VSS 57.1) |
| R-PEX err / Rout (tt) | −0.008% / 1101 kΩ (353 R) | +0.297% / 1066 kΩ (254 R) |
| Centroid BR/BO/CR/CO | exact x, single y | exact x **and** y (52.3, 16.0) |
| Var-x BO−BR / CO−CR (quad-gradient sensitivity) | −988 / +1113 µm² | **+423 / +423 µm²** |
| Var-y | 0 / 0 | 105 / 105 µm² (cancels in ratio) |
| Bus length | 227 µm | 108 µm |
| GEN centroid | centre x, same row | x centre, **y offset −10.25 µm** |
| Dummy | 4, symmetric | 5, asymmetric (cy 18.05) |

Routing balance (two-row, offline): per-finger stub lengths are identical
ref-vs-out for gate/source terminals in each row (e.g. TOP gate stubs
6.15 µm row0 / 4.95 µm row1 for both BR and BO); mid-node stubs differ by
bus position (MIDR 4.35/7.95 vs MIDO 5.55/6.75 µm) — a real, bounded
asymmetry consistent with the +0.101 pp R-PEX term. Row1 stubs are metal4
with 4 vias vs row0 metal2/2 vias; counts per kind are row-balanced
(except GEN/D), so mean stub length per kind balances. Stub current is
25 µA/finger except **GEN drain/source stubs carry the full 100 µA through
single vias** and TOP/OUT pin feeds carry 100/400 µA along the bus —
EM/current-density is the layout's unquantified risk (limits BLOCKED, below).
Quadratic-gradient sensitivity is ~2.3–2.6× lower in two-row (var-x delta
423 vs 988–1113 µm²); linear gradient cancels by centroid in both
(ESTIMATED model — no gradient coefficient in evidence, so no % claimed).

Alternatives — only measurable benefit, none adopted here:

1. **Keep two-row** — benefit VERIFIED above. Default.
2. **Split GEN 4×W2.5 distributed + parallel vias** — GEN centroid
   cy 5.75→16.0 µm, stub current 100→25 µA per via set (geometry/current
   arithmetic); electrical delta NOT_RUN, needs LVS/PEX rerun. Highest-value
   robustness change; also averages GEN mismatch.
3. **Pitch 4.6→4.2 µm** — −8.1% bbox area (geometry only), stub lengths
   unchanged, no accuracy benefit expected; PCell-frame spacing risk,
   DRC/LVS/PEX rerun mandatory. Defer unless area binds.
4. **Widen MIDR/MIDO/OUT/VB buses 0.6→0.9 µm** — bus R −33% (ESTIMATED),
   but total R-PEX err term is only ~0.1 pp, so accuracy benefit ≤~0.1 pp;
   cap/area cost. Only if EM requires.
5. **Double vias on GEN/TOP/OUT feeds** — current/via halved (arithmetic);
   cheap insurance pending EM limits.
Rejected without new evidence: 4-row fold, L change, cascode-bias change —
each invalidates existing qual for unmeasured benefit.

## 4. Reliability classification

| Item | Class |
|---|---|
| Mirror ratio PVT / mismatch / startup (prelayout, mission005) | VERIFIED |
| Bandgap startup, Vref TC/line; reuse-sim startup all corners (20 µs ramp) | VERIFIED |
| Two-row Magic DRC/LVS, KLayout BEOL+via subsets, R-PEX tt | VERIFIED |
| Absolute ±2% direct bandgap-current reuse | FAILED |
| Igen=75 µA alone Rout≥500 kΩ | FAILED |
| Single-row foundry BEOL spacing (995 items) | FAILED |
| Bottom-device saturation margin (negative all PVT, by wide-swing design) | FAILED |
| Vov margin ss/125 °C (291 vs 300 mV — pass, 9 mV thin) | VERIFIED (thin) |
| Buffered Vcm/DAC reference transient (prior) | FAILED |
| Gradient/quadratic mismatch, EM current-per-via, self-heating (~0.66 mW out branch) | ESTIMATED |
| Post-layout PVT/MC, bandgap MC, noise/PSRR, mid-node dynamics | NOT_RUN |
| Aging NBTI/PBTI/HCI/TDDB, resistor/PNP drift | NOT_RUN |
| EM signoff, latchup, ESD, antenna, density | NOT_RUN |
| SOA/transient overshoot (OUT/TOP/VB), brownout/slow-ramp/POR interaction | NOT_RUN |
| Thermal/package/board, long-term drift | NOT_RUN |
| KLayout foundry full DRC (deck/tool mismatch; install owner-gated) | BLOCKED |
| Foundry reliability/EM rule limits (not in evidence) | BLOCKED |

Reserved untouched: POR42, Phase B, screen14, foundry send, adoption/freeze,
KLayout install, push. Next measurable steps (routine scope): GEN-split
layout variant with LVS/PEX rerun; Vref/Rset servo schematic + trim-range
sim; post-layout PVT/MC on two-row; bandgap mismatch MC.
