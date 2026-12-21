# 3 — ADC DC-offset calibration feasibility for the B split-contract

Offline note. No firmware/RTL code changed, no build run, no deck
run. Labels [M]/[E]/[P]/[U]. Context: B (split offset spec from
offset-removed settling extraction, limits 500/500 µV and tt σ
≤0.70 mV retained, dual reporting) is conditional on owner
confirming (a) ADC DC-offset calibration path + residual/drift
budget and (b) a cold offset spec set from that budget, budget on
approval 151 max [M MC_CONTRACT_ANALYSIS §B/§5]. **B151 is NOT
approved.** This note supplies the feasibility evidence for (a)/(b);
it does not approve B, amend any gate, or rescue retained FAILs
(MC composed FAIL, tt σ 0.720>0.70 FAIL, fnoicor=1 FAIL, 20 mV FAIL).

## 1. The quantities to absorb [M]

REG C05 Int1 OTA offset: deterministic cold (ss+V3.0+T−40)
−0.662 mV; MC tt mean +0.080 mV, σ 0.720 mV; MC cold mean
−0.522 mV, σ 0.954 mV (n=60 each) [M]. tt→cold mean shift
−0.602 mV [M/D]. As fraction of 201 mVpk test amplitude [E]:
systematic cold 0.33 %, σ_tt 0.36 %, σ_cold 0.47 %, 3σ_cold 1.42 %,
|µ_cold|+3σ_cold = 3.38 mV = 1.68 %. dxmax coupling 666 µV/mV is an
SC-extraction artefact (§1 of MC analysis), not an ADC error term.

## 2. What already absorbs it: the metrology HPF [M]

- DC-blocking HPF on V/I/IN ahead of all sums is in RTL
  (metrology_v4), always active (CTRL.hpf_en stored for firmware
  compatibility only), settles ~3τ ≈ 2 s = one window, first window
  dropped [M rtl/soc_top.v, metrology_v4.v, tb_soc_fw].
- Behavioural MC (OTA offset σ 2 mV/channel — 2.1× the cold σ
  above): P error with HPF proxy mean −0.3436 %, sd 0.0003 %,
  identical to zero-offset; without HPF sd 0.023 %, max 0.43 %
  [M MONTE_CARLO_RESULTS 5av, confirmed 5aw transistor-σ]. The
  −0.34 % is modulator gain error, handled by existing gain cal.
- Conclusion [E from M]: **for AC energy accuracy, systematic
  −0.662 mV and random σ ≤0.954 mV are already absorbed** by the
  mandatory HPF; no new calibration path is needed for the energy
  row, and adding one cannot improve a sd already at 0.0003 %.
  Offset-product DC term (V_off·I_off) is likewise HPF-removed;
  unremoved it would be ~(0.36 %)²/0.5 ≈ 0.0026 % at PF 1, 1σ-class
  [E], still small — HPF is doing the work, keep it mandatory.

## 3. What digital calibration could absorb, and its residual

Per-die, per-channel zero-input measurement + coefficient subtract
absorbs, at calibration temperature/voltage: systematic + random
offset in full (mean and draw), for all three channels if measured
per channel [E mechanism]. Residual after cal [E form, values U]:
resid = measurement noise/√N_avg + coefficient quantisation +
drift(T,V,age since cal) + channel-crosstalk/Int2/comparator terms
(not Int1 offset, not covered).
- Quantisation is not binding: ±3.5 mV range, 8-bit coefficient ⇒
  27.3 µV step, σ_q 7.9 µV; 10-bit ⇒ 6.8 µV / 2.0 µV [E arithmetic].
- Measurement noise: zero-input averaging over the 6.4 kHz decimated
  stream; ND 4.72 µV class [M] ⇒ even N=100 averages to sub-µV
  white-noise class [E] — but flicker (fnoicor=1 FAIL retained) is
  time-varying offset and sets the real floor [U value]; cal does
  not close f1.
- **Drift is binding:** single-temperature cal at tt leaves the
  tt→cold mean shift −0.602 mV (0.30 % of 201 mVpk) fully present
  at cold [M/D]; per-die drift σ and VDD-dependence of offset are
  [U] (not in MC record). Temperature-compensated cal (coefficient
  vs on-chip temp sensor — sensor itself P1 backlog, undesigned
  [M IP_BACKLOG]) could in principle track the systematic part;
  random drift part remains [U].
- Therefore a residual-after-calibration spec (B option for the
  cold row) is only meaningful as **residual + drift over stated
  T/V range**, e.g. form [P]: |resid_cal| ≤ X µV at cal conditions
  AND |drift tt→cold| ≤ Y µV, X/Y owner-set from the system budget
  before spend. Illustrative scale only [P, not a recommendation]:
  X=201 µV (0.1 % of 201 mVpk) is reachable by quantisation/noise
  arithmetic above; Y=201 µV is **not** met by single-temp cal
  (602 µV mean shift [M]) — so if the cold spec's purpose is DC
  accuracy, B+single-temp-cal fails it honestly; if its purpose is
  energy accuracy, §2 shows the HPF already meets it and the spec
  should say so. Setting Y ≥602 µV to guarantee pass would be
  weakening-by-construction, explicitly not recommended (house
  rule, MC analysis §B).

## 4. What calibration cannot absorb [M/E]

- Integrator swing/headroom consumption inside the loop (output CM
  low-side sensitive [M]); 3.38 mV worst-class offset vs swing
  margin [U margin value] — small vs 201 mVpk [E] but must be
  stated, not assumed, in the B disposition.
- Pattern-lock / SNDR tone mechanism: any DC offset at Int1 input
  destroys the good state in behavioural model (even 10 µV fixed
  offset ⇒ ~67–68 dB; σ down to 20 µV CDS-class does not recover
  SNDR500 ≥85 dB) [M 5av]. Post-ADC digital subtract cannot undo
  in-loop behaviour. B does not close SNDR/f1/20 mV rows.
- Creep/no-load: I-channel offset pre-HPF interacts with HPF
  deadband asymmetry D-23 and creep threshold disabled (0),
  0.013 W registers [M]; cal coefficient does not fix creep policy
  (D-14/D-28, licensed limit D-06 blocked).
- Int2/comparator offsets: different quantities, not covered by
  Int1 cal [M MC analysis].

## 5. Firmware/RTL cost vs 14,718 B / 1,666 B reserve [M anchors, E sizes]

Anchors: FW 14,718 B, imem reserve 1,666 B (10.2 %), stack margin
212 B [M CLAIM_REGISTER/offline2]. Existing cal: gain Q14 (fence
0.5–1.5), phase ±35,000 µrad, cal_valid provision-only, NOR records
fail-closed [M offline2-01]. No ADC-offset coefficient, register, or
subtract exists in RTL/FW today [M grep this task: gain_q14 only;
HPF is the offset mechanism].
Options, sizes [E] until measured by a target build (S1-style
measurement proposal offline2-05; **no build run here, no code
changed**):
| Option | Resident imem [E] | RTL/freeze impact | Verdict |
|---|---:|---|---|
| (i) HPF only (status quo) | 0 B | none | Energy row closed (§2); DC-offset spec must be worded accordingly |
| (ii) FW post-window subtract of per-channel DC estimate | 180–420 B code + 6 B coefficients (3 ch × 16-bit) + record extension | none if using existing window sums [U: per-channel DC sums exposed? — audit needed] | Fits 1,666 B reserve on [E] arithmetic; cannot affect in-loop/creep rows; value = diagnostics/DC reporting only |
| (iii) Zero-input factory cal routine | 300–700 B as overlay payload (≤1,024 B overlay class [M]), ~0 resident | none (overlay) + factory station time [U] + cal-record integrity (D-20 class [M]) | Feasible [E]; only needed if (ii)/(iv) adopted |
| (iv) RTL subtract ahead of metrology (per-channel offset regs) | 60–150 B FW to load regs [E] | **Freeze-visible RTL change** — invalidates freeze candidate if after signing [M offline2-04 coupling] | Decide before freeze or not at all; still post-ADC, in-loop rows untouched |
| (v) Temp-compensated cal (table + interpolation + temp sensor read) | 250–600 B resident + table in NOR [E] | sensor undesigned [M]; RTL if sensor added | Only path that addresses drift Y; blocked on sensor + drift-σ data [U] |

Stack: all options must re-measure against 212 B margin [M];
[E] sizes above are code, not stack. Reserve arithmetic [E]:
(ii)+(iii-resident≈0) ≈ 180–420 B ≤ 1,666 B with ≥1,246 B spare;
(v) alone 250–600 B also fits arithmetically. Fit is **not**
claimed — [E] until a bounded build measurement (proposal:
max 4 target builds, 0 RTL change, owner-gated, cf. S1) replaces
estimates with [M].

## 6. Answer for the B disposition [E synthesis]

1. Energy accuracy: calibration path exists and is already active
   (HPF + gain cal) [M]; cold systematic −0.662 mV + σ 0.954 mV
   absorbed for the energy row with sd 0.0003 % precedent at
   larger σ [M]. B condition (a) can be confirmed **for energy**.
2. DC/SNDR/headroom/creep rows: not absorbed by HPF or post-ADC
   cal (§4); B condition (b) cold spec must state which row it
   gates. A residual+drift spec form is proposed in §3 [P];
   single-temp cal cannot meet a Y ≪602 µV drift row [M].
3. Firmware cost is not the blocker [E]: 0 B (HPF-only) to
   ~420 B resident (FW subtract) vs 1,666 B reserve; RTL subtract
   is a freeze-sequencing decision, temp-comp is blocked on
   sensor/drift data [U].
4. Nothing here approves B151, changes tt σ FAIL, or closes
   fnoicor=1 / 20 mV. Owner decisions remain: B amendment + cold
   spec purpose/value; cal option (i)–(v); build-measurement
   budget if (ii)/(v) chosen.
