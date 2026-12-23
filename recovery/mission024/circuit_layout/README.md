# Mission024 part B — circuit/layout candidates (offline, 0 sims)

**Verdict: two concrete, falsifiable candidates designed; nothing simulated,
nothing adopted, production NOT approved. Candidate A (per-die post-demod
current trim at nd1c/nd2c) arithmetically closes the MC gate on existing
paired evidence if its actuator is temperature-stable within budget.
Candidate B (temperature-compensated nb_cascn, mechanism-ranked) attacks the
630 µV systematic span itself but its key sensitivity dD/dnb is unmeasured —
it is a ranked hypothesis with a falsifier, not a fix. A+B do not close the
AFE Option-C deficit by themselves; the preferred recovery stack closes it
arithmetically only with cap-dummy-sharing evidence that does not yet exist.
Residual deficits are stated, not hidden.**

Labels: [M] measured/file · [E] estimate · [P] proposal · [U] unknown.
Gate unchanged |D| ≤ 500 µV. No sims run in this task (0), no push.

## 0. Evidence base (inspected, not rerun)

Deck inspected in full: `autonomy016/circuit/decks/pair_core125_s101_ff125.spice`
(one core125 deck; other pair decks differ by seed/corner only [M]):

- `ota_chop`: 27 X-instances + 2 resistors. Core: Xmtail pfet w10/l2 m8;
  Xmp1/Xmp2 pfet w10/l1.8 m13 (input, excluded from core scaling);
  Xmnf1/2 nfet 11.1803/8.8325 m11; Xmnc1/2 nfet 11.1803/4.4721 m4;
  Xmpref/Xmpout pfet 11.1803/2.2361 m6; Xmpc1/2 pfet 11.1803/4.4721 m24
  (core125 = mnf/mnc/mpref/mpout/mpc w,l ×√1.25, area ×1.25 [M autonomy015/016]).
  Gate area ota_chop ≈ 5,935 µm² [E, Σw·l·m from deck].
- Input chop: 8 TG switches w2/l0.5 (Xswi1–4 n/p) swapping inp/inn onto g1/g2.
  Bridge (branch demod): 4 NMOS Xswm1–4 w3/l0.5, gate swing 0–1.6 V,
  cross-connecting merged fold nodes nd1a/nd2a (=nd1b/nd2b via Rnf 0.01 Ω)
  to cascode sources nd1c/nd2c. Clamp: Xcla0/1, Xclb0/1 diode-stack
  nfet w10/l0.5 ×2 per fold node to vss.
- `bias_x` subckt: 8 X-instances, gate ≈2,874 µm² — **but the deck does not
  use its nb_cascn output** (tied to `nb_dummy`). Actual OTA biases are
  top-level: pb_tail_in = diode pfet w10/l2 m1 with 24 µA sink;
  pb_fold_in = diode nfet w11/l7.9 m2 with 20.73 µA source;
  nb_cascn = Xsrcnb pfet (gate pb_tail) + Rnb 45 kΩ + Xdnb diode nfet
  w11/l7.9 m2 + Cnb 10 pF. Any bias redesign must fix this deck-vs-bias_x
  divergence first; ledger Cnb is 2 pF, deck is 10 pF [U discrepancy, autonomy013].
- `ota_static` (11 X) is defined but not instantiated in this deck.
- Timing [M deck PWL]: SC phi1/phi2 period 1.2207 µs (819.2 kHz), vin steps
  ±0.4 V around vcm 1.65 V each phi cycle, Cs=Cd=2 pF, Cf=4 pF, Cl=1 pF;
  input chop period 2.4414 µs (409.6 kHz), edges 30 ns, non-overlap ≈2 ns;
  bridge chbr/chbr_b delayed **+50 ns** vs input chop (off50), edges 2 ns,
  non-overlap ≈5 ns, swing 0–1.6 V. D = pair-mean extraction over settled
  chop pairs (autonomy013–016 protocol).
- Prior results used: mission013 C13 merged-fold; mission014 swing-up
  falsified, shrink point; mission015 +300 ns branch delay + nb raise +
  mpc m24 first all-corner D PASS, excursion 3.49 V; mission016 off50+clamp
  excursion ≤1.87 V; autonomy013 switch/core-WL×4 σ falsified, input WL×2
  mean-shifter corner-hostile; autonomy014 core2x ff−40 σ 139.6→97.6 µV,
  timing σ falsified, trim sizing §2; autonomy015 core2x corner transfer
  FAIL ff125, core125 nominal all-corner PASS, in7 counter-shift falsified
  at ss; autonomy016 core125 paired MC FAIL ff125, AFE ledger headline
  428.967k µm², Option C usable −8.217k FAIL.

Key numbers [M autonomy015/016]: core125 nominal D tt27 −301.24,
ff125 −424.40, ss125 −172.78, ss−40 −73.71, ff−40 +207.78 µV (span 632 µV,
centre −108 µV). Paired MC n=11: ff125 mean −437.44 σ92.45
|mean|+3σ=714.79 FAIL; ff−40 mean +192.49 σ96.48, 481.93 thin PASS;
per-seed ff125−ff−40 = −629.93 ± 7.48 µV, correlation 0.998. **The per-die
(mismatch) component is temperature-stable to ±7.5 µV (1σ of paired diff);
the 630 µV span is systematic.** That single fact is what makes Candidate A
work and what Candidate B must shrink.

## 1. Candidate A — per-die trim (summary; detail in candidate_A_trim.md)

Differential current-steering DAC sinking from cascode-source nodes
**nd1c/nd2c — downstream of the bridge demodulator**, so the trim is DC in
the demodulated domain and is not chopped away (injection at nd1a/nd2a or
g1/g2 would be). 31 unit NMOS sinks, sign+5-bit magnitude, unit 16 nA
nominal [P, bounded 12–20 nA pending gm extraction], LSB_D ≈20 µV at
gm_in≈0.8 mS [E, bounded 16–27 µV for gm 0.6–1.0 mS], range ±620 µV
nominal. One-time foreground calibration at ~27 °C to a **non-zero target
D = −193 µV** (centres the systematic span), code stored 6 bits/OTA.
Predicted residual: systematic ±316 µV + quantisation ±10 + measurement
±15 + actuator temp drift ≤±30 (budget) ⇒ worst-case |D| ≲371 µV [E] —
passes with ~129 µV margin **iff** actuator drift and hot leakage meet
budget. Falsifiers specified; none run.

## 2. Candidate B — temperature-dependence (summary; candidate_B_tempco.md)

Ranked mechanisms from paired node data (hot−cold, same seeds [M]):
(1) nb_cascn/fold-plateau bias tracking — nb −68 mV, fold +60 mV,
casc +71 mV, implied Vgs_mnc −128 mV/165 K; preferred fix = shared
CTAT-compensated nb generator with ss fold guard clamp, Δnb(125 °C)≈−60 mV
vs −40 °C [P bounded −30…−70 mV]. (2) branch-switch swing/Ron/injection
tempco — excursion −406 mV hot; fix = temperature-tracked 1.6 V swing.
(3) fold bias current tempco. (4) input TG injection (g1/g2 ranges barely
move — low rank). (5) clamp hot leakage. Prediction: B(1) shrinks span
630→≤350 µV [P] **iff** |dD/dnb| ≳5 µV/mV; falsifier is a nominal
nb-forcing sweep at ff125/ff−40/ss125 before any MC. All-six-OTA impact:
one shared generator + per-OTA guard clamp; Int2 chopping status [U]
decides ×3 vs ×6 cost.

## 3. Layout / area (summary; layout_ledger.md)

Headline 428.967k µm² vs Option C usable 420.750k ⇒ **−8.217k FAIL**
(reserve-90% −20.592k) [M autonomy014/016]. A (×3 Int1 OTAs) + B shared
adds ≈+2.05k [E] ⇒ residual deficit **−10.267k** with no recovery credit;
A×6+B ⇒ −11.917k. Preferred recovery stack (cap-dummy sharing O2 low end
12.7k [E, unproven]) ⇒ +2.433k usable arithmetic margin, reserve-90%
still −9.942k FAIL. **No fit claim.** Versus the core125 path
(+12.858k ×3 / +25.716k ×6 layout+routing [M autonomy016 scenarios]),
A+B is ~10.8k/22.0k cheaper — that is an avoided-cost comparison, not a
headline saving, and is labelled as such.

## 4. Files

- `candidate_A_trim.md` — connection table, dimensions, bounded params,
  sign/gain/resolution, loading, storage, test, noise/ripple.
- `candidate_B_tempco.md` — ranked mechanisms, paired node table,
  preferred circuit, predictions, falsifiers, all-six impact.
- `layout_ledger.md` — dimensioned placement, before/after ledger,
  residual deficit cases.
- `candidates.json` — machine-readable params/connection tables.
