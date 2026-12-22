# Offline9 Task B — foundry query pack review (policy C C0)

**Offline only: 0 live/ngspice/MC/behavioural, NOT sent, no push, no state
edit. Verdict: pack is substantively strong (8/8 core questions) but NOT
send-ready as-is — 6 fixes (F1–F6), recipient/identity fields absent [U],
amber IP content ⇒ private/NDA channel only. Silence ≠ evidence: fallback
ladder + test-structure costing prep below. Policy A interim, adoption/
freeze HOLD, fnoicor=1 78.7 dB + 20 mV FAIL retained.**
Labels [M] recorded policy-C · [D] derived here (`foundry_review.py`,
tests 7/7 ALL_PASS) · [P] proposed · [U] unknown/owner-or-vendor input.
Reviewed: `continuous-policy-c-exec/{FOUNDRY_QUERY_PACK,REPORT}.md`,
offline8 checkpoint, flicker report, offline7 policy table.

## 1. Completeness review
Present and good: context (process, devices, band, budget 7.99 µV [M]),
geometries+currents, breakeven k*=1.52 (recomputed 1.5197 [D] from
√(7.99²−3.25²)/4.803), Q1 percentile, Q2 qualification envelope, Q3 identical
n/p NOIA 3.2e41, Q4 corner stacking, Q5 design policy/yield, Q6 test data/PCM,
Q7 model updates, Q8 breakeven check, 3-branch decision mapping, attachment
boundary ("No RTL/layout/IP beyond the above").

Fixes required before send:
- **F1 Stale numbers:** shares "54/34/11%" are pre-C2 method1 tt-f1
  (54.2/34.4/11.4); policy-C corrected share2 = 51.9/33.5/11.8 tt-f1 [M] —
  cite both methods or share2, else foundry sees superseded data. Ratio
  "×3.38" → measured tt 3.374, PVT mean 3.371, range 3.340–3.396 [M];
  header "78.8 dB" → 78.7 dB [M]. Sizing-closure "×5.3 PSD" → dominant-area
  factor ×4.92 at k=3.371 [D, §4] or state its budget basis.
- **F2 Missing bias points:** only Id ≈48/60 µA given. Add per-device
  Vgs−Vth, Vds, Vsb/bulk tie, finger multiplicity (input m13×10 µm, fold
  m11×10 µm class), supply/temp operating range — Q2 "inside envelope?"
  is unanswerable without them. Mirror/cascode branch currents [U in pack].
- **F3 Missing provenance:** PDK revision/hash, model file version/date,
  ngspice version, ND definition (2× in-band 25–500 Hz e_n, SC transfer),
  nonflicker 3.25 µV [E] basis, and that 201 mVpk/85 dB is a *provisional*
  amplitude/spec pair, not a customer/regulatory specification.
- **F4 Missing questions:** (a) aging/BTI flicker drift + RTS/popcorn
  incidence; (b) die-to-die vs wafer/lot variance split + spatial correlation
  (differential pair); (c) geometry binning / L- and finger-dependence of
  NOIA; (d) ef/NOIB/NOIC qualification (only NOIA asked); (e) statistical
  model cost/eligibility/NDA route explicitly; (f) errata/changelog route
  and support escalation if first answer is generic.
- **F5 Decision mapping gap:** no branch for intermediate answer
  1.52 < k < 3.37 (guardband/sizing/chop trade, §4 table), partial answers
  (e.g. Q1 answered, Q6 refused), or answer applying to production PDK but
  not open PDK. Add all three; pre-agree who dispositions each.
- **F6 Send mechanics absent:** sender identity/org, customer/NDA status,
  confidentiality marking, reply deadline, volume/timeline context,
  attachment extract. Attachment instruction points at REPORT.md, which
  contains internal HOLD/chop/correction material — **do not attach it**;
  extract C1 ratio + C2 share + C4 breakeven tables into a clean annex.

## 2. Recipient / send decision
`SEND_DECISION_SHEET.md`: S1 private foundry/aggregator (recommended),
S2 public stripped, S3 staged, S4 don't send, S5 intermediary. No recipient
exists in mission records [U] — none invented; owner fills identity, NDA
status, deadline, sender. Recommendation rationale: Q1/Q5/Q6/Q8 need an
authoritative, possibly NDA-bound answer; a public post can only carry the
green subset and permanently discloses even that.

## 3. Redaction / IP check [D scan, tested]
Pack scan: **0 forbidden hits** (no names, emails, URLs, repo names, paths,
hashes, AEIC/DLMS/firmware/security terms; "No RTL/layout/IP" is a benign
absence claim), **12 amber items present** (smart-meter, 85 dB, 201 mV, five
geometries, two currents, 1.52 breakeven, chopping) ⇒
`public_safe_as_is = False`. Amber = enough to reconstruct OTA sizing class
and product spec point: acceptable S1/S5 under NDA, must be stripped for S2.
Green (safe anywhere): process/device names, fnoicor semantics Q1–Q4/Q7,
NOIA values (already in open PDK). Red (never send, verified absent):
RTL/layout/GDS, firmware, security/DLMS design, customer/volume/pricing,
internal defect/claim registers, AEIC methods. Re-run scan on final text
(pre-send checklist); scanner catches token leaks, not paraphrase — human
read still required.

## 4. Fallback if no / ambiguous answer [P ladder, dates owner-set]
Silence converts to nothing: f1+20 mV FAIL, adoption HOLD, policy A interim
design point only. Ladder: **D1 deadline** → one polite escalation with
Q1+Q8 only (minimum viable answer) → **D2** → owner picks one:
(a) **Guardband sizing:** area factor on dominant flicker devices [D]:
k=1.75→×1.33, 2.0→×1.73, 2.5→×2.71, 3.0→×3.90, 3.371→×4.92 (SNDR at
unguarded k: 84.0/82.9/81.2/79.7/78.7 dB [D=M C4]). Lower bound only —
caps/settling/matching/layout-gap (offline8: 66.89 kµm², no fit) all worsen;
×4.92 is PPA-implausible, ×1.33–1.73 may be layout-absorbable [U until drawn].
(b) **Policy B chop** under fresh approval (H1 cold-headroom fix first;
projected f1 ~87.0 dB [E], mirror-residual dominated) — architecture change,
freeze candidate invalidated. (c) **Spec disposition:** re-spec amplitude/
SNDR with energy-accuracy (HPF-protected) kept distinct from SNDR spec —
owner/standards decision, never by silence. (d) **Test structures** (§5).
Interim rule until D2 decision: no freeze/adoption claim may cite f0 alone
without dual-reporting f1.

## 5. Silicon test-structure alternative — costing prep [P/U, no prices invented]
Purpose: measure true k distribution at use geometries if foundry silent —
answers Q1/Q3/Q6/Q8 empirically, but only for sampled lots.
- **DUT matrix [D]:** 15 structures = 5 devices (input 130/1.8, fold
  110/7.9, mirror_src 30/2, mirror_casc 120/4, cascode 40/4) × area
  {0.25,1,4} const-W/L, plus [P] one OTA-replica + one SC-integrator replica
  to validate ND=2× transfer on silicon. Kelvin gate/source, bulk-tie
  variants, guard rings, on-die bias DAC or external precision bias [U].
- **Sample size [D]:** nonparametric max-bound at 95% confidence: p90 n=29,
  **p95 n=59, p99 n=299**, p99.9 n=2995 dies — percentile claims are
  sample-hungry; mean to ±10% needs n=35/97/385 at CV 0.3/0.5/1.0 [U CV].
  Multi-lot sampling (≥3 lots [P]) multiplies die count or splits n.
  Practical prep point: n≈60 dies bounds p95 only; it cannot certify
  production ppm — state this in any proposal.
- **Measurement [P]:** PSD 1 Hz–10 kHz (in-band 25–500 Hz primary), bias
  {0.5,1,2}×Id, temp {−40,27,125} °C, shielded/low-noise LNA with floor
  ≪ DUT (verify by shorted-input + known-resistor calibration), RTS time-
  domain capture, repeat after bias-temperature stress for drift (F4a).
- **Costing template [D, parametric]:** `costing_template()` in
  `foundry_review.py` — lines: MPW/mask share, wafer-lot share, package×n_die,
  PCB/fixture, lab rate×hours, LNA/analyser access, design rate×hours,
  remeasure/respin allowance. With zero quotes it honestly returns
  `complete=False`, subtotal 0, 8 missing inputs — **owner/vendor quotes
  required; no currency figures asserted here.** Break-even framing for
  owner: test-structure total vs (chop redesign + requalification) vs
  (respin after f1 silicon failure) — all three [U] until quoted.
- **Schedule/dependencies [U]:** MPW slot availability, package lead time,
  lab access, layout/DRC gate (KLayout HOLD) — test chip still needs
  signoff-class DRC/LVS; do not promise dates.

## Files
`REPORT.md` · `SEND_DECISION_SHEET.md` · `foundry_review.py` ·
`test_foundry_review.py` (7/7) · `results.json` · `proposal.json` ·
`MANIFEST.sha256`. Owner next: pick S1–S5 + fill sheet, approve F1–F6
corrections, set D1/D2; or direct test-structure quoting. Nothing sent.
