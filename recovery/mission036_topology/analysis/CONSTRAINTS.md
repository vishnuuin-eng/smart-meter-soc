# Mission036 — OTA topology / area-constraint analysis (smart-meter GF180MCU)

No sims run. Labels: **[M]** measured/file · **[E]** estimate · **[P]** proposal.
Sources: mission029 sizing029.json, mission033 PM/flicker checkpoint, mission034
trim/bias checkpoint, mission035 floorplan REPORT, autonomy013 AFE_AREA_LEDGER.

## 0. Verdict first

1. **The folded cascode is not area-exceeding because of its input pair. It is
   exceeding because fold + p-cascode are 74% of gate area, bought for
   flicker/mismatch/output-resistance that the spec no longer needs at that
   size** (gain is 93–120 dB [M] vs 80 preferred / 60 minimum; flicker is
   chopped; offset/D is per-die trimmed). Schematic-first fix: spend WL only
   where noise/offset physics demands it.
2. **Recommended: two-stage Miller OTA (PMOS input) as primary candidate,
   properly re-biased shrunk folded cascode as fallback.** Two-stage is the
   only topology that simultaneously cuts gate area ~3×, removes the
   nd2c parasitic pole that kills PM, gives rail-ish swing, and lets UGB be
   set by Cc to the ~4–6 MHz actually needed (less sampled-noise folding,
   less current). Its risks (PSRR, NMOS mirror flicker, chop feedthrough
   through Cc, settling doublet) are all falsifiable in one schematic pass —
   §7.
3. **No OTA topology fits keepout A (1650×200).** Non-OTA AFE alone exceeds
   A's usable area. Topology choice decides fit at Option C / C+290, not A.
4. **Power spec conflict to freeze:** clean029/core125 IDD is 0.283–0.287 mA
   [M] = **0.85–0.95 mW/OTA** at 3.0–3.3 V, ~1.8× the ~0.5 mW target.
   ×6 OTAs ≈ 5.1–5.7 mW before PGA/bias. Any topology kept at present branch
   currents fails the power target; current must be re-budgeted with area.

## 1. What is actually exceeding what (area budget derivation)

clean029 gate [M]: tail 8f×10/2=160, input 14f×10/2=560×2, fold 11f×10/8=880×2,
n-casc 4f×10/4=160×2, p-mirror 6f×10/2=120×2, p-casc 24f×10/4=960×2 →
**4,960 µm²/OTA**. Fold (1,760) + p-casc (1,920) = 3,680 = **74.2%**.
Cell estimate 15,468 µm² (×3.12 gate) [M029]; floorplan E 209×109=22,781
(×4.59), D signal-flow 168.4×155=26,102 [M035]. Plus 2 pF comp cap ~1,000 µm²
[E] per OTA (Cl=3 pF total incl. 2 pF comp [M033]).

OTA count: **×6** (Int1+Int2 × 3 channels) [M ledger], before any PGA OTA.

| Quantity | µm² | vs budget |
|---|---:|---|
| OTA ×6 at floorplan E + comp caps | 136,686 + ~6,000 = **142,686** | ledger OTA nominal 73,437 → **excess ≈ +69k** |
| AFE total, chop×3+PGA1 nominal [M ledger] | 427,202 (with OTA booked at 73,437) | — |
| Non-OTA remainder (427,202−73,437) | 353,765 | includes chop delta 14,316, caps, bandgap 75k [U], routing 25% |

Per-OTA floorplan+comp budget implied by each frame (non-OTA held at nominal):

| Frame | usable / reserve-90% | per-OTA budget usable | per-OTA budget reserve |
|---|---:|---:|---:|
| A 1650×200=330k | 297.0k / 297.0k | **negative (−9,461)** | negative |
| C 1650×275=453.75k | 420.75k / 408.375k | **11,164** | **9,102** |
| C+ 1650×290=478.5k | 445.5k / 430.65k | 15,289 | 12,814 |

Consequences:
- **A is dead regardless of OTA** (non-OTA 353.8k > usable 297k). Do not let
  OTA shrink be sold as an A-fit path; A needs bandgap/cap/routing cuts too.
- **Design target: ≤9.1k µm²/OTA floorplan incl. comp cap** (fits C at
  reserve-90% nominal), hard ceiling 11.2k (C usable only). Current E+comp
  = 23.8k → must cut **2.1–2.6×**.
- Int1/Int2 differentiation relaxes Int1: if Int2 OTAs are 6k each [E],
  Int1 budget at C-usable = (66,985−18,000)/3 ≈ **16.3k**. Int2 noise/gain
  requirements are relaxed by Int1 loop gain in-band; using six identical
  full-spec OTAs is itself an area error. Freeze Int2 spec separately (§6).
- Die context: 3.3×3.3 mm = 10.89 mm²; AFE strip 0.45 mm² ≈ 4% of die.
  "Exceeding" is strip-height vs logic/SRAM/DRT, not die area.
- Extras not in OTA floorplan, must be ledgered once, not per-OTA by stealth:
  chopper switches+drivers (gate delta 1,084.8 µm²/OTA booked ×3 [M ledger]),
  trim DAC (Candidate A span 568 µV / LSB 37.1 µV [M034]; cell [E] 1.5–3k/OTA
  incl. switches/decoder share), shared bias gen gen034c: Rset strip
  **13.6k µm² at w=2** + Ccomp 400 [M034] — shared ×1, comparable to one
  whole OTA budget; Rset width/segmentation is an area decision.

## 2. Spec translated to schematic constraints (precise, before physical)

| Spec | Schematic consequence |
|---|---|
| Gain ≥60, pref 80 dB | clean029: 92.6 dB ss105 / 119.7 tt [M033]. **12.6 dB excess over preferred at worst corner** — gain is tradeable for area/power in every topology below. Finite-gain SC error at β=0.5, A=80 dB ≈ 200 ppm; 60 dB ≈ 2,000 ppm — freeze which the metrology budget actually needs. |
| PM ≥28, pref 35° | FC PM is set by nd2c parasitic: 252 fF both-node crossing, nd2c 300 fF→PM 24.4° tt [M034]. Any single-stage cascode topology inherits layout-parasitic PM risk; two-stage Miller PM is set by Cc (schematic-owned). |
| Settling D ≤500 µV, MC trimmed | Trimmed PASS 315.6/219.2 µV screens ff105/ff−40 [M034]; untrimmed FAIL. D is injection/offset-dominated, not tau-dominated: τ≈36 ns vs ~534 ns phi window [M033]. **UGB 9–11 MHz is excess**; ~4–6 MHz [E] still gives ≥7τ. Excess BW costs current and folds sampled noise. |
| SNDR ≥85 dB @201 mVpk | OTA-referred noise budget **7.99 µVrms** in-band. Chopped sampled estimate 3.09 µV ss105 [M033] → passes with ~2.6× margin. |
| SNDR ≥85 dB @20 mVpk (preserved) | Budget **0.795 µVrms**; present 3.09 µV FAILs ×3.9 in voltage. **No topology swap fixes this alone** — needs PGA×8 referral (→~0.39 µV [E] if PGA noise is low), lower UGB/noise density, or larger Cs. Do not let topology selection be judged on 20 mV without the PGA in the loop. |
| Flicker fnoicor=1, chopped | Unchopped shares [M029]: input 49.5%, fold 35%, mirror 11.5%. Chopping moves flicker out of band but sampled aliasing (CHOPPED_NOISE_BLOCKED), chop ripple, and injection D remain. WL bought purely for unchopped flicker (fold L=8, p-casc L=4) is the shrink reservoir — **only** against chopped-noise evidence, per 029 warning. |
| Offset σ ≤0.70 mV or trim | Input WL=280/device. Pelgrom σ ∝ 1/√WL: shrinking any contributor's WL ×4 doubles its σ. Trim range (568 µV D-span [M]) is a D-trim, not a Vos-trim — freeze separately whether Vos trim range covers shrunk-σ at 3σ+. |
| Power ~0.5 mW/OTA | = ~152 µA at 3.3 V / 167 µA at 3.0 V total incl. bias share. Present 283–287 µA [M] must roughly halve: branch-current budget is a topology constraint (class-A output branch current is the floor in FC/current-mirror; two-stage stage-2 current is independently sizable). |
| −40…105 °C, VDD 3.0 ss / 3.3 tt [M] | Headroom stack must close at **3.0 V ss105**, where FC already loses saturation (na=0.99, nd1a=0.45 V; gain 117.9→93.0 dB [M033]). |
| Input CM | SC integrator CM ≈1.65 V [task]. Shunt sensing near ground would forbid NMOS input and favour PMOS input (works to near VSS, fails near VDD). **Freeze actual CM range per integrator + PGA before topology sign-off** — this single number kills/keeps telescopic and NMOS-input. |
| Output swing/step | Not yet frozen as a number [U]. FC usable swing [E] ≈0.45–2.5 V at 3.0 V (asymmetric, +0.85/−1.2 around 1.65); two-stage ≈0.25–2.75 V. Freeze peak step per phase incl. chop transient. |
| Cl=3 pF incl. 2 pF comp | Comp-cap area ~1,000 µm² [E] is ~11% of the 9.1k budget. Topologies needing no/ smaller comp cap (current-mirror: Cl itself compensates; two-stage: Cc 0.5–1 pF [E] ≈250–500 µm²) start with a structural saving. Cap density/type (MIM vs MOS) still [U] — ledger showed MIM-Cl alone flips Option C sign. |

## 3. Topology analysis

Gate estimates use unit finger W=10 µm, L∈{1,2,4,8} [P]; floorplan ≈ gate
×3.5–4.6 [E, from 029 cell ×3.12 and 035 E ×4.59; smaller-L devices pitch
tighter]. All area numbers [E] unless [M].

### 3.1 Folded cascode, full (clean029 baseline)
- Headroom: 4-device output stack (p-mirror, p-casc, n-casc, fold) +
  tail/input branch. At 3.0 V ss105 saturation already marginal [M033].
- CM: PMOS input, 1.65 V fine, near-ground fine, near-VDD no.
- Gain ceiling 93–120 dB [M] — far above spec. Noise: input+fold flicker
  dominate; cascode flicker self-suppressed, so p-casc WL=960/device is
  mostly Vov/mismatch insurance, not noise. PSRR/CMRR best-in-class here.
- Slew class-A, set by output branch current. Comp cap 2 pF [M].
- Gate 4,960 [M], floorplan 22,781 [M035] +1,000 comp. **2.6× over budget.**
- Measured shrink falsifications (do not repeat naive scaling): p-mirror
  half (24→12f, 6→3f) → PM 10–12° FAIL; fold 11→6f → gain collapse 26.7 dB;
  input m9 → ss105 gain 78 dB [all M033]. The bias/headroom operating point,
  not ratios, breaks first.

### 3.2 Folded cascode, shrunk + re-biased [P]
- Keep input 14f×10/2 (noise/offset), tail 8f; fold 11f×10/8→6f×10/4
  (WL 880→240), n-casc 4f×10/4→4f×10/2, p-casc 24f×10/4→8f×10/2 with
  mirror ratio re-set (ref 2f), branch currents re-budgeted to ≤160 µA.
- Gate [E]: 560+160+480+160+80+320 ≈ **1,760**; floorplan [E] 7.5–9.5k
  + comp 0.5–1k. Fits budget on paper.
- Costs: fold flicker PSD ×3.7 (chopped — evidence required), fold/mirror
  σ ×~1.9 (trim range must grow), gain −10…−20 dB [E] (still ≥75 dB target),
  nd2c pole improves (smaller Cgs) but PM still parasitic-owned, ss105
  headroom unchanged-or-worse (higher Vov in shrunk devices).
- Risk: §3.1 falsifications say this is a redesign, not a scaling. Preserves
  known D/chop behaviour family — the conservative fallback.

### 3.3 Two-stage Miller, PMOS input [P] — recommended primary
- Stage 1: PMOS pair 14f×10/2 + tail 8f + NMOS mirror load 4f×10/4 ×2
  (L=4 for flicker/mismatch; NMOS flicker is the price). Stage 2: PMOS CS
  driver ~12f×10/1–2 + NMOS current-source load 8f×10/2. Cc 0.5–1 pF +
  nulling resistor [E].
- Headroom: 2-device stacks only. Output swing [E] 0.25–2.75 V at 3.0 V —
  best ss105 margin of all candidates. Input CM: PMOS, near-ground OK,
  1.65 V comfortable.
- Gain [E]: stage1 40–50 dB × stage2 30–40 dB = **70–90 dB**; ss105 with
  L=2 output devices is the corner to prove ≥70 (pref) / ≥60 (min).
- Noise/flicker: input pair unchanged (49.5% share kept); NMOS mirror load
  replaces fold+mirror shares — its WL=160/device [P] must be sized so
  (gm_m/gm_in)²·KF_n/(WL) ≤ input contribution; if KF_n forces WL×2, gate
  +320, still fits. Stage-2 noise/offset divided by stage-1 gain.
- Offset: mirror-load mismatch dominates; same trim mechanism applies.
- PSRR/CMRR: **weakest of the serious candidates** — stage-2 supply
  feedthrough, Cc PSRR path at chop frequency. Must be measured at fchop,
  not DC. CMRR set by tail ro + mirror matching [E] 60–80 dB.
- Slew: stage-2 current into 3 pF; 120 µA → 40 V/µs [E], asymmetric
  (driver vs load) — size load for the slow direction. Settling doublet
  (pole-zero) is the D-risk; nulling resistor / Cc choice owns it.
- PM set by Cc and stage-2 gm — schematic-owned, robust to nd parasitics
  (no cascode node). UGB deliberately 4–6 MHz [E]: less noise folding.
- Power [E]: tail 80 + stage2 100 + bias share 20 ≈ 200 µA = 0.66 mW;
  trimming stage-2 to 70 µA (SR 23 V/µs) → ~0.56 mW. Closest to target
  without starving the input pair.
- Gate [E] ≈560+160+320+240+160+bias/refs ~300 ≈ **1,740**; floorplan
  [E] **7–9.5k incl. Cc**. Layout: one matched pair + one matched mirror,
  no 48-finger array; smallest matching-cluster cost.
- Risks: PSRR@fchop, mirror flicker, chop ripple feedthrough via Cc,
  gain ss105, doublet tail in D. All schematic-falsifiable (§7).

### 3.4 Telescopic cascode (PMOS input)
- Saves fold devices (gate [E] ~1,900–2,600 with shrunk p-casc, floorplan
  8–11k) and is power-efficient (input current = output current).
- **Killer: 5-device stack** (tail+input+n-casc+p-casc+p-mirror) at 3.0 V
  ss105: swing [E] ≲1.75 V total, output CM tied near input CM; 1.65 V CM
  with ±0.8 V swing does not close with Vov 0.2–0.3/device ss. Input CM
  range narrow and high-side-limited for PMOS telescopic.
- Verdict: reject unless frozen CM/swing (§6) prove ≤±0.5 V swing — unlikely
  for an SC integrator output. Do not spend sim budget before that freeze.

### 3.5 Current-mirror (symmetrical) OTA
- PMOS input, NMOS mirror ratio B, PMOS output mirror; no cascode, no comp
  cap (Cl compensates, PM robust), slew B·Itail/Cl enhanced.
- Gain ceiling [E] 50–65 dB at L=2, ~60–70 at L=4 output — **ss105 gain vs
  60 min is the whole question**; no margin for pref 80.
- Noise/flicker: two mirror stages multiply contributors; NMOS+PMOS mirror
  WL must grow for flicker/offset, eating the saving. Gate [E] 2,400–3,400,
  floorplan 10–14k — over reserve budget, marginal at usable.
- Power: Itail(1+B) class-A; B=2–3 for slew → hard to hit 0.5 mW with
  input-pair gm preserved. PSRR moderate, CMRR moderate.
- Verdict: rank 3; only if gain-60 (not 80) is frozen as sufficient **and**
  ss105 sim shows ≥65 dB with L=4 mirrors inside 11k.

### 3.6 Recycling folded cascode
- Gm-boost (1+K) and better noise/power efficiency, but adds mirror pairs:
  gate [E] 5,200–6,000, floorplan 24–28k — **larger than baseline**. Extra
  mirror pole, more offset/flicker contributors, double matching clusters.
- Verdict: reject for an area problem. Revisit only if power becomes the
  binding constraint after area closes.

### 3.7 Gain-boosted folded cascode
- Adds two booster amps to a topology already at 93–120 dB [M] vs 80 pref.
  Gate [E] ≥6,500, floorplan ≥30k, plus booster stability/settling doublet.
- Verdict: reject outright. Gain is the one spec with excess.

### 3.8 NMOS-input folded cascode
- Higher mobility (smaller W for gm) but NMOS flicker KF typically several×
  PMOS [E, PDK value U] → input WL for equal flicker grows, cancelling the
  W saving; fold becomes PMOS (large). Input CM min ≈ Vgs+Vdsat(tail)
  ≈1.1 V [E] — **fails near-ground shunt sensing**, OK only at fixed 1.65 V.
- Gate [E] 4,500–5,500, no area win. Verdict: reject.

## 4. Comparison table [E except baseline M]

| Topology | Gate µm² | Floorplan+comp µm² | Gain ss105 | PM owner | Swing @3.0V | CM near GND | Power vs 0.5mW | Main risk |
|---|---:|---:|---|---|---|---|---|---|
| FC full [M] | 4,960 | 23,781 | 92.6 dB [M] | nd2c parasitic | 0.45–2.5 | yes | 0.85–0.95 mW [M] ✗ | area, power |
| FC shrunk [P] | ~1,760 | 8–10.5k | 75–85 est | nd2c parasitic | 0.45–2.5 | yes | ~0.55–0.7 est | re-bias falsifications, σ×1.9 |
| **Two-stage Miller [P]** | **~1,740** | **7–9.5k** | 70–90 est | **Cc (schematic)** | **0.25–2.75** | yes | **~0.56–0.66 est** | PSRR@fchop, mirror flicker, doublet |
| Telescopic | 1,900–2,600 | 8–11k | 85–100 est | cascode node | ≲±0.85 total | marginal | ~0.5 est | CM/swing stack ✗ |
| Current-mirror | 2,400–3,400 | 10–14k | 50–70 est | Cl | 0.3–2.7 | yes | 0.7+ est | gain ceiling |
| Recycling FC | 5,200–6,000 | 24–28k | 95+ est | mirror+nd poles | 0.45–2.5 | yes | ~0.7 est | area ✗ |
| Gain-boosted FC | ≥6,500 | ≥30k | 110+ est | booster loops | 0.45–2.5 | yes | 1.0+ est | area/power ✗ |
| NMOS-input FC | 4,500–5,500 | 20–25k | 90+ est | nd parasitic | 0.5–2.55 | **no** | ~0.9 est | flicker, CM ✗ |

Budget line: ≤9,102 (C reserve) / ≤11,164 (C usable) per OTA incl. comp.

## 5. Ranked recommendation

1. **Two-stage Miller (PMOS in), Int1 full-spec; Int2 same topology scaled
   down** (smaller input WL/current per relaxed Int2 spec). Only candidate
   meeting area + swing + PM-ownership + near-power simultaneously.
2. **Shrunk/re-biased folded cascode** — fallback if two-stage fails PSRR or
   D-doublet falsifiers; preserves measured chop/D family behaviour.
3. Current-mirror OTA — only under a frozen gain-60 acceptance.
4. Telescopic — only under a frozen small-swing CM proof (not expected).
Rejected: recycling FC, gain-boosted FC, NMOS-input FC (area/CM/flicker).

## 6. Schematic freezes required before any physical work (owner/architecture)

1. VDD min/max (3.0/3.3 assumed [M]) and ss105 Vov budget per stack.
2. Input CM range per block: Int1, Int2, PGA; shunt near-ground yes/no.
3. Output swing + max step per phase, incl. chop transient; β=Cs/(Cs+Cf).
4. Phi timing/window and required τ / UGB (target 4–6 MHz [E], not 11).
5. Gain acceptance: 60 min vs 80 pref — which is contractual for Int1/Int2.
6. Noise referral model: chopped sampled-noise method (close
   CHOPPED_NOISE_BLOCKED), fchop, PGA gain/noise in the 20 mV path.
7. Trim: Vos-trim vs D-trim ranges/resolution vs shrunk-σ; DAC cell area.
8. Branch-current budget summing to ≤~155 µA/OTA incl. bias share, or
   formally relax 0.5 mW. (Present 283–287 µA [M] cannot be carried over.)
9. Cap technology/density (MIM vs MOS) for Cc/comp and Int caps.
10. OTA count freeze: 6 + PGA×?; Int2 spec relaxation quantified.
11. PSRR/CMRR numeric gates at fchop and line harmonics (currently [U] —
    two-stage cannot be accepted/rejected without them).
12. Frame decision C vs C+290 (A is arithmetically dead, §1).

## 7. Falsifiers (one schematic pass, identical conditions, ss105/tt27/ff−40)

Two-stage Miller is rejected / falls back to shrunk FC if any holds:
- Gain ss105 <70 dB (or <60 under frozen gain-60 acceptance).
- PM <35° at Cl=3 pF ±50% with extracted-class parasitics on output node.
- Trimmed D MC screen |mean|+3σ >500 µV, or doublet tail >100 µV at phi end.
- Chopped sampled noise (agreed method) >3.09 µV ss105 baseline, or
  201 mV SNDR <88 dB (3 dB margin over 85).
- PSRR at fchop worse than frozen gate (§6.11), or chop ripple at output
  exceeding D budget share.
- IDD >170 µA/OTA incl. bias share at tt27 (power target +10%).
- NMOS mirror flicker forcing mirror WL growth that pushes floorplan
  estimate >11,164 µm².

Shrunk FC is rejected if: re-biased gain ss105 <75 dB, PM <35° with
nd2c=175 fF parasitic, σ growth pushes required trim range >2× present
568 µV span, or IDD cannot reach ≤170 µA without D/noise failure.

Either winner must then re-prove: D MC trimmed hot+cold, chopped noise,
startup/POR interaction with gen034c bias, and only then floorplan/layout.
No fit claim until drawn cells replace the ×3.5–4.6 floorplan factor [E]
and the non-OTA ledger [U] items (bandgap 75k, comparator, switches) are
drawn — OTA shrink alone closes C on nominal arithmetic, not on silicon.
