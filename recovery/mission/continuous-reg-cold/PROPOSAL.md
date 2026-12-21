# REG cold-compensation / W>120 / servo campaign — PROPOSAL ONLY

**Status: offline proposal. No ngspice/live run under this document, no
sizing adopted, nothing pushed. Execution needs a new owner approval
naming the cap below. F5 = preferred research candidate, candB =
fallback, production adoption HOLD — unchanged. fnoicor=1 (≈78.8 dB)
and 20 mV (≈67.9 dB) FAIL retained for every variant; no arm here
closes either. AZ60/blind18 remain unapproved and untouched.**

**Prior budget: do not spend the remaining 132.** The REG recentring
campaign stopped at ledger 116/248 with Phase-4 MC (120) unspent per
the G2 stop rule. Those 132 invocations expire with that campaign;
this proposal is a new, separately approved cap (below), not a
drawdown of the 132 and not a reuse of its unspent MC pool.

Sources: `../CONTINUOUS_REG_G2_REPORT_2026-12-21.md`,
`../reg-recentring/REPORT_FINAL.md`, `../reg-recentring/results.json`,
`../continuous-next/REG_RECENTRING_PROPOSAL.md` (acceptance origin).

## 0. Clarification: "+40" vs −40 °C

Owner text "+40" is treated as a likely typo. The verified evidence
row is **ss + VDD 3.0 V + T −40 °C: SC error 637.2 µV > 500 µV FAIL**
(nb 1.897 V). No +40 °C row exists in the evidence; the hot rows pass
(ss+V3.0+T125 110.1 µV, ff+V3.6+T125 140.9 µV). This campaign targets
the −40 °C row. If +40 °C was meant literally, that is a different,
currently passing-by-interpolation condition and this proposal should
not be approved as written.

## 1. Mechanism — nb cold over-tracking (measured, W120)

REG nb is a two-diode NMOS stack (`Xmbncs` 120/4 replica cascode on
`Xmbnref` 22/7.9 fold reference, fed by PFET current source `Xsrcn`):
nb = Vgs_ref + Vgs_casc-replica. Both Vth terms rise cold, so nb has
≈ **−1.29 mV/K** tempco at every corner:

| corner | nb @−40 °C | nb @27 °C | nb @125 °C | cold rise vs 27 °C |
|---|---:|---:|---:|---:|
| tt | 1.671 | 1.583 | 1.456 | +88 mV |
| ss | **1.897** | 1.811 | 1.689 | **+86 mV** |
| ff | 1.445 | 1.354 | 1.223 | +91 mV |

Failure chain at ss+V3.0+T−40 (all measured): nb 1.897 V drives the
OTA NMOS cascode gate high while the PMOS mirror stack runs out of
headroom at 3.0 V (output held 1.65 V > VDD/2); na collapses to
0.652 V, nd1 0.635 V, **na−nd1 = 17.9 mV**, worst sat margin
−309.9 mV, quasi-static gain collapse, SC dx error **637.2 µV**.
At ss+T−40/3.3 V the same nb gives na−nd1 67.9 mV and SC 24.8 µV
PASS — it is the cold-nb × low-VDD interaction, not cold alone.
At ss+V3.0/27 °C: nb 1.811 V, na−nd1 34.2 mV, SC 412.4 µV (≤450
binding target, PASS). Empirical sensitivity between those two rows:
ΔSC/Δnb ≈ +225 µV/+86 mV ≈ **2.6 µV/mV** [E, confounded by mobility/
headroom change with T; used only for arm ranking]. To reach the
unchanged ≤450 µV binding target on the cold row needs ≈ **−72 mV
of nb at ss/−40 °C** (or an equivalent na−nd1 recovery); ≤500 µV
needs ≈ −53 mV. A linear tempco flattening anchored at 27 °C is the
wrong shape: it would raise hot nb by up to +127 mV at 125 °C and
endanger the currently-passing hot binding rows (110–141 µV).
Preferred shapes, in order: (i) cold-selective nb ceiling/clamp,
(ii) global nb level shift down with ff-hot cascode saturation
verified, (iii) true servo on na−nd1. Widening the replica alone is
quantitatively too weak (next section).

Attribution caveat retained: no identical-condition F5/candB
ss+V3.0+T−40 control row exists yet, so "REG cold over-tracking" is
mechanism-consistent (nb 1.897 V, na−nd1 17.9 mV) but not yet
control-proven. Phase 2 of this proposal fills exactly that row.

## 2. Options — analytic estimates [E], no decks spent

Baseline REG W120: gate area 5,347 µm² (cap 5,400; headroom 53 µm²),
power tt 0.5148 mW (cap 0.5323; headroom 17.5 µW ≈ 5.3 µA @3.3 V),
PM min 28.57°, SNDR f0 87.89/87.44/88.32 dB tt/ss/ff, bias noise
≈67/66 µV. Area law from prior proposal: 5,107 + 40·(m−6) µm².
nb(W) fit from measured W90–120 grid, nb ≈ a + b/√m (ss: a=1.689,
b=0.423 V; tt/ff b=0.404 V) — the replica Vov is only ≈122 mV at
W120, which is why W is a weak lever.

| Arm | Exact change vs W120 | Δnb ss est. | SC cold est. | Area µm² | Power tt est. | PM / noise est. | Startup est. | Verdict [E] |
|---|---|---:|---:|---:|---|---|---|---|
| W135 | `Xmbncs` 9u×15 (finger change; 13.5×10u not integer-finger) | −7 mV | ≈619 µV FAIL | 5,407 **>cap** | 0.5148 | PM ≈28.6°, noise ≈unchanged | nb cap +12% on that device; Cnb 2 pF dominates | Diagnostic only |
| W150 | `Xmbncs` 10u×15 | −13 mV | ≈603 µV FAIL | 5,467 **>cap** | 0.5148 | as above | as above | Diagnostic only |
| W180 | `Xmbncs` 10u×18 | −22 mV | ≈580 µV FAIL | 5,587 **>cap** | 0.5148 | as above | as above | Bounding diagnostic |
| T1 diode-tempco | `Xmbnref` m2→m1 (11/7.9, Vov_ref ↑, PTAT Vov slope ↑) + `Xmbncs` W180 to re-centre level | level ≈0±20 mV, slope −1.29→≈−1.0 mV/K, cold −15…−25 mV vs W120 | ≈575–600 µV FAIL | 5,347−87+240=5,500 **>cap** | 0.5148 | PM ≈unchanged; nb noise ↑ (ref gm ↓) | unchanged class | Diagnostic; predicted insufficient + over area |
| **C05 current scaling** | `Xsrcn` PFET 10/2→5/2 (nb-stack current ≈×0.5; OTA fold/tail branches untouched) | **−70…−95 mV all T** (Vov_stack ≈320 mV ×(1−1/√2)) | **≈390–460 µV** | 5,337 ✓ | **≈0.499 mW** (−≈5 µA branch) | PM ≈28.6° (OTA bias unchanged); nb noise ↑ ~×1.2–1.4 (stack gm ↓), still ≪209 µV F5 limit est.; Δnb/ΔVDD may worsen, screened | nb final lower; five-channel overshoot ↓; chV unchanged (see §4) | **Leading arm**; risk = ff+T125 nb ≈1.13–1.15 V cascode saturation — screened explicitly |
| **CLAMP cold shunt** | Soft-clamp parallel stack: `Mcl1` nb/nb/ncl/vss 10/2 m2 (bulk=vss ⇒ body-effect threshold offset, cold-selective) + `Mcl2` ncl/ncl/vss/vss 11/4 m1; area offset `Xmbpcs` m12→m11 | cold ss −40…−90 mV, tt/ff ≈0 (shunt sub-threshold warm) | ≈400–530 µV (widest uncertainty) | 5,347+84−40=5,391 ✓ | ≈0.5148 (shunt diverts fixed `Xsrcn` current; no new branch) | PM ≈unchanged; shunt noise injects into nb — bias-noise screen row gates it; pb_cascp ↓ est. 5–15 mV from m11 offset, legacy-consumer reported | clamp also caps nb overshoot on five channels; chV unchanged | **Second arm**; risk = selectivity/power of shunt at ss cold vs tt leakage |
| SERVO opamp-regulated | Shared replica branch (fold+cascode+mirror replica) + 5T error amp driving common nb to hold replica na−nd1 ≈160 mV; per-OTA servo ×6 explicitly excluded | nb whatever PVT requires; na−nd1 held by loop | ≈10–150 µV if loop stable (best) | **+600…900 ⇒ ≈5,950–6,250 >cap** | **+15…40 µA ⇒ 0.564–0.647 mW >cap** | Loop PM vs Cnb 2 pF + 6-OTA nb load unproven; amp noise/offset → nb (offset ⇒ na−nd1 error 1:1); PSRR set by loop | Latch/overshoot risk highest; needs startup state proof every ramp | **Conditional only**: decks spent only if owner pre-amends area+power caps in the approval text; otherwise 10 decks expire unspent |

Notes: (a) W135/150/180 and T1 are included as cheap falsification
arms so "W>120" is closed with evidence, not argument; under
unchanged caps they are **not selectable** (area) even if SC surprised.
(b) No combo arm is pre-registered: if no arm is eligible at G1, the
campaign stops — combining knobs post-hoc is a new proposal.
(c) Current-scaling ×2 (nb ↑) and ref-diode enlargement (area +174 µm²
for −58 mV) were considered and rejected analytically: wrong direction
/ over area cap respectively.

## 3. F5 comparison — GO / HOLD

| | F5 (preferred research) | candB (fallback) | REG W120 | REG + C05/CLAMP est. | REG + SERVO est. |
|---|---|---|---|---|---|
| Power tt | 0.512 mW | ≈0.515 mW | 0.5148 mW | ≈0.499 / 0.5148 mW | 0.564–0.647 mW |
| Gate area OTA+bias | 4,474 µm² **+ Rnb/Rpb layout excluded** (est. 4–50 kµm² pair) | 6,240 µm² + resistors excl. | 5,347 µm² complete, no resistor | 5,337 / 5,391 µm² complete | ≈5,950–6,250 µm² complete |
| SC ss+V3.0 / ss+T−40 | 7.1 / 11.0 µV | 223.4 / 142.1 µV | 412.4 / 24.8 µV | screened | screened |
| SC ss+V3.0+T−40 | **not measured** | **not measured** | **637.2 FAIL** | est. §2 | est. §2 |
| Tolerance failure class | R−20% ff+V3.6 FAIL (≈1992 µV class) | R+20% 795.1, R−20% ≈2856 µV FAIL | mirror ±10% max 450.6 µV PASS; resistor class deleted | same class, re-screened in reverify | same + loop/offset class |
| Δnb/ΔVDD | ≈0.989 (supply-tracking) | ≈0.99 | 0.00148 | screened | loop-set |
| Complexity | Low (resistor bias) | Low | Medium (replica) | Medium (one-device / shunt change) | High (loop, startup, matching) |

**Recommendation: GO** this bounded campaign (screen + controls first,
gates before reverify/MC); **HOLD** adoption of any arm, **HOLD**
servo unless caps are amended first, **HOLD** F5-as-production (its
resistor-tolerance FAIL is a production risk, not a research defect —
F5 stays preferred research candidate and the fallback if this
campaign fails). REG's prize remains deleting the resistor-tolerance
and supply-tracking classes at complete-accounted area below candB;
that prize is worth one bounded campaign, not an open-ended one.

## 4. Startup overshoot + nb-spread — root cause and disposition

**Startup (measured W120):** 1 µs ramp chV nb overshoot 380–456 mV
(tt 429, ss 456, ff 380) vs ≤50 mV acceptance; other five channels
16–36 mV PASS; finals in-window, no latch; 100 µs/10 ms ramps
<0.4 mV. Root cause is **not the REG replica**: chV is the
bandgap-fed channel, and on a fast ramp vref itself overshoots to
2.56 V (tt; final 1.216 V) with chV pb to 2.22 V — the bandgap
startup transient feeds chV bias directly, while the five
supply-fed replica channels settle cleanly. No nb-sizing arm in §2
fixes chV; C05/CLAMP only lower/cap the other five. Identical
F5/candB 1 µs startup rows were never run, so variant attribution is
also unproven — Phase 2 fills them (6 decks).

**nb spread (measured W120):** afe3 temp rows 37.8–75.4 mV vs ≤5 mV
acceptance; nominal tt/ss/ff 0.47/0.98/2.04 mV PASS, ss+V3.0
3.86 mV PASS, ff+V3.6 8.13 mV FAIL. The spread is chV-vs-rest
(ss+T−40: chV nb 1.857 vs 1.897 V others): bandgap-fed chV current
tempco ≠ supply-fed replica current tempco. Controls fail worse
(F5/candB nominal 35–48 mV), so this is a contract-scope/architecture
issue, not REG-specific. All-six worst sat margin was >0 in every
afe3 row (min +80 mV ss+V3.0), i.e. chV deviation has not produced a
saturation failure.

**Disposition — owner gate G0, decide before approving spend.**
Either (i) approve scope wording: spread gated on the five
supply-fed channels ≤5 mV + chV deviation reported + all-six sat>0
gated; startup overshoot gated on five channels ≤50 mV + all-six
final-in-window/no-latch gated + chV overshoot reported with its
bandgap root cause — with a separate bandgap-startup/chV-feed fix
tracked as its own workstream; or (ii) keep acceptance as written,
in which case this campaign is **predicted G2 FAIL on chV rows
regardless of the cold fix**, MC will not be spent, and approving
beyond Phase 1+2 (screen+controls, 49 decks) is not recommended.
This proposal does not silently relax either row.

## 5. The single exact cap

### **257 ngspice invocations maximum, contingency and conditional servo included; 247 if servo caps are not amended.**

Counting rule unchanged: every ngspice process = 1, including
failures, repeats, controls, each MC draw, and 1 preflight
`--version` if run (charged to contingency). Combined `.op`+`.tran` /
`.op`+`.ac`+`.noise` decks count 1 and must extract all metric sets.
Deck generation/analytics/hashing = 0. Wall-clock stop 4 h; cap binds
first. Unspent decks expire; no carry-over to AZ/CDS/layout/MC-elsewhere.
**The prior campaign's remaining 132 are not part of this cap.**

| Phase | Work | Invocations |
|---|---|---:|
| 0 | Offline: freeze templates/hashes vs reg-recentring manifest, P1-exact rst pulse template (the corrected harness — flawed-template decks are void), pre-register arms/rows/seeds/acceptance (§6), G0 disposition recorded | 0 |
| 1 | Screen 6 arms {W135, W150, W180, T1, C05, CLAMP} × 6 decks: SC ss+V3.0+T−40, ss+V3.0, ff+V3.6+T125, tt; AC tt; PSRR+bias-noise tt combined | **36** |
| 1S | SERVO screen, **only if** G0 approval text amends area+power caps: 6 screen decks as Phase 1 + 3 loop-stability AC (tt/ss/ff, loop gain/PM) + 1 startup 1 µs tt | **10 conditional** |
| 2 | Identical-condition controls + anchor (§7) | **13** |
| 3 | Full reverify of selected arm only (fresh decks; Phase-1 rows reused as evidence) | **66** |
| 4 | Individual-deck mismatch MC, N=60 tt + N=60 ss+V3.0+T−40 | **120** |
| 5 | Contingency inside cap: ≤4 Phases 1–3, ≤8 MC; infrastructure/extraction failure only, never a disliked result, never a new arm/row/threshold | **12** |
| | **Total maximum** | **257** (247 without 1S) |

36+10+13+66+120+12 = 257. Expected spend on a failure path is far
less: G1 failure stops at ≤49 (+10 servo if approved); G2 failure
stops before the 120 MC decks.

## 6. Acceptance — unchanged limits, margin targets stated

Limits are the P1/recentring limits, not relaxed. Clarified scopes
already owner-approved 2026-12-21 are carried verbatim: sat>0 gated
on nominal tt/ss/ff VDD 3.3 OP rows (ss+V3.0 follower sat reported,
not gated); vcm ±5 mV of VDD/2 on V3.0/V3.6 rows, of 1.650 V at
3.3 V; vref ±5 mV of 1.216 V; comparator pb_t1/t2 ±10 mV nominal.
chV startup/nb-spread scope is G0 (§4) — unchanged unless owner
approves wording (i).

| Metric | Acceptance (must) | Margin target |
|---|---|---|
| Int1 SC dx err, every deterministic row (19 rows) | ≤500 µV | **≤450 µV binding rows** (ss+V3.0, ff+V3.6, ss+V3.0+T−40, ss+V3.0+T125, ff+V3.6+T125, ff+V3.6+T−40); ≤250 µV other rows |
| Int2 residual (5 rows) | ≤500 µV | ≤250 µV |
| PM every AC row (9) | ≥28° | ≥30° tt |
| Gain/GBW tt | report; GBW ±10% of F5 tt 24.97 MHz | — |
| SNDR 201 mV fnoicor=0 tt/ss/ff | ≥85 dB each | ≥87 dB tt |
| SNDR fnoicor=1 / 20 mV | dual-report, FAIL retained | — |
| Power tt OTA+bias | ≤0.5323 mW | ≤0.52 mW |
| Gate area OTA+bias complete | ≤5,400 µm² and ≤candB 6,240 µm² | — |
| Worst sat margin all six, every afe3 row | >0 mV | ≥+100 mV |
| na−nd1 ss nominal | >0, report | ≥150 mV |
| nb spread per afe3 row | ≤5 mV (scope per G0) | — |
| vcm/vref, comparator | as clarified above | — |
| Tolerance mirror ±10% SC | ≤500 µV | ≤450 µV |
| Δnb/ΔVDD @100 Hz | ≤0.01 | — |
| Output PSRR tt 100 Hz/10 kHz/1 MHz | ≥F5−3 dB each | — |
| Bias noise nb/pb tt | ≤F5 tt 209.3/116.7 µV | — |
| Startup 9 decks | no latch; finals ±50 mV of OP; overshoot ≤final+50 mV (scope per G0) | — |
| MC tt offset σ (N=60) | ≤0.70 mV | ≤0.61 mV |
| MC tt nb | mean±3σ in [1.40, 1.85] V — **re-centre window for selected arm at Phase 0 if C05/CLAMP shifts nb, owner-noted, width unchanged** | — |
| MC ss+V3.0+T−40 SC (N=60) | max60 ≤500 µV **and** mean+3σ ≤500 µV | mean+3σ ≤450 µV |

MC row change disclosed: prior proposal put MC on ss+V3.0; the
binding row is now ss+V3.0+T−40, so MC moves there with thresholds
unchanged. ss+V3.0 remains a deterministic ≤450 µV binding row.
At a screened cold nominal of e.g. 430 µV, mean+3σ≤500 requires
SC σ ≲23 µV — unmeasured, which is what Phase 4 buys. max≤500 but
mean+3σ>500 ⇒ CONDITIONAL at best, adoption blocked.

## 7. Deck matrix detail

**Phase 1 screen (36 = 6 arms × 6).** Per arm: SC `.op`+`.tran`
ss+V3.0+T−40 (the failing row), ss+V3.0 (prior binding), ff+V3.6+T125
(hot binding; C05 ff-hot risk row), tt (power/area/sat anchor);
AC `.op`+`.ac` tt (PM/gain/GBW); PSRR+bias-noise tt combined
(Δnb/ΔVDD, nb/pb onoise — CLAMP/C05 noise risk). Extract nb, na−nd1,
sat, idd/power, dx err every SC deck.
**Gate G1 selection, pre-registered:** selectable arm must satisfy
area ≤5,400 µm² (by construction), power tt ≤0.5323 mW, SC ≤450 µV
on ss+V3.0+T−40 **and** ss+V3.0 **and** ff+V3.6+T125, SC tt ≤500 µV,
PM tt ≥28°, nominal sat tt >0. Among selectable arms pick maximum
cold-row margin (500−SC_cold); tie-break smaller area, then lower
power. W135/150/180/T1 are diagnostic (area-ineligible); SERVO
selectable only under amended caps. **No selectable arm ⇒ stop**,
report full screen, F5/candB disposition unchanged, no combo arm,
no Phase 3/4 spend.

**Phase 2 controls + anchor (13), identical harness/templates/
extraction, only bias variant differs:**
F5 SC ss+V3.0+T−40 (**the missing row**) + ff+V3.6+T125 (2);
candB SC ss+V3.0+T−40 (**missing**) + ff+V3.6+T125 (2);
F5 startup 1 µs tt/ss/ff (3); candB startup 1 µs tt/ss/ff (3);
F5 afe3 ss+T−40 (1); candB afe3 ss+T−40 (1) — nb-spread/sat
attribution at cold; REG W120 SC ss+V3.0+T−40 repeat anchor (1),
must reproduce 637.2 µV within ±20 µV or stop (measurement chain
first). Prior F5/candB/REG rows reused only on Phase-0 hash identity;
hash mismatch ⇒ stop, contingency is not sized for a control re-run.

**Phase 3 reverify selected arm (66 fresh; 19 SC + 9 AC evidence
rows total with Phase-1 reuse):** SC remaining 15 rows (tt/ss/ff,
ff+V3.6, tt+V3.0/V3.6/T−40/T125, ss+V3.6/T−40/T125, ff+V3.0/T−40/
T125, ss+V3.0+T125, ff+V3.6+T−40); Int2 5 (tt/ss/ff/ss+V3.0/ff+V3.6);
AC remaining 8 (ss/ff, ss+V3.0, ff+V3.6, ss+T−40, tt+T−40, tt+T125,
ff+T125); noise f0+f1 tt/ss/ff 6; PSRR ss/ff 2; bias-noise ss/ff 2;
startup afe3 1 µs/100 µs/10 ms × tt/ss/ff 9 (all six OTAs +
comparator + bandgap per deck; per-instance nb/pb/overshoot/final
extracted — all-six coverage without ×6 count); tolerance 6
(mirror-source ±10% SC ff+V3.6 + ss+V3.0 = 4, pb sink ±10% OP tt = 2;
for CLAMP, mirror rows also report shunt current share; for C05,
stack-current ratio reported); afe3 all-six OP 10 (tt/ss/ff/ss+V3.0/
ff+V3.6/ss+T−40/ff+T125/tt+T−40/tt+T125 + **ss+V3.0+T−40**, the
all-six row at the failing condition — worst sat all six, nb/pb
spread five + chV separately, vcm/vref, pb_t1/t2); comparator
decision tt/ss/ff 3. 15+5+8+6+2+2+9+6+10+3 = 66.
**Gate G2:** any acceptance failure ⇒ stop before MC, FAIL retained
row-by-row; Phase-2 controls may complete first for attribution.

**Phase 4 MC (120):** one invocation per draw (agauss does not
resample in-deck), seeds pre-registered Phase 0, mismatch only
(labelled if PDK bundles process): 60× tt `.op`+SC (offset, nb/pb,
na−nd1, sat, power, SC) + 60× ss+V3.0+T−40 `.op`+SC (nb, na−nd1,
sat, SC distribution on the formerly failing row). No outlier
deletion; non-converged draws count as failures.
**Gate G3:** §6 MC rows; failure is a result, not a reason to buy draws.

## 8. Stop rules (any one stops; report, don't improvise)

1. Count reaches 257 (247 without servo amendment), or 4 h wall clock.
2. G0 not decided: spend beyond Phase 1+2 (49, or 59 with servo) is
   not authorised by this proposal.
3. G1: no selectable arm. 4. G2: any reverify acceptance failure
   (MC not started). 5. Phase-0/2 hash mismatch vs frozen harness,
   or W120 anchor outside 637.2±20 µV, or any control contradiction
   of prior F5/candB headlines beyond extraction tolerance.
6. Contingency exhausted with a required row invalid ⇒ row BLOCKED.
7. Any need for a combo arm, new sizing knob, topology change beyond
   §2 arms, RTL change, or threshold change ⇒ new proposal/approval.
8. Servo loop instability, startup latch, or nb oscillation in any
   servo deck ⇒ servo arm dead; other arms continue only if already
   screened selectable.

## 9. Failure / success disposition

| Outcome | Disposition |
|---|---|
| No selectable arm (G1) | Cold FAIL retained with arm-by-arm evidence; W>120 and tempco questions closed; owner options: amend caps for servo, accept REG W120 conditional with cold-low-VDD FAIL explicitly, F5 resistor risk, or candB fallback. F5 preferred-research unchanged. |
| Selected arm, G2 row fails | FAIL retained, no MC spend; same owner options. Marginal single-row failure reported as FAIL, not rounded. |
| Deterministic pass, MC fails | CONDITIONAL bounded research at best; adoption blocked; larger-N MC / matching-layout mitigation / owner risk acceptance are separate decisions. |
| All gates pass | CONDITIONAL_PASS bounded research for selected REG arm. Still **not adopted**: adoption = separate A1 decision (atomic 6×OTA+6×bias swap, pb_cascp legacy consumer, replica/clamp layout matching+PEX, AFE floorplan fit vs 0.33 mm² keepout currently unproven, bandgap-startup/chV disposition, silicon correlation). No signoff/freeze/tapeout/compliance claim at any outcome. |

Deliverable if approved and executed: report with verdict and FAILs
retained, ledger.json proving count ≤257 with every invocation named
(contingency + servo-conditional spends itemised), results.json,
selected-arm bias subcircuit (experimental), decks/logs,
MANIFEST.sha256, selected vs F5 vs candB identical-row table
including ss+V3.0+T−40, MC statistics with seeds, adoption returned
to owner as a separate question. Nothing pushed by executing agent.
