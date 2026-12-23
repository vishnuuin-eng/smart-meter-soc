# MISSION016 PGA (workstream B) — ss125 fnoicor=1 flicker lever

**Verdict: combined lever WL×2 (input pair m13→26) + fchop
102.4→204.8 kHz PASSes the SNDR20 estimate with margin at ss125
(pga_nd 0.544 µV vs cap 0.673335, 86.24 dB) and tt (0.454 µV,
87.15 dB), power unchanged, drift collapses in ideal-switch tran.
WL×2 alone FAILs ss125 @102.4k (0.706 µV, 84.71 dB); WL×4 alone is
marginal PASS (0.669 µV, 85.04 dB); bias increase HURTS in every
form tested; cascodes are not a noise source; fold devices are
≈25% of PSD² @102.4k. All numbers EST (stationary PSD method) —
CHOPPED_NOISE_BLOCKED / SNDR_NOT_QUALIFIED retained, spec not
relaxed, production NOT approved. ngspice 18/18 counted (2 invalid
DC-broken ablations, §4), no push, no zip.**

Labels [M] measured · [E] estimate · [P] proposal · [U] unknown.
Base: mission014/015 PGA (Cs8p/Cf1p/Csv0.25p, gain 8, chop 102.4 kHz,
ideal chop/reset switches). Method verbatim 014: static OTA (chop
switches→100 Ω), stationary AC/noise, pga_nd =
inoise(fchop)·√(500+ENBW/(8·fchop_kHz)), total adds ADC 0.40625 µV
+ packet kT/C 0.11847 µV [015], SNDR20 vs 20 mVpk, cap pga_nd
≤0.673335 µV for 85 dB. fchop=204.8k rows reuse the same deck's PSD
at 204.8 kHz + scaled alias divisor [E extrapolation of the 014
formula]. Baseline n0 replicates 014 exactly (26.93 nV/√Hz @102.4k,
0.8272 µV, 83.65 dB ss125 fnoicor=1).

**Correction to 015 crude lever sizing:** "WL ×6.6 / fchop 676 kHz"
held white noise (f0) fixed. Measured W-scaling also raises gm
(white + fold referral fall; ENBW rise claws back ~7%), and the
alias term scales with fchop — both levers are far stronger than
the crude model. The crude sizing is superseded; the spec is not.

## 1. Noise lever screen, ss125 fnoicor=1 [M PSD, E SNDR]

| deck | lever | psd@102k nV/√Hz | ENBW kHz | pga_nd@102k µV | SNDR@102k | pga_nd@204k µV | SNDR@204k | P mW |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| n0 | base | 26.93 | 363 | 0.827 | 83.65 FAIL | 0.639 | 85.32 | 0.439 |
| n1 | input WL×2 (m26) | 21.54 | 469 | 0.706 | 84.71 FAIL | **0.544** | **86.24** | 0.439 |
| n2 | input WL×4 (m52) | 19.62 | 542 | 0.669 | 85.04 marg | 0.517 | 86.52 | 0.439 |
| n3 | bias 12→18 µA global | 27.56 | 376 | 0.853 | 83.44 FAIL | 0.643 | 85.28 | 0.656 |
| n4 | bias 12→24 µA global | 34.62 | 281 | 1.006 | 82.25 FAIL | 0.756 | 84.26 FAIL | 0.843 |
| n8 | 1st-stage bias ×2 (tail m16+fold m22) | 28.00 | 360 | 0.858 | 83.39 FAIL | 0.652 | 85.20 | 0.787 |
| n6 | cascodes ×2 (mnc8+mpc24) | 27.02 | 364 | 0.830 | 83.62 FAIL | 0.641 | 85.30 | 0.439 |
| n11 | fold WL×4, W/L kept (m22/L15.8) | 24.23 | 364 | 0.745 | 84.35 FAIL | 0.598 | 85.71 | 0.443 |
| n9 | tt27 WL×2 | 17.49 | 598 | 0.613 | 85.57 | **0.454** | **87.15** | 0.484 |
| n10 | tt27 base | 21.79 | 470 | 0.714 | 84.63 FAIL | 0.529 | 86.39 | 0.483 |

Findings:

- **Chosen lever A = WL×2 + fchop 204.8 kHz:** ss125 margin
  −19.2% under cap (+1.24 dB), tt −32.6% (+2.15 dB). WL×2 alone
  already PASSes tt @102.4k (0.613) but FAILs ss125 by +4.8%;
  fchop doubling alone (base) PASSes ss125 by only −5.1%
  (85.32 dB) — the combination buys real margin for +468 µm²
  input-pair area and zero power.
- **Bias is a dead lever [M]:** global 18/24 µA and DC-balanced
  first-stage ×2 all *raise* pga_nd (fnoicor flicker PSD rises
  with Id faster than gm helps; global scaling also degrades the
  operating point — gain 7.97/7.90, vout −13.6 mV @24 µA). Do not
  spend power here. (Keep gm/bias: WL scaling at fixed bias is
  the right form.)
- **Dominant sources [E from ablation; ngspice raw has no
  per-device noise vars]:** input pair dominant (WL×2 cuts PSD²
  @102k by 36%); fold pair ≈25% of PSD² @102.4k (13.6 nV/√Hz
  equiv., from n0→n11 quartering arithmetic); cascodes ≈0
  (n6 unchanged). Fold WL×4 alone: 0.745 µV, still FAIL @102k.
- **Fallback C if fchop is frozen [E, UNRUN — cap spent]:**
  WL×2 + fold WL×4 @102.4k est. psd 19.4 nV/√Hz, pga_nd
  ≈0.636 µV, 85.35 dB ss125 (fold referral scaled by gm proxy
  BW ratio 1.26). Area +5,682 µm² total. Needs 1 confirmation
  deck before any reliance. WL×4 alone (0.669, margin 0.7%) is
  not recommended as the sole lever.
- ss−40/ff−40 for lever A **not run** (cap): prior f1 @102k
  0.720/0.642 µV [014]; applying the ss125 A-ratio (×0.66) gives
  ≈0.47/0.42 µV [E extrapolation only, unmeasured].

## 2. Drift / Q_req / ripple / power tran [M, ideal chop, vin=vcm]

60 µs, no packet; Q_req/cycle [E] = drift/(102.2·fchop/102.4k) fC.

| deck | corner/lever | drift µV/µs | Q_req fC/cyc | ripple mVpp | P mW | base drift [014] |
|---|---|---:|---:|---:|---:|---:|
| t1 | ss125 WL×2 @102k | −7.85 | −0.077 | 3.05 | 0.438 | +149.9 |
| t2 | ss125 WL×2 @204k (A) | −15.27 | −0.075 | 3.05 | 0.438 | — |
| t3 | tt27 WL×2 @204k (A) | −2.44 | −0.012 | 2.87 | 0.481 | — |
| t6 | tt27 WL×2 @102k | −1.27 | −0.012 | 2.87 | 0.482 | +523.7 |
| t5 | ss125 WL×4 @102k | −6.57 | −0.064 | 3.12 | 0.438 | +149.9 |
| t4 | ss125 base @204k | +317.08 | +1.551 | 3.82 | 0.438 | +149.9 @102k |

- **Cg coupling is favourable, not adverse — in ideal-switch
  decks:** WL×2 collapses drift ~20× (ss125) to ~400× (tt);
  Q_req ≈ −0.08…−0.01 fC/cycle vs 015 DAC range −3.0…+7.0 fC.
  Mechanism [U] (higher gm/settling within chop half-cycle is
  the plausible path; gate mean offset rises slightly: tt
  +2.85→+3.02 mV @102k, +5.98 @204k). **Do not shrink the packet
  DAC on this evidence:** MOS chop switches (FAIL 012, still
  ideal here) inject charge ∝ switch/gate geometry and may
  reverse the trend; ss−40/ff−40/MC drift with WL×2 unmeasured.
  Servo design [015] stands; it would simply land near zero code.
- **fchop 204.8 kHz implications:** drift *rate* ×2.1 (base
  +150→+317 µV/µs) but Q_req/cycle nearly unchanged (+1.47→
  +1.55 fC) — packet DAC range/resolution per cycle unaffected
  if packet stays once/cycle. Ripple unchanged (~3.0 mVpp WL×2).
  Costs/risks [U]: 015 packet phases (charge 0.2–2.2 µs, dump
  2.4–4.4 µs) do not fit the 4.88 µs period — packet timing must
  be re-laid (DAC/switch settling in ~1 µs phases, unmeasured);
  demod settling at gain@204k 6.67 vs 8.00 (ss125 WL×2, BW
  317 kHz) is outside the stationary-PSD estimate; ADC fs/chop
  synchronisation relation [U]; MOS-switch injection rate ×2;
  clock drive ≈×2 (packet clock ~17→34 nW [E015], chop clock
  [U] small). System decision needed: is fchop free to move?
- **Power/area [M/E]:** WL levers cost zero power (0.439 mW
  ss125, 0.484 tt op). Area: input pair 468→936 µm² (WL×2,
  Δ+468) / 1,872 (WL×4, Δ+1,404); fold pair 1,738→6,952 µm²
  (WL×4, Δ+5,214). Lever A Δ = +468 µm² ≈ 0.14% of the 0.33 mm²
  AFE keepout — negligible; fallback C Δ+5,682 µm² ≈ 1.7%.

## 3. Recommendation [P]

Adopt **A (input m26 + fchop 204.8 kHz)** as the flicker-closure
candidate, conditional on (i) system confirmation fchop can move
(ADC sync, packet timing re-layout), (ii) ss−40/ff−40 + MC
confirmation, (iii) MOS chop integration — the estimate remains
CHOPPED_NOISE_BLOCKED until cyclostationary/MOS-switch evidence
exists. If fchop is frozen, run fallback C confirmation
(WL×2+fold WL×4 @102.4k, est. 0.636 µV) before WL×4-alone.
Bias increase: rejected [M]. Foundry fnoicor query (policy C)
remains owner-gated, unsent; if fnoicor=0 is validated, even base
PASSes ss125 (0.642 µV [015]) and lever A becomes margin, not need.

## 4. Ledger / invalid / next

18/18 ngspice counted, all rc=0: noise n0–n11 (12) + tran t1–t6
(6). **Invalid as lever tests (counted, preserved):** n5 fold m22
alone and n7 fold L15.8 alone — fold is a current-setting mirror;
changing m or L alone doubles/halves fold current and collapses
the operating point (gain 7.70/BW 100 kHz; gain 0.68). Only
W/L-preserving fold scaling (n11) is a valid ablation. Cap
exhausted: fallback-C confirmation, ss−40/ff−40 lever-A, packet
timing @204k, and MC all deferred. FAILs preserved: WL×2-alone
ss125 @102k, bias levers, cascode lever, MOS chop (012),
fnoicor=1 base 3/4 corners [014/015]. Production not approved;
no push, no zip.

Files: `results.json` (merged + estimates), `results_b*.json`,
`ledger.json`, `decks/`, `logs/`, `scripts/run016.py`,
`scripts/analyze016.py`, `MANIFEST.sha256`.
