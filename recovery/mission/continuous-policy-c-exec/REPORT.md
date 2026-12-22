# Flicker policy C execution — model/foundry validation evidence

**Verdict: CONDITIONAL_PASS (evidence product complete, no stop
triggered). Spend 44/50 ngspice + 8/8 behavioural, contingency 0/6,
unspent 6 ngspice expires. Policy A interim design point; adoption/
freeze/RTL HOLD. fnoicor=1 FAIL (est. 78.7 dB @201 mVpk tt) and
20 mV FAIL retained dual-reported — this campaign cannot and does
not close f1 SNDR or convert fnoicor to yield. Only foundry data /
test structures can.**
Owner approval 2026-12-22 01:03 IST, exact proposal
`continuous-offline7-chop-policy/{REPORT.md,proposal.json}`.
Labels: [M] ngspice measured (PDK models, no silicon correlation) ·
[D] derived · [E] estimate · [S] synthetic.
Independent `scripts/verify.py` (0 decks, direct-trapezoid integration
path): **ALL_PASS, 53 checks, max rel. deviation 0.131%**, ledger
44 ngspice rc=0 + 8 behavioural audited.

Freeze/definitions in `scripts/pc.py` docstring (written before first
deck; prior template hashes in `results.json:freeze` — p0 decks,
bc.py, flicker report, proposal, PDK design/sm141064). Template
reused exactly: C05 follower, noise dec20 10–100 MHz summary1,
in-band 25–500 Hz PSD, flicker ND = 2×in-band e_n, group shares by
device token. Two documented definition choices: (1) C2 "cold" =
ss/−40 °C/**3.3 V** so the PSD-ratio denominator is exactly the C1
base (mission cold ss/3.0 V/−40 would need 2 base decks outside the
16); (2) C2 mirror_src ×4 = **60/4 µm const-W/L** per proposal —
prior `p0_mirror_src_x4` deck was 60/2 (area ×2, W/L ×2), see §2
correction.

## C0 — Foundry query pack (0 decks)

`FOUNDRY_QUERY_PACK.md` prepared: 8 numbered questions (percentile/σ
definition, qualification envelope lots/geometry/bias/temp,
as-extracted mean-vs-median, identical n/p NOIA, corner stacking,
recommended design policy/yield, test-structure data, model updates,
1.52× breakeven check) with context/geometries/decision mapping.
**NOT sent externally — no contact approval. Owner next: approve
recipient/channel and send, or authorize sending.**

## C1 — PVT ratio uniformity (18 decks) [M]

C05 base, Vdd 3.3 V, flicker ND µVrms f0/f1, ratio f1/f0:

| corner | −40 °C | 27 °C | 125 °C |
|---|---|---|---|
| typical | 4.53/15.39 (3.394) | 4.80/16.21 (3.374) | 5.18/17.33 (3.343) |
| ss | 4.86/16.51 (3.396) | 5.14/17.35 (3.377) | 5.53/18.52 (3.347) |
| ff | 4.23/14.37 (3.392) | 4.50/15.16 (3.372) | 4.87/16.27 (3.340) |

Ratio mean **3.371**, range 3.340–3.396, **spread 1.65%** (stop
>10% — not triggered). Headline tt/27 reproduced prior [M] within
0.003% (f0 4.803, f1 16.206 µV). **fnoicor is a near-uniform ND
multiplier across PVT in-model**; ratio falls slightly with
temperature (3.39 cold → 3.34 hot, white-noise dilution [D]).
Absolute ND worst ss/125 °C f1 18.52 µV; f0 range 4.23–5.53 µV.
Est. SNDR tt/27 [D, nonflicker 3.25 µV E]: f0 **87.8 dB PASS**,
f1 **78.7 dB FAIL** @201 mVpk; 20 mV 67.7/58.7 dB FAIL both.

## C2 — Share stability, const-W/L area ×4 (16 decks) [M]

share2 = (1−PSD_x4/PSD_base)/0.75 vs share1 (per-device vectors,
C1 base), % of in-band PSD:

| group | share2 tt f0/f1 | share2 cold f0/f1 | share1 range | share2 range | max \|s2−s1\| |
|---|---|---|---|---|---|
| input | 48.8 / 51.9 | 47.2 / 50.3 | 50.0–54.2 | 4.71 pt | 3.27 pt |
| fold | 35.4 / 33.5 | 37.0 / 34.7 | 34.4–38.8 | 3.49 pt | 1.76 pt |
| mirror_src | 11.3 / 11.8 | 11.6 / 12.1 | 11.1–11.6 | 0.79 pt | 0.53 pt |
| mirror_casc | ~0.0003 | ~0.0002 | ~0 | ~0 pt | ~0 pt |

No share shift >10 pt (stop not triggered). Shares are stable
across f0/f1 and tt/cold; method1/method2 agree ≤3.3 pt.
**CORRECTION OF RECORD:** prior method2 mirror share 3.98% (and the
derived chop projection 89.8 dB [E]) was an artifact of the prior
60/2 µm mirror_src deck (area ×2 analysed as ×4). Correct const-W/L
×4 gives mirror_src share2 **11.8% tt f1**, confirming method1
11.4% — the unmodulated-mirror chop residual stands at the
method1 value (~5.47 µV, projected chop f1 ~87.0 dB [E]), and the
89.8 dB method2 projection is **retired**. G0 mirror ceiling
conclusion (11.4% ≤ 21.1%) is strengthened, not changed.

## C3 — Isolated-device scaling (10 decks) [M]

Diode-biased single device, DUT onoise vector/gain, in-band e_n
µVrms (25–500 Hz), typical/27 °C. nfet fold geom 110/7.9 Id 60 µA;
pfet input geom 130/1.8 Id 48 µA [E branch currents]:

| | x1 0.5× f1 | x1 1× f1 | x4 0.5× f1 | x4 1× f1 | x1 1× f0 |
|---|---|---|---|---|---|
| nfet | 3.04 | 3.29 | 1.49 | 1.60 | 1.01 |
| pfet | 3.73 | 4.11 | 1.84 | 2.00 | 1.20 |

Ratios [D]: area ×4 → e_n ×**0.484–0.493** (ideal 0.500 for
PSD ∝ 1/WL — model obeys area law); bias 0.5× → ×0.91–0.94 (weak,
consistent with NOIB/NOIC bias terms; lower current slightly
*reduces* gate-referred flicker here); f1/f0 ×**3.26 n / 3.44 p**
(cf. √NOIA-ratio 3.30/3.54, diluted by white/NOIB terms).
In-model scaling laws are internally consistent; this says nothing
about silicon percentile — identical as-extracted n/p NOIA remains
unexplained (C0 Q3), and pfet e_n > nfet at these geometries/bias
in both settings.

## C4 — Synthetic sensitivity (8 behavioural) [S]

NDtot = √((k·4.803)² + 3.25²) µV [3.25 nonflicker E], @201 mVpk
(20 mV dual, all FAIL):

| k | 1.0 | 1.25 | 1.52 | 1.75 | 2.0 | 2.5 | 3.0 | 3.37 |
|---|---|---|---|---|---|---|---|---|
| NDtot µV | 5.80 | 6.83 | 7.99 | 9.01 | 10.14 | 12.44 | 14.77 | 16.51 |
| SNDR dB | 87.8 | 86.4 | 85.0 | 84.0 | 82.9 | 81.2 | 79.7 | 78.7 |
| 20 mV dB | 67.7 | 66.3 | 65.0 | 63.9 | 62.9 | 61.1 | 59.6 | 58.7 |

Breakeven k* = **1.520** [D, measured f0 ND]. Policy A passes
85 dB iff true flicker ≤1.52× as-extracted; f1 assumes 3.37×.

## Interpretation / limits

- In-model, fnoicor=1 is a clean, PVT-uniform ~3.37× ND multiplier
  with stable group shares and textbook area/bias scaling — there
  is no internal inconsistency to exploit; the open question is
  purely what percentile/guard-band it represents in silicon.
- Evidence therefore **supports keeping policy A as interim design
  point and pursuing C0**; it does not close f1 (78.7 dB FAIL
  retained), 20 mV, or yield. If C0 mandates f1-by-design, policy B
  (chop + H1 headroom fix, mirror residual now firmly ~11.4–11.8%
  share) or spec disposition is the owner's decision.
- Limits: PDK models only, no silicon; C2 cold at 3.3 V (not 3.0 V
  mission cold); C3 branch currents representative [E]; nonflicker
  3.25 µV [E] inherited; SNDR figures estimated from ND, not
  transistor-level DSM.

## Files

`REPORT.md`, `FOUNDRY_QUERY_PACK.md`, `results.json`, `ledger.json`,
`scripts/pc.py`, `scripts/verify.py`, `decks/` (44 decks + raw),
`logs/` (44), `MANIFEST.sha256`. No push, no state edit.
