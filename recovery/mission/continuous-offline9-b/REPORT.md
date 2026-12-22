# Offline9-B — B fence disposition + cold-spec decision sheet (2026-12-22)

**Offline only: 0 ngspice, 0 live, 0 MC, 0 pushes. Verdict:
CONDITIONAL_PASS as analysis/proposal; OWNER_APPROVAL_REQUIRED.
Phase A FAIL (27/177) retained permanently — no option below
retroactively passes it. Limits 500/500/0.70 unchanged.
Adoption/architecture/freeze HOLD, F5 preferred research, candB
fallback. Retained FAILs: fnoicor=1, 20 mV, tt σ 0.720>0.70 legacy,
REG C05 MC.** Labels [M] measured existing · [D] derived · [E]
estimate · [S] synthetic · [P] provisional · [U] unknown.
`fence_analysis.py` → `results.json`; `test_fence_analysis.py`
**20/20 PASS** [M, run this task, py3.12 stdlib]; machine form
`proposal.json`. Sources: `../continuous-b-v2-exec/` (Phase A),
`../continuous-offline7-b-redesign/` (v2 proposal),
`../continuous-mc-contract/` (MC stats).

## 1. What the three fence failures actually are [M/D]

| row | parity range | within-parity range ev/od | midpoint | Q µV | worst-sum q-error @Vos_gate |
|---|---:|---:|---:|---:|---:|
| candB_tt | **6.21% >5** | 1.22 / 1.82% | 4.4 µV | 119.0 | 59.6 µV (RSS 37.9) |
| F5_hot | **7.30% >5** | 2.73 / 3.93% | **62.6 µV >50** (even steps only) | 676.0 FAIL | 239 µV @assumed gate; ~0 @det Vos |
| C05_tt (gated subj/corner) | 0.06% | 0.05/0.05% | 0.20 µV | 28.4 | **6.6 µV** |
| C05_cold (gated subj/corner) | 0.08% | 0.05/0.05% | 0.16 µV | 33.9 | **11.2 µV** |
| cold controls F5/candB | 0.06% | ≤0.05% | ≤0.31 µV | 33–36 PASS | ≤10.8 µV |
| candB_hot / C05_hot | 2.27 / 0.06% | ≤1.66 / 0.05% | 0.33 / 0.05 µV | 2100 FAIL / 25.5 | 57.2 / 6.3 µV |

Three facts drive the disposition:

1. **The pooled parity-range fence conflates two quantities.**
   Even/odd steps sit at different output levels (vin 1.65±0.4 V
   alternating), so K_even≠K_odd is level-dependence (real physics),
   not measurement scatter. Within-parity scatter is ≤3.93% on every
   row, ≤0.05% on all gated C05 tt/cold rows [M/D]. The fence as
   written cannot distinguish "K depends on level" from "K is
   ill-defined" — yet only the second threatens extraction.
2. **Midpoint harm scales as (Vos/d)², and the fence ignores Vos.**
   Quadratic model [D, identity test-verified]: midpoint
   m=b·d², q-estimate error = −m·(Vos/d)². F5_hot Vos_fol=+0.002 mV
   ⇒ error ≈0.0003 µV; its MUST-FAIL verdict (margin 176 µV) is
   untouched. Conversely in cold MC, Vos_gate=(|μ|+3σ)/1.5=
   **2.257 mV** [D from μ=−0.522, σ=0.954 legacy], so a midpoint
   just inside the current 50 µV fence would permit q error
   50·2.257²=**255 µV** — the fence is simultaneously too strict
   where Vos≈0 and too lax where Vos is large. Error-budget form:
   m ≤ 50/Vos_gate² = **22.4 µV tt / 9.8 µV cold**; observed gated
   rows 0.20/0.16 µV pass by 112×/61× [D].
3. **Gated-regime extraction error is ~11 µV worst-sum, not ~500.**
   Parity contribution |K_ev−K_od|/2·Vos_gate + midpoint error +
   K-deviation contribution + tail (5.04 µV): C05_cold 11.2 µV,
   C05_tt 6.6 µV vs 50 µV budget and Q≈34/28 µV vs 500 limit [D].
   Null-vs-direct ≤1.24 µV [M] corroborates. What is *not*
   validated: hot MC (F5_hot worst-sum 239 µV at an assumed tt-like
   Vos_gate [P]; hot σ unmeasured [U]) and candB tt MC (59.6 µV
   worst-sum >50). Phase B subject is C05 tt/cold only — scope the
   claim to exactly that.

## 2. Options — no silent weakening

**A. Accept / refuse — cap 0.** Phase B never runs, MC FAIL
retained, B triple unqualified, adoption blocked on this row.
Honest; deterministic control evidence (cold PASS, hot collapse
FAIL, D≤68 µV) stands. Choose if B qualification is not worth
159 evaluations at the odds in §4.

**L. Relax the fences — cap 147 (Phase B only), labelled
weakening, NOT recommended.** Parity 5%→≥7.5% and midpoint
50→≥65 µV are fitted to the observed failures (6.21/7.30/62.6)
with zero new validation evidence. Quantified protection loss
[D]: relaxed fences permit q error up to **84.6 µV** (parity bound,
cold Vos_gate) and **331 µV** (midpoint 65 µV, cold) — they no
longer bound extraction error to the 50 µV budget in the gated
regime, even though today's gated rows happen to be clean. If
owner chooses L anyway: prospective only, Phase A FAIL stays in
the record, weakening stated in the approval text.

**R. Redesign fences to error-budget form — cap 159 total
(recommended).** Pre-registered before any spend, owner-adopted:
F1 within-parity K range ≤5% each parity; F2 parity contribution
≤50 µV at Vos_gate; F3 midpoint error m·(Vos_gate/d)²≤50 µV
(tt/cold — *stricter* than today: 22.4/9.8 µV equivalent);
F4 controls MUST-PASS/MUST-FAIL + D/tail/null unchanged (hot
control judged by verdict margin vs error at deterministic Vos);
F5 **new** shifted-Q invariance at Vinj=±0.5 mV ≤50 µV (tests
extraction at MC-like effective Vos — the regime Phase A never
probed); F6 **new** falsifiable scaling prediction: F5_hot
midpoint at d=0.5 mV = 62.6/4 = **15.7 µV**, accept 7.8–31.3 µV,
else model rejected and STOP. Gated extraction unchanged (row-K
median/corner; parity-K Q dual-reported, disagreement ⇒ STOP).
Because the fences were designed knowing Phase A data, validation
must be on **fresh decks including a holdout row** (F5_tt, never
injected): Phase A′ cap **12** = ±0.5 mV × [candB_tt, F5_hot,
C05_tt, C05_cold] (8) + ±1 mV × F5_tt (2) + contingency 2
(infra/extraction only). A′ PASS + owner picks ⇒ Phase B cap
**147** unchanged from offline7 (det19 + MC tt60/cold60 +
contingency 8). Total exposure **159**; approve A′12 first if
preferred, B147 conditional. Any A′ fence failure ⇒ FAIL, no
Phase B, no post-hoc fence change.

**N. Null-primary MC — cap 279, rejected.** Per-draw null deck
(120×2 MC decks + det19 + contingency 8 + A′12). Assumption-light
but 1.75× R's cost for the same gates; nulls already validate
direct extraction to ≤1.24 µV [M]. Keep null as validation.

**S. Smaller Vinj only — rejected as sole fix.** Midpoint scales
d², so an honest fence scales d² too: F5_hot predicted 15.7 µV vs
scaled fence 12.5 µV still FAILs [D]. Parity spread tends to the
true level-derivative spread, not zero. K tail resolution worsens
1.0%→2.0%→4.0% at d=1/0.5/0.25 mV [D]. Unscaled fences at smaller
d would be disguised weakening. (d=0.5 mV is used inside R as a
scaling *test*, F5/F6.)

## 3. Cold-spec decision sheet (owner picks; defaults recommended)

| # | pick | recommended | alternative / consequence |
|---|---|---|---|
| 1 | fence disposition | **R, cap159** (A′12 first, B147 conditional) | A cap0 · L cap147 weakening |
| 2 | cold purpose | **energy**: HPF mandatory in contract, no numeric drift gate | DC: owner sets \|resid_cal\|≤X, \|drift\|≤Y; 0.1%FS X=Y=201 µV legacy fails drift 602 µV [M] single-temp; only temp-comp could meet; never set Y≥602 to force pass |
| 3 | σ_cold | **adopt ≤0.93 mV legacy** (0.62 follower); C05 0.954 FAIL retained | ungated ⇒ triple incomplete, no cold adoption; ≥0.954 ⇒ weakening |
| 4 | cal FW | **(i) HPF-only, 0 B** (with energy purpose) | (ii)+(iii) subtract+overlay 180–420 B + 300–700 B [E], ±3.5 mV legacy, fit unproven, freeze-visible · (v) temp-comp 250–600 B + undesigned sensor [U] · none |
| 5 | Vos gate scale | **legacy σ≤0.70**, dual-report follower | follower-equivalent ≤0.4667 (identical verdicts); follower-vs-0.70 = explicit weakening only |
| 6 | tt MC G1/G2 | **report-only** (prior scope) | gate tt too = strengthening; tt Q distribution under B extraction unmeasured [U], added FAIL risk unquantified |
| 7 | fresh seed block | parent assigns **tt 20261225001–060, cold 20261225101–160** (unused in mission tree, grep-verified; seed_id = draw identifier, agauss parse-time) | any other unused block; prior unspent B seeds 20261223001–060/101–160 not reused without explicit parent adoption |
| 8 | B amendment | adopt explicitly: det legacy ≤500 gated, MC legacy dual-reported | refuse ⇒ Phase B cannot start as scoped |

Approval wording template (owner edits picks, then approves):
*"Approve B fence redesign R: Phase A′ cap12 error-budget fences
F1–F6 pre-registered, Phase B cap147 conditional on A′ PASS;
cold purpose=energy/HPF, σ_cold≤0.93 legacy, cal=(i), Vos scale=
legacy, tt MC report-only, seeds tt20261225001-060/
cold20261225101-160, B amendment adopted; limits 500/500/0.70
unchanged, adoption HOLD."*

## 4. Honest odds and scope

Extraction is not the risk; σ is. If true σ equals observed
(tt 0.720, cold 0.954), fresh-sample P(σ_tt≤0.70)≈40%,
P(σ_cold≤0.93)≈42%, both ≈17% [E, χ² approx n=60]. Cap159 may
buy extraction qualification plus another σ FAIL — it does not
buy adoption, and σ margin redesign remains a separate gate.
Cold Q/D gates are predicted to pass widely (Q≈34 µV class,
error ≈11 µV, limit 500) [D/E]. Scope if A′+B pass: C05 tt/cold
B-triple only. Not claimed: hot MC, candB/F5 MC, layout/PEX,
fnoicor=1, 20 mV, freeze, signoff. PPA: zero circuit change;
cost is evaluations + cal FW per pick 4.

Files: `REPORT.md`, `proposal.json`, `fence_analysis.py`,
`results.json`, `test_fence_analysis.py` (20/20), `MANIFEST.sha256`.
