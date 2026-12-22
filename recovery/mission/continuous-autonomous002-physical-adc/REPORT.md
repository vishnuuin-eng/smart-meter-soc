# MISSION002-C — layout primitives + Cpg + ADC proposals (offline)

**0 live decks, no C35/POR42 execution, no push, no fit claim, no spec
weakening.** Labels [M] measured/record · [E] estimate · [S] scenario
arithmetic · [U] unknown/abstain. FAILs retained: fnoicor=1 SNDR
78.5–78.7 dB vs 85, 20 mV ceiling 72.77 dB, AFE nominal overflow,
branch-chop G1 cold FAIL, AZ integrator-state destruction.
Files: `physical_adc.py` · `gen_geometry_klayout.py` · `primitives.gds` ·
`geometry_readback.json` · `test_physical_adc.py` (16 tests, pass) ·
`results.json` · this report.

## 1. Tooling [M, checked this session]

magic present (not run) · KLayout 0.28.16, batch Python (`klayout -b -r`,
pya) works and is used for geometry generation + read-back · `gdstk`,
`gdspy`, and the standalone `klayout` Python module are **absent** ·
local PDK `gf180mcuD` open_pdks 354ca965… at `~/workspace/pdk/ciel/…`
(layer numbers from `libs.tech/klayout/tech/gf180mcu.lyp`/`.map`).

## 2. Layout primitives — generated geometry, separately classified

Five reusable rectangle-model primitives on real GF180MCU GDS layers
(COMP 22/0, Poly2 30/0, Pplus 31/0, Contact 33/0, Metal1 34/0,
Metal2 36/0, Metal3 42/0, CAP_MK 117/5, dummy datatypes /4), emitted to
`primitives.gds` and read back shape-for-shape (45/74/75/45/52 rects,
all match [M]):

| Primitive | Intent | Internal audit [M geometry] | DRC | LVS | PEX | Qualified |
|---|---|---|---|---|---|---|
| matched_pair_abba | ABBA interdigitation, end dummies tied, guard ring+taps | A/B centroids coincident (Δ=0), 2 dummies, 12 guard taps, bbox 920 µm² | NOT_RUN | NOT_RUN | NOT_RUN | **No** |
| common_centroid_quad | 2D CC A/B + dummy ring + guard | centroids coincident, 20 dummies, 1,849 µm² | NOT_RUN | NOT_RUN | NOT_RUN | **No** |
| cap_array_cc_1to4 | Cs:Cf=1:4 unit-cap CC, dummy ring, bottom-plate shield | centroids coincident, plate ratio exactly 4.0, 20 dummies, 13,456 µm² @20 µm unit [placeholder] | NOT_RUN | NOT_RUN | NOT_RUN | **No** |
| shield_mesh | M3/M2 orthogonal shield stripes + guard ring | 16 guard taps, 3,036 µm² | NOT_RUN | NOT_RUN | NOT_RUN | **No** |
| dummy_tie_mesh | dummy field, every dummy strapped to tie rails | 24 dummies, 1,144 µm² | NOT_RUN | NOT_RUN | NOT_RUN | **No** |

Classification discipline: *conceptual* (all five) → *generated geometry*
(all five, GDS read-back verified) → *internal geometry audit* (centroid/
count/ratio only — **not** a PDK rule deck) → DRC/LVS/PEX **NOT_RUN** →
*qualified* **false** for every primitive. Finger/unit dimensions are
placeholders [U], not PCells; the real Int1 array (154×156 µm, PEX ratio
1.99911 [M record]) is not redrawn or upgraded by this template.
Qualification path per primitive (proposal): instantiate at real device
sizes → KLayout/Magic DRC with pinned deck + known-bad mutation must flag
→ LVS vs schematic → PEX (cap ratio/fringe, strap-R asymmetry, dummy
tie-mesh R, guard continuity) → only then "qualified". Matching intent
(orientation, environment, centroid) is invisible to DRC and stays a
scripted audit, as in `continuous-layout-ip`.

## 3. Area ledger — NO FIT CLAIM

Keepout 0.330 mm² [M]; AFE low/nominal/high 0.3132/0.3962/0.4849 mm²
[M record] ⇒ gaps −16.8 / **+66.2** / **+154.9 kµm²**. Nominal and high
overflow before any adder in this package; low "fits" only if every
block lands at its low end simultaneously. Adding the Cpg candidate
below (10 pF MIM-2.0, 6.93 kµm² with overhead [E]) ⇒ nominal 0.4031 mm²,
gap +73.1 kµm². **No fit is claimed from any estimate here**; fit needs
drawn layout + DRC/LVS/PEX areas, which do not exist yet.

## 4. Cpg qualification proposal (NOT executed)

Anchors [M record, startup screen, not POR42]: baseline nb overshoot
403.3 mV typ, Cpg 5 pF → 39.5/43.9 mV typ/ss (vref still +143/+170 mV),
Cpg 20 pF → 0.0/0.7 mV, vref peak ≈ final. 10/15 pF are **unmeasured**;
exponential interpolation [S] gives nb_typ ≈3.9/0.38 mV — ranking aid
only, must not be quoted as a result.

### Physical cap densities from local PDK [M model read]

| Type | Density | Corner | Vmax | Notes |
|---|---|---|---|---|
| cap_mim_2f0fF | 1.99 fF/µm² + 0.2383 fF/µm peri | 0.90/1.10 | 6 V | magic defaults reproduce 5×5 µm = 54.516 fF exactly |
| cap_mim_1f5fF | 1.47 fF/µm² | 0.845/1.155 | 6 V | perimeter term unit-ambiguous in spice [U] |
| cap_mim_1f0fF | 0.987 fF/µm² | 0.90/1.10 | 20 V | perimeter term [U] |
| cap_nmos_03v3 | ≤3.983 fF/µm² @v(1,2)≥1 V, →0.025 @≤0 V | 0.90/1.10 | 3.3 V | tanh V-dep; charge-avg 0→1.65 V = 2.47 fF/µm² [S] |
| cap_pmos_03v3 | ≤3.958 @v(1,2)≤−1 V, →0.038 @≥0 V | 0.90/1.10 | 3.3 V | charge-avg 0→−1.65 V = 2.08 [S] |
| cap_nmos_03v3_b | ≤3.991, 3.24 @0 V (in Nwell) | 0.90/1.10 | 3.3 V | gentlest transition; charge-avg 0→1.65 V = 3.82 [S] |

This retires the earlier "density not in record [U]; assumed MOS ~5 /
MIM ~1 fF/µm²" abstain: real MIM-2.0 is ~2× denser than assumed, MOS-cap
~4 not 5 fF/µm² **and** strongly voltage-dependent. For Cpg (pg→vdd,
Vsg ramps 0→final during startup) a plain MOS cap is weakest exactly
when the transient starts; sizing must use charge-averaged density over
the actual pg swing [U until pg final/swing is extracted], or use MIM
(voltage-independent to ~10 ppm/V class VCR in model) /
`cap_nmos_03v3_b`. MIM leakage model `gleak` gives implausible R at
µm² areas (unit suspect) — leakage is [U], to be measured in-deck, not
computed from that formula.

### Area vs value (low corner ×1.25 routing/guard overhead [E], µm²)

| Cpg | MIM-2.0 | MIM-1.5 | MIM-1.0 | MOS nmos | MOS pmos | MOS nmos_b |
|---|---|---|---|---|---|---|
| 5 pF | 3,458 | 5,032 | 7,036 | 1,744* | 1,755* | 1,740 |
| 10 pF | 6,935 | 10,063 | 14,072 | 3,487* | 3,509* | 3,480 |
| 15 pF | 10,414 | 15,095 | 21,108 | 5,231* | 5,264* | 5,220 |
| 20 pF | 13,896 | 20,126 | 28,144 | 6,974* | 7,018* | 6,960 |

\*MOS areas at max density — optimistic; charge-averaged startup
density inflates plain nmos/pmos by ~1.6–1.9× [S]. Even 20 pF MIM-2.0
(13.9 kµm²) is ~4% of keepout, not the ~6% previously estimated, but
the strip already overflows (§3) so this is **not** a fit argument.

### Proposed qualification matrix (0 decks spent; separate approval)

Axes: Cpg {0,5,10,15,20 pF} × topology {AFE3, all-six-feed} × corner
{tt,ss,ff} × Vdd {3.0,3.3,3.6 V} × T {−40,25,125 °C} × ramp
{1 µs,100 µs,10 ms} × brownout {none, dip 1.8 V/10 µs, 2.5 V/100 µs,
0 V/1 ms restart} = 3,240 full-factorial decks. Staged reduction [P]:
stage-1 value-finding 90 (C×topo×corner×ramp @3.3 V/25 °C) → stage-2
corners 216 (smallest-passing + one step up × topo×corner×V×T×ramp) →
stage-3 brownout 48 → AC/PSRR/stability 54 = **408 decks**.
Metrics: nb overshoot (≤50 mV retained), vref peak/final (provisional
1.156–1.276 V band, not metering accuracy), ibp/ibn/pb_tail excursion +
no-latch, settle ±10 mV and time-to-bias_valid incl. 20 µs dwell,
servo-loop PM/GM with Cpg, pg PSRR DC–1 MHz, peak startup current +
final Idd Δ, Cpg leakage at final Vsg over T, in-deck effective C(V).
**Smallest-realizable rule [P]:** smallest C passing all stages with
nb ≤40 mV worst-case (≥20% margin), vref in band, PM ≥45°, leakage
<1% of pg bias current; physical area then confirmed from drawn cap
PEX, not density arithmetic. Prior expectation [S]: 10 pF MIM-2.0 is
the candidate to beat; 5 pF margin (6.1 mV at ss [M]) is too thin.
bias_valid gating + dwell remains required regardless (brownout/slow
ramp); POR42 execution stays RESERVED, owner fills unchanged.

## 5. ADC noise proposals — analytical + behavioral screening [S]

Anchors [M]: f1 SNDR 78.6 dB (mid of 78.5–78.7), f0 88.11 dB @201 mVpk/
500 Hz, k(f1)=3.38 vs k_max=1.320, non-flicker ND floor 3.25 µV
(20 mV ceiling 72.77 dB), ND budgets 7.99 µV @201 mV / 0.795 µV @20 mV
for 85 dB. Derived flicker ND ≈16.38 µV [S]. Behavioral error-feedback
SDM (fs=1 MHz [E], noise calibrated to anchors): 79.05 dB base,
92.37 dB ideal-chop, 59.01 dB @20 mV — consistent with analytic
78.6/91.5/58.6 within seed/idealization error; screening only.

Ranked options (SNDR [S] at f1; ΔP/ΔA [E]; CPA = dB gained per
1+ΔP[mW]+ΔA[kµm²]/10, ranking aid only):

| # | Option | 201 mV | 20 mV | ΔP mW | ΔA kµm² | Stab/Cplx | CPA | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1 | PGA×8 + chop ADC | 91.4 | 89.4 | 0.50 | 21 | 4/5 | 3.56 | only combo closing **both** arithmetically |
| 2 | chop OTA | 91.5 | 71.4 | 0.05 | 3 | 3/4 | 9.53 | best CPA; branch-chop G1 cold FAIL [M] is the gate |
| 3 | AZ/CDS | 90.3 | 70.2 | 0.05 | 6 | 4/4 | 7.07 | arithmetic pass, evidence FAIL (integrator state) |
| 4 | chop + Cs/Cd | 95.7 | 75.7 | 0.07 | 27 | 4/5 | 4.53 | overkill @201, still fails 20 mV |
| 5 | PGA×10 / ×8 alone | 78.6 | 78.6/76.6 | .55/.45 | 20/18 | 3/5 | ~3 | closes 20 mV only under f0/k≤1.32, **not f1** |
| 6 | sensor ratio ×4 | 78.6 | 70.6 | 0 | 0 | 1/1 | — | cheapest; owner spec-definition question [U] |
| 7 | Cs/Cd ranging | 78.6* | 63.8 | 0.02 | 24 | 4/4 | 0.32 | *range-only; OTA-factor bound, split [U] |
| 8 | OSR×2 / multibit / FS-range | ~78.7 | ~58.6 | .3/.2/0 | 2/15/1 | — | ~0 | quant/white not dominant ⇒ ~0 dB vs flicker |
| 9 | digital cal | 78.6 | 58.6 | 0.01 | 0.5 | 1/2 | 0 | offset/gain/phase only; 0 dB ND by construction |

Key corrections to earlier arithmetic: (i) PGA-alone 20 mV closure in
the record assumed f0 ND 5.59 µV; at f1 ND 16.7 µV it reaches only
~76.6 dB [S] — PGA needs chop (or k≤1.320 silicon) behind it.
(ii) Architecture/OSR/multibit/digital-cal cannot close a flicker-ND
gap; they address quant/white/offset terms that are not binding.
(iii) Cs/Cd ranging is bounded by the OTA-noise factor and the unknown
OTA/kT-C/quant split [U]; it does not reach 85 dB at either amplitude
in this screening. No threshold moved: 85 dB @201 mV and the 20 mV
FAIL both stand until owner spec/amplitude freeze or silicon k data
(policy C) says otherwise.

Recommendation order [P]: (1) foundry/silicon k correlation (policy C,
already gated) — if k≤1.320, current candidates pass @201 mV with zero
redesign; (2) if architecture must close f1, chop-class is the only
high-CPA path but must first explain/fix the branch-chop cold FAIL —
do not re-run AZ/CDS variants against retained FAIL evidence;
(3) 20 mV/85 dB as a hard spec ⇒ PGA×8+chop combo budget, else owner
amplitude/spec freeze. Each is a separate owner-gated proposal.

## 6. Replay

```
python3 -m unittest test_physical_adc -v   # 16 tests
python3 physical_adc.py                    # writes results.json
klayout -b -r gen_geometry_klayout.py      # writes primitives.gds + readback
```
