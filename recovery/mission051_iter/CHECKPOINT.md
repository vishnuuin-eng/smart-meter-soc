# Mission051 — fix Mission049 fails (2026-12-25, overnight local-only)
Verdict: **CONDITIONAL_PASS — Int2 ff offset FIXED by quarter-size switches
(PVT+MC); LDO PSRR@819 kHz fixed (+27..+35 dB) but load-step ringing at
ff/tt retained; refbuf divider Pareto mapped + hybrid assist measured,
divider-only still not closed; full-loop SNDR behavioural 99.4 dB @201 mV
(kT/C only, flicker NOT included) + transistor loop subset functional.
Retained FAILs below, none relaxed.** Production HOLD. No push, no ZIP.
ngspice-42 GF180MCU sm141064, −40..+105 °C, VDD tt3.3/ss3.0/ff3.6,
fs=819.2 kHz. 349 decks / 347 logs / 269 raw CSV; `python3 run051.py
[stages]` regenerates (CACHE=1 reuses raw; WINNER= env for winner/MC
stages). Results: results.json. Base blocks reused from mission049.

## 1) Int2 ff offset drift — FIXED (quarter switches)
Screen ff105/ffm40, drift mV/cycle (base 0.221/0.237 FAIL in 049):
| variant | ff105 | ffm40 | resid µV |
|---|---|---|---|
| base tg049 0.25p/1p | 0.221 | 0.237 | 289/325 |
| half tg_h | 0.046 | 0.082 | 149/154 |
| **quarter tg_q (n1/0.5+p2/0.5)** | **0.014** | **0.025** | **73/77** |
| base+dummy@nb | 0.222 | 0.189 | 242/298 |
| half+dummy@nb / dummy-all | 0.053/0.056 | 0.080/0.071 | ~140-155 |
| cap2x (0.5p/2p) base sw | 0.077 | 0.086 | 357/138 |
| half+cap2x | 0.023 | 0.030 | 179/76 |
| half+dummy@nb+cap2x | 0.012 | 0.029 | 175/72 |
| cap4x (1p/4p) | 0.031 | 0.057 | 343/84 |
Dummies at nb do NOT help (injection dominated by ns/nd switches);
shrinking switches is the lever, cap upsize second. Winner = quarter
(zero area cost). PVT offset drift −0.0017..+0.0246 mV/cyc all 5 corners
(tt +0.0038, ss105 +0.0004, ss−40 −0.0017); coeff x450mV a=0.24972–
0.25006, b=0.24990–0.25004 (Ron not limiting even ss−40), resid ≤257 µV
(ss105 alt; ≤121 µV other corners), IDD 0.124 mA unchanged.
Half+cap2x alternative PVT drift −0.005..+0.0297, a/b similar, resid
≤323 µV, at +1.5 pF MIM ≈+1,500 µm² [E] — keep only if kT/C/matching
wants bigger Int2 caps (behavioural SNDR gain <0.02 dB, §4).
MC mismatch n=6 (small, labelled): ff105 drift mean base +0.129 →
quarter −0.040 mV/cyc, resid mean 285→75 µV; but drift σ≈0.37–0.43
mV/cyc both — per-die drift is OTA-Vos-dominated, not injection;
Int2 Vos is loop-shaped in modulator. Cap mismatch NOT modelled
(ideal caps), as in 049.

## 2) LDO — PSRR@819k FIXED, step ringing retained [A: 2.5 V,
0.1–5 mA, owner spec pending]
Redesign ldo051: ota_I error amp ks0.5 + PFET source-follower gate
buffer (ibuf100 µA) + PMOS pass 500/0.5 + Miller Cc ga→out/Rz1k +
**Cff10p VDD→gate** (gate tracks VDD at HF) + **Cfb fb→out** divider
feedforward + Cout10 nF external. Key findings: Cout1n→10n is
essential for PSRR@819k (2.5→15.8 dB ss105); Cff optimum ~10 pF
(5/20 pF worse); Cc2+Cfb2 best PSRR, Cc5+Cfb1 best step, cascode pass
starved as drawn (vbc1.9 → 0.86 mA max; vbc1.3/1.5+1000µ pass/cas
PSRR819 12.5 dB ss105, step no better — rejected); ks1 error-amp
variant PSRR@100Hz collapses to 44.9 dB (operating-point anomaly,
unexplained, not used).
Winner ff10_c10n_cc2_cfb2 PVT: PSRR@100Hz 85–99 dB, @10k 56–59 dB,
**@819k 14.8 (ss105) – 23.3 dB (ff−40)**, tt 19.8 dB — vs 049
−12.3/−2.9 dB. But PSRR min over 10 Hz–100 MHz only +3.3..+6.1 dB
(peaking above 819 kHz retained). DC Vout 2.4912–2.4928 V load
0.1–5 mA all corners; quiescent 263 µA (high); dropout worsened vs
049: regulates at VDD2.8 V/5 mA tt (2.4916 V), not 2.6 V (buffer
headroom) — FAIL if 2.6 V operation required.
Load step 0.1→5 mA/100 ns: ss105 droop to 2.402 V, err@10 µs −0.7 mV;
**ff/tt ring: max 2.68–2.74 V, err@10 µs −175..+156 mV FAIL retained**
(ss−40 err@10 µs +14 mV). Step-down overshoot ≤2.57 V, err@10 µs
−23..+9 mV. Compromise +ESR0.5 Ω (external cap ESR [A]): PSRR819
14.7/19.8/17.7 dB ss/tt/ff105, step err@10 µs +6.6/+1.8/−37.1 mV,
droop to 2.30–2.40 V — best balance measured, still not closed.
Damped Cc5+Cfb1: step err@10 µs ≤29 mV PVT but PSRR819 −1.6..+9.7 dB.
**Not closed**: needs owner load/PSRR/step spec + compensation that
holds ff/tt (or accept ESR/cap constraints). No spec = no PASS claim.

## 3) Reference buffer divider+decap — Pareto + correction
**Correction to 049:** its divider TB Rth=5.7 kΩ implies ~145 µA
Vcm-tap divider current (Rth=VDD/4Idiv), not 35 µA. True 35 µA
(Rth23.6 kΩ) + 60 pF: err@381 ns = **10.07 mV tt**, not 4.39 mV.
Single-slam TB (800 fC, switch stays on) — worst-case, labelled;
in-modulator periodic error will differ. tt27 up-slam:
| Rth (Idiv) | Cdec | peak mV | err381 mV | err534 mV | area mm²[E] |
|---|---|---|---|---|---|
| 23.6k (35µA) | 60p | 14.1 | 10.07 | 9.05 | 0.012 |
| 23.6k (35µA) | 120p | 7.1 | 5.79 | 5.48 | 0.024 |
| 11.8k (70µA) | 10p | 79.0 | 3.88 | 1.20 | 0.002 |
| 11.8k (70µA) | 60p | 14.1 | 7.73 | 6.25 | 0.012 |
| 5.7k (145µA) | 20p | 41.1 | 1.59 | 0.44 | 0.004 |
| 5.7k (145µA) | 60p | 14.1 | 4.39 | 2.83 | 0.012 |
Small C + low Rth minimises err381 (fast tau) but peak explodes;
large C minimises peak but err381 stagnates. No divider-only point
gets peak<15 mV AND err381<4 mV. Hybrid divider35µA + follower
assist on Vcm node only: k0.25 (31 µA) +10 pF err381 −0.59 ss105 /
−0.39 tt mV, peak 77 mV, total ≈66 µA for that node; k0.125
(15.5 µA) err381 −1.57/−3.19 mV. **Recommendation:** hybrid k0.25
Vcm + divider DAC nodes, or accept divider Pareto point — owner
call on peak vs err381 vs µA vs decap area. ADC-KICKBACK stays
CONDITIONAL (TB ≠ in-modulator).

## 4) Full-loop sigma-delta SNDR
Behavioural CIFB (a1=b1=0.5, a2=b2=0.25, DAC±0.4, fs819.2k, fin50 Hz,
N=262144, SNDR 0–500 Hz, mean-removed FFT):
201 mV ideal coeff 120.1 dB; +kT/C (Cs1 2p/Cs2 0.25p, single-ended
approx [E]) **99.4 dB**; cap2x Int2 99.4; coeff err ±0.1–0.2% 99.3;
Int2 drift base ff 0.237 mV/cyc 99.38 vs winner 0.05 99.36 (drift
SNDR impact negligible — fix matters for offset/headroom, not SNDR);
Vos1 1.5 mV 97.9. PGA×8 path 20→160 mV: ideal PGA 97.4 dB;
+PGA nd0.603 µVrms [Mission011 est, labelled] **87.3 dB**; 20 mV
direct no PGA 79.3 dB. **Flicker (fnoicor=1) and OTA tran-noise NOT
included — retained FAIL from 037/049, so 99.4/87.3 dB are ceilings,
not SNDR closure.** x1 pk 0.465 V, x2 pk 0.216 V behavioural.
Transistor subset (Int1 tg049 + Int2 quarter, behavioural quantizer/
ideal DAC levels labelled, tt27, 128 cycles — trimmed from 512 for
CPU contention): DC 201 mV y_mean=0.500 (expected 0.5025), out1
1.554–2.185 V, out2 1.559–1.849 V; sine201mV@12.8 kHz out1
1.168–2.046 V (x1 pk≈0.48 V, matches behavioural), out2 1.501–
1.780 V; sine PGA160mV (ideal gain, PGA transistor NOT in deck)
out1 1.298–2.075 V; IDD 0.216 mA. No overload/clipping; subset FFT
SNDR NOT resolvable at 124 bits (df≈6.6 kHz) — functional only,
SNDR claim rests on behavioural + retained flicker FAIL.

## Retained FAILs / next
1. LDO step ringing ff/tt + PSRR peaking >819 kHz + 263 µA + dropout
   2.8 V + external 10 nF — owner spec first, then compensation.
2. Refbuf: no divider-only closure; hybrid assist or Pareto accept.
3. Flicker/tran-noise SNDR, cap mismatch, PGA transistor interface,
   quantizer/DAC transistor, DRC/LVS/PEX new blocks: NOT_RUN.
4. Bandgap master accuracy + POR/bias_valid: unchanged, reserved.
Files: blocks051.spice, run051.py, results.json, decks/ logs/ raw/,
run051_*.log. No push, no ZIP (parent). Production HOLD.
