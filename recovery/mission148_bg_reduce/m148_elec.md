# Mission148 slice B — BG x1/x2/x4 electrical evidence: why x2, what x1 fails by, can enlargement/current/DAC scaling close it?

Scope: GF180MCU 3.3 V, gates ≤105 °C, cold −40 °C. [M]=measured ngspice/layout,
[E]=estimate/arithmetic from [M] inputs, [U]=unmeasured. No push. Production HOLD,
0 fully qualified throughout. Paths relative to
`~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/`.

## 1. The gate that decides xN (Mission103 freeze)

- SNDR20 ≥85 dB at 20 mVpk/50 Hz in 500 Hz, BG multiplicative noise **included**;
  prior 86.69 dB excluded BG, including it was 78.1 dB [E]. Total input-noise
  budget 0.795 µVrms; with PGA fold 0.5076 µV + other 0.413 µV, **BG total
  (core eff. RSS buffer eff. RSS folding bound) ≤38.9 µVrms** 0.1–500 Hz,
  fnoicor=1, for exactly 85 dB. Design target ≤34.2, hard ceiling ≤68.4 µV.
  Energy gate (≤0.01 %/1 s, factor-2 V&I) passes at every xN (0.002–0.006 %)
  and is **not binding**. (`mission103_flicker_freeze/REPORT.md` §1)
- Check [E, this slice]: SNDR = 20log10(14142 µV / sqrt((14142·BGµV/1.216e6)²
  +0.5076²+0.413²)). BG 38.9→85.00 dB, 27.2→85.78, 20.6→86.15 — reproduces
  Mission109 x2/x4 numbers, so inversions below are on the same formula.
  Worst-case buffer hi 8.82 µV + folding bound 3.22 µV (tt27) ⇒ core-eff. ceilings:
  **≤37.7 µV for 85.0 dB, ≤33.3 for 85.3 dB, ≤26.9 to match x2's ~85.7 dB,
  ≤18.3 to match x4's 86.15 dB** [E].

## 2. Evidence timeline: x1/x2/x4 flicker + SNDR20

Static = frozen-phase 0.1–500 Hz fnoicor=1 [M]; eff. = after DEM/servo-chop/
SC-notch retention (Mission106 measured retention: DEM mirror var. factor
<4e-4, servo chop retains 1/9 var. through 3-sample notch) [M inputs + E buffer/
folding]. SNDR worst-case = buffer hi + folding bound unless stated.

| stack | x1 static tt/ss µV [M] | x1 eff. core tt/ss µV | SNDR20 worst tt/ss dB [E] | verdict |
|---|---|---|---|---|
| sin15+mir15+chop, pre-DAC-fix (103–106) | 104.0 / 110.3 | 70.4 / 66.3 (106) | x1 82.1–82.7 (104 range); x2 83.8–84.2; x4 85.17/85.31 (106) | x1 FAIL by ~2.3–2.9 dB, x2 FAIL ~0.8–1.2 dB, only x4 passes, thin |
| + DAC att+stand WL3 (109) | 84.8 / 93.9 | 36.4 / 32.4 | **x1 85.06/85.32; x2 85.76/85.91; x4 86.15/86.23** | all nominally pass; x1 margin +0.06 dB tt = too thin to freeze (109 §5, verbatim) |
| sin14mir15 fix + real curvature (110/111, current) | 87.9 / 97.2 (111) | ~37 tt [E, §4] | x2 ~85.7 [E111]; x1 ~84.9–85.05 [E136 + this slice] | x1 straddles/fails worst-case; x2 chosen, x4 fallback (110 §4) |
| post-layout x2 (139/140, lumped-cap PEX) | x2 static 64.2/70.6 incl. buffer [M139]; x1 core 84.8/93.9 sch=PEX [M139, pre-curvature anchor] | x2 total 27.2/24.5 [E139, uses 109 eff.] | roll-up 85.13–85.57 [E139] | PASS thin, BG binding; PEX caps change noise <0.01 µV [M] |

Averaging itself is ideal: x2 static ratio 0.706, x3 0.577, x4 0.4997
(=1/√N within 0.2 %) [M104/105] — cores are noise-independent, each with own
DAC/PTAT; notch+buffer shared. Buffer co-dominance was retired first
(26.1→6.1–8.8 µV eff. [E104]); after that BG core flicker is the binding term.

DAC decomposition (109 §1, x1 tt27 [M]): DAC group 60.3 µV of 104 total —
att-mirror output sink 51.0 + diode 25.4 + standing source 19.0 + segments
5.1 + pref 2.8; servo amp input only 0.24 µV. Amp chop/enlarge falsified
(no noise change, gp ripple 1.8→7.4 mVpp). Chosen fix: const-DAC att+stand
W&L×3 (standw 10.22 µ), PTAT att W&L×3/stand ×2 (standk 7.46; stand L20×3=60 µ
exceeds model bin — preserved fail), Idd unchanged, +4.1k µm² gate/core [E],
trim range 151.0 mV/LSB 592 µV preserved, temp box improved 22.4→12.4 ppm/K
(pre-curvature nominal). This one lever moved x1 from −2.5 dB to +0.06 dB.

## 3. Why x2 was chosen over x1 — exactly

Decision recorded Mission110 §4 (x2+fix candidate, x4 fallback), on the
109 stack as corrected by the sin14 fix. Reasons, in binding order:

1. **SNDR margin / yield, not nominal pass.** Post-109 x1 passes nominal
   worst-case by only +0.06 dB tt27 (+0.32 ss105); the mandatory sin15→sin14
   fix (ff105 tail-collapse, §5) costs +7.6 % static noise / −0.07 dB at x2
   [M110 + E], and the curvature stack sits at 87.9 vs 84.8 µV static [M111].
   That erases x1's entire margin (§4). x2 keeps +0.69…+0.76 dB, x4 +1.11…+1.15 dB.
   BG-noise MC spread is **unmeasured** [U107]; under the assumed CV=10 %
   scenario SNDR yield ≈82 % x2 vs ≈93 % x4 [E110, includes fold tail];
   x1 at ~0 dB margin would be ~50–65 % on BG noise alone [E, this slice,
   Gaussian CV10 % on core eff. vs 37.7 µV ceiling]. Mission136 restates it:
   x1 SNDR 85.76→~84.9–85.0 dB, "no PVT/MC margin; REJECT: fails/thin at gate,
   x2 was chosen for this" [E136 options table].
2. **PPA vs x4.** x2 halves x4: Idd ~250–257 µA vs 499 µA, drawn area half
   (current x2 713,763 µm² [M136/140]; x1 saving ~279k µm² bbox [E136]).
   x1 would halve again (Idd ~128–135 µA tran incl. buffer [M104/109]) —
   rejected only because of (1), not power/area.
3. **Not trim/startup/ripple.** Those are per-core identical or x1-favourable
   (§5): dynamic trim gate x1 128/128 worst 1.687 mV vs x2 1.714 mV [M112];
   startup all-started at x1/x2/x4 [M110]; ripple similar. Fewer cores also
   = fewer ff105-collapse-exposed cores (110 §4), a point against x4, not x1.

## 4. What x1 fails by, current stack (sin14mir15 + curvature + DAC WL3)

No direct x1 SNDR sim exists on the current stack [U]; bounded three ways [E]:

- Mission136 estimate: **84.9–85.0 dB** (x2 85.76 anchor, BG noise power ×2).
- This slice: eff. core tt ≈36.4×(87.9/84.8)=37.7 µV if eff. scales with static
  (upper bound — sin-group increase is chop-attenuated 1/9 var., so true eff.
  rise is smaller, cf. x2 −0.07 dB for +7.6 % static in 110) ⇒ total worst
  38.9 µV, **SNDR ≈85.00 dB tt27**; ss105 eff. ~33.5 ⇒ ~85.29 dB PASS.
- Either way: **x1 tt27 worst-case is at the gate, failing by 0–0.1 dB
  (BG total ~38.9–39.5 vs 38.9 µV ceiling), with zero margin for noise MC,
  buffer-eff. uncertainty [E], folding bound, layout/PEX, or fnoicor≠1.**
  ss105 passes by ~+0.3 dB. Pre-DAC-fix x1 failed by ~2.5 dB / eff. 70 vs
  37.7 µV ceiling — that failure is retired; the current one is a margin failure.
- Sensitivity retained: fnoicor=0 would cut static noise ~3.3× (x2 64.2→19.5 µV
  tt [M139]) and x1 would pass easily — foundry query unsent, owner gate [U].
  Design must stand at fnoicor=1 until answered.

## 5. Trim / TC / startup / ripple / Idd (x2 current unless stated)

- **Trim target frozen 1.21555 V static** (=1.2164−0.85 mV, centres dynamic
  error) [M112]. Full 128-die MC rerun at frozen target: static **128/128**
  (glob 64/64 max 0.978, ss 32/32 max 1.452, ff 32/32 max 0.819 mV; box max
  9.18 ppm/K; cc 86–139, pc 5–54, 0 saturation); dynamic gate x2 **128/128
  worst 1.714 mV** vs 1.824 mV, mean +0.037 mV, **box max 8.84 ppm/K** vs
  25 ppm/K gate. x1 dynamic also 128/128, worst 1.687 mV. (`mission112_dynshift/REPORT.md`)
- History: chosen 109 stack trim FAIL 0/128 — Bcurv dropped in flicker decks
  (cold err −2.89 mV systematic) + sin15 tail-scaling ff105 collapse 15/32 ff
  seeds [M110]. Fix sin14mir15+Bcurv subset 64/64, ff105 0/32. Real curvature
  circuit (111): R2 = 85 % ppolyf_u + 15 % pplus_u by resistance, R2 scale
  0.9381, standk 6.405/standw 14.705; nominal box ≤3.1 ppm/K; full MC 127/128
  at old target (ss seed618 cold outlier +2.05 mV), 128/128 after target freeze.
  pplus_u matching/voltage-coeff/layout retained [U].
- **Dynamic shift/ripple:** x2 shift +0.262…+0.510 mV mean +0.418 (x1
  +0.236…+0.490 mean +0.393), ripple 78–113 µVpp sch [M112, 24 tran decks].
  Post-layout 139: clock injection ripple 3.30 mVpp, mean +1.42 mV FAIL;
  140 VSS shield+reroute+Cout 2.03 pF: ripple **220–270 µVpp** all 9 PVT,
  mean shift +0.069 mV tt27, dyn. worst ~1.78 vs 1.824 mV PASS [M+E140];
  <200 µVpp target not met (NOTCH-internal bch→vout 1.087 fF residual).
- **Startup:** ff−40 x1/x2/x4 all 20 decks started, nb+ ≤46.6 mV vs 50 mV
  POR42 scale, x2 vout settle-to-1 mV 555 µs (precharge/dwell owed) [M110].
  Post-layout: nb overshoot tt27 48.9 / ss105 43.2 / ff−40 37.3 mV [M140];
  ss−40 63.7 mV exceeds 50 mV scale — flag retained [M139]; ff−40 vout not
  settled by 0.8 ms (slow-start retained) [M139/140]. POR42 owner-reserved.
- **Idd tran tt27:** x1 135.1 µA (core 121.4), x2 256.5–257.5, x4 499.3 µA
  [M104/105/140]; x2 ss105 260, ff105 386 µA [M112/140]; x4 ss105 506,
  ff−40 509 µA, startup peak x4 2.27 mA ff−40 r1 µs [M105/110].
  BG x2 power 0.85 mW tt27; drawn 713,763 µm² [M140].

## 6. Could enlarged devices / current / DAC scaling close the x1 gap?

Scaling laws (first-order, strong-inversion unless noted):
- Averaging N cores: noise /√N, power+area ~×N (measured §2).
- W&L both ×s (W/L, I const): gate area ×s², flicker PSD ∝1/(WL) ⇒ device
  rms /s; total = sqrt(unscaled var + scaled var/s²) — diminishing returns
  set by scaled variance fraction. This is the only enlargement that helps
  mirror/sink **current** flicker: in²=gm²·K/(WLf); W-only ×k at const I
  raises gm²∝k and WL∝k ⇒ in unchanged; L-only ×k cuts in rms /k but Vov
  rises √k (headroom). Input-pair voltage flicker ∝1/√(WL) either way.
- Whole-core current ×k (R/k, W×k to hold Vov): power ×k, MOS area ×k,
  vref flicker+resistor-thermal rms /√k [E] — i.e. **x1 at 2× current =
  x2 noise at x2 power**, saving only the duplicated resistor/DAC/notch set,
  at full redesign (trim LSB/range, PTAT slope, DAC currents, servo stability,
  startup peak, self-heating, resistor matching area must not shrink).
  No PPA win vs x2 except partial area; not simulated [U].
- Branch current alone (att/standing cancellation pair, servo tail): noise
  current into fixed vref impedance rises ~√I (W∝I) or worse (W fixed, gm↑)
  ⇒ **worsens**; servo-amp current/enlarge already falsified [M109, 0.24 µV
  group]. Current is not a free lever anywhere except whole-core scaling.

Remaining eff. variance budget, x1 tt27 [E reconstruction from M106 groups ×
retention, DAC group replaced by M109 post-WL3 subgroups; total ≈37 µV]:
DAC ~20 µV (29 % var), servo load Xspc 19.8 (29 %, tt-only; ss105 6.6),
fold sink eff. 14.5 (15 %), servo input eff. 12.5 (11 %), PTAT ~11 (9 %),
residual thermal floor 8.0 (5 %). DEM mirror ~0 eff. (removed). Hence:

| lever [E unless M] | eff. core tt µV | SNDR worst tt | cost/risk |
|---|---|---|---|
| current x1 | ~37 | ~85.0 | — |
| DAC att+stand WL3→WL4 | ~35.0 (−5 %) | ~85.18 | screen static 87.16→86.20 µV [M109, pre-retune]; gate +~3.6k µm²/core [E]; stand L→80 µ model-bin/headroom, lambda/trim recentre, drawn matching area unknown [U] |
| servo load Xspc W&L×2 | ~32.8 (−11 %) | ~85.35 | gate cap ×4 on cascode bias, headroom same Vov [E]; never screened [U] — biggest single targeted lever at tt, ~0 gain ss105 |
| fold sink W&L×1.5 | ~35.4 (−4 %) | ~85.15 | 103 fold×1.5 static gain was small [M]; cascode headroom [U] |
| DAC WL4 + Xspc×2 + fold×1.5 combined | ~31–33 | ~85.3–85.45 | interactions unmeasured; full requal (below) |
| global W&L×1.414 all dominant MOS | ~26.2 | ~85.7 = x2 | MOS gate area ×2, Idd same; **but** sin/tail scaling already collapsed ff105 at sin15 [M110], wl3 OP-degenerate / wl4 ripple 467 µVpp [M103] — headroom/OP/chop-settling failures are measured, not hypothetical |
| whole-core current ×2 | ~26.2 | ~85.7 = x2 | Idd = x2 (~257 µA), redesign [U] |

Verdict: **yes, targeted enlargement can plausibly close the nominal x1 gap
and buy ~+0.3–0.45 dB margin** (eff. ~31–33 µV) at unchanged Idd (~128 µA,
half of x2) and gate-area delta of order 10k µm² [E] — far below the ~279k µm²
drawn saving from dropping a core [E136], though drawn matching/dummy/guard
area for enlarged devices is unmeasured [U] and will exceed gate area.
**No, it cannot match x2's +0.7 dB margin/yield without ~×1.414 global
scaling or 2× current**, both of which surrender the PPA point or hit the
measured ff105-collapse/OP-degeneracy wall. DAC scaling alone (WL4) buys
only ~+0.18 dB — enough to pass nominal, not enough margin alone; the
servo-load group (never attacked, tt-binding) is the larger lever.

Any x1-enlarged candidate is a new stack requiring full requal before any
claim: group-noise decomposition tt/ss, tran ripple+dynamic shift, trim MC
128 at 1.21555 V (or refreeze), ff105 collapse check 32/32, startup
ff−40/ss−40, PVT, then layout DRC/LVS/PEX + post-layout noise/trim/startup.
None of the enlarged variants above has been simulated [U]; numbers are
scaling-law estimates anchored to M106/M109 groups. Owner spec call remains:
x2 margin/yield at 713,763 µm²/257 µA vs x1-enlarged ~85.3–85.45 dB [E] at
~435k µm² [E136 bbox]/~128 µA with requal risk, x4 fallback unchanged.

## 7. Sources

mission103_flicker_freeze/REPORT.md; mission104_flicker/REPORT.md;
mission105_x4bg/REPORT.md; mission106_dynres/REPORT.md;
mission107_afe_pvtmc/mc/MC_REPORT.md; mission109_dac_flicker/REPORT.md;
mission110_trim_x2x4/REPORT.md; mission111_curv_trim_fold/REPORT.md;
mission112_dynshift/REPORT.md; mission136_bg_shrink/REPORT.md (x1 option);
mission139_postlayout/REPORT.md + bg_ldo/REPORT.md;
mission140_REPORT.md + mission140_bg_shield/REPORT.md.
Summaries mission103–112/139/140_SUMMARY.md agree with reports above.
