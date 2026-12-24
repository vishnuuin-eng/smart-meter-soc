# Mission036 — area-aware OTA topology candidates (GF180MCU ngspice)

Date: 2026-12-24. Production HOLD. Schematic AC only — no noise/MC/settling/PSRR/CMRR/slew/PEX in this run.

## Method / fairness

- PDK: `design.ngspice` + `sm141064.ngspice` typical|ss|ff, `pfet_03v3`/`nfet_03v3`, Wunit=10 µm, `m=par=fingers`.
- Corners: tt 27 °C/3.3 V, ss 105 °C/3.0 V, ff −40 °C/3.6 V. Input CM = 1.65 V fixed all corners (per SPEC_GATES.md).
- Unity-gain follower AC (inn=out, inp DC 1.65 AC 1), loop gain A = H/(1−H), H=v(out)/v(inp).
  Gain = |A| at 10 Hz, UGB = |A|=1 crossing (log-interpolated), PM = 180°+∠A at UGB. `.ac dec 50 10 500meg`.
- Cl = 3 pF total incl. compensation (SPEC_GATES). Two-stage therefore Cc=2 pF + Cl=1 pF;
  sensitivity 4b repeats it with a true external Cl=3 pF (+Cc 2 pF = 5 pF total).
- No chopper switches / clamp caps / trim in any candidate (baseline simplified the same way).
  **PM is therefore optimistic**: the original chopped clean029 deck measures PM 34.7° tt
  vs 51.7° for the simplified baseline here. Candidates with PM 35–40° are at risk once
  chop network + PEX are added; FC shrink/mid PM margin is the safer kind.
- Bias: diode-mirror refs with ideal Iref, counted in IDD and in bias gate area separately.
  Bias is shared across channels in a real chip, so per-OTA IDD/area overstates the shared part;
  bandgap itself is not included. Bias resistors (45–90 kΩ) and 10 pF bias-node caps are
  testbench/shared-bias items, area excluded and stated, never hidden in core area.
- Area = gate area Σ W·L·m (µm²), core / bias / Cc separate. Cc at MIM 2 fF/µm²
  (PDK `cap_mim_2f0fF`), so 2 pF = 1000 µm². Gate area is a lower bound, not cell area.
- Hard gates: gain ≥60 dB, PM ≥28°, UGB ≥5 MHz, Vout DC 1.2–2.1 V. Preferred: ≥80 dB / ≥35° / ≥8 MHz.
- Reproduce: `python3 gen_and_run.py` (writes `decks/*.spice`, `raw/*.raw`, `results.json`).

## Results (gain dB / UGB MHz / PM °)

| # | Candidate | Core gate | Bias gate | Cc MIM | Total | tt27 | ss105/3.0V | ff−40/3.6V | IDD tt | P tt | Verdict |
|---|---|---:|---:|---:|---:|---|---|---|---:|---:|---|
| 1 | FC029 baseline | 4960 | 380 | – | 5340 | 108.9/13.14/51.7 | **56.8**/6.31/70.0 | 110.0/15.71/52.0 | 0.268 mA | 0.883 mW | **FAIL hard** (ss gain, CM=1.65) |
| 1b | FC029, CM=VDD/2 sens. | 4960 | 380 | – | 5340 | 108.9/13.14/51.7 | 87.2/9.64/62.6 | 110.4/15.73/52.0 | 0.268 mA | 0.883 mW | pass (sensitivity only) |
| 2 | FC shrink | 2200 | 200 | – | **2400** | 102.2/8.27/66.0 | 74.7/6.01/66.7 | 105.7/10.06/65.8 | 0.092 mA | 0.304 mW | PASS hard; ss gain/UGB < preferred |
| 3 | FC mid | 2840 | 260 | – | 3100 | 109.7/8.66/48.9 | 99.5/6.90/56.7 | 109.9/10.34/48.7 | 0.108 mA | 0.356 mW | PASS hard + pref. gain/PM; ss UGB <8 |
| 4 | Two-stage Miller | 1400 | 20 | 1000 | 2420 | 92.9/6.93/38.7 | 70.4/5.69/36.0 | 97.2/8.39/40.0 | 0.059 mA | 0.195 mW | PASS hard (Cc2+Cl1); ss gain/UGB < pref. |
| 4b | Two-stage, Cl=3p sens. | 1400 | 20 | 1000 | 2420 | 92.9/6.12/**26.6** | 70.4/4.99/**25.1** | 97.2/7.42/**27.5** | 0.059 mA | 0.195 mW | **FAIL hard** PM (UGB ss) at true Cl=3p |
| 5 | Telescopic PMOS | 2880 | 500 | – | 3380 | 86.0/8.60/59.3 | 61.4/5.21/72.6 | 119.0/10.62/58.2 | 0.080 mA | 0.263 mW | PASS hard barely (ss margin ~0); reject, see below |
| 6 | Current-mirror OTA | 3440 | 20 | – | 3460 | 65.4/7.59/84.4 | 61.6/5.20/85.3 | 67.1/9.21/85.1 | 0.060 mA | 0.197 mW | PASS hard barely; reject on margin/area |
| 7 | NMOS-input FC | 2160 | 380 | – | 2540 | 93.8/14.31/38.3 | 82.9/11.17/42.9 | 102.8/18.03/34.8 | 0.119 mA | 0.392 mW | PASS hard + pref. (PM ff 34.8°≈35); flicker risk |

Vout DC = 1.65 V all candidates/corners (1b: 1.5 V ss, 1.8 V ff by construction).

## Exact sizes (fingers × 10 µm / L µm; pairs listed once)

1. **FC029 base**: tail P 8/2, input P 14/2, fold N 11/8, ncasc N 4/4, pmir P 6/2, pcas P 24/4.
   Bias: pb_tail ref P 1/2 @24 µA, pb_bias ref P 1/2 @12 µA, pb_fold ref N 2/8 @20 µA,
   nb_cascn = P src 1/2 (gate pb_bias) + 45 kΩ + N diode 2/8. (nb src runs at half ref current,
   as in the mission033 deck; running it at 24 µA pushes nb_cascn to 2.23 V and collapses ss.)
2. **FC shrink**: tail P 4/2, input P 10/2, fold N 6/6, ncasc N 2/4, pmir P 3/2, pcas P 12/3.
   Bias refs @8.4/4.2/6.3 µA, nb R=90 kΩ. ~0.5× fingers (input kept at 10f), ~0.35× current.
3. **FC mid**: tail P 6/2, input P 10/2, fold N 8/6, ncasc N 3/4, pmir P 4/2, pcas P 16/3.
   Bias refs @12/6/10.5 µA, nb R=90 kΩ. ~0.7× fingers, 0.5× current.
4. **Two-stage**: tail P 2/2, input P 7/4, NMOS mirror N 2/6, driver N 10/4, load P 4/4,
   Cc 2 pF + Rz 1.5 kΩ, Cl 1 pF, ref @12 µA. (Stage-1 output node is the inp-side drain;
   the opposite wiring latches the follower — caught in sweep.)
5. **Telescopic**: tail P 4/2, input P 20/4, pcas P 8/4, ncasc N 3/4, nmir N 4/4 (cascode mirror,
   self-biased). pb_casc gen: P diode 4/4 + 65 kΩ to VDD + N sink 2/8, refs @12/20 µA.
6. **Current-mirror**: tail P 4/2, input P 20/6, ncasc N 3/4, nmir N 6/6, ref @12 µA. No PMOS cascode.
7. **NMOS FC**: tail N 4/2, input N 5/2, fold P 6/8, pcas P 4/4, nmir N 3/2, ncasc N 6/4.
   Bias: nb_tail ref N 1/2 @16 µA, nb_bias @8 µA, pb_fold ref P 2/8 @16 µA,
   pb_cascp = N sink 1/2 + 45 kΩ + P diode 2/8.

## Key findings

1. **Baseline fails ss at fixed CM=1.65 V — real, not a simplification artifact.**
   Simplified base: ss gain 56.8 dB. Original chopped clean029 deck rerun: ss CM=1.65 V →
   53.1 dB/7.29 MHz/42.5°; ss CM=1.5 V (=VDD/2) → 92.6 dB/9.03 MHz/38.9°; tt CM=1.65 → 119.7/11.27/34.7.
   Mechanism: at VDD=3.0 V, CM=1.65 V the PMOS tail+input stack starves (nt=2.75 V, tail Vsd≈0.25 V),
   input-side current drops, fold−input branch current balloons, na collapses to 0.76 V and the
   cascode/mirror output resistance collapses. The stated baseline numbers (gain 93–120 dB) hold
   only near CM=VDD/2. **Owner decision needed: is CM really fixed 1.65 V at VDD=3.0 V, or VDD/2?**
   All shrink/mid sizing below assumes fixed 1.65 V and passes either way at tt/ff.
2. **Current density, not finger count, is the lever.** Same-density shrink (0.5× fingers, 0.5× current)
   failed ss: 47.6 dB/3.80 MHz. Same-density mid failed ss gain 51.8 dB. Cutting current faster than
   fingers (shrink 0.35×, mid 0.5×) restores headroom: gain 74.7/99.5 dB ss, and power falls with it.
   Even baseline fingers at half current pass all corners (101.6–111.2 dB, UGB 7.0–10.8 MHz, IDD 0.134 mA)
   — clean029 is over-biased for this CM/corner set. Fold L8→6 and pcas L4→3 in shrink/mid saved
   480–640 µm² gate with no AC loss (slightly better UGB/PM); flicker WL cost noted below.
3. **FC mid is the safest PMOS-input pick**: total gate+bias 3100 µm² (−42% vs base), 0.356 mW tt
   (−60%), gain ≥99.5 dB and PM ≥48.7° all corners, UGB 6.9–10.3 MHz. Only preferred miss: ss UGB <8 MHz.
   FC shrink is the smallest passing FC (2400 µm², 0.304 mW) but ss gain 74.7 dB / UGB 6.0 MHz
   leaves less margin for chop switches, PEX and MC.
4. **Two-stage is smallest power (0.195 mW) and near-smallest area (2420 µm² incl. Cc MIM), but only
   under the total-cap rule.** With a true external Cl=3 pF it fails PM at every corner (25–28°).
   If the SC integrator really presents 3 pF, two-stage needs a bigger 2nd stage / larger Cc and
   the area/power advantage shrinks. Also untested here: PSRR, slew, settling tail, output swing,
   Cc bottom-plate parasitics. Do not pick it on this table alone.
5. **Telescopic and current-mirror only pass after inflating the input pair** (20f, WL 800/1200 µm²),
   ending larger than FC mid with ss gain margin ≈1.5 dB and UGB margin ≈0.2 MHz. Telescopic ss OP is
   asymmetric (nd1=1.90 V vs nd2=1.76 V, output-side pcas Vsd≈0.11 V) — CM/headroom fragile, output
   swing restricted. Current-mirror gain is capped by input ro (no PMOS cascode). Both rejected:
   a topology failing headroom/margin logic is rejected even if AC passes.
6. **NMOS-input FC passes everything electrically** (2540 µm², gain ≥82.9 dB, UGB ≥11.2 MHz) after
   shrinking cascodes (pcas 8→4f, ncasc 12→6f) and raising branch current — as first drawn PM was
   4–10°. Risks are contributor logic, not AC: NMOS input WL is only 100 µm² (vs 200–280 PMOS) and
   NMOS flicker/offset per WL is typically worse; chopper+trim must be proven to close it.
   PM 34.8–42.9° also has less chop/PEX margin than FC shrink/mid.

## Flicker/offset WL proxy (per device, µm²; larger = lower flicker/σ, all else equal)

| Candidate | Input WL | Fold / mirror-load WL | Note |
|---|---:|---:|---|
| 1 FC029 | 280 (P) | fold 880, pcas 960 | reference |
| 2 FC shrink | 200 (P) | fold 360, pcas 360 | fold/pcas WL −59%/−63%: chopper must carry flicker |
| 3 FC mid | 200 (P) | fold 480, pcas 480 | −45%/−50% vs base |
| 4 Two-stage | 280 (P) | mirror 120 | mirror/driver offset referred via stage-1 gain |
| 5 Telescopic | 800 (P) | nmir 160 | input WL bought with area |
| 6 C-mirror | 1200 (P) | nmir 360 | input WL bought with area |
| 7 NMOS FC | 100 (N) | fold 480 (P), nmir 60 | NMOS input flicker is the open question |

No noise/offset/MC was simulated here; WL is a proxy only. Chopped sampled flicker evidence
(fnoicor=1) remains pending per SPEC_GATES for whichever topology is picked.

## Sweep failures kept honest (not in results.json final set)

- FC same-density shrink ss 47.6 dB/3.80 MHz; same-density mid ss 51.8 dB — see finding 2.
- Enlarging tail/input fingers at full current (tail16/in20) latched the follower DC point
  (cascode branch off, nd≈3.1 V) — a second DC solution; avoided.
- Two-stage first sizing (24 µA ref, small 2nd stage): PM 26.1° ss FAIL; low-I alone PM 17.8° ss;
  fixed by low-I + larger driver/load (10f/4f) + Rz.
- Telescopic first sizing (6f tail/14f input L2): gain 36.7–45.9 dB, input triode at ff.
- Current-mirror first sizing (7f input L6): gain 55.4–60.2 dB, ss UGB 2.93 MHz FAIL.
- NMOS FC first sizing (pcas 8f/ncasc 12f, low branch current): PM 4.0–9.7° FAIL.

## Recommendation

- **Primary: FC mid (3)** — passes hard gates with real margin at fixed CM=1.65 V, −42% gate area
  and −60% power vs clean029, PMOS input flicker logic unchanged in kind.
- **Area/power alternative: FC shrink (2)** if ss gain/UGB margin after chop+PEX+MC still closes.
- NMOS FC (7) only if chopped flicker/trim evidence closes the NMOS-input question.
- Two-stage (4) only if the 3 pF-total-cap interpretation is confirmed as the real load.
- Before any pick is physical: chopped transient settling in 534 ns phase, sampled noise/flicker,
  offset MC + trim coverage, PSRR/CMRR, swing, startup, then layout/DRC/LVS/PEX. None run here.

Files: `gen_and_run.py`, `decks/` (27 decks), `raw/` (27 AC raw), `results.json`, this report.
Not pushed, no ZIP (per task).
