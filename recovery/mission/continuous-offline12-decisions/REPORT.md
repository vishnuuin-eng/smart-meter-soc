# Offline12 decisions — prep packages ready for owner picks (2026-12-22)

**Offline only: 0 simulator/MC/build/layout/install/send/push/commit/registry/
freeze/route/scheduler.** Nothing approved, sent, run or pushed by this pack.
Sources: `continuous-next-mission/DECISION_SHEET.md`, offline11 SUMMARY +
decisions-a (items 2–4) + decisions-b (items 5–8),
`continuous-r-diagnostic-cap8-exec/REPORT.md`. Private foundry draft/annex not
opened, not copied, excluded from any push. F5 preferred research, candB
fallback, REG C05 subject (MC FAIL retained), adoption/architecture/freeze
HOLD, Master Plan v1.1/18 sprints/SMIC180 MVP preserved, CPA unknown.
Labels [M] measured/file · [D] derived · [E] estimate · [P] proposal ·
[U] unknown. Replay `python3 analysis.py`; tests
`python3 -m unittest test_offline12 -v`; machine form `results.json`.

**Advance vs offline11:** options are now executable prep packages — deck
manifests enumerated, Stage/Phase-0 cap-0 checklists with pre-deck stop
rules, reply-disposition branches, cross-item couplings priced, and the
diagnostic tolerance fence folded into every extraction-dependent item.
No spec invented: every threshold below is either sourced or [P]/owner-fill.

## Diagnostic integration (new input since offline11)

R diagnostic cap8: spent 7/8, deck8 not run, 1 expires, **G3 FAIL —
numerical/model-region sensitivity declared** [M]. The 124.6 µV even-step
shift vanishes under tightened tolerance (reltol=1e-5, abstol=1e-12,
vntol=1e-7, tran maxstep 0.1n): tight shift 0.626/0.503/0.335/0.119 µV.
Delta 123.974 µV [D] > 50 µV extraction budget. F6 FAIL retained, Phase
B147 HOLD, limits 500/500/50 unchanged, no verdict flips (F5_hot MUST-FAIL,
gated C05 evidence stands as measured), Option C/A′′ not licensed.

**Fence rule [P] applied to all items below:** every future deck manifest
declares its tolerance settings; a comparison against an anchor taken at
different or undeclared tolerance is **ABSTAIN**, never PASS/FAIL.

## 1. Foundry S1 / OP — ready to execute on signature

Recommended: **S1 private/NDA + OP-1 cap 1, OP before send** (complete pack,
no bounce-back for the OP gap). Default if silence: **S4 do not send, OP
cap 0**.

- Send gate (exact): send iff all 10 OWNER_FILL fields complete **and**
  sheet signed; any remainder ⇒ STOP/S4. Fields (names only, no values
  invented): sender identity; recipient org + named contact/ticket route;
  customer/NDA status + confidentiality marking + NDA reference; reply
  deadline + escalation contact; volume/timeline disclosure level; PDK
  revision/model/simulator wording approved for disclosure; attachments
  approved; who sends + channel; reply handling + disposition owner;
  signature + date.
- OP options (separate approval): OP-0 cap 0 (gap declared / owner values);
  **OP-1 cap 1** tt/27 °C/3.3 V per-device Id/Vgs/Vds, all 19 nominal
  devices; OP-2 cap 2 adds ss/125 °C/3.3 V (worst-k row). OP manifest must
  declare corner/temp/VDD, tolerance settings actually used (no silent
  default — diagnostic fence), and disclosure-approved PDK/simulator wording.
- Reply disposition (pre-registered): k ≤ k_max(condition) on **every**
  required condition (min k_max 1.319582 ss/125 °C [M]) ⇒ eligibility only,
  owner disposition separate, never automatic. Single multiplier or
  uncovered corner ⇒ ABSTAIN for uncovered conditions, f1 ≈78.7 dB FAIL
  stays visible. k > k_max anywhere required ⇒ not eligible; fallback ladder
  (guardband sizing / chop fresh approval / spec disposition / test
  structures) remains unpriced, separate approval. No reply by owner-set
  deadline ⇒ escalate per OWNER_FILL or S4; Policy-A interim (fnoicor=0)
  unchanged either way.
- Alternatives retained: S3 staged, S5 intermediary, S2 public stripped
  variant only (never the private pack).

> Approve S1 private/NDA + OP-1 cap 1 (OP before send). I will complete
> every OWNER_FILL and sign; send only at zero OWNER_FILL. Private
> draft/annex excluded from any push. No other channel/decks approved.
> (Variants: OP-0 cap 0 / OP-2 cap 2 / S4 do not send.)

## 2. Sigma margin / balanced screen — prep complete, MC not implied

Facts [M/E]: C05 gate 5,337.40 µm², σtt 0.7202 / σcold 0.9543 mV, MC FAIL
retained. Balanced +5% W/L: gate 5,397.67 (spare 2.33), σtt est.
0.6920–0.6946, σcold 0.9193–0.9206, f1 78.95 dB (6.05 dB short — growth
does not disposition flicker). Input-only: gate 5,385.37 (spare 14.63),
σtt 0.6982–0.7001. Cold limit 0.93 mV is [P] unratified.

- Policy: **M-B recommended** — MC entry only if σ_est ≤0.665 mV tt and
  ≤0.8835 mV cold (5% margin). Balanced shortfall **27.0–29.6 µV tt /
  35.8–37.1 µV cold [D] ⇒ balanced alone does not enter MC under M-B.**
  M-A bare-limit admits it on arithmetic with ~56–57% fresh n=60 pass odds
  [E] (coin flip). M-C robust σ≤0.628/0.835 implies gate ≥5,612 µm² class
  (+212 over 5,400 cap) or calibration/topology — price cap 0 first.
  M-D stop growth cap 0.
- **Key clarification:** the deterministic screen tests realizability/PM/SC
  only. A screen PASS grants **no** MC entry under M-B; MC (60 tt + 60 cold)
  stays a separate later approval for a variant meeting the chosen policy.
- Stage 0 cap 0 (before any deck, stop rules): rounded-grid geometry
  declared and gate recomputed on it — **STOP at 0 spent if rounded gate
  >5,400 µm²** (L 1.8→1.90 µm rounding case = 5,400.40 [M]); unit-finger
  template check (W 10→10.5 µm breaks 10 µm template); mirror 31.5/2.1 vs
  bias_gen replica 30/2 tracking disposition; input vs bandgap servo OTA
  divergence disposition; C05 anchors for every screen condition extracted
  from existing files (missing anchor ⇒ that gate ABSTAIN, not assumed);
  cold 0.93 mV ratified or replaced; per-deck tolerance declared, SC/offset
  compared only vs same-tolerance anchor (diagnostic fence).
- Stage 1 screen **cap 14** = balanced + input-only × 6 conditions
  (tt/27, typ/125 PM-min, ss/125, ff/−40, cold ss+V3.0+T−40,
  hot ff+V3.6+T125) = 12 enumerated in `results.json` + 2 infra
  contingency, **0 MC**. Gates [P]: PM ≥28° (C05 min 28.32°, margin 0.32°),
  SC ≤500 µV class (C05 cold anchor 432.5 µV), no systematic-offset
  regression vs C05 anchors, rounded gate ≤5,400 µm².
- Default if silence: no screen, no MC.

> Approve sigma policy M-B (entry ≤0.665/≤0.8835 mV; cold limit 0.93
> [ratified / replaced by ___]) + Stage-0 cap 0 + balanced/input-only
> screen cap 14 (12+2), 0 MC, gates/counting as stated. MC separate later.
> (Variants: M-A / M-C price-first cap 0 / M-D stop cap 0.)

## 3. CHV topology / POR — Phase 0/1 manifest ready

Facts [M]: C05 chV overshoot @1 µs ramp typ 332.2 / **ss 406.7** / ff
374.6 mV vs five-channel max 39.0/49.1/13.0 mV; ff residue 36.6 mV
@100 µs, 29.0 mV @10 ms; controls F5 1,375 / candB 1,296 mV ss. Only
Int1's bias_gen is real-fed in the deck (five ideal 12 µA), no POR/
bias_valid model ⇒ **406.7 mV is testbench-asymmetric; production
overshoot [U]**; prior 24-deck diagnosis not returned as-is.

- Topology (owner confirms production intent): T1 single bandgap, real
  mirror to all 6 bias_gens; T2 per-channel real-fed; T3 one shared
  bias_gen distributing nb/pb (gate saving ≈7.86 kµm² [D] = 14–17% of the
  favourable AFE residual [D]; layout saving [U], **do not book**;
  distribution/gradient/single-point [U]); T4 supply-derived feed (loses
  bandgap tracking [U]). Recommendation T1, or T3 only as an explicit
  area-vs-distribution-risk decision.
- POR **P1 recommended [P]**: overshoot ≤50 mV all six channels at
  1 µs/100 µs/10 ms ramps; `bias_valid` = all six nb within ±50 mV of
  final **and** vref in owner-set band for owner-set dwell; first valid
  conversion only after `por_released ∧ bias_valid`, earlier conversions
  flagged invalid, never billed. P2 time-blanking-only rejected as sole
  criterion (ff residue survives slow ramps). P3 report-only cap 0,
  startup signoff stays blocked.
- Phase 0 cap 0: feed-topology audit; loading/decap inventory all six;
  **define the reproduction anchor before decks** — a production-faithful
  baseline is not the asymmetric 406.7 mV deck, so if the anchor is
  undefined, STOP at cap 0 (this ambiguity is now an explicit gate, not
  discovered mid-spend); extraction tolerance declared per deck
  (124.6 µV-class numerical shift = 0.25% of the 50 mV limit [D] — record
  anyway).
- Phase 1 **cap 26** = 24 enumerated decks (configs a confirmed-topology
  all-real-loads+POR / b ideal-feed substitution / c bandgap alone full
  load / d ideal nb clamp probe × typ/ss/ff × 1 µs/100 µs) + 2 infra
  contingency. Stop: anchor not reproduced ⇒ measurement chain first; both
  probes remove <50% ⇒ hypotheses exhausted, report negative, no fishing
  decks. Phase 2 fix screen 18 + Phase 3 verification 18 HOLD separate;
  any fix/adoption HOLD.
- Default if silence: no diagnosis decks, startup signoff blocked.

> Approve CHV topology T[1/2/3/4] + POR P1 as stated; I will supply the
> unified POR owner-fill (§5). Approve Phase 0 cap 0 + Phase 1 cap 26
> (24+2), counting/stop as stated. Phase 2/3 and fix/adoption HOLD.

## 4. AFE boundary — planning frame with priced upside scenarios

Facts [M/E]: R0 ledger 396.89 kµm² vs gross keepout 330.0 / usable 297.0;
favourable O1+O2 still misses gross by 45.06–54.38. Only Int1 154×156 µm/ch
drawn; rest abstract rects. **No fit claim under any option.**

- **5A expanded 1,650×266 (438.9 kµm²) recommended as planning frame
  only**: north +66 µm, 108.9 kµm² displaced (1.0% die / 3.5% SRAM /
  10.5% logic [M]). 5B stacked 1,100×432 net +145.2 vs keepout (+36.3
  worse than 5A). 5C keep strip = ordering a 66.89 gross / 99.89 usable
  cut programme with no identified cut (shelf overflows +175.5 µm east).
- Scenario arithmetic [D] (new): 5A slack vs R0 = 42.01 kµm². Unbooked
  upsides — bandgap +65 (75 allowance vs 75–140 planning range), REG bias
  row deficit 12.57–26.72, balanced layout growth 0.90–1.45 [E]. Minimum
  upside (bias-low + balanced-low) 13.47 fits the slack; **maximum upside
  93.17 exceeds 5A by 51.16 kµm² ≈ +31.0 µm height at 1,650 width**, and
  still by 43.14 even after maximum D1/D2 relief. [U] rows can only grow
  it. Conclusion: 5A is a frame to plan against, not closure.
- D1/D2 (5D): sign only the narrow 1k pair-IN/reg-OUT relief scope
  (≤8.025 kµm² total); unsigned ⇒ ABSTAIN, book 0. Recommendation sign
  narrow scope (removes an ABSTAIN, 0 live), never presented as closure.
- Couplings: CHV T3 gate saving 7.86 kµm² (layout [U] unbooked); DFT scan
  51.9 [31–124] kµm² [E] competes with the 108.9 displaced north area
  (placement [U]); sigma geometry choice moves layout 0.90–1.45.
- Pilot (5E) [P]: 1 channel slice drawn fully + bandgap O6 parallel,
  ≤3 DRC/LVS/PEX rounds, ≤12 extracted decks; gated behind KLayout
  privileged-install approval (still blocked) **and** Item-2 geometry
  choice. Default no pilot.
- Default if silence: keepout unchanged, book 0, no pilot, no fit claim.

> Approve 5A expanded as planning frame only (no fit claim) + 5D narrow
> D1/D2 signing; 5E pilot HOLD behind KLayout + sigma geometry.
> (Variants: 5B / 5C cut programme / 5D reject-or-hold.)

## 5. SEC / DFT / POR — fail-closed defaults, one unified owner-fill

17 state-changing command paths [M]; unknowns ABSTAIN until picked.
Defaults are fail-closed; silence changes nothing and spends 0.

| Pick | Recommendation | Default (silence) |
|---|---|---|
| 6A channels | declare explicitly; non-DLMS mutation channel gets IC+authz or hardware-disabled in field | counter-reuse ABSTAIN |
| 6B MMIO | T-07 FW-only, no MMIO; widen [11:8]=16 only after alias grep (0x4000_0800→metrology, 8/8 windows occupied) before freeze | ABSTAIN |
| 6C save engine | HW commit sequencer (prepare A/B in FIELD_RUN, commit-marker only in WARN_SAVE, no overlay fetch); `cpu_run_save` exception contradicts FIELD_RUN-only and must be signed | nobody can save in WARN_SAVE as written |
| 6D DFT | P1 hard-lock unless field-return debug is a product requirement; chains 1/4/8 = 4/10/18 pins, shift 1.85/0.46/0.23 s/die, scan 51.9 [31–124] kµm² [E]; chain count gated on pad budget [U] — do not commit 8-chain before it | test_en ABSTAIN fail-closed, no TEST_ACTIVE→FIELD_RUN |
| 6E POR | owner thresholds + safe-state (below); holdup anchor 833 µF → 1,666 @derate 0.5 / 1,190 @0.7; save write 0.032–25.6 ms (800× spread gates even commit-only) | `por_window()` ABSTAIN on any null, no holdup claim |
| 6F SRAM test | decide with 6D; MBIST existence [U]; CPU-March 0.82–3.28 s destructive, virgin/P2-zeroized only | ABSTAIN DFT-5/7 |

**Unified POR/CHV owner-fill (one form, asked once):** POR rise/fall
thresholds + hysteresis + dwell; brownout behaviour + relay safe state
(hold-last vs disconnect); vref valid band; bias_valid dwell; max
startup-time budget; save medium + recharge dwell; holdup derating.
No values invented here.

**Host build 6G [P] cap exactly 1 build**, sequenced **after** 6A/6B/6C
picks (else it measures the wrong scope): authz + audit + key-change as
separate objects at production flags; per-object .text/.rodata, linker
map, worst-case stack, table bytes vs **1,666 B reserve** (FW 14,718 /
imem 16,384) with explicit headroom line. Sum >1,666 B ⇒ owner picks imem
growth / ROM / feature cut; overlay escape barred (CRC-only ≠
authentication); no second build without re-approval. Default: no build,
footprint ABSTAIN.

> Approve 6A [channels] + 6B FW-only + 6C HW-commit + 6G host build cap 1
> after picks, gates as stated. 6D/6E/6F picks: [P1/P2+chains /
> owner-fill values / with 6D] or hold fail-closed.

## 6. AEIC fixtures — adoption manifest + new TOL1 proposal

Ready [M]: L1 phantom-credit, L2 bracket, L3 350-in-bias-row INFEASIBLE,
L4 REG endpoint residual, L5 unknown-flag ABSTAIN, Q8 corner (k_max 1.421
slow/27, 1.408 typ/125, 1.319 slow/125; no corner ⇒ ABSTAIN),
combined-error (30+30 vs 50 µV budget = FAIL, no RSS credit), comparator
kickback ABSTAIN. Reason-code asserted (wrong-reason mutant still fails).

- **7A recommended:** adopt L1–L5+Q8+combined as regression gate in a
  *future RD slice*; **0 registry mutation now, RD-012 HOLD unchanged**,
  Python-3.13 rerun / OP-47 / G0 separate. Default: local only,
  unregistered.
- **7C new fixture proposal TOL1 [P]** (from diagnostic G3): extraction
  tolerance fence — inputs shift 124.6 µV default vs 0.119–0.626 µV tight
  [M]; rule: tolerance undeclared or ≠ anchor tolerance ⇒ ABSTAIN; shift
  delta >50 µV extraction budget (here 123.974 [D]) ⇒ declare
  numerical/model-region sensitivity and STOP the extraction-dependent
  path pending redesign. Cap 0 now, registry mutation 0, proposal only —
  not adopted, not registered, encodes the exact defect that stopped
  Phase B.
- **7B kickback:** freeze on paper cap 0 — ΔV_allow (100 µV is [P], not
  spec), Cf2 tolerance (1 pF nominal [M]), single-ended-into-Cf2 definition
  only (differential = ABSTAIN [U]); Qmax = ΔV·Cf2 = 0.100 fC at
  100 µV/1 pF (table in offline11-B). Measured Q [U] ⇒ headline ABSTAIN;
  0.1 fC boundary is declared-input arithmetic, never evidence. Live decks
  0 now (C3 ≤30 separate approval). Default: unfrozen, evaluator stays
  unregistered arithmetic.

> Approve 7A adopt-in-future-RD-slice (0 registry now, RD-012 HOLD) + 7C
> TOL1 as proposal for that slice + 7B paper freeze [ΔV/Cf2-tol/definition],
> live cap 0. (Variants: local-only / reject.)

## Consolidated caps and defaults

If every recommended item were approved **separately**: OP 1 + screen 14 +
CHV Phase 1 26 = **41 decks + 1 host build**; MC 0, layout pilot 0 now
(gated), foundry send 0 decks, AEIC live 0. OP-2 variant ⇒ 42 decks.
Counting rule for all caps: every invocation counts 1, pre-incremented,
including failures/probes; contingency is infrastructure/extraction only,
never a result retry; unspent expires, no carry-over (diagnostic's 1
unspent already expired); stop on first gate failure; no retrospective
threshold edits. Approving one item approves no other.

**Silence on any item = its default: HOLD / ABSTAIN / do-not-send /
no-push, 0 spend, FAILs retained** (fnoicor=1 ~78.7 dB, 20 mV, C05 MC
σtt 0.720>0.70, B v2 Phase A, F6), F5 research / candB fallback, adoption/
freeze HOLD, private foundry excluded from any push.

One-line reply format (each field independent):
`S1+OP1/OP0/OP2/S4 · M-B/M-A/M-C/M-D + screen14/hold · T1/T2/T3/T4+P1 +
CHV26/hold · 5A/5B/5C + 5D sign/hold + 5E hold · 6A/6B/6C picks + 6D/6E/6F
+ 6G cap1/hold · 7A adopt-future/local + 7C TOL1 + 7B freeze/hold`
