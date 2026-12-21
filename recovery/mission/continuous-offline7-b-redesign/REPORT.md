# B extraction redesign v2 — direct asymptote, injected-offset K, Vos de-conflated

**Offline only: 0 ngspice, 0 live, 0 MC, 0 pushes. Verdict:
CONDITIONAL_PASS as proposal; OWNER_APPROVAL_REQUIRED. Limits
500/500/0.70 unchanged. Adoption HOLD, F5 preferred research, candB
fallback. Retained FAILs unchanged: fnoicor=1, 20 mV, tt σ
0.720>0.70.** Sources: `continuous-b-triple-exec/REPORT.md` (Phase 1
FAIL, 28/177), `continuous-b-redesign/REPORT.md` (triple proposal).
Labels [M] measured existing · [D] derived · [E] estimate · [S]
synthetic · [P] provisional · [U] unknown. Model
`b_extraction_model.py`, tests `test_b_extraction.py` **17/17 PASS**
[M, run this task, pure Python], machine proposal `proposal.json`.

## 1. What Phase 1 actually proved [M]

Amplitude-solved vs K0-subtracted Q discrepancy >50 µV on 6/9 rows
(primary, follower Vos) and still 4/9 under the dual SC-op definition
(F5_hot, candB_tt, candB_hot, C05_hot) — so the failure is not only
the Vos definition. Two distinct defects, now separated:

1. **q is not amplitude-proportional.** F5-hot Q_amp=349 µV would
   *pass* G1 while direct Q=676 µV fails: collapse error is set by
   output level region, so a 0.5× step already incurs most of it and
   `2(e1−e05)` underestimates. Conversely candB-tt (Vos≈0) Q_amp=20
   vs Q_direct≈119 µV: an amplitude-independent term (fixed
   injection/level class [E]) is misattributed to offset by the
   amplitude solve and hidden. Amplitude scaling therefore cannot
   validate or replace direct extraction — in either direction.
2. **Vos was conflated.** Follower Vos / SC-op offset = 0.667
   wherever |Vos| large [M]: the SC op print is output DC offset
   `Voff_sc = NG·Vos_fol`, NG=1+Cs/Cf=1.5 [D], not input-referred
   Vos. K0=666.7 µV/mV is per mV of Voff_sc; per mV of Vos_fol,
   K=1000.05 µV/mV [D]. Cold Q under correct pairing is ≤37 µV all
   subjects [M] — extraction was nearly right, naming was wrong.

What survives [M]: D≤67.2 µV everywhere (dynamic not binding), tail
fence ≤5.0 µV, candB-hot G1 FAIL both definitions (1,875/2,184),
cold PASS, C05-hot Q≈26 µV (REG bias holds hot), C05-cold legacy
416.9 µV offset-dominated.

## 2. Redesigned extraction — three quantities, no conflation

```
Vos_fol  [mV]  follower-deck op, input-referred. G3 quantity (dual scale §3).
Voff_sc  [mV]  SC-deck op output offset = 1.5·Vos_fol. Never called Vos.
q_j = e_j(t_long, 1×) − s_j·K·Vos_fol        G1: Q=max|q_j| ≤500 µV
d_j = e_j(t_sample, 1×) − e_j(t_long, 1×)    G2: D=max|d_j| ≤500 µV
```
- **Quasi-static asymptote is gated directly at operating amplitude.**
  q_op(1×) contains finite-gain, level-dependent collapse and fixed
  injection error at the real levels — all genuine asymptote error,
  gated, not decomposed away. No amplitude assumption; identity-exact
  given K and Vos_fol measured independently (tests).
- **K is validated by known injected offset, not amplitude scaling:**
  series Vinj=±1 mV at 1×, same levels/corner/subject;
  `K_j=s_j(e(+1)−e(−1))/2 mV`, q and Vos cancel to first order.
  Fences: parity spread ≤5%, per-corner subject spread ≤10%,
  |K−1000.05|≤10%, contribution |ΔK|·max|Vos_fol|≤50 µV, midpoint
  |(e(+1)+e(−1))/2−e_base|≤50 µV (K locally well-defined).
- **Null cross-check:** Vinj=−Vos_fol decks (candB-cold, C05-cold,
  candB-hot): Q_null must match Q_direct(K_meas) ≤50 µV, same verdict.
  This is the direct, assumption-light validation amplitude scaling
  failed to provide.
- **Dynamic D unchanged** (same deck/amplitude, exact difference).
- **Amplitude scaling demoted to diagnostic only:** amps
  0.25/0.5/0.75/1×, incremental slopes cancel offset+fixed terms;
  NL index = max|slope_hi−slope_lo| flags level-dependence;
  fixed-term estimate reported as its own class. Never gated, never
  extrapolated. Sensitivity control: NL>50 expected on F5/candB-hot
  [S: 394 µV/unit-amp for F5-hot-class synthetic]; if absent the
  diagnostic is retired, direct verdict unaffected.
- Pairmean/legacy/long dxmax dual-reported, never gated alone
  (antisymmetric-q mutant test retained). Tail fence ≤50 µV,
  A(10 kHz)≥40 dB fence for K-subtraction in MC corners.

Synthetic proof [S]: collapse class Q_direct=676 FAIL vs
Q_amp-mutant=286 PASS (wrong); fixed-injection class Q_direct>100
gated vs mutant <30 hidden; K-from-injection recovers K exactly
despite q/fixed/collapse; null ≡ direct. 17/17 tests PASS.

## 3. Vos/σ definition fix — without rescuing retained FAILs

Prior MC σ values are legacy Voff_sc scale. Rescaling quantity and
limit together is the identical gate; rescaling only the quantity
would fake passes and is explicitly not proposed:

| row | legacy Voff_sc scale | follower scale (÷1.5) | verdict |
|---|---|---|---|
| σ_tt vs limit | 0.720 > 0.70 | 0.480 > 0.467 | **FAIL both** |
| σ_cold vs candidate | 0.954 > 0.93 [P] | 0.636 > 0.620 | **FAIL both** |
| drift tt→cold | −0.602 mV | −0.401 mV | §5 |
| cal range µ±3σ cold | [−3.38,+2.34] mV | [−2.25,+1.56] mV | ±3.5 / ±2.33 mV |

Recommendation: gate legacy scale, dual-report follower. MC decks
carry Voff_sc from op (no extra follower deck per draw);
K_sc=K_meas,corner/1.5, Vos_fol=Voff_sc/1.5 dual-reported.

## 4. Bounded live proposal — exact cap 177, NOT executed

Fresh approval required; unspent 149 from cap177 campaign does not
carry over. Every invocation counts 1, pre-incremented incl.
failures/probes; contingency infra/extraction-failure only; unspent
expires. Full machine form in `proposal.json`.

**Phase A — extraction validation, cap 30.** Reuse Phase-1
1×/0.5×/follower raw (hashes must match, else STOP; contingency may
not rerun base). New: injection-K 16 (8 rows × ±1 mV: tt[candB,C05],
cold[F5,candB,C05], hot[F5,candB,C05], 1× long-settle) + null 3 +
amplitude-diagnostic 8 (4 rows × 0.25×/0.75×) + contingency 3.
Acceptance (all required): tail ≤50 µV; K fences §2; midpoint ≤50;
null-vs-direct ≤50 same verdict; **gain-collapse controls candB-hot
and F5-hot Q>500 MUST FAIL G1**; cold F5/candB/C05 Q≤500 PASS;
D≤500 all rows; Voff_sc/Vos_fol=1.5±0.05 where |Vos_fol|≥0.2 mV;
A(10 kHz)≥40 dB tt/cold. Any failure ⇒ Phase A FAIL, Phase B not
authorised, no post-hoc K/definition/limit change. K_primary for
Phase B = median K_meas per corner (tt, cold), pre-registered.

**Phase B — qualification, cap 147** (only Phase A PASS + owner
cold pick + det19 list pre-registered verbatim by parent — not in
sources read here, not invented + fresh seed block): det19 + MC
tt60/cold60, all 1× long-settle, + contingency 8. Gates: G1/G2 cold
MC max60 and mean+3σ ≤500, det each ≤500; G3 σ_tt≤0.70 legacy;
cold σ per owner pick; tt MC Q/D reported (gating tt = owner
strengthening option); det legacy ≤500 gated, MC legacy reported
(B amendment, explicit owner adoption). Stop: tail trips beyond
contingency, det19 control-class violation, K/definition fence
failure, cold pick absent ⇒ do not start.

No AZ/CDS/chop, MC203, trim or flicker claim in this cap. PPA: zero
circuit change; cost is cal coefficient/FW per §5 pick only.

## 5. Cold purpose / σ / cal — owner picks (carried, scale-labelled)

1. **Purpose:** (a) *energy* — HPF mandatory in contract, no numeric
   drift gate, FW (i) HPF-only, 0 B; or (b) *DC* — owner sets
   |resid_cal|≤X, |drift|≤Y; illustrative 0.1%FS X=Y=201 µV legacy:
   single-temp cal fails drift (602 µV [M]), only temp-comp (v)
   250–600 B + undesigned sensor [U] could meet it. Do not set
   Y≥602 µV to force pass.
2. **σ_cold:** adopt ≤0.93 mV legacy (0.62 follower) — C05 0.954
   FAIL retained — or leave ungated (triple incomplete, no cold
   adoption), or set another value with stated derivation
   (≥0.954 to guarantee pass = weakening, not recommended).
3. **Cal FW:** (i) HPF-only / (ii)+(iii) subtract+factory overlay
   (180–420 B resident + 300–700 B overlay [E], ±3.5 mV legacy
   range, 8-bit step 27.3 µV [D], fit unproven) / (v) temp-comp /
   none. RTL subtract is freeze-visible — decide before freeze.
4. **Vos gate scale:** legacy (recommended) or follower-equivalent
   0.4667 — identical verdicts; follower-vs-0.70 only as explicit
   weakening decision.
5. **Approve Phase A cap30 / A+B cap177 conditional / refuse**
   (refuse ⇒ MC FAIL remains honest state); tt-MC gating option.

Unchanged separate gates: tt σ margin, fnoicor=1, 20 mV,
freeze/KLayout, RD-012 HOLD, 3-hourly paused, adoption HOLD.

Files: `REPORT.md`, `proposal.json`, `b_extraction_model.py`,
`test_b_extraction.py` (17/17 PASS).
