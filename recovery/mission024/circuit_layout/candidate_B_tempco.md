# Candidate B — temperature-dependence mechanism ranking + bias/switching change (offline, 0 sims)

Labels [M]/[E]/[P]/[U]. Goal: shrink the systematic span (632 µV nominal,
630 µV paired MC [M]) by ≥194 µV minimum (autonomy016 arithmetic:
span ≤436 µV for |mean|+3σ≤500 at σ≈94), design target span ≤350 µV.
Candidate A centres the span; B shrinks it. They compose.

## B1. Paired node data (autonomy016 results.json, seeds 101–111, ff125 − ff−40)

| Quantity | ff−40 mean | ff125 mean | Hot−cold [M] | Paired-diff σ |
|---|---:|---:|---:|---:|
| D µV | +192.49 | −437.44 | **−629.93** | 7.48 |
| nb_cascn V | 1.3543 | 1.2862 | −0.0682 | 0.0009 |
| fold plateau V | 0.6276 | 0.6878 | +0.0602 | — |
| casc plateau V | 0.6833 | 0.7539 | +0.0706 | — |
| asym (nd1c−nd2c) mV | −11.03 | −9.78 | +1.26 | 0.34 |
| fold excursion V | 1.8282 | 1.4228 | −0.4055 | 0.017 |
| nb pk-pk ripple mV | 18.53 | 15.07 | −3.45 | 0.50 |
| ripple pk mV | 1.0955 | 1.0067* | ≈0 | 0.11 |
| power mW | 0.9774 | 0.9773 | ≈0 | 0.0008 |
| nt range V | 2.531–2.701 | 2.440–2.598 | ≈−0.10 | — |
| g1 range V | 1.592–1.812 | 1.592–1.795 | ≈0 | — |

*ripple dominated by seed-103 pair-asymmetry artefact, both corners [M].
Implied Vgs_mnc = nb − fold: 0.7267 V cold → 0.5984 V hot,
−0.78 mV/K [E from M] — consistent with Vth tempco; nb generator
(Rnb45k+Xdnb+Xsrcnb) only compensates −0.41 mV/K, so fold rises +0.36 mV/K.
Power and ripple do not move with temperature; D tempco −3.82 µV/K is a
bias/switching operating-point effect, not a power/settling-energy effect.

Nominal corner context [M autonomy015 core125]: fold plateau tt27 0.587,
ff125 0.686, ss125 0.354, ss−40 0.319, ff−40 0.626 V; nb tt 1.441,
ff125 1.285, ss125 1.522, ss−40 1.580, ff−40 1.353 V. **ss fold is already
at the 0.30 V starvation edge** — any nb reduction must be ss-guarded.

## B2. Ranked mechanisms

1. **nb_cascn / fold-plateau bias tracking (preferred).** Largest clean
   correlated node movement (nb −68 mV, fold +60 mV, casc +71 mV, paired
   σ tiny ⇒ systematic, not mismatch). Mission015 proved D is strongly
   nb/fold-operating-point sensitive (nb raise + switch resize moved D by
   mV) [M], but no clean dD/dnb slope exists [U]. Fix in B3.
2. **Branch-switch swing/Ron/injection tempco.** Excursion −406 mV hot,
   nd_a min 0.093→0.216 V: fixed 0–1.6 V swing over-drives hot (Vth
   falls). Mission014: D worsens with swing at ss−40 (injection-dominated)
   but improves slightly at ff−40 [M] — swing is a real D lever with
   corner-dependent sign. Fix: temperature-tracked swing generator,
   Vchbr_high 1.60 V at −40 °C → 1.35 V at 125 °C [P bounded 1.30–1.45 V
   hot, slope ≈−1.5 mV/K], shared driver supply. Risk: ss125 Ron rise
   (ss D margin −173 µV nominal, fold 0.354) — swing floor must be
   ss-verified. Ranked below (1) because autonomy014 timing ablation
   showed D insensitive to bridge timing 25–100 ns, weakening
   injection-timing theories, though swing amplitude ≠ timing.
3. **Fold bias current tempco.** Deck Inb_f = 20.73 µA ideal [M];
   real generator tempco [U]. mnf vs input-pair current balance shifts
   with mobility/Vth. Fix: pb_fold_in reference with bounded tempco
   slope ±10%/165 K [P]. No node evidence isolating it — ranked third.
4. **Input TG charge injection tempco.** g1/g2 ranges essentially
   unchanged hot vs cold [M]; input WL×2 was a mean shifter, σ unchanged
   [M autonomy013]. Low rank.
5. **Clamp diode-stack hot leakage.** Fold plateau 0.69 V hot vs 0.63 cold
   across 2× w10/l0.5 stack; subthreshold leakage steals fold current,
   symmetric to first order. Check item, not a design lever [U magnitude].

## B3. Preferred concrete change: CTAT-compensated nb_cascn with ss guard

Keep deck nb network (Xsrcnb + Rnb45k + Xdnb + Cnb); add shared
temperature-compensated sink and per-OTA guard clamp. Also reconnect/
retire the unused bias_x nb stack (nb_dummy) so deck and bias_x agree [P].

| Instance | Type / size [P] | Connections | Notes |
|---|---|---|---|
| Xnb_ctat (shared ×1) | nfet_03v3 w4u l4u m2 | d=nb_cascn, g=pb_ctat, s=vss, b=vss | sink Isink(T): 2.8 µA @−40 °C, 2.0 @27, 0.82 @125; slope −12 nA/K bounded [−8,−16] |
| pb_ctat generator (shared) | bandgap CTAT (Vbe/R) + mirror | in bias strip | current slope from CTAT voltage; absolute accuracy ±20% acceptable [E], slope is the spec |
| Xnb_guard (per OTA) | nfet_03v3 w11.18u l4.47u m1 diode + Rguard | d=g=nb_cascn via guard diode stack to nrep; nrep→Rguard→vss | clamps nb ≥ Vgs_mnc_rep + 0.30 V [P]: replica of Xmnc (¼ width, ¼ current) so ss fold cannot starve; guard inactive at ff |
| Rguard (per OTA) | poly, value [U] | nrep–vss | sized for V(nrep)=0.30 V at replica current; ~60–115 kΩ [E], area in ledger |

Sizing logic [E]: Δnb needed hot vs cold ≈ −60 mV (hold fold plateau
≈0.63 V across temperature at ff). nb node resistance R_eq ≈20–40 kΩ
[Rnb45k ∥ diode/source impedances, U — must be extracted]; ΔIsink
= 60 mV/R_eq ≈1.5–3.0 µA over 165 K ⇒ slope −9…−18 nA/K; nominal
−12 nA/K bounded above. Bounded Δnb target [−30,−70] mV: −30 mV is the
ss-safe partial-compensation fallback if guard clamp interacts.

## B4. Predictions and falsifiers (future bounded sims, none run)

- P1: nominal ff125/ff−40 with nb forced −30/−60 mV at ff125 only
  (ideal source, 2–4 decks): if mechanism (1) dominant,
  dD/dnb ≈ +5…+10 µV/mV (lowering nb hot moves D up toward centre),
  span 630→≤350 µV at Δnb=−60 mV. **Falsifier: |dD/dnb| <3 µV/mV or
  wrong sign ⇒ B3 rejected, promote mechanism (2) swing tracking.**
- P2: ss125/ss−40 nominal with B3 active: fold plateau ≥0.30 V and
  |D| ≤350 µV (guard clamp works). Falsifier: fold <0.30 or D worsens
  >100 µV vs core125 ss nominals ⇒ guard redesign / Δnb limited to −30 mV.
- P3: tt27 nominal D moves ≤±60 µV (compensation centred near 27 °C).
- P4: excursion ≤1.87 V all corners, ripple pk not worse than base +10%.
- Only after P1–P4: paired MC n≥11 ff125/ff−40, gate |mean|+3σ≤500 both.
  With A also active, MC gate is on trimmed D (candidate_A_trim.md A6.4);
  B alone must show span ≤436 µV to be worth its area if A is adopted —
  if A passes alone with margin, B is optional insurance, stated plainly.

## B5. All-six-OTA impact

- Shared: 1× CTAT generator + sink on common nb_cascn trunk (deck nb is
  already a shared node with Cnb 10 pF [M]; real AFE nb distribution
  per-channel vs shared is [U] — if per-channel, sink ×3, still small).
- Per OTA: guard replica + Rguard ×6 (Int1+Int2) or ×3 if Int2 OTA is
  unchopped/static [U architecture — autonomy013 ledger: OTA×6 total,
  chopper delta booked ×3 primary, ×6 sensitivity]. B applies to any OTA
  using nb_cascn cascode bias, chopped or not, but D benefit only
  matters for chopped Int1; guard clamp on Int2 is bias-safety only.
- Power [E]: sink ≤2.8 µA shared + guard replica ~5 µA/OTA worst case
  ⇒ ×6 ≈33 µA ≈0.12 mW total AFE worst case; typical less (guard
  inactive at ff). Must be re-ledgered against AFE power [U budget].
- Coupling: nb trunk ripple already 15–19 mV pk-pk [M]; added sink/guard
  impedance must not raise it — Cnb split per OTA (layout_ledger.md),
  and deck 10 pF vs ledger 2 pF discrepancy resolved before layout.
- Interaction with A: B reduces required trim range/centre offset;
  calibration target D_tgt must be recomputed from B-active nominals.
  Do not calibrate A against pre-B nominals if B is adopted.
