# Servo amplifier for regulated bias — reusable IP contract

**Offline prep only. No live run, no install, no layout drawn, no
adoption/signoff claim.** Labels [M] measured/file-verified · [E]
estimate/arithmetic · [P] proposal (owner freezes) · [U] unknown.
Context: `../NEXT_ACTION.md` (REG W120 G1 clarified PASS, G2 FAIL,
ledger 116/248, MC not spent, disposition owner), `../regulated-bias-p1/REPORT.md`,
`../reg-recentring/REPORT_FINAL.md`, `../continuous-prep/C5_OTA_BIAS_LAYOUT_PLAN.md`,
`../continuous-next-physical/AFE_AREA_REDUCTION.md`,
`../continuous-d27-correction/CORRECTION_NOTE.md`.
This is disposition option (b) preparation (W>120 / servo /
cold-compensation). It spends no budget and does not pre-empt the
owner choice among (a) conditional accept W120, (b) new campaign,
(c) stop REG. F5 preferred research, candB fallback, adoption HOLD.
fnoicor=1 (≈78.8 dB) and 20 mV (≈67.9 dB) FAIL retained — a bias
servo does not address either and must not be sold as doing so.

**Not the bandgap servo.** The existing opamp-servoed Brokaw
(`../continuous-prep/C3_BANDGAP_CONTRACT.md`, ota_fc_v3 @3 µA,
bias_gen_lp) is a separate cell with its own unrun offset MC. This
contract is a *bias-node* servo for `nb_cascn` only (see §2).

## 1. Problem it must solve [M]

Diode-replica REG deleted the resistor-tolerance and supply-tracking
failure classes (Δnb/ΔVDD 0.989→0.00148; mirror ±10% SC 11 µV vs
F5 R−20% 1992 µV FAIL) but nb Vgs-tracks: 1.629/1.859/1.399 V
tt/ss/ff (W60). W120 recentring passes nominal and ss+V3.0
(SC 10.3/10.1/9.8/11.1 µV tt/ss/ff/ff+V3.6; ss+V3.0 412.4 µV ≤450
binding; PM min 28.57°; gate 5347 µm² ≤5400; power tt 0.5148 mW)
yet **fails G2: SC ss+V3.0+T−40 = 637.2 µV >500**, nb 1.897 V cold-ss
over-tracking, ss+T−40 sat −41.5 mV (SC 24.8 µV pass at 3.3 V).
Attribution is mechanism-consistent but the identical-condition
ss+V3+T−40 control row (F5/candB) was not in budget — stated, not
assumed. Ideal-nb window is wide (SC pass nb 1.40–1.85 V at
ff+V3.6 and ss+T−40 [M]); binding constraint is headroom
(na−nd1: REG ss 135 mV W60 →181 mV W120 vs F5 366 mV), not nominal
SC. F5's near-fixed nb ≈1.624 V passes ss+V3.0 (7.1 µV) and
ss+T−40 (11.0 µV) [M] — evidence a *bounded* nb can work, not proof
any particular servo target does at the combined cold+low-VDD row.

## 2. Scope and interface

- **Regulated node: `nb_cascn` only**, shared ×1 for all six OTAs
  (atomic swap, partial swap FAIL measured [M]). `pb_cascp` has no
  consumer in ota_fc_v3/sd_mod2/afe3 [M]; servoing it is wasted
  PPA — it stays diode-replica unless a legacy consumer revives
  (1.837→1.383 V disposition already owner-gated).
- Ports: `vdd vss nb_cascn vref_in enable?` plus sense point at the
  nb star centre (Kelvin, §6). Reference source is a contract
  input, not assumed: candidates §3.3. `vcm` (VDD/2, ripple
  32 mVpp [M], supply-tracking) is **rejected** as reference [P].
- Two topology variants under one contract; selection is an owner/
  campaign decision, not made here:
  - **A — continuous servo:** error amp senses nb (or divided nb)
    vs reference, drives the PMOS source device (today `Xsrcn`
    10/2, gate pb_tail) or an added pass device. nb held at target
    all corners; replica stack retained as load/reference or
    removed — each sub-variant re-verified, not interchangeable.
  - **B — clamp-only servo:** diode replica (W120) sets nb
    nominally; servo sinks/sources only above a threshold
    (cold-ss region). Lower nominal noise/power [E], but threshold
    accuracy, engagement stability/hysteresis, and inactive-state
    leakage/capacitance on nb become the design problem.
- Degenerate states are in scope: cross-cascoded replica latched
  nb=pb=1.229 V in P1 [M]; any servo variant must prove no latch /
  false equilibrium across ramps incl. brownout [U today].

## 3. Equations (AEIC registry candidates — unregistered until §7)

### 3.1 DC target and error
- Sense-divider form (preferred form to evaluate [P], ratio-only
  tolerance): `k·nb = Vref + Vos + Verr_finite_gain`,
  `k = Rbot/(Rtop+Rbot)`, so `nb = (Vref+Vos)/k`. With bandgap
  Vref 1.2162 V [M] and nb target ≈1.62–1.65 V [P range, §3.4],
  k≈0.74–0.75 [E arithmetic]. Absolute resistor tolerance then
  moves divider current, not ratio (first order); ratio mismatch
  and TC mismatch move nb directly: `Δnb/nb ≈ −Δk/k`.
- Finite loop gain: `Δnb ≈ ΔI_load/(gm_pass·A_err)` + reference
  error/k. Load ΔI includes divider current, nb gate leakage of
  6 OTAs [U], clamp leakage (variant B).
- Headroom constraints (the actual spec): cascode
  `Vds ≥ Vdsat + margin` and `na−nd1 ≥ margin_na` at every row;
  pass PMOS `VDD−nb ≥ Vsd,sat` at VDD 3.0 V cold ss (1.897 V today
  leaves 1.10 V; target 1.65 V leaves 1.35 V [E]). Margin values
  are [P] owner-frozen; nominal sat min +54.8 mV (W120) and afe3
  worst +80 mV ss+V3.0 [M] are regression floors, not targets.
- Offset budget is loose by the wide window: servo 3σ Vos/k
  ≤10 mV [P] keeps nb inside ±50 mV window [M] with margin for
  reference/ratio error — do not over-size the input pair for
  offset at the expense of flicker/area without MC evidence.

### 3.2 Loop dynamics, noise, PSRR
- `L(s) = A_err(s)·gm_pass·R_nb`, `R_nb = 1/(gds_pass + gds_stack
  + G_divider + G_load)`; poles at error-amp output (pass-gate C)
  and nb node (`Cnb` 2 pF in REG noise result [M] + 6 OTA cascode
  gates + routing [U extracted]). Compensation (Cc / dominant nb
  pole) is a sizing variable; conditional stability across
  Cnb/load variants must be excluded, not just PM at nominal.
- Bias servo is a DC loop: bandwidth ≪ SC clock [P] so it neither
  fights phi sampling nor aliases; exact bound needs fs from deck
  [U in this contract] and startup settling (§5) as the opposing
  bound. Low BW + Cnb is also the noise filter.
- nb noise: `S_nb ≈ (S_en,err + S_ref/k²)·|L/(1+L)|² +
  S_pass,stack/|1+L|²`, integrated with Cnb. Regression: REG nb
  onoise ≈67–70 µV (10–10 MHz, Cnb2p) [M]; servo must not return
  toward F5's 209 µV, and SNDR f0 is the system check (§5).
  Flicker of the error pair lands in-band on nb — input device
  type/L is a flicker decision (cf. D-30), not only offset.
- PSRR: `Δnb/ΔVDD` regression ≤ REG class 0.00148 @100 Hz [M],
  reported vs f; reference PSRR (bandgap AC PSRR unmeasured [U],
  C3/C6) enters divided by k — servo cannot beat its reference.

### 3.3 Reference options (evaluate, don't assume)
1. Bandgap Vref + sense divider (§3.1): ratio tolerance only;
   adds divider current/noise/area, couples bandgap noise/PSRR.
2. Scaled diode-replica reference with cold compensation: retains
   tracking where wanted; compensation element is the research
   question — no equation claimed.
3. Clamp threshold from replica stack (variant B): threshold
   tracks Vgs, i.e. may track the failure — must be shown not to.
Rejected: resistor-to-supply reference (reintroduces the deleted
supply-tracking/tolerance classes [M]); vcm (above).

### 3.4 Target selection
nb target is a swept design variable in any approved campaign,
centred near F5/W120 tt values (1.624/≈1.63 V [M]) with the cold
row as binding constraint — **not** frozen by this contract.
Too-low nb risks cascode triode at ss (the original Candidate-C
mechanism class); too-high repeats G2. The window must be mapped
at ss+V3.0+T−40 specifically; the existing ideal-nb map [M] does
not include that combined row.

## 4. Sizing method (AEIC, reproducible)

1. Failing-first prediction: state predicted nb, SC, PM (OTA and
   servo loop), noise, power, area per row *before* any deck;
   register equations (§3) only with measured-vs-model error,
   holdout rows (§7) excluded from fitting. Router abstention is
   an acceptable outcome (Day-1 precedent [M]).
2. Variables: topology A/B, reference option, nb target/k,
   error-amp Itail, input pair type/W/L/m, load type, pass W/L
   (start Xsrcn 10/2 [M]), divider R total + ratio, Cc, Cnb.
   Method: GF180 gm/ID LUT (40,986 pts, holdout p95 0.40% [M])
   for error amp + pass; equation registry 36 [M] — servo
   equations are new gaps until qualified like GAP-BG-02/03.
3. Objective order [P]: pass §5 rows → power → area → noise.
   PPA budgets to freeze before sizing: servo shared ×1, so state
   both total and per-OTA allocation. Anchors [M]: W120 power
   0.5148 mW/OTA+bias (cap was 0.5323), gate 5347 µm² (cap 5400 —
   **a servo will exceed this cap unless owner revises it**;
   say so in the campaign proposal, don't absorb silently).
   Planning envelope [E, not a claim]: low-current 5T-class error
   amp + divider + Cc ≈0.5–1.5 kµm² gate, 2.5–4× layout
   multiplier [E, C5] ⇒ ≈1.3–6 kµm² layout, power target
   ≤20 µW total [P] (REG increment was +2.6 µW/OTA [M]).
4. Sensitivity set mandatory: Vos, ratio Δk/k, Vref ±, mirror
   ±10% (REG tolerance precedent [M]), Cnb ×0.5/×2, load = 1 vs
   6 OTAs. Any sensitivity that flips a §5 row is reported, not
   averaged away.

## 5. Verification matrix and acceptance [P — owner freezes]

Identical conditions vs W120/F5/candB controls, **including the
missing ss+V3.0+T−40 control row** so the 637 µV attribution is
tested, not inherited. Counting rule: every ngspice invocation
= 1 against an owner-approved cap (P1/REG precedent [M]); this
contract authorises zero decks.

| Row | Acceptance [P] | Regression anchor [M] |
|---|---|---|
| SC tt/ss/ff, ff+V3.6, ff+125 °C | ≤500 µV, target ≤140 class | W120 10.3/10.1/9.8/11.1 µV |
| SC ss+V3.0 | ≤450 µV binding | W120 412.4; W60 503.6 FAIL |
| **SC ss+V3.0+T−40** | **≤500 µV (the G2 row)** | **W120 637.2 FAIL** |
| SC ss+T−40 (3.3 V), tt±T/V extremes | ≤500 µV | W120 24.8 µV ss+T−40 |
| afe3 all-6 sat margin, every row | >0, report min | W120 min +80 mV ss+V3.0 |
| Int2 residual, comparator decisions | pass tt/ss/ff | −55..−72 µV; correct [M] |
| OTA PM / gain / GBW | PM ≥28° all rows | W120 PM min 28.57° |
| Servo loop PM/GM, all corners × Cnb/load variants | PM ≥60°, GM ≥10 dB [P] | — new |
| SNDR 201 mV fnoicor0 / fnoicor1 / 20 mV | ≥85 dB f0; f1/20 mV FAIL retained, no regression | 87.89/78.83/≈67.9 dB tt |
| nb noise / PSRR(f) / Δnb/ΔVDD | ≤ REG class, reported vs f | ≈67 µV; 0.00148 @100 Hz |
| Startup 1 µs/100 µs/10 ms ramps + brownout [U] | settle in-window, no latch; overshoot disposition | chV 1 µs overshoot 380–456 mV FAIL-scope [M] — servo must not worsen; fixing it is separate scope unless owner adds it |
| Tolerance: mirror ±10%, divider ratio, Vref ± | SC ≤500 µV | W120 mirror max 450.6 µV |
| Mismatch MC, individual decks N≥60 [P] | σ_nb, σ_SC reported, seeds recorded | REG MC not measured [M]; agauss-in-deck does not resample [M] |
| Power / gate area | owner-frozen caps (§4.3) | 0.5148 mW; 5347 µm² W120 |
| nb spread across 6 OTAs | scope disposition first | 37.8–75.4 mV temp rows vs 5 mV wording — controls also fail it [M]; do not gate servo on unrevised wording |

Stop rule: if passing G2 requires target/reference/topology
change beyond the approved variable set, or breaks any retained
row, stop and return to owner — no silent spec relaxation, no
budget repurposing from AZ60/blind18/MC120 (all unapproved/
unspent-pending-disposition [M]).

## 6. Layout constraints [P; GF180 rule specifics U until PDK manual]

- Abut bias_gen cell in south strip (1650×200 µm, ~180 µm usable
  height [M/E]); servo + divider + Cc must fit height or split —
  area saving that breaks strip height saves nothing [M, area doc].
- Error input pair: CC + dummies, same orientation/environment,
  10 µm unit finger consistency (11 µm inconsistency precedent
  [M]); divider resistors CC unit array — ppolyf_u_1k primitive
  **not DRC/LVS qualified** [M], qualify before use (C5 checklist);
  ratio layout, not absolute-R layout, is the matching object.
- Pass/replica devices share finger width/orientation/dummies
  with OTA devices or mismatch estimate void [M]. Kelvin sense at
  nb star centre: sense-route R × divider current = nb error,
  reported in PEX. nb star shielded, local decap/OTA retained —
  Cnb 2 pF is part of the noise result, not free to delete [M].
- Cc type/area [U] (MIM vs MOS, oxide stress at 3.3 V domain);
  guard ring / well separation from comparator and phi routing;
  no phi crossings over sense/nb; thermal gradient axis vs SRAM
  north [E]; triple-well availability [U — check, don't assume].
- Primitive qual order (layout-ip matrix): qualify_env →
  primitives (pos+neg tests) → servo cell DRC/LVS/PEX →
  extracted re-sim of full §5 matrix. Magic DRC ≠ foundry
  signoff; KLayout install owner-gated [M].

## 7. Regression benchmark (frozen set for any future campaign)

Benchmark = W120 (G1 PASS/G2 FAIL), W60 (503.6 µV FAIL), F5
(preferred, R−20% FAIL), candB (fallback) under identical harness;
headline numbers in §1/§5 are the regression values — a campaign
that cannot reproduce W120 637.2 µV and 412.4 µV rows first has a
harness defect, not a result. Holdout rows [P]: ss+V3.0+T125 and
ff+V3.0+T−40 (unseen combos) predicted failing-first, excluded
from sizing fits. AEIC deliverable per campaign: equation
registration with measured-vs-model error per §3 equation,
sensitivity table (§4.4), ledger with counting rule, FAILs
retained verbatim. Reuse: this contract transfers to any
cascode-bias node with a wide DC window and headroom-bound
failure (pb_cascp if a consumer revives, comparator bias if
re-scoped) by re-deriving §3.4 target + §5 anchors — topology
and equations carry, numbers do not.

## 8. AFE area-reduction lever ranking — update on new evidence

Evidence since `AFE_AREA_REDUCTION.md`: W120 executed (gate
5347 µm², +240 vs W60 [M]); G2 cold FAIL; D-27 Ron correction
(30 Ω→30.1 kΩ/241 kΩ, switch gate 2.55 µm², ×24 ≈0.00025 mm²
vs superseded 0.0172 mm² [E model, tests 3/3]).

1. **O1 (REG deletes Rnb/Rpb) drops if servo required.** W120
   alone trims O1 by only ≈0.6–1.0 kµm² layout [E]. But O1 net
   vs 1k-resistor baseline was +1.5–6.4 kµm² [E]; a servo at
   ≈1.3–6 kµm² layout [E, §4.3] can erase it entirely ⇒ O1
   becomes area-neutral-to-negative and ranks **below O3/O4**
   on area (its value is then purely electrical: tolerance/
   supply-tracking classes deleted [M]). Vs 350 Ω/sq baseline
   (+22.5–48.4 kµm² [E]) O1 stays top-tier even with servo.
   Resistor-type baseline restatement remains the gating
   paperwork [M]. O1 is not bookable while G2 disposition open.
2. **D-27 does not become a lever.** Corrected Ron shows TG gate
   area was never the 0.010–0.030 mm² line; that line is
   LS/driver/routing-dominated [E]. Do **not** book the
   ≈16.9 kµm² delta vs superseded sizing as a saving — it was
   an arithmetic error, not area recovered. Ranking unchanged;
   uncertainty narrows only on the TG portion, freeze pending.
3. **Unchanged order otherwise:** O6 retire [U] blocks first
   (bandgap ~0.075 mm² [U] > mid gap), O2 cap-dummy sharing
   largest certain pool (12.7–25.4 kµm² [E], highest matching
   risk), O5 guard/routing (8–30 kµm² [E], rule-dependent),
   O3 decap (5.4–15 kµm² [E]), O4 folding (≈11.3 kµm² [E]),
   O7 keepout owner gate. AZ/CDS (+9–15 kµm² [E]) still
   consumes the conservative stack; servo area stacks with it.
4. Bottom line unchanged: mid gap ≈30 kµm² closable on paper,
   high end + 10% reserve not, **fit inside 0.33 mm² NOT
   claimed**; servo makes the conservative stack tighter, which
   is a PPA input to the owner's (a)/(b)/(c) disposition.

## 9. Owner decisions this prep does not make

(a)/(b)/(c) REG disposition; servo campaign budget + variable
set + §5 acceptance freeze; gate-area cap revision if servo
pursued; nb-spread/startup-overshoot wording scope; AZ60/blind18;
adoption/flicker/freeze/KLayout/standards/RD-012/3-hourly gates
unchanged.
