# Mission089 Workstream C — comparator / LDO / POR schematic closure
2026-12-26. No layout, no push, production HOLD. **POR42 NOT executed**
(owner-reserved; analytic only). Failures retired: 0. Labels [M] measured
here, [E] arithmetic/proxy, [P] proposal, [U] unqualified. Gates provisional
engineering gates, ≤105 °C, none relaxed; no owner LDO spec exists.
43 new ngspice-42 decks rc=0 (`scripts/run089.py` 36 + `run089b` 7),
derived from mission050 `comp_v2` t2x2 kick deck and mission054
`fp2_cout33` LDO pick. Results `results/results089{,b}.json`,
`results/por_analytic089.json`.

## Verdict per block
| Block | Verdict | One-line basis |
|---|---|---|
| Comparator t2x2 | **CONDITIONAL — schematic strongest, kickback system risk quantified, NOT_QUALIFIED** | Diff kick ≤0.52 mV peak [M]; CM kick 17.4–20.2 mV floating 2 pF, collapses only if OTA holds node with low Z [M proxy] |
| LDO fp2_cout33 | **FAIL retained (PSRR), worse than recorded at 5 mA / ff−40** | PSRR@819k 4.3–11.1 dB @5 mA, min 3.6–4.7 dB [M]; Cout100n fix screen improves but min still 10.2–11.1 dB @5 mA |
| POR / bias_valid | **BLOCKED — owner-reserved POR42, no circuit drawn/qualified** | Raw nb overshoot 6.6–8.1× L1 gate [M CHV26]; bg061 fixes vref peak, nb with bg061 feed unmeasured; dwell-vs-settle gap found analytically |

## 1. Comparator kickback — held-node quantification [M, Thevenin proxy]
Prior record (048/050): floating 2 pF CM +18.3/+18.6 mV tt27, diff residual
−0.31 mV; neutralization caps falsified (worsen CM); delay BG-fed 146 ns
ss−40 @1 mV vs 400 ns budget; offset σ0.86 mV tt27 (048, t2x2 MC not rerun).
New: Vid=5 mV, Vcm=1.65, Cnode to gnd, optional Rhold to ideal
1.6525/1.6475 V sources = Thevenin proxy for OTA-held Int2 node **[E proxy —
real OTA output Z/CMFB dynamics not in deck]**.
CM peak mV (diff peak ≤0.52 mV in all 21 decks):

| corner | float 2p | float 5p | float 10p | R100k | R10k | R1k | R200 |
|---|---:|---:|---:|---:|---:|---:|---:|
| tt27 | 18.47 | 7.61 | 3.86 | 14.33 | 10.46 | 3.65 | 0.97 |
| ss105 | 17.42 | 7.19 | 3.63 | 11.88 | 8.12 | 2.20 | 0.94 |
| ff−40 | 20.22 | 8.34 | 4.21 | 16.88 | 13.44 | 5.92 | 1.70 |

- Reproduces 050 tt27 float (18.47 vs 18.3/18.6) — deck chain valid.
- Kick charge Q≈37 fC [E: 18.6 mV×2 pF]; CM ∝1/Cnode confirmed [M]:
  10 pF bucket → ≤4.2 mV even floating, at integrator-cap area/settling cost.
- Holding helps only with genuinely low Z: R≤1 kΩ → CM peak ≤5.9 mV and
  residual at +400 ns (0.9 µs abs) below csv resolution (<0.01 mV);
  R=10 kΩ still peaks 8.1–13.4 mV (residual ~0 by +400 ns, τ=20 ns [E]);
  R=100 kΩ (cascode-OTA-like Rout order) peaks 11.9–16.9 mV, residual
  +2.5–2.8 mV at +400 ns, −2.0…−2.6 mV at +800 ns — **a high-Rout OTA
  output does NOT absorb the kick within the decision/phi window**.
  Closed-loop OTA Z at ~MHz kick spectrum is the real quantity [U].
- Negative CM undershoot −0.4…−9.1 mV with Rhold (recovery swing) retained.
- Fix paths ranked: (1) **[P, cheapest]** timing guarantee — decision while
  Int2 OTA loop closed with measured closed-loop Z, verified in real chain
  deck (kickback into real Int2 node still never run — owed since 063);
  (2) **[P]** bucket/decap at comp input 5–10 pF → CM ≤8.3/4.2 mV [M here],
  cost MIM area ~2.5–5k µm²/ch [E @2 fF/µm²] + OTA settling load;
  (3) **[P]** isolation/preamp stage or input-pair shrink (kick ∝ input
  device Cgd; offset σ↑ trade, unmeasured); neutralization caps already
  falsified (050), do not retry. CM headroom check: 1.65+0.020=1.67 V <
  CM≤1.70 freeze — floating kick alone does not breach CM freeze [E],
  but eats 67% of the 30 mV margin before signal/ripple.
- Still NOT_QUALIFIED: t2x2 offset MC, metastability Vid<1 mV, real-Int2
  chain kick, RC-PEX post-layout delay, bulk/DNWELL decision (063).

## 2. LDO PSRR — load dependence is the hidden failure [M]
Pick fp2_cout33 (Cc5/Cfb1/Rz5k/Cff10/Cout33n ext+ESR0.5/pass200/buf8,
2.5 V, assumed 0.1–5 mA [A], owner spec pending). 054 quoted PSRR@819k
16.4–20.3 dB / min 7.2–9.0 dB — at 1 mA. New load/corner sweep
(ff−40 fp2 was NOT_RUN in 054):

| corner/load | 0.1 mA @819k/min | 1 mA @819k/min | 5 mA @819k/min |
|---|---|---|---|
| tt27 | 37.4 / 15.0 | 16.4 / 7.3 @562k | **5.7 / 3.7 @891k** |
| ss105 | 39.6 / 14.8 | 20.2 / 7.2 @447k | **4.3 / 3.6 @708k** |
| ff−40 | 34.8 / 14.8 | 10.9 / 7.6 @708k | **11.1 / 4.7 @1.12M** |

PSRR@100 Hz 87.6–91.0 dB, @10k 47.6–51.0, @100k 23.4–31.8 [M] — LF fine;
failure is a 0.45–1.1 MHz peaking notch, worst at max load (pass-device
gm/Rout + loop crossover region [E mechanism]). In volts [E]: 100 mVpp
supply ripple → 35–45 mVpp out at PSRR-min 5 mA, vs 1 mVpp at 40 dB.
Provisional reference gates (not owner spec): ≥40 dB ≤100 kHz FAIL
(23–32 dB), ≥20 dB @819k FAIL at 1 mA ff−40 and all 5 mA, min ≥20 dB
FAIL everywhere (best 15.0). Gap at 5 mA min: **15–16 dB short**.
Fix screens tt27/1 mA [M]: **Cout 33→100 nF works**: @819k 16.4→29.7,
min 7.3→13.9; at 5 mA all corners @819k 15.3–21.9, min 10.2–11.1
(still FAIL vs 20 dB min, gap ~9–10 dB); step 0.1→5 mA improves too
(tt settle10mV 1.73→1.07 µs, dip −42→−25 mV; ss105 2.61→2.21 µs) [M].
Falsified here: Cff 10→22/47 pF (min 5.1/0.1 dB — worse), ESR 0.5→0.1 Ω
(min 5.8), Cc 5→3 pF (@819k 10.1, min 5.5). External Cout is already an
assumption [A]; 100 nF external is a BOM/pin decision for owner.
Next circuit fixes [P, unmeasured]: (a) Cout100n + re-tune Rz/Cfb for the
0.4–0.6 MHz notch; (b) supply-feedforward to error-amp bias / cascode
pass device (051 cascode-pass was rejected on step, revisit with Cout100n);
(c) post-LDO RC/LC filter for analog rail only if load is analog-only
(spec-dependent); (d) raise error-amp UGB/ibuf at 5 mA operating point.
Idd 213 µA, step-down tail, exact dropout ff/ss−40: retained from 054.

## 3. POR / bias_valid — BLOCKED, POR42 not executed
Record: raw nb overshoot @1 µs ramp 332.2/406.7/374.6 mV typ/ss/ff vs
L1 ≤50 mV = **6.64×/8.13×/7.49× FAIL** [M CHV26, analytic recheck];
vref peak old BG 2.32–2.73 V. bg061 diode-floor (061) fixes vref peak:
worst 1.252 V ss−40/200 µs, ≤1.218 V tt ramps, brownout recovery clean —
24 mV inside L5 band top 1.276 V [E]. **But nb overshoot fed by bg061
ibp/ibn has never been measured** — L1 verdict unchanged, do not claim
diode-floor cures nb. Gating contains, does not cure (por-biasvalid).
Analytic gaps found here (`por_analytic089.json`):
- **Dwell-vs-settle**: L6 dwell 20 µs starts at L5 in-band entry
  (±60 mV = ±4.93% window), but accuracy settle is 24 µs (1%, Cpg50
  ss−40) to 193 µs (Cvref47 ss−40, 054) / ~300 µs blanking estimate
  (056) = 1.2–15× the dwell. A vref entering the wide L5 band early can
  complete dwell while still ≫0.1% from final. Fix [P]: dwell =
  max(20 µs, t_accuracy_settle − t_inband_entry) with t_inband_entry
  recorded, or tighten qualification window toward accuracy band
  (comparator offset budget L7: threshold 35–42.5 mV at 5–10 mV
  offset/hyst brackets [E]).
- **Fixed nb window impossible**: settled nb finals 1.235/1.459/1.683 V
  ff/typ/ss = 448 mV spread vs ±50 mV window [M/E]. Needs tracking
  replica (independently filtered feed — common-mode trap if same
  ibp/ibn), or vref-window + settle-slope + dwell composite [P].
- Comparator reference must not derive from vref (circular) [P, prior].
- No POR circuit drawn, FW/RTL bias_valid absent (063). Owner fills
  still owed: L3 raw vref limit/report-only, L9 dip voltages + relay
  safe-state, topology T, acceptance (a) gating+analog fix vs (b)
  signed G redefinition, checker sampling interval. Silence = HOLD.
Proposed circuit [P, evidence level: proposal only, zero decks]:
always-on crude diode/Vth reference → vref window comparator (hyst
~10 mV) + brownout comparator on VDD + dwell counter (reset on any
excursion, ≥300 µs total blanking until settle data proves less) →
bias_valid gating conversions/relay/DLMS/cal (L10 zero-tolerance).
Area/power prior estimate 2–8k µm²/monitor + FSM 1–5k µm², 1–20 µW [E].

## Retained FAIL / next
FAIL: LDO PSRR-min/@819k at load (gap quantified above); POR raw L1;
comp CM kickback system risk (bounded, fix ranked). NOT_QUALIFIED:
comp t2x2 MC/metastability/real-Int2/PEX; LDO owner spec/Cout BOM/
idd/dropout corners; POR everything circuit-level.
Next in order: (1) comp kick into real Int2 chain deck + closed-loop Z;
(2) LDO Cout100n + notch re-tune (Rz/Cfb) PVT incl. step-down, owner
Cout/load spec; (3) POR owner fills → POR42 approval decision (separate,
not executed here). Production HOLD, no block closed, nothing pushed.
