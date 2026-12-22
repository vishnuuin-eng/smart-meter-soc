# Other owner decisions pending — after offline12 / T19 stop (offline summary)

Sources: `continuous-offline12-SUMMARY.md`, `continuous-offline12-decisions/REPORT.md`
(supersedes offline11 decisions-a items 2–4 / decisions-b items 5–8 where they
overlap; offline11-only items 2a noise and 8 push retained below),
`continuous-offline11/SUMMARY.md`, `continuous-t19-exec/REPORT.md`.
`CURRENT_STATE.json` (updated offline8) and `NEXT_ACTION.md` (offline9/10 era)
are stale relative to offline11/12 — do not use their caps/next-action wording.
Nothing below is approved by silence. Each item is separately approvable;
approving one approves no other. Counting for every deck cap: every invocation
counts 1, pre-incremented, incl. failures/probes; contingency is
infrastructure/extraction only, never a result retry; unspent expires, no
carry-over; stop on first gate failure; no retrospective threshold edits.

## T19 stop — effect on these items (new since offline12)

T19 cap19 spent 3/19, contingency 0, 16 expire: deck 3 (TOL-2 ultra) ngspice
aborted `TRAN: Timestep too small … node "pb_fold"`; T1/T2 never evaluated,
T-B decks 4–19 not run. Infrastructure/numerical-convergence stop, **not** a
measured TOL-1 gate FAIL and not a pass of anything. Diagnostic only:
F5_hot m_max 0.344 µV at TOL-1 (vs 63.065 µV default), Q=673.6 µV >500
(MUST-FAIL control direction retained).
Consequence: **no tolerance bundle is qualified yet.** Offline12 fence rule
stands for every item below: each future deck manifest declares its tolerance
settings; comparison vs an anchor at different/undeclared tolerance =
**ABSTAIN**, never PASS/FAIL. Extraction-dependent gates (sigma screen SC/
offset vs C05 anchors; CHV extraction) can therefore ABSTAIN on that gate
even if their cap is approved, until a same-tolerance anchor exists.
T19 owner options (separate from "other decisions"): (a) stop — extraction
path closed, Phase B147 never on this path; (b) fresh bounded proposal for
TOL-2 convergence (new untested bundle, own proposal; no silent substitution/
tuning inside old cap); (c) T10 minimal re-scope — not recommended, does not
license Phase B. Unspent 16 do not carry over.

## Consolidated recommended caps (if each approved separately)

**OP 1 + screen 14 + CHV Phase 1 26 = 41 decks + 1 host build.** MC 0,
layout pilot 0 now (gated), foundry send 0 decks, AEIC live 0. OP-2 variant
⇒ 42 decks. All other recommended picks are cap 0 / paper decisions.

## 1. Foundry S1 / OP-1 — cap 1 deck (OP-0 cap 0 / OP-2 cap 2)
- Recommendation: **S1 private/NDA + OP-1 cap 1, OP before send.**
  Default/silence: **S4 do not send, OP cap 0.** Private draft/annex excluded
  from any push, always.
- Send gate exact: send iff all 10 OWNER_FILL fields complete **and** sheet
  signed; any remainder ⇒ STOP/S4. Fields: sender identity; recipient org +
  named contact/ticket route; customer/NDA status + confidentiality marking +
  NDA reference; reply deadline + escalation contact; volume/timeline
  disclosure level; PDK revision/model/simulator wording approved for
  disclosure; attachments approved; who sends + channel; reply handling +
  disposition owner; signature + date.
- OP-1: 1 deck tt/27 °C/3.3 V, per-device Id/Vgs/Vds, all 19 nominal
  devices. OP-2 cap 2 adds ss/125 °C/3.3 V (worst-k row). OP-0 cap 0 = gap
  declared / owner values. Manifest must declare corner/temp/VDD, tolerance
  actually used (fence), disclosure-approved PDK/simulator wording.
- Reply disposition pre-registered: k ≤ k_max on **every** required condition
  (min k_max 1.319582 ss/125 °C) ⇒ eligibility only, owner disposition
  separate, never automatic. Single multiplier/uncovered corner ⇒ ABSTAIN for
  uncovered, fnoicor=1 ≈78.7 dB FAIL stays visible. k > k_max anywhere
  required ⇒ not eligible; fallback ladder (guardband / chop fresh approval /
  spec disposition / test structures) unpriced, separate approval. No reply
  by owner deadline ⇒ escalate per OWNER_FILL or S4. Policy-A interim
  (fnoicor=0) unchanged either way. Alternatives retained: S3 staged,
  S5 intermediary, S2 public stripped variant only (never private pack).

## 2. Sigma policy / balanced screen — Stage 0 cap 0 + screen cap 14, MC 0
- Recommendation: **policy M-B** (MC entry only if σ_est ≤0.665 mV tt and
  ≤0.8835 mV cold = 5% margin; cold limit 0.93 mV is [P], owner ratifies or
  replaces) + Stage 0 cap 0 + screen cap 14. Default: no screen, no MC.
- Facts: C05 gate 5,337.40 µm², σtt 0.7202 / σcold 0.9543 mV, MC FAIL
  retained. Balanced +5% W/L gate 5,397.67 (spare 2.33), σtt est.
  0.6920–0.6946, σcold 0.9193–0.9206 ⇒ shortfall 27.0–29.6 µV tt /
  35.8–37.1 µV cold: **balanced alone does not enter MC under M-B**; screen
  tests realizability/PM/SC only, screen PASS grants no MC entry. MC
  (60 tt + 60 cold) separate later approval. Input-only gate 5,385.37
  (spare 14.63), σtt 0.6982–0.7001. Balanced f1 78.95 dB (6.05 dB short —
  growth does not disposition flicker).
- Variants: M-A bare-limit (admits balanced, ~56–57% fresh n=60 pass odds —
  coin flip); M-C robust σ≤0.628/0.835 ⇒ gate ≥5,612 µm² class (+212 over
  5,400 cap) or calibration/topology, price cap 0 first; M-D stop growth cap 0.
- Stage 0 cap 0 stop rules (before any deck): rounded-grid geometry declared,
  gate recomputed — **STOP at 0 spent if rounded gate >5,400 µm²** (L 1.8→1.90
  case = 5,400.40); unit-finger template (W 10→10.5 breaks 10 µm template);
  mirror 31.5/2.1 vs bias_gen replica 30/2 tracking; input vs bandgap servo
  OTA divergence; C05 anchors per condition from existing files (missing ⇒
  that gate ABSTAIN); cold 0.93 ratified/replaced; per-deck tolerance declared,
  SC/offset only vs same-tolerance anchor (fence — post-T19 this gate may
  ABSTAIN).
- Screen cap 14 = balanced + input-only × 6 conditions (tt/27, typ/125
  PM-min, ss/125, ff/−40, cold ss+V3.0+T−40, hot ff+V3.6+T125) = 12 enumerated
  + 2 infra contingency, 0 MC. Gates [P]: PM ≥28° (C05 min 28.32°, margin
  0.32°), SC ≤500 µV class (C05 cold anchor 432.5 µV), no systematic-offset
  regression vs C05 anchors, rounded gate ≤5,400 µm².

## 3. CHV topology / POR / diagnosis — Phase 0 cap 0 + Phase 1 cap 26
- Recommendation: **T1** single bandgap, real mirror to all 6 bias_gens
  (T3 shared bias_gen only as explicit area-vs-distribution-risk decision;
  gate saving ≈7.86 kµm², layout saving unknown, do not book) + **POR P1**
  + Phase 0/1 caps as above. Default: no diagnosis decks, startup signoff
  blocked. T2 per-channel real-fed; T4 supply-derived (loses bandgap tracking).
- Why: C05 chV overshoot @1 µs ramp typ 332.2 / ss 406.7 / ff 374.6 mV vs
  five-channel max 39.0/49.1/13.0 mV; ff residue 36.6 mV @100 µs, 29.0 @10 ms;
  controls F5 1,375 / candB 1,296 mV ss. Only Int1 bias_gen real-fed (five
  ideal 12 µA), no POR/bias_valid model ⇒ 406.7 mV is testbench-asymmetric,
  production overshoot unknown.
- P1 [P]: overshoot ≤50 mV all six channels at 1 µs/100 µs/10 ms ramps;
  `bias_valid` = all six nb within ±50 mV of final **and** vref in owner-set
  band for owner-set dwell; first valid conversion only after
  `por_released ∧ bias_valid`, earlier flagged invalid, never billed.
  P2 time-blanking-only rejected as sole criterion; P3 report-only cap 0,
  startup signoff stays blocked. Owner supplies unified POR fill (§5).
- Phase 0 cap 0: feed-topology audit; loading/decap inventory all six;
  **define reproduction anchor before decks** — production-faithful baseline
  is not the asymmetric 406.7 mV deck; undefined anchor ⇒ STOP at cap 0;
  tolerance declared per deck (124.6 µV-class shift = 0.25% of 50 mV limit,
  record anyway).
- Phase 1 cap 26 = 24 enumerated (configs a confirmed-topology all-real-loads
  +POR / b ideal-feed substitution / c bandgap alone full load / d ideal nb
  clamp probe × typ/ss/ff × 1 µs/100 µs) + 2 infra contingency. Stop: anchor
  not reproduced ⇒ measurement chain first; both probes remove <50% ⇒
  hypotheses exhausted, report negative, no fishing decks. Phase 2 fix
  screen 18 + Phase 3 verification 18 HOLD separate; any fix/adoption HOLD.

## 4. AFE boundary — planning frame cap 0; pilot gated, 0 now
- Recommendation: **5A expanded 1,650×266 µm (438.9 kµm²) as planning frame
  only, no fit claim** + **5D sign narrow D1/D2 scope**; 5E pilot HOLD.
  Default: keepout unchanged (330.0 gross / 297.0 usable), book 0, no pilot,
  no fit claim.
- Facts: R0 ledger 396.89 kµm²; favourable O1+O2 still misses gross by
  45.06–54.38. Only Int1 154×156 µm/ch drawn, rest abstract rects. 5A north
  +66 µm, 108.9 kµm² displaced (1.0% die / 3.5% SRAM / 10.5% logic). 5B
  stacked 1,100×432 net +145.2 vs keepout (+36.3 worse than 5A). 5C keep
  strip = ordering 66.89 gross / 99.89 usable cut programme, no identified
  cut (shelf overflows +175.5 µm east).
- 5A is not closure: slack vs R0 42.01 kµm²; unbooked upsides bandgap +65
  (75 allowance vs 75–140 range), REG bias row deficit 12.57–26.72, balanced
  layout growth 0.90–1.45. Min upside 13.47 fits slack; **max upside 93.17
  exceeds 5A by 51.16 kµm² ≈ +31.0 µm height**, still 43.14 after max D1/D2
  relief. Unknown rows can only grow it.
- D1/D2 5D: sign only narrow 1k pair-IN/reg-OUT relief (≤8.025 kµm² total;
  subtotal 1.47–6.42); unsigned ⇒ ABSTAIN, book 0. Sign removes an ABSTAIN,
  0 live, never closure. Variants: sign-reject / hold.
- Couplings: CHV T3 saving 7.86 kµm² unbooked; DFT scan 51.9 [31–124] kµm²
  competes with 108.9 displaced north area (placement unknown); sigma
  geometry moves layout 0.90–1.45.
- Pilot 5E [P]: 1 channel slice fully drawn + bandgap O6 parallel, ≤3
  DRC/LVS/PEX rounds, ≤12 extracted decks; gated behind KLayout
  privileged-install approval (still blocked) **and** sigma geometry choice.
  Default no pilot.

## 5. SEC / DFT / POR — fail-closed defaults + host build cap 1
17 state-changing command paths; unknowns ABSTAIN until picked; silence
changes nothing, spends 0.
- 6A channels: rec. declare explicitly; non-DLMS mutation channel gets
  IC+authz or hardware-disabled in field. Default: counter-reuse ABSTAIN.
- 6B MMIO: rec. T-07 FW-only, no MMIO; widen [11:8]=16 only after alias grep
  (0x4000_0800→metrology, 8/8 windows occupied) before freeze. Default ABSTAIN.
- 6C save engine: rec. HW commit sequencer (prepare A/B in FIELD_RUN,
  commit-marker only in WARN_SAVE, no overlay fetch); `cpu_run_save`
  exception contradicts FIELD_RUN-only, must be signed. Default: nobody can
  save in WARN_SAVE as written.
- 6D DFT: rec. P1 hard-lock unless field-return debug is a product
  requirement; chains 1/4/8 = 4/10/18 pins, shift 1.85/0.46/0.23 s/die, scan
  51.9 [31–124] kµm² [E]; chain count gated on pad budget [U] — do not commit
  8-chain before it. Default: test_en ABSTAIN fail-closed, no
  TEST_ACTIVE→FIELD_RUN.
- 6E POR: owner thresholds + safe-state; holdup anchor 833 µF → 1,666
  @derate 0.5 / 1,190 @0.7; save write 0.032–25.6 ms (800× spread gates even
  commit-only). Default: `por_window()` ABSTAIN on any null, no holdup claim.
- 6F SRAM test: decide with 6D; MBIST existence [U]; CPU-March 0.82–3.28 s
  destructive, virgin/P2-zeroized only. Default ABSTAIN DFT-5/7.
- Unified POR/CHV owner-fill (one form): POR rise/fall thresholds +
  hysteresis + dwell; brownout behaviour + relay safe state (hold-last vs
  disconnect); vref valid band; bias_valid dwell; max startup-time budget;
  save medium + recharge dwell; holdup derating. No values invented.
- **Host build 6G cap exactly 1 build**, sequenced **after** 6A/6B/6C picks
  (else measures wrong scope): authz + audit + key-change separate objects at
  production flags; per-object .text/.rodata, linker map, worst-case stack,
  table bytes vs **1,666 B reserve** (FW 14,718 / imem 16,384) with explicit
  headroom line. Sum >1,666 B ⇒ owner picks imem growth / ROM / feature cut;
  overlay escape barred (CRC-only ≠ authentication); no second build without
  re-approval. Default: no build, footprint ABSTAIN.

## 6. AEIC fixtures / kickback — cap 0 live, 0 registry mutation
- 7A rec.: adopt L1–L5 + Q8 + combined-error as regression gate in a *future
  RD slice*; **0 registry mutation now, RD-012 HOLD unchanged**, Python-3.13
  rerun / OP-47 / G0 separate. Default: local only, unregistered.
  (L1 phantom-credit, L2 bracket, L3 350-in-bias-row INFEASIBLE, L4 REG
  endpoint residual, L5 unknown-flag ABSTAIN, Q8 corner k_max 1.421 slow/27,
  1.408 typ/125, 1.319 slow/125, no corner ⇒ ABSTAIN; combined 30+30 vs
  50 µV = FAIL, no RSS credit; reason-code asserted.)
- 7C TOL1 [P] new: extraction tolerance fence fixture (124.6 µV default vs
  0.119–0.626 µV tight; undeclared/≠anchor tolerance ⇒ ABSTAIN; shift delta
  >50 µV budget, here 123.974, ⇒ declare numerical/model-region sensitivity
  and STOP extraction-dependent path pending redesign). Cap 0, registry
  mutation 0, proposal only — not adopted/registered. Post-T19 this is the
  defect class that stopped both Phase B and T19 qualification.
- 7B kickback: freeze on paper cap 0 — ΔV_allow (100 µV is [P], not spec),
  Cf2 tolerance (1 pF nominal), single-ended-into-Cf2 definition only
  (differential = ABSTAIN); Qmax = ΔV·Cf2 = 0.100 fC at 100 µV/1 pF.
  Measured Q unknown ⇒ headline ABSTAIN; 0.1 fC is declared-input arithmetic,
  never evidence. Live decks 0 now (C3 ≤30 separate approval). Default:
  unfrozen, evaluator unregistered arithmetic.

## 7. Offline11-only items still pending (not restated in offline12)
- **2a Noise / 20 mV product — rec. N1 cap 0**, also the default: 85 dB @
  20 mVpk not mandatory until owner supplies sensor/shunt + current-range
  trace; 20 mV FAIL retained visibly; design point stays 201 mVpk [P]; no
  gain-ranging design spend. Revisit trigger: trace supplied, or licensed/
  customer limit cites a low-current point. Risk: late gain stage is a
  freeze-visible architecture change. Variants: N2 mandatory + gain-ranging
  Stage 0 cap 0 (owner supplies trace; price G=16–20 preamp + overload
  characterisation, Stage 1 cap priced in Stage 0, separate approval);
  N3 mandatory amplitude, relaxed SNDR ≤72.77 dB ceiling owner-set with
  derivation, labelled spec disposition not an 85 dB pass, cap 0;
  N4 sensor scaling, cap 0 until sensor spec exists, cannot price today.
- **8 Push — rec./default 8A no push** until owner names scope. 8B one capped
  push: ≤1 push, ≤2 repos, preconditions first (owner names repos + commit
  range; manifest sha256 verified; private-exclusion grep = 0 hits for
  FOUNDRY_ANNEX_PRIVATE.md / FOUNDRY_DRAFT_PRIVATE.md / any private foundry
  material, excluded always; file count + HEAD recorded before/after and
  matched; ZIP/bundle/commit identical content with verifiable manifest else
  proof note). Stop: any mismatch/private hit ⇒ abort, 0 retry without
  re-approval. 8C recurring push not recommended (own schedule approval).
  Prior authorized push (smart 5144ccb, AEIC f3a0025, 161 files) authorizes
  nothing new.

## Unchanged gates / retained FAILs (none moved by offline11/12 or T19)
Adoption / architecture / freeze HOLD; F5 preferred research candidate,
candB fallback, REG C05 subject with MC FAIL retained (σtt 0.720 > 0.70);
fnoicor=1 ≈78.7 dB FAIL, 20 mV FAIL, B v2 Phase A FAIL, F6 FAIL, Phase B147
HOLD; limits 500/500/50 unchanged; Policy-A interim fnoicor=0; no AFE fit
claim; RD-012 HOLD, Python-3.13 rerun blocked on owner PC, OP-47 unresolved,
GF180 G0 pending, KLayout privileged install blocked, 3-hourly job paused;
routing not converged (259 viol @iter4 preserved, 231@iter5 unverified, do
not cite); RTL freeze candidate unsigned, A0 not launched; Master Plan
v1.1 / 18 sprints / SMIC180 MVP preserved; CPA unknown. PPA unchanged: die
3.3×3.3 mm, logic 1.037 mm², SRAM 3.109 mm², AFE 4.77 mW tt, FW 14,718 B
(1,666 B reserve).

## One-line reply format (each field independent)
`S1+OP1/OP0/OP2/S4 · N1/N2/N3/N4 · M-B/M-A/M-C/M-D + screen14/hold ·
T1/T2/T3/T4+P1 + CHV26/hold · 5A/5B/5C + 5D sign/hold + 5E hold ·
6A/6B/6C picks + 6D/6E/6F + 6G cap1/hold · 7A adopt-future/local + 7C TOL1 +
7B freeze/hold · 8A no-push / 8B capped-push scope`
Silence on any item = its default: HOLD / ABSTAIN / do-not-send / no-push,
0 spend, FAILs retained.
