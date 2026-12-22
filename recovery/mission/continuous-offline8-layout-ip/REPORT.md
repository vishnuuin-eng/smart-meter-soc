# Offline8 layout/IP — gap attribution, CC geometric validator, phi-clock contract

**Offline only. 0 live/ngspice/MC, no layout drawn, no KLayout install,
no push, no state-file edits, NO FIT CLAIM at any number below.**
F5 preferred research, candB fallback, adoption HOLD; B177/policyC
**unapproved** (0 spent); fnoicor=1 + 20 mV FAIL retained.
PPA frame carried: die 3.3×3.3 mm, logic 1.037 mm², SRAM 3.109 mm²,
AFE 4.77 mW, FW 14,718 B. Labels [M]/[E]/[P]/[U]/[S] as prior slices.
Read first to avoid repeats: `continuous-layout-ip/`,
`continuous-offline5-layout/` (+`-ip/`), `continuous-offline2/3/4`,
`continuous-next-physical/AFE_AREA_REDUCTION.md` (O1–O7, stacks, shelf,
H-vs-W, constraints v1.1 all prior — cited, not re-derived).
Deliverables: this report · `gap_model.py` · `cc_validator.py` ·
`phi_clock_contract.py` · `test_offline8.py` (**19/19 pass**, plain
python3) · `run_offline8.py` → `results.json` · `proposal.json` ·
`MANIFEST.sha256`. Units kµm² unless stated.

## 1. Which blocks drive the 66.89 gap (new: attribution, not stacks)

R0 nominal 396.89 vs keepout 330 (gap **66.89**), reserve 297 (gap
99.89) [M arithmetic, offline2]. Proportional-cut attribution (scale
every row by 330/396.89 = 0.8315; cuts sum exactly to the gap, tested):

| Row | Nom. | Share subtotal | Proportional cut | +1% cut saves* | Alone closes gap if cut |
|---|---:|---:|---:|---:|---:|
| routing/guard 25% [E] | 79.38 | — | 13.38 | 0.79 | 84.3% of itself |
| bandgap+reference [U] | 75.00 | 23.6% | 12.64 | 0.94 | 71.3% |
| OTA ×6 [E] | 73.44 | 23.1% | 12.38 | 0.92 | 72.9% |
| Int1 cap array ×3 [M] | 72.07 | 22.7% | 12.15 | 0.90 | 74.2% |
| Int2 ×3 [E] | 27.00 | 8.5% | 4.55 | 0.34 | 198% — impossible |
| decap [E] | 24.00 | 7.6% | 4.05 | 0.30 | 223% — impossible |
| switches D-27 ×3 [E] | 20.00 | 6.3% | 3.37 | 0.25 | 268% — impossible |
| comparator ×3 [U] | 15.00 | 4.7% | 2.53 | 0.19 | 357% — impossible |
| bias_gen incr. [E] | 11.00 | 3.5% | 1.85 | 0.14 | 486% — impossible |

\* elasticity incl. routing scaling (×1.25) for subtotal rows.
**Findings:** (a) top-3 blocks + routing = 50.54 of the 66.89 cut
(75.6%); the five small blocks together are only 16.35 — no small-block
heroics close this gap, and each small block is *arithmetically*
incapable of closing it alone (needs 53.51 subtotal cut). (b) Even the
big three would each need a 71–74% cut alone — i.e. closure is
necessarily a multi-lever + baseline/frame story, consistent with
offline4 stacks. (c) Uncertainty ranking ≠ size ranking [S, uniform-
independent variance shares of stated ranges]: OTA multiplier range
dominates (**47.1%** of variance, σ_subtotal 14.26, σ_total 17.83),
then switches 16.4%, bias/Int2 13.3% each, decap 5.9%, comparator
4.1%. Bandgap and Int1 show 0% — but Int1 is drawn [M] (genuinely
~zero width) while bandgap 75.0 is a **[U] point with no stated range:
false certainty in the largest block**. Retiring that one number (O6
draw-first) is worth more than refining any ranged row.
(d) Synthetic landing check [S]: if ranged rows landed independent-
uniform in [low,high] (routing 25% fixed), P(total ≤ 330) = **0.000**
(0/200k, seed 8); allowing bandgap ±25 [P] gives 0.0018. **Not a fit
probability** — sources warn ranges are correlated, [U]/excluded rows
(phi, ESD, POR/LDO…) are omitted, and nominal sits ~3.7σ_S above
keepout, so "land at low ends" is not a plan; levers/frame must move.

### Lever ranking with matching/noise/reliability cost [P rubric]

Prior O-pools cited + new L8/L11 (§2); cost 1=low…5=high per axis,
index = mid-saving ÷ Σcost [S]. Index never overrides bookability:

| Lever | Saving | M/N/R cost | Index | Bookable only if |
|---|---:|---|---:|---|
| O1 REG vs 350 Ω/sq baseline | 22.5–48.4 | 3/1/2 | 5.91 | signed 350 baseline + adoption |
| O2 cap-dummy sharing 40% | 20.3 | 5/3/2 | 2.03 | shared-array A/B + ratio PEX + MC |
| O5 guard/routing 5 pts | 13–19 | 2/4/4 | 1.60 | PDK latch-up rules permit |
| **L11 Int2-over-OTA 50% (new)** | 13.5 | 3/4/3 | 1.35 | stack DRC + coupling PEX |
| O3 decap share/under-route | 5.4–15.0 | 1/5/3 | 1.13 | extracted nb noise/PSRR; D-31 |
| **L8 Int1 cap scale s=0.75 (new)** | 5.3–18.0 | 4/5/2 | 1.06 | schematic change + SNDR re-verify |
| L9 comparator mux 3→1 (new) | 6.7–13.3 | 2/5/4 | 0.91 | **not recommended** (§2) |
| O4 OTA multiplier 4.0→3.5× | 0–11.3 | 3/2/3 | 0.71 | cell would land at 4.0× |
| O1 REG vs 1k baseline | 1.5–6.4 | 3/1/2 | 0.66 | signed 1k baseline + adoption |

The O1 pair is the ranking's lesson: the same lever is rank 1 or last
depending solely on the unsigned baseline (D1) — signing D1–D4 is
still the cheapest "area work" available.

## 2. New parametric levers L8–L11 (not in O1–O7; none bookable)

- **L8 Int1 Cs/Cf scale s** (schematic change): saving bracket
  functional-only…whole-array shrink: s=0.85 → 3.2–10.8; **s=0.75 →
  5.3–18.0**; s=0.6 → 8.5–28.8. Costs scale exactly: kT/C noise
  voltage and ratio σ ×1/√s (×1.155 @0.75), charge-injection error
  ×1/s (×1.333); OTA load/settling improves. Dummy-ring behaviour on
  redraw [U]; interacts with fnoicor=1 FAIL — SNDR re-verify gate,
  owner-visible. Overlaps O2 pool (same array) — never stack both at
  full value.
- **L9 comparator time-mux 3→1**: gross 10.0 nom (6.7–13.3) minus mux
  [U]. **Not recommended**: quantizer decision is in-loop per channel
  per cycle; 3×-rate muxing adds latency/kickback/charge coupling
  inside the 534 ns phi [M] and parasitics on high-Z inputs [U].
  Recorded so it is not re-proposed as free area.
- **L10 frame transfer (not a saving)**: moving decap (24) north
  relieves keepout by 30.0 (×1.25 routing) for 14.5 µm north height
  @W1650; bandgap (75) relieves 93.8 for 45.5 µm. Die area unchanged,
  north digital/SRAM pays, reference/star routing lengthens (noise/
  PSRR [U]). Same owner/freeze class as O7 — quantified so the fork
  is priced before freeze, not after layout.
- **L11 Int2-over-OTA overlap**: MIM-over-active overlap of the Int2
  row (27 nom): 25% → 6.75, 50% → 13.5. Distinct from O2 (dummy
  sharing) and O3 (decap under routing) but draws on the same
  overlap pool — count once. Coupling into OTA high-Z nodes,
  ratio/fringe PEX, stack DRC rules all [U].

## 3. Matching / common-centroid geometric validator v0.1

Extends constraints v1.1 (which validates JSON fields) with **geometry**
checks on an abstract unit placement `{group,x,y,orientation,
finger_um,dummy,tie}` — the matching intent DRC cannot see
(primitive-matrix gap). Thresholds are caller-declared [P]; undeclared
⇒ **ABSTAIN**, never an invented rule. Rules: CC-01 centroid
coincidence (linear-gradient cancellation), CC-02 second-moment match
(quadratic gradient), CC-03 orientation uniformity, CC-04 finger-width
uniformity (catches the known 11 vs 10 µm class), CC-05 exact counts/
ratio, CC-06 dummy-ring completeness, CC-07 dummy single-tie-net,
CC-08 forbidden crossing (phi-over-n1 segment intersection; flags for
layer/shielding review [U], absence ≠ coupling signoff).
Evidence: ABBA/BAAB known-good fixture passes all rules at zero
threshold; 5 mutation tests (centroid swap, finger width, orientation,
dummy tie, dummy hole) each FAIL their rule; abstention tested.
Reuse: feed the real Int1/OTA unit map when the layout gate opens;
threshold values remain owner/PDK inputs (`proposal.json`).

## 4. Phi clock generation/distribution IP contract v0.1 (new IP)

The R0 excluded [U] row (phi generation/drivers, no area row) — not
covered by POR/LDO/RTC/bandgap/comparator/switch/servo contracts.
**UNREGISTERED** candidate equations [E], fenced, abstaining; no spec
invented. Known [M]: phi phase 534 ns, non-overlap 76 ns, SC settling
acceptance 500 µV, AFE 4.77 mW context. [U]/owner: fs + phi1/phi2
symmetry (phase alone does not fix period), clock source, per-net load
C, jitter/skew budgets, topology, area + inside/outside keepout,
supply domain/D-31 path, POR sequencing, test observability.
Equations (all return ABSTAIN on undeclared inputs, tested):
dead-time budget `t_no ≥ skew+fall+margin` (slack stated, e.g.
10/20/10 ns → +36 ns; 40/30/10 → FAIL); settling window
`534 − 76 − t_sample_offset` (458 ns at zero offset); driver power
`αCV²f`; lumped-RC rise `ln9·RC`; sinusoidal aperture jitter
`2πfAσt` (fenced — **not** a sigma-delta loop jitter model);
channel skew → phase `360·skew·f` (V/I/N power-phase path).
Acceptance [P]: corner dead-time PASS, extracted star skew vs declared
budget, identical-condition SC/SNDR-est A/B vs ideal-clock baseline;
fnoicor=1/20 mV FAILs are not dispositioned by this contract.

## 5. Settled / not settled / owner inputs

Settled (arithmetic/paperwork): gap attribution (top-3+routing =
75.6% of required cut; small blocks cannot close alone); uncertainty
ranking (OTA range 47.1% [S]; bandgap zero-width = false certainty);
synthetic landing ≈0 without levers [S, caveated]; lever ranking with
explicit M/N/R costs incl. new L8–L11 (L9 rejected with reason, L10
priced as transfer); CC geometric validator + mutations; phi-clock
contract v0.1 UNREGISTERED. **Not settled:** fit (not claimed), signed
baseline D1–D4, any [U] area (bandgap/comparator/phi/ESD…), flicker
architecture/B177/policyC, adoption, freeze/KLayout/RD-012 — all
unchanged. Owner inputs in `proposal.json`: sign D1–D4; bandgap
range/O6 order; flicker disposition; phi fs/source/load/jitter/skew;
CC thresholds vs PDK manual; O7/L10 frame appetite vs freeze.
