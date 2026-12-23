# MISSION015 PGA (workstream B) — MOS bipolar packet DAC + sampled trim servo

**Verdict: packet-DAC + servo PASS as a screen — MOS TG packet switches
deliver a linear bipolar charge DAC (slope 1.084–1.122, injection
intercept ≤0.008 fC), and a behavioral sampled servo acquires/tracks
all corners to quantisation residual ≤0.56 µV/µs. Flicker fnoicor=1
SNDR20 still FAILs 3/4 corners (83.65–84.63 dB, ff−40 85.30 marginal
PASS est.) — CHOPPED_NOISE_BLOCKED / SNDR_NOT_QUALIFIED retained, no
spec relaxation. Drift blocker NOT retired: chop/reset switches still
ideal in these decks (MOS chop FAIL 012/014 retained), DAC is
behavioral (ideal vhi source), no MC. Production NOT approved.
ngspice 18/18 counted (8 invalid decks, see §6), no push, no zip.**

Labels [M] measured · [E] estimate · [P] proposal · [U] unknown.
Base: mission014 pga (drift tt +523.7 / ss125 +149.94 / ff−40 +451.17 /
ss−40 −130.05 µV/µs; Q_req −1.271…+5.119 fC/cycle; sensitivity
S≈102.1–102.3 (µV/µs)/fC). PGA/timing verbatim 014: Cs8p/Cf1p/
Csv0.25p, vin=vcm, chop 102.4 kHz, packet once/chop cycle
(phi_a charge 0.2–2.2 µs, phi_b dump 2.4–4.4 µs), 60 µs tran.

## 1. Design [P]

Voltage-mode bipolar packet DAC (chosen over segmented cap-DAC: only
two switches, injection code-independent to first order; cap-DAC
injection/area scale with code and bipolar sign needs extra switches):

- **Ccomp = 20 fF** (was 31 fF ideal), bottom plate vcm, top plate
  ctop charged to vhi = vcm + Vdac, dumped into n1.
- **Vdac ∈ [−150, +350] mV ⇒ Q_nom ∈ [−3.0, +7.0] fC/cycle**, covering
  Q_req −1.271…+5.119 with headroom for injection offset + MC [U].
- **10-bit DAC**: LSB 0.4888 mV / 0.00978 fC nominal. Servo absorbs
  DAC INL, Ccomp tolerance and reference error; DAC requirements
  reduce to monotonicity, DNL > −1 LSB (no reverse step), step
  ≤2 LSB. Implementation [P, not simulated]: resistor-string /
  segmented DAC between vcm−150 mV and vcm+350 mV references +
  buffer (settles 22 fF in 2 µs trivially; sampled-noise budget
  §5). String ~500 kΩ ⇒ ~1 µA / 0.5 µW [E]; area [U].
- **Packet switches: full-rail TG, nfet/pfet_03v3 w=0.6 µm l=0.5 µm**
  (near-minimum). Mid-rail operation ⇒ N/P channel charge and clock
  feedthrough partially cancel; off-state |Vgs|≈1.65 V suppresses
  leakage; Ron·Ccomp ≪ 2 µs phase even ss−40 (settling [M] §2).
  Dummy switches omitted — intercept already <1 LSB [M]; dummies
  would add ctop parasitic/feedthrough. Reduced clock swing is a
  possible lever, untested (budget, §6).
- **Sampled trim servo** [P, behavioral §4]: blanked fast acquisition
  at startup + per-mains-cycle tracking with fractional state and
  offset feedback (code dithering).

## 2. MOS packet DAC transfer [M, 8 valid tran decks]

Qeff extracted from drift via 014 plant: Qeff=(drift0−drift)/S.

| deck | corner | swing mV | Q_nom fC | drift µV/µs | Qeff fC | Qerr fC | ripple mVpp |
|---|---|---:|---:|---:|---:|---:|---:|
| s1 | tt27 | +255.97 | +5.119 | −61.39 | +5.719 | +0.600 | 5.91 |
| s2 | ss125 | +73.42 | +1.468 | −16.07 | +1.626 | +0.157 | 3.67 |
| s3 | ff−40 | +220.42 | +4.408 | −47.97 | +4.877 | +0.469 | 5.20 |
| s4 | ss−40 | −63.55 | −1.271 | +16.27 | −1.430 | −0.159 | 4.82 |
| z1 | tt27 | 0 | 0 | +523.60 | +0.001 | +0.001 | 5.16 |
| z4 | ss−40 | 0 | 0 | −129.24 | −0.008 | −0.008 | 4.40 |
| e3 | ss125 | +350 | +7.000 | −628.47 | +7.623 | +0.623 | 7.70 |
| e4 | ss−40 | −150 | −3.000 | +215.09 | −3.373 | −0.373 | 6.83 |

Fit Qeff = a·Q_nom + b per corner:

| corner | a (slope) | b intercept fC | Cp,eff≈(a−1)·20 fF | pts |
|---|---:|---:|---:|---|
| tt27 | 1.1170 | +0.0010 | 2.34 | req+zero |
| ss125 | 1.0843 | +0.0337 (extrapolated) | 1.69 | req+extreme |
| ff−40 | 1.1063 (ratio, b:=0 assumed) | — | 2.13 | req only |
| ss−40 | 1.1218 | −0.0065 | 2.44 | req+zero+extreme, fit resid ≤0.0023 fC |

Findings:

- **Injection intercept is negligible [M]:** zero-code Qeff
  +0.001 fC tt / −0.008 fC ss−40, i.e. <1 DAC LSB (0.0098 fC).
  TG N/P cancellation at mid-rail works; the earlier fear that MOS
  injection would swamp the 0.02 fC step budget is not borne out
  at nominal corners. Per-die mismatch of b is [U] (no MC) — servo
  absorbs it per-die, headroom absorbs its mean shift.
- **Qerr at required code is a slope error, not offset [M]:**
  +11.7/+10.7/+10.6/+12.5 % — ctop parasitic Cp≈1.7–2.4 fF to AC
  ground adds to Ccomp in charge delivery. A code computed from
  ideal Q_req therefore over-delivers (residual −61/−16/−48/+16
  µV/µs); the servo simply lands ~10 % lower in swing (§3).
  Slope variation across corners (1.084–1.122) is a ±1.7 % servo
  loop-gain variation — harmless (§4).
- **Settling complete all corners [M]:** ctop charge-end = vhi to
  6 dp, dump-end 1.64989–1.65004 V, including ss−40 at −150 mV
  extreme. w=0.6 TG Ron is not a constraint at 2 µs phases.
- **Ripple [M]** 3.7–5.9 mVpp at required codes (014 ideal packet
  5.3–6.2, uncompensated 3.8–4.5): MOS packet does not materially
  worsen ripple. Extremes 6.8–7.7 mVpp.
- Float-end ctop offset after dump −1.0 tt / +6.0 ss125 / −4.0
  ff−40 / +5.8 ss−40 mV (turn-off feedthrough) — included in Qeff,
  erased by next charge phase.
- OTA power unchanged from 014 (0.438–0.527 mW by corner [M014];
  i(vdd) not re-measured, §6). Packet clock drive ≈17 nW [E:
  ~15 fF gate, 3.3 V, 102.4 kHz]; DAC string ~0.5 µW [E].

## 3. Trim range / resolution [E from M fits]

Servo landing point (quantised 10-bit code, nearest):

| corner | swing_req mV | code | resid µV/µs | 20 ms excursion mV | Qeff range fC | headroom to Q_req |
|---|---:|---:|---:|---:|---|---|
| tt27 | +229.11 | 776 | −0.38 | −7.6 | −3.35…+7.82 | +2.70 fC high |
| ss125 | +66.16 | 442 | +0.30 | +5.9 | −3.22…+7.62 | — |
| ff−40 | +199.24 | 715 | −0.50 | −10.1 | −3.32…+7.74 | — |
| ss−40 | −56.36 | 192 | −0.45 | −9.1 | −3.37…+7.85 | +2.10 fC low |

Effective LSB = a·0.00978 = 0.0106–0.0110 fC; quantisation residual
≤ S·LSB_eff/2 = **0.54–0.56 µV/µs**, excursion ≤11.2 mV per 20 ms
mains cycle. 9-bit would double this (≤1.12 µV/µs, ≤22 mV) — 10-bit
retained. Range headroom ≥2.10 fC beyond measured Q_req span for
MC/process drift variation [U — drift MC never run; if MC drift
spread exceeds headroom the DAC range, not resolution, must grow].

## 4. Sampled trim servo [P design, behavioral model E]

Plant: resid r = drift0(corner/T) − S·(a·20fF·Vdac + b), a/b from
§2, 10-bit quantisation, controller assumes a_nom=1.11.

**Startup acquisition (blanked):** input shorted/zeroed or output
clamped [P — required, see below], reset between observations,
observe drift over 8 chop cycles (78.125 µs), update
Vdac += 0.85·r_est/(S·a_nom·20fF), fractional state retained.
Measurement noise σ_r≈0.3 µV/µs assumed [E]. From mid-span default
code 512 (Vdac=+100 mV, recommended power-on default):

| corner | r trace µV/µs (obs 0→5) | max excursion/obs |
|---|---|---:|
| tt27 | +294.5 → +43.2 → +6.3 → +0.7 → −0.4 | 23.0 mV |
| ss125 | −75.5 → −12.7 → −1.9 → +0.3 | 5.9 mV |
| ff−40 | +224.2 → +33.8 → +5.0 → +0.6 → −0.5 | 17.5 mV |
| ss−40 | −359.5 → −49.8 → −7.2 → −1.6 → −0.5 | 28.1 mV |

Converges to quantisation residual in **4 observations ≈ 0.31 ms**
(+ reset overhead). From a tt-code default ss−40 starts at
−717 µV/µs / 56 mV excursion — still bounded in blanked mode, but
mid-span default is strictly better. **Without blanking/clamping,
worst-case residual (−717 µV/µs) rails the output in ~2 ms, before
one mains cycle of signal-present averaging completes — blanked
acquisition (or periodic reset during first mains cycle) is a
mandatory design requirement, not an option.** Signal-present
observability (mains-synchronous mean, frequency-deviation leakage)
is [U] and must be budgeted: mean-offset leakage <2 mV ⇒
r_est error <0.1 µV/µs.

**In-service tracking:** update per mains cycle (20 ms),
Vdac_state += [0.7·r_est + 0.5·x/T]/(S·a_nom·20fF), x = mean output
offset, r_est = Δx/T. ss plant, drift0(T) linear −40…125 °C
(slope 1.697 µV/µs/°C [E from M endpoints]):

| scenario | max \|offset\| | max \|resid\| | final code |
|---|---:|---:|---:|
| −40→125 °C @1 °C/min (165 min) | 24.3 mV | 1.46 µV/µs | 441 |
| −40→125 °C @10 °C/min | 22.7 mV | 1.47 µV/µs | 441 |
| constant −40 °C, 30 min | 19.4 mV | 0.67 µV/µs | 192 |

Offset stays bounded ~±24 mV by code dithering between adjacent
codes. Two design traps found by the model (both would be real
bugs): (1) **requantising the servo state each update creates a
deadband** — residual ≤1.1 µV/µs never moves the code; fractional
accumulator is mandatory. (2) **Drift-only control walks off** —
quantisation residual ~0.45 µV/µs integrates to rail in seconds;
offset feedback (or periodic PGA reset) is mandatory. Parameter
sensitivity is flat (µ=0.3–0.7, kx=0.2–0.5 all give max offset
18–27 mV [E]).

## 5. Leakage, startup, noise / SNDR

**Leakage [M cell c1, ss125]:** standalone packet cell, charge to
+350 mV, float 100 µs, dump into 1 pF: ctop decays 8.58 mV/90 µs
after feedthrough step ⇒ I_leak ≈ **2.12 pA** (charge-TG → ctop →
dump-TG → n1 path; n1 side confirms −0.213 mV/100 µs on 1 pF).
Normal charge→dump gap is 0.2 µs ⇒ Q loss 0.00042 fC, negligible.
**Constraint: packet must not pause** — extra float beyond the gap
costs 0.00212 fC/µs at ss125, so ≤2.4 µs extra float for <0.005 fC
error; sequence must always charge immediately before dump.
Float after dump is harmless (recharged next cycle).

**Startup [E, cell c2 invalid §6]:** sequence must start with
charge phase (reset held): ctop initial state is erased in the
first 2 µs charge regardless of power-on voltage, first-packet
error = injection intercept only (≤0.008 fC [M]). Even a
dump-first error is bounded: (Ccomp+Cp)·1.65 V ≈ 37 fC ⇒ ~37 mV
output step (Q/Cf), not a rail. DAC code power-on default =
mid-span 512 (§4).

**SNDR20 full-precision recompute [E]:** 014 pga_nd reused;
ADC term 3.25/8=0.40625 µV; packet kT/C updated for Ccomp 20 fF
+ Cp: 0.140·√(22.2/31)=0.11847 µV. Signal 14142.136 µVrms;
85 dB ⇒ total_nd ≤0.795271 µV ⇒ **pga_nd ≤0.673335 µV**.

| corner | fnoicor | pga_nd µV | total µV | SNDR20 dB | margin | pga_nd cut needed |
|---|---:|---:|---:|---:|---:|---:|
| tt27 | 0 | 0.5270 | 0.6759 | 86.41 | +1.41 | — |
| tt27 | 1 | 0.7140 | 0.8300 | 84.63 | −0.37 | −5.70 % |
| ss125 | 0 | 0.6420 | 0.7689 | 85.29 | +0.29 | — |
| ss125 | 1 | 0.8272 | 0.9292 | 83.65 | −1.35 | −18.60 % |
| ss−40 | 0 | 0.4905 | 0.6478 | 86.78 | +1.78 | — |
| ss−40 | 1 | 0.7203 | 0.8354 | 84.57 | −0.43 | −6.52 % |
| ff−40 | 1 | 0.6416 | 0.7686 | 85.30 | +0.30 | — (est. only) |

Flicker-lever sizing [E, crude models]: excess flicker
√(f1²−f0²)=0.482/0.522/0.528 µV tt/ss125/ss−40. Input-pair WL
scaling (flicker ∝1/WL, white fixed) needs WL ×1.32 tt / ×6.60
ss125 / ×1.31 ss−40 — ss125 is not closable by WL alone (its f0
0.642 already nears the 0.673 cap) and larger WL raises Cg ⇒
drift Q_req (coupled, DAC headroom §3 may absorb, unmeasured).
fchop scaling (flicker PSD ∝1/f at chop, alias model unchanged)
needs 135 kHz tt / 676 kHz ss125 / 134 kHz ss−40 — ss125 again
unrealistic alone. **ss125 f1 needs a combined lever or foundry
fnoicor validation (policy C, owner-gated, not sent).** DAC buffer
sampled-noise budget: Q_noise ≤0.005 fC/cycle ⇒ Vdac noise
≤0.25 mVrms sampled — easily met [E]; injection jitter [U].
Method limits as 014: stationary PSD ≠ cyclostationary chopped
noise, ideal chop switches, fnoicor validity unconfirmed.
CHOPPED_NOISE_BLOCKED / SNDR_NOT_QUALIFIED retained.

## 6. Ledger / invalid sims / next

18/18 ngspice counted, all rc=0. **Valid: 9** (s1–s4 req, z1/z4
zero, e3/e4 extremes, c1 hold; c2 startup cell invalid, below).
**Invalid: 8, preserved and labelled, not circuit results:**
r1–r4 raw-write failed on unavailable i(vdd) vector (waveforms
lost); q1–q4 missing newline in deck assembly ate the Vdd source
(`.ends ota_chopVdd…`, vdd floated to ~1.3 V, output railed) —
deck bug, fixed with an assert. c2 startup cell: .ic/uic artifact
(ctop t0 1.668 V ≠ ic 0, n1 3.27 V) — invalid measurement,
startup covered analytically §5. Budget loss forced dropping:
dummy-switch variant, w=1.2 sensitivity, zero-code ss125/ff−40,
tt extremes. Dummy omission is justified post-hoc by intercept
≤0.008 fC [M]; ff−40 intercept remains assumed, not measured.

Next bounded work [P]: (1) MOS chop + MOS packet + MOS reset
integration (the real qualification gap — all drift numbers here
inherit ideal chop); (2) drift/injection MC (headroom §3 vs
spread); (3) transistor DAC + references/buffer, monotonicity;
(4) signal-present servo observability + blanking switch design;
(5) flicker combined lever (WL+bias+fchop) jointly with drift, or
foundry fnoicor query (owner-gated). FAILs preserved: fnoicor=1
SNDR 3/4 corners, MOS chop (012), fixed trim (014), continuous
servo/reset (013). Production not approved; no push, no zip.

Files: `results.json` (fits/codes/servo/SNDR), `results_req.json`,
`results_zero.json`, `results_ext.json`, `results_cell.json`,
`ledger.json`, `decks/`, `logs/`, `scripts/run015.py`,
`scripts/analyze015.py`.
