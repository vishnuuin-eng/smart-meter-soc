# Mission093-A — BG: bg092_cand adoption, startup tran MC, trim MC W8.5/W9, spc2, brownout

2026-12-26, GF180MCU 3.3 V smart meter AFE, **schematic only, layout
gated, no push, production HOLD/frozen, ≤105 °C, POR42 NOT executed**
(owner-reserved). Labels: [M] measured ngspice-42 deck here, [E]
arithmetic/model on [M], [B] behavioral element, [U] unqualified.
Gate context (091/092): trim max|err| ≤1.824 mV, box ≤25 ppm/K over
−40/27/85/105 °C; raw nb overshoot ≤50 mV goal.
**Failures retired: 1 schematic-level (raw nb overshoot now mismatch-MC
bounded, 48/48 decks ≤34.7 mV) + 1 candidate-level (transistor brownout
comparator replaces behavioral vdd>3.0, system AND+dwell still owed).
New open item: seed312 tran alternate-vref state (1/48 decks).
BG NOT closed / NOT_QUALIFIED overall.**

## Adoption

`src/bg092_cand.spice` is a verbatim copy of
`mission092_headroom_startup/src/bg092_cand.spice`
(md5 1805120bcc52c6aff24a9054a9d6194e, checked at copy time):
3 MΩ ppoly series throttle in pg seed path + arm seeds 125u/1u
(375 kΩ) + 1 pF MIM on nb. 092 nominal: raw nb max +31.2 mV over
13/13 start decks. Also copied verbatim: `bg091_dac.spice`
(standw param: 4.5u = W9, 4.25u = W8.5), `bg090_ptat_dac.spice`,
`por091.spice` (not re-run here). New: `src/brownout093.spice`,
`src/bg093_spc.spice` (bg092_cand + spcw/sprefw params, defaults
identical, diff in §3). Bcurv curvature source remains [B] in decks,
as 090–092. Deck loads = 092 (47 pF + 100 MΩ on vref, diode loads).

## Research basis (quick web check, 2026-12-26)

- Gupta & Rincón-Mora, "Predicting and designing for the impact of
  process variations and mismatch on the trim range and yield of
  bandgap references", ISQED 2005, DOI 10.1109/ISQED.2005.99:
  current-mirror mismatch, then VBE spread, package shift and
  resistor mismatch dominate BG random error; trim range/bits must
  be sized from the error distribution, not nominal offset. Matches
  092-C here (outside-chopper = mirror/resistor/PNP/DAC σ 8.58 mV =
  90.5% of variance). Note resistor mismatch is ~absent in this PDK
  model (092-B), so measured σ is a lower bound vs that taxonomy [U].
- Pelgrom, Duinmaijer & Welbers, "Matching properties of MOS
  transistors", JSSC 1989, DOI 10.1109/JSSC.1989.572629: mismatch
  σ ∝ 1/√(WL); halving σ needs 4× area — why trim, not area/DEM, is
  the right absorber for static offset at σ≈8.6 mV (092-C decision).
- Pandey POR, DOI 10.1049/el.2014.4203 (091 basis, unchanged):
  supply-proportional seed currents, ~30 mV hysteresis, masking.
  Brownout comparator here keeps the supply-proportional tail +
  resistor-degenerated hysteresis pattern, scaled to ~120 mV at vdd.
- Startup verification practice (US 9,342,089, "Verification of
  bandgap reference startup"): degenerate zero-current state must be
  escaped across ramp rates/corners and the startup must then
  disconnect; verification spans steep and slow ramps. Hence tran MC
  at r1/r50 µs cold corners + st-episode (re-trigger) counting, not
  OP-only startup claims.
- Brownout/POR practice (Silabs AN0018 supply monitoring;
  MCP111-class detectors): comparator + bandgap defines rising/
  falling trips, hysteresis ~1–6% of trip (≈30–180 mV at 3 V) to
  prevent chatter on slow/noisy rails, trip accuracy budget sums
  reference + divider + comparator offset + temperature. Our
  measured hyst 102–155 mV and MC σ_trip 5–7 mV sit in that class
  [M]; dwell/reset-width timing remains digital/FSM, owed.

## 1. Startup tran MC [M, scripts/run093_tran_mc.py]

Mismatch-only (`sw_stat_global=0`), fresh seeds 301–316 (091/092 used
101–132, 090 global 201–220), ff−40/ss−40 r50 n=16 each (worst
nominal ramp) + r1 n=8 each, max step 0.5 µs, +150 µs settle,
solver method=gear reltol0.003/trtol2 (trap decks ~55 s CPU each
under shared quota vs gear ~7 s; looser LTE gear gave nb+ 35.0 vs
32.6 mV on test seed, rejected). Nominal gear replication ff−40
r50: nb+ 31.6 mV vs 092 trap fine-step 31.2 mV (+0.4 mV gear bias),
vref final 1.21274 V exact, settle 72 µs [M]. nb peak referenced to
each seed's own tran-final nb. σ CI95 = χ² interval. tt27/ss105
tran MC not run (CPU-bound; cold corners are startup-worst) [U].

| condition | n | started | nb+ mean/σ mV [σ CI95] | nb+ range | >50 mV | vref σ mV [CI] | settle max µs | st episodes |
|---|---|---|---|---|---|---|---|---|
| ff−40 r50 | 16 | 16/16 | 31.0/2.3 [1.7,3.5] | 26.6–34.7 | 0 | 11.5 [8.5,17.8]* | 200* | 1 all |
| ss−40 r50 | 16 | 16/16 | 3.8/0.6 [0.4,0.9] | 2.7–4.9 | 0 | 8.6 [6.4,13.4] | 133 | 2 all (chatter) |
| ff−40 r1 | 8 | 8/8 | 0.0/0.0 | 0.0 | 0 | 9.6 [6.3,19.5] | 57 | 1 all |
| ss−40 r1 | 8 | 8/8 | 4.1/0.4 [0.3,0.9] | 3.6–4.9 | 0 | 10.3 [6.8,20.9] | 99 | 2 all (chatter) |

48/48 mismatch decks start; raw nb ≤50 mV goal holds under mismatch
at cold corners, worst seed ff−40 r50 s312 nb+ 34.7 mV (trap rerun
33.3 mV), margin to gate ≥15 mV ≈ 6.5σ of nb+ distribution [E].
Idd peak ≤501 µA, st final ≤0.083 V (seed fully off) [M].
*Seed312 ff−40 r50 anomaly: tran vref final 1.1775 V oscillating
±3 mV in both gear and trap, while OP (nodeset) same seed/corner
gives 1.2110 V and pg/nb/st are normal — a tran-reached alternate
state (DAC servo latch suspected [U]), inflating ff r50 vref σ and
censoring settle at 200 µs. Excluding s312, ff r50 vref σ = 8.3 mV CI [6.1,13.1], n=15.
Long-deck (1 ms) recovery check was killed under CPU quota, unproven [U]. This is a retained open item:
startup reaches a wrong-vref state on 1/48 decks even though nb and
started flags pass; por091 Δ=vref−nt1 would likely still assert
(1.178−0.819=0.359 V > trip Δ~0.30 V ff−40 [E]) so containment may
not catch it — root-cause owed before adoption freeze.
ss−40 detector chatter (2 st episodes) occurs on every ss seed,
self-retrying, nb/vref unaffected in-deck; BG-core detector
hysteresis still owed [U].

## 2. Trim range + W8.5 vs W9 larger-n/global trim MC [M, scripts/run093_trim_mc.py]

Mismatch tt/ss/ff n=16 seeds301–316, global+mismatch tt n=16
seeds401–416 (tt lib, global not double-counted, as 090), paired
W9/W8.5 same seeds. Lean execution (scripts/run093_trim_lean.py;
full procedure retained in run093_trim_mc.py): gains nominal per
corner (gc −0.289 mV/code, gp85 −0.692 mV/code, corner-stable [M])
shared all seeds/variants; phase1 untrim27/85 all sets; gate verify
−40/27/85/105 °C + one Newton iteration only mis_tt both variants —
ss/ff/glob gate verify owed [U], 091 bounded 18/18 is prior basis.

Nominal correction range [M]: W9 +38.5/−35.7 mV, W8.5 +38.4/−35.6 mV
(tt/ss/ff within 0.15 mV), LSB 0.291 mV. Vs σ_outside 8.58 mV
(3σ=25.7 mV, 092-C): headroom 1.50× up / 1.39× down at centre; vs
σ CI-high 11.4 mV (3σ=34.2 mV) down-headroom margin is only
~1.5 mV before corner-mean shift — trim range is adequate at point
estimate, thin at CI-high σ [E]. Measured untrim σ below is total
unchopped (chop dropped 092-C), what trim must actually cover.

| set | n | untrim27 mean/σ mV [σ CI95] | const code mean [range] | PTAT mean [range] | Gauss sat tail const [E] | gate verify |
|---|---|---|---|---|---|---|
| W9 mis_tt | 16 | −3.05/9.48 [7.0,14.7] | 118 [50,182] | 32 [25,39] | 0.12% | **16/16**, maxerr 0.76 mV, box 2.72 ppm/K |
| W9 mis_ss | 16 | +2.59/9.74 [7.2,15.1] | 111 [40,173] | 45 [38,52] | 0.22% | not verified [U] |
| W9 mis_ff | 16 | −5.77/9.14 [6.8,14.2] | 122 [55,181] | 25 [19,32] | 0.06% | not verified [U] |
| W9 glob_tt | 16 | −1.58/12.19 [9.0,18.9] | 120 [33,181] | 34 [26,40] | **0.94%** | not verified [U] |
| W8.5 mis_tt | 16 | −4.60/9.48 | 112 [44,176] | 32 [26,39] | 0.17% | **16/16**, maxerr 0.50 mV, box 3.45 |
| W8.5 mis_ss | 16 | +1.03/9.74 | 106 [35,168] | 45 [39,52] | 0.33% | not verified [U] |
| W8.5 mis_ff | 16 | −7.31/9.14 | 117 [50,175] | 25 [19,32] | 0.08% | not verified [U] |
| W8.5 glob_tt | 16 | −3.11/12.18 | 114 [28,175] | 34 [26,40] | **1.11%** | not verified [U] |

No saturation in any of 128 seed-variants; PTAT saturation tail
negligible (<1e-7 [E]). Paired W8.5−W9: Δuntrim −1.54±0.03 mV,
Δconst −5.5…−5.8 codes, exactly as 092-B predicted [M] — but the
direction is wrong on larger-n means: const means already sit at
106–122 (<128 centre), so W8.5 worsens Gaussian saturation tail in
every set (glob 0.94%→1.11%). 092-B optimum rested on nominal
offsets + 091 n=6 means (+2.43 mV tt); n=16 means are ~1.7 mV below
nominal in every mismatch corner (systematic MC-vs-nominal shift
[M], mechanism [U]). **Decision: keep W9, reject W8.5.** Recentring
the other way (standw ~5.0u/W10, +~3 mV [E]) would centre const
means near 128, but mean SEM at n=16 is 2.4–3.0 mV — do not resize
on this n; larger-n mean pinning owed before any standw change.
Global σ 12.2 mV gives const-code σ 49 codes and ~1% Gaussian
saturation tail [E, σ CI wide] — trim range, not LSB, is the yield
limiter under global variation; widening range (or accepting ~1%
trim fallout) is an owner-level PPA/yield decision, not taken here.
Untrim σ mis 9.1–9.7 mV confirms 092-C (outside 8.58 ⊕ amp 2.77
⇒ 9.0 mV [E]); 091 n=6 σ≈5.7 mV was indeed a small-sample artefact.

## 3. spc2 margin check [M, scripts/run093_spc2.py]

092: servo output cascode spc2 margin 44–102 mV nominal, tightest
device. Here nominal corners × VDD 3.0/3.3/3.6, mismatch MC
tt27/ss−40/ff−40 n=16 seeds301–316, variants spcw/sprefw/diodw
(src/bg093_spc.spice = bg092_cand + spcw/sprefw params, defaults
identical). OP only — servo loop stability/AC not measured [U].

- Nominal margin is VDD-independent (pg/sno track): ss−40 44 mV,
  tt−40 45, ff−40 48, tt27 68, ss105 93, tt105 96, ff105 102 mV at
  3.0/3.3/3.6 V alike [M]. spc2 Vov is negative (−17…−52 mV):
  W160-total cascode at 1.93 µA runs subthreshold; margin vs Vdsat
  is the meaningful number, output impedance is high but loop
  behaviour at that bias is unmeasured [U].
- Mismatch MC: margin mean/σ/min = tt27 67/3/63, ss−40 43/3/39,
  ff−40 47/3/44 mV, σ CI95 [2,4] mV; 0/48 below 25 mV [M]. Margin
  is systematically small but mismatch-robust (~13σ to triode at
  ss−40 [E]); risk is loop/PSRR behaviour, not random triode entry.
- Variants: sprefw 10→20u (wider sno bias pair) margin +30…+48 mV
  (ss−40 44→74, ff−40 48→79, tt27 68→106, ss105 93→141) with
  Δvref ≈0.00 mV, ΔIdd ≈0.00 µA [M]; sprefw15 about 60% of that;
  spcw20 only +5…+7 mV; diodw 5/20u no effect. Candidate:
  sprefw=20u (area: two W40→W80 L2 devices, small [E]) pending
  servo AC stability + startup tran spot-check — not adopted here.

## 4. Brownout comparator [M, scripts/run093_brownout.py, src/brownout093.spice]

091 retained failure: BG alive at vdd 1.8 V, por091 does not detect
brownout, vdd>3.0 was [B]. Candidate: ppolyf_u_3k divider
595u/405u (ratio 0.405, 3 MΩ, ~1.1 µA) + PMOS pair gate-only sensing
vref vs vdiv (no divider load on vref) + supply-proportional tail
(900 kΩ) + NMOS mirror load + resistor-degenerated hysteresis sink
+ skewed inverter. Fail-safe: vdd→0 ⇒ bo_valid→0.
Standalone (vref ideal 1.216 V, vdd 0→3.6→0 PWL):
| case | trip_up V | trip_dn V | hyst mV | Idd@3.3 µA |
|---|---|---|---|---|
| tt27 | 3.027 | 2.903 | 123 | 2.29 |
| ss−40 | 3.031 | 2.891 | 141 | 1.12 |
| ff−40 | 3.025 | 2.922 | 103 | 2.73 |
| ss105 | 3.036 | 2.882 | 155 | 1.96 |
| ff105 | 3.024 | 2.922 | 102 | 3.62 |
Mismatch MC tt27 n=32 seeds301–332: trip_up mean 3.0282 V σ 7.0 mV
CI95 [5.6, 9.3], range 3.0165–3.0366; trip_dn mean 2.9071 V σ 5.0 mV
CI [4.0, 6.6], range 2.9007–2.9132; hyst mean 121 mV σ 4.3 mV;
Idd@3.3 mean 2.21 µA σ 0.13 µA [M]. Corner trip_up spread only
12 mV because divider ratio and vref both track; real vref corner
spread (±5 mV class) adds ~±12 mV at vdd [E], included in integrated
decks below.
Integrated (bg092_cand + brownout093, gear): dips 3.3→2.7 V tt27/
ss−40 and →1.8 V tt27 all deassert bo_valid for the full dip
(valid_frac 0.0), BG stays alive (vref_dip 1.212–1.219 V), st does
not re-trigger (≤0.047 V), revalidates on recovery; dip to 2.95 V
stays valid (above trip_dn 2.90 V, hysteresis working) [M].
ff−40 dip2.7 unmasked deck TIMEOUT (solver, preserved); masked-
variant gear retry deasserts correctly, revalid at vdd 3.055 V [M].
Early-assert hazard [M]: bo_valid asserts at vdd 0.69–0.89 V before
vref rises (vdiv>vref≈0); on slow ramp r1000 it deasserts at
vdd 1.82 V as vref rises and reasserts correctly at 3.012 V, but on
fast ramp r50 it never deasserts (vdiv 1.337 V > vref throughout
rise) — bo_valid alone is NOT bias_valid. Masked variant
brownout093m (st-gated pulldown) is insufficient: st only reaches
~0.6–0.7 V during startup, bo still asserts at vref 0.72 V on r50
and toggles on r1000 [M] — rejected as standalone fix. Required
architecture: bias_valid = por091_started AND bo_valid AND dwell
(FSM/RTL owed, POR42 owner-reserved). Standing cost 1.1–3.6 µA
corner-dependent (divider+tail) on top of BG ~121 µA tt27 [M].

## 5. Limits / owed [U]

No layout/PEX (Cnb, poly-R parasitics, divider routing), no supply-
impedance or 3.6 V tran startup MC, detector hysteresis in BG core
still absent (ss−40 chatter 092), chopped variant not ported (chop
dropped for offset 092-C; flicker decision owed elsewhere), resistor
mismatch ~unmodelled so trim σ is a lower bound, package shift
unmodelled, real vref load vs deck 47 pF/100 MΩ, dwell FSM/RTL
gating and POR42 owner-reserved, production HOLD. Nothing pushed.

Files: REPORT.md, MANIFEST.sha256, src/{bg092_cand,bg091_dac,
bg090_ptat_dac,por091,bg093_spc,brownout093,brownout093m}.spice,
scripts/{common093,run093_tran_mc,run093_trim_mc,run093_trim_lean,
run093_spc2,run093_brownout,run093_brownout_mask}.py, decks/, logs/,
raw/, results/{tran_mc093,trim_mc093,spc2_093,brownout093,
brownout_mask093}.json + consoles. Extra diagnostic decks:
opcheck093_ff-40_s{301,304,312}, tr093trap/tr093long s312.
Rerun: cd mission093_bg && python3 scripts/run093_<stage>.py
(deck-hash cached; delete logs/*.deckhash to force). Trim executed
via run093_trim_lean.py; run093_trim_mc.py is the full procedure.
