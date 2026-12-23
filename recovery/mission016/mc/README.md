# MISSION016 MC execution stage — clamp+offset50: nominal hot PASS, ff−40 MC NOT QUALIFIED (early futility at n=10)

**Verdict: nominal hot gate PASS (ff125 D −312.59 µV, ss125 D −186.29 µV,
excursion 1.422/0.665 V, all measured a/g/b terminal pairs ≤2.597 V < 3.3 V
class), so stage-1 ff−40 mismatch MC started — and STOPPED at the
pre-registered first-10 early-futility check: max|D| 674.32 µV > 500 µV and
σ₁₀ 178.38 µV > 139.2 µV (2× the 69.6 µV σ budget). Mean₁₀ +309.99 µV,
|mean|+3σ = 845.13 µV. Remaining 20 draws unspent. 12/32 decks used, all
rc=0, 0 invalid. Fold (min 0.6146 V ≥ 0.30) and excursion (max 1.8845 V ≤
2.1 V provisional) PASS on every draw — the clamp holds under mismatch;
D mismatch σ is the failure. Production NOT approved, no push, no zip.**

Candidate: Mission015 Rnb45k + branch w3 + pcas m24/m6, branch-chop offset
+50 ns, diode-stack fold clamp 2× nfet_03v3 w10µ/l0.5µ per side
(mission016/chopper recommended candidate). Deck build audited identical to
`chopper/decks/clamp2w10_off50_ffm40.spice` except write path + 2 extra
saved clamp nodes (no sim spent on audit). Extraction identical to
run016 (pair-mean D, fold pre-input plateau, excursion max, ripple, power,
a/g/b terminal stress) plus clamp + input-TG stress. Body terminals
excluded from stress triples, same convention as run016 (gate-to-body =
rail swing by construction). Rating abs-max remains UNKNOWN locally;
2.1 V excursion limit and <3.3 V terminal criterion are provisional
disposition against the 3.3 V device class, not a foundry rating.

## 1. Nominal hot corners (2 decks, gate for MC)

| corner | D µV | fold plateau min/mean V | casc plateau mean V | excursion V | max \|Vg−term\| V (run016 set / +clamp+input) | max \|Va−Vb\| V | ripple mV | power tran/op mW |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ff125 (Vdd 3.6) | −312.59 PASS ≤350 | 0.6843/0.6847 | 0.7509 | 1.4221 | 1.558 / 2.124 | 2.379 | 0.0177 | 0.9776/0.9740 |
| ss125 (Vdd 3.0) | −186.29 PASS ≤350 | 0.3532/0.3537 | 0.5828 | 0.6646 | 1.541 / 1.822 | 2.597 | 0.0202 | 0.7998/0.8015 |

- Worst added-device stress is input TG swi2p |Vg−Va| 2.124 V (ff125) /
  1.822 V (ss125) — normal chop swing vs n1, still < 3.3 V. Branch
  |Vgd| 1.422/1.403 V. mp drain−body max −1.020/−2.024 V (no forward bias).
- vs unclamped +300 ns nominal (Mission015): ff125 −295.05→−312.59 µV,
  ss125 −183.36→−186.29 µV. Hot clamp leakage does not break D or plateau.
- All-5-corner nominal now measured for clamp+off50: tt27 −246.5,
  ff125 −312.59, ss125 −186.29, ss−40 −91.1, ff−40 +275.5 µV — all
  |D| ≤ 350 µV precondition met; worst margin 37.4 µV (ff125).
  ss125 fold plateau 0.353 V is only 53 mV above the 0.30 V target.
- Gate (|D|≤350, excursion ≤2.1 V provisional, terminals <3.3 V): PASS
  both corners ⇒ MC stage 1 authorized by task rule.

## 2. Stage-1 ff−40 mismatch MC (10/30 draws, futility stop)

Transform per `mc_aeic_area/protocol.json`: `.param sw_stat_mismatch=1`,
`.param sw_stat_global=0` after design include; par=m audited on all 50
MOS lines (incl. clamp + bias_x); 1 fresh ngspice process/draw; draw IDs
MC016-FFM40-000…009 are identifiers, not seeds; no draw rerun.

| draw | D µV | excursion V | fold min V | ripple mV | power mW |
|---|---:|---:|---:|---:|---:|
| 000 | +365.99 | 1.8474 | 0.6185 | 0.2748 | 0.9761 |
| 001 | +66.08 | 1.8397 | 0.6332 | 0.9869 | 0.9778 |
| 002 | +321.19 | 1.8671 | 0.6283 | 1.7350 | 0.9775 |
| 003 | +674.32 FAIL | 1.8703 | 0.6180 | 1.4241 | 0.9806 |
| 004 | +115.78 | 1.8723 | 0.6190 | 3.6308 | 0.9784 |
| 005 | +272.41 | 1.8520 | 0.6258 | 2.1390 | 0.9752 |
| 006 | +380.07 | 1.8786 | 0.6146 | 1.0487 | 0.9756 |
| 007 | +197.59 | 1.8310 | 0.6314 | 0.3735 | 0.9759 |
| 008 | +229.82 | 1.8670 | 0.6218 | 2.0527 | 0.9770 |
| 009 | +476.67 | 1.8845 | 0.6156 | 2.6333 | 0.9765 |

Statistics (n=10 valid, 0 invalid; sample σ): mean +309.99 µV
(CI95 ±127.61), σ 178.38 µV (CI95 [122.70, 325.65]), median +296.80,
p5 +88.44, p95 +585.38, min +66.08, max/max|D| +674.32 µV,
|mean|+3σ 845.13 µV (σ-CI-upper sensitivity 1,286.95), yield |D|≤500
9/10 (Wilson CI95 [0.596, 0.982] — screen, not production yield),
mean shift vs nominal ff−40 (+275.45) +34.54 µV. Excursion max 1.8845 V,
p95 1.8818 V, min 1.8310 V. Fold plateau min over draws 0.6146 V
(max 0.6332). Power 0.9752–0.9806 mW. Ripple pk up to 3.6308 mV under
mismatch (nominal 0.0008 mV) while within-draw pair averages stay tight
(≤0.4 µV spread) — D extraction is not the noise source.

**Early futility (first 10): STOP.** max|D| 674.32 > 500 µV and
σ₁₀ 178.38 > 139.2 µV. Not triggered: |mean₁₀| 309.99 ≤ 350 µV,
excursion/fold clean, 0 invalid. Draws 010–029 unspent per protocol;
stage-2 ss−40 not started (needs explicit budget note after stage-1
σ failure, and σ this large at ff−40 makes ss−40 spend unjustified
without a design change first).

**Acceptance vs criteria:** max|D|≤500 FAIL, |mean|+3σ≤500 FAIL
(845.13), fold ≥0.30 V PASS all draws, excursion ≤2.1 V provisional
PASS all draws, n≥30 not reached (futility stop). Verdict:
MC_STAGE1_FFM40_NOT_QUALIFIED.

## 3. Interpretation / honest limits

- σ ≈ 178 µV is 2.56× the 69.6 µV budget at nominal mean; even perfect
  recentring of the mean to 0 leaves 3σ ≈ 535 µV > 500 µV, and σ CI95
  lower bound 122.7 µV still exceeds budget. Recentring alone cannot
  qualify this candidate — mismatch σ itself must come down (device
  area / topology / cancellation robustness), or the D gate/spec must be
  revisited as an owner decision. No such change made here.
- Mean (+310) is consistent with nominal (+275) within CI; the failure
  is spread, not a systematic shift from clamp/offset.
- Clamp is mismatch-robust at ff−40: excursion 1.831–1.885 V across
  draws (nominal 1.838), fold plateau 0.615–0.633 V, terminal pairs
  ≤2.630 V. Excursion/rating blocker stays dispositioned provisionally;
  abs-max still UNKNOWN, foundry confirmation still owner/foundry item.
- Unmodelled (protocol): ideal SC switches/caps/Rnb/bias, ideal PWL chop
  clocks incl. 50 ns offset generator (jitter/skew = separate R10b gate),
  1.6 V rail PVT, layout parasitics/cap mismatch, clamp gate-cap effect
  on gain/noise/SNDR (CHOPPED_NOISE_BLOCKED retained). MC qualifies MOS
  mismatch only, conditional on ideals. n=10 futility sample: σ estimate
  is imprecise (CI above) but the stop rule is pre-registered and the
  max|D| violation is a measured draw, not an estimate.
- Budget: 12/32 decks (2 nominal + 10 MC), 20 unspent, not carried over
  automatically. Files: `scripts/run_mc016.py`, `results.json`,
  `ledger.json`, `decks/` (12 .spice), `logs/` (12); raw files deleted
  after extraction (none retained).
