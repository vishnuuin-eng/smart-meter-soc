# Mission006 slice B — two-row post-layout PVT/MC + generator sensitivity fix

**Verdict: CONDITIONAL_PASS. Two-row R-PEX extracted cell passes PVT 9/9
corner/T and mismatch MC at nominal Igen=100 µA (σ=0.49 % tt, Rout min
979 kΩ). Generator cliff confirmed post-layout and NOT mismatch-rescuable
(Igen=75 µA: Rout median 492 kΩ, only 5/30 MC samples ≥500 kΩ). Fix is
available with no layout change: ratio-track Igen from Iref at
1.10–1.25× (110–125 µA nominal); if a layout respin happens anyway,
Wgen 10→7.5 µm shifts the cliff a further 25 % in current. Replica-bias
and diode-stack generators FAIL / are rejected with evidence below.
222/240 bounded ngspice decks. No push, no reserved action.**

Base: mission005 compact two-row W40/L1.5 (3,560 µm², Magic DRC 0, LVS
PASS, R-PEX err +0.297 %, Rout 1,066 kΩ deriv / 1,056.5 kΩ secant) +
mission005 elec prelayout qual. Extracted body (46 dev, 254 R, 16 C)
reused verbatim from `mission005/physical/results/tworow/s2_rpex.spice`;
reproduction gate: err +0.297 %, Rout 1,057 kΩ secant (1.4–1.9 V),
Vb 1.140 V — matches. Targets unchanged: |err|≤2 % @400 µA/1.65 V,
Rout≥500 kΩ, Vov≤300 mV. Runner `run_mission006_elec.py`, decks/logs
retained, `results.json` + `summary.txt`.

## 1. Extracted PVT (corner × T, Iref=Igen=100 µA, Vout sweep)

VDD 3.0/3.6 spot-checks identical to 3.3 (ideal Iref/Igen sources —
supply sensitivity lives in the reference, mission005 resistor-fed data
stands), so 9 unique corner/T rows:

| corner/T | err % | Rout kΩ | Vov b/c mV | Vb V | Vmid,out V | sat marg b mV | comp98 V | compRout500 V |
|---|---|---|---|---|---|---|---|---|
| tt −40 | +0.333 | 917 | 185/170 | 1.127 | 0.154 | −21 | 0.288 | 0.60 |
| tt 27 | +0.297 | 1057 | 224/207 | 1.140 | 0.187 | −31 | 0.347 | 0.65 |
| tt 125 | +0.276 | 1208 | 282/262 | 1.158 | 0.234 | −47 | 0.438 | 0.70 |
| ss −40 | +0.284 | 963 | 193/178 | 1.252 | 0.158 | −20 | 0.293 | 0.60 |
| ss 27 | +0.252 | 1099 | 234/217 | 1.269 | 0.192 | −31 | 0.355 | 0.65 |
| ss 125 | +0.231 | 1247 | **295**/274 | 1.292 | 0.241 | −47 | 0.447 | **0.75** |
| ff −40 | +0.386 | **887** | 177/162 | 1.003 | 0.149 | −20 | 0.283 | 0.60 |
| ff 27 | +0.346 | 1025 | 214/198 | 1.013 | 0.182 | −30 | 0.340 | 0.65 |
| ff 125 | +0.328 | 1177 | 270/250 | 1.025 | 0.227 | −46 | 0.427 | 0.70 |

All 9 PASS err/Rout/Vov. Vs prelayout: err shifts +0.08…+0.13 pp
(+0.231…+0.386 % vs +0.155…+0.254 %, R-PEX source degeneration),
Rout min 887 kΩ (ff/−40, prelayout 901), **Vov max 295 mV at ss/125 °C
— only 5 mV margin (prelayout 291)**. Bottom sat margin still negative
everywhere (−20…−47 mV, wide-swing bias by design). Compliance
unchanged: current to comp98 ≤0.447 V worst-case, Rout≥500 kΩ only for
Vout≥0.60–0.75 V. Spec Vout≥0.75 V if Rout matters.

## 2. Extracted mismatch MC (`sw_stat_mismatch=1`, global off)

**Failure preserved first:** MC on the verbatim extracted deck returned
σ=0.0 % in all groups — model mismatch area `par_weff=par*(w-par_w)`
uses the raw subckt numbers `w=2000 l=300` (`.option scale=5n`), so
var_vth≈0. Evidence: `decks/evidence_mc_zero_mismatch_scale_bug.spice`.
Fixed by rewriting to physical `w=10u l=1.5u m=1 par=1`, dropping
`scale`; nominal check DC-identical (err +0.297 %, Rout 1,057 kΩ).
Any future extracted MC that skips this rewrite is void.

| cond | n | mean µA | σ % | mean±3σ err % | Rout min/med kΩ | Rout≥500 | Vb σ mV |
|---|---|---|---|---|---|---|---|
| tt 27, Igen100 | 50 | 401.41 | 0.488 | −1.11…+1.82 | 979/1058 | 50/50 | 1.57 |
| ss 125, Igen100 | 30 | 400.84 | 0.326 | −0.77…+1.19 | 1182/1248 | 30/30 | 1.41 |
| tt 27, Igen75 | 30 | 401.62 | 0.286 | −0.45…+1.26 | 481/**492** | **5/30** | 1.18 |
| tt 27, Igen90 | 30 | 401.59 | 0.399 | −0.80…+1.59 | 709/744 | 30/30 | 1.36 |

σ matches prelayout (0.488 vs 0.495 % tt; 0.326 vs 0.325 % ss125) —
layout parasitics do not materially change mismatch. Per-die |err|≤2 %
credible but thinner post-layout (mean+3σ=+1.82 % tt, R-PEX mean shift).
Unseeded agauss, samples in `results.json`; σ rel. uncertainty ~10 %
at n=50.

## 3. Generator cliff — mechanism (extracted + schematic agree)

Vb = Vth,gen + Vov,gen; tt/27 generator Vov=464 mV, gm=0.394 mS, so
dVb/dIgen≈2.5 kΩ: Igen 100→75 µA drops Vb 1.140→1.073 V. Cascode Vgs
is fixed by its current, so Vmid,out falls 0.187→0.137 V, bottom sat
margin −31→−101 mV, bottom gds rises (triode), and
Rout≈gm,cas/(gds,cas·gds,bot) collapses (trend verified; OP-point
prediction underestimates secant by ~0.64×, do not use as absolute).
Top node rises to force Iref through the starved cascode, inflating
Vov,bottom (365 mV @Igen50 tt; 331 mV @Igen75 ss125).

Extracted Igen sweep (err % / Rout kΩ / Vov,b mV / compRout500 V):

| Igen | tt 27 | ff −40 | ss 125 |
|---|---|---|---|
| 50 | +0.51/286/**365**/— FAIL | — | — |
| 75 | +0.43/**492**/251/— **FAIL Rout** | +0.58/**408**/197/— **FAIL** | +0.32/593/**331**/1.0 **FAIL Vov** |
| 85 | +0.38/639/236/0.90 | +0.50/534/186/—* | — |
| 90 | +0.35/743/231/0.80 | +0.46/623/182/0.90 | +0.27/882/**304**/0.80 **FAIL Vov** |
| 100 | +0.30/1057/224/0.65 | +0.39/887/177/0.60 | +0.23/1247/295/0.75 |
| 110 | +0.25/1623/221/0.55 | +0.33/1341/174/0.50 | +0.20/1931/290/0.70 |
| 125 | +0.21/3378/218/0.55 | +0.28/2618/172/0.45 | +0.16/4274/286/0.65 |

\*ff/−40 Igen85 secant Rout passes (534) but local Rout stays <500 kΩ
up to the 1.0–1.4 V segment — marginal, do not spec 85 as floor.
**Measured floor: Igen/Iref ≥0.90 for Rout (tt/ff), but ss/125 °C Vov
needs Igen≈100** (90 fails Vov at 304 mV). Nominal 100 has zero
starvation margin at ss125.

## 4. Fix alternatives (schematic decks, same targets/metrics)

| Alternative | Key result | Cost / verdict |
|---|---|---|
| **Overbias Igen 110/125, ratio-tracked from Iref** | Rout tt 1656/3425, ff−40 1366/2674, ss125 Vov 290/286 PASS; tolerates −18 %/−28 % drop to 90 floor; compRout500 improves to 0.55/0.45–0.55 | +10/+25 µA gen branch (+1.7/+4.2 % of 600 µA total). **No layout change** if Igen ratio is set in reference. **Recommended immediate fix.** |
| Ratio tracking alone (Igen=Iref) | Iref=Igen=50/75/125: Rout 1441/1202/986, ratio err +0.31/+0.24/+0.17 % | Proves cliff is **ratio** error, not absolute current: tracking locks sat margin ≈−32…−35 mV at any absolute level. Necessary companion to overbias. |
| Wgen 10→7.5 µm (layout) | Igen75: Rout 1097 tt / 933 ff−40 / 1276 ss125, Vov ss125 291, all PASS; Igen100 Rout 5208 err +0.041 %; Igen50 still FAIL 411 | Cliff shifts 25 % in current. Gen gate 15→11.25 µm² but breaks 10 µm unit finger (centroid/dummy rework, re-LVS/PEX). **Recommended if respin anyway**; combined Wgen7.5+Igen110 nominal survives −25 % (82.5 µA: Rout 1701 tt/1429 ff). |
| Wgen 10→5 µm (layout) | Igen50 tt Rout 1152 PASS; Igen75 ff 7353; but Vb ss125 =1.576 V, Vmid 0.450 V | More margin than needed; Vb headroom (1.42 V to 3.0 V rail), gen mismatch area halved (Vb σ ↑~1.4×, estimate — not MC-measured), half-finger. Hold as fallback. |
| Wgen 20 µm + Igen 200 | Rout 1068 nominal, Igen150 (−25 %) Rout 493 FAIL | Fractional sensitivity invariant — bigger gm does not help fractional error. Double gen power. **Reject.** |
| Wcas unit 40→60 µm | Igen75 Rout 800 tt / 668 ff PASS | +150 µm² gate (ref+out cascode), large layout growth. Works, poor PPA vs gen fix. Reject unless compliance also needed (comp98 0.312). |
| Wbot unit 40→60 µm | Igen75 Rout 609 tt / **510 ff, compRout500 none** | +150 µm² gate, marginal at ff. Reject. |
| Rgen 500 Ω degeneration | Igen75 tt Rout 714 PASS, nominal 2778 | Resistor area/PVT adds Vb spread (±I·R·tol), dVb/dI worsens. Inferior to Wgen shrink. Reject. |
| Replica stack (cascode diode + bottom gate=top) | Igen100 Rout 311 FAIL, Vov 327 FAIL; Igen125 Vb=5.86 V latch-like equilibrium; Igen50/75 err −49/−24 % | Positive feedback via top node — not a stable bias generator as drawn. **Reject; failure preserved in decks/logs.** |
| Diode stack (bottom+cascode diodes) | Rout huge but Vb=2.06 V, Vmid=0.886 V, compRout500=1.0 V | Destroys low compliance, the point of wide-swing. Reject. |
| Wgen 15 µm | Igen100 Rout 407 FAIL | Wrong direction, confirms mechanism. Reject. |

## 5. Recommendation / spec to carry forward

1. **Now, no layout change:** derive Igen from the same reference as
   Iref at ratio **1.10–1.25** (110–125 µA at Iref=100 µA). Budget
   +10–25 µA. Spec floor Igen/Iref≥0.90 (Rout) with ss125 Vov covered
   by the overbias margin. Do not starve or independently generate Igen.
2. **If two-row layout is respun for other reasons:** Wgen=7.5 µm,
   keep Igen=100–110 µA nominal; re-run DRC/LVS/PEX + this PVT/MC set.
   (Schematic-only evidence here; extracted Wgen7.5 not yet laid out.)
3. Compliance spec unchanged: Vout≥0.75 V for Rout≥500 kΩ,
   Vout≥0.45 V (comp98) for current accuracy only.
4. Vov ss125 margin is 5 mV extracted at nominal — overbias to 110
   restores it to 10 mV; any future Vov tightening needs Wbot/Wcas
   growth, not generator tweaks.

## Limits

Extracted = Magic extresist lumped R + cap PEX, not field solver;
foundry DRC signoff still BLOCKED (mission005, KLayout deck mismatch).
MC global-off, unseeded, n=30–50. Alternatives are schematic-level
(except overbias/tracking, also verified on extracted deck); Wgen
resize needs layout + re-extraction before any claim. No noise/PSRR/
startup re-run (mission005 stands; Vb node cap 28 fF extracted).
No production adoption/freeze implication.

Files: `run_mission006_elec.py`, `decks/*.spice` (223 incl. evidence),
`logs/*.log`, `results.json`, `summary.txt`, this REPORT.
