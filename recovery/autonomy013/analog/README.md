# AUTONOMY-013 analog — chopper mismatch σ / PGA packet timing / ADC noise budget / OTA robustness

**Verdict: no candidate qualified. Chopper σ reduction by naive WL scaling is
FALSIFIED in the forms tested (paired-seed MC, ff−40): switch×4 and core
W/L-preserving WL×4 both destroy the tuned dynamic cancellation (mean shifts
+513 / −565 µV) and do not reduce σ (286 / 218 µV vs base 140 µV, n=5 paired
seeds); input WL×2 shifts mean −206 µV consistently with σ unchanged
(103 vs 102 µV, n=3 paired) — input-pair mismatch is not the σ source, and
the shift worsens tt/ss−40 nominal (−510/−386 µV, FAIL). PGA packet at
fchop 204.8 kHz: ctop charge/dump settling PASS even at 0.5 µs phases
(ss−40 dump err −0.097 mV) but system drift FAILs as placed
(−2125 µV/µs ss125, +3575 µV/µs ss−40) — dump ending 41 ns before the chop
edge is the prime suspect, unproven, cap spent. ADC 20 mV/85 dB budget
closes only as ESTIMATE with WL×2+fchop204.8k (86.24 dB ss125);
CHOPPED_NOISE_BLOCKED retained. 24/24 ngspice counted, 0 invalid decks
(all rc=0, parse OK; 2 PGA decks are valid sims with FAIL results),
early-stop honoured (no reruns). No push, no spec relaxation, production
NOT approved.**

Labels: TRANSISTOR_SIM = ngspice this task · ESTIMATE = analytic/stationary-PSD
model · PRIOR = mission015/016 evidence reused, not rerun.

## 0. Key enabler: seeded paired MC [TRANSISTOR_SIM]

`.options seed=N` before the design include makes agauss mismatch draws
reproducible: identical deck+seed42 twice → D = +353.81 µV both, bit-identical
extraction (2 decks). This supersedes the mission015/016 protocol note
"draw IDs are not seeds" for future work **provided the seed option is used**;
unseeded draws remain irreproducible. Paired design: same seed across
variants (same device count/order ⇒ same standardised draws, σ scaled by
area) removes draw-to-draw variance from variant comparisons. Caveat:
seeded MC is still MC — σ from n=5 has CI95 ≈ [0.60σ, 2.87σ]; paired
*diffs* are the discriminating statistic, not absolute σ.

## 1. Chopper mismatch σ (ff−40, clamp+off50 base) [TRANSISTOR_SIM]

Base nominal D +275.5 µV [PRIOR 016]; MC016 n=10 mean +310, σ 178,
max 674 µV FAIL [PRIOR]. Qualification arithmetic [ESTIMATE]: |mean|+3σ≤500
needs σ≤63 µV at mean 310 (factor 2.81 reduction ⇒ ×7.9 Pelgrom area if
area-dominated), or σ≤167 µV even if perfectly recentred to 0. Uniform
recentring cannot fix both ff corners (ff−40 +276 vs ff125 −313 µV nominal,
opposite signs) — σ itself, or corner-spread of the systematic, must fall.

Pelgrom screening from PDK mismatch params (par_vth nfet 7.148 / pfet
6.66 mV·µm, σ_Vth=0.7071·par_vth/√(par·(w+0.1)(l−0.15))) [ESTIMATE]:

| device | gate area µm² | σ_Vth mV | pair-diff σ mV |
|---|---:|---:|---:|
| mp1/2 input pfet m13 | 234 | 0.320 | 0.452 |
| mnf1/2 fold nfet m11 | 869 | 0.172 | 0.244 |
| mpc1/2 pfet m24 | 960 | 0.154 | 0.218 |
| mnc1/2 nfet m4 | 160 | 0.405 | 0.573 |
| mpref/out pfet m6 | 120 | 0.445 | 0.629 |
| branch switch nfet w3/l0.5 | 1.5 | 4.852 | 6.862 |
| input TG nfet w2/l0.5 | 1.0 | 5.896 | 8.338 |
| clamp nfet w10/l0.5 | 5.0 | 2.688 | 3.802 |

Static pair offsets (0.2–0.6 mV core) are chopped-cancelled to first order;
residual D σ=178 µV is a *dynamic* cancellation residual (settling/charge
asymmetry between phases), so Pelgrom ranking alone does not predict the
lever — hence paired ablation:

| variant (ff−40 MC) | seeds | D µV per seed | mean | σ | paired diff vs base |
|---|---|---|---:|---:|---|
| base | 101–105 | 204, 394, 244, 413, 77 | +266 | 140 | — |
| swx4: branch w3→12, input TG 2→8 | 101–105 | 992, 886, 843, 900, 277 | +780 | 286 | +787,+492,+599,+487,+200 |
| coreWLx4: mp/mnf/mpc/mnc m×2,L×2 (W/L kept) | 101–105 | −413,−80,−318,−92,−593 | −299 | 218 | −617,−474,−562,−505,−670 |
| inWLx2: input m13→26 | 101–103 | −11, 194, 42 | +75 | 103 | −215,−200,−202 |

Findings:
- **Switch scaling rejected**: mean +780 µV (injection/Ron systematic grows
  with w), σ worse, excursion 1.99–2.02 V (vs 1.83–1.87 base, still ≤2.1
  provisional). Bigger switches are not the σ lever.
- **Core WL×4 rejected as-is**: consistent −565±78 µV paired shift, σ not
  reduced, fold plateau min collapses to 0.466–0.484 V with large asym
  (pre-input fold spread 0.48–0.63 V) — ×4 gate caps break settling within
  the 1.22 µs half-cycle. Area cost also prohibitive (core ≈4.8k µm²→19k
  µm²/OTA before routing, AFE keepout already overflowed [PRIOR]).
- **Input WL×2 = mean shifter, not σ lever**: −206 µV shift, paired-diff
  spread only ±8 µV, σ unchanged. But shift is corner-hostile: nominal
  tt27 −246.5→**−509.7 µV FAIL** (>500), ss−40 −91.1→**−386.2 µV**
  (excursion 1.91/1.39 V, power 0.894/0.806 mW) [TRANSISTOR_SIM, 2 decks].
  A fractional input resize (m13→~17) might recentre ff−40 by ~−100 µV
  while keeping tt inside gate [ESTIMATE, unrun] — still leaves σ≈178 µV
  ⇒ |mean|+3σ≈744 µV FAIL. Recentring alone cannot qualify (016 already
  showed this; confirmed mechanistically here).
- σ source therefore sits in fold/cascode/mirror dynamics or switch
  *timing* interaction, not input pair, not switch area. Next
  discriminating experiment (§5).

Preserved FAILs: MC016 max|D| 674 µV, σ 178>63–70 µV budget; swx4,
coreWLx4, inWLx2-tt as above; rating abs-max UNKNOWN, excursion ≤1.87 V
base [PRIOR] provisional only.

## 2. PGA fchop 204.8 kHz packet timing / demod settling [TRANSISTOR_SIM]

Deck: mission015 MOS packet (Ccomp 20 fF, TG w0.6) + input WL×2, ideal chop
switches (MOS chop FAIL 012 retained), packet once/cycle, swing −3.4 mV
(Q_nom −0.068 fC ≈ Q_req −0.075 fC/cycle ss125 WL×2 [PRIOR 016]),
charge [0.2,0.2+W] µs, dump [0.4+W,0.4+2W] µs, period 4.883 µs.

| deck | W µs | drift µV/µs | ripple mVpp | ctop charge err | ctop dump err | P mW |
|---|---:|---:|---:|---:|---:|---:|
| ss125 | 1.0 | **−2124.7 FAIL** | 94.4 | 0.000 mV | 0.000 mV | 0.435 |
| ss−40 | 0.5 | **+3574.5 FAIL** | 151.2 | 0.000 mV | −0.097 mV | 0.436 |

- **Packet switch settling is NOT the constraint**: even 0.5 µs phases at
  ss−40 settle ctop to ≤0.1 mV (Q err ≤0.002 fC [ESTIMATE]). The 015
  concern "DAC/switch settling in ~1 µs phases unmeasured" is retired
  for the switch itself.
- **System drift FAILs as placed**: |drift| ~10 mV/cycle equivalent,
  sign flips with corner. Prime suspect [ESTIMATE, unproven]: dump ends
  2.40 µs, only 41 ns before chop edge 2.441 µs (015 placement had
  483 ns margin), so packet charge interacts with demod transition;
  extraction-window/ripple aliasing is a secondary suspect. Cap spent
  (24/24) — no rerun, result preserved as FAIL, **packet timing at
  204.8 kHz is NOT qualified**. Demod settling (gain@204k 6.67 vs 8.00
  ss125 [PRIOR 016]) remains inside CHOPPED_NOISE_BLOCKED.
- Next: move packet window early (charge 0.1–0.6, dump 0.8–1.3 µs,
  ≥1.1 µs margin to chop edge) + zero-swing control, ss125/ss−40 (§5).

## 3. ADC 20 mV / 85 dB noise budget (500 Hz band, signal 14142 µVrms)

Cap: total nd ≤0.795 µV; PGA nd ≤0.673 µV after ADC+packet terms.

| term | value µVrms | label | source / note |
|---|---:|---|---|
| PGA thermal+white (fnoicor=0, ss125 base @102.4k) | 0.642 | ESTIMATE (stationary PSD) | 015; includes white+alias, not separable further locally |
| PGA flicker excess fnoicor=1 (ss125 base) | 0.522 = √(0.827²−0.642²) | ESTIMATE | 015/016; validity of fnoicor=1 unconfirmed, foundry query owner-gated unsent |
| PGA total base ss125 @102.4k f1 | 0.827 → SNDR 83.65 dB FAIL | ESTIMATE | 016 n0 |
| PGA total WL×2 ss125 @204.8k f1 | 0.544 → total 0.689, **86.24 dB** | ESTIMATE | 016 n1; conditional on §2 timing + MOS chop |
| PGA total WL×2 tt27 @204.8k f1 | 0.454 → total 0.621, 87.15 dB | ESTIMATE | 016 n9 |
| ADC quant+thermal (3.25/8 referred) | 0.406 | ESTIMATE | 014/015 accounting term, not re-derived here |
| Packet kT/C (Ccomp 20 fF+Cp) | 0.118 | ESTIMATE | 015 |
| Offset / D residual (chopper) | σ 0.178 mV DC-like, not in nd RSS | TRANSISTOR_SIM (MC016) | offset, not noise; energy impact via calibration [PRIOR], must not be RSS-added to nd |
| Clock jitter / chop-edge skew | UNKNOWN | — | 50 ns offset generator ideal PWL; jitter→nd unmeasured |
| Reference (bandgap) noise/drift | UNKNOWN in nd; drift dominates R-EN [PRIOR] | — | bandgap drift + sensor phase dominate energy error, phase cal mandatory |
| Calibration residual (servo quant.) | ≤0.56 µV/µs drift resid | ESTIMATE | 015 servo; not an nd term |
| OTA standalone f1 SNDR (201 mVpk ref) | ~78.5–78.7 dB FAIL vs 85 | PRIOR TRANSISTOR_SIM | F5/REG; 20 mV ceiling 72.77 dB [PRIOR] |

Closure statement: 85 dB at 20 mV closes **only** as stationary-PSD
ESTIMATE with WL×2+fchop204.8k at ss125/tt; ss−40/ff−40 lever-A noise,
cyclostationary chopped noise, MOS-switch injection noise, clock and
reference terms are all unmeasured ⇒ **CHOPPED_NOISE_BLOCKED /
SNDR_NOT_QUALIFIED retained, ADC 20 mV FAIL not retired.**

## 4. OTA / bias robustness summary [PRIOR evidence, no rerun]

- F5 preferred research candidate, production HOLD: SC err 11 µV,
  SNDR 88.11 dB @201 mVpk, PM 31°, 0.512 mW, 4474 µm²; REG cold C05
  PM 28.3°, SNDR ~87.9 dB, 0.494 mW; MC offset σ 0.720>0.70 mV FAIL,
  cold SC max-of-60 1640 µV offset-dominated.
- PM 28–31° is thin: settling qualification is corner/MC-fragile
  (consistent with §1 dynamic-cancellation sensitivity); no PM
  improvement claimed here.
- Bias: bandgap startup overshoot root-caused (CHV26), soft-start
  screen Cpg20pF nb overshoot ~0–0.7 mV preliminary; POR42 execution
  owner-reserved, raw ≤50 mV limit retained FAIL; bias_valid gating
  proposed, not qualified. Regulated replica bias deleted resistor-
  tolerance failure class [PRIOR].
- Flicker fnoicor=1 and 20 mV FAILs retained for all OTA candidates;
  foundry fnoicor/rating confirmation owner-gated, unsent.

## 5. Ledger + next discriminating experiment

24/24 ngspice: 2 seed-test + 15 paired MC (5 seeds×3) + 3 inWLx2 paired
+ 2 inWLx2 nominal corners + 2 PGA packet. 0 invalid, 0 reruns, all rc=0.
Decks/logs/scripts/results.json/ledger.json in this folder.

Next (in order, each bounded):
1. **Chopper σ source ablation, paired seeds 101–105**: scale only
   fold+cascode+mirror (mnf/mpc/mnc/mpref, W/L-preserving ×2 area, not
   ×4) vs only branch-switch *timing* (offset 50→25/100 ns at fixed
   sizes) — discriminates core-dynamics vs timing-interaction σ.
   Add fractional input resize m17 nominal ff−40/tt for recentre map.
   Success criterion pre-registered: paired σ ratio ≤0.6 with
   |mean shift| ≤100 µV, else pivot to per-die D trim (packet-servo
   style) or lower fchop/longer settling — area scaling is falsified.
2. **PGA packet placement**: early window + zero-swing control,
   ss125/ss−40, W=0.5 µs; pass = |drift| ≤20 µV/µs at Q_req swing.
3. Only after 1–2: seeded MC n≥30 ff−40 (+ff125, tightest σ budget)
   on frozen candidate; ss−40/ff−40 lever-A noise decks.
