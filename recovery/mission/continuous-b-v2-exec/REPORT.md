# B v2 cap177 — Phase A FAIL (27/177), Phase B NOT authorised / not started

Owner approval 2026-12-22 01:03 IST "B v2 cap177 exact". Proposal
`../continuous-offline7-b-redesign/{REPORT.md,proposal.json}`.
Prior Phase 1 FAIL evidence `../continuous-b-triple-exec/`
(28/177; **all 87 MANIFEST.sha256 hashes verified match before
spend**, reuse authorised on that basis). Limits 500/500/0.70
unchanged. **Adoption HOLD, F5 preferred research, candB fallback.
Retained FAILs unchanged: fnoicor=1, 20 mV, tt σ 0.720>0.70
legacy.** No push/ZIP/state-file edits (parent). No post-hoc
K/definition/limit change made.

## Verdicts

- **Phase A (cap30): FAIL** — 3 acceptance fences tripped:
  1. `candB_tt` K parity range spread **6.21% > 5%**
     (K_j 961–1023 µV/mV; parity-mean diff 4.70% passes);
  2. `F5_hot` K parity range spread **7.30% > 5%**
     (K_j 918–988 µV/mV; parity-mean diff 3.98% passes);
  3. `F5_hot` injection midpoint **62.6 µV > 50 µV**
     (even steps +62.2…+62.6 µV, odd steps ≈+0.6 µV).
  Parity spread was pre-registered in `scripts/bv2.py` before spend
  as BOTH (max−min)/mean over the 8 K_j and parity-mean diff, each
  ≤5%. The FAIL is **robust to that reading**: even under a
  parity-mean-only interpretation, fence 3 (midpoint, unambiguous
  in the proposal) still fails Phase A. No redefinition applied.
- **Phase B (cap147): NOT authorised, 0 spent** — three
  independent blocks: (1) Phase A FAIL; (2) **owner cold-spec pick
  absent** — not separately stated in the 01:03 approval, none
  invented; (3) **fresh MC seed block not assigned by parent**
  (proposal requires parent assignment; prior unspent ba2
  B_tt/B_cold seed blocks were not adopted). det19 was found
  verbatim (below) and is recorded for parent pre-registration.

## Ledger

**27/177 total; Phase A 27/30** (injection-K 16 + null 3 +
amplitude-diagnostic 8; contingency 0/3 — no infra/extraction
failure occurred, all 27 decks rc=0, fence trips are results not
retryable failures); **Phase B 0/147**. Every invocation
pre-incremented in `ledger.json`; no version probe run. Unspent
3 + 147 expire under this approval (no carry-over claimed).

## Method (pre-registered in `scripts/bv2.py` docstring)

Phase-1 long-settle SC deck verbatim (phi2 2,600 ns, period
3,286 ns, rst 200 µs, t_sample=phi2+530 ns, t_mid=+1,500 ns,
t_long=+2,500 ns, steps dx[3:], parity s_j=+1 even/−1 odd,
e_j(amp)=(|dx_j|−0.2·amp) µV, vin 1.65±0.4·amp) with one change:
series injection at the OTA non-inverting input,
`Vinj inp_ota vcm <Vinj>`, `Xota inp_ota n1 out …`, so
inp=vcm+Vinj mimics input-referred Vos_fol. Self-check (0 ngspice)
diffed a Vinj=0 body vs the Phase-1 deck: only
comment/Vinj/Xota/write-path lines differ. Null decks used
Vinj=−Vos_fol with the exact Phase-1 follower values
(candB_cold +0.301467 mV, C05_cold +0.441915 mV,
candB_hot −0.277173 mV). q_j=e_j(t_long,1×)−s_j·K·Vos_fol,
K_j=s_j(e(+1 mV)−e(−1 mV))/2 mV, K_row=mean K_j,
Q=max|q_j|, D=max|e_sample−e_long|. Corners tt (typical, 3.3 V),
cold (ss, 3.0 V, −40 °C), hot (ff, 3.6 V, 125 °C). Independent
recompute `scripts/verify.py` (separate raw parser, raw only,
0 decks) → `verification.json`: **verdict match, 0 mismatches**,
same 3 recomputed failures.

## Results (µV unless noted)

| row | K_row µV/mV | K even/odd | parity range % | parity mean % | K dev % | contrib µV | midpoint µV | Q_direct(K_meas) | Q_nominal | Vos_fol mV | D reused |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| candB_tt | 993.48 | 1016.9/970.1 | **6.21** | 4.70 | −0.66 | 0.0 | 4.4 | 119.0 | 119.0 | −0.002 | 8.1 |
| C05_tt | 999.35 | 999.4/999.3 | 0.06 | 0.01 | −0.07 | 0.0 | 0.2 | 28.4 | 28.4 | −0.001 | 9.8 |
| F5_cold | 999.32 | 999.4/999.3 | 0.06 | 0.01 | −0.07 | 0.3 | 0.3 | 33.3 | 33.3 | −0.006 | 10.8 |
| candB_cold | 997.54 | 997.6/997.5 | 0.06 | 0.01 | −0.25 | 1.1 | 0.0 | 36.1 | 36.8 | −0.301 | 12.2 |
| C05_cold | 997.83 | 998.0/997.7 | 0.08 | 0.03 | −0.22 | 1.0 | 0.2 | 33.9 | 34.9 | −0.442 | 9.6 |
| F5_hot | 955.66 | 974.7/936.6 | **7.30** | 3.98 | −4.44 | 12.3 | **62.6** | **676.0 FAIL** | 675.9 | +0.002 | 18.7 |
| candB_hot | 969.24 | 972.9/965.6 | 2.27 | 0.74 | −3.08 | 8.5 | 0.3 | **2,100.3 FAIL** | 2,091.7 | +0.277 | 67.2 |
| C05_hot | 999.35 | 999.4/999.3 | 0.06 | 0.01 | −0.07 | 0.2 | 0.0 | 25.5 | 25.5 | +0.002 | 12.3 |

All other acceptance fences PASS: tail ≤5.04 µV every new deck
(limit 50); per-corner K subject spread tt 0.59% / cold 0.18% /
hot 4.48% (≤10%); |K_row−1000.05| ≤4.44% (≤10%); contribution
≤12.3 µV (≤50); midpoint ≤4.4 µV on 7/8 rows; **null vs direct
|candB_cold 36.02 vs 36.09| = 0.08 µV, |C05_cold 33.78 vs 33.88|
= 0.11 µV, |candB_hot 2,099.03 vs 2,100.27| = 1.24 µV, same
verdicts (PASS/PASS/FAIL)**; gain-collapse controls MUST-FAIL met
(F5_hot Q=676.0, candB_hot Q=2,100.3 direct and 2,099.0 null,
all >500); cold MUST-PASS met (33.3/36.1/33.9 ≤500); D ≤67.2 µV
all 9 reused rows (new-deck D ≤68.1); Voff_sc/Vos_fol =
1.498–1.501 where |Vos_fol|≥0.2 mV (1.5±0.05); A(10 kHz)
69.1–74.4 dB tt/cold (≥40). K_primary medians (recorded, not
used — Phase B blocked): tt 996.42, cold 997.83, hot 969.24
µV/mV.

Amplitude diagnostic (separate verdict, never gated): NL index
F5_hot **552.6**, candB_hot **61.1** µV/unit-amp — sensitivity
control (>50) **met**, diagnostic retained; candB_tt NL 58.1
with fixed-term estimate ≈−113 µV on odd steps (the
amplitude-independent term Phase 1 hid); C05_cold NL 2.4,
fixed ≈∓407 µV = offset class. Legacy dual-report unchanged
(e.g. candB_hot legacy 2,436.1, C05_cold 416.9 µV).

## Interpretation (measured; mechanism labels [E])

1. **Direct extraction itself is validated where K is
   well-defined**: K_row = 997.5–999.4 µV/mV (nominal 1000.05) on
   all tt/cold rows and C05_hot, midpoint ≤0.3 µV there, and the
   assumption-light null decks reproduce Q_direct within
   ≤1.24 µV including the candB_hot FAIL. The Vos/Voff_sc
   de-conflation (ratio 1.500) is confirmed.
2. **K is not a clean local slope on the two rows with
   level-dependent error**: candB_tt K_j drifts step-to-step
   (even 1010.7→1023.0, odd 979.0→961.3 across j) and F5_hot
   more so (even 961.4→988.0, odd 955.1→918.2), with F5_hot
   even-step midpoint +62.6 µV — ±1 mV injection moves the
   output level region and changes the collapse error itself
   [E], so q does not cancel exactly in the injection
   difference. Per the pre-registered fences this is a Phase A
   FAIL, not a licence to relax the fence post-hoc.
3. Control verdicts are nevertheless unambiguous: cold Q≈34–36
   µV PASS, hot collapse Q=676/2,100 µV FAIL, D≤68 µV
   everywhere, C05_hot Q=25.5 µV (REG bias holds hot). No
   circuit change; PPA unchanged.

## Phase B preconditions / exact owner picks still needed

det19 verbatim found in prior contract
`../continuous-b-a2-exec/scripts/ba2.py` (`DET19=SCREEN_SC+SC_P3`,
subject C05 in ba2 `b_main`), recorded in `results.json` phase0:
ss_V3.0_T-40, ss_V3.0, ff_V3.6_T125, typical, ss, ff, ff_V3.6,
typical_V3.0, typical_V3.6, typical_T-40, typical_T125, ss_V3.6,
ss_T-40, ss_T125, ff_V3.0, ff_T-40, ff_T125, ss_V3.0_T125,
ff_V3.6_T-40 (defaults: vdd 3.3 V / nominal temp where unstated,
per ba2 deck call). Before any Phase B spend, owner/parent must
supply, with proposal-recommended defaults in brackets:
1. **Extraction-fence disposition** (new, from this FAIL): accept
   a redesigned K fence (e.g. parity-mean + midpoint scope, or
   smaller Vinj) under a fresh bounded approval, or refuse —
   Phase B cannot start on a failed Phase A as written.
2. **Cold purpose**: energy [recommended: HPF mandatory in
   contract, no numeric drift gate, cal FW (i) HPF-only 0 B] vs
   DC (owner sets |resid_cal|≤X, |drift|≤Y; do not set
   Y≥602 µV to force pass).
3. **σ_cold**: [adopt ≤0.93 mV legacy / 0.62 follower — C05
   0.954 FAIL retained] vs ungated (triple incomplete) vs other
   value with derivation.
4. **Cal FW**: [(i) HPF-only] vs (ii)+(iii) subtract+factory
   overlay (±3.5 mV legacy range, fit unproven, RTL
   freeze-visible) vs (v) temp-comp vs none.
5. **Vos gate scale**: [legacy σ≤0.70, dual-report follower]
   vs follower-equivalent ≤0.4667 (identical verdicts);
   follower-vs-0.70 only as explicit weakening.
6. **tt MC G1/G2 gating**: [report-only, prior scope] vs gate
   tt too (strengthening).
7. **Fresh MC seed block** assigned by parent (tt60+cold60).
Plus explicit B-amendment adoption (det legacy ≤500 gated, MC
legacy reported) if Phase B is ever approved. Separate gates
unchanged: tt σ margin, fnoicor=1, 20 mV, freeze/KLayout,
RD-012 HOLD, 3-hourly paused, adoption HOLD.

Files: `REPORT.md`, `results.json`, `ledger.json`,
`verification.json`, `scripts/bv2.py`, `scripts/verify.py`,
`decks/` (27 .spice text + 27 .raw, raw ~203 MB local only),
`logs/` (27), `MANIFEST.sha256` (all files incl. raw hashes).
